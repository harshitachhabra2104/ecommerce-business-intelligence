# Phase 3: Verified SQL Query Outputs (`olist_dw.db`)

Every query below was executed directly against the Phase 2 Star Schema loaded into SQLite (`data/processed/olist_dw.db`).

---
## `01_data_validation.sql` (4 queries)

### Q0.1: Table row counts across the Star Schema

| table_name | row_count |
|---|---|
| DIM_DATE | 852 |
| DIM_GEOLOCATION | 19010 |
| DIM_CUSTOMERS | 99441 |
| DIM_SELLERS | 3095 |
| DIM_PRODUCTS | 32951 |
| FACT_ORDERS | 99441 |
| FACT_ORDER_ITEMS | 112650 |
| FACT_PAYMENTS | 103886 |
| FACT_REVIEWS | 99224 |

### Q0.2: Primary key uniqueness check on fact tables

| pk_check | duplicate_keys |
|---|---|
| FACT_ORDERS(order_id) | 0 |
| FACT_ORDER_ITEMS(order_id, order_item_id) | 0 |
| FACT_PAYMENTS(order_id, payment_sequential) | 0 |
| FACT_REVIEWS(review_id, order_id) | 0 |

### Q0.3: Cross-table reconciliation (Item Revenue vs Freight vs GMV vs Payments)

| orders_with_items | total_item_revenue | total_freight | total_gmv | payments_on_item_orders | exact_match_orders | mismatch_orders |
|---|---|---|---|---|---|---|
| 98666 | 13591643.7 | 2251909.54 | 15843553.24 | 15846280.17 | 98285 | 380 |

### Q0.4: Data quality flag audit summary

| timestamp_anomalies | canceled_after_delivery | delivered_missing_date | orders_without_items | orders_without_payments | orders_without_reviews |
|---|---|---|---|---|---|
| 1382 | 6 | 8 | 775 | 1 | 768 |

---
## `02_business_kpis.sql` (3 queries)

### Q1, Q2, Q3, Q21: Total orders, total item value, GMV, AOV, avg items per order

| total_orders | delivered_orders | delivered_pct | canceled_orders | canceled_pct | unique_buyers | orders_with_items | total_units_sold | avg_items_per_order | total_item_revenue | total_freight_value | total_gmv | aov_item_revenue | aov_gmv |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 99441 | 96478 | 97.02 | 625 | 0.63 | 96096 | 98666 | 112650 | 1.142 | 13591643.7 | 2251909.54 | 15843553.24 | 137.75 | 160.58 |

### Q10, Q11, Q12: Freight, delivery duration, late rate & payment total (separate grain)

| avg_freight_per_item | total_payment_value | avg_review_score_dedup | avg_delivery_days | avg_estimated_days | late_delivery_pct |
|---|---|---|---|---|---|
| 19.99 | 16008872.12 | 4.09 | 12.56 | 23.74 | 8.11 |

### Query 3

| order_status | orders | pct_of_orders |
|---|---|---|
| delivered | 96478 | 97.02 |
| shipped | 1107 | 1.11 |
| canceled | 625 | 0.63 |
| unavailable | 609 | 0.61 |
| invoiced | 314 | 0.32 |
| processing | 301 | 0.3 |
| created | 5 | 0.01 |
| approved | 2 | 0.0 |

---
## `03_revenue_analysis.sql` (2 queries)

### Q4 & Q5: Peak months, MoM revenue growth (LAG), and running total revenue

