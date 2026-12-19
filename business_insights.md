# Phase 7: Advanced Business Insights — Olist E-Commerce

This report strictly separates **Observed Findings**, **Statistical Associations**, **Hypotheses**, and **Recommendations**. Observational marketplace data cannot prove sole causation without controlled experiments or missing operational columns (carrier IDs, warehouse handling times, product defects, marketing spend, discounts, or COGS).

---

## 1. Observed Findings (Direct Verified Measurements)

1. **Revenue & Growth Scale:** Across the full dataset (`2016-09-04` to `2018-10-17`), Olist recorded **99,441 orders**, **112,650 item units**, **R\$ 13,591,643.70** in Item Revenue, **R\$ 2,251,909.54** in Freight (**R\$ 15,843,553.24** GMV), and **R\$ 16,008,872.12** in Payment Value (**+R\$ 165,318.88** difference vs. GMV). Comparing complete months apples-to-apples, Jan–Aug 2018 grew **+137.26%** YoY over Jan–Aug 2017 (`R$ 7.39M` vs. `R$ 3.11M`).
2. **Sharp Pareto Concentration (Categories & Sellers):**
   - **Categories:** **8 of 74** categories drive **50%** of Item Revenue; **18 of 74** drive **80%**. Top 3: `health_beauty` (R\$ 1.26M, 9.26%), `watches_gifts` (R\$ 1.21M, 8.87%), `bed_bath_table` (R\$ 1.04M, 7.63%).
   - **Sellers:** **544 of 3,095 active sellers (17.58%)** generate **80%** of Item Revenue. Top **10% (310 sellers)** drive **67.56%**; top **10 sellers alone** generate **13.15%**.
3. **Heavy Geographic Skew:** **Southeast** generates **65.39%** of Item Revenue (`SP` alone = **38.28%**, R\$ 5.20M; `RJ` = 13.42%; `MG` = 11.66%). **South** = 14.38%, **Northeast** = 11.37%, **Center-West** = 6.40%, **North** = 2.46%.
4. **Severely Low Repeat Purchase Rate:** Only **2,997 of 96,096 unique buyers (`3.12%`)** placed more than 1 order (avg **1.035 orders/buyer**; max **17**). Among repeat buyers with positive timestamp gaps (`2,638` buyers, `2,934` transitions), the mean gap between consecutive orders is **86.5 days**.
5. **Cross-Category Bundling Is Rare:** The top co-purchased category pair (`bed_bath_table` + `furniture_decor`) occurred in only **70 orders** out of 98,666 orders with items.
6. **Conservative Delivery Estimates Mask Regional Delays:** Overall average actual delivery is **12.56 days** vs. **23.74 days** estimated (buffer of **−11.18 days**). Yet **8.11%** of valid delivered orders (`7,826` raw / `7,820` rounded CSV) arrived late, averaging **+9.55 days overdue**. Late rates surge in **AL (23.93%)**, **MA (19.67%)**, **PI (15.97%)**, **CE (15.32%)**, and **RJ (13.47%)**—Northeast averages **14.33%** late vs. **7.05%** in South.
7. **Payment & Installment Behavior:** Credit cards account for **78.34%** of payment value (R\$ 12.54M, avg **3.51** installments), followed by `boleto` (17.92%), `voucher` (2.37%), and `debit_card` (1.36%).

---

## 2. Statistical Associations (Verified via Python / `scipy.stats`)

| Relationship Tested | Statistic | Magnitude | p-value | Interpretation |
|---|---|---|---|---|
| **On-Time vs. Late Review Scores** (`n = 95,824`) | Mann-Whitney U | `U = 524,458,740.5` | `< 0.0001` | On-time orders average **4.29** (median 5, **6.59%** 1-star) vs. late orders averaging **2.56** (median 2, **46.24%** 1-star) — a **1.73-star drop** and **7.0× higher 1-star rate**. |
| **Delivery Delay Days vs. Review Score** | Spearman ρ / Pearson r | `ρ = −0.1759` / `r = −0.2670` | `< 0.0001` | Stronger negative linear tail (Pearson) because delays past 3+ days sharply pull scores toward 1 star (`3–7d late`: 2.32 avg; `14+d late`: 1.71 avg). |
| **Actual Delivery Days vs. Review Score** | Spearman ρ | `ρ = −0.2346` | `< 0.0001` | Longer absolute transit aligns with lower scores even before crossing the estimated SLA date. |
| **Product Weight vs. Freight Value** | Spearman ρ | `ρ = +0.4468` | `< 0.0001` | Moderate positive association; distance/region and dimensions explain additional freight variance. |
| **Price vs. Freight Value** | Spearman ρ | `ρ = +0.4342` | `< 0.0001` | Moderate positive association; bulky low-priced items (`christmas_supplies`: 26.84% freight burden) suffer disproportionate shipping cost ratios. |
| **Credit Card Installments vs. Payment Value** | Spearman ρ | `ρ = +0.4776` | `< 0.0001` | Customers strongly favor multi-installment plans for higher-ticket purchases (`1x` avg R\$ 95.87 vs. `10x` avg R\$ 415.09). |
| **Cross-State vs. Same-State Fulfillment** | Group Comparison | `15.17d` / `9.27%` vs `7.95d` / `6.08%` | — | Cross-state orders (`63.9%` of volume) take **1.9× longer** and experience **1.5× higher late rates** than same-state fulfillment. |

---

## 3. Hypotheses Worth Testing (Not Yet Proven)

1. **H1 — Marketplace Acquisition Bias:** Olist's 3.12% repeat rate may partly reflect customers buying through partner marketplaces (e.g., B2W, Mercado Livre) without associating the purchase with Olist as a brand to return to.
2. **H2 — Seller Fulfillment Bottlenecks in High-Late Categories:** Categories like `audio` (12.71% late) and `fashion_underwear_beach` (12.60% late) may face specific seller dispatch delays rather than pure carrier lag.
3. **H3 — Northeast / RJ Last-Mile Friction:** The disproportionately high late rate in `RJ` (13.47% despite being in Southeast!) may stem from urban last-mile carrier routing or security-restricted zones rather than distance alone (notice `MG` next door is only **5.60%** late).
4. **H4 — Free/Installment Checkout Conversion:** Offering 0%-interest 6–10× installments on tickets above R\$ 250 may unlock higher conversion and basket size—requires an A/B test because observational data only shows association.

---

## 4. Analytical Limitations (Do Not Overclaim)

- No **discount/coupon** field (cannot analyze price elasticity or promo ROI).
- No **COGS/unit cost** or marketplace commission fee (cannot compute true net profit or margin).
- No **carrier ID** or **marketing channel** column (cannot benchmark specific couriers or CAC/ROAS).
- `2016-09`–`2016-12` and `2018-09`–`2018-10` are incomplete months; excluded from MoM/YoY trend claims.
