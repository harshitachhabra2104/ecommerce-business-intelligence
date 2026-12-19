# Power BI Desktop — Ready-to-Use Power Query (M) Scripts & 5-Minute Build Guide

> **Why isn't `.pbix` pre-generated?** Power BI Desktop `.pbix` files are proprietary compressed binary packages created exclusively inside **Power BI Desktop** on Windows. Every table, theme, relationship, and DAX measure is pre-built here so you can assemble the exact 5-page `.pbix` in ~5–10 minutes.

---

## Step 1: Create a Folder Parameter (`pStarSchemaPath`)
In Power Query Editor → **Manage Parameters → New Parameter**:
- **Name:** `pStarSchemaPath`
- **Type:** `Text`
- **Current Value:** `C:\Users\ADMIN\.gemini\antigravity\scratch\ecommerce-business-intelligence\data\processed\star_schema`

---

## Step 2: Load All 9 Tables Preserving 5-Digit Text ZIP Codes

### Template (Use for `DIM_CUSTOMERS`, `DIM_SELLERS`, `DIM_GEOLOCATION`)
```powerquery
let
    Source = Csv.Document(
        File.Contents(pStarSchemaPath & "\DIM_CUSTOMERS.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(Promoted, {
        {"customer_id", type text},
        {"customer_unique_id", type text},
        {"zip_code_prefix", type text},
        {"customer_city", type text},
        {"customer_state", type text},
        {"customer_region", type text},
        {"has_geo_match", type logical}
    })
in
    ChangedTypes
```
> **Critical:** Keep `zip_code_prefix` as `type text` so São Paulo ZIP codes starting with `0` (`"01310"`) are never corrupted.

### `DIM_DATE`
```powerquery
let
    Source = Csv.Document(
        File.Contents(pStarSchemaPath & "\DIM_DATE.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(Promoted, {
        {"date_key", type date},
        {"year", Int64.Type},
        {"quarter", Int64.Type},
        {"month", Int64.Type},
        {"day_of_month", Int64.Type},
        {"day_of_week_num", Int64.Type},
        {"is_weekend", type logical},
        {"is_complete_reporting_month", type logical}
    })
in
    ChangedTypes
```
After loading, click **Table Tools → Mark as date table → `date_key`**.

*(Load the remaining 7 CSVs — `DIM_GEOLOCATION`, `DIM_SELLERS`, `DIM_PRODUCTS`, `FACT_ORDERS`, `FACT_ORDER_ITEMS`, `FACT_PAYMENTS`, `FACT_REVIEWS` — directly via **Get Data → Text/CSV** and set `*_date_key` columns to `Date` and `zip_code_prefix` to `Text`.)*

---

## Step 3: Import Theme & Wire Relationships
1. **View → Themes → Browse for themes →** select `powerbi/olist_executive_theme.json`.
2. In **Model View**, configure relationships exactly as tabled in `documentation/data_model.md` (`1:*`, **Single** cross-filter, `delivered_date_key` and `estimated_date_key` and `DIM_GEOLOCATION → DIM_SELLERS` set **Inactive**).

---

## Step 4: Add `_Measures` Table & Build the 5 Pages
1. **Home → Enter Data →** name table `_Measures`, add all 20 formulas from `documentation/dax_measures.md`, hide `Column1`.
2. Mirror the 5 pages already live at `http://127.0.0.1:8050`:
   1. `Executive Overview`
   2. `Sales & Products`
   3. `Customer Intelligence`
   4. `Delivery & Operations`
   5. `Payments & Satisfaction`
3. Save as `powerbi/ecommerce_dashboard.pbix` and capture 5 PNG screenshots into `powerbi/dashboard_screenshots/`.

> **Disk Space Reminder:** Ensure you free 2–3 GB on `C:` before opening Power BI Desktop, as it caches temporary VertiPaq workspaces on `C:`.
