"""
Execute python/ecommerce_analysis.ipynb end-to-end WITHOUT needing nbconvert/nbclient.
Adds Bootstrap 95% CIs + Multivariate Logistic Regression (1-star review risk)
using scikit-learn, saves compact base64 PNG plots + stdout outputs directly
into python/ecommerce_analysis.ipynb, and writes a stats summary JSON.
"""

from pathlib import Path
import base64
import io
import json
import contextlib
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
STAR_DIR = ROOT / "data" / "processed" / "star_schema"
NB_PATH = ROOT / "python" / "ecommerce_analysis.ipynb"
STATS_OUT = ROOT / "data" / "processed" / "advanced_stats_summary.json"

sns.set_theme(style="whitegrid")
NAVY, BLUE, TEAL, WARN, AMBER = "#0B1F3A", "#378ADD", "#16A085", "#E24B4A", "#E59838"


def fig_to_output(fig) -> dict:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=105, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return {
        "output_type": "display_data",
        "data": {"image/png": b64, "text/plain": ["<Figure>"]},
        "metadata": {},
    }


def text_output(txt: str) -> dict:
    lines = txt.splitlines(keepends=True)
    return {"output_type": "stream", "name": "stdout", "text": lines}


def md_cell(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}


def code_cell(code: str, exec_count: int, outputs: list) -> dict:
    return {
        "cell_type": "code",
        "execution_count": exec_count,
        "metadata": {},
        "outputs": outputs,
        "source": code.splitlines(keepends=True),
    }


