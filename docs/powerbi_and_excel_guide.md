# Power BI & Excel Implementation Guide (Market Basket Analysis)

> **Environment Note:** Power BI Desktop is not installed in this environment, so no `.pbix` file has been generated. Complete data-import steps, star-schema relationships, DAX measures, and a 3-page report blueprint are documented below for manual assembly in Power BI Desktop. For Excel, `reports/Market_Basket_Analysis.xlsx` has been updated with 5 formal Excel Tables (`tbl_*`), 2 native PivotTables (`pt_RegionPayment`, `pt_DiscountSummary`), and 2 connected Slicers (`Store Region`, `Payment Method`) via Excel COM.

---

## Part A: Power BI Desktop Implementation Guide

### 1. Actual Data Import Instructions
1. Open **Power BI Desktop** → **Home** → **Get data** → **Text/CSV**.
2. Import the cleaned star-schema tables from `data/clean/`:
   - `customers.csv`
   - `products.csv`
   - `transactions.csv`
   - `transaction_items.csv`
3. Import precomputed Market Basket Mining tables from `data/outputs/`:
   - `frequent_itemsets.csv`
   - `association_rules.csv`
   - `q5_frequent_product_pairs.csv` *(rename query to `product_pairs`)* — or export all 430 pairs from SQLite view `v_product_pair_metrics` via ODBC/CSV.
4. Click **Transform Data** to open Power Query Editor:
   - Verify **Use First Row as Headers** and data types (`Decimal Number` for prices/revenue/support/confidence/lift; `Whole Number` for quantities/discounts).
   - Select `transactions` → click `transaction_date` → **Add Column** → **Date** → **Date Only** → rename to `TransactionDateOnly`.
   - *(Optional)* Add a **Guest** row (`CUST-0000`, `Guest Customer`, `Guest`, `Unknown`, `Unknown`, `null`) in `customers` via Power Query (`Table.Combine`) so anonymous baskets match cleanly.
5. Click **Home** → **Close & Apply**.
6. Create and mark the calendar table (**Modeling → New table**):
   ```dax
   DimDate =
   ADDCOLUMNS(
       CALENDAR(DATE(2025, 1, 1), DATE(2025, 12, 31)),
       "Year", YEAR([Date]),
       "Quarter", "Q" & FORMAT([Date], "Q"),
       "MonthNum", MONTH([Date]),
       "MonthName", FORMAT([Date], "MMMM"),
       "YearMonth", FORMAT([Date], "YYYY-MM"),
       "DayOfWeek", WEEKDAY([Date], 2),
       "DayName", FORMAT([Date], "dddd"),
       "IsWeekend", IF(WEEKDAY([Date], 2) >= 6, "Weekend", "Weekday")
   )
   ```
   Select `DimDate` → **Table tools** → **Mark as date table** → choose **`Date`** → **OK**. Sort `MonthName` by `MonthNum` and `DayName` by `DayOfWeek`.

### 2. Star-Schema Relationship & Model Design (**Model view**)

| From Table (One Side) | To Table (Many Side) | Cardinality | Cross-Filter Direction | Role |
| :--- | :--- | :--- | :--- | :--- |
| `DimDate[Date]` | `transactions[TransactionDateOnly]` | `1:*` | Single | Calendar dimension → Basket fact |
| `customers[customer_id]` | `transactions[customer_id]` | `1:*` | Single | Customer dimension → Basket fact |
| `transactions[transaction_id]` | `transaction_items[transaction_id]` | `1:*` | Single | Basket header → Line-item grain |
| `products[product_id]` | `transaction_items[product_id]` | `1:*` | Single | Product dimension → Line-item fact |

- Keep `frequent_itemsets`, `association_rules`, and `product_pairs` as standalone analytical tables (or link `products[product_name]` → `product_pairs[item_a]` as an inactive/single-direction helper if filtering pairs by category).

### 3. Required DAX Measures

#### Core Retail & MBA Count Measures
```dax
Total Baskets = DISTINCTCOUNT('transactions'[transaction_id])
```
- Counts unique shopping baskets in the active filter context.

```dax
Unique Products = DISTINCTCOUNT('products'[product_id])
```
- Counts unique SKUs in the product catalog (`30` total).

```dax
Frequent Itemsets = COUNTROWS('frequent_itemsets')
```
- Counts frequent 1-, 2-, and 3-itemsets mined above `min_support`.

