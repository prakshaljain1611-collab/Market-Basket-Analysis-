# Retail Market Basket Analysis

A B.Tech 2nd-year Data Analytics project analyzing retail transaction baskets using **Python (`pandas`, `matplotlib`, `sqlite3`, `openpyxl`, `nbconvert`)**, **Apriori Association Rule Mining**, **SQLite** (+ **Oracle-compatible SQL**), **Excel**, **Power BI** design, and **Streamlit** to discover frequently bought-together products, calculate **Support**, **Confidence**, and **Lift**, and drive data-backed bundling and store merchandising decisions.

---

## Project Overview & Problem
Retail stores generate thousands of multi-item receipts every month, yet without transaction-level basket analysis, managers cannot see which products consistently sell together, how promotions affect basket size and returns, or which regional and seasonal trends drive revenue. This project cleans messy retail point-of-sale logs, builds a relational star schema, mines Apriori association rules (`MAX_ITEMSET_LEN = 3`), verifies 100% SQL-to-Python pair-count agreement, and delivers interactive dashboards and Excel reports for cross-selling and category management.

---

## Key Results (Verified Outputs)
- **Transaction & Basket Volume:** `4,000` cleaned baskets, `13,419` line items, `20,070` total units sold across `500` registered customers (`30` SKUs across `6` categories).
- **Revenue & Profitability:** `$85,366.40` gross revenue, `$81,269.55` net revenue, `$35,264.40` gross profit (`41.31%` gross margin), `$20.32` average basket value, `5.02` average items per basket (`3.35` unique SKUs), and `3.75%` return rate.
- **Apriori Association Rules (`min_support = 0.02`, `min_confidence = 0.30`, `min_lift = 1.20`, `max_len = 3`):**
  - Mined `70` frequent itemsets (`30` 1-itemsets, `27` 2-itemsets, `13` 3-itemsets) and `129` association rules.
  - **Highest Lift (`7.3264`):** `Arabica Coffee Beans 250g, Croissant (4 Pack) -> Orange Juice 1L` (`76.74%` confidence, `4.95%` support).
  - **Household Trio (`6.6588` Lift):** `Dishwashing Liquid 750ml, Paper Towels (4 Rolls) -> Laundry Detergent 1L` (`75.24%` confidence, `5.78%` support).
  - **Italian Dinner Trio (`6.4886` Lift):** `Extra Virgin Olive Oil 500ml, Tomato Pasta Sauce 400g -> Penne Pasta 500g` (`76.24%` confidence, `5.37%` support).
  - **Highest-Support Pair (`14.03%` Support):** `Salted Butter 250g -> Whole Milk 1L` (`561` baskets, `70.74%` confidence, `2.2229` lift); `Whole Milk 1L` leads individual penetration at `31.82%` (`1,273` baskets).
- **Category & Regional Leaders:** `Dairy` leads gross revenue (`$22,802.70`, `35.28%` margin), while `Snacks` (`47.76%` margin) and `Bakery` (`46.59%` margin) are most profitable; `West` leads regions (`$23,305.93`, `1,144` baskets), and `November` peaks monthly revenue (`$8,860.55`, `+18.50%` MoM).
- **Discounts & Returns:** High discounts (`15–20%`) lower average net spend (`$18.16` vs. `$21.37` at `0%`) and raise the return rate (`6.73%` vs. `3.50%` at `0%` and `2.92%` at `5–10%`).
- **Verification & Acceptance Tests:** `430/430` product pairs matched identically between Python and SQL (`0` mismatches; `scripts/verify_pair_counts.py` = `PASS`), and `28/28` automated tests in `tests/test_pipeline.py` passed (`0` failures).

---

## Architecture & Methodology
1. **Data Cleaning (`scripts/clean_data.py`):** Removes exact/near duplicates, normalizes region/payment/segment strings, parses mixed dates, repairs missing/negative prices & quantities, maps missing/unknown customers to `'CUST-0000'`, removes logged unknown SKUs (`SKU-999`), and audits all `21` rules in `data/clean/data_quality_log.csv`.
2. **Star Schema & SQL (`sql/schema.sql`, `sql/views.sql`, `sql/queries.sql`):** Stores cleaned baskets in `data/market_basket.db` (`fact_transactions`, `fact_transaction_items`, `dim_date`, `dim_customer`, `dim_product`, `dim_region`) with 3 analytical views and 7 business queries (including `LAG()` and product-pair self-joins), plus Oracle-compatible SQL in `sql/oracle/`.
3. **Apriori Mining (`scripts/apriori_mba.py`):** Applies downward-closure pruning up to `MAX_ITEMSET_LEN = 3` and calculates:
   - $\text{Support}(X \to Y) = P(X \cap Y)$
   - $\text{Confidence}(X \to Y) = \frac{P(X \cap Y)}{P(X)}$
   - $\text{Lift}(X \to Y) = \frac{\text{Confidence}(X \to Y)}{P(Y)}$

---

## Folder Structure

