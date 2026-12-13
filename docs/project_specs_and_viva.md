# Project Synopsis, SRS, Data Dictionary & Viva Questions (Market Basket Analysis)

---

## 1. One-Page Project Synopsis

### Problem
Retail stores collect thousands of point-of-sale receipts every month, yet managers often lack visibility into which products customers buy together, how seasonal and regional demand shifts, and whether high discounts grow basket size or simply reduce profit margins and increase returns. This project analyzes retail transaction data to discover frequent item combinations and support smarter bundling, pricing, and shelf-placement decisions.

### Objectives
- Clean and standardize messy retail customer, product, and transaction logs without silently losing valid records.
- Measure core retail KPIs including net revenue, gross margin `%`, average basket value, items per basket, and return rate.
- Apply the **Apriori algorithm** to mine frequent itemsets and association rules ranked by **Support**, **Confidence**, and **Lift**.
- Build an interactive **Power BI** and **Streamlit** dashboard plus clear merchandising recommendations.

### Scope (In / Out)
- **In Scope:** Historical retail transaction logs (`4,000` baskets, `30` SKUs, `500` customers), data cleaning, SQL star-schema querying, Apriori rule mining, KPI visualizations, and interactive dashboards.
- **Out of Scope:** Live POS hardware integration, real-time checkout recommendation APIs, customer churn deep-learning models, or automated supplier ordering.

### Data Source
- Synthetic 4-table retail dataset generated deterministically (`SEED = 42`, `2025-01-01` to `2025-12-31`) in `data/raw/` (`customers.csv`, `products.csv`, `transactions.csv`, `transaction_items.csv`).

### Tools
- **Excel:** Initial data inspection, Power Query checks, PivotTables, and formula cross-checks.
- **Python:** Data cleaning (`pandas`), Apriori association rule mining, KPI computation, charting (`matplotlib`), automated testing, and interactive app (`streamlit`).
- **Power BI:** Star-schema data modeling, DAX KPI measures, and 3-page executive dashboard with drill-through.

### Deliverables
- Cleaned datasets, `data_quality_log.csv` (`data/clean/`), and standalone Excel `docs/Data_Dictionary.xlsx`.
- ER & Star Schema diagrams (`docs/ER_Diagram.drawio`, `docs/ER_Diagram.png`) and separate SRS (`docs/SRS_Market_Basket_Analysis.md`).
- SQLite star schema (`data/market_basket.db`, `sql/views.sql`), 7 SQL query exports (`data/outputs/`), and Oracle-compatible scripts (`sql/oracle/`).
- Apriori `frequent_itemsets.csv` and `association_rules.csv`, KPI JSON, 4 PNG charts, `reports/Market_Basket_Analysis.xlsx`, executed Jupyter notebook, Streamlit app, pair-count verification (`scripts/verify_pair_counts.py`), 28-test suite (`reports/acceptance_test_report.md`), demo script (`docs/demo_recording_script.md`), and final report.

### 6-Week Plan

| Week | Phase | Key Activities |
| :--- | :--- | :--- |
| **Week 1** | Setup & Data Understanding | Define scope, generate/collect retail dataset, and build data dictionary. |
| **Week 2** | Initial Review (Excel) | Inspect raw CSVs, spot duplicates/missing/invalid values, and test pivots. |
| **Week 3** | Data Cleaning & SQL (Python/SQLite) | Clean retail data, log rules, load star schema, and run 7 SQL queries. |
| **Week 4** | Apriori & EDA (Python) | Implement Apriori, compute Support/Confidence/Lift, and explore trends. |
| **Week 5** | Dashboard Development (Power BI / Streamlit) | Build KPIs, DAX measures, interactive slicers, and cross-sell views. |
| **Week 6** | Testing & Final Report | Run 24 validation checks, finalize insights, report, and viva prep. |

### Expected Outcome
The project identifies high-lift product bundles (such as Coffee + Croissant + Orange Juice and Pasta + Sauce + Olive Oil), high-margin cross-sell categories, weekend/Q4 demand peaks, and discount return risks so retail managers can raise basket value profitably.

---

## 2. Software Requirements Specification (SRS)

### Introduction & Overall Description
- **Users:** Data Analyst (builds cleaning, SQL, and Apriori pipelines), Retail Store/Category Manager (uses dashboards for bundling and pricing decisions), Faculty Reviewer (evaluates accuracy and insights).
- **Assumptions:** Static CSV data for 2025; binary product presence per basket for Apriori; Python (`pandas`, `matplotlib`, `streamlit`), SQLite, Excel, and Power BI available.
- **Constraints:** 6-week academic schedule; offline historical dataset only; no external `mlxtend` dependency required.

### Functional Requirements

