"""Reproducible Python vs. SQL Product-Pair Count Verification Script.

Compares product-pair co-occurrence counts, Support, Confidence, and Lift
computed independently in Python (from data/clean/ CSVs) and in SQL
(from data/market_basket.db using a self-join on deduplicated basket SKUs).

Reports any mismatches, displays the Top 10 Product Pairs, and exits 0 (PASS)
or 1 (FAIL).
"""

import sqlite3
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import pandas as pd

CLEAN_DIR = Path("data/clean")
DB_PATH = Path("data/market_basket.db")


def compute_python_pairs(
    txns_df: pd.DataFrame,
    items_df: pd.DataFrame,
    products_df: pd.DataFrame,
) -> pd.DataFrame:
    """Compute product-pair metrics in Python on deduplicated transaction-level baskets."""
    n_baskets = len(txns_df)
    prod_names = dict(zip(products_df["product_id"], products_df["product_name"]))

    # Deduplicate (transaction_id, product_id) so duplicate lines never inflate pair counts
    unique_lines = items_df[["transaction_id", "product_id"]].drop_duplicates()
    baskets = unique_lines.groupby("transaction_id")["product_id"].apply(lambda s: sorted(set(s)))

    item_counts: dict[str, int] = defaultdict(int)
    pair_counts: dict[tuple[str, str], int] = defaultdict(int)

    for sku_list in baskets:
        for sku in sku_list:
            item_counts[sku] += 1
        # Single-item baskets naturally produce 0 pairs from combinations(sku_list, 2)
        for sku_a, sku_b in combinations(sku_list, 2):
            pair_counts[(sku_a, sku_b)] += 1

    rows = []
    for (sku_a, sku_b), p_cnt in pair_counts.items():
        sup = p_cnt / n_baskets
        sup_a = item_counts[sku_a] / n_baskets
        sup_b = item_counts[sku_b] / n_baskets
        conf_a_to_b = p_cnt / item_counts[sku_a]
        conf_b_to_a = p_cnt / item_counts[sku_b]
        lift = sup / (sup_a * sup_b)
        rows.append({
            "product_a": prod_names[sku_a],
            "product_b": prod_names[sku_b],
            "pair_baskets_py": int(p_cnt),
            "support_py": round(sup, 4),
            "confidence_a_to_b_py": round(conf_a_to_b, 4),
            "confidence_b_to_a_py": round(conf_b_to_a, 4),
            "lift_py": round(lift, 4),
        })

    return pd.DataFrame(rows).sort_values(
        ["pair_baskets_py", "lift_py", "product_a", "product_b"],
        ascending=[False, False, True, True],
    ).reset_index(drop=True)


def compute_sql_pairs(db_path: Path) -> pd.DataFrame:
    """Compute equivalent product-pair metrics via SQLite self-join on distinct basket SKUs."""
    sql = """
    WITH total_baskets AS (
        SELECT COUNT(*) AS n_baskets FROM fact_transactions
    ),
    basket_skus AS (
        SELECT DISTINCT transaction_id, product_id FROM fact_transaction_items
    ),
    item_counts AS (
        SELECT product_id, COUNT(*) AS item_baskets FROM basket_skus GROUP BY product_id
    ),
    pair_counts AS (
        SELECT
            a.product_id AS product_a_id,
            b.product_id AS product_b_id,
            COUNT(*) AS pair_baskets
        FROM basket_skus a
        JOIN basket_skus b
          ON a.transaction_id = b.transaction_id
         AND a.product_id < b.product_id
        GROUP BY a.product_id, b.product_id
    )
    SELECT
        pa.product_name AS product_a,
        pb.product_name AS product_b,
        pc.pair_baskets AS pair_baskets_sql,
        ROUND(1.0 * pc.pair_baskets / tb.n_baskets, 4) AS support_sql,
        ROUND(1.0 * pc.pair_baskets / ia.item_baskets, 4) AS confidence_a_to_b_sql,
        ROUND(1.0 * pc.pair_baskets / ib.item_baskets, 4) AS confidence_b_to_a_sql,
        ROUND(
            (1.0 * pc.pair_baskets / tb.n_baskets)
            / ((1.0 * ia.item_baskets / tb.n_baskets) * (1.0 * ib.item_baskets / tb.n_baskets)),
            4
        ) AS lift_sql
    FROM pair_counts pc
    JOIN dim_product pa ON pc.product_a_id = pa.product_id
    JOIN dim_product pb ON pc.product_b_id = pb.product_id
    JOIN item_counts ia ON pc.product_a_id = ia.product_id
    JOIN item_counts ib ON pc.product_b_id = ib.product_id
    CROSS JOIN total_baskets tb
    ORDER BY pc.pair_baskets DESC, lift_sql DESC, pa.product_name ASC, pb.product_name ASC;
    """
    conn = sqlite3.connect(db_path)
    try:
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