```dax
Association Rules Count = COUNTROWS('association_rules')
```
- Counts mined Apriori association rules (`129` total).

```dax
Total Net Revenue = SUM('transactions'[net_amount])
```
- Sums post-discount net basket revenue.

```dax
Avg Basket Value = DIVIDE([Total Net Revenue], [Total Baskets])
```
- Calculates average net spend per basket.

#### Dynamic Support, Confidence & Lift Measures (for Product Pair Matrix / Pair Analysis)
Create a disconnected slicer/axis table copy `products_b = ALL('products'[product_name])` for columns of a **Product Pair Matrix**, or use these DAX measures on `transaction_items`:

```dax
Item A Baskets =
CALCULATE(
    DISTINCTCOUNT('transaction_items'[transaction_id])
)
```
- Counts distinct baskets containing the selected row product (`Item A`).

```dax
Pair Co-Occurrence Baskets =
VAR SelectedA = SELECTEDVALUE('products'[product_name])
VAR SelectedB = SELECTEDVALUE('products_b'[product_name])
VAR BasketsWithA = VALUES('transaction_items'[transaction_id])
VAR BasketsWithB =
    CALCULATETABLE(
        VALUES('transaction_items'[transaction_id]),
        REMOVEFILTERS('products'),
        'products'[product_name] = SelectedB
    )
RETURN
IF(
    NOT ISBLANK(SelectedA) && NOT ISBLANK(SelectedB) && SelectedA <> SelectedB,
    COUNTROWS(INTERSECT(BasketsWithA, BasketsWithB)),
    BLANK()
)
```
- Dynamically counts distinct baskets containing both `Item A` and `Item B` (`SelectedA <> SelectedB` hides only the self-diagonal so the Product Pair Matrix shows full Product A vs. Product B comparisons).

```dax
Pair Support =
VAR AllBaskets = CALCULATE([Total Baskets], REMOVEFILTERS('products'), REMOVEFILTERS('products_b'))
RETURN
DIVIDE([Pair Co-Occurrence Baskets], AllBaskets)
```
- Computes `Support(A, B) = P(A ∩ B)` across all baskets in context (format as `0.00%`).

```dax
Pair Confidence (A -> B) =
DIVIDE([Pair Co-Occurrence Baskets], [Item A Baskets])
```
- Computes `Confidence(A -> B) = P(B | A)` (format as `0.00%`).

```dax
Pair Lift =
VAR SelectedB = SELECTEDVALUE('products_b'[product_name])
VAR AllBaskets = CALCULATE([Total Baskets], REMOVEFILTERS('products'), REMOVEFILTERS('products_b'))
VAR SupportB =
    DIVIDE(
        CALCULATE(
            DISTINCTCOUNT('transaction_items'[transaction_id]),
            REMOVEFILTERS('products'),
            'products'[product_name] = SelectedB
        ),
        AllBaskets
    )
RETURN
DIVIDE([Pair Confidence (A -> B)], SupportB)
```
- Computes `Lift(A -> B) = Confidence(A -> B) / Support(B)` (format as `0.00`).

```dax
Pair Rank =
RANKX(
    ALLSELECTED('product_pairs'),
    SUM('product_pairs'[co_occurrence_baskets]) * 1000 + MAX('product_pairs'[lift]),
    ,
    DESC,
    DENSE
)
```
- Ranks product pairs safely inside visuals using aggregated measures to power a **Top 10 Product Pairs** visual filter (`Pair Rank <= 10`).

### 4. Three-Page Power BI Dashboard Design

#### Page 1: Overview
| Requirement | Visual Type | Fields / Measures |
| :--- | :--- | :--- |
| **Total Baskets, Total Products, Frequent Itemsets, Association Rules** | **4 KPI Cards** (top row) | `[Total Baskets]`, `[Unique Products]`, `[Frequent Itemsets]`, `[Association Rules Count]` |
| **Basket Trends** | **Line & Clustered Column Chart** | X: `DimDate[YearMonth]` \| Column: `[Total Baskets]` \| Line: `[Total Net Revenue]` |
| **Top Products** | **Horizontal Bar Chart** (Top 10 filter) | Y: `products[product_name]` \| X: `[Item A Baskets]` (or Basket Support `%`) |
| **Regional / Segment Context** | **Clustered Column Chart** | X: `transactions[store_region]` \| Legend: `customers[segment]` \| Y: `[Total Net Revenue]` |
- **Slicers:** `DimDate[YearMonth]`, `transactions[store_region]`, `customers[segment]` (synced via **View → Sync slicers**).

