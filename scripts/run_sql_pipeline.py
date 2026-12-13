"""SQLite Star Schema Loader & Query Runner for Market Basket Analysis.

1. Creates/rebuilds data/market_basket.db from sql/schema.sql.
2. Loads cleaned retail CSVs from data/clean/ into dimensions and facts.
3. Executes all 7 named SQL queries in sql/queries.sql and exports CSVs
   to data/outputs/.
"""

import csv
import re
import sqlite3
from datetime import datetime
from pathlib import Path

SCHEMA_PATH = Path("sql/schema.sql")
VIEWS_PATH = Path("sql/views.sql")
QUERIES_PATH = Path("sql/queries.sql")
CLEAN_DIR = Path("data/clean")
DB_PATH = Path("data/market_basket.db")
OUTPUT_DIR = Path("data/outputs")


def read_csv_rows(path: Path) -> list[dict]:
    """Read all rows from a UTF-8 CSV file as dictionaries."""
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def none_if_empty(value: str | None) -> str | None:
    """Convert blank CSV strings to SQL NULL (None)."""
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped != "" else None


def to_date_key(dt_str: str) -> int:
    """Extract YYYYMMDD integer key from a date or datetime string."""
    return int(dt_str.strip()[:10].replace("-", ""))


def build_dim_date_rows(transactions: list[dict]) -> list[tuple]:
    """Build unique dim_date rows covering all transaction dates."""
    date_strings = {row["transaction_date"].strip()[:10] for row in transactions}
    dim_rows = []
    for ds in sorted(date_strings):
        dt = datetime.strptime(ds, "%Y-%m-%d")
        dow = dt.isoweekday()
        dim_rows.append((
            int(dt.strftime("%Y%m%d")),
            ds,
            dt.year,
            (dt.month - 1) // 3 + 1,
            dt.month,
            dt.strftime("%B"),
            dow,
            dt.strftime("%A"),
            1 if dow >= 6 else 0,
        ))
    return dim_rows


def load_star_schema(conn: sqlite3.Connection) -> None:
    """Populate dimension and fact tables from data/clean/ CSV files."""
    customers = read_csv_rows(CLEAN_DIR / "customers.csv")
    products = read_csv_rows(CLEAN_DIR / "products.csv")
    transactions = read_csv_rows(CLEAN_DIR / "transactions.csv")
    items = read_csv_rows(CLEAN_DIR / "transaction_items.csv")

    # 1. dim_date
    conn.executemany(
        """
        INSERT INTO dim_date (
            date_key, full_date, year_num, quarter_num,
            month_num, month_name, day_of_week, day_name, is_weekend
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        build_dim_date_rows(transactions),
    )

    # 2. dim_customer (include 'CUST-0000' Guest sentinel for FK integrity)
    cust_rows = [
        (
            r["customer_id"],
            r["customer_name"],
            r["segment"],
            r["region"],
            r["city"],
            none_if_empty(r["signup_date"]),
        )
        for r in customers
    ]
    cust_rows.append(("CUST-0000", "Guest Customer", "Guest", "Unknown", "Unknown", None))
    conn.executemany(
        """
        INSERT INTO dim_customer (customer_id, customer_name, segment, region, city, signup_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        cust_rows,
    )

    # 3. dim_product
    prod_rows = [
        (
            r["product_id"],
            r["product_name"],
            r["category"],
            float(r["unit_price"]),
            float(r["unit_cost"]),
        )
        for r in products
    ]
    conn.executemany(
        """
        INSERT INTO dim_product (product_id, product_name, category, unit_price, unit_cost)
        VALUES (?, ?, ?, ?, ?)
        """,
        prod_rows,
    )

    # 4. dim_region
    regions = sorted({r["store_region"] for r in transactions})
    region_map = {reg: idx for idx, reg in enumerate(regions, start=1)}
    conn.executemany(
        "INSERT INTO dim_region (region_key, region_name) VALUES (?, ?)",
        [(idx, reg) for reg, idx in region_map.items()],
    )

    # 5. fact_transactions
    txn_meta = {}
    txn_rows = []
    for t in transactions:
        dk = to_date_key(t["transaction_date"])
        txn_meta[t["transaction_id"]] = (dk, t["customer_id"])
        txn_rows.append((
            t["transaction_id"],
            dk,
            t["customer_id"],
            region_map[t["store_region"]],
            t["transaction_date"],
            t["payment_method"],
            int(t["discount_pct"]),
            int(t["is_returned"]),
            int(t["unique_skus"]),
            int(t["item_count"]),
            float(t["gross_amount"]),
            float(t["net_amount"]),
            t["data_quality_flag"],
        ))
    conn.executemany(
        """
        INSERT INTO fact_transactions (
            transaction_id, date_key, customer_id, region_key,
            transaction_at, payment_method, discount_pct, is_returned,
            unique_skus, item_count, gross_amount, net_amount, data_quality_flag
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        txn_rows,
    )

    # 6. fact_transaction_items
    item_rows = []
    for it in items:
        dk, cid = txn_meta[it["transaction_id"]]
        item_rows.append((
            it["line_id"],
            it["transaction_id"],
            it["product_id"],
            dk,
            cid,
            int(it["quantity"]),
            float(it["unit_price"]),
            float(it["line_total"]),
            it["data_quality_flag"],
        ))
    conn.executemany(
        """
        INSERT INTO fact_transaction_items (
            line_id, transaction_id, product_id, date_key, customer_id,
            quantity, unit_price, line_total, data_quality_flag
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        item_rows,
    )
    conn.commit()

    print("Loaded star schema tables into data/market_basket.db:")
    for tbl in (
        "dim_date",
        "dim_customer",
        "dim_product",
        "dim_region",
        "fact_transactions",
        "fact_transaction_items",
    ):
        cnt = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        print(f"  {tbl}: {cnt} rows")


def parse_named_queries(sql_text: str) -> list[tuple[str, str]]:
    """Split sql/queries.sql into (query_name, sql_statement) pairs."""
    pattern = re.compile(r"^--\s*name:\s*([A-Za-z0-9_]+)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(sql_text))
    queries = []
    for idx, match in enumerate(matches):
        name = match.group(1)
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(sql_text)
        stmt = sql_text[start:end].strip().rstrip(";")
        if stmt:
            queries.append((name, stmt))
    return queries


def run_queries(conn: sqlite3.Connection) -> None:
    """Execute every query in sql/queries.sql and export CSVs to data/outputs/."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    queries = parse_named_queries(QUERIES_PATH.read_text(encoding="utf-8"))

    print("\nExecuted queries and saved outputs to data/outputs/:")
    for name, stmt in queries:
        cursor = conn.execute(stmt)
        headers = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
        out_path = OUTPUT_DIR / f"{name}.csv"
        with out_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)
        print(f"  {out_path.name}: {len(rows)} rows")


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        load_star_schema(conn)
        if VIEWS_PATH.exists():
            conn.executescript(VIEWS_PATH.read_text(encoding="utf-8"))
        run_queries(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