| year_month | order_count | units_sold | item_revenue | prev_month_rev | mom_growth_pct | running_total_rev | order_volume_rank |
|---|---|---|---|---|---|---|---|
| 2017-01 | 800 | 955 | 120312.87 |  |  | 120312.87 | 20 |
| 2017-02 | 1780 | 1951 | 247303.02 | 120312.87 | 105.55 | 367615.89 | 19 |
| 2017-03 | 2682 | 3000 | 374344.3 | 247303.02 | 51.37 | 741960.19 | 17 |
| 2017-04 | 2404 | 2684 | 359927.23 | 374344.3 | -3.85 | 1101887.42 | 18 |
| 2017-05 | 3700 | 4136 | 506071.14 | 359927.23 | 40.6 | 1607958.56 | 15 |
| 2017-06 | 3245 | 3583 | 433038.6 | 506071.14 | -14.43 | 2040997.16 | 16 |
| 2017-07 | 4026 | 4519 | 498031.48 | 433038.6 | 15.01 | 2539028.64 | 14 |
| 2017-08 | 4331 | 4910 | 573971.68 | 498031.48 | 15.25 | 3113000.32 | 12 |
| 2017-09 | 4285 | 4831 | 624401.69 | 573971.68 | 8.79 | 3737402.01 | 13 |
| 2017-10 | 4631 | 5322 | 664219.43 | 624401.69 | 6.38 | 4401621.44 | 11 |
| 2017-11 | 7544 | 8665 | 1010271.37 | 664219.43 | 52.1 | 5411892.81 | 1 |
| 2017-12 | 5673 | 6308 | 743914.17 | 1010271.37 | -26.36 | 6155806.98 | 10 |
| 2018-01 | 7269 | 8208 | 950030.36 | 743914.17 | 27.71 | 7105837.34 | 2 |
| 2018-02 | 6728 | 7672 | 844178.71 | 950030.36 | -11.14 | 7950016.05 | 6 |
| 2018-03 | 7211 | 8217 | 983213.44 | 844178.71 | 16.47 | 8933229.49 | 3 |
| 2018-04 | 6939 | 7975 | 996647.75 | 983213.44 | 1.37 | 9929877.24 | 4 |
| 2018-05 | 6873 | 7925 | 996517.68 | 996647.75 | -0.01 | 10926394.92 | 5 |
| 2018-06 | 6167 | 7078 | 865124.31 | 996517.68 | -13.19 | 11791519.23 | 9 |
| 2018-07 | 6292 | 7092 | 895507.22 | 865124.31 | 3.51 | 12687026.45 | 8 |
| 2018-08 | 6512 | 7248 | 854686.33 | 895507.22 | -4.56 | 13541712.78 | 7 |

### Q5b: Valid apples-to-apples YoY comparison (Jan–Aug 2017 vs Jan–Aug 2018)

| month | rev_2017 | rev_2018 | yoy_growth_pct |
|---|---|---|---|
| 1 | 120312.87 | 950030.36 | 689.63 |
| 2 | 247303.02 | 844178.71 | 241.35 |
| 3 | 374344.3 | 983213.44 | 162.65 |
| 4 | 359927.23 | 996647.75 | 176.9 |
| 5 | 506071.14 | 996517.68 | 96.91 |
| 6 | 433038.6 | 865124.31 | 99.78 |
| 7 | 498031.48 | 895507.22 | 79.81 |
| 8 | 573971.68 | 854686.33 | 48.91 |

---
## `04_product_analysis.sql` (3 queries)

### Q6, Q7, Q20: Top 15 categories by Item Revenue with Pareto cumulative % & freight burden

| category | units_sold | order_count | item_revenue | avg_unit_price | avg_freight | freight_burden_pct | pct_contribution | cumulative_pct | rev_rank |
|---|---|---|---|---|---|---|---|---|---|
| health_beauty | 9670 | 8836 | 1258681.34 | 130.16 | 18.88 | 12.67 | 9.26 | 9.26 | 1 |
| watches_gifts | 5991 | 5624 | 1205005.68 | 201.14 | 16.78 | 7.7 | 8.87 | 18.13 | 2 |
| bed_bath_table | 11115 | 9417 | 1036988.68 | 93.3 | 18.42 | 16.49 | 7.63 | 25.76 | 3 |
| sports_leisure | 8641 | 7720 | 988048.97 | 114.34 | 19.51 | 14.58 | 7.27 | 33.03 | 4 |
| computers_accessories | 7827 | 6689 | 911954.32 | 116.51 | 18.82 | 13.91 | 6.71 | 39.74 | 5 |
| furniture_decor | 8334 | 6449 | 729762.49 | 87.56 | 20.73 | 19.14 | 5.37 | 45.1 | 6 |
| cool_stuff | 3796 | 3632 | 635290.85 | 167.36 | 22.14 | 11.68 | 4.67 | 49.78 | 7 |
| housewares | 6964 | 5884 | 632248.66 | 90.79 | 20.99 | 18.78 | 4.65 | 54.43 | 8 |
| auto | 4235 | 3897 | 592720.11 | 139.96 | 21.88 | 13.52 | 4.36 | 58.79 | 9 |
| garden_tools | 4347 | 3518 | 485256.46 | 111.63 | 22.77 | 16.94 | 3.57 | 62.36 | 10 |
| toys | 4117 | 3886 | 483946.6 | 117.55 | 18.81 | 13.79 | 3.56 | 65.92 | 11 |
| baby | 3065 | 2885 | 411764.89 | 134.34 | 22.3 | 14.24 | 3.03 | 68.95 | 12 |
| perfumery | 3419 | 3162 | 399124.87 | 116.74 | 15.86 | 11.96 | 2.94 | 71.89 | 13 |
| telephony | 4545 | 4199 | 323667.53 | 71.21 | 15.67 | 18.03 | 2.38 | 74.27 | 14 |
| office_furniture | 1691 | 1273 | 273960.7 | 162.01 | 40.55 | 20.02 | 2.02 | 76.29 | 15 |