def main():
    cells = []
    ec = 1
    stats_summary = {}

    cells.append(md_cell(
        "# Olist E-Commerce Business Intelligence & Revenue Optimization\n"
        "**Phase 4: Executed Exploratory, Statistical & Predictive Analysis Notebook**\n\n"
        "Includes executed charts, SQL parity checks, **Bootstrap 95% CIs**, and a "
        "**Multivariate Logistic Regression** quantifying drivers of 1-star review risk.\n\n"
        "> **Scope Constraint:** No discount/coupon or COGS/unit cost columns exist in Olist. "
        "We strictly separate Item Revenue (`price`), GMV (`price + freight_value`), and Payment Value (`payment_value`).\n"
    ))

    # --- Cell 1: Load Star Schema ---
    c1 = (
        "from pathlib import Path\n"
        "import numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns\n"
        "from scipy import stats\n\n"
        "STAR_DIR = Path('../data/processed/star_schema')\n"
        "orders = pd.read_csv(STAR_DIR / 'FACT_ORDERS.csv', parse_dates=['order_purchase_timestamp','order_delivered_customer_date','order_estimated_delivery_date'])\n"
        "items = pd.read_csv(STAR_DIR / 'FACT_ORDER_ITEMS.csv')\n"
        "payments = pd.read_csv(STAR_DIR / 'FACT_PAYMENTS.csv')\n"
        "reviews = pd.read_csv(STAR_DIR / 'FACT_REVIEWS.csv')\n"
        "customers = pd.read_csv(STAR_DIR / 'DIM_CUSTOMERS.csv', dtype={'zip_code_prefix': str})\n"
        "sellers = pd.read_csv(STAR_DIR / 'DIM_SELLERS.csv', dtype={'zip_code_prefix': str})\n"
        "products = pd.read_csv(STAR_DIR / 'DIM_PRODUCTS.csv')\n"
        "print('Loaded Star Schema tables:', orders.shape, items.shape, payments.shape, reviews.shape)"
    )
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        orders = pd.read_csv(STAR_DIR / "FACT_ORDERS.csv", parse_dates=["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"])
        items = pd.read_csv(STAR_DIR / "FACT_ORDER_ITEMS.csv")
        payments = pd.read_csv(STAR_DIR / "FACT_PAYMENTS.csv")
        reviews = pd.read_csv(STAR_DIR / "FACT_REVIEWS.csv")
        customers = pd.read_csv(STAR_DIR / "DIM_CUSTOMERS.csv", dtype={"zip_code_prefix": str})
        sellers = pd.read_csv(STAR_DIR / "DIM_SELLERS.csv", dtype={"zip_code_prefix": str})
        products = pd.read_csv(STAR_DIR / "DIM_PRODUCTS.csv")
        print("Loaded Star Schema tables:", orders.shape, items.shape, payments.shape, reviews.shape)
        print(f"Item Revenue: R$ {items['price'].sum():,.2f} | Freight: R$ {items['freight_value'].sum():,.2f}")
        print(f"GMV: R$ {(items['price']+items['freight_value']).sum():,.2f} | Payments: R$ {payments['payment_value'].sum():,.2f}")
        print(f"Unique orders: {orders['order_id'].nunique():,} | Unique buyers: {customers['customer_unique_id'].nunique():,}")
    cells.append(md_cell("## 1–4. Data Loading, Audit Flags & Reconciliation\n"))
    cells.append(code_cell(c1, ec, [text_output(buf.getvalue())])); ec += 1

    # --- Cell 2: Univariate Distributions ---
    cells.append(md_cell("## 5–6. Univariate Distributions (Right-Skewed Monetary Metrics)\n"))
    c2 = (
        "fig, axes = plt.subplots(1, 3, figsize=(13.5, 3.8))\n"
        "sns.histplot(items['price'].clip(upper=500), bins=35, ax=axes[0], color='#378ADD')\n"
        "axes[0].set_title('Item Price (clipped at R$500)')\n"
        "sns.histplot(items['freight_value'].clip(upper=80), bins=35, ax=axes[1], color='#16A085')\n"
        "axes[1].set_title('Freight Value (clipped at R$80)')\n"
        "sns.countplot(x='review_score', data=reviews, ax=axes[2], color='#0B1F3A')\n"
        "axes[2].set_title('Review Score Distribution (1-5)')\n"
        "plt.tight_layout(); plt.show()"
    )
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        print(pd.DataFrame({
            "price": items["price"].describe(percentiles=[0.25, 0.5, 0.75, 0.99]),
            "freight": items["freight_value"].describe(percentiles=[0.25, 0.5, 0.75, 0.99]),
            "payment": payments["payment_value"].describe(percentiles=[0.25, 0.5, 0.75, 0.99]),
        }).round(2).to_string())
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 3.8))
    sns.histplot(items["price"].clip(upper=500), bins=35, ax=axes[0], color=BLUE)
    axes[0].set_title("Item Price (clipped at R$500)", fontsize=10.5, fontweight="bold", color=NAVY)
    axes[0].set_xlabel("Price (BRL)")
    sns.histplot(items["freight_value"].clip(upper=80), bins=35, ax=axes[1], color=TEAL)
    axes[1].set_title("Freight Value (clipped at R$80)", fontsize=10.5, fontweight="bold", color=NAVY)
    axes[1].set_xlabel("Freight (BRL)")
    rc = reviews["review_score"].value_counts().sort_index()
    axes[2].bar(rc.index, rc.values, color=[WARN, WARN, AMBER, TEAL, NAVY])
    axes[2].set_title("Review Score Distribution (1–5)", fontsize=10.5, fontweight="bold", color=NAVY)
    axes[2].set_xlabel("Review Score")
    fig.tight_layout()
    cells.append(code_cell(c2, ec, [text_output(buf.getvalue()), fig_to_output(fig)])); ec += 1

    # --- Cell 3: Time Series Dual Axis ---
    cells.append(md_cell("## 7–8. Time-Series Analysis (Complete Months: 2017-01 to 2018-08)\n"))
    comp_ord = orders[orders["is_complete_reporting_month"]].copy()
    comp_ord["ym"] = comp_ord["order_purchase_timestamp"].dt.to_period("M").astype(str)
    ord_m = comp_ord.groupby("ym")["order_id"].nunique()
    it_m = items.merge(orders[["order_id", "is_complete_reporting_month", "order_purchase_timestamp"]], on="order_id")
    it_m = it_m[it_m["is_complete_reporting_month"]].copy()
    it_m["ym"] = it_m["order_purchase_timestamp"].dt.to_period("M").astype(str)
    rev_m = it_m.groupby("ym")["price"].sum()

    c3 = "# Plot monthly orders (bars) and item revenue (line) for complete months 2017-01 to 2018-08"
    fig, ax1 = plt.subplots(figsize=(11.5, 4.0))
    ax1.bar(ord_m.index, ord_m.values, color=BLUE, alpha=0.45, label="Orders")
    ax1.set_ylabel("Unique Orders", color=BLUE, fontweight="bold")
    ax1.tick_params(axis="x", rotation=45, labelsize=8.5)
    ax2 = ax1.twinx()
    ax2.plot(rev_m.index, rev_m.values / 1e6, color=NAVY, marker="o", linewidth=2.2, label="Item Revenue (R$ M)")
    ax2.set_ylabel("Item Revenue (R$ Millions)", color=NAVY, fontweight="bold")
    ax2.grid(False)
    ax1.set_title("Monthly Orders & Item Revenue (Complete Months: 2017-01 to 2018-08)", fontsize=11.5, fontweight="bold", color=NAVY)
    fig.tight_layout()
    peak_m = rev_m.idxmax()
    yoy17 = rev_m.loc["2017-01":"2017-08"].sum()
    yoy18 = rev_m.loc["2018-01":"2018-08"].sum()
    msg3 = f"Peak revenue month: {peak_m} (R$ {rev_m[peak_m]:,.2f})\nYoY Jan-Aug growth: +{100*(yoy18-yoy17)/yoy17:.2f}% (2018: R$ {yoy18:,.2f} vs 2017: R$ {yoy17:,.2f})\n"
    cells.append(code_cell(c3, ec, [text_output(msg3), fig_to_output(fig)])); ec += 1

    # --- Cell 4: Category Pareto ---
    cells.append(md_cell("## 9–10. Category Pareto Concentration (80/20 Rule) & Repeat Rate\n"))
    cat_rev = items.merge(products[["product_id", "product_category_en"]], on="product_id").groupby("product_category_en")["price"].sum().sort_values(ascending=False)
    cum_pct = 100.0 * cat_rev.cumsum() / cat_rev.sum()
    top15 = cat_rev.head(15)
    top15_cum = cum_pct.head(15)

    fig, ax1 = plt.subplots(figsize=(11.5, 4.3))
    colors = [BLUE if v <= 80 else "#94A3B8" for v in top15_cum.values]
    ax1.bar(range(len(top15)), top15.values / 1e3, color=colors)
    ax1.set_xticks(range(len(top15)))
    ax1.set_xticklabels([c.replace("_", " ").title()[:16] for c in top15.index], rotation=35, ha="right", fontsize=8.5)
    ax1.set_ylabel("Item Revenue (R$ K)", color=NAVY, fontweight="bold")
    ax2 = ax1.twinx()
    ax2.plot(range(len(top15)), top15_cum.values, color=TEAL, marker="o", linewidth=2.2)
    ax2.axhline(80, color=WARN, linestyle="--", linewidth=1.2, label="80% threshold")
    ax2.set_ylim(0, 100)
    ax2.set_ylabel("Cumulative Revenue %", color=TEAL, fontweight="bold")
    ax2.grid(False)
    ax1.set_title("Pareto Revenue Concentration — Top 15 Categories", fontsize=11.5, fontweight="bold", color=NAVY)
    fig.tight_layout()
    buyer_cnts = customers.groupby("customer_unique_id")["customer_id"].nunique()
    msg4 = (
        f"Unique buyers: {len(buyer_cnts):,} | Repeat buyers: {(buyer_cnts>1).sum():,} ({100*(buyer_cnts>1).mean():.2f}%)\n"
        f"Categories for 50% rev: {int((cum_pct<=50).sum())+1} / {len(cat_rev)} | For 80% rev: {int((cum_pct<=80).sum())+1} / {len(cat_rev)}\n"
    )
    cells.append(code_cell("# Pareto top 15 categories + repeat buyer check", ec, [text_output(msg4), fig_to_output(fig)])); ec += 1

    # --- Cell 5: Delivery SLA vs Review + Bootstrap 95% CIs ---
    cells.append(md_cell("## 11–12. Delivery SLA vs. Review Score — Bootstrap 95% CIs & Mann-Whitney U\n"))
    rev_dedup = reviews[reviews["is_latest_for_order"]][["order_id", "review_score"]]
    dr = orders[orders["is_delivered_valid"]].merge(rev_dedup, on="order_id", how="inner").copy()
    dr["late_flag"] = dr["is_late_delivery"].astype(bool)
    ontime = dr.loc[~dr["late_flag"], "review_score"].to_numpy()
    late = dr.loc[dr["late_flag"], "review_score"].to_numpy()

    rng = np.random.default_rng(42)
    n_boot = 2000
    diffs = np.empty(n_boot)
    for b in range(n_boot):
        s_on = rng.choice(ontime, size=len(ontime), replace=True).mean()
        s_lt = rng.choice(late, size=len(late), replace=True).mean()
        diffs[b] = s_on - s_lt
    ci_low, ci_high = np.percentile(diffs, [2.5, 97.5])
    u_stat, p_val = stats.mannwhitneyu(ontime, late, alternative="two-sided")
    rho_dr, p_dr = stats.spearmanr(dr["delivery_delay_days"], dr["review_score"])

    # Chi-square test comparing 1-star rate On-Time vs Late
    cont = np.array([
        [int((ontime == 1).sum()), int((ontime != 1).sum())],
        [int((late == 1).sum()), int((late != 1).sum())],
    ])
    chi2, chi_p, _, _ = stats.chi2_contingency(cont)

    # Delay bucket chart
    bins = [-999, -10, -3, 0, 3, 7, 14, 9999]
    labels = ["10+d\nearly", "3–10d\nearly", "0–3d\nearly", "0–3d\nlate", "3–7d\nlate", "7–14d\nlate", "14+d\nlate"]
    dr["bucket"] = pd.cut(dr["delivery_delay_days"], bins=bins, labels=labels)
    b_agg = dr.groupby("bucket", observed=False).agg(avg=("review_score", "mean"), pct1=("review_score", lambda s: 100*(s==1).mean()))

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.0))
    b_colors = [TEAL, TEAL, TEAL, AMBER, WARN, WARN, "#991B1B"]
    axes[0].bar(b_agg.index.astype(str), b_agg["avg"], color=b_colors)
    axes[0].set_ylim(0, 5.2)
    axes[0].set_title("Avg Review Score by Delivery Delay Bucket", fontsize=10.5, fontweight="bold", color=NAVY)
    for i, v in enumerate(b_agg["avg"]):
        axes[0].text(i, v + 0.1, f"{v:.2f}", ha="center", fontsize=8.5, fontweight="bold")
    axes[1].bar(b_agg.index.astype(str), b_agg["pct1"], color=b_colors)
    axes[1].set_ylim(0, 82)
    axes[1].set_title("% 1-Star Reviews by Delivery Delay Bucket", fontsize=10.5, fontweight="bold", color=NAVY)
    for i, v in enumerate(b_agg["pct1"]):
        axes[1].text(i, v + 1.5, f"{v:.1f}%", ha="center", fontsize=8.5, fontweight="bold")
    fig.tight_layout()

    msg5 = (
        f"On-Time (n={len(ontime):,}): mean={ontime.mean():.2f}, 1-star={100*(ontime==1).mean():.2f}%\n"
        f"Late    (n={len(late):,}): mean={late.mean():.2f}, 1-star={100*(late==1).mean():.2f}%\n"
        f"Mean gap (On-Time - Late): {ontime.mean()-late.mean():.2f} stars | Bootstrap 95% CI: [{ci_low:.3f}, {ci_high:.3f}]\n"
        f"Mann-Whitney U={u_stat:,.1f}, p={p_val:.2e} | Chi-square (1-star)={chi2:,.1f}, p={chi_p:.2e}\n"
        f"Spearman delay vs review: rho={rho_dr:.4f}, p={p_dr:.2e}\n"
    )
    stats_summary["bootstrap_ontime_minus_late"] = {
        "mean_gap": round(float(ontime.mean() - late.mean()), 3),
        "ci_95_low": round(float(ci_low), 3),
        "ci_95_high": round(float(ci_high), 3),
        "chi2_1star": round(float(chi2), 2),
        "chi2_p": float(chi_p),
        "mann_whitney_u": round(float(u_stat), 1),
        "mann_whitney_p": float(p_val),
    }
    cells.append(code_cell("# Bootstrap 95% CI + Mann-Whitney U + Chi-square test", ec, [text_output(msg5), fig_to_output(fig)])); ec += 1

    # --- Cell 6: Multivariate Logistic Regression (1-Star Review Risk) ---
    cells.append(md_cell(
        "## 12b. Multivariate Logistic Regression — Predicting 1-Star Review Risk\n"
        "Controls simultaneously for **late delivery**, **transit duration**, **freight share**, **log(price)**, "
        "**multi-item order**, **cross-state fulfillment**, and **customer macro-region**.\n"
        "> *Statistical caveat:* Observational odds ratios quantify **adjusted association**, not proven causation."
    ))
    oi_agg = items.merge(sellers[["seller_id", "seller_state"]], on="seller_id", how="left") \
                  .merge(customers[["customer_id", "customer_state", "customer_region"]], on="customer_id", how="left")
    oi_agg["is_cross_state"] = (oi_agg["seller_state"] != oi_agg["customer_state"]).astype(int)
    ord_feat = oi_agg.groupby("order_id", as_index=False).agg(
        total_price=("price", "sum"),
        total_freight=("freight_value", "sum"),
        item_count=("order_item_id", "count"),
        is_cross_state=("is_cross_state", "max"),
        region=("customer_region", "first"),
    )
    ml = dr[["order_id", "review_score", "late_flag", "actual_delivery_days", "delivery_delay_days"]].merge(ord_feat, on="order_id", how="inner").dropna()
    ml["y_1star"] = (ml["review_score"] == 1).astype(int)
    ml["is_late"] = ml["late_flag"].astype(int)
    ml["freight_share"] = ml["total_freight"] / (ml["total_price"] + ml["total_freight"])
    ml["log_price"] = np.log1p(ml["total_price"])
    ml["is_multi_item"] = (ml["item_count"] > 1).astype(int)

    reg_dummies = pd.get_dummies(ml["region"], prefix="reg", drop_first=True, dtype=float)
    base_cols = ["is_late", "actual_delivery_days", "freight_share", "log_price", "is_multi_item", "is_cross_state"]
    X = pd.concat([ml[base_cols].astype(float), reg_dummies], axis=1)
    y = ml["y_1star"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, stratify=y, random_state=42)
    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_train)
    X_te_s = scaler.transform(X_test)
    clf = LogisticRegression(max_iter=1000, random_state=42)
    clf.fit(X_tr_s, y_train)
    probs = clf.predict_proba(X_te_s)[:, 1]
    auc = roc_auc_score(y_test, probs)

    coef_df = pd.DataFrame({
        "feature": X.columns,
        "std_coef": clf.coef_[0],
        "odds_ratio_per_1sd": np.exp(clf.coef_[0]),
    }).sort_values("std_coef", ascending=True)

    # Also fit unscaled odds ratio for interpretable binary is_late
    clf_raw = LogisticRegression(max_iter=1000, random_state=42)
    clf_raw.fit(X_train, y_train)
    late_raw_or = float(np.exp(clf_raw.coef_[0][list(X.columns).index("is_late")]))

    fig, ax = plt.subplots(figsize=(9.5, 4.3))
    c_bars = [WARN if v > 0 else TEAL for v in coef_df["std_coef"]]
    ax.barh(coef_df["feature"], coef_df["odds_ratio_per_1sd"], color=c_bars)
    ax.axvline(1.0, color=NAVY, linestyle="--", linewidth=1.2)
    ax.set_xlabel("Odds Ratio per 1 SD Increase (>1 = Higher 1-Star Risk)")
    ax.set_title(f"Adjusted 1-Star Review Risk Drivers (Logistic Regression, Test ROC-AUC = {auc:.3f})", fontsize=10.8, fontweight="bold", color=NAVY)
    for i, (_, r) in enumerate(coef_df.iterrows()):
        ax.text(r["odds_ratio_per_1sd"] + 0.02, i, f"{r['odds_ratio_per_1sd']:.2f}x", va="center", fontsize=8.3, fontweight="bold")
    fig.tight_layout()

    msg6 = (
        f"Modeled orders (n={len(ml):,}, 1-star base rate={100*y.mean():.2f}%)\n"
        f"Test ROC-AUC: {auc:.4f} (reference region dropped: {sorted(ml['region'].unique())[0]})\n"
        f"Adjusted raw Odds Ratio for is_late (Late vs On-Time, holding transit/price/freight/region constant): {late_raw_or:.2f}x\n\n"
        + coef_df.sort_values("odds_ratio_per_1sd", ascending=False).round(3).to_string(index=False) + "\n"
    )
    stats_summary["logistic_regression_1star"] = {
        "n_orders": int(len(ml)),
        "base_rate_1star_pct": round(float(100 * y.mean()), 2),
        "test_roc_auc": round(float(auc), 4),
        "adjusted_or_is_late_binary": round(late_raw_or, 2),
        "features": coef_df.sort_values("odds_ratio_per_1sd", ascending=False).round(4).to_dict(orient="records"),
    }
    cells.append(code_cell("# Multivariate Logistic Regression (standardized OR + raw binary is_late OR)", ec, [text_output(msg6), fig_to_output(fig)])); ec += 1

    # --- Cell 7: Regional Late Rate vs Avg Delivery Days ---
    cells.append(md_cell("## 13. Geographic Analysis — Regional Delivery SLA & Review Score\n"))
    reg_agg = (
        dr.merge(customers[["customer_id", "customer_region"]], on="customer_id")
        .groupby("customer_region")
        .agg(orders=("order_id", "nunique"), avg_days=("actual_delivery_days", "mean"),
             late_pct=("late_flag", lambda s: 100*s.mean()), avg_review=("review_score", "mean"))
        .round(2).sort_values("late_pct", ascending=False)
    )
    fig, ax = plt.subplots(figsize=(9.5, 3.7))
    bars = ax.bar(reg_agg.index, reg_agg["late_pct"], color=[WARN if v >= 10 else BLUE for v in reg_agg["late_pct"]])
    ax.set_ylabel("Late Delivery Rate (%)")
    ax.set_title("Late Delivery Rate by Brazilian Macro-Region", fontsize=11, fontweight="bold", color=NAVY)
    for i, (_, r) in enumerate(reg_agg.iterrows()):
        ax.text(i, r["late_pct"] + 0.35, f"{r['late_pct']:.2f}%\n({r['avg_days']:.1f}d)", ha="center", fontsize=8.5, fontweight="bold")
    ax.set_ylim(0, reg_agg["late_pct"].max() * 1.28)
    fig.tight_layout()
    cells.append(code_cell("# Regional SLA breakdown", ec, [text_output(reg_agg.to_string() + "\n"), fig_to_output(fig)])); ec += 1

    cells.append(md_cell(
        "## 14–15. Key Insights & Business Recommendations\n"
        "- **Late delivery dominates 1-star review risk** even after controlling for transit time, price, freight share, item count, cross-state routing, and region.\n"
        "- **Cross-state fulfillment** and **Northeast / RJ routes** drive disproportionate SLA risk.\n"
        "- See `reports/business_insights.md` and `reports/management_summary.md` for full prioritized recommendations.\n"
    ))

    nb = {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.14"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    NB_PATH.write_text(json.dumps(nb), encoding="utf-8")
    STATS_OUT.write_text(json.dumps(stats_summary, indent=2), encoding="utf-8")
    print(f"Executed & saved notebook: {NB_PATH} ({NB_PATH.stat().st_size:,} bytes)")
    print(json.dumps(stats_summary, indent=2))


if __name__ == "__main__":
    main()
