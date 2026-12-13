# Final Project Report: Retail Market Basket Analysis

---

## 1. Abstract
This project analyzes `4,000` cleaned retail baskets (`13,419` line items, `20,070` total units sold) spanning `2025-01-01` to `2025-12-31` across `30` SKUs and `500` registered customers to uncover purchasing patterns, measure retail performance, and mine **Apriori association rules** (`Support`, `Confidence`, `Lift`). Using **Python (`pandas 3.0.3`, `matplotlib 3.11.0`, `openpyxl`, `sqlite3`, `nbconvert 7.17.1`)**, **SQLite** (plus **Oracle-compatible SQL**), **Excel**, **Power BI** design, and **Streamlit (`1.58.0`)**, the pipeline cleans `4,060` raw transactions and `13,529` raw line items, validates relational integrity, and computes business KPIs. Net revenue totals `$81,269.55` (`$85,366.40` gross, `41.31%` gross margin), averaging `$20.32` per basket and `5.02` items per basket, with a `3.75%` return rate. Apriori mining (`MAX_ITEMSET_LEN = 3`) extracts `70` frequent itemsets and `129` rules, led by `Arabica Coffee Beans 250g, Croissant (4 Pack) -> Orange Juice 1L` (`lift = 7.3264`, `confidence = 76.74%`, `support = 4.95%`). All `430/430` Python vs. SQL product pairs agree with `0` mismatches, and all `28/28` automated pipeline tests pass.

---

## 2. Problem
Retail store managers capture thousands of multi-item transactions, yet raw point-of-sale logs often contain duplicate receipts, missing prices, invalid quantities, and inconsistent region or payment labels. Without structured cleaning and basket-level analytics, retailers cannot reliably answer which products drive cross-selling, whether high discounts grow basket size or erode margins, or which regions and days of the week drive peak demand. This project builds an end-to-end Market Basket Analysis system to transform messy retail logs into validated KPIs, SQL analytics, Apriori product bundles, and interactive dashboards.

---

## 3. Data and Cleaning
A deterministic synthetic relational dataset (`SEED = 42`) was generated into `data/raw/` (`customers.csv`: `500` rows; `products.csv`: `30` rows; `transactions.csv`: `4,060` rows; `transaction_items.csv`: `13,529` rows) with controlled data-quality problems. Cleaning was performed by `scripts/clean_data.py` without silently dropping rows; every duplicate removal or unknown-SKU removal is explicitly counted and logged in `data/clean/data_quality_log.csv` (`21` rules), yielding `4,000` baskets and `13,419` valid line items.

### Data-Quality Cleaning Log (`data/clean/data_quality_log.csv`)

| Issue | Rule Applied | Rows Affected |
| :--- | :--- | ---: |
| `inconsistent_customer_segment` | Normalized segment casing, whitespace, and abbreviations (`Reg`/`V.I.P`) to `Regular`/`VIP`/`New`. | 25 |
| `missing_customer_city` | Filled missing `city` values in `customers.csv` with `'Unknown'`. | 10 |
| `exact_duplicate_transactions` | Removed exact duplicate rows in `transactions.csv` keeping first occurrence. | 40 |
| `missing_payment_method` | Filled missing `payment_method` values with `'Unknown'` and flagged rows. | 81 |
| `inconsistent_payment_text` | Normalized `payment_method` variants (`Credit Card`/`E-Wallet`) to `UPI`/`Card`/`Cash`/`Wallet`. | 159 |
| `near_duplicate_transactions` | Removed remaining duplicate `transaction_id` rows after text normalization. | 20 |
| `missing_store_region` | Filled missing `store_region` values with `'Unknown'` and flagged rows. | 80 |
| `inconsistent_region_text` | Normalized `store_region` casing, spaces, and abbreviations (`Nrt`/`Sth`/`Wst`). | 160 |
| `inconsistent_transaction_date_format` | Parsed `DD/MM/YYYY HH:MM` timestamps and standardized to `YYYY-MM-DD HH:MM:SS`. | 80 |
| `missing_customer_id` | Assigned missing `customer_id` values to guest ID `'CUST-0000'` and flagged rows. | 120 |
| `invalid_unknown_customer_id` | Replaced unknown `customer_id` references (`CUST-9999`) with `'CUST-0000'`. | 25 |
| `invalid_discount_pct` | Reset out-of-range `discount_pct` values (`< 0` or `> 100`) to `0` and flagged rows. | 30 |
| `duplicate_transaction_items` | Removed exact duplicate rows in `transaction_items.csv` keeping first occurrence. | 90 |
| `invalid_unknown_product_id` | Removed line items referencing unknown `product_id` (`'SKU-999'`) absent from `products.csv`. | 20 |
| `invalid_item_quantity` | Reset non-positive `quantity` values (`<= 0`) to `1` and flagged rows. | 45 |
| `missing_item_unit_price` | Imputed missing `unit_price` in `transaction_items.csv` from `products.csv`. | 220 |
| `invalid_negative_item_price` | Replaced negative/invalid `unit_price` values from `products.csv` and flagged rows. | 30 |
| `duplicate_customer_ids` / `duplicate_product_ids` / `duplicate_basket_product_lines` / `orphan_transaction_items` | Validated uniqueness and referential match across cleaned tables. | 0 |

