"""
Phase 2: Star Schema Data Modeling & Processed Table Builder
Olist Brazilian E-Commerce Public Dataset

Purpose:
    Transform the 9 raw read-only Olist CSV files into clean, validated,
    Power BI-ready Star Schema tables inside data/processed/star_schema/.

Tables Built:
    FACTS (4 - each strictly at its native grain to eliminate fan-out):
      - FACT_ORDERS.csv       (grain: 1 row per order_id)
      - FACT_ORDER_ITEMS.csv  (grain: 1 row per order_id + order_item_id)
      - FACT_PAYMENTS.csv     (grain: 1 row per order_id + payment_sequential)
      - FACT_REVIEWS.csv      (grain: 1 row per review_id + order_id; includes is_latest_for_order flag)

    DIMENSIONS (5):
      - DIM_CUSTOMERS.csv     (grain: 1 row per customer_id; keeps customer_unique_id)
      - DIM_PRODUCTS.csv      (grain: 1 row per product_id; fixes typos & missing translations)
      - DIM_SELLERS.csv       (grain: 1 row per seller_id; flags city/state anomalies)
      - DIM_GEOLOCATION.csv   (grain: 1 row per 5-digit zip_code_prefix; deduped + median coords)
      - DIM_DATE.csv          (grain: 1 row per calendar date, 2016-09-01 to 2018-12-31)

Note:
    Raw data is NEVER modified. All quality flags are additive boolean columns
    so downstream SQL, Python, and Power BI layers stay transparent and auditable.
"""

from pathlib import Path
import json
import re
import unicodedata
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
RAW_DIR = Path(r"d:\dekstop\WORKSPACE\DATA SCIENCE ROADMAP '\archive")
ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "processed" / "star_schema"
OUT_DIR.mkdir(parents=True, exist_ok=True)
VALIDATION_JSON = OUT_DIR / "phase2_validation_summary.json"

REGION_MAP = {
    "SP": "Southeast", "RJ": "Southeast", "MG": "Southeast", "ES": "Southeast",
    "PR": "South", "SC": "South", "RS": "South",
    "DF": "Center-West", "GO": "Center-West", "MT": "Center-West", "MS": "Center-West",
    "BA": "Northeast", "PE": "Northeast", "CE": "Northeast", "RN": "Northeast",
    "PB": "Northeast", "AL": "Northeast", "SE": "Northeast", "MA": "Northeast", "PI": "Northeast",
    "PA": "North", "AM": "North", "RO": "North", "AC": "North", "AP": "North", "RR": "North", "TO": "North",
}

EXTRA_TRANSLATIONS = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "small_appliances_kitchen_food_prep",
}

COMPLETE_START = pd.Timestamp("2017-01-01")
COMPLETE_END = pd.Timestamp("2018-08-31")


def normalize_city(val: str) -> str:
    """Lowercase, strip accents, collapse whitespace, keep readable ASCII."""
    if pd.isna(val):
        return "unknown"
    s = str(val).strip().lower()
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"\s+", " ", s)
    return s if s else "unknown"


def clean_seller_city(val: str) -> tuple[str, bool]:
    """Return (standardized_city, is_city_malformed)."""
    raw = "" if pd.isna(val) else str(val).strip()
    is_malformed = bool(re.search(r"[@/\d\\]", raw))
    # For slash-delimited values like "sao paulo / sp", take the city portion before separator
    cleaned = re.split(r"[/\\]", raw)[0].strip() if ("/" in raw or "\\" in raw) else raw
    cleaned = normalize_city(cleaned)
    if "@" in raw or re.fullmatch(r"\d+", raw):
        cleaned = "unknown_malformed"
    return cleaned, is_malformed