def verify_pair_agreement(
    clean_dir: Path = CLEAN_DIR,
    db_path: Path = DB_PATH,
) -> dict:
    """Compare Python and SQL pair counts and metrics; return verification summary."""
    txns_df = pd.read_csv(clean_dir / "transactions.csv")
    items_df = pd.read_csv(clean_dir / "transaction_items.csv")
    products_df = pd.read_csv(clean_dir / "products.csv")

    py_df = compute_python_pairs(txns_df, items_df, products_df)
    sql_df = compute_sql_pairs(db_path)

    merged = py_df.merge(sql_df, on=["product_a", "product_b"], how="outer")
    missing_rows = int(merged["pair_baskets_py"].isna().sum() + merged["pair_baskets_sql"].isna().sum())

    if missing_rows == 0:
        count_diff = merged["pair_baskets_py"] != merged["pair_baskets_sql"]
        sup_diff = (merged["support_py"] - merged["support_sql"]).abs() > 1e-4
        conf_diff = (merged["confidence_a_to_b_py"] - merged["confidence_a_to_b_sql"]).abs() > 1e-4
        lift_diff = (merged["lift_py"] - merged["lift_sql"]).abs() > 1e-3
        mismatches_df = merged[count_diff | sup_diff | conf_diff | lift_diff]
    else:
        mismatches_df = merged[merged["pair_baskets_py"].isna() | merged["pair_baskets_sql"].isna()]

    top10 = merged.sort_values(["pair_baskets_py", "lift_py"], ascending=[False, False]).head(10)[
        ["product_a", "product_b", "pair_baskets_py", "pair_baskets_sql", "support_py", "confidence_a_to_b_py", "lift_py"]
    ]
    top10 = top10.rename(columns={
        "product_a": "Product A",
        "product_b": "Product B",
        "pair_baskets_py": "Python Count",
        "pair_baskets_sql": "SQL Count",
        "support_py": "Support",
        "confidence_a_to_b_py": "Confidence (A->B)",
        "lift_py": "Lift",
    })

    mismatch_count = int(len(mismatches_df))
    return {
        "status": "PASS" if (missing_rows == 0 and mismatch_count == 0) else "FAIL",
        "python_pairs_count": int(len(py_df)),
        "sql_pairs_count": int(len(sql_df)),
        "missing_pairs": missing_rows,
        "metric_mismatches": mismatch_count,
        "mismatches_df": mismatches_df,
        "top10_df": top10,
    }


def main() -> int:
    res = verify_pair_agreement()
    print(f"Python pairs evaluated: {res['python_pairs_count']}")
    print(f"SQL pairs evaluated:    {res['sql_pairs_count']}")
    print(f"Missing pairs:          {res['missing_pairs']}")
    print(f"Metric mismatches:      {res['metric_mismatches']}")
    print(f"Verification Status:    {res['status']}")
    print("\nTop 10 Product Pairs (Python vs. SQL Agreement):")
    print(res["top10_df"].to_string(index=False))

    if res["status"] != "PASS":
        print("\nMismatched rows:")
        print(res["mismatches_df"].to_string(index=False))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