```text
HCL PROJECT/
├── README.md
├── app/
│   └── streamlit_app.py
├── data/
│   ├── market_basket.db
│   ├── raw/
│   │   ├── customers.csv
│   │   ├── products.csv
│   │   ├── transaction_items.csv
│   │   └── transactions.csv
│   ├── clean/
│   │   ├── customers.csv
│   │   ├── data_quality_log.csv
│   │   ├── products.csv
│   │   ├── transaction_items.csv
│   │   └── transactions.csv
│   └── outputs/
│       ├── association_rules.csv
│       ├── frequent_itemsets.csv
│       ├── q1_monthly_sales_mom_trend.csv
│       ├── q2_sales_by_region_and_segment.csv
│       ├── q3_category_revenue_and_margin.csv
│       ├── q4_top_products_by_basket_penetration.csv
│       ├── q5_frequent_product_pairs.csv
│       ├── q6_discount_and_return_impact.csv
│       └── q7_weekday_vs_weekend_basket_size.csv
├── docs/
│   ├── Data_Dictionary.xlsx
│   ├── ER_Diagram.drawio
│   ├── ER_Diagram.png
│   ├── SRS_Market_Basket_Analysis.md
│   ├── demo_recording_script.md
│   ├── powerbi_and_excel_guide.md
│   └── project_specs_and_viva.md
├── notebooks/
│   └── market_basket_analysis.ipynb
├── reports/
│   ├── Market_Basket_Analysis.xlsx
│   ├── acceptance_test_report.md
│   ├── chart1_monthly_trend.png
│   ├── chart2_by_region.png
│   ├── chart3_by_category.png
│   ├── chart4_top_association_rules.png
│   ├── final_report.md
│   ├── kpis.json
│   └── test_results.csv
├── scripts/
│   ├── apriori_mba.py
│   ├── clean_data.py
│   ├── generate_data.py
│   ├── generate_kpis_and_charts.py
│   ├── run_sql_pipeline.py
│   └── verify_pair_counts.py
├── sql/
│   ├── queries.sql
│   ├── schema.sql
│   ├── views.sql
│   └── oracle/
│       ├── load_customers.ctl
│       ├── load_oracle.md
│       ├── queries_oracle.sql
│       └── schema_oracle.sql
└── tests/
    └── test_pipeline.py
```

---

## How to Run the Project & Tests

1. **Generate raw synthetic retail data (`data/raw/`):**
   ```powershell
   python scripts/generate_data.py
   ```
2. **Clean retail CSVs and write the data-quality log (`data/clean/`):**
   ```powershell
   C:\Users\ASHIKA\anaconda3\python.exe scripts/clean_data.py
   ```
3. **Build the SQLite star schema, views, and run all 7 retail SQL queries (`data/market_basket.db`, `data/outputs/`):**
   ```powershell
   python scripts/run_sql_pipeline.py
   ```
4. **Run Apriori mining, compute KPIs, and generate PNG charts (`data/outputs/`, `reports/`):**
   ```powershell
   C:\Users\ASHIKA\anaconda3\python.exe scripts/apriori_mba.py
   C:\Users\ASHIKA\anaconda3\python.exe scripts/generate_kpis_and_charts.py
   ```
5. **Run pair-count verification and the 28-case test suite:**
   ```powershell
   C:\Users\ASHIKA\anaconda3\python.exe scripts/verify_pair_counts.py
   C:\Users\ASHIKA\anaconda3\python.exe tests/test_pipeline.py
   ```
6. **Launch the Streamlit Market Basket dashboard (or open `notebooks/market_basket_analysis.ipynb`):**
   ```powershell
   C:\Users\ASHIKA\anaconda3\python.exe -m streamlit run app/streamlit_app.py
   ```

---

## Data Source & Assumptions
- **Synthetic Retail Dataset (`SEED = 42`, `2025-01-01` to `2025-12-31`):** `customers.csv` (`500` rows), `products.csv` (`30` SKUs across `6` categories), `transactions.csv` (`4,060` raw → `4,000` cleaned), and `transaction_items.csv` (`13,529` raw → `13,419` cleaned).
- **Assumptions:**
  1. All `4,000` cleaned transactions are included in KPIs and Apriori basket mining (binary product presence per `transaction_id`).
  2. Category gross revenue and gross profit use pre-discount `line_total` and `unit_cost`, whereas total net revenue applies `discount_pct`.
  3. Apriori mining uses `min_support = 0.02`, `max_itemset_len = 3`, `min_confidence = 0.30`, and `min_lift = 1.20`.
  4. Missing `store_region` / `payment_method` values are preserved as `'Unknown'` and missing/unknown `customer_id`s as `'CUST-0000'` (`Guest Customer`).

---

## Limitations
- **Apriori Maximum Itemset Length = 3:** Frequent itemsets are mined up to length `3` (`MAX_ITEMSET_LEN = 3`); 4+ item combinations are not enumerated.
- **Synthetic Data:** Generated programmatically (`SEED = 42`) rather than exported from a live POS system.
- **Power BI & Oracle Status:** No `.pbix` file was generated because Power BI Desktop is not installed locally, and `sql/oracle/` scripts have not been executed against a live Oracle instance (complete manual guides are provided).
- **Excel PivotTables & Demo Video:** Native PivotTables/slicers in `reports/Market_Basket_Analysis.xlsx` and a recorded video file are not generated programmatically; step-by-step instructions and `docs/demo_recording_script.md` are provided.

---

## Deliverables List & Demo Script
- **Data & Warehouse:** `data/raw/*.csv`, `data/clean/*.csv`, `data/market_basket.db`, `sql/schema.sql`, `sql/views.sql`, `sql/queries.sql`, `sql/oracle/*`
- **Analytics & Reports:** `data/outputs/*.csv`, `reports/kpis.json`, `reports/chart1..4.png`, `reports/Market_Basket_Analysis.xlsx`, `reports/acceptance_test_report.md`, `reports/final_report.md`, `reports/test_results.csv`
- **Interactive & Documentation:** `app/streamlit_app.py`, `notebooks/market_basket_analysis.ipynb`, `docs/Data_Dictionary.xlsx`, `docs/ER_Diagram.drawio`, `docs/ER_Diagram.png`, `docs/SRS_Market_Basket_Analysis.md`, `docs/powerbi_and_excel_guide.md`, `docs/project_specs_and_viva.md`, `docs/demo_recording_script.md`
- **Demo Recording Guide:** See `docs/demo_recording_script.md` (no video file is stored in the repository; run Streamlit locally via Step 6).
