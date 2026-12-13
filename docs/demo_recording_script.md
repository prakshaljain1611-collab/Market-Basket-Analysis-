# Demo Video Recording Guide & Script (Market Basket Analysis)

> **Note:** No video file has been recorded in this repository. Use this 4-minute step-by-step script to record your screen demo (e.g., via OBS Studio, Windows Xbox Game Bar `Win + G`, or PowerPoint Screen Recording).

---

## Pre-Recording Setup (1 Minute Before Recording)
1. Open PowerShell in `d:\HCL PROJECT`.
2. Start the Streamlit app in a terminal outside any sandbox:
   ```powershell
   C:\Users\ASHIKA\anaconda3\python.exe -m streamlit run app/streamlit_app.py
   ```
3. Have these tabs/files open and ready:
   - Tab 1: Streamlit Dashboard (`http://localhost:8501`)
   - Tab 2: Jupyter Notebook (`notebooks/market_basket_analysis.ipynb`) or VS Code
   - Tab 3: Excel Workbook (`reports/Market_Basket_Analysis.xlsx`)
   - Tab 4: ER Diagram (`docs/ER_Diagram.png`) & PowerShell terminal

---

## Step-by-Step Recording Script (~4 Minutes)

### Scene 1: Problem Statement & Data Architecture (0:00 – 0:45)
- **Show:** `README.md` folder tree and `docs/ER_Diagram.png`.
- **Say:** *"Hi, this is my B.Tech 2nd-year Data Analytics project: **Retail Market Basket Analysis**. Retailers need to know which products are bought together to build effective bundles and promotions. Our pipeline takes 4 raw retail tables—Customers, Products, Transactions, and Transaction Items—cleans injected duplicates, missing prices, and invalid quantities, and loads them into a 6-table Star Schema."*

### Scene 2: Data Cleaning & SQLite / Oracle SQL Pipeline (0:45 – 1:40)
- **Show:** PowerShell terminal + `data/clean/data_quality_log.csv` + `sql/queries.sql` (Q5 self-join).
- **Run live:**
  ```powershell
  C:\Users\ASHIKA\anaconda3\python.exe scripts/verify_pair_counts.py
  C:\Users\ASHIKA\anaconda3\python.exe tests/test_pipeline.py
  ```
- **Say:** *"Our pandas cleaning script logs all 21 rules in `data_quality_log.csv` without silently dropping rows. Then `run_sql_pipeline.py` builds the SQLite star schema with primary keys, foreign keys, CHECK constraints, and views, and runs 7 business queries including window functions (`LAG`) and a product-pair self-join. Here you can see `verify_pair_counts.py` confirms all 430 product pairs match 100% between Python and SQL with 0 mismatches, and all 28 automated tests pass."*

### Scene 3: Apriori Mining & Jupyter Notebook Insights (1:40 – 2:35)
- **Show:** `notebooks/market_basket_analysis.ipynb` (scroll through Apriori outputs, charts, and Section 9 Insights).
- **Say:** *"Using our Apriori implementation (`min_support = 0.02`, `min_confidence = 0.30`, `min_lift = 1.20`, max length 3), we mined 70 frequent itemsets and 129 association rules. Our highest-lift rule is `Arabica Coffee Beans 250g + Croissant -> Orange Juice 1L` with Lift 7.33 and 76.7% confidence, while `Salted Butter -> Whole Milk` has the highest support at 14.03%."*

### Scene 4: Interactive Streamlit Dashboard & Excel Workbook (2:35 – 3:45)
- **Show:** Browser at `http://localhost:8501`.
- **Click live:**
  1. Point out the 4 KPI tiles (`$81,269.55` net revenue, `4,000` baskets, `$20.32` ABV, `5.02` items/basket).
  2. Filter **Store Region** to `West` (`$23,305.93`, `1,144` baskets) and watch all KPIs and charts update dynamically.
  3. Scroll to **Product Cross-Sell Recommender**, select `Arabica Coffee Beans 250g`, and show the top companion items (`Croissant`, `Orange Juice`, `Refined Sugar`, `Whole Milk`).
  4. Switch briefly to `reports/Market_Basket_Analysis.xlsx` (`KPI_Summary`, `Top_10_Product_Pairs` chart).
- **Say:** *"Finally, stakeholders can explore baskets interactively in Streamlit or review formulas, category margins, and Top 10 Product Pairs in Excel."*

### Scene 5: Closing Recommendations (3:45 – 4:00)
- **Say:** *"Key takeaway: pair high-volume Dairy staples with high-margin Bakery and Beverages bundles, and replace flat 15–20% discounts—which double return rates to 6.73%—with 5–10% bundle promotions. Thank you!"*
