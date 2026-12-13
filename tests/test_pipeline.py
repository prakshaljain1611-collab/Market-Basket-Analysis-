"""Retail Market Basket Pipeline Validation Suite.

Verifies cleaned CSVs (data/clean/), Apriori outputs (data/outputs/),
KPI summary (reports/kpis.json), and SQLite star schema (data/market_basket.db) for:
  1. No duplicate primary keys
  2. No missing required fields
  3. Valid value ranges, domains, and Apriori rule thresholds
  4. Python totals equal SQL totals
  5. Every fact row has a matching dimension row

Prints PASS/FAIL per test case and writes reports/test_results.csv.
"""

import csv
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.apriori_mba import generate_rules, run_apriori
from scripts.verify_pair_counts import compute_python_pairs, verify_pair_agreement

CLEAN_DIR = Path("data/clean")
OUTPUT_DIR = Path("data/outputs")
REPORTS_DIR = Path("reports")
DB_PATH = Path("data/market_basket.db")
KPI_PATH = REPORTS_DIR / "kpis.json"
RESULTS_PATH = REPORTS_DIR / "test_results.csv"


def run_test(results: list[dict], test_id: str, test_name: str, check_fn) -> None:
    """Execute a check function, record PASS/FAIL, and print outcome."""
    try:
        passed, details = check_fn()
        status = "PASS" if passed else "FAIL"
    except Exception as exc:
        status = "FAIL"
        details = f"Exception: {exc}"

    results.append({
        "test_id": test_id,
        "test_name": test_name,
        "status": status,
        "details": details,
    })
    print(f"[{status}] {test_id} - {test_name}: {details}")