### Q13: Top 10 & Bottom 10 categories by avg review score (min 100 reviewed items)

| category | reviewed_items | avg_review_score | pct_1star | bucket |
|---|---|---|---|---|
| books_general_interest | 549 | 4.45 | 7.1 | Top 10 |
| books_technical | 264 | 4.36 | 8.33 | Top 10 |
| luggage_accessories | 1088 | 4.32 | 7.35 | Top 10 |
| food_drink | 277 | 4.31 | 6.14 | Top 10 |
| fashion_shoes | 258 | 4.23 | 8.91 | Top 10 |
| food | 495 | 4.22 | 10.3 | Top 10 |
| stationery | 2499 | 4.2 | 9.76 | Top 10 |
| pet_shop | 1937 | 4.18 | 9.91 | Top 10 |
| computers | 200 | 4.17 | 12.0 | Top 10 |
| perfumery | 3405 | 4.17 | 11.4 | Top 10 |
| office_furniture | 1677 | 3.49 | 21.11 | Bottom 10 |
| fashion_male_clothing | 131 | 3.64 | 25.95 | Bottom 10 |
| fixed_telephony | 261 | 3.68 | 19.16 | Bottom 10 |
| audio | 360 | 3.83 | 16.39 | Bottom 10 |
| home_confort | 432 | 3.83 | 16.44 | Bottom 10 |
| construction_tools_safety | 193 | 3.84 | 18.13 | Bottom 10 |
| unknown | 1589 | 3.84 | 18.19 | Bottom 10 |
| bed_bath_table | 10982 | 3.9 | 14.41 | Bottom 10 |
| furniture_living_room | 498 | 3.9 | 13.45 | Bottom 10 |
| furniture_decor | 8250 | 3.91 | 15.07 | Bottom 10 |

### Q20b: Highest freight-burden categories (min 100 units sold)

| category | units_sold | avg_price | avg_freight | freight_burden_pct |
|---|---|---|---|---|
| christmas_supplies | 153 | 57.52 | 21.11 | 26.84 |
| signaling_and_security | 199 | 108.09 | 32.7 | 23.23 |
| food_drink | 278 | 54.6 | 16.22 | 22.9 |
| electronics | 2767 | 57.91 | 16.83 | 22.52 |
| furniture_living_room | 503 | 137.01 | 35.72 | 20.68 |
| kitchen_dining_laundry_garden_furniture | 281 | 164.87 | 42.7 | 20.57 |
| drinks | 379 | 59.18 | 15.15 | 20.38 |
| office_furniture | 1691 | 162.01 | 40.55 | 20.02 |
| food | 510 | 57.63 | 14.26 | 19.83 |
| furniture_decor | 8334 | 87.56 | 20.73 | 19.14 |

---
## `05_customer_analysis.sql` (3 queries)

### Q15: Repeat customer rate (using persistent customer_unique_id, NOT customer_id!)

| total_unique_customers | one_time_buyers | repeat_buyers | repeat_customer_rate_pct | avg_orders_per_buyer | max_orders_single_buyer |
|---|---|---|---|---|---|
| 96096 | 93099 | 2997 | 3.12 | 1.035 | 17 |

### Q16: Top 15 customers by lifetime item purchase value (non-canceled orders)