#### Page 2: Product Pair Analysis
| Requirement | Visual Type | Fields / Measures |
| :--- | :--- | :--- |
| **Product Pair Matrix** | **Matrix Visual** (with conditional heat-map background) | Rows: `products[product_name]` \| Columns: `products_b[product_name]` \| Values: `[Pair Co-Occurrence Baskets]` or `[Pair Lift]` |
| **Top 10 Product Pairs** | **Clustered Bar Chart** (Filter: `Pair Rank <= 10`) | Y: `product_pairs[item_a]` & `item_b` \| X: `product_pairs[co_occurrence_baskets]` |
| **Support, Confidence and Lift** | **Formatted Table Visual** | `product_pairs[item_a]`, `item_b`, `co_occurrence_baskets`, `pair_support_pct`, `confidence_a_to_b_pct`, `lift` |
- **Product / Category Filters (Slicers):** `products[category]`, `products[product_name]`, `transactions[store_region]`.

#### Page 3: Association Rules
| Requirement | Visual Type | Fields / Measures |
| :--- | :--- | :--- |
| **Antecedents, Consequents, Support, Confidence, Lift** | **Interactive Table Visual** (sorted by Lift DESC) | `association_rules[antecedents]`, `consequents`, `support_count`, `support`, `confidence`, `lift`, `leverage` |
| **Rule Comparison** | **Scatter Chart** | X: `association_rules[support]` \| Y: `association_rules[confidence]` \| Size: `association_rules[lift]` \| Details: `antecedents -> consequents` |
| **Top Rules by Lift** | **Horizontal Bar Chart** | Y: Rule label \| X: `association_rules[lift]` |
- **Drill-Down / Slicers:** Slicers on `association_rules[antecedents]`, `consequents`, and numeric range slicers for `support`, `confidence`, and `lift`; add a hidden **Drill-Through Page** on `products[product_name]` / `products[category]` to inspect underlying `transactions` lines.

#### Readable Colour Formatting Tips
- Use Slate Blue (`#2B5C8F`) for baskets/revenue, Teal (`#1B9E77`) for positive lift/margins, Amber (`#E69F00`) for rule highlights, and Coral (`#D55E00`) for returns/discount erosion on a `#F5F7FA` canvas.

---

## Part B: Excel Workbook (`reports/Market_Basket_Analysis.xlsx`)

`reports/Market_Basket_Analysis.xlsx` is generated from actual project data across 8 sheets, with 5 formal Excel Tables (`tbl_Transactions`, `tbl_Products`, `tbl_FrequentItemsets`, `tbl_AssociationRules`, `tbl_Top10Pairs`), 2 native PivotTables (`pt_RegionPayment`, `pt_DiscountSummary`), and 2 connected Slicers (`Store Region`, `Payment Method`) on `Transaction_Summary`:
1. `KPI_Summary` (live Excel `COUNTA`, `SUM`, `AVERAGE`, `MAX` formulas)
2. `Transactions_Data` (`4,000` cleaned baskets formatted as `tbl_Transactions`)
3. `Product_Info` (`30` SKUs with Unit Profit & Margin `%` formulas formatted as `tbl_Products`)
4. `Transaction_Summary` (Regional `COUNTIF`/`SUMIF`/`AVERAGEIF` formulas, Category summary, Bar Chart, plus native PivotTables `pt_RegionPayment` & `pt_DiscountSummary` and connected Slicers starting at Row 19)
5. `Frequent_Itemsets` (`70` Apriori itemsets formatted as `tbl_FrequentItemsets`)
6. `Association_Rules` (`129` Apriori rules formatted as `tbl_AssociationRules`)
7. `Top_10_Product_Pairs` (Product A, Product B, Co-Occurrence Baskets, Support, Confidence, Lift + Horizontal Bar Chart formatted as `tbl_Top10Pairs`)
8. `Insights` (key findings and workbook structure summary)

### Adding Additional PivotTables or Slicers Manually in Excel
1. Click inside `Transactions_Data` (`tbl_Transactions`) → **Insert → PivotTable** → choose an existing or new worksheet.
2. Drag `transaction_date` (grouped by Months) or `store_region` to **Rows**, and `net_amount` / `transaction_id` to **Values**.
3. Click the PivotTable → **PivotTable Analyze → Insert Slicer** → link multiple PivotTables via **Right-click Slicer → Report Connections**.
