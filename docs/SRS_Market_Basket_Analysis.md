# Software Requirements Specification (SRS): Market Basket Analysis

---

## 1. Introduction
This Software Requirements Specification (SRS) defines the functional, non-functional, architectural, dataset, and acceptance requirements for the **Market Basket Analysis** project (**Retail and E-commerce** domain). It documents the end-to-end system implemented across **Python**, **SQLite**, **Oracle-compatible SQL**, **Excel**, **Power BI**, and **Streamlit**.

---

## 2. Project Purpose
Retail and e-commerce stores process thousands of multi-item receipts, yet raw point-of-sale (POS) logs contain duplicates, missing prices, invalid quantities, and inconsistent labels. The purpose of this project is to clean retail transaction records, store them in a star-schema warehouse, apply the **Apriori algorithm** to mine frequent itemsets and association rules (**Support**, **Confidence**, **Lift**), validate SQL-to-Python consistency, and deliver interactive business dashboards for bundling and merchandising decisions.

---

## 3. Scope
- **In Scope:** Ingestion and cleaning of historical retail CSVs (`customers.csv`, `products.csv`, `transactions.csv`, `transaction_items.csv`), data-quality audit logging, SQLite star schema with views and 7 analytical queries (plus Oracle SQL equivalents), Apriori mining (`k = 1..3`), KPI and chart generation, an executed Jupyter notebook, an interactive Streamlit dashboard, Excel analysis workbook, Power BI model specification, and automated pipeline verification.
- **Out of Scope:** Live POS hardware integration, real-time checkout streaming APIs, automated ERP procurement, and live Oracle/Power BI Desktop execution in environments where those tools are absent.

---

## 4. Functional Requirements

| ID | Requirement | Priority |
| :--- | :--- | :--- |
| **FR1** | **Data Ingestion:** Read raw retail CSVs (`customers.csv`, `products.csv`, `transactions.csv`, `transaction_items.csv`) from `data/raw/` using Python and Excel. | High |
| **FR2** | **Data Cleaning & Audit Logging:** Remove exact/near duplicates, normalize region/payment/segment text, standardize mixed `transaction_date` formats, repair missing/negative prices and quantities, map missing/unknown customers to `'CUST-0000'`, remove logged unknown SKUs (`SKU-999`), and record every fix in `data/clean/data_quality_log.csv` without silent drops. | High |
| **FR3** | **Basket Creation:** Construct transaction-level product sets (`frozenset` of unique product names per `transaction_id`) and enrich `transactions.csv` with `unique_skus`, `item_count`, `gross_amount`, and `net_amount`. | High |
| **FR4** | **Apriori Frequent Itemset Mining:** Generate frequent 1-, 2-, and 3-itemsets (`MAX_ITEMSET_LEN = 3`) above `min_support = 0.02` using downward-closure pruning (`scripts/apriori_mba.py`). | High |
| **FR5** | **Association Rule Generation:** Derive rules (`antecedents -> consequents`) calculating `support`, `confidence`, `lift`, `leverage`, and `conviction` filtered by `min_confidence = 0.30` and `min_lift = 1.20`. | High |
| **FR6** | **SQL Star Schema & Analytical Queries:** Build `data/market_basket.db` (`sql/schema.sql`, `sql/views.sql`) and execute 7 SQL queries (`sql/queries.sql`), including product-pair self-joins, `CASE` tiers, and `LAG()` window functions, plus Oracle-compatible SQL scripts (`sql/oracle/`). | High |
| **FR7** | **KPIs, Charts & Excel Workbook:** Compute retail and MBA KPIs into `reports/kpis.json`, generate 4 labeled PNG charts, and build `reports/Market_Basket_Analysis.xlsx` with formulas and charts. | Medium |
| **FR8** | **Dashboard Visualization:** Provide an interactive Streamlit app (`app/streamlit_app.py`) with sidebar filters, 4 KPI tiles, 3 charts, and a product cross-sell recommender, plus a complete Power BI 3-page report guide. | Medium |
| **FR9** | **Automated Pair & Pipeline Verification:** Verify Python-vs-SQL pair-count agreement (`scripts/verify_pair_counts.py`) and run 28 pipeline/edge-case tests (`tests/test_pipeline.py`). | High |

---

## 5. Non-Functional Requirements

| ID | Category | Requirement | Verification / Measurement |
| :--- | :--- | :--- | :--- |
| **NFR1** | **Performance** | Data cleaning, SQLite loading, Apriori mining, and charting must finish within 30 seconds on the 4,000-basket dataset. | Timed command execution (`generate_data.py`, `clean_data.py`, `run_sql_pipeline.py`, `apriori_mba.py`). |
| **NFR2** | **Reliability** | All pipeline scripts must run deterministically (`SEED = 42`) and enforce SQLite `PRIMARY KEY`, `FOREIGN KEY`, and `CHECK` constraints without failures. | Re-running scripts produces identical outputs; `28/28` tests in `tests/test_pipeline.py` pass. |
| **NFR3** | **Usability** | Streamlit dashboard, charts, and Excel workbook must feature readable labels, clear axis titles, semantic colors, and intuitive filters. | Visual inspection of generated PNGs and `AppTest` execution on `app/streamlit_app.py`. |
| **NFR4** | **Maintainability** | Code must be modular across `scripts/`, `sql/`, `app/`, `notebooks/`, and `tests/` with clear docstrings and comments. | Code structure inspection and isolated script execution. |
| **NFR5** | **Data Quality** | Zero duplicate keys, zero missing mandatory fields, valid numeric ranges, and 100% Python-to-SQL reconciliation. | Automated assertions `T01`–`T28` and `verify_pair_counts.py` reporting `0` mismatches. |