| customer_unique_id | customer_state | total_orders | lifetime_item_value | lifetime_gmv |
|---|---|---|---|---|
| 0a0a92112bd4c708ca5fde585afaa872 | RJ | 1 | 13440.0 | 13664.08 |
| da122df9eeddfedc1dc1f5349a1a690c | RJ | 2 | 7388.0 | 7571.63 |
| 763c8b1c9c68a0229c42c9fc6f662b93 | ES | 1 | 7160.0 | 7274.88 |
| dc4802a71eae9be1dd28f5d788ceb526 | MS | 1 | 6735.0 | 6929.31 |
| 459bef486812aa25204be022145caa62 | ES | 1 | 6729.0 | 6922.21 |
| ff4159b92c40ebe40454e3e6a7c35ed6 | SP | 1 | 6499.0 | 6726.66 |
| 4007669dec559734d6f53e029e360987 | MG | 1 | 5934.6 | 6081.54 |
| eebb5dda148d3893cdaf5b5ca3040ccb | SP | 1 | 4690.0 | 4764.34 |
| 48e1ac109decbb87765a3eade6854098 | PB | 1 | 4590.0 | 4681.78 |
| a229eba70ec1c2abef51f04987deb7a5 | RJ | 1 | 4400.0 | 4445.5 |
| edde2314c6c30e864a128ac95d6b2112 | SP | 1 | 4399.87 | 4513.32 |
| fa562ef24d41361e476e748681810e1e | MG | 1 | 4099.99 | 4175.26 |
| c8460e4251689ba205045f3ea17884a1 | RS | 4 | 4080.0 | 4655.88 |
| ca27f3dac28fb1063faddd424c9d95fa | MG | 1 | 4059.0 | 4163.51 |
| 011875f0176909c5cf0b14a9138bb691 | SP | 1 | 3999.9 | 4016.91 |

### Q23: Customer Value Tier Segmentation (Spend + Frequency buckets)

| customer_segment | buyers | pct_buyers | segment_item_revenue | pct_revenue | avg_spend |
|---|---|---|---|---|---|
| Mid-Value One-Time (R$100-299) | 30855 | 32.48 | 5119041.85 | 37.93 | 165.91 |
| High-Value One-Time (>=R$300) | 7539 | 7.94 | 4765840.84 | 35.32 | 632.16 |
| Entry One-Time (<R$100) | 53702 | 56.54 | 2859049.62 | 21.19 | 53.24 |
| VIP Repeat (2+ ord, >=R$200) | 1292 | 1.36 | 561860.05 | 4.16 | 434.88 |
| Repeat Standard (2+ ord, <R$200) | 1595 | 1.68 | 188608.38 | 1.4 | 118.25 |

---
## `06_seller_analysis.sql` (2 queries)

### Q8: Top 15 sellers by Item Revenue (with units, orders, avg review, late rate)

| seller_id | seller_state | is_state_mismatch_vs_geo | orders | units_sold | item_revenue | pct_platform_rev | avg_review_score | late_delivery_pct |
|---|---|---|---|---|---|---|---|---|
| 4869f7a5dfa277a7dca6462dcf3b52b2 | SP | 0 | 1132 | 1156 | 229472.63 | 1.69 | 4.12 | 11.59 |
| 53243585a1d6dc2643021fd1853d8905 | BA | 0 | 358 | 410 | 222776.05 | 1.64 | 4.08 | 4.0 |
| 4a3ca9315b744ce9f8e9374361493884 | SP | 0 | 1806 | 1987 | 200472.92 | 1.47 | 3.8 | 10.98 |
| fa1c13f2614d7b5c4749cbc52fecda94 | SP | 0 | 585 | 586 | 194042.03 | 1.43 | 4.34 | 10.19 |
| 7c67e1448b00f6e969d365cea6b010ab | SP | 0 | 982 | 1364 | 187923.89 | 1.38 | 3.35 | 9.59 |
| 7e93a43ef30c4f03f38b393420bc753a | SP | 0 | 336 | 340 | 176431.87 | 1.3 | 4.21 | 5.59 |
| da8622b14eb17ae2831f4ac5b9dab84a | SP | 0 | 1314 | 1551 | 160236.57 | 1.18 | 4.07 | 7.3 |
| 7a67c85e85bb2ce8582c35f2203ad736 | SP | 0 | 1160 | 1171 | 141745.53 | 1.04 | 4.24 | 5.89 |
| 1025f0e2d44d7041d6cf58b6550e0bfa | SP | 0 | 915 | 1428 | 138968.55 | 1.02 | 3.85 | 9.23 |
| 955fee9216a65b617aa5c0531780ce60 | SP | 0 | 1287 | 1499 | 135171.7 | 0.99 | 4.05 | 8.08 |
| 46dc3b2cc0980fb8ec44634e21d2718e | RJ | 0 | 521 | 542 | 128111.19 | 0.94 | 4.18 | 6.31 |
| 6560211a19b47992c3666cc44a7e94c0 | SP | 0 | 1854 | 2033 | 123304.83 | 0.91 | 3.91 | 6.16 |
| 620c87c171fb2a6dd6e8bb4dec959fc6 | RJ | 0 | 740 | 798 | 114774.5 | 0.84 | 4.21 | 9.51 |
| 7d13fca15225358621be4086e1eb0964 | SP | 0 | 565 | 578 | 113628.97 | 0.84 | 4.0 | 11.91 |
| 5dceca129747e92ff8ef7a997dc4f8ca | SP | 0 | 325 | 346 | 112155.53 | 0.83 | 3.99 | 5.83 |