| ID | Requirement | Priority |
| :--- | :--- | :--- |
| **FR1** | Load and inspect raw retail CSVs (`customers`, `products`, `transactions`, `transaction_items`) in Excel and Python. | High |
| **FR2** | Clean duplicates, inconsistent region/payment/segment text, mixed dates, missing values, and negative quantities/prices, logging every rule in `data_quality_log.csv`. | High |
| **FR3** | Store cleaned data in a SQLite star schema (`fact_transactions`, `fact_transaction_items`, `dim_date`, `dim_customer`, `dim_product`, `dim_region`) with PK/FK/CHECK constraints. | High |
| **FR4** | Execute 7 SQL business queries (`JOIN`, `GROUP BY`, `CASE`, `LAG()`, SQL pair mining) and export CSV results. | High |
| **FR5** | Implement Apriori frequent itemset mining (`k = 1..3`) and compute Support, Confidence, Lift, Leverage, and Conviction. | High |
| **FR6** | Compute retail and MBA KPIs into `reports/kpis.json` and generate 4 labeled PNG visualizations. | High |
| **FR7** | Provide an interactive Streamlit dashboard with sidebar filters, 4 KPI tiles, 3 charts, and product cross-sell recommendations. | Medium |
| **FR8** | Deliver an executed Jupyter notebook with Markdown explanations before every code cell and numbered insights. | Medium |
| **FR9** | Provide Power BI DAX measures, 3-page layout, Excel cross-checks, and final project report. | Low |

### Non-Functional Requirements

| ID | Category | Requirement | How It Is Measured |
| :--- | :--- | :--- | :--- |
| **NFR1** | Accuracy | Python KPI totals must match SQL totals with zero variance. | Automated `T15`–`T18` assertions comparing `kpis.json` vs. SQLite (`0` discrepancy). |
| **NFR2** | Integrity | Cleaned tables must have zero duplicate PKs, valid ranges, and 100% FK matches. | Automated `T01`–`T14` and `T19`–`T24` tests in `tests/test_pipeline.py`. |
| **NFR3** | Reproducibility | All scripts and the notebook must run end-to-end without errors. | Fresh execution of `clean_data.py`, `run_sql_pipeline.py`, `apriori_mba.py`, and `nbconvert`. |
| **NFR4** | Responsiveness | Streamlit filters and Power BI slicers must update visuals smoothly. | Measured via `AppTest` execution and <3s slicer interaction in Power BI. |
| **NFR5** | Usability | Charts, dashboards, and docs must have clear titles, axis labels, and readable colors. | Visual inspection of all 4 PNGs and color-contrast checklist. |

### Acceptance Criteria
1. All `FR1`–`FR9` deliverables exist and reflect the Market Basket Analysis domain exclusively.
2. `scripts/verify_pair_counts.py` confirms `430/430` pairs match (`0` mismatches) and `tests/test_pipeline.py` achieves `28/28` `PASS` (`0` `FAIL`).
3. `notebooks/market_basket_analysis.ipynb` executes with `0` errors and `app/streamlit_app.py` passes `AppTest`.
4. Note: `MAX_ITEMSET_LEN = 3` in `scripts/apriori_mba.py` (items sets of length 4+ are not mined).

---

## 3. Data Dictionary (Excel-Ready)

| table | column | type | description | example/rule |
| :--- | :--- | :--- | :--- | :--- |
| customers.csv | customer_id | string | Unique customer identifier | CUST-0001; PK, pattern CUST-#### (CUST-0000 = Guest) |
| customers.csv | customer_name | string | Customer full name | Aarav Sharma; non-null text |
| customers.csv | segment | string | Loyalty segment | Regular; allowed: Regular, VIP, New |
| customers.csv | region | string | Customer home region | West; allowed: North, South, East, West |
| customers.csv | city | string | Customer city | Mumbai; fill missing with Unknown |
| customers.csv | signup_date | date | Account creation date | 2023-05-14; YYYY-MM-DD |
| products.csv | product_id | string | Unique SKU identifier | SKU-101; PK, pattern SKU-### |
| products.csv | product_name | string | Retail product name | Whole Milk 1L; non-null |
| products.csv | category | string | Product category | Dairy; Dairy, Bakery, Beverages, Snacks, Fresh Produce, Household |
| products.csv | unit_price | float | Catalog selling price ($) | 3.20; > 0 |
| products.csv | unit_cost | float | Catalog unit cost ($) | 2.10; > 0 and <= unit_price |
| transactions.csv | transaction_id | string | Unique basket/receipt ID | TXN-10001; PK, deduplicate |
| transactions.csv | transaction_date | datetime | Checkout timestamp | 2025-11-14 17:22:10; standardize DD/MM/YYYY HH:MM |
| transactions.csv | customer_id | string | FK to customers.csv | CUST-0124; missing/invalid -> CUST-0000 |
| transactions.csv | store_region | string | Store region | West; North, South, East, West, Unknown |
| transactions.csv | payment_method | string | Payment mode | UPI; UPI, Card, Cash, Wallet, Unknown |
| transactions.csv | discount_pct | integer | Basket discount % | 10; 0 to 100 (invalid -> 0) |
| transactions.csv | is_returned | integer | Return indicator | 0; 0 = kept, 1 = returned |
| transactions.csv | net_amount | float | Post-discount basket total ($) | 19.44; gross_amount * (1 - discount_pct/100) |
| transaction_items.csv | line_id | string | Unique line-item ID | LINE-00001; PK, deduplicate |
| transaction_items.csv | transaction_id | string | FK to transactions.csv | TXN-10001; non-null |
| transaction_items.csv | product_id | string | FK to products.csv | SKU-101; remove invalid SKU-999 with log |
| transaction_items.csv | quantity | integer | Units purchased | 2; >= 1 (<=0 reset to 1) |
| transaction_items.csv | unit_price | float | Line selling price ($) | 3.20; impute missing/negative from products.csv |
| transaction_items.csv | line_total | float | Line pre-discount revenue ($) | 6.40; quantity * unit_price |
| association_rules.csv | antecedents | string | "If bought" item(s) | Arabica Coffee Beans 250g, Croissant (4 Pack) |
| association_rules.csv | consequents | string | "Then bought" item(s) | Orange Juice 1L |
| association_rules.csv | support | float | Share of baskets with X and Y | 0.0495; >= 0.02 |
| association_rules.csv | confidence | float | P(Y \| X) | 0.7674; >= 0.30 |
| association_rules.csv | lift | float | Strength vs. random independence | 7.3264; > 1.0 means positive association |

