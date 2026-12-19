"""
Build verified JSON payload for the 5-page interactive Olist BI Dashboard.
Reads all 9 raw Olist CSV files read-only, enforces clean star-schema aggregation
grains (NO fan-out double counting), and writes:
  - data/processed/dashboard_data.json
  - dashboard/data.js (window.DASHBOARD_DATA = ... for zero-CORS loading)
"""

from pathlib import Path
import json
import numpy as np
import pandas as pd

RAW_DIR = Path(r"d:\dekstop\WORKSPACE\DATA SCIENCE ROADMAP '\archive")
ROOT = Path(__file__).resolve().parent.parent
PROC_DIR = ROOT / "data" / "processed"
DASH_DIR = ROOT / "dashboard"
PROC_DIR.mkdir(parents=True, exist_ok=True)
DASH_DIR.mkdir(parents=True, exist_ok=True)

# Brazilian macro-regions by state UF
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

COMPLETE_START = "2017-01"
COMPLETE_END = "2018-08"


def load_tables():
    orders = pd.read_csv(RAW_DIR / "olist_orders_dataset.csv")
    items = pd.read_csv(RAW_DIR / "olist_order_items_dataset.csv")
    payments = pd.read_csv(RAW_DIR / "olist_order_payments_dataset.csv")
    reviews = pd.read_csv(RAW_DIR / "olist_order_reviews_dataset.csv")
    customers = pd.read_csv(
        RAW_DIR / "olist_customers_dataset.csv",
        dtype={"customer_zip_code_prefix": str},
    )
    sellers = pd.read_csv(
        RAW_DIR / "olist_sellers_dataset.csv",
        dtype={"seller_zip_code_prefix": str},
    )
    products = pd.read_csv(RAW_DIR / "olist_products_dataset.csv")
    trans = pd.read_csv(RAW_DIR / "product_category_name_translation.csv", encoding="utf-8-sig")

    # Parse timestamps
    for col in [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]:
        orders[col] = pd.to_datetime(orders[col], errors="coerce")

    orders["year_month"] = orders["order_purchase_timestamp"].dt.to_period("M").astype(str)
    orders["is_complete_month"] = orders["year_month"].between(COMPLETE_START, COMPLETE_END)

    # Fix product column typos & translate categories cleanly
    products = products.rename(columns={
        "product_name_lenght": "product_name_length",
        "product_description_lenght": "product_description_length",
    })
    trans_map = dict(zip(trans["product_category_name"], trans["product_category_name_english"]))
    trans_map.update(EXTRA_TRANSLATIONS)
    products["category_en"] = products["product_category_name"].map(trans_map).fillna(
        products["product_category_name"].fillna("unknown")
    )

    # Deduplicate reviews to 1 row per order_id (latest review_answer_timestamp)
    reviews["review_creation_date"] = pd.to_datetime(reviews["review_creation_date"], errors="coerce")
    reviews["review_answer_timestamp"] = pd.to_datetime(reviews["review_answer_timestamp"], errors="coerce")
    rev_order = (
        reviews.sort_values(["order_id", "review_answer_timestamp", "review_creation_date"])
        .drop_duplicates(subset=["order_id"], keep="last")[["order_id", "review_score"]]
    )

    # Aggregate payments to order grain (no fan-out!)
    pay_order = payments.groupby("order_id", as_index=False).agg(
        payment_total=("payment_value", "sum"),
        payment_rows=("payment_sequential", "count"),
    )

    # Attach customer info to orders (1:1 guaranteed)
    cust_slim = customers[["customer_id", "customer_unique_id", "customer_state", "customer_city"]].copy()
    cust_slim["region"] = cust_slim["customer_state"].map(REGION_MAP).fillna("Other")
    orders = orders.merge(cust_slim, on="customer_id", how="left")
    orders = orders.merge(rev_order, on="order_id", how="left")
    orders = orders.merge(pay_order, on="order_id", how="left")

    # Delivery metrics on delivered orders with valid delivered date
    delivered_valid = (
        (orders["order_status"] == "delivered")
        & orders["order_delivered_customer_date"].notna()
    )
    orders["actual_delivery_days"] = np.where(
        delivered_valid,
        (orders["order_delivered_customer_date"] - orders["order_purchase_timestamp"]).dt.total_seconds() / 86400.0,
        np.nan,
    )
    orders["est_delivery_days"] = np.where(
        delivered_valid,
        (orders["order_estimated_delivery_date"] - orders["order_purchase_timestamp"]).dt.total_seconds() / 86400.0,
        np.nan,
    )
    # Delay in days relative to end-of-estimated day? Olist estimated_delivery_date is 00:00:00;
    # standard Olist convention compares delivered_date vs estimated_delivery_date directly
    orders["delay_days"] = np.where(
        delivered_valid,
        (orders["order_delivered_customer_date"] - orders["order_estimated_delivery_date"]).dt.total_seconds() / 86400.0,
        np.nan,
    )
    orders["is_late"] = np.where(delivered_valid, orders["delay_days"] > 0, np.nan)

    # Enrich order_items with product category & order attributes (no payments/reviews fan-out!)
    items_enriched = items.merge(
        products[["product_id", "category_en"]],
        on="product_id",
        how="left",
    ).merge(
        orders[["order_id", "year_month", "is_complete_month", "order_status",
                "customer_state", "region", "customer_unique_id", "review_score",
                "actual_delivery_days", "est_delivery_days", "delay_days", "is_late"]],
        on="order_id",
        how="left",
    )
    items_enriched["category_en"] = items_enriched["category_en"].fillna("unknown")
    items_enriched["gmv"] = items_enriched["price"] + items_enriched["freight_value"]

    return orders, items, items_enriched, payments, reviews, rev_order, customers, sellers, products