---

## 6. Hardware and Software Requirements
- **Hardware:** Standard student/developer PC (64-bit OS, 4+ GB RAM, 500 MB free disk space).
- **Software:** Windows 10/11 (or Linux/macOS), Python 3.10+ (verified on Python 3.14 / Anaconda Python with `pandas 3.0.3`, `matplotlib 3.11.0`, `openpyxl`, `streamlit 1.58.0`, `nbformat 5.10.4`, `nbconvert 7.17.1`), SQLite 3, Microsoft Excel, draw.io (optional viewer for `.drawio`), Power BI Desktop (optional for building `.pbix`), and Oracle Database 19c+ (optional for running `sql/oracle/`).

---

## 7. Dataset Requirements
Four core UTF-8 CSV tables (`data/raw/` → `data/clean/`):
1. `customers.csv` (`500` rows): `customer_id` (PK), `customer_name`, `segment`, `region`, `city`, `signup_date`.
2. `products.csv` (`30` rows): `product_id` (PK), `product_name`, `category`, `unit_price`, `unit_cost`.
3. `transactions.csv` (`4,060` raw → `4,000` clean rows): `transaction_id` (PK), `transaction_date`, `customer_id` (FK), `store_region`, `payment_method`, `discount_pct`, `is_returned`, plus derived totals.
4. `transaction_items.csv` (`13,529` raw → `13,419` clean rows): `line_id` (PK), `transaction_id` (FK), `product_id` (FK), `quantity`, `unit_price`, plus `line_total`.

---

## 8. System Architecture
A layered local analytics architecture:
1. **Ingestion & Cleaning Layer:** `scripts/generate_data.py` → `data/raw/` → `scripts/clean_data.py` → `data/clean/` + `data_quality_log.csv`.
2. **Warehouse & SQL Layer:** `sql/schema.sql` + `sql/views.sql` + `sql/queries.sql` → `scripts/run_sql_pipeline.py` → `data/market_basket.db` + `data/outputs/q1..q7.csv` (with Oracle equivalents in `sql/oracle/`).
3. **Mining & Analytics Layer:** `scripts/apriori_mba.py` → `frequent_itemsets.csv` & `association_rules.csv`; `scripts/generate_kpis_and_charts.py` → `reports/kpis.json` & PNG charts.
4. **Presentation & QA Layer:** `notebooks/market_basket_analysis.ipynb`, `app/streamlit_app.py`, `reports/Market_Basket_Analysis.xlsx`, `tests/test_pipeline.py`, and `scripts/verify_pair_counts.py`.

---

## 9. Data Flow
Raw CSVs (`data/raw/`) → Deduplication, text/date standardization, price/quantity repair (`scripts/clean_data.py`) → Clean CSVs (`data/clean/`) → (Branch A) Star schema load & 7 SQL queries (`data/market_basket.db` → `data/outputs/q1..q7.csv`); (Branch B) Basket construction & Apriori rule mining (`scripts/apriori_mba.py` → `frequent_itemsets.csv`, `association_rules.csv`); (Branch C) KPIs, PNG charts, Excel workbook, Notebook, and Streamlit Dashboard → Verified by `verify_pair_counts.py` and `tests/test_pipeline.py`.

---

## 10. Business Rules
- **BR1:** One transaction (`transaction_id`) represents one shopping basket; duplicate product lines within a basket must be deduplicated before Apriori or SQL pair counting.
- **BR2:** Missing/unknown `customer_id`s are mapped to `'CUST-0000'` (`Guest Customer`); unknown `product_id`s absent from `products.csv` are removed and explicitly logged.
- **BR3:** `quantity` must be `> 0`, `unit_price` must be `> 0`, `discount_pct` must lie in `[0, 100]`, and `net_amount = gross_amount * (1 - discount_pct / 100)`.
- **BR4:** Association rules require `support >= 0.02`, `confidence >= 0.30`, and `lift >= 1.20`.

---

## 11. Acceptance Criteria
1. Top 10 item pairs are reported with `Support`, `Confidence`, and `Lift`.
2. Python and SQL product-pair co-occurrence counts match with **0 mismatches** (`scripts/verify_pair_counts.py` returns `PASS`).
3. All `28/28` automated tests in `tests/test_pipeline.py` (including single-item baskets, rare items, and duplicate product-line edge cases) pass.
4. All deliverables (`Data_Dictionary.xlsx`, `ER_Diagram.drawio`/`.png`, `Market_Basket_Analysis.xlsx`, `market_basket_analysis.ipynb`, `streamlit_app.py`, `sql/oracle/`, `reports/acceptance_test_report.md`) exist and are verified.

---

## 12. Limitations
- **Apriori Maximum Itemset Length = 3:** `scripts/apriori_mba.py` caps `MAX_ITEMSET_LEN = 3` (mining 1-, 2-, and 3-itemsets); 4+ item combinations are not enumerated.
- **Synthetic Dataset:** Generated deterministically (`SEED = 42`) rather than sourced from a live retail POS feed.
- **Binary Basket Representation:** Apriori measures item presence per basket rather than quantity weighting.
- **Tool Availability:** Oracle SQL scripts (`sql/oracle/`) and the Power BI `.pbix` guide are not executed locally because Oracle Database and Power BI Desktop are not installed in this environment.