---

## 4. Design
The database (`sql/schema.sql`) uses a **Star Schema** with two fact tables (`fact_transactions` at basket grain, `4,000` rows; `fact_transaction_items` at line-item grain, `13,419` rows) linked to `4` dimension tables:
- **`dim_date` (`365` rows):** Calendar attributes (`year_num`, `quarter_num`, `month_num`, `day_of_week`, `is_weekend`).
- **`dim_customer` (`501` rows):** `500` registered customers plus `'CUST-0000'` (`Guest Customer`) for referential integrity.
- **`dim_product` (`30` rows):** `product_id`, `product_name`, `category`, `unit_price`, and `unit_cost`.
- **`dim_region` (`5` rows):** `North`, `South`, `East`, `West`, and `Unknown`.

All tables enforce primary keys, foreign keys, and `CHECK` constraints (`quantity > 0`, `unit_price > 0`, `discount_pct BETWEEN 0 AND 100`, `is_returned IN (0, 1)`). The BI layer mirrors this star schema in Power BI (3 report pages + 1 Drill-Through page) and Streamlit (`app/streamlit_app.py`).

---

## 5. Implementation
1. **Data Generation (`scripts/generate_data.py`):** Generated 4 retail CSVs into `data/raw/` (`SEED = 42`).
2. **Data Cleaning (`scripts/clean_data.py`):** Cleaned all tables, calculated `line_total`, `unique_skus`, `item_count`, `gross_amount`, and `net_amount`, and wrote `data/clean/`.
3. **SQLite Pipeline (`scripts/run_sql_pipeline.py`):** Loaded `data/market_basket.db` from `sql/schema.sql` and ran `7` queries in `sql/queries.sql` (`JOIN`, `GROUP BY`, `CASE`, `LAG()`, SQL self-join pair mining) into `data/outputs/`.
4. **Apriori & Visualizations (`scripts/apriori_mba.py`, `scripts/generate_kpis_and_charts.py`):** Implemented level-wise Apriori mining (`min_support = 0.02`, `max_len = 3`, `min_confidence = 0.30`, `min_lift = 1.20`), exporting `frequent_itemsets.csv` (`70` itemsets), `association_rules.csv` (`129` rules), `reports/kpis.json`, and 4 PNG charts.
5. **Notebook & Interactive App (`notebooks/market_basket_analysis.ipynb`, `app/streamlit_app.py`):** Executed the 18-cell notebook via `nbconvert 7.17.1` and verified the Streamlit app with `AppTest`.

---

## 6. Results

### Summary Retail & MBA KPIs (`reports/kpis.json`)

| Metric | Verified Value |
| :--- | ---: |
| Total Baskets | 4,000 |
| Total Line Items | 13,419 |
| Total Units Sold | 20,070 |
| Unique Registered Customers | 500 |
| Total Gross Revenue | $85,366.40 |
| Total Net Revenue | $81,269.55 |
| Total Gross Profit | $35,264.40 |
| Gross Margin % | 41.31% |
| Average Basket Value | $20.32 |
| Average Items per Basket | 5.02 |
| Average Unique SKUs per Basket | 3.35 |
| Return Rate % | 3.75% |
| Frequent Itemsets (`k = 1..3`) | 70 (`30` / `27` / `13`) |
| Association Rules | 129 |