### Q19: Sellers with highest cancellation rates (min 20 orders to avoid tiny-sample noise)

| seller_id | seller_state | total_orders | canceled_orders | cancel_rate_pct |
|---|---|---|---|---|
| ffff564a4f9085cd26170f4732393726 | SP | 20 | 4 | 20.0 |
| 4c8b8048e33af2bf94f2eb547746a916 | SP | 23 | 4 | 17.39 |
| bc47d5d1490df2b36add65d733eafaba | SP | 24 | 2 | 8.33 |
| bacb1f0ed56ad24198f5810d2b3fe9a5 | SP | 42 | 3 | 7.14 |
| 4917cee8d902e13428c3ec4b1ca6f315 | SC | 33 | 2 | 6.06 |
| 23d7c96d4a1160db1c726b248601b25a | SP | 53 | 3 | 5.66 |
| 718539d38d07dd351c76db862760e2e2 | SP | 37 | 2 | 5.41 |
| f4c4daa86e30c7e5a553a8d518ac03a5 | PR | 20 | 1 | 5.0 |
| 392e0502231ae2f8b29994ef6398cd77 | SP | 20 | 1 | 5.0 |
| 82bd0703a4aefd6b599e5bfdaed378fb | SP | 21 | 1 | 4.76 |
| 784ba75dd9d20200c4caed3d7a77141a | SP | 21 | 1 | 4.76 |
| f615fe7efbef0f4f08fd3086bc7a3e60 | SP | 23 | 1 | 4.35 |
| 916c9de0b5ad957346eeeb12f332687e | PR | 23 | 1 | 4.35 |
| 3d5d0dc7073a299e31fa718ce1bc00b6 | RJ | 23 | 1 | 4.35 |
| 39d54ff918774174706fb065d7f9dc07 | SP | 23 | 1 | 4.35 |

---
## `07_geographic_analysis.sql` (2 queries)

### Q9: Top 15 states by Item Revenue with share, AOV, freight %, and late delivery %

| state | region | unique_buyers | total_orders | item_revenue | pct_revenue | aov_item | freight_burden_pct | avg_deliv_days | late_rate_pct |
|---|---|---|---|---|---|---|---|---|---|
| SP | Southeast | 40302 | 41746 | 5202955.05 | 38.28 | 125.75 | 12.14 | 8.76 | 5.89 |
| RJ | Southeast | 12384 | 12852 | 1824092.67 | 13.42 | 142.93 | 14.35 | 15.31 | 13.47 |
| MG | Southeast | 11259 | 11635 | 1585308.03 | 11.66 | 137.33 | 14.59 | 12.01 | 5.6 |
| RS | South | 5277 | 5466 | 750304.02 | 5.52 | 138.13 | 15.3 | 15.3 | 7.13 |
| PR | South | 4882 | 5045 | 683083.76 | 5.03 | 136.67 | 14.71 | 11.99 | 5.0 |
| SC | South | 3534 | 3637 | 520553.34 | 3.83 | 144.12 | 14.69 | 14.95 | 9.76 |
| BA | Northeast | 3277 | 3380 | 511349.99 | 3.76 | 152.28 | 16.38 | 19.34 | 14.0 |
| DF | Center-West | 2075 | 2140 | 302603.94 | 2.23 | 142.4 | 14.33 | 12.97 | 7.07 |
| GO | Center-West | 1952 | 2020 | 294591.95 | 2.17 | 146.78 | 15.28 | 15.61 | 8.12 |
| ES | Southeast | 1964 | 2033 | 275037.31 | 2.02 | 135.82 | 15.32 | 15.79 | 12.23 |
| PE | Northeast | 1609 | 1652 | 262788.03 | 1.93 | 159.46 | 18.45 | 18.45 | 10.8 |
| CE | Northeast | 1313 | 1336 | 227254.71 | 1.67 | 171.25 | 17.54 | 21.27 | 15.32 |
| PA | North | 949 | 975 | 178947.81 | 1.32 | 184.48 | 17.78 | 23.77 | 12.37 |
| MT | Center-West | 876 | 907 | 156453.53 | 1.15 | 173.26 | 15.96 | 18.06 | 6.77 |
| MA | Northeast | 726 | 747 | 119648.22 | 0.88 | 161.69 | 20.85 | 21.57 | 19.67 |

