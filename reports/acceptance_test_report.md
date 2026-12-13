# Acceptance Test & Pair-Count Verification Report

**Project:** Market Basket Analysis (`HCL PROJECT`)  
**Verification Scripts:** `scripts/verify_pair_counts.py` and `tests/test_pipeline.py`  
**Overall Status:** **PASS** (`28/28` automated tests passed, `430/430` product pairs matched with `0` mismatches)

---

## 1. Acceptance Criteria Checklist

| Criterion | Required Condition | Executed Outcome | Status |
| :--- | :--- | :--- | :--- |
| **AC1** | Top 10 item pairs reported with Support, Confidence, and Lift | Reported via SQL (`q5_frequent_product_pairs.csv`), Python (`verify_pair_counts.py`), and Excel (`Market_Basket_Analysis.xlsx`) | **PASS** |
| **AC2** | SQL and Python product-pair counts agree with zero mismatches | `430` Python pairs compared against `430` SQL pairs: `0` missing, `0` metric mismatches | **PASS** |
| **AC3** | Edge cases explicitly tested (single-item baskets, rare items, duplicate lines) | `T25`, `T26`, `T27` all passed in `tests/test_pipeline.py` | **PASS** |
| **AC4** | Existing 24 pipeline tests remain passing | `T01`–`T24` + `T25`–`T28` = `28/28` PASSED (`reports/test_results.csv`) | **PASS** |

---

## 2. Executed Python vs. SQL Pair-Count Verification (`scripts/verify_pair_counts.py`)

Command executed: `C:\Users\ASHIKA\anaconda3\python.exe scripts/verify_pair_counts.py`

```text
Python pairs evaluated: 430
SQL pairs evaluated:    430
Missing pairs:          0
Metric mismatches:      0
Verification Status:    PASS
```

### Top 10 Product Pairs (Observed Agreement)

| Product A | Product B | Python Count | SQL Count | Support | Confidence (A→B) | Lift |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Whole Milk 1L | Salted Butter 250g | 561 | 561 | 0.1403 | 0.4407 | 2.2229 |
| Salted Butter 250g | Brown Bread Loaf | 558 | 558 | 0.1395 | 0.7037 | 3.5628 |
| Whole Milk 1L | Brown Bread Loaf | 557 | 557 | 0.1393 | 0.4375 | 2.2154 |
| Whole Milk 1L | Farm Eggs (12 Pack) | 554 | 554 | 0.1385 | 0.4352 | 2.2433 |
| Salted Butter 250g | Farm Eggs (12 Pack) | 548 | 548 | 0.1370 | 0.6910 | 3.5621 |
| Farm Eggs (12 Pack) | Brown Bread Loaf | 537 | 537 | 0.1343 | 0.6920 | 3.5038 |
| Cola 1.5L | Salted Potato Chips | 431 | 431 | 0.1077 | 0.7124 | 4.6110 |
| Cola 1.5L | Chocolate Chip Cookies | 428 | 428 | 0.1070 | 0.7074 | 4.6389 |
| Salted Potato Chips | Chocolate Chip Cookies | 426 | 426 | 0.1065 | 0.6893 | 4.5201 |
| Whole Milk 1L | Refined Sugar 1kg | 426 | 426 | 0.1065 | 0.3346 | 2.2459 |

---

## 3. Edge-Case & Full Suite Summary (`tests/test_pipeline.py`)

Command executed: `C:\Users\ASHIKA\anaconda3\python.exe tests/test_pipeline.py`

- **T01–T05 (Primary Key Uniqueness):** `0` duplicate keys across `customers.csv`, `products.csv`, `transactions.csv`, `transaction_items.csv`, and SQLite fact tables.
- **T06–T09 (Null Checks):** `0` missing mandatory values across all 4 cleaned CSVs.
- **T10–T14 (Value Ranges & Apriori Bounds):** Valid prices/costs (`30` SKUs), valid discounts/returns/net totals (`4,000` baskets), positive quantities/line totals (`13,419` lines), valid categorical domains, and `129` rules within `support > 0`, `confidence >= 0.30`, `lift >= 1.20` (`max_lift = 7.3264`).
- **T15–T18 (Python vs. SQL Totals):** Exact match on `4,000` baskets, `13,419` line items, `20,070` units sold, `$85,366.40` gross revenue, `$81,269.55` net revenue, `$20.32` avg basket value, and `3.75%` return rate.
- **T19–T24 (Referential Integrity):** `0` unmatched foreign keys across `dim_date`, `dim_customer`, `dim_region`, `dim_product`, and `fact_transactions`.
- **T25 (Single-Item Baskets):** Verified single-item baskets yield `0` self-pairs and accurate 1-itemset support.
- **T26 (Rare Items):** Verified items below `min_support` are pruned from Apriori outputs (`rare_absent=True`).
- **T27 (Duplicate Product Lines in a Basket):** Verified repeated `(transaction_id, product_id)` rows in one basket are deduplicated so pair count remains `1` (not inflated).
- **T28 (Python vs. SQL Pair Agreement):** Verified `430` pairs match with `0` mismatches.
