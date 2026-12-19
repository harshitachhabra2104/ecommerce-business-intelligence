# Phase 8: Management Summary & Strategic Recommendations

**Prepared for:** CEO, Head of Sales, Marketing Manager, Operations Manager  
**Dataset:** Olist Brazilian E-Commerce (2016–2018; 99,441 orders, 96,096 unique buyers)  
**Important Financial Note:** All monetary targets cite **Item Revenue (`R$ 13.59M`)** or **GMV (`R$ 15.84M`)** separately from **Payment Value (`R$ 16.01M`)**. No net profit savings or projected percentage lifts are fabricated because unit cost (COGS), commission, and discount columns are unavailable.

---

## 1. Five Most Important Findings

1. **Rapid Marketplace Growth With Concentrated Exposure:** Jan–Aug 2018 Item Revenue grew **+137.26% YoY** vs. Jan–Aug 2017, yet **18 of 74 categories** and **544 of 3,095 sellers (17.58%)** generate **80%** of revenue—creating both focus advantage and supplier-concentration risk.
2. **Acquisition-Heavy, Retention-Weak Business Model:** Only **3.12% (2,997 of 96,096)** of buyers placed a second order (avg gap: **86.5 days**), while **13,922 `Hibernating High-Value` buyers** (R\$ 3.88M historical spend, avg 445.9 days inactive) and **14,802 `High-Value Recent` buyers** (R\$ 3.97M) account for **58.1%** of revenue.
3. **Late Delivery Is the Primary Observed Driver of 1-Star Reviews:** On-time orders score **4.29 / 5** (**6.59%** 1-star), while late orders drop to **2.56 / 5** (**46.24%** 1-star; Mann-Whitney `p < 0.0001`). The steepest cliff hits immediately after **3 days late** (`2.32` avg, **53.02%** 1-star).
4. **Structural Cross-State & Regional Logistics Gap:** **63.9%** of valid delivered orders ship cross-state, averaging **15.17 days** (vs. **7.95 days** same-state). `RJ` (**13.47%** late) and Northeast states (`AL` **23.93%**, `MA` **19.67%**, `PI` **15.97%**, `CE` **15.32%**) carry severe SLA risk compared to `SP` (**5.89%**) and `PR` (**5.00%**).
5. **High-Ticket Purchases Rely Heavily on Installments:** Credit cards generate **78.34%** of payment value (R\$ 12.54M). Buyers choosing **10 installments** average **R\$ 415.09** per transaction (**R\$ 2.21M** total), compared to **R\$ 95.87** for single-payment card orders.

---

## 2. Three Revenue Improvement Opportunities

| # | Evidence from Dataset | Business Problem | Proposed Action | Expected Benefit | KPI to Monitor |
|---:|---|---|---|---|---|
| 1 | `3.12%` repeat rate; **14,802** `High-Value Recent` (R\$ 3.97M) + **13,922** `Hibernating High-Value` (R\$ 3.88M) buyers; `86.5`-day median-scale repeat gap | High one-time buyer churn forces constant paid acquisition | Launch automated **45–60 day post-delivery reactivation** emails & targeted vouchers for `High-Value Recent` and `Hibernating High-Value` RFM segments (test via holdout control group) | Incremental repeat revenue without adding new-buyer acquisition cost | Repeat Purchase Rate %, Cohort M+3 Retention %, Reactivated Segment Revenue |
| 2 | Top co-purchased pair (`bed_bath_table` + `furniture_decor`) occurs in only **70 orders**; `avg_items_per_order = 1.14` | Low basket depth leaves AOV (`R$ 137.75`) dependent on single-item purchases | Introduce **"Frequently Bought Together"** cross-sell prompts and seller-aligned bundles in complementary pairs (`bed_bath_table` + `furniture_decor` / `home_confort`; `baby` + `toys` / `cool_stuff`; `health_beauty` + `perfumery`) | Higher basket size & amortized shipping cost per item | Avg Items per Order, Cross-Category Order %, Item AOV |
| 3 | Credit card `10x` avg ticket = **R\$ 415.09** (R\$ 2.21M total) vs `1x` = **R\$ 95.87**; `SP`/`RJ`/`MG` lead in different #1 categories (`ROW_NUMBER`) | Generic storefront/financing defaults miss regional demand & high-ticket checkout friction | Personalize regional hero categories (`watches_gifts` in `RJ/PR/DF/GO/ES`, `health_beauty` in `MG/BA`, `bed_bath_table` in `SP/RS`) and A/B test clear installment badges on items > R\$ 200 | Improved conversion on high-ticket & regional hero SKUs | Checkout Conversion Rate, High-Ticket AOV, Installment Share by Ticket Band |