def main():
    print("=" * 76)
    print("PHASE 2: BUILDING STAR SCHEMA TABLES")
    print("=" * 76)

    # Load raw CSVs read-only (preserve 5-digit ZIP codes as strings)
    orders = pd.read_csv(RAW_DIR / "olist_orders_dataset.csv")
    items = pd.read_csv(RAW_DIR / "olist_order_items_dataset.csv")
    payments = pd.read_csv(RAW_DIR / "olist_order_payments_dataset.csv")
    reviews = pd.read_csv(RAW_DIR / "olist_order_reviews_dataset.csv")
    customers = pd.read_csv(RAW_DIR / "olist_customers_dataset.csv", dtype={"customer_zip_code_prefix": str})
    sellers = pd.read_csv(RAW_DIR / "olist_sellers_dataset.csv", dtype={"seller_zip_code_prefix": str})
    products = pd.read_csv(RAW_DIR / "olist_products_dataset.csv")
    geo = pd.read_csv(RAW_DIR / "olist_geolocation_dataset.csv", dtype={"geolocation_zip_code_prefix": str})
    trans = pd.read_csv(RAW_DIR / "product_category_name_translation.csv", encoding="utf-8-sig")

    # ------------------------------------------------------------------
    # 1. DIM_GEOLOCATION (1 row per 5-digit zip_code_prefix)
    # ------------------------------------------------------------------
    geo_dedup = geo.drop_duplicates().copy()
    in_brazil = (
        geo_dedup["geolocation_lat"].between(-34.0, 5.5)
        & geo_dedup["geolocation_lng"].between(-74.0, -34.0)
    )
    geo_valid = geo_dedup[in_brazil].copy()
    geo_valid["city_clean"] = geo_valid["geolocation_city"].map(normalize_city)

    dim_geo = (
        geo_valid.groupby("geolocation_zip_code_prefix", as_index=False)
        .agg(
            latitude_median=("geolocation_lat", "median"),
            longitude_median=("geolocation_lng", "median"),
            geo_city=("city_clean", lambda s: s.mode().iloc[0] if not s.mode().empty else "unknown"),
            geo_state=("geolocation_state", lambda s: s.mode().iloc[0] if not s.mode().empty else "XX"),
            source_coord_count=("geolocation_lat", "count"),
        )
        .rename(columns={"geolocation_zip_code_prefix": "zip_code_prefix"})
    )
    dim_geo["region"] = dim_geo["geo_state"].map(REGION_MAP).fillna("Other")
    dim_geo["latitude_median"] = dim_geo["latitude_median"].round(6)
    dim_geo["longitude_median"] = dim_geo["longitude_median"].round(6)

    geo_state_lookup = dim_geo.set_index("zip_code_prefix")["geo_state"].to_dict()

    # ------------------------------------------------------------------
    # 2. DIM_CUSTOMERS (1 row per customer_id; retains customer_unique_id)
    # ------------------------------------------------------------------
    dim_customers = customers.rename(columns={
        "customer_zip_code_prefix": "zip_code_prefix",
        "customer_city": "customer_city_raw",
        "customer_state": "customer_state",
    }).copy()
    dim_customers["customer_city"] = dim_customers["customer_city_raw"].map(normalize_city)
    dim_customers["customer_region"] = dim_customers["customer_state"].map(REGION_MAP).fillna("Other")
    dim_customers["has_geo_match"] = dim_customers["zip_code_prefix"].isin(geo_state_lookup)
    dim_customers = dim_customers[
        ["customer_id", "customer_unique_id", "zip_code_prefix", "customer_city",
         "customer_state", "customer_region", "has_geo_match"]
    ]

    # ------------------------------------------------------------------
    # 3. DIM_SELLERS (1 row per seller_id; flags malformed cities & state mismatches)
    # ------------------------------------------------------------------
    cleaned_seller = sellers["seller_city"].map(clean_seller_city)
    dim_sellers = sellers.rename(columns={
        "seller_zip_code_prefix": "zip_code_prefix",
    }).copy()
    dim_sellers["seller_city"] = [x[0] for x in cleaned_seller]
    dim_sellers["is_city_malformed"] = [x[1] for x in cleaned_seller]
    dim_sellers["seller_region"] = dim_sellers["seller_state"].map(REGION_MAP).fillna("Other")
    dim_sellers["geo_mode_state"] = dim_sellers["zip_code_prefix"].map(geo_state_lookup)
    dim_sellers["has_geo_match"] = dim_sellers["geo_mode_state"].notna()
    dim_sellers["is_state_mismatch_vs_geo"] = (
        dim_sellers["has_geo_match"] & (dim_sellers["seller_state"] != dim_sellers["geo_mode_state"])
    )
    dim_sellers = dim_sellers[
        ["seller_id", "zip_code_prefix", "seller_city", "seller_state", "seller_region",
         "has_geo_match", "is_city_malformed", "is_state_mismatch_vs_geo"]
    ]

    # ------------------------------------------------------------------
    # 4. DIM_PRODUCTS (1 row per product_id; fixes typos & translations)
    # ------------------------------------------------------------------
    trans_map = dict(zip(trans["product_category_name"], trans["product_category_name_english"]))
    trans_map.update(EXTRA_TRANSLATIONS)

    dim_products = products.rename(columns={
        "product_name_lenght": "product_name_length",
        "product_description_lenght": "product_description_length",
    }).copy()
    dim_products["is_category_missing"] = dim_products["product_category_name"].isna()
    dim_products["product_category_pt"] = dim_products["product_category_name"].fillna("unknown")
    dim_products["product_category_en"] = dim_products["product_category_name"].map(trans_map).fillna(
        dim_products["product_category_pt"]
    )
    dim_products["is_manual_translation"] = dim_products["product_category_name"].isin(EXTRA_TRANSLATIONS.keys())
    dim_products["volume_cm3"] = (
        dim_products["product_length_cm"]
        * dim_products["product_height_cm"]
        * dim_products["product_width_cm"]
    )
    dim_products["is_weight_anomaly"] = (
        dim_products["product_weight_g"].isna() | (dim_products["product_weight_g"] <= 0)
    )
    dim_products = dim_products[
        ["product_id", "product_category_en", "product_category_pt", "product_name_length",
         "product_description_length", "product_photos_qty", "product_weight_g",
         "product_length_cm", "product_height_cm", "product_width_cm", "volume_cm3",
         "is_category_missing", "is_manual_translation", "is_weight_anomaly"]
    ]

    # ------------------------------------------------------------------
    # 5. DIM_DATE (1 row per calendar date, 2016-09-01 to 2018-12-31)
    # ------------------------------------------------------------------
    dates = pd.date_range("2016-09-01", "2018-12-31", freq="D")
    dim_date = pd.DataFrame({"date_key": dates.strftime("%Y-%m-%d")})
    dim_date["year"] = dates.year
    dim_date["quarter"] = dates.quarter
    dim_date["year_quarter"] = dates.year.astype(str) + "-Q" + dates.quarter.astype(str)
    dim_date["month"] = dates.month
    dim_date["month_name"] = dates.strftime("%B")
    dim_date["month_short"] = dates.strftime("%b")
    dim_date["year_month"] = dates.strftime("%Y-%m")
    dim_date["day_of_month"] = dates.day
    dim_date["day_of_week_num"] = dates.dayofweek + 1  # Mon=1..Sun=7
    dim_date["day_of_week_name"] = dates.strftime("%A")
    dim_date["is_weekend"] = dates.dayofweek >= 5
    dim_date["is_complete_reporting_month"] = (dates >= COMPLETE_START) & (dates <= COMPLETE_END)

    # ------------------------------------------------------------------
    # 6. FACT_ORDERS (grain: 1 row per order_id)
    # ------------------------------------------------------------------
    fact_orders = orders.copy()
    ts_cols = [
        "order_purchase_timestamp", "order_approved_at",
        "order_delivered_carrier_date", "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    for c in ts_cols:
        fact_orders[c] = pd.to_datetime(fact_orders[c], errors="coerce")

    fact_orders["purchase_date_key"] = fact_orders["order_purchase_timestamp"].dt.strftime("%Y-%m-%d")
    fact_orders["delivered_date_key"] = fact_orders["order_delivered_customer_date"].dt.strftime("%Y-%m-%d")
    fact_orders["estimated_date_key"] = fact_orders["order_estimated_delivery_date"].dt.strftime("%Y-%m-%d")
    fact_orders["is_complete_reporting_month"] = fact_orders["order_purchase_timestamp"].between(
        COMPLETE_START, COMPLETE_END + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
    )

    valid_deliv = (
        (fact_orders["order_status"] == "delivered")
        & fact_orders["order_delivered_customer_date"].notna()
    )
    fact_orders["actual_delivery_days"] = np.where(
        valid_deliv,
        ((fact_orders["order_delivered_customer_date"] - fact_orders["order_purchase_timestamp"]).dt.total_seconds() / 86400.0).round(2),
        np.nan,
    )
    fact_orders["estimated_delivery_days"] = np.where(
        valid_deliv,
        ((fact_orders["order_estimated_delivery_date"] - fact_orders["order_purchase_timestamp"]).dt.total_seconds() / 86400.0).round(2),
        np.nan,
    )
    fact_orders["delivery_delay_days"] = np.where(
        valid_deliv,
        ((fact_orders["order_delivered_customer_date"] - fact_orders["order_estimated_delivery_date"]).dt.total_seconds() / 86400.0).round(2),
        np.nan,
    )
    fact_orders["is_delivered_valid"] = valid_deliv
    fact_orders["is_late_delivery"] = np.where(valid_deliv, fact_orders["delivery_delay_days"] > 0, np.nan)
    fact_orders["is_canceled_after_delivery"] = (
        (fact_orders["order_status"] == "canceled")
        & fact_orders["order_delivered_customer_date"].notna()
    )
    fact_orders["is_delivered_missing_date"] = (
        (fact_orders["order_status"] == "delivered")
        & fact_orders["order_delivered_customer_date"].isna()
    )
    fact_orders["is_timestamp_anomaly"] = (
        (fact_orders["order_delivered_carrier_date"] < fact_orders["order_purchase_timestamp"])
        | (fact_orders["order_delivered_carrier_date"] < fact_orders["order_approved_at"])
        | (fact_orders["order_delivered_customer_date"] < fact_orders["order_delivered_carrier_date"])
        | (fact_orders["order_delivered_customer_date"] < fact_orders["order_approved_at"])
    ).fillna(False)

    # Order-level coverage flags (no numeric fan-out!)
    fact_orders["has_items"] = fact_orders["order_id"].isin(set(items["order_id"].unique()))
    fact_orders["has_payments"] = fact_orders["order_id"].isin(set(payments["order_id"].unique()))
    fact_orders["has_reviews"] = fact_orders["order_id"].isin(set(reviews["order_id"].unique()))

    # ------------------------------------------------------------------
    # 7. FACT_ORDER_ITEMS (grain: 1 row per order_id + order_item_id)
    # ------------------------------------------------------------------
    fact_items = items.copy()
    fact_items["shipping_limit_date"] = pd.to_datetime(fact_items["shipping_limit_date"], errors="coerce")
    fact_items["line_gmv"] = (fact_items["price"] + fact_items["freight_value"]).round(2)
    fact_items["freight_share_pct"] = np.where(
        fact_items["line_gmv"] > 0,
        (100.0 * fact_items["freight_value"] / fact_items["line_gmv"]).round(2),
        0.0,
    )
    fact_items["is_free_shipping"] = fact_items["freight_value"] == 0
    fact_items["is_shipping_limit_anomaly"] = fact_items["shipping_limit_date"] > "2019-01-01"
    fact_items = fact_items.merge(
        fact_orders[["order_id", "purchase_date_key", "customer_id"]],
        on="order_id",
        how="left",
    )

    # ------------------------------------------------------------------
    # 8. FACT_PAYMENTS (grain: 1 row per order_id + payment_sequential)
    # ------------------------------------------------------------------
    fact_payments = payments.copy()
    fact_payments["is_not_defined"] = fact_payments["payment_type"] == "not_defined"
    fact_payments["is_zero_value"] = fact_payments["payment_value"] == 0
    fact_payments["is_installment_anomaly"] = fact_payments["payment_installments"] <= 0
    fact_payments = fact_payments.merge(
        fact_orders[["order_id", "purchase_date_key", "customer_id"]],
        on="order_id",
        how="left",
    )

    # ------------------------------------------------------------------
    # 9. FACT_REVIEWS (grain: 1 row per review_id + order_id)
    # ------------------------------------------------------------------
    fact_reviews = reviews.copy()
    fact_reviews["review_creation_date"] = pd.to_datetime(fact_reviews["review_creation_date"], errors="coerce")
    fact_reviews["review_answer_timestamp"] = pd.to_datetime(fact_reviews["review_answer_timestamp"], errors="coerce")
    fact_reviews["review_creation_date_key"] = fact_reviews["review_creation_date"].dt.strftime("%Y-%m-%d")
    fact_reviews["review_comment_title"] = fact_reviews["review_comment_title"].apply(
        lambda x: np.nan if pd.isna(x) or str(x).strip() == "" else str(x).strip()
    )
    fact_reviews["review_comment_message"] = fact_reviews["review_comment_message"].apply(
        lambda x: np.nan if pd.isna(x) or str(x).strip() == "" else str(x).strip()
    )
    fact_reviews["has_comment_message"] = fact_reviews["review_comment_message"].notna()

    # Mark the single latest review per order_id (safe deduplication flag!)
    fact_reviews = fact_reviews.sort_values(["order_id", "review_answer_timestamp", "review_creation_date", "review_id"])
    latest_idx = fact_reviews.groupby("order_id").tail(1).index
    fact_reviews["is_latest_for_order"] = fact_reviews.index.isin(latest_idx)
    fact_reviews["is_shared_review_id"] = fact_reviews.duplicated(subset=["review_id"], keep=False)
    fact_reviews = fact_reviews.merge(
        fact_orders[["order_id", "customer_id", "purchase_date_key"]],
        on="order_id",
        how="left",
    )

    # ------------------------------------------------------------------
    # Save all 9 star-schema tables
    # ------------------------------------------------------------------
    tables = {
        "DIM_DATE": dim_date,
        "DIM_GEOLOCATION": dim_geo,
        "DIM_CUSTOMERS": dim_customers,
        "DIM_SELLERS": dim_sellers,
        "DIM_PRODUCTS": dim_products,
        "FACT_ORDERS": fact_orders,
        "FACT_ORDER_ITEMS": fact_items,
        "FACT_PAYMENTS": fact_payments,
        "FACT_REVIEWS": fact_reviews,
    }

    for name, df in tables.items():
        path = OUT_DIR / f"{name}.csv"
        df.to_csv(path, index=False, encoding="utf-8")
        print(f"  Saved {name}.csv -> {len(df):,} rows x {df.shape[1]} cols ({path.stat().st_size:,} bytes)")

    # ------------------------------------------------------------------
    # Automated Star-Schema Integrity Validation (zero loss / zero fan-out)
    # ------------------------------------------------------------------
    checks = {
        "pk_unique": {
            "DIM_DATE(date_key)": bool(dim_date["date_key"].is_unique),
            "DIM_GEOLOCATION(zip_code_prefix)": bool(dim_geo["zip_code_prefix"].is_unique),
            "DIM_CUSTOMERS(customer_id)": bool(dim_customers["customer_id"].is_unique),
            "DIM_SELLERS(seller_id)": bool(dim_sellers["seller_id"].is_unique),
            "DIM_PRODUCTS(product_id)": bool(dim_products["product_id"].is_unique),
            "FACT_ORDERS(order_id)": bool(fact_orders["order_id"].is_unique),
            "FACT_ORDER_ITEMS(order_id,order_item_id)": bool(not fact_items.duplicated(["order_id", "order_item_id"]).any()),
            "FACT_PAYMENTS(order_id,payment_sequential)": bool(not fact_payments.duplicated(["order_id", "payment_sequential"]).any()),
            "FACT_REVIEWS(review_id,order_id)": bool(not fact_reviews.duplicated(["review_id", "order_id"]).any()),
            "FACT_REVIEWS_latest(order_id)": bool(fact_reviews.loc[fact_reviews["is_latest_for_order"], "order_id"].is_unique),
        },
        "financial_reconciliation_vs_raw": {
            "item_price_raw": round(float(items["price"].sum()), 2),
            "item_price_star": round(float(fact_items["price"].sum()), 2),
            "item_price_diff": round(float(fact_items["price"].sum() - items["price"].sum()), 4),
            "freight_raw": round(float(items["freight_value"].sum()), 2),
            "freight_star": round(float(fact_items["freight_value"].sum()), 2),
            "freight_diff": round(float(fact_items["freight_value"].sum() - items["freight_value"].sum()), 4),
            "payment_raw": round(float(payments["payment_value"].sum()), 2),
            "payment_star": round(float(fact_payments["payment_value"].sum()), 2),
            "payment_diff": round(float(fact_payments["payment_value"].sum() - payments["payment_value"].sum()), 4),
        },
        "row_counts": {k: int(len(v)) for k, v in tables.items()},
        "quality_flags_summary": {
            "orders_timestamp_anomaly": int(fact_orders["is_timestamp_anomaly"].sum()),
            "orders_canceled_after_delivery": int(fact_orders["is_canceled_after_delivery"].sum()),
            "orders_delivered_missing_date": int(fact_orders["is_delivered_missing_date"].sum()),
            "items_free_shipping": int(fact_items["is_free_shipping"].sum()),
            "items_shipping_limit_2020_anomaly": int(fact_items["is_shipping_limit_anomaly"].sum()),
            "payments_not_defined": int(fact_payments["is_not_defined"].sum()),
            "payments_installment_anomaly": int(fact_payments["is_installment_anomaly"].sum()),
            "reviews_latest_unique_orders": int(fact_reviews["is_latest_for_order"].sum()),
            "sellers_city_malformed": int(dim_sellers["is_city_malformed"].sum()),
            "sellers_state_mismatch_vs_geo": int(dim_sellers["is_state_mismatch_vs_geo"].sum()),
            "products_missing_category": int(dim_products["is_category_missing"].sum()),
            "products_weight_anomaly": int(dim_products["is_weight_anomaly"].sum()),
            "geo_zip_prefixes_collapsed": int(len(dim_geo)),
        },
    }

    assert all(checks["pk_unique"].values()), f"PK uniqueness failed: {checks['pk_unique']}"
    assert abs(checks["financial_reconciliation_vs_raw"]["item_price_diff"]) < 0.01
    assert abs(checks["financial_reconciliation_vs_raw"]["freight_diff"]) < 0.01
    assert abs(checks["financial_reconciliation_vs_raw"]["payment_diff"]) < 0.01

    VALIDATION_JSON.write_text(json.dumps(checks, indent=2), encoding="utf-8")
    print("\nALL STAR SCHEMA ASSERTIONS PASSED 100%!")
    print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    main()
