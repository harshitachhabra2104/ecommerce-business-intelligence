"""
Phase 1: Data Inspection and Data Quality Audit
Olist Brazilian E-Commerce Public Dataset

Purpose:
    Inspect all 9 raw CSV files without modifying them.
    Check schema, dimensions, data types, missing values, exact duplicates,
    primary key uniqueness, foreign key referential integrity, date ranges,
    timestamp consistency, order status distributions, zero/negative numeric
    values, outliers (IQR method), geolocation zip-prefix multiplicity,
    seller/customer city & state anomalies, and multi-row order patterns
    (items, payments, reviews).

Usage:
    python phase1_data_audit.py
"""

from pathlib import Path
import json
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
RAW_DIR = Path(r"d:\dekstop\WORKSPACE\DATA SCIENCE ROADMAP '\archive")
OUTPUT_JSON = Path(__file__).resolve().parent / "phase1_audit_results.json"

FILES = {
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

EXPECTED_PK = {
    "orders": ["order_id"],
    "order_items": ["order_id", "order_item_id"],
    "order_payments": ["order_id", "payment_sequential"],
    "order_reviews": ["review_id", "order_id"],
    "customers": ["customer_id"],
    "sellers": ["seller_id"],
    "products": ["product_id"],
    "geolocation": None,  # known many-to-one mapping candidate
    "category_translation": ["product_category_name"],
}

ZIP_COLS = {
    "customers": "customer_zip_code_prefix",
    "sellers": "seller_zip_code_prefix",
    "geolocation": "geolocation_zip_code_prefix",
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def iqr_outliers(series: pd.Series) -> dict:
    s = pd.to_numeric(series, errors="coerce").dropna()
    if s.empty:
        return {}
    q1 = float(s.quantile(0.25))
    q3 = float(s.quantile(0.75))
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    below = int((s < lower).sum())
    above = int((s > upper).sum())
    return {
        "count": int(s.shape[0]),
        "min": round(float(s.min()), 4),
        "p01": round(float(s.quantile(0.01)), 4),
        "q1": round(q1, 4),
        "median": round(float(s.median()), 4),
        "mean": round(float(s.mean()), 4),
        "q3": round(q3, 4),
        "p99": round(float(s.quantile(0.99)), 4),
        "max": round(float(s.max()), 4),
        "iqr_lower": round(lower, 4),
        "iqr_upper": round(upper, 4),
        "outliers_below": below,
        "outliers_above": above,
        "outliers_total": below + above,
        "outliers_pct": round(100.0 * (below + above) / len(s), 2),
    }


def main():
    print("=" * 80)
    print("PHASE 1: OLIST DATASET INSPECTION & DATA QUALITY AUDIT")
    print("=" * 80)

    # Load all CSVs; preserve zip code prefixes as strings to keep leading zeros
    dfs = {}
    for name, filename in FILES.items():
        path = RAW_DIR / filename
        dtype_map = {}
        if name in ZIP_COLS:
            dtype_map[ZIP_COLS[name]] = str
        dfs[name] = pd.read_csv(path, dtype=dtype_map, encoding="utf-8-sig")

    results = {"tables": {}, "relationships": {}, "timestamp_checks": {}, "numeric_checks": {}, "special_checks": {}}

    # 1. Basic profiling per table
    print("\n--- 1. TABLE DIMENSIONS, MISSING VALUES, DUPLICATES & PRIMARY KEYS ---")
    for name, df in dfs.items():
        rows, cols = df.shape
        exact_dups = int(df.duplicated().sum())
        null_counts = {c: int(df[c].isna().sum()) for c in df.columns}
        null_pct = {c: round(100.0 * v / rows, 2) for c, v in null_counts.items() if v > 0}
        # Also detect whitespace-only strings
        blank_str = {}
        for c in df.select_dtypes(include="object").columns:
            cnt = int((df[c].dropna().astype(str).str.strip() == "").sum())
            if cnt > 0:
                blank_str[c] = cnt

        pk_cols = EXPECTED_PK[name]
        pk_info = {}
        if pk_cols:
            pk_dups = int(df.duplicated(subset=pk_cols).sum())
            pk_nulls = int(df[pk_cols].isna().any(axis=1).sum())
            pk_info = {
                "columns": pk_cols,
                "duplicate_keys": pk_dups,
                "null_in_key": pk_nulls,
                "is_unique": (pk_dups == 0 and pk_nulls == 0),
            }
        # Extra check for single-col review_id uniqueness
        extra_unique = {}
        if name == "order_reviews":
            extra_unique["review_id_unique_count"] = int(df["review_id"].nunique())
            extra_unique["review_id_duplicates"] = int(df.duplicated(subset=["review_id"]).sum())
            extra_unique["order_id_unique_count"] = int(df["order_id"].nunique())
            extra_unique["order_id_duplicates"] = int(df.duplicated(subset=["order_id"]).sum())
        if name == "customers":
            extra_unique["customer_id_unique"] = int(df["customer_id"].nunique())
            extra_unique["customer_unique_id_unique"] = int(df["customer_unique_id"].nunique())
            extra_unique["repeat_customer_unique_ids"] = int((df["customer_unique_id"].value_counts() > 1).sum())
            extra_unique["max_orders_per_unique_customer"] = int(df["customer_unique_id"].value_counts().max())
        if name == "orders":
            extra_unique["status_distribution"] = {k: int(v) for k, v in df["order_status"].value_counts().items()}
        if name == "products":
            # Check for columns with typo in raw Olist dataset!
            extra_unique["column_names"] = list(df.columns)
            extra_unique["unique_categories_pt"] = int(df["product_category_name"].nunique(dropna=True))
        if name == "order_payments":
            extra_unique["payment_type_distribution"] = {k: int(v) for k, v in df["payment_type"].value_counts().items()}

        results["tables"][name] = {
            "file": FILES[name],
            "rows": rows,
            "cols": cols,
            "dtypes": {c: str(t) for c, t in df.dtypes.items()},
            "null_counts_nonzero": {c: v for c, v in null_counts.items() if v > 0},
            "null_pct_nonzero": null_pct,
            "blank_strings": blank_str,
            "exact_duplicates": exact_dups,
            "primary_key": pk_info,
            "extra": extra_unique,
        }

        print(f"\n[{name.upper()}] ({FILES[name]}) -> {rows:,} rows x {cols} cols")
        print(f"  Columns: {list(df.columns)}")
        print(f"  Exact duplicate rows: {exact_dups:,}")
        if pk_cols:
            print(f"  PK {pk_cols}: unique={pk_info['is_unique']} (dup_keys={pk_dups:,}, null_keys={pk_nulls:,})")
        if null_pct:
            print(f"  Missing values: { {k: f'{v:,} ({null_pct[k]}%)' for k, v in null_counts.items() if v > 0} }")
        else:
            print("  Missing values: None")
        if blank_str:
            print(f"  Blank/whitespace strings: {blank_str}")
        if extra_unique:
            print(f"  Notes: {extra_unique}")

    # 2. Foreign key / referential integrity checks
    print("\n--- 2. REFERENTIAL INTEGRITY (FOREIGN KEYS) ---")
    orders = dfs["orders"]
    items = dfs["order_items"]
    payments = dfs["order_payments"]
    reviews = dfs["order_reviews"]
    customers = dfs["customers"]
    sellers = dfs["sellers"]
    products = dfs["products"]
    geo = dfs["geolocation"]
    trans = dfs["category_translation"]

    fk_checks = {
        "orders.customer_id -> customers.customer_id": (~orders["customer_id"].isin(customers["customer_id"])).sum(),
        "order_items.order_id -> orders.order_id": (~items["order_id"].isin(orders["order_id"])).sum(),
        "order_items.product_id -> products.product_id": (~items["product_id"].isin(products["product_id"])).sum(),
        "order_items.seller_id -> sellers.seller_id": (~items["seller_id"].isin(sellers["seller_id"])).sum(),
        "order_payments.order_id -> orders.order_id": (~payments["order_id"].isin(orders["order_id"])).sum(),
        "order_reviews.order_id -> orders.order_id": (~reviews["order_id"].isin(orders["order_id"])).sum(),
        "products.category -> translation.category (non-null)": (
            ~products["product_category_name"].dropna().isin(trans["product_category_name"])
        ).sum(),
        "customers.zip_prefix -> geolocation.zip_prefix": (
            ~customers["customer_zip_code_prefix"].isin(geo["geolocation_zip_code_prefix"])
        ).sum(),
        "sellers.zip_prefix -> geolocation.zip_prefix": (
            ~sellers["seller_zip_code_prefix"].isin(geo["geolocation_zip_code_prefix"])
        ).sum(),
    }

    untranslated_cats = sorted(
        set(products["product_category_name"].dropna().unique()) - set(trans["product_category_name"].unique())
    )

    # Reverse coverage: orders missing items, payments, or reviews
    coverage_checks = {
        "orders_without_items": int((~orders["order_id"].isin(items["order_id"])).sum()),
        "orders_without_payments": int((~orders["order_id"].isin(payments["order_id"])).sum()),
        "orders_without_reviews": int((~orders["order_id"].isin(reviews["order_id"])).sum()),
        "delivered_orders_without_items": int(
            (~orders.loc[orders["order_status"] == "delivered", "order_id"].isin(items["order_id"])).sum()
        ),
        "delivered_orders_without_payments": int(
            (~orders.loc[orders["order_status"] == "delivered", "order_id"].isin(payments["order_id"])).sum()
        ),
        "delivered_orders_without_reviews": int(
            (~orders.loc[orders["order_status"] == "delivered", "order_id"].isin(reviews["order_id"])).sum()
        ),
        "products_never_ordered": int((~products["product_id"].isin(items["product_id"])).sum()),
        "sellers_never_ordered": int((~sellers["seller_id"].isin(items["seller_id"])).sum()),
    }

    orders_no_items_by_status = {
        k: int(v) for k, v in orders.loc[~orders["order_id"].isin(items["order_id"]), "order_status"].value_counts().items()
    }
    orders_no_pay_by_status = {
        k: int(v) for k, v in orders.loc[~orders["order_id"].isin(payments["order_id"]), "order_status"].value_counts().items()
    }
    orders_no_rev_by_status = {
        k: int(v) for k, v in orders.loc[~orders["order_id"].isin(reviews["order_id"]), "order_status"].value_counts().items()
    }

    # Unique missing zips
    missing_cust_zips = int(
        customers.loc[~customers["customer_zip_code_prefix"].isin(geo["geolocation_zip_code_prefix"]), "customer_zip_code_prefix"].nunique()
    )
    missing_seller_zips = int(
        sellers.loc[~sellers["seller_zip_code_prefix"].isin(geo["geolocation_zip_code_prefix"]), "seller_zip_code_prefix"].nunique()
    )

    results["relationships"] = {
        "fk_orphans": {k: int(v) for k, v in fk_checks.items()},
        "untranslated_categories": untranslated_cats,
        "coverage": coverage_checks,
        "orders_without_items_by_status": orders_no_items_by_status,
        "orders_without_payments_by_status": orders_no_pay_by_status,
        "orders_without_reviews_by_status": orders_no_rev_by_status,
        "unique_missing_customer_zips": missing_cust_zips,
        "unique_missing_seller_zips": missing_seller_zips,
    }

    for k, v in fk_checks.items():
        print(f"  {k}: {int(v):,} orphan rows")
    print(f"  Untranslated categories: {untranslated_cats}")
    print(f"  Unique customer zip prefixes missing in geolocation: {missing_cust_zips:,}")
    print(f"  Unique seller zip prefixes missing in geolocation: {missing_seller_zips:,}")
    print(f"  Coverage checks: {coverage_checks}")
    print(f"  Orders w/o items by status: {orders_no_items_by_status}")
    print(f"  Orders w/o payments by status: {orders_no_pay_by_status}")
    print(f"  Orders w/o reviews by status: {orders_no_rev_by_status}")

    # 3. Date ranges & timestamp consistency
    print("\n--- 3. DATE RANGES & TIMESTAMP CONSISTENCY ---")
    ts_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    orders_ts = orders.copy()
    date_ranges = {}
    for c in ts_cols:
        orders_ts[c] = pd.to_datetime(orders_ts[c], errors="coerce")
        date_ranges[c] = {
            "min": str(orders_ts[c].min()),
            "max": str(orders_ts[c].max()),
            "nulls": int(orders_ts[c].isna().sum()),
        }
        print(f"  orders.{c}: min={date_ranges[c]['min']} | max={date_ranges[c]['max']} | nulls={date_ranges[c]['nulls']:,}")

    ts_anomalies = {
        "approved_before_purchase": int((orders_ts["order_approved_at"] < orders_ts["order_purchase_timestamp"]).sum()),
        "carrier_before_purchase": int((orders_ts["order_delivered_carrier_date"] < orders_ts["order_purchase_timestamp"]).sum()),
        "carrier_before_approved": int((orders_ts["order_delivered_carrier_date"] < orders_ts["order_approved_at"]).sum()),
        "customer_before_carrier": int((orders_ts["order_delivered_customer_date"] < orders_ts["order_delivered_carrier_date"]).sum()),
        "customer_before_approved": int((orders_ts["order_delivered_customer_date"] < orders_ts["order_approved_at"]).sum()),
        "customer_before_purchase": int((orders_ts["order_delivered_customer_date"] < orders_ts["order_purchase_timestamp"]).sum()),
        "estimated_before_purchase": int((orders_ts["order_estimated_delivery_date"] < orders_ts["order_purchase_timestamp"]).sum()),
        "delivered_status_missing_delivered_date": int(
            ((orders_ts["order_status"] == "delivered") & (orders_ts["order_delivered_customer_date"].isna())).sum()
        ),
        "delivered_status_missing_carrier_date": int(
            ((orders_ts["order_status"] == "delivered") & (orders_ts["order_delivered_carrier_date"].isna())).sum()
        ),
        "delivered_status_missing_approved_date": int(
            ((orders_ts["order_status"] == "delivered") & (orders_ts["order_approved_at"].isna())).sum()
        ),
        "non_delivered_with_delivered_date": int(
            ((orders_ts["order_status"] != "delivered") & (orders_ts["order_delivered_customer_date"].notna())).sum()
        ),
    }

    # Check review date ranges
    rev_create = pd.to_datetime(reviews["review_creation_date"], errors="coerce")
    rev_answer = pd.to_datetime(reviews["review_answer_timestamp"], errors="coerce")
    ship_limit = pd.to_datetime(items["shipping_limit_date"], errors="coerce")
    rev_anomalies = {
        "review_creation_min": str(rev_create.min()),
        "review_creation_max": str(rev_create.max()),
        "review_answer_min": str(rev_answer.min()),
        "review_answer_max": str(rev_answer.max()),
        "review_answer_before_creation": int((rev_answer < rev_create).sum()),
        "shipping_limit_min": str(ship_limit.min()),
        "shipping_limit_max": str(ship_limit.max()),
    }

    results["timestamp_checks"] = {
        "order_date_ranges": date_ranges,
        "order_timestamp_anomalies": ts_anomalies,
        "review_and_shipping_dates": rev_anomalies,
    }

    print(f"  Order timestamp anomalies: {ts_anomalies}")
    print(f"  Review & shipping dates: {rev_anomalies}")

    # Monthly order counts to check partial start/end months
    monthly_counts = orders_ts["order_purchase_timestamp"].dt.to_period("M").value_counts().sort_index()
    print("\n  Monthly order counts (purchase timestamp):")
    monthly_dict = {str(k): int(v) for k, v in monthly_counts.items()}
    for k, v in monthly_dict.items():
        print(f"    {k}: {v:,}")
    results["timestamp_checks"]["monthly_order_counts"] = monthly_dict

    # 4. Numeric checks & Outliers
    print("\n--- 4. NUMERIC RANGES, ZERO/NEGATIVE VALUES & OUTLIERS (IQR) ---")
    order_item_totals = items.groupby("order_id").agg(
        item_price_sum=("price", "sum"),
        freight_sum=("freight_value", "sum"),
        item_count=("order_item_id", "count"),
    )
    order_item_totals["order_gross_item_total"] = order_item_totals["item_price_sum"] + order_item_totals["freight_sum"]
    pay_totals = payments.groupby("order_id")["payment_value"].sum().rename("payment_total")

    reconcile = order_item_totals.join(pay_totals, how="outer")
    reconcile["diff"] = (reconcile["payment_total"] - reconcile["order_gross_item_total"]).round(2)
    both = reconcile.dropna(subset=["payment_total", "order_gross_item_total"])

    numeric_checks = {
        "price_negative": int((items["price"] < 0).sum()),
        "price_zero": int((items["price"] == 0).sum()),
        "freight_negative": int((items["freight_value"] < 0).sum()),
        "freight_zero": int((items["freight_value"] == 0).sum()),
        "payment_negative": int((payments["payment_value"] < 0).sum()),
        "payment_zero": int((payments["payment_value"] == 0).sum()),
        "installments_zero": int((payments["payment_installments"] == 0).sum()),
        "installments_negative": int((payments["payment_installments"] < 0).sum()),
        "payment_zero_by_type": {
            k: int(v) for k, v in payments.loc[payments["payment_value"] == 0, "payment_type"].value_counts().items()
        },
        "product_weight_zero_or_neg": int((products["product_weight_g"] <= 0).sum()),
        "product_dims_zero_or_neg": {
            c: int((products[c] <= 0).sum())
            for c in ["product_length_cm", "product_height_cm", "product_width_cm"]
        },
        "review_score_distribution": {int(k): int(v) for k, v in reviews["review_score"].value_counts().sort_index().items()},
        "outliers": {
            "order_items.price": iqr_outliers(items["price"]),
            "order_items.freight_value": iqr_outliers(items["freight_value"]),
            "order_payments.payment_value": iqr_outliers(payments["payment_value"]),
            "order_total.item_plus_freight": iqr_outliers(order_item_totals["order_gross_item_total"]),
            "order_total.payment_value": iqr_outliers(pay_totals),
        },
        "reconciliation_items_vs_payments": {
            "orders_with_both": int(len(both)),
            "exact_match_within_0_01": int((both["diff"].abs() <= 0.01).sum()),
            "mismatch_over_0_01": int((both["diff"].abs() > 0.01).sum()),
            "mismatch_over_1_00": int((both["diff"].abs() > 1.00).sum()),
            "sum_items_price_all": round(float(items["price"].sum()), 2),
            "sum_freight_all": round(float(items["freight_value"].sum()), 2),
            "sum_items_plus_freight_all": round(float(items["price"].sum() + items["freight_value"].sum()), 2),
            "sum_payments_all": round(float(payments["payment_value"].sum()), 2),
            "diff_payments_minus_items_plus_freight": round(
                float(payments["payment_value"].sum() - (items["price"].sum() + items["freight_value"].sum())), 2
            ),
        },
    }
    results["numeric_checks"] = numeric_checks

    print(f"  Zero/Negative counts: price<0={numeric_checks['price_negative']}, price==0={numeric_checks['price_zero']}, "
          f"freight<0={numeric_checks['freight_negative']}, freight==0={numeric_checks['freight_zero']}, "
          f"payment<0={numeric_checks['payment_negative']}, payment==0={numeric_checks['payment_zero']} "
          f"(by type: {numeric_checks['payment_zero_by_type']}), installments==0={numeric_checks['installments_zero']}")
    print(f"  Product weight<=0: {numeric_checks['product_weight_zero_or_neg']}, dims<=0: {numeric_checks['product_dims_zero_or_neg']}")
    print(f"  Review score dist: {numeric_checks['review_score_distribution']}")
    print(f"  Reconciliation (items+freight vs payments): {numeric_checks['reconciliation_items_vs_payments']}")
    for k, v in numeric_checks["outliers"].items():
        print(f"  Outliers [{k}]: min={v['min']}, median={v['median']}, mean={v['mean']}, q3={v['q3']}, p99={v['p99']}, max={v['max']} | "
              f"IQR upper={v['iqr_upper']} | outliers={v['outliers_total']:,} ({v['outliers_pct']}%)")

    # 5. Geolocation, seller & multi-row fan-out checks
    print("\n--- 5. GEOLOCATION, SELLER DATA QUALITY & JOIN FAN-OUT RISKS ---")
    geo_zip_counts = geo["geolocation_zip_code_prefix"].value_counts()
    lat_out_brazil = int(((geo["geolocation_lat"] < -34.0) | (geo["geolocation_lat"] > 5.5)).sum())
    lng_out_brazil = int(((geo["geolocation_lng"] < -74.0) | (geo["geolocation_lng"] > -34.0)).sum())

    # Check non-ASCII / email / weird city names in sellers
    seller_city_weird = sellers[
        sellers["seller_city"].str.contains(r"[@/\d\\]", regex=True, na=False)
    ][["seller_id", "seller_zip_code_prefix", "seller_city", "seller_state"]]

    # Check seller city+state consistency against geolocation zip prefix mode
    geo_state_mode = geo.groupby("geolocation_zip_code_prefix")["geolocation_state"].agg(
        lambda s: s.mode().iloc[0] if not s.mode().empty else None
    )
    sellers_check = sellers.merge(
        geo_state_mode.rename("geo_mode_state"),
        left_on="seller_zip_code_prefix",
        right_index=True,
        how="left",
    )
    seller_state_mismatch = int(
        (sellers_check["geo_mode_state"].notna() & (sellers_check["seller_state"] != sellers_check["geo_mode_state"])).sum()
    )

    cust_check = customers.merge(
        geo_state_mode.rename("geo_mode_state"),
        left_on="customer_zip_code_prefix",
        right_index=True,
        how="left",
    )
    cust_state_mismatch = int(
        (cust_check["geo_mode_state"].notna() & (cust_check["customer_state"] != cust_check["geo_mode_state"])).sum()
    )

    # Multi-row order fan-out stats
    items_per_order = items.groupby("order_id").size()
    payments_per_order = payments.groupby("order_id").size()
    reviews_per_order = reviews.groupby("order_id").size()
    sellers_per_order = items.groupby("order_id")["seller_id"].nunique()

    # Check if order_reviews has multiple rows for same order_id or duplicate review_id
    special_checks = {
        "geolocation": {
            "total_rows": int(len(geo)),
            "unique_zip_prefixes": int(geo["geolocation_zip_code_prefix"].nunique()),
            "zip_prefixes_with_multiple_rows": int((geo_zip_counts > 1).sum()),
            "max_rows_per_zip_prefix": int(geo_zip_counts.max()),
            "median_rows_per_zip_prefix": float(geo_zip_counts.median()),
            "exact_duplicates": int(geo.duplicated().sum()),
            "coords_outside_brazil_lat": lat_out_brazil,
            "coords_outside_brazil_lng": lng_out_brazil,
            "coords_outside_brazil_either": int(
                ((geo["geolocation_lat"] < -34.0) | (geo["geolocation_lat"] > 5.5) |
                 (geo["geolocation_lng"] < -74.0) | (geo["geolocation_lng"] > -34.0)).sum()
            ),
            "unique_states": int(geo["geolocation_state"].nunique()),
        },
        "sellers": {
            "total_rows": int(len(sellers)),
            "unique_cities_raw": int(sellers["seller_city"].nunique()),
            "unique_states": int(sellers["seller_state"].nunique()),
            "suspicious_city_names_count": int(len(seller_city_weird)),
            "suspicious_city_examples": seller_city_weird.head(15).to_dict(orient="records"),
            "state_mismatch_vs_geo_zip": seller_state_mismatch,
        },
        "customers": {
            "unique_cities_raw": int(customers["customer_city"].nunique()),
            "unique_states": int(customers["customer_state"].nunique()),
            "state_mismatch_vs_geo_zip": cust_state_mismatch,
        },
        "fan_out_multi_row_orders": {
            "orders_with_multiple_items": int((items_per_order > 1).sum()),
            "max_items_per_order": int(items_per_order.max()),
            "orders_with_multiple_sellers": int((sellers_per_order > 1).sum()),
            "orders_with_multiple_payments": int((payments_per_order > 1).sum()),
            "max_payments_per_order": int(payments_per_order.max()),
            "orders_with_multiple_reviews": int((reviews_per_order > 1).sum()),
            "max_reviews_per_order": int(reviews_per_order.max()),
        },
        "zip_leading_zero_check": {
            "customers_zip_len_dist": {int(k): int(v) for k, v in customers["customer_zip_code_prefix"].str.len().value_counts().items()},
            "sellers_zip_len_dist": {int(k): int(v) for k, v in sellers["seller_zip_code_prefix"].str.len().value_counts().items()},
            "geo_zip_len_dist": {int(k): int(v) for k, v in geo["geolocation_zip_code_prefix"].str.len().value_counts().items()},
        },
        "discount_and_cost_columns_present": False,
        "notes_on_missing_columns": "No discount/coupon column and no COGS/unit_cost column exist anywhere in the 9 tables.",
    }
    results["special_checks"] = special_checks

    print(f"  Geolocation: {special_checks['geolocation']}")
    print(f"  Sellers suspicious city count: {special_checks['sellers']['suspicious_city_names_count']}, "
          f"state mismatch vs geo: {seller_state_mismatch}")
    print(f"  Customers state mismatch vs geo: {cust_state_mismatch}")
    print(f"  Fan-out risk (multi-row orders): {special_checks['fan_out_multi_row_orders']}")
    print(f"  Zip prefix lengths: {special_checks['zip_leading_zero_check']}")

    # Non-delivered orders with delivered_customer_date sample
    if ts_anomalies["non_delivered_with_delivered_date"] > 0:
        nd = orders_ts[(orders_ts["order_status"] != "delivered") & (orders_ts["order_delivered_customer_date"].notna())]
        print(f"  Non-delivered with delivered date by status: {nd['order_status'].value_counts().to_dict()}")
        results["timestamp_checks"]["non_delivered_with_delivered_date_by_status"] = {
            k: int(v) for k, v in nd["order_status"].value_counts().items()
        }

    # Check if customer_zip/seller_zip has leading zeros (preserved when loaded as str)
    # Check duplicate reviews with same review_id across different orders
    dup_rev_ids = reviews[reviews.duplicated(subset=["review_id"], keep=False)]
    results["special_checks"]["duplicate_review_id_rows"] = int(len(dup_rev_ids))
    results["special_checks"]["duplicate_review_id_distinct_ids"] = int(dup_rev_ids["review_id"].nunique())
    results["special_checks"]["duplicate_review_id_distinct_orders"] = int(dup_rev_ids["order_id"].nunique())
    print(f"  Duplicate review_id: {len(dup_rev_ids):,} rows across {dup_rev_ids['review_id'].nunique():,} review_ids "
          f"and {dup_rev_ids['order_id'].nunique():,} order_ids")

    # Save JSON summary
    OUTPUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved full JSON audit report to: {OUTPUT_JSON}")


if __name__ == "__main__":
    main()