---

## 3. Three Operational Improvement Opportunities

| # | Evidence from Dataset | Business Problem | Proposed Action | Expected Benefit | KPI to Monitor |
|---:|---|---|---|---|---|
| 1 | Cross-state orders (`61,648`) average **15.17d / 9.27% late** vs same-state (`34,575`) **7.95d / 6.08% late**; **Northeast** = **14.33% late** | Over-reliance on Southeast-based sellers for distant orders inflates transit days & freight burden (`17.83%`–`18.53%` in NE/North) | Recruit/incentivize regional sellers and micro-fulfillment hubs in `NE` (`BA`/`PE`/`CE`) and audit `RJ` last-mile routing (**13.47%** late despite Southeast location) | Faster delivery times, lower freight burden, fewer SLA breaches | Cross-State Share %, State Late Delivery Rate %, Regional Freight Burden % |
| 2 | Average estimate (**23.74d**) exceeds actual (**12.56d**) by **11.18 days**, yet late orders average **+9.55 days overdue** | Static, padded estimates hurt conversion while failing to warn ops when an order truly slips past 3 days late | Build **dynamic route-specific ETA models** using state-pair × weight × category history, plus automated **Day +1 late alert escalation** before the 3-day review cliff | More accurate promises & reduced severe delays (`3+` days late) | ETA Accuracy (MAE days), `% Orders > 3 Days Late` |
| 3 | **1,382** timestamp anomalies, **6** canceled-after-delivery, **8** delivered-missing-date, **4** year-2020 shipping deadlines, **18** malformed seller cities, **35** seller state mismatches | Master-data and event-logging gaps undermine SLA accountability and analytics accuracy | Add upstream schema validation on seller onboarding (ZIP-to-state lookup, city dropdowns) and chronological timestamp checks in the order pipeline | Cleaner operational reporting & faster exception resolution | Data Quality Error Rate %, Seller Profile Mismatch Count |

---

## 4. Two Customer Experience Improvement Opportunities

| # | Evidence from Dataset | Business Problem | Proposed Action | Expected Benefit | KPI to Monitor |
|---:|---|---|---|---|---|
| 1 | Review score collapses from **4.13** (`0–3d early`) → **3.76** (`0–3d late`) → **2.32** (`3–7d late`, **53.02%** 1-star) → **1.71** (`14+d late`, **69.55%** 1-star) | Passive waiting until delivery survey email converts minor carrier slips into public 1-star reviews | Deploy **proactive delay notifications** + goodwill voucher/expedited support triggered automatically at **+1 day past ETA** (especially for `RJ` and `NE` routes) | Mitigated dissatisfaction and lower 1-star review incidence on delayed orders | 1-Star Rate on Late Orders %, Proactive Contact Resolution %, Avg Review Score |
| 2 | `Not Delivered` reviewed orders (`2,841`) score **1.74 / 5** (**70.78%** 1-star); `768` orders lack reviews; `202` orders have conflicting multi-reviews | Unresolved non-deliveries and duplicate survey emails frustrate customers and skew CSAT | Automate early exception refunds/reshipments for stuck `shipped`/`invoiced`/`unavailable` orders and enforce **1 active survey link per order** | Higher trust, fewer duplicate tickets, cleaner CSAT tracking | Non-Delivered 1-Star Volume, Refund Turnaround Time, Duplicate Review Rate |

---

## 5. Recommended Ongoing KPI Scorecard

- **Commercial:** Item Revenue, GMV, Payment Value (reconciled separately), YoY Complete-Month Growth %, Item AOV, Units/Order.
- **Customer:** Unique Buyers (`customer_unique_id`), Repeat Purchase Rate %, M+3 Cohort Retention %, RFM High-Value Reactivation %.
- **Operations:** On-Time Delivery %, Severe Late Rate (`> 3 days late`), Avg Actual vs. Estimated Days, Freight Burden %, Cross-State Order %.
- **CX & Quality:** Order-Deduplicated Avg Review Score, 1-Star % (On-Time vs. Late), Data Quality Flag Count.

---

## 6. Key Limitations & Risks

1. **No Margin/Profit Visibility:** Without COGS, shipping subsidies, and commission fees, high-revenue categories (`health_beauty`, `bed_bath_table`) may not be the highest-profit categories.
2. **No Discount/Campaign Attribution:** Cannot quantify promo ROI or isolate true organic repeat behavior.
3. **Truncated Retention Window:** Observing 20 complete months (`2017-01`–`2018-08`) understates multi-year repeat behavior for durable goods (furniture, watches).
4. **Correlation ≠ Causation:** Operational recommendations should be piloted with controlled A/B tests or regional rollouts before full platform deployment.