### Q22: Regional comparison (Macro-region behavior & operational performance)

| region | unique_buyers | orders | item_revenue | pct_revenue | aov_item | freight_burden_pct | avg_deliv_days | late_rate_pct | avg_review |
|---|---|---|---|---|---|---|---|---|---|
| Southeast | 65900 | 68266 | 8887393.06 | 65.39 | 131.26 | 13.14 | 10.75 | 7.45 | 4.11 |
| South | 13690 | 14148 | 1953941.12 | 14.38 | 139.15 | 14.93 | 14.03 | 7.04 | 4.13 |
| Northeast | 9140 | 9394 | 1545493.75 | 11.37 | 165.54 | 17.83 | 20.01 | 14.32 | 3.9 |
| Center-West | 5595 | 5782 | 870462.06 | 6.4 | 151.54 | 14.92 | 15.02 | 7.95 | 4.07 |
| North | 1794 | 1851 | 334353.71 | 2.46 | 181.91 | 18.53 | 22.59 | 9.8 | 3.96 |

---
## `08_delivery_analysis.sql` (3 queries)

### Q11 & Q12: Overall delivery SLA metrics (valid delivered orders only)

| valid_delivered_orders | on_time_orders | late_orders | on_time_rate_pct | late_rate_pct | avg_actual_days | avg_estimated_days | avg_days_overdue_when_late |
|---|---|---|---|---|---|---|---|
| 96470 | 88650 | 7820 | 91.89 | 8.11 | 12.56 | 23.74 | 9.56 |

### Q14: Relationship between delivery delay bucket and customer review score

| delay_bucket | reviewed_orders | avg_review_score | pct_5star | pct_1star |
|---|---|---|---|---|
| 1. 10+ days early | 56927 | 4.32 | 64.05 | 6.47 |
| 2. 3-10 days early | 26536 | 4.26 | 60.27 | 6.6 |
| 3. 0-3 days early | 4706 | 4.13 | 55.08 | 7.95 |
| 4. 0-3 days late | 2634 | 3.76 | 43.2 | 13.86 |
| 5. 3-7 days late | 1773 | 2.32 | 18.05 | 53.02 |
| 6. 7-14 days late | 1744 | 1.74 | 7.86 | 68.18 |
| 7. 14+ days late | 1504 | 1.71 | 6.98 | 69.55 |

### Q14b: Intra-state vs Inter-state shipping comparison (associated factor)

| shipping_scope | delivered_orders | avg_delivery_days | late_rate_pct |
|---|---|---|---|
| Cross-State Fulfillment | 61648 | 15.17 | 9.27 |
| Same-State Fulfillment | 34575 | 7.95 | 6.08 |
| Mixed Multi-Seller | 247 | 6.88 | 0.4 |

---
## `09_payment_analysis.sql` (3 queries)

### Q17: Most popular payment methods & total payment value

| payment_type | payment_rows | orders_using_method | total_payment_value | pct_of_payment_value | avg_txn_value | avg_installments |
|---|---|---|---|---|---|---|
| credit_card | 76795 | 76505 | 12542084.19 | 78.34 | 163.32 | 3.51 |
| boleto | 19784 | 19784 | 2869361.27 | 17.92 | 145.03 | 1.0 |
| voucher | 5775 | 3866 | 379436.87 | 2.37 | 65.7 | 1.0 |
| debit_card | 1529 | 1528 | 217989.79 | 1.36 | 142.57 | 1.0 |
| not_defined | 3 | 3 | 0.0 | 0.0 | 0.0 | 1.0 |

### Q18: Credit card installment distribution & average transaction value

