"""Compute exact statistical associations & concentration metrics for Phases 4 & 7."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

STAR = Path(__file__).resolve().parent.parent / "data" / "processed" / "star_schema"

orders = pd.read_csv(STAR / "FACT_ORDERS.csv")
items = pd.read_csv(STAR / "FACT_ORDER_ITEMS.csv")
payments = pd.read_csv(STAR / "FACT_PAYMENTS.csv")
reviews = pd.read_csv(STAR / "FACT_REVIEWS.csv")
products = pd.read_csv(STAR / "DIM_PRODUCTS.csv")
sellers = pd.read_csv(STAR / "DIM_SELLERS.csv")
customers = pd.read_csv(STAR / "DIM_CUSTOMERS.csv")

# Latest review per order
rev_dedup = reviews[reviews["is_latest_for_order"] == True][["order_id", "review_score"]]
deliv = orders[orders["is_delivered_valid"] == True].merge(rev_dedup, on="order_id", how="inner")

# Correlations (Spearman & Pearson)
r_delay_rev_spearman = float(deliv["delivery_delay_days"].corr(deliv["review_score"], method="spearman"))
r_delay_rev_pearson = float(deliv["delivery_delay_days"].corr(deliv["review_score"], method="pearson"))
r_actual_rev_spearman = float(deliv["actual_delivery_days"].corr(deliv["review_score"], method="spearman"))

# Late vs On-time review mean, median, 1-star %
late = deliv[deliv["is_late_delivery"] == True]["review_score"]
ontime = deliv[deliv["is_late_delivery"] == False]["review_score"]

# Optional scipy exact p-values
pvals = {}
try:
    from scipy import stats
    u_stat, u_p = stats.mannwhitneyu(ontime, late, alternative="two-sided")
    rho_d, p_d = stats.spearmanr(deliv["delivery_delay_days"], deliv["review_score"])
    pvals = {
        "mann_whitney_ontime_vs_late_u": float(u_stat),
        "mann_whitney_p": float(u_p),
        "spearman_delay_review_p": float(p_d),
    }
    # Check weight vs freight correlation
    iw = items.merge(products[["product_id", "product_weight_g", "volume_cm3"]], on="product_id", how="left")
    iw_valid = iw[iw["product_weight_g"].notna() & (iw["product_weight_g"] > 0)]
    r_wf_s, p_wf_s = stats.spearmanr(iw_valid["product_weight_g"], iw_valid["freight_value"])
    pvals["spearman_weight_freight_p"] = float(p_wf_s)
    r_weight_freight = float(r_wf_s)
    # Price vs freight Spearman
    r_pf_s, p_pf_s = stats.spearmanr(items["price"], items["freight_value"])
    pvals["spearman_price_freight_p"] = float(p_pf_s)
    r_price_freight = float(r_pf_s)
except Exception as e:
    pvals = {"scipy_note": str(e)}
    iw = items.merge(products[["product_id", "product_weight_g", "volume_cm3"]], on="product_id", how="left")
    iw_valid = iw[iw["product_weight_g"].notna() & (iw["product_weight_g"] > 0)]
    r_weight_freight = float(iw_valid["product_weight_g"].corr(iw_valid["freight_value"], method="spearman"))
    r_price_freight = float(items["price"].corr(items["freight_value"], method="spearman"))

# Seller Pareto concentration
sell_rev = items.groupby("seller_id")["price"].sum().sort_values(ascending=False)
sell_cum = 100.0 * sell_rev.cumsum() / sell_rev.sum()
sellers_total = int(len(sell_rev))
sellers_for_80 = int((sell_cum <= 80.0).sum()) + 1
sellers_top10pct = max(1, int(round(0.10 * sellers_total)))
top10pct_share = float(100.0 * sell_rev.head(sellers_top10pct).sum() / sell_rev.sum())
top20pct_share = float(100.0 * sell_rev.head(int(round(0.20 * sellers_total))).sum() / sell_rev.sum())
top10_sellers_share = float(100.0 * sell_rev.head(10).sum() / sell_rev.sum())

# Category Pareto
cat_rev = items.merge(products[["product_id", "product_category_en"]], on="product_id").groupby("product_category_en")["price"].sum().sort_values(ascending=False)
cat_cum = 100.0 * cat_rev.cumsum() / cat_rev.sum()
cats_for_80 = int((cat_cum <= 80.0).sum()) + 1
cats_for_50 = int((cat_cum <= 50.0).sum()) + 1

# Installments vs payment_value Spearman (credit card, valid installments)
cc = payments[(payments["payment_type"] == "credit_card") & (payments["is_installment_anomaly"] == False)]
r_inst_val = float(cc["payment_installments"].corr(cc["payment_value"], method="spearman"))

# Median review score & IQR for on-time vs late
out = {
    "delivery_vs_review": {
        "n_delivered_reviewed": int(len(deliv)),
        "spearman_delay_vs_review": round(r_delay_rev_spearman, 4),
        "pearson_delay_vs_review": round(r_delay_rev_pearson, 4),
        "spearman_actual_days_vs_review": round(r_actual_rev_spearman, 4),
        "ontime_n": int(len(ontime)),
        "ontime_mean": round(float(ontime.mean()), 2),
        "ontime_median": float(ontime.median()),
        "ontime_pct_1star": round(float(100.0 * (ontime == 1).mean()), 2),
        "late_n": int(len(late)),
        "late_mean": round(float(late.mean()), 2),
        "late_median": float(late.median()),
        "late_pct_1star": round(float(100.0 * (late == 1).mean()), 2),
        "mean_gap_ontime_minus_late": round(float(ontime.mean() - late.mean()), 2),
    },
    "freight_and_installments_spearman": {
        "weight_vs_freight_spearman": round(r_weight_freight, 4),
        "price_vs_freight_spearman": round(r_price_freight, 4),
        "cc_installments_vs_payment_value_spearman": round(r_inst_val, 4),
    },
    "seller_concentration": {
        "active_sellers": sellers_total,
        "sellers_for_80pct_rev": sellers_for_80,
        "sellers_for_80pct_share_of_sellers": round(100.0 * sellers_for_80 / sellers_total, 2),
        "top_10pct_sellers_count": sellers_top10pct,
        "top_10pct_sellers_rev_share": round(top10pct_share, 2),
        "top_20pct_sellers_rev_share": round(top20pct_share, 2),
        "top_10_sellers_rev_share": round(top10_sellers_share, 2),
    },
    "category_concentration": {
        "total_categories": int(len(cat_rev)),
        "cats_for_50pct_rev": cats_for_50,
        "cats_for_80pct_rev": cats_for_80,
    },
    "p_values": pvals,
}

# Print summary cleanly (no giant file written)
print(json.dumps(out, indent=2))