def build_payload():
    orders, items, ie, payments, reviews, rev_order, customers, sellers, products = load_tables()

    # ------------------------------------------------------------------
    # Global KPIs (verified exact figures, zero double counting)
    # ------------------------------------------------------------------
    total_orders = int(len(orders))
    delivered_orders = int((orders["order_status"] == "delivered").sum())
    canceled_orders = int((orders["order_status"] == "canceled").sum())
    unique_customers = int(orders["customer_unique_id"].nunique())
    total_item_rev = float(items["price"].sum())
    total_freight = float(items["freight_value"].sum())
    total_gmv = total_item_rev + total_freight
    total_units = int(len(items))
    orders_with_items = int(items["order_id"].nunique())
    aov_item = total_item_rev / orders_with_items
    aov_gmv = total_gmv / orders_with_items
    total_payment_val = float(payments["payment_value"].sum())
    avg_payment_order = float(orders["payment_total"].dropna().mean())
    avg_review = float(reviews["review_score"].mean())
    avg_review_order_dedup = float(rev_order["review_score"].mean())
    avg_freight = float(items["freight_value"].mean())

    deliv = orders[orders["is_late"].notna()].copy()
    deliv_count = int(len(deliv))
    late_count = int((deliv["is_late"] == True).sum())
    on_time_count = deliv_count - late_count
    on_time_rate = 100.0 * on_time_count / deliv_count
    late_rate = 100.0 * late_count / deliv_count
    avg_delivery_days = float(deliv["actual_delivery_days"].mean())
    median_delivery_days = float(deliv["actual_delivery_days"].median())
    avg_est_days = float(deliv["est_delivery_days"].mean())
    avg_delay_late = float(deliv.loc[deliv["is_late"] == True, "delay_days"].mean())
    avg_delay_all = float(deliv["delay_days"].mean())

    cust_order_counts = orders.groupby("customer_unique_id")["order_id"].nunique()
    repeat_customers = int((cust_order_counts > 1).sum())
    repeat_rate = 100.0 * repeat_customers / unique_customers
    avg_orders_per_cust = total_orders / unique_customers
    avg_cust_ltv_item = total_item_rev / unique_customers

    # Complete months only for MoM/YoY
    comp_orders = orders[orders["is_complete_month"]].copy()
    comp_ie = ie[ie["is_complete_month"]].copy()

    # ------------------------------------------------------------------
    # Compact interactive cube for Page 1 slicers (Month x Region x State x Status x TopCat)
    # ------------------------------------------------------------------
    top_cats_list = ie.groupby("category_en")["price"].sum().nlargest(12).index.tolist()
    ie["cat_group"] = np.where(ie["category_en"].isin(top_cats_list), ie["category_en"], "other_categories")

    cube_items = (
        ie.groupby(["year_month", "customer_state", "region", "order_status", "cat_group"], as_index=False)
        .agg(
            item_rev=("price", "sum"),
            freight=("freight_value", "sum"),
            units=("order_item_id", "count"),
            orders_cnt=("order_id", "nunique"),
        )
    )
    cube_items["item_rev"] = cube_items["item_rev"].round(2)
    cube_items["freight"] = cube_items["freight"].round(2)

    orders_with_items_set = set(items["order_id"].unique())
    orders["has_items"] = orders["order_id"].isin(orders_with_items_set).astype(int)

    # Monthly order-level cube (for exact Order Count, Delivered%, Review Score, Unique Customers when sliced by Date/State/Status)
    cube_orders = (
        orders.groupby(["year_month", "customer_state", "region", "order_status"], as_index=False)
        .agg(
            orders_cnt=("order_id", "nunique"),
            delivered_cnt=("order_status", lambda s: int((s == "delivered").sum())),
            rev_sum=("review_score", "sum"),
            rev_cnt=("review_score", "count"),
            pay_sum=("payment_total", "sum"),
            cust_cnt=("customer_unique_id", "nunique"),
            late_cnt=("is_late", lambda s: int((s == True).sum())),
            deliv_valid_cnt=("is_late", lambda s: int(s.notna().sum())),
            deliv_days_sum=("actual_delivery_days", "sum"),
            with_items_cnt=("has_items", "sum"),
        )
    )
    cube_orders["pay_sum"] = cube_orders["pay_sum"].round(2)
    cube_orders["deliv_days_sum"] = cube_orders["deliv_days_sum"].round(2)

    # ------------------------------------------------------------------
    # Page 1: Executive Overview (default precomputed aggregates)
    # ------------------------------------------------------------------
    monthly_ord = orders.groupby("year_month", as_index=False).agg(
        orders=("order_id", "nunique"),
        delivered=("order_status", lambda s: int((s == "delivered").sum())),
        payments=("payment_total", "sum"),
        avg_review=("review_score", "mean"),
    )
    monthly_it = ie.groupby("year_month", as_index=False).agg(
        item_rev=("price", "sum"),
        freight=("freight_value", "sum"),
        units=("order_item_id", "count"),
    )
    monthly = monthly_ord.merge(monthly_it, on="year_month", how="left").fillna(0).sort_values("year_month")
    monthly["gmv"] = monthly["item_rev"] + monthly["freight"]
    monthly["is_complete"] = monthly["year_month"].between(COMPLETE_START, COMPLETE_END)

    # MoM growth on complete months
    comp_m = monthly[monthly["is_complete"]].copy()
    comp_m["mom_pct"] = comp_m["item_rev"].pct_change() * 100.0
    monthly = monthly.merge(comp_m[["year_month", "mom_pct"]], on="year_month", how="left")

    monthly_records = [
        {
            "ym": r.year_month,
            "orders": int(r.orders),
            "delivered": int(r.delivered),
            "item_rev": round(float(r.item_rev), 2),
            "freight": round(float(r.freight), 2),
            "gmv": round(float(r.gmv), 2),
            "payments": round(float(r.payments), 2),
            "units": int(r.units),
            "avg_review": round(float(r.avg_review), 3) if r.avg_review > 0 else None,
            "mom_pct": round(float(r.mom_pct), 2) if pd.notna(r.mom_pct) else None,
            "complete": bool(r.is_complete),
        }
        for r in monthly.itertuples()
    ]

    # Order status distribution
    status_dist = [
        {"status": k, "orders": int(v), "pct": round(100.0 * v / total_orders, 2)}
        for k, v in orders["order_status"].value_counts().items()
    ]

    # Revenue by Region & State
    state_items = ie.groupby(["customer_state", "region"], as_index=False).agg(
        item_rev=("price", "sum"),
        freight=("freight_value", "sum"),
        units=("order_item_id", "count"),
        orders=("order_id", "nunique"),
    )
    state_deliv = deliv.groupby("customer_state", as_index=False).agg(
        deliv_orders=("order_id", "count"),
        late_orders=("is_late", lambda s: int((s == True).sum())),
        avg_days=("actual_delivery_days", "mean"),
        est_days=("est_delivery_days", "mean"),
        avg_delay=("delay_days", "mean"),
    )
    state_cust = orders.groupby("customer_state", as_index=False).agg(
        unique_customers=("customer_unique_id", "nunique"),
        total_orders=("order_id", "nunique"),
        avg_review=("review_score", "mean"),
    )
    state_df = state_items.merge(state_deliv, on="customer_state", how="left").merge(state_cust, on="customer_state", how="left")
    state_df["late_rate"] = 100.0 * state_df["late_orders"] / state_df["deliv_orders"]
    state_df["freight_pct"] = 100.0 * state_df["freight"] / (state_df["item_rev"] + state_df["freight"])
    state_df = state_df.sort_values("item_rev", ascending=False)

    states_records = [
        {
            "state": r.customer_state,
            "region": r.region,
            "item_rev": round(float(r.item_rev), 2),
            "freight": round(float(r.freight), 2),
            "units": int(r.units),
            "orders": int(r.total_orders),
            "customers": int(r.unique_customers),
            "avg_review": round(float(r.avg_review), 2),
            "deliv_orders": int(r.deliv_orders) if pd.notna(r.deliv_orders) else 0,
            "late_orders": int(r.late_orders) if pd.notna(r.late_orders) else 0,
            "late_rate": round(float(r.late_rate), 2) if pd.notna(r.late_rate) else 0,
            "avg_days": round(float(r.avg_days), 2) if pd.notna(r.avg_days) else 0,
            "est_days": round(float(r.est_days), 2) if pd.notna(r.est_days) else 0,
            "avg_delay": round(float(r.avg_delay), 2) if pd.notna(r.avg_delay) else 0,
            "freight_pct": round(float(r.freight_pct), 2),
        }
        for r in state_df.itertuples()
    ]

    region_df = state_df.groupby("region", as_index=False).agg(
        item_rev=("item_rev", "sum"),
        freight=("freight", "sum"),
        orders=("total_orders", "sum"),
        customers=("unique_customers", "sum"),
        deliv_orders=("deliv_orders", "sum"),
        late_orders=("late_orders", "sum"),
    ).sort_values("item_rev", ascending=False)
    regions_records = [
        {
            "region": r.region,
            "item_rev": round(float(r.item_rev), 2),
            "freight": round(float(r.freight), 2),
            "orders": int(r.orders),
            "customers": int(r.customers),
            "pct_rev": round(100.0 * r.item_rev / total_item_rev, 2),
            "late_rate": round(100.0 * r.late_orders / r.deliv_orders, 2) if r.deliv_orders else 0,
        }
        for r in region_df.itertuples()
    ]

    # ------------------------------------------------------------------
    # Page 2: Sales & Product Performance
    # ------------------------------------------------------------------
    cat_df = ie.groupby("category_en", as_index=False).agg(
        item_rev=("price", "sum"),
        freight=("freight_value", "sum"),
        units=("order_item_id", "count"),
        orders=("order_id", "nunique"),
        avg_price=("price", "mean"),
        avg_freight=("freight_value", "mean"),
        avg_review=("review_score", "mean"),
        deliv_valid=("is_late", lambda s: int(s.notna().sum())),
        late_cnt=("is_late", lambda s: int((s == True).sum())),
    ).sort_values("item_rev", ascending=False)
    cat_df["pct_rev"] = 100.0 * cat_df["item_rev"] / total_item_rev
    cat_df["cum_pct"] = cat_df["pct_rev"].cumsum()
    cat_df["freight_burden_pct"] = 100.0 * cat_df["freight"] / (cat_df["item_rev"] + cat_df["freight"])
    cat_df["late_rate"] = np.where(cat_df["deliv_valid"] > 0, 100.0 * cat_df["late_cnt"] / cat_df["deliv_valid"], np.nan)

    cats_records = [
        {
            "category": r.category_en,
            "item_rev": round(float(r.item_rev), 2),
            "freight": round(float(r.freight), 2),
            "units": int(r.units),
            "orders": int(r.orders),
            "avg_price": round(float(r.avg_price), 2),
            "avg_freight": round(float(r.avg_freight), 2),
            "freight_burden_pct": round(float(r.freight_burden_pct), 2),
            "pct_rev": round(float(r.pct_rev), 2),
            "cum_pct": round(float(r.cum_pct), 2),
            "avg_review": round(float(r.avg_review), 2) if pd.notna(r.avg_review) else None,
            "deliv_valid": int(r.deliv_valid),
            "late_rate": round(float(r.late_rate), 2) if pd.notna(r.late_rate) else None,
        }
        for r in cat_df.itertuples()
    ]

    # Top 10 products
    prod_df = (
        ie.groupby(["product_id", "category_en"], as_index=False)
        .agg(item_rev=("price", "sum"), units=("order_item_id", "count"), orders=("order_id", "nunique"), avg_price=("price", "mean"))
        .sort_values("item_rev", ascending=False)
        .head(10)
    )
    top_products = [
        {
            "product_id": r.product_id[:10] + "…",
            "full_id": r.product_id,
            "category": r.category_en,
            "item_rev": round(float(r.item_rev), 2),
            "units": int(r.units),
            "orders": int(r.orders),
            "avg_price": round(float(r.avg_price), 2),
        }
        for r in prod_df.itertuples()
    ]

    # Monthly trend for top 5 categories (complete months)
    top5_cats = cat_df["category_en"].head(5).tolist()
    cat_monthly = (
        comp_ie[comp_ie["category_en"].isin(top5_cats)]
        .groupby(["year_month", "category_en"], as_index=False)["price"]
        .sum()
    )
    comp_months_list = sorted(comp_orders["year_month"].unique().tolist())
    top5_monthly_series = {}
    for c in top5_cats:
        sub = cat_monthly[cat_monthly["category_en"] == c].set_index("year_month")["price"]
        top5_monthly_series[c] = [round(float(sub.get(m, 0.0)), 2) for m in comp_months_list]

    # How many categories drive 80% of revenue
    cats_for_80 = int((cat_df["cum_pct"] <= 80.0).sum()) + 1

    # Complete-month YoY 2018-01..08 vs 2017-01..08
    yoy_2017 = comp_m[comp_m["year_month"].between("2017-01", "2017-08")]["item_rev"].sum()
    yoy_2018 = comp_m[comp_m["year_month"].between("2018-01", "2018-08")]["item_rev"].sum()
    yoy_growth_pct = 100.0 * (yoy_2018 - yoy_2017) / yoy_2017

    # ------------------------------------------------------------------
    # Page 3: Customer Intelligence (RFM + Cohorts)
    # ------------------------------------------------------------------
    # Frequency distribution
    freq_dist = cust_order_counts.value_counts().sort_index()
    freq_buckets = [
        {"label": "1 order", "customers": int(freq_dist.get(1, 0))},
        {"label": "2 orders", "customers": int(freq_dist.get(2, 0))},
        {"label": "3 orders", "customers": int(freq_dist.get(3, 0))},
        {"label": "4+ orders", "customers": int(freq_dist[freq_dist.index >= 4].sum())},
    ]

    # RFM at customer_unique_id grain (using delivered + non-canceled orders with items)
    ref_date = orders["order_purchase_timestamp"].max() + pd.Timedelta(days=1)
    ord_val = ie.groupby("order_id", as_index=False)["price"].sum().rename(columns={"price": "item_rev"})
    rfm_base = orders.merge(ord_val, on="order_id", how="inner")
    rfm_base = rfm_base[rfm_base["order_status"].isin(["delivered", "shipped", "invoiced", "processing", "approved"])]
    rfm = rfm_base.groupby("customer_unique_id", as_index=False).agg(
        last_purchase=("order_purchase_timestamp", "max"),
        frequency=("order_id", "nunique"),
        monetary=("item_rev", "sum"),
    )
    rfm["recency"] = (ref_date - rfm["last_purchase"]).dt.days

    # Transparent quintile scoring:
    # R: 5 = most recent, 1 = oldest (qcut)
    rfm["r_score"] = pd.qcut(rfm["recency"], 5, labels=[5, 4, 3, 2, 1]).astype(int)
    # M: 5 = highest spend, 1 = lowest spend (qcut)
    rfm["m_score"] = pd.qcut(rfm["monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    # F: explicit transparent rules (because ~97% have frequency == 1!)
    rfm["f_score"] = np.select(
        [rfm["frequency"] >= 3, rfm["frequency"] == 2],
        [5, 4],
        default=1,
    )

    def segment_rfm(row):
        r, f, m = row["r_score"], row["f_score"], row["m_score"]
        if f >= 4 and r >= 4 and m >= 4:
            return "Champions"
        if f >= 4 and r >= 3:
            return "Loyal Repeaters"
        if f >= 4 and r <= 2:
            return "At-Risk Repeaters"
        if r >= 4 and m >= 4:
            return "High-Value Recent"
        if r >= 4:
            return "New / Recent"
        if r == 3 and m >= 4:
            return "Needs Attention (High Spend)"
        if r <= 2 and m >= 4:
            return "Hibernating High-Value"
        return "Low-Engagement / One-Time"

    rfm["segment"] = rfm.apply(segment_rfm, axis=1)
    rfm_summary = (
        rfm.groupby("segment", as_index=False)
        .agg(
            customers=("customer_unique_id", "count"),
            revenue=("monetary", "sum"),
            avg_recency=("recency", "mean"),
            avg_freq=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
        )
        .sort_values("revenue", ascending=False)
    )
    total_rfm_cust = int(len(rfm))
    total_rfm_rev = float(rfm["monetary"].sum())
    rfm_records = [
        {
            "segment": r.segment,
            "customers": int(r.customers),
            "pct_customers": round(100.0 * r.customers / total_rfm_cust, 2),
            "revenue": round(float(r.revenue), 2),
            "pct_revenue": round(100.0 * r.revenue / total_rfm_rev, 2),
            "avg_recency": round(float(r.avg_recency), 1),
            "avg_freq": round(float(r.avg_freq), 2),
            "avg_monetary": round(float(r.avg_monetary), 2),
        }
        for r in rfm_summary.itertuples()
    ]

    # Monthly Cohort Retention (complete months 2017-01 to 2018-08; show first 12 cohorts x months 0..6)
    coh_df = comp_orders[["customer_unique_id", "year_month"]].drop_duplicates().copy()
    coh_df["order_period"] = pd.PeriodIndex(coh_df["year_month"], freq="M")
    coh_df["cohort"] = coh_df.groupby("customer_unique_id")["order_period"].transform("min")
    coh_df["month_idx"] = (coh_df["order_period"] - coh_df["cohort"]).apply(lambda p: p.n)
    coh_piv = coh_df.groupby(["cohort", "month_idx"])["customer_unique_id"].nunique().unstack(fill_value=0)
    cohort_rows = []
    for c_period in sorted(coh_piv.index)[:14]:  # 2017-01 .. 2018-02 (enough follow-up)
        base = int(coh_piv.loc[c_period, 0])
        rates = []
        for idx in range(0, 7):
            if idx in coh_piv.columns and (c_period + idx) <= pd.Period(COMPLETE_END, freq="M"):
                rates.append(round(100.0 * int(coh_piv.loc[c_period, idx]) / base, 2))
            else:
                rates.append(None)
        cohort_rows.append({"cohort": str(c_period), "size": base, "rates": rates})

    # ------------------------------------------------------------------
    # Page 4: Delivery & Operational Performance
    # ------------------------------------------------------------------
    deliv["ym"] = deliv["year_month"]
    deliv_monthly = (
        deliv[deliv["is_complete_month"]]
        .groupby("ym", as_index=False)
        .agg(
            delivered=("order_id", "count"),
            late=("is_late", lambda s: int((s == True).sum())),
            avg_actual=("actual_delivery_days", "mean"),
            avg_est=("est_delivery_days", "mean"),
            avg_delay=("delay_days", "mean"),
        )
        .sort_values("ym")
    )
    deliv_monthly_records = [
        {
            "ym": r.ym,
            "delivered": int(r.delivered),
            "late": int(r.late),
            "late_rate": round(100.0 * r.late / r.delivered, 2),
            "avg_actual": round(float(r.avg_actual), 2),
            "avg_est": round(float(r.avg_est), 2),
            "avg_delay": round(float(r.avg_delay), 2),
        }
        for r in deliv_monthly.itertuples()
    ]

    # Review score vs Delivery delay bucket (delivered orders with review)
    dr = deliv[deliv["review_score"].notna()].copy()
    bins = [-999, -10, -3, 0, 3, 7, 14, 9999]
    labels = ["10+ days early", "3–10 days early", "0–3 days early", "0–3 days late", "3–7 days late", "7–14 days late", "14+ days late"]
    dr["delay_bucket"] = pd.cut(dr["delay_days"], bins=bins, labels=labels, right=True)
    dr_agg = dr.groupby("delay_bucket", observed=False, as_index=False).agg(
        orders=("order_id", "count"),
        avg_review=("review_score", "mean"),
        pct_1star=("review_score", lambda s: 100.0 * (s == 1).mean()),
    )
    delay_vs_review = [
        {
            "bucket": str(r.delay_bucket),
            "orders": int(r.orders),
            "avg_review": round(float(r.avg_review), 2),
            "pct_1star": round(float(r.pct_1star), 2),
        }
        for r in dr_agg.itertuples()
    ]

    # ------------------------------------------------------------------
    # Page 5: Payment & Customer Satisfaction
    # ------------------------------------------------------------------
    pay_method = (
        payments.groupby("payment_type", as_index=False)
        .agg(
            rows=("order_id", "count"),
            orders=("order_id", "nunique"),
            value=("payment_value", "sum"),
            avg_value=("payment_value", "mean"),
            avg_inst=("payment_installments", "mean"),
        )
        .sort_values("value", ascending=False)
    )
    pay_methods_records = [
        {
            "method": r.payment_type,
            "rows": int(r.rows),
            "orders": int(r.orders),
            "value": round(float(r.value), 2),
            "pct_value": round(100.0 * r.value / total_payment_val, 2),
            "pct_rows": round(100.0 * r.rows / len(payments), 2),
            "avg_value": round(float(r.avg_value), 2),
            "avg_inst": round(float(r.avg_inst), 2),
        }
        for r in pay_method.itertuples()
    ]

    # Installments distribution (credit_card, excluding 0 anomaly note)
    cc_inst = payments[(payments["payment_type"] == "credit_card") & (payments["payment_installments"] >= 1)].copy()
    cc_inst["inst_grp"] = np.where(cc_inst["payment_installments"] >= 12, "12+", cc_inst["payment_installments"].astype(int).astype(str))
    inst_order = [str(i) for i in range(1, 12)] + ["12+"]
    inst_agg = cc_inst.groupby("inst_grp", as_index=False).agg(
        count=("order_id", "count"),
        avg_val=("payment_value", "mean"),
        total_val=("payment_value", "sum"),
    )
    inst_map = {r.inst_grp: r for r in inst_agg.itertuples()}
    installments_records = [
        {
            "installments": k,
            "count": int(inst_map[k].count) if k in inst_map else 0,
            "avg_value": round(float(inst_map[k].avg_val), 2) if k in inst_map else 0,
            "total_value": round(float(inst_map[k].total_val), 2) if k in inst_map else 0,
        }
        for k in inst_order
    ]

    # Review score distribution (all 99,224 rows)
    rev_dist_records = [
        {"score": int(k), "count": int(v), "pct": round(100.0 * v / len(reviews), 2)}
        for k, v in reviews["review_score"].value_counts().sort_index().items()
    ]

    # Review scores by delivery performance status (on-time, late, not delivered)
    def deliv_perf_label(row):
        if row["order_status"] != "delivered":
            return f"Not Delivered ({row['order_status']})"
        if pd.isna(row["is_late"]):
            return "Delivered (No Date)"
        return "Late Delivery" if row["is_late"] else "On-Time Delivery"

    orders["perf_group"] = np.where(
        orders["order_status"] != "delivered", "Not Delivered",
        np.where(orders["is_late"].isna(), "Delivered (No Date)",
                 np.where(orders["is_late"] == True, "Late Delivery", "On-Time Delivery"))
    )
    perf_rev = (
        orders[orders["review_score"].notna()]
        .groupby("perf_group", as_index=False)
        .agg(
            orders=("order_id", "count"),
            avg_review=("review_score", "mean"),
            pct_5=("review_score", lambda s: 100.0 * (s == 5).mean()),
            pct_1=("review_score", lambda s: 100.0 * (s == 1).mean()),
        )
    )
    perf_order = ["On-Time Delivery", "Late Delivery", "Not Delivered", "Delivered (No Date)"]
    perf_map = {r.perf_group: r for r in perf_rev.itertuples()}
    review_by_perf = [
        {
            "group": g,
            "orders": int(perf_map[g].orders),
            "avg_review": round(float(perf_map[g].avg_review), 2),
            "pct_5": round(float(perf_map[g].pct_5), 2),
            "pct_1": round(float(perf_map[g].pct_1), 2),
        }
        for g in perf_order if g in perf_map
    ]

    # Top/Bottom 10 categories by avg review (min 100 reviewed items)
    cat_rev_valid = cat_df[cat_df["deliv_valid"] >= 100].copy()
    late_by_cat_top = [
        {
            "category": r.category_en,
            "deliv_valid": int(r.deliv_valid),
            "late_rate": round(float(r.late_rate), 2),
            "avg_review": round(float(r.avg_review), 2) if pd.notna(r.avg_review) else None,
            "freight_burden_pct": round(float(r.freight_burden_pct), 2),
        }
        for r in cat_rev_valid.sort_values("late_rate", ascending=False).head(12).itertuples()
    ]

    payload = {
        "meta": {
            "complete_start": COMPLETE_START,
            "complete_end": COMPLETE_END,
            "date_min": str(orders["order_purchase_timestamp"].min().date()),
            "date_max": str(orders["order_purchase_timestamp"].max().date()),
            "dataset_orders": total_orders,
            "currency": "BRL (R$)",
        },
        "kpis": {
            "total_item_rev": round(total_item_rev, 2),
            "total_freight": round(total_freight, 2),
            "total_gmv": round(total_gmv, 2),
            "total_payment_val": round(total_payment_val, 2),
            "reconcile_diff": round(total_payment_val - total_gmv, 2),
            "total_orders": total_orders,
            "orders_with_items": orders_with_items,
            "delivered_orders": delivered_orders,
            "delivered_pct": round(100.0 * delivered_orders / total_orders, 2),
            "canceled_orders": canceled_orders,
            "unique_customers": unique_customers,
            "total_units": total_units,
            "aov_item": round(aov_item, 2),
            "aov_gmv": round(aov_gmv, 2),
            "avg_payment_order": round(avg_payment_order, 2),
            "avg_review": round(avg_review, 2),
            "avg_review_order_dedup": round(avg_review_order_dedup, 2),
            "avg_freight": round(avg_freight, 2),
            "repeat_customers": repeat_customers,
            "repeat_rate": round(repeat_rate, 2),
            "avg_orders_per_cust": round(avg_orders_per_cust, 3),
            "avg_cust_ltv_item": round(avg_cust_ltv_item, 2),
            "deliv_valid_count": deliv_count,
            "on_time_count": on_time_count,
            "late_count": late_count,
            "on_time_rate": round(on_time_rate, 2),
            "late_rate": round(late_rate, 2),
            "avg_delivery_days": round(avg_delivery_days, 2),
            "median_delivery_days": round(median_delivery_days, 2),
            "avg_est_days": round(avg_est_days, 2),
            "avg_delay_late": round(avg_delay_late, 2),
            "avg_delay_all": round(avg_delay_all, 2),
            "yoy_2017_jan_aug": round(float(yoy_2017), 2),
            "yoy_2018_jan_aug": round(float(yoy_2018), 2),
            "yoy_growth_pct": round(float(yoy_growth_pct), 2),
            "total_categories": int(len(cat_df)),
            "cats_for_80pct": cats_for_80,
            "popular_payment_method": pay_methods_records[0]["method"],
        },
        "monthly": monthly_records,
        "status_dist": status_dist,
        "regions": regions_records,
        "states": states_records,
        "categories": cats_records,
        "top_products": top_products,
        "top5_monthly": {"months": comp_months_list, "series": top5_monthly_series},
        "freq_buckets": freq_buckets,
        "rfm": rfm_records,
        "cohorts": cohort_rows,
        "delivery_monthly": deliv_monthly_records,
        "delay_vs_review": delay_vs_review,
        "late_by_category": late_by_cat_top,
        "payment_methods": pay_methods_records,
        "installments": installments_records,
        "review_dist": rev_dist_records,
        "review_by_perf": review_by_perf,
        "slicer_options": {
            "months": sorted(orders["year_month"].unique().tolist()),
            "states": sorted(orders["customer_state"].dropna().unique().tolist()),
            "statuses": [r["status"] for r in status_dist],
            "cat_groups": top_cats_list + ["other_categories"],
        },
        "cube_items": cube_items.values.tolist(),
        "cube_items_cols": list(cube_items.columns),
        "cube_orders": cube_orders.values.tolist(),
        "cube_orders_cols": list(cube_orders.columns),
    }

    out_json = PROC_DIR / "dashboard_data.json"
    out_json.write_text(json.dumps(payload), encoding="utf-8")

    out_js = DASH_DIR / "data.js"
    out_js.write_text("window.DASHBOARD_DATA = " + json.dumps(payload) + ";\n", encoding="utf-8")

    print(f"Wrote {out_json} ({out_json.stat().st_size:,} bytes)")
    print(f"Wrote {out_js} ({out_js.stat().st_size:,} bytes)")
    print("KPI Snapshot:", json.dumps(payload["kpis"], indent=2))


if __name__ == "__main__":
    build_payload()