| installment_band | txn_count | pct_of_txns | avg_payment_value | total_payment_value |
|---|---|---|---|---|
| 01 installments | 25455 | 33.15 | 95.87 | 2440445.43 |
| 02 installments | 12413 | 16.16 | 127.23 | 1579283.03 |
| 03 installments | 10461 | 13.62 | 142.54 | 1491103.8 |
| 04 installments | 7098 | 9.24 | 163.98 | 1163907.61 |
| 05 installments | 5239 | 6.82 | 183.47 | 961174.3 |
| 06 installments | 3920 | 5.1 | 209.85 | 822611.81 |
| 07 installments | 1626 | 2.12 | 187.67 | 305157.39 |
| 08 installments | 4268 | 5.56 | 307.74 | 1313423.34 |
| 09 installments | 644 | 0.84 | 203.44 | 131015.92 |
| 10 installments | 5328 | 6.94 | 415.09 | 2211577.34 |
| 11 installments | 23 | 0.03 | 124.93 | 2873.44 |
| 12+ installments | 318 | 0.41 | 375.23 | 119322.15 |

### Q18b: Single-method vs Split-payment orders (e.g., voucher + credit card)

| payment_pattern | orders | pct_orders | avg_order_payment |
|---|---|---|---|
| Single Payment Row | 95285 | 95.82 | 161.44 |
| Mixed Methods (e.g., Voucher + Card) | 2246 | 2.26 | 150.88 |
| Voucher Only | 1621 | 1.63 | 114.39 |
| Single Method, Split Rows | 288 | 0.29 | 351.85 |

---
## `10_advanced_analysis.sql` (3 queries)

### Q24: Category pairs frequently purchased together in the same order

| category_a | category_b | co_occurrence_orders |
|---|---|---|
| bed_bath_table | furniture_decor | 70 |
| bed_bath_table | home_confort | 43 |
| furniture_decor | housewares | 24 |
| baby | cool_stuff | 20 |
| bed_bath_table | housewares | 20 |
| baby | toys | 19 |
| baby | bed_bath_table | 17 |
| furniture_decor | garden_tools | 17 |
| health_beauty | sports_leisure | 14 |
| housewares | unknown | 14 |
| furniture_decor | home_construction | 13 |
| baby | furniture_decor | 12 |
| health_beauty | perfumery | 12 |
| bed_bath_table | health_beauty | 11 |
| construction_tools_lights | furniture_decor | 11 |

### Q25a: #1 revenue-generating category in each of the top 10 states (ROW_NUMBER)

| customer_state | top_category | item_rev | pct_of_state_rev |
|---|---|---|---|
| SP | bed_bath_table | 478284.52 | 9.19 |
| RJ | watches_gifts | 185379.65 | 10.16 |
| MG | health_beauty | 157558.3 | 9.94 |
| RS | bed_bath_table | 60270.74 | 8.03 |
| PR | watches_gifts | 59967.04 | 8.78 |
| SC | sports_leisure | 44116.9 | 8.48 |
| BA | health_beauty | 51367.91 | 10.05 |
| DF | watches_gifts | 32730.37 | 10.82 |
| GO | watches_gifts | 33257.72 | 11.29 |
| ES | watches_gifts | 29461.0 | 10.71 |

### Q25b: Average days between consecutive orders for repeat customers (LEAD)

| repeat_order_transitions | repeat_buyers_measured | avg_days_between_orders | min_days | max_days |
|---|---|---|---|---|
| 2934 | 2638 | 86.5 | 0.0 | 609.0 |

---
## SQL vs. Python / Dashboard Cross-Check

| Metric | SQL Result | Python / Dashboard | Diff | Status |
|---|---|---|---|---|
| total_orders | 99441 | 99441 | 0.0 | MATCH |
| unique_buyers | 96096 | 96096 | 0.0 | MATCH |
| total_item_rev | 13591643.7 | 13591643.7 | 0.0 | MATCH |
| total_gmv | 15843553.24 | 15843553.24 | 0.0 | MATCH |
| total_payment_val | 16008872.12 | 16008872.12 | 0.0 | MATCH |
| late_rate_pct | 8.11 | 8.11 | 0.0 | MATCH |
| repeat_rate_pct | 3.12 | 3.12 | 0.0 | MATCH |
| aov_item | 137.75 | 137.75 | 0.0 | MATCH |