### Category Performance (`reports/kpis.json` & `data/outputs/q3_category_revenue_and_margin.csv`)

| Category | Baskets | Units Sold | Gross Revenue ($) | Gross Profit ($) | Gross Margin % |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Dairy | 2,409 | 5,723 | 22,802.70 | 8,045.90 | 35.28% |
| Beverages | 1,713 | 3,199 | 17,495.40 | 7,244.60 | 41.41% |
| Fresh Produce | 1,419 | 3,713 | 15,785.40 | 6,674.40 | 42.28% |
| Household | 1,240 | 2,971 | 14,154.60 | 6,165.35 | 43.56% |
| Bakery | 1,384 | 2,210 | 7,804.30 | 3,636.40 | 46.59% |
| Snacks | 1,048 | 2,254 | 7,324.00 | 3,497.75 | 47.76% |

### Regional Performance & Top Apriori Rules

| Segment / Rule | Key Metric |
| :--- | :--- |
| **Top Region (`West`)** | `$23,305.93` net revenue, `1,144` baskets, `$20.37` avg basket |
| **2nd Region (`South`)** | `$19,859.25` net revenue, `956` baskets, `$20.77` avg basket |
| **Top Rule by Lift** | `Arabica Coffee Beans 250g, Croissant (4 Pack) -> Orange Juice 1L` (`lift = 7.3264`, `conf = 76.74%`, `sup = 4.95%`) |
| **Top Rule by Support** | `Salted Butter 250g -> Whole Milk 1L` (`sup = 14.03%`, `conf = 70.74%`, `lift = 2.2229`) |
| **Top Anchor SKU** | `Whole Milk 1L` (`1,273` baskets, `31.82%` support, `1,900` units) |

---

## 7. Insights and Recommendations

### Key Insights
1. **High-Lift Breakfast, Household, and Dinner Bundles:** Apriori mining uncovered strong multi-item associations: `Arabica Coffee Beans 250g + Croissant (4 Pack) -> Orange Juice 1L` (`lift = 7.3264`, `76.74%` confidence), `Dishwashing Liquid 750ml + Paper Towels (4 Rolls) -> Laundry Detergent 1L` (`lift = 6.6588`, `75.24%` confidence, `5.78%` support), and `Extra Virgin Olive Oil 500ml + Tomato Pasta Sauce 400g -> Penne Pasta 500g` (`lift = 6.4886`, `76.24%` confidence, `5.37%` support).
2. **Traffic-Driver vs. High-Margin Categories:** `Dairy` generates the largest gross revenue (`$22,802.70`) at the lowest margin (`35.28%`), whereas `Snacks` (`47.76%` margin) and `Bakery` (`46.59%` margin) deliver higher profitability per dollar sold.
3. **Strong Weekend & Q4 Seasonality:** `Saturday` (`717` baskets, `$14,393.25`) and `Sunday` (`702` baskets, `$14,543.36`) outperform `Monday` (`427` baskets, `$8,677.71`). Monthly revenue peaks in `November` (`$8,860.55`, `+18.50%` MoM) and `December` (`$7,740.02`).
4. **High Discounts Hurt Net Spend and Increase Returns:** Baskets with `15–20%` discounts (`550` baskets) average `5.07` items (compared to `5.04` at `0%` discount) while reducing net spend (`$18.16` vs. `$21.37`) and raising the return rate to `6.73%` (compared to `3.50%` at `0%` and `2.92%` at `5–10%`).

### Recommendations
1. **Deploy Cross-Category Bundles:** Combine `Whole Milk 1L` (`31.82%` basket penetration) and `Arabica Coffee Beans 250g` (`22.30%` support, `$11,288.00` revenue) with high-margin `Bakery` (`46.59%` margin) and `Snacks` (`47.76%` margin) items such as the `Coffee + Croissant + Orange Juice` (`lift = 7.33`) and `Cola + Potato Chips + Cookies` (`lifts = 4.52–4.64`) bundles.
2. **Shift Promotions from Flat 15–20% Discounts to Bundle Thresholds:** Replace blanket `15–20%` markdowns (`6.73%` return rate) with `5–10%` targeted bundle discounts (`2.92%` return rate) triggered when shoppers add `3+` companion items.
3. **Align Inventory with West Region & Weekend/Q4 Peaks:** Prioritize stock levels for top staples in `West` (`$23,305.93`) and schedule replenishment ahead of `Saturday–Sunday` (`1,419` baskets) and `October–December` surges.