---

## 4. 10 Viva Questions & Model Answers

1. **What is Market Basket Analysis, and why do retailers use it?**
   - *Answer:* It is a data-mining technique that discovers which products customers frequently buy together in the same transaction, enabling combo bundles, cross-selling recommendations, and smarter shelf placement.
2. **Define Support, Confidence, and Lift with formulas.**
   - *Answer:* $\text{Support}(X \to Y) = P(X \cap Y)$; $\text{Confidence}(X \to Y) = \frac{P(X \cap Y)}{P(X)}$; $\text{Lift}(X \to Y) = \frac{\text{Confidence}(X \to Y)}{P(Y)}$. Lift $> 1$ indicates items co-occur more often than by random chance.
3. **Why can high Confidence be misleading without checking Lift?**
   - *Answer:* If a consequent item (like `Whole Milk 1L`, `31.82%` support) is bought by almost everyone, any rule pointing to it can look high-confidence even when the items are independent. Lift divides by the consequent's baseline popularity to expose true association strength.
4. **How does the Apriori algorithm prune candidate itemsets?**
   - *Answer:* It uses the *downward-closure (Apriori) property*: if an itemset is infrequent, every superset of it must also be infrequent, so candidates with any infrequent $(k-1)$-subset are pruned before counting.
5. **Why did you trim text before removing duplicates in `clean_data.py`?**
   - *Answer:* Near-duplicate transactions only differed by leading/trailing whitespace (e.g., `" UPI "` vs. `"UPI"`). Normalizing text first ensures exact and near-duplicates collapse cleanly on `transaction_id`.
6. **Why did you map missing/unknown `customer_id`s to `'CUST-0000'` instead of dropping those baskets?**
   - *Answer:* Dropping guest/anonymous receipts would undercount revenue and distort Market Basket co-occurrence frequencies. Using `'CUST-0000'` preserves all `4,000` baskets while satisfying the foreign key to `dim_customer`.
7. **Explain your Star Schema grain.**
   - *Answer:* `fact_transactions` is at the **basket (receipt) grain** (`4,000` rows), while `fact_transaction_items` is at the **line-item grain** (`13,419` rows), surrounded by `dim_date`, `dim_customer`, `dim_product`, and `dim_region`.
8. **How did you calculate Month-over-Month revenue growth in SQL?**
   - *Answer:* Using a CTE to sum monthly net revenue and the `LAG(total_net_revenue) OVER (ORDER BY year_num, month_num)` window function to fetch the prior month's value on the same row.
9. **Which SQLite vs. Oracle differences did you handle in `sql/queries.sql`?**
   - *Answer:* SQLite uses `LIMIT` (Oracle 12c+ uses `FETCH FIRST N ROWS ONLY`), requires `100.0 *` for float division, uses `strftime` vs. Oracle `TO_CHAR`, and in Oracle `GROUP BY` cannot reference `SELECT` aliases (so `CASE` expressions were repeated in `GROUP BY`).
10. **What is the key business takeaway from your discount vs. return analysis?**
    - *Answer:* High discounts (`15–20%`) did not expand basket size (`5.07` items vs. `5.04` at `0%`), yet lowered average net spend (`$18.16` vs. `$21.37`) and raised the return rate (`6.73%` vs. `2.92%` at `5–10%`), supporting bundle-based `5–10%` promotions instead.