def main() -> int:
    customers = pd.read_csv(CLEAN_DIR / "customers.csv")
    products = pd.read_csv(CLEAN_DIR / "products.csv")
    txns = pd.read_csv(CLEAN_DIR / "transactions.csv", parse_dates=["transaction_date"])
    items = pd.read_csv(CLEAN_DIR / "transaction_items.csv")
    rules = pd.read_csv(OUTPUT_DIR / "association_rules.csv")
    kpis = json.loads(KPI_PATH.read_text(encoding="utf-8"))["summary_kpis"]

    conn = sqlite3.connect(DB_PATH)
    results: list[dict] = []

    try:
        # 1. No Duplicate Keys
        run_test(
            results, "T01", "No duplicate customer_id in clean customers.csv",
            lambda: (int(customers["customer_id"].duplicated().sum()) == 0,
                     f"duplicates={int(customers['customer_id'].duplicated().sum())}"),
        )
        run_test(
            results, "T02", "No duplicate product_id in clean products.csv",
            lambda: (int(products["product_id"].duplicated().sum()) == 0,
                     f"duplicates={int(products['product_id'].duplicated().sum())}"),
        )
        run_test(
            results, "T03", "No duplicate transaction_id in clean transactions.csv",
            lambda: (int(txns["transaction_id"].duplicated().sum()) == 0,
                     f"duplicates={int(txns['transaction_id'].duplicated().sum())}"),
        )
        run_test(
            results, "T04", "No duplicate line_id or (transaction_id, product_id) in transaction_items.csv",
            lambda: (
                int(items["line_id"].duplicated().sum()) == 0
                and int(items.duplicated(subset=["transaction_id", "product_id"]).sum()) == 0,
                f"dup_line_id={int(items['line_id'].duplicated().sum())}, dup_pair={int(items.duplicated(subset=['transaction_id', 'product_id']).sum())}",
            ),
        )
        run_test(
            results, "T05", "No duplicate PKs in SQL fact_transactions and fact_transaction_items",
            lambda: (
                conn.execute("SELECT COUNT(*) FROM (SELECT transaction_id FROM fact_transactions GROUP BY transaction_id HAVING COUNT(*) > 1)").fetchone()[0] == 0
                and conn.execute("SELECT COUNT(*) FROM (SELECT line_id FROM fact_transaction_items GROUP BY line_id HAVING COUNT(*) > 1)").fetchone()[0] == 0,
                "checked SQL fact table PK uniqueness",
            ),
        )

        # 2. No Missing Required Fields
        run_test(
            results, "T06", "No missing required fields in clean customers.csv",
            lambda: (
                int(customers[["customer_id", "customer_name", "segment", "region", "city", "signup_date"]].isna().sum().sum()) == 0,
                f"missing={int(customers[['customer_id', 'customer_name', 'segment', 'region', 'city', 'signup_date']].isna().sum().sum())}",
            ),
        )
        run_test(
            results, "T07", "No missing required fields in clean products.csv",
            lambda: (
                int(products[["product_id", "product_name", "category", "unit_price", "unit_cost"]].isna().sum().sum()) == 0,
                f"missing={int(products[['product_id', 'product_name', 'category', 'unit_price', 'unit_cost']].isna().sum().sum())}",
            ),
        )
        req_txn_cols = [
            "transaction_id", "transaction_date", "customer_id", "store_region",
            "payment_method", "discount_pct", "is_returned", "unique_skus",
            "item_count", "gross_amount", "net_amount", "data_quality_flag",
        ]
        run_test(
            results, "T08", "No missing required fields in clean transactions.csv",
            lambda: (
                int(txns[req_txn_cols].isna().sum().sum()) == 0,
                f"missing={int(txns[req_txn_cols].isna().sum().sum())}",
            ),
        )
        req_item_cols = ["line_id", "transaction_id", "product_id", "quantity", "unit_price", "line_total", "data_quality_flag"]
        run_test(
            results, "T09", "No missing required fields in clean transaction_items.csv",
            lambda: (
                int(items[req_item_cols].isna().sum().sum()) == 0,
                f"missing={int(items[req_item_cols].isna().sum().sum())}",
            ),
        )

        # 3. Valid Value Ranges & Domains
        run_test(
            results, "T10", "Valid product price & cost (0 < unit_cost <= unit_price)",
            lambda: (
                int(((products["unit_price"] <= 0) | (products["unit_cost"] <= 0) | (products["unit_cost"] > products["unit_price"])).sum()) == 0,
                f"checked {len(products)} SKUs",
            ),
        )
        run_test(
            results, "T11", "Valid transaction discount (0-100), return flag (0/1), and net <= gross",
            lambda: (
                int(((txns["discount_pct"] < 0) | (txns["discount_pct"] > 100) | (~txns["is_returned"].isin([0, 1])) | (txns["net_amount"] < 0) | (txns["net_amount"] > txns["gross_amount"] + 0.01)).sum()) == 0,
                f"checked {len(txns)} baskets",
            ),
        )
        run_test(
            results, "T12", "Positive line item quantity, unit_price, and line_total",
            lambda: (
                int(((items["quantity"] <= 0) | (items["unit_price"] <= 0) | (items["line_total"] <= 0)).sum()) == 0,
                f"checked {len(items)} line items",
            ),
        )

        def check_domains():
            bad = {}
            allowed = {
                "store_region": (txns, {"North", "South", "East", "West", "Unknown"}),
                "payment_method": (txns, {"UPI", "Card", "Cash", "Wallet", "Unknown"}),
                "segment": (customers, {"Regular", "VIP", "New"}),
                "category": (products, {"Dairy", "Bakery", "Beverages", "Snacks", "Fresh Produce", "Household"}),
            }
            for col, (frame, valid_set) in allowed.items():
                invalid = set(frame[col].dropna().unique()) - valid_set
                if invalid:
                    bad[col] = sorted(invalid)
            return len(bad) == 0, f"invalid_values={bad}"

        run_test(results, "T13", "Categorical columns match allowed retail domains", check_domains)

        run_test(
            results, "T14", "Apriori association rules meet valid Support/Confidence/Lift ranges",
            lambda: (
                len(rules) > 0
                and int(((rules["support"] <= 0) | (rules["support"] > 1) | (rules["confidence"] < 0.30) | (rules["confidence"] > 1) | (rules["lift"] < 1.20)).sum()) == 0,
                f"rules_count={len(rules)}, max_lift={round(float(rules['lift'].max()), 4)}",
            ),
        )

        # 4. Python Totals Equal SQL Totals
        sql_baskets = conn.execute("SELECT COUNT(*) FROM fact_transactions").fetchone()[0]
        sql_items = conn.execute("SELECT COUNT(*) FROM fact_transaction_items").fetchone()[0]
        run_test(
            results, "T15", "Python basket and line-item counts equal SQL counts",
            lambda: (
                len(txns) == kpis["total_baskets"] == sql_baskets
                and len(items) == kpis["total_line_items"] == sql_items,
                f"baskets=(py:{kpis['total_baskets']}, sql:{sql_baskets}), items=(py:{kpis['total_line_items']}, sql:{sql_items})",
            ),
        )

        sql_units = conn.execute("SELECT SUM(quantity) FROM fact_transaction_items").fetchone()[0]
        run_test(
            results, "T16", "Python total_units_sold equals SQL SUM(quantity)",
            lambda: (
                int(items["quantity"].sum()) == kpis["total_units_sold"] == sql_units,
                f"units=(py:{kpis['total_units_sold']}, sql:{sql_units})",
            ),
        )

        sql_gross, sql_net = conn.execute(
            "SELECT ROUND(SUM(gross_amount), 2), ROUND(SUM(net_amount), 2) FROM fact_transactions"
        ).fetchone()
        run_test(
            results, "T17", "Python gross and net revenue equal SQL totals",
            lambda: (
                abs(kpis["total_gross_revenue"] - sql_gross) < 0.01
                and abs(kpis["total_net_revenue"] - sql_net) < 0.01,
                f"gross=(py:{kpis['total_gross_revenue']}, sql:{sql_gross}), net=(py:{kpis['total_net_revenue']}, sql:{sql_net})",
            ),
        )

        sql_abv, sql_ret = conn.execute(
            "SELECT ROUND(AVG(net_amount), 2), ROUND(100.0 * AVG(is_returned), 2) FROM fact_transactions"
        ).fetchone()
        run_test(
            results, "T18", "Python avg basket value and return rate equal SQL",
            lambda: (
                abs(kpis["avg_basket_value"] - sql_abv) < 0.01
                and abs(kpis["return_rate_pct"] - sql_ret) < 0.01,
                f"abv=(py:{kpis['avg_basket_value']}, sql:{sql_abv}), ret%=(py:{kpis['return_rate_pct']}, sql:{sql_ret})",
            ),
        )

        # 5. Referential Integrity: Every Fact Row Matches a Dimension Row
        fk_checks = [
            ("T19", "FK fact_transactions.date_key -> dim_date.date_key",
             "SELECT COUNT(*) FROM fact_transactions f LEFT JOIN dim_date d ON f.date_key = d.date_key WHERE d.date_key IS NULL"),
            ("T20", "FK fact_transactions.customer_id -> dim_customer.customer_id",
             "SELECT COUNT(*) FROM fact_transactions f LEFT JOIN dim_customer c ON f.customer_id = c.customer_id WHERE c.customer_id IS NULL"),
            ("T21", "FK fact_transactions.region_key -> dim_region.region_key",
             "SELECT COUNT(*) FROM fact_transactions f LEFT JOIN dim_region r ON f.region_key = r.region_key WHERE r.region_key IS NULL"),
            ("T22", "FK fact_transaction_items.transaction_id -> fact_transactions.transaction_id",
             "SELECT COUNT(*) FROM fact_transaction_items i LEFT JOIN fact_transactions t ON i.transaction_id = t.transaction_id WHERE t.transaction_id IS NULL"),
            ("T23", "FK fact_transaction_items.product_id -> dim_product.product_id",
             "SELECT COUNT(*) FROM fact_transaction_items i LEFT JOIN dim_product p ON i.product_id = p.product_id WHERE p.product_id IS NULL"),
            ("T24", "FK fact_transaction_items.date_key -> dim_date.date_key",
             "SELECT COUNT(*) FROM fact_transaction_items i LEFT JOIN dim_date d ON i.date_key = d.date_key WHERE d.date_key IS NULL"),
        ]
        for tid, tname, sql in fk_checks:
            run_test(
                results, tid, tname,
                lambda q=sql: (
                    conn.execute(q).fetchone()[0] == 0,
                    f"unmatched_rows={conn.execute(q).fetchone()[0]}",
                ),
            )
    finally:
        conn.close()

    # 6. Edge-Case & Pair-Count Agreement Checks (T25-T28)
    def test_single_item_baskets():
        syn_txns = pd.DataFrame({"transaction_id": ["T1", "T2", "T3"]})
        syn_prods = pd.DataFrame({"product_id": ["P1", "P2"], "product_name": ["Milk", "Bread"]})
        syn_items = pd.DataFrame({
            "transaction_id": ["T1", "T2", "T3", "T3"],
            "product_id": ["P1", "P2", "P1", "P2"],
        })
        pairs_df = compute_python_pairs(syn_txns, syn_items, syn_prods)
        freq = run_apriori([frozenset(["Milk"]), frozenset(["Bread"]), frozenset(["Milk", "Bread"])], 3, 0.30, 3)
        only_one_pair = len(pairs_df) == 1 and int(pairs_df.iloc[0]["pair_baskets_py"]) == 1
        no_self_pairs = all(r["product_a"] != r["product_b"] for _, r in pairs_df.iterrows())
        return only_one_pair and no_self_pairs and frozenset(["Milk"]) in freq, (
            f"pairs={len(pairs_df)}, freq_itemsets={len(freq)}"
        )

    run_test(results, "T25", "Edge case: single-item baskets produce zero self-pairs", test_single_item_baskets)

    def test_rare_items_pruned():
        baskets = [frozenset(["Milk", "Bread"])] * 9 + [frozenset(["RareTruffle"])]
        freq = run_apriori(baskets, len(baskets), min_support=0.20, max_len=3)
        rules_df = generate_rules(freq, min_confidence=0.30, min_lift=1.0)
        rare_absent = frozenset(["RareTruffle"]) not in freq
        return rare_absent and len(rules_df) == 2, f"rare_absent={rare_absent}, rules={len(rules_df)}"

    run_test(results, "T26", "Edge case: rare items below min_support are pruned by Apriori", test_rare_items_pruned)

    def test_duplicate_lines_in_basket():
        syn_txns = pd.DataFrame({"transaction_id": ["T1", "T2"]})
        syn_prods = pd.DataFrame({"product_id": ["P1", "P2"], "product_name": ["Milk", "Bread"]})
        # T1 contains duplicate P1 and P2 lines; pair count must still be 1 (not 4)
        syn_items = pd.DataFrame({
            "transaction_id": ["T1", "T1", "T1", "T1", "T2"],
            "product_id": ["P1", "P1", "P2", "P2", "P1"],
        })
        pairs_df = compute_python_pairs(syn_txns, syn_items, syn_prods)
        cnt = int(pairs_df.iloc[0]["pair_baskets_py"]) if len(pairs_df) == 1 else -1
        return cnt == 1, f"deduplicated_pair_count={cnt}"

    run_test(results, "T27", "Edge case: duplicate product lines in a basket do not inflate pair counts", test_duplicate_lines_in_basket)

    def test_python_sql_pair_agreement():
        res = verify_pair_agreement(CLEAN_DIR, DB_PATH)
        return (
            res["status"] == "PASS" and res["missing_pairs"] == 0 and res["metric_mismatches"] == 0,
            f"py_pairs={res['python_pairs_count']}, sql_pairs={res['sql_pairs_count']}, mismatches={res['metric_mismatches']}",
        )

    run_test(results, "T28", "Python and SQL product-pair counts/metrics agree with 0 mismatches", test_python_sql_pair_agreement)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with RESULTS_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["test_id", "test_name", "status", "details"])
        writer.writeheader()
        writer.writerows(results)

    passed_count = sum(1 for r in results if r["status"] == "PASS")
    failed_count = len(results) - passed_count
    print(f"\nSummary: {passed_count}/{len(results)} tests PASSED, {failed_count} FAILED.")
    print(f"Saved test results to {RESULTS_PATH}")
    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