---

## 8. Testing
Both the pair-count verification script (`scripts/verify_pair_counts.py`) and the expanded 28-case validation suite (`tests/test_pipeline.py`) were executed against `data/clean/`, `data/outputs/association_rules.csv`, `reports/kpis.json`, and `data/market_basket.db`, saving results to `reports/test_results.csv` and `reports/acceptance_test_report.md`:
- **Test Suite Result:** `28/28` tests **PASSED**, `0` **FAILED**.
- **Python vs. SQL Pair Agreement:** `430` Python product pairs compared against `430` SQLite self-join pairs with **`0` missing pairs** and **`0` metric mismatches** (`Verification Status: PASS`).
- **Core & Edge Checks Verified:** Zero duplicate primary keys (`T01`–`T05`), zero missing required fields (`T06`–`T09`), valid ranges and Apriori rule bounds (`T10`–`T14`), exact Python-to-SQL totals (`T15`–`T18`), zero unmatched foreign keys (`T19`–`T24`), single-item baskets (`T25`), rare-item pruning (`T26`), duplicate line deduplication (`T27`), and full pair-count agreement (`T28`).
- **Notebook, Excel & Streamlit Checks:** `notebooks/market_basket_analysis.ipynb` executed cleanly (`18` cells, `0` errors), `docs/Data_Dictionary.xlsx` and `reports/Market_Basket_Analysis.xlsx` re-opened cleanly in `openpyxl`, and `app/streamlit_app.py` passed `AppTest` (`0` exceptions).

---

## 9. Limitations
- **Apriori Maximum Itemset Length = 3:** `scripts/apriori_mba.py` sets `MAX_ITEMSET_LEN = 3` (1-, 2-, and 3-itemsets); 4+ item combinations are not mined.
- **Synthetic Data:** Transactions were generated deterministically (`SEED = 42`) rather than extracted from a live retail POS database.
- **Binary Basket Assumption:** Apriori mining evaluates product presence/absence per basket rather than quantity weighting.
- **Unverified External Tools:** Power BI Desktop and Oracle Database are not installed locally, so no `.pbix` file was generated and `sql/oracle/` scripts were not executed in an Oracle instance. Native Excel PivotTables/slicers and a recorded video file were not generated programmatically (manual guides are provided in `docs/`).

---

## 10. Conclusion
The converted Market Basket Analysis pipeline provides a complete, verified retail analytics workflow from raw transaction ingestion and cleaning to star-schema SQL querying, Apriori rule discovery, and interactive dashboards. Using the discovered co-purchase rules (`lift` up to `7.33`) alongside margin-aware `5–10%` bundle promotions, retailers can raise basket value while keeping return rates low.

---

## 11. References
1. **Data Generation & Cleaning:** `scripts/generate_data.py`, `scripts/clean_data.py`, `data/clean/data_quality_log.csv`, `docs/Data_Dictionary.xlsx`
2. **SQLite & Oracle SQL:** `sql/schema.sql`, `sql/views.sql`, `sql/queries.sql`, `scripts/run_sql_pipeline.py`, `sql/oracle/*`, `docs/ER_Diagram.drawio`, `docs/ER_Diagram.png`
3. **Apriori, KPIs & Visualizations:** `scripts/apriori_mba.py`, `data/outputs/frequent_itemsets.csv`, `data/outputs/association_rules.csv`, `scripts/generate_kpis_and_charts.py`, `reports/kpis.json`
4. **Notebook, Dashboard, Excel & Docs:** `notebooks/market_basket_analysis.ipynb`, `app/streamlit_app.py`, `reports/Market_Basket_Analysis.xlsx`, `docs/SRS_Market_Basket_Analysis.md`, `docs/powerbi_and_excel_guide.md`, `docs/project_specs_and_viva.md`, `docs/demo_recording_script.md`
5. **Verification & Testing:** `scripts/verify_pair_counts.py`, `tests/test_pipeline.py`, `reports/test_results.csv`, `reports/acceptance_test_report.md`
