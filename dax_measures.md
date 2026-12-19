# Phase 6: Documented DAX Measures Table (`_Measures`)

Create a dedicated blank table named `_Measures` in Power BI Desktop (`Enter Data` → blank column → hide it after adding measures) and store every formula below inside display folders (`01 Revenue`, `02 Orders & Customers`, `03 Delivery SLA`, `04 Reviews & Payments`, `05 Time Intelligence`).

> All measures respect the **Phase 2 Star Schema** (`DIM_DATE[date_key]` active on purchase dates; `DIM_CUSTOMERS[customer_unique_id]` for real buyer counts; zero fan-out).

---

| # | Measure Name | DAX Formula | Explanation & Business Meaning | Required Filter Context |
|---:|---|---|---|---|
| 1 | **Total Order Item Value** | `SUM(FACT_ORDER_ITEMS[price])` | Total product sales excluding freight (`R$ 13,591,643.70` baseline). Use instead of payment value for product revenue reporting. | Date, State/Region, Product Category, Seller, Order Status (via `DIM_DATE`/`DIM_CUSTOMERS`/`DIM_PRODUCTS`/`DIM_SELLERS`). |
| 2 | **Total Freight Value** | `SUM(FACT_ORDER_ITEMS[freight_value])` | Total shipping fees billed across all items (`R$ 2,251,909.54`). | Same as above. |
| 3 | **Total GMV** | `[Total Order Item Value] + [Total Freight Value]` | Gross Merchandise Value (`R$ 15,843,553.24`). Clearly distinct from Payment Value (`R$ 16,008,872.12`). | Same as above. |
| 4 | **Total Orders** | `DISTINCTCOUNT(FACT_ORDERS[order_id])` | Unique orders placed (`99,441`), including non-delivered statuses. | Date (`purchase_date_key`), Customer State/Region, Order Status. **Do not slice directly by Category without a cross-filter bridge or `FACT_ORDER_ITEMS[order_id]`.** |
| 5 | **Unique Customers** | `DISTINCTCOUNT(DIM_CUSTOMERS[customer_unique_id])` | Distinct real buyers (`96,096`). **Never use `customer_id`** (which equals 99,441 order proxies). | Filter `DIM_CUSTOMERS` via `CROSSFILTER` or compute over `CALCULATETABLE(VALUES(DIM_CUSTOMERS[customer_unique_id]), FACT_ORDERS)`. Recommended exact version: `CALCULATE(DISTINCTCOUNT(DIM_CUSTOMERS[customer_unique_id]), FACT_ORDERS)`. |
| 6 | **Total Products Sold** | `COUNTROWS(FACT_ORDER_ITEMS)` | Total item units sold (`112,650`). Each row in `FACT_ORDER_ITEMS` equals 1 unit. | Any dimension linked to `FACT_ORDER_ITEMS`. |
| 7 | **Average Order Value** | `DIVIDE([Total Order Item Value], DISTINCTCOUNT(FACT_ORDER_ITEMS[order_id]))` | Average item revenue per order containing items (`R$ 137.75` across 98,666 orders). Using `DISTINCTCOUNT` avoids dividing by line-item rows! | Date, State, Category, Seller. |
| 8 | **Average Review Score** | `CALCULATE(AVERAGE(FACT_REVIEWS[review_score]), FACT_REVIEWS[is_latest_for_order] = TRUE())` | Order-deduplicated CSAT score (`4.09 / 5` across 98,673 reviewed orders). Prevents double-counting orders with 2–3 reviews. | `review_creation_date_key` (active) or Customer attributes. |
| 9 | **Average Freight Value** | `AVERAGE(FACT_ORDER_ITEMS[freight_value])` | Mean shipping cost per item line (`R$ 19.99`). | Product Category, Seller, State. |
| 10 | **Delivered Orders** | `CALCULATE([Total Orders], FACT_ORDERS[order_status] = "delivered")` | Total delivered orders (`96,478`). | Date, Customer State/Region. |
| 11 | **Cancelled Orders** | `CALCULATE([Total Orders], FACT_ORDERS[order_status] = "canceled")` | Total canceled orders (`625`). | Date, Customer State/Region. |
| 12 | **Late Delivered Orders** | `CALCULATE([Total Orders], FACT_ORDERS[is_delivered_valid] = TRUE(), FACT_ORDERS[is_late_delivery] = TRUE())` | Delivered orders received after `order_estimated_delivery_date` (`~7,820–7,826` depending on rounding). | Date, Customer State/Region. |
| 13 | **On-Time Delivery Rate** | `DIVIDE(CALCULATE([Total Orders], FACT_ORDERS[is_delivered_valid] = TRUE(), FACT_ORDERS[is_late_delivery] = FALSE()), CALCULATE([Total Orders], FACT_ORDERS[is_delivered_valid] = TRUE()))` | Share of valid delivered orders arriving on/before promised date (`91.89%`). Excludes the 8 `delivered` rows missing delivery dates. | Date, Customer State/Region. |
| 14 | **Late Delivery Rate** | `DIVIDE([Late Delivered Orders], CALCULATE([Total Orders], FACT_ORDERS[is_delivered_valid] = TRUE()))` | Share of valid delivered orders arriving late (`8.11%`). | Date, Customer State/Region. |
| 15 | **Repeat Customer Rate** | `VAR BuyerOrders = ADDCOLUMNS(VALUES(DIM_CUSTOMERS[customer_unique_id]), "@Ord", CALCULATE(DISTINCTCOUNT(FACT_ORDERS[order_id]))) RETURN DIVIDE(COUNTROWS(FILTER(BuyerOrders, [@Ord] >= 2)), COUNTROWS(BuyerOrders))` | Percentage of unique buyers placing 2+ orders (`3.12%` overall). Respects any date/region slicer cleanly. | Date, Customer State/Region (note: slicing to short windows lowers observed repeat rate). |
| 16 | **Revenue Contribution %** | `DIVIDE([Total Order Item Value], CALCULATE([Total Order Item Value], ALL(DIM_PRODUCTS[product_category_en])))` | Each category's share of total item revenue across all categories. Swap `ALL()` for `ALLSELECTED()` if you want share of the currently filtered view. | `DIM_PRODUCTS[product_category_en]` on visual axis. |
| 17 | **Month-over-Month Growth %** | `VAR CurRev = [Total Order Item Value] VAR PrevRev = CALCULATE([Total Order Item Value], DATEADD(DIM_DATE[date_key], -1, MONTH)) RETURN IF(SELECTEDVALUE(DIM_DATE[is_complete_reporting_month]) = TRUE() && NOT ISBLANK(PrevRev), DIVIDE(CurRev - PrevRev, PrevRev))` | MoM item revenue growth, automatically suppressing partial boundary months (`2016-09`–`2016-12`, `2018-09`–`2018-10`). | `DIM_DATE[year_month]` on axis; mark `DIM_DATE` as **Date Table** on `date_key`. |
| 18 | **Running Total Revenue** | `CALCULATE([Total Order Item Value], FILTER(ALLSELECTED(DIM_DATE[date_key]), DIM_DATE[date_key] <= MAX(DIM_DATE[date_key])))` | Cumulative item revenue across the selected timeline. | `DIM_DATE` marked as Date Table; sorted chronologically. |
| 19 | **Total Payment Value** | `SUM(FACT_PAYMENTS[payment_value])` | Gross payment collections (`R$ 16,008,872.12`). **Always label separately from Item Revenue.** | Date, Payment Type, Customer State/Region. |
| 20 | **Delivered Orders (by Delivery Date)** | `CALCULATE([Delivered Orders], USERELATIONSHIP(DIM_DATE[date_key], FACT_ORDERS[delivered_date_key]))` | Demonstrates role-playing date switching using the **inactive** `delivered_date_key` relationship. | `DIM_DATE` on visual axis. |

---

### Common DAX Pitfalls Avoided
- **No `AVERAGE(FACT_ORDER_ITEMS[price])` for AOV** (that gives average *item* price R\$ 120.65, not average *order* value R\$ 137.75).
- **No `DISTINCTCOUNT(customer_id)` for Unique Buyers** (that returns 99,441 orders instead of 96,096 people).
- **No mixing `FACT_PAYMENTS[payment_value]` with `FACT_ORDER_ITEMS[price]` inside a single row expression** (prevents hidden many-to-many inflation).
- **Always validate `DIM_DATE` is marked as a Date Table** on a true Date-typed column so `DATEADD()` works cleanly.
