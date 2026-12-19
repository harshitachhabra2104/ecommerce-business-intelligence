"""
Generate 4 crisp, compact executive PNG charts into documentation/charts/
for direct visual embedding inside README.md on GitHub.
"""

from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

ROOT = Path(__file__).resolve().parent.parent
DASH_JSON = ROOT / "data" / "processed" / "dashboard_data.json"
STATS_JSON = ROOT / "data" / "processed" / "advanced_stats_summary.json"
OUT = ROOT / "documentation" / "charts"
OUT.mkdir(parents=True, exist_ok=True)

NAVY, BLUE, TEAL, WARN, AMBER = "#0B1F3A", "#378ADD", "#16A085", "#E24B4A", "#E59838"
sns.set_theme(style="whitegrid")


def main():
    d = json.loads(DASH_JSON.read_text(encoding="utf-8"))
    st = json.loads(STATS_JSON.read_text(encoding="utf-8"))

    # 1. Monthly Revenue & Orders (complete months)
    cm = [m for m in d["monthly"] if m["complete"]]
    labels = [m["ym"] for m in cm]
    rev = [m["item_rev"] / 1e6 for m in cm]
    ords = [m["orders"] for m in cm]

    fig, ax1 = plt.subplots(figsize=(10.5, 4.0))
    ax1.bar(labels, ords, color=BLUE, alpha=0.42, label="Orders")
    ax1.set_ylabel("Unique Orders", color=BLUE, fontweight="bold")
    ax1.tick_params(axis="x", rotation=40, labelsize=8.5)
    ax2 = ax1.twinx()
    ax2.plot(labels, rev, color=NAVY, marker="o", linewidth=2.3, label="Item Revenue (R$ M)")
    ax2.set_ylabel("Item Revenue (R$ Millions)", color=NAVY, fontweight="bold")
    ax2.grid(False)
    ax1.set_title("Olist Monthly Orders & Item Revenue (Complete Months: 2017-01 to 2018-08)", fontsize=11.5, fontweight="bold", color=NAVY)
    fig.tight_layout()
    fig.savefig(OUT / "01_executive_revenue_orders.png", dpi=115, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # 2. Category Pareto Top 15
    top15 = d["categories"][:15]
    clbl = [c["category"].replace("_", " ").title()[:16] for c in top15]
    crev = [c["item_rev"] / 1e3 for c in top15]
    ccum = [c["cum_pct"] for c in top15]

    fig, ax1 = plt.subplots(figsize=(10.5, 4.3))
    ax1.bar(range(len(top15)), crev, color=[BLUE if v <= 80 else "#94A3B8" for v in ccum])
    ax1.set_xticks(range(len(top15)))
    ax1.set_xticklabels(clbl, rotation=32, ha="right", fontsize=8.5)
    ax1.set_ylabel("Item Revenue (R$ K)", color=NAVY, fontweight="bold")
    ax2 = ax1.twinx()
    ax2.plot(range(len(top15)), ccum, color=TEAL, marker="o", linewidth=2.2)
    ax2.axhline(80, color=WARN, linestyle="--", linewidth=1.2)
    ax2.set_ylim(0, 100)
    ax2.set_ylabel("Cumulative %", color=TEAL, fontweight="bold")
    ax2.grid(False)
    ax1.set_title("Pareto Revenue Concentration — Top 15 Categories (18 / 74 drive 80%)", fontsize=11.5, fontweight="bold", color=NAVY)
    fig.tight_layout()
    fig.savefig(OUT / "02_category_pareto.png", dpi=115, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # 3. Delivery Delay vs Review Score
    dvr = d["delay_vs_review"]
    bl = [r["bucket"].replace(" days ", "d\n") for r in dvr]
    avg_r = [r["avg_review"] for r in dvr]
    p1 = [r["pct_1star"] for r in dvr]
    colors = [TEAL, TEAL, TEAL, AMBER, WARN, WARN, "#991B1B"]

    fig, axes = plt.subplots(1, 2, figsize=(11.0, 3.9))
    axes[0].bar(bl, avg_r, color=colors)
    axes[0].set_ylim(0, 5.2)
    axes[0].set_title("Average Review Score by Delivery Delay", fontsize=10.5, fontweight="bold", color=NAVY)
    for i, v in enumerate(avg_r):
        axes[0].text(i, v + 0.1, f"{v:.2f}", ha="center", fontsize=8.5, fontweight="bold")
    axes[1].bar(bl, p1, color=colors)
    axes[1].set_ylim(0, 82)
    axes[1].set_title("% 1-Star Reviews by Delivery Delay", fontsize=10.5, fontweight="bold", color=NAVY)
    for i, v in enumerate(p1):
        axes[1].text(i, v + 1.6, f"{v:.1f}%", ha="center", fontsize=8.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "03_delivery_delay_vs_review.png", dpi=115, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # 4. Logistic Regression Odds Ratios
    feats = sorted(st["logistic_regression_1star"]["features"], key=lambda x: x["std_coef"])
    auc = st["logistic_regression_1star"]["test_roc_auc"]
    fig, ax = plt.subplots(figsize=(9.5, 4.1))
    ax.barh([f["feature"] for f in feats], [f["odds_ratio_per_1sd"] for f in feats],
            color=[WARN if f["std_coef"] > 0 else TEAL for f in feats])
    ax.axvline(1.0, color=NAVY, linestyle="--", linewidth=1.2)
    ax.set_xlabel("Odds Ratio per 1 SD Increase (>1 = Higher 1-Star Risk)")
    ax.set_title(f"Adjusted 1-Star Review Risk Drivers (Logistic Regression, ROC-AUC = {auc:.3f})", fontsize=11, fontweight="bold", color=NAVY)
    for i, f in enumerate(feats):
        ax.text(f["odds_ratio_per_1sd"] + 0.015, i, f"{f['odds_ratio_per_1sd']:.2f}x", va="center", fontsize=8.3, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "04_logistic_risk_drivers.png", dpi=115, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    total_kb = sum(p.stat().st_size for p in OUT.glob("*.png")) / 1024.0
    print(f"Generated 4 charts in {OUT} (total: {total_kb:.1f} KB)")


if __name__ == "__main__":
    main()
