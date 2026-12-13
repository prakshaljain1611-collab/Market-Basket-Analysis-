"""Retail Data Cleaning Script for Market Basket Analysis.

Reads raw CSVs from data/raw/, applies explicit cleaning rules without silently
dropping rows, computes basket totals, writes cleaned CSVs to data/clean/, and
outputs data/clean/data_quality_log.csv (issue, rule_applied, rows_affected).
"""

from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")


def log_issue(logs: list[dict], issue: str, rule_applied: str, rows_affected: int) -> None:
    """Append an audit record to the data quality log."""
    logs.append({
        "issue": issue,
        "rule_applied": rule_applied,
        "rows_affected": int(rows_affected),
    })


def clean_customers(logs: list[dict]) -> pd.DataFrame:
    """Clean customers.csv: deduplicate, standardize segment, and fill missing cities."""
    df = pd.read_csv(RAW_DIR / "customers.csv", dtype=str, keep_default_na=True)
    for col in ("customer_id", "customer_name", "region", "signup_date"):
        df[col] = df[col].fillna("").str.strip()

    dups = int(df.duplicated(subset=["customer_id"]).sum())
    if dups > 0:
        df = df.drop_duplicates(subset=["customer_id"], keep="first")
    log_issue(
        logs,
        "duplicate_customer_ids",
        "Removed duplicate customer_id rows in customers.csv keeping the first record.",
        dups,
    )

    seg_map = {
        "regular": "Regular",
        "reg": "Regular",
        "vip": "VIP",
        "v.i.p": "VIP",
        "new": "New",
    }
    seg_orig = df["segment"].fillna("")
    seg_clean = seg_orig.str.strip().str.lower().map(seg_map).fillna(seg_orig.str.strip())
    seg_fixed = int((seg_orig != seg_clean).sum())
    df["segment"] = seg_clean
    log_issue(
        logs,
        "inconsistent_customer_segment",
        "Normalized customer segment casing, whitespace, and abbreviations (Reg/V.I.P) to Regular/VIP/New.",
        seg_fixed,
    )

    city_missing = df["city"].isna() | (df["city"].str.strip() == "")
    city_missing_count = int(city_missing.sum())
    df.loc[city_missing, "city"] = "Unknown"
    df["city"] = df["city"].str.strip()
    log_issue(
        logs,
        "missing_customer_city",
        "Filled missing city values in customers.csv with 'Unknown' instead of dropping rows.",
        city_missing_count,
    )

    return df.sort_values("customer_id").reset_index(drop=True)


def clean_products(logs: list[dict]) -> pd.DataFrame:
    """Load, trim, and validate products.csv."""
    df = pd.read_csv(RAW_DIR / "products.csv", dtype=str)
    for col in ("product_id", "product_name", "category"):
        df[col] = df[col].str.strip()
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="raise").round(2)
    df["unit_cost"] = pd.to_numeric(df["unit_cost"], errors="raise").round(2)

    dups = int(df.duplicated(subset=["product_id"]).sum())
    if dups > 0:
        df = df.drop_duplicates(subset=["product_id"], keep="first")
    log_issue(
        logs,
        "duplicate_product_ids",
        "Removed duplicate product_id rows in products.csv keeping the first record.",
        dups,
    )
    return df.sort_values("product_id").reset_index(drop=True)


def clean_transactions(customers_df: pd.DataFrame, logs: list[dict]) -> pd.DataFrame:
    """Clean transactions.csv and log every transformation rule."""
    df = pd.read_csv(RAW_DIR / "transactions.csv", dtype=str, keep_default_na=True)
    df["data_quality_flag"] = ""

    def append_flag(mask: pd.Series, text: str) -> None:
        if not mask.any():
            return
        cur = df.loc[mask, "data_quality_flag"]
        df.loc[mask, "data_quality_flag"] = cur.where(cur == "", cur + "; ") + text

    # 1. Exact duplicate rows
    exact_dup_mask = df.duplicated(keep="first")
    exact_dup_cnt = int(exact_dup_mask.sum())
    df = df.loc[~exact_dup_mask].copy()
    log_issue(
        logs,
        "exact_duplicate_transactions",
        "Removed exact duplicate rows in transactions.csv keeping the first occurrence.",
        exact_dup_cnt,
    )

    # 2. Standardize payment_method (before near-dup check)
    pay_map = {
        "upi": "UPI",
        "card": "Card",
        "credit card": "Card",
        "cash": "Cash",
        "wallet": "Wallet",
        "e-wallet": "Wallet",
    }
    pay_orig = df["payment_method"].fillna("")
    missing_pay_mask = df["payment_method"].isna() | (pay_orig.str.strip() == "")
    missing_pay_cnt = int(missing_pay_mask.sum())
    pay_clean = pay_orig.str.strip().str.lower().map(pay_map).fillna(pay_orig.str.strip())
    pay_clean.loc[missing_pay_mask] = "Unknown"
    pay_text_fixed = int(((~missing_pay_mask) & (pay_orig != pay_clean)).sum())
    df["payment_method"] = pay_clean
    append_flag(missing_pay_mask, "Missing payment_method")
    log_issue(
        logs,
        "missing_payment_method",
        "Filled missing payment_method values with 'Unknown' and flagged affected transactions.",
        missing_pay_cnt,
    )
    log_issue(
        logs,
        "inconsistent_payment_text",
        "Trimmed spaces and normalized payment_method variants (Credit Card/E-Wallet) to UPI/Card/Cash/Wallet.",
        pay_text_fixed,
    )

    # 3. Near-duplicate transaction_id rows
    df["transaction_id"] = df["transaction_id"].str.strip()
    near_dup_mask = df.duplicated(subset=["transaction_id"], keep="first")
    near_dup_cnt = int(near_dup_mask.sum())
    df = df.loc[~near_dup_mask].copy()
    log_issue(
        logs,
        "near_duplicate_transactions",
        "Removed remaining duplicate transaction_id rows after text normalization keeping first record.",
        near_dup_cnt,
    )

    # 4. Standardize store_region & fill missing
    reg_map = {
        "north": "North",
        "nrt": "North",
        "south": "South",
        "sth": "South",
        "east": "East",
        "west": "West",
        "wst": "West",
    }
    reg_orig = df["store_region"].fillna("")
    missing_reg_mask = df["store_region"].isna() | (reg_orig.str.strip() == "")
    missing_reg_cnt = int(missing_reg_mask.sum())
    reg_clean = reg_orig.str.strip().str.lower().map(reg_map).fillna(reg_orig.str.strip())
    reg_clean.loc[missing_reg_mask] = "Unknown"
    reg_text_fixed = int(((~missing_reg_mask) & (reg_orig != reg_clean)).sum())
    df["store_region"] = reg_clean
    append_flag(missing_reg_mask, "Missing store_region")
    log_issue(
        logs,
        "missing_store_region",
        "Filled missing store_region values with 'Unknown' and flagged rows without dropping.",
        missing_reg_cnt,
    )
    log_issue(
        logs,
        "inconsistent_region_text",
        "Normalized store_region casing, spaces, and abbreviations (Nrt/Sth/Wst) to North/South/East/West.",
        reg_text_fixed,
    )

    # 5. Standardize mixed transaction_date formats
    slash_mask = df["transaction_date"].fillna("").str.contains("/", regex=False)
    slash_cnt = int(slash_mask.sum())
    parsed_dt = pd.to_datetime(df["transaction_date"], format="%Y-%m-%d %H:%M:%S", errors="coerce")
    if slash_cnt > 0:
        parsed_dt.loc[slash_mask] = pd.to_datetime(
            df.loc[slash_mask, "transaction_date"], format="%d/%m/%Y %H:%M", errors="coerce"
        )
    df["transaction_date"] = parsed_dt
    log_issue(
        logs,
        "inconsistent_transaction_date_format",
        "Parsed DD/MM/YYYY HH:MM transaction_date strings and standardized all timestamps to YYYY-MM-DD HH:MM:SS.",
        slash_cnt,
    )

    # 6. Missing or unknown customer_id -> map to Guest Customer 'CUST-0000'
    missing_cust_mask = df["customer_id"].isna() | (df["customer_id"].str.strip() == "")
    missing_cust_cnt = int(missing_cust_mask.sum())
    df.loc[missing_cust_mask, "customer_id"] = "CUST-0000"
    df["customer_id"] = df["customer_id"].str.strip()
    append_flag(missing_cust_mask, "Missing customer_id")
    log_issue(
        logs,
        "missing_customer_id",
        "Assigned missing customer_id values to guest ID 'CUST-0000' and flagged affected rows.",
        missing_cust_cnt,
    )

    valid_custs = set(customers_df["customer_id"]) | {"CUST-0000"}
    unknown_cust_mask = ~df["customer_id"].isin(valid_custs)
    unknown_cust_cnt = int(unknown_cust_mask.sum())
    df.loc[unknown_cust_mask, "customer_id"] = "CUST-0000"
    append_flag(unknown_cust_mask, "Unknown customer_id mapped to CUST-0000")
    log_issue(
        logs,
        "invalid_unknown_customer_id",
        "Replaced unknown customer_id references not in customers.csv with guest ID 'CUST-0000'.",
        unknown_cust_cnt,
    )

    # 7. Invalid discount_pct (< 0 or > 100) -> reset to 0
    df["discount_pct"] = pd.to_numeric(df["discount_pct"], errors="coerce")
    invalid_disc_mask = df["discount_pct"].isna() | (df["discount_pct"] < 0) | (df["discount_pct"] > 100)
    invalid_disc_cnt = int(invalid_disc_mask.sum())
    df.loc[invalid_disc_mask, "discount_pct"] = 0
    df["discount_pct"] = df["discount_pct"].astype(int)
    append_flag(invalid_disc_mask, "Invalid discount_pct reset to 0")
    log_issue(
        logs,
        "invalid_discount_pct",
        "Reset out-of-range discount_pct values (< 0 or > 100) to 0 and flagged rows.",
        invalid_disc_cnt,
    )

    df["is_returned"] = pd.to_numeric(df["is_returned"], errors="coerce").fillna(0).astype(int)
    df["data_quality_flag"] = df["data_quality_flag"].replace("", "Clean")
    return df.sort_values("transaction_id").reset_index(drop=True)


def clean_transaction_items(
    transactions_df: pd.DataFrame,
    products_df: pd.DataFrame,
    logs: list[dict],
) -> pd.DataFrame:
    """Clean transaction_items.csv, repair missing/negative prices & quantities, and log rules."""
    df = pd.read_csv(RAW_DIR / "transaction_items.csv", dtype=str, keep_default_na=True)
    df["data_quality_flag"] = ""

    for col in ("line_id", "transaction_id", "product_id"):
        df[col] = df[col].fillna("").str.strip()

    # 1. Exact duplicate line items
    dup_mask = df.duplicated(keep="first")
    dup_cnt = int(dup_mask.sum())
    df = df.loc[~dup_mask].copy()
    log_issue(
        logs,
        "duplicate_transaction_items",
        "Removed exact duplicate rows in transaction_items.csv keeping the first occurrence.",
        dup_cnt,
    )

    # 2. Remove unknown SKU references (logged explicitly, never silent)
    valid_skus = set(products_df["product_id"])
    unknown_sku_mask = ~df["product_id"].isin(valid_skus)
    unknown_sku_cnt = int(unknown_sku_mask.sum())
    df = df.loc[~unknown_sku_mask].copy()
    log_issue(
        logs,
        "invalid_unknown_product_id",
        "Removed line items referencing unknown product_id ('SKU-999') absent from products.csv.",
        unknown_sku_cnt,
    )

    # 3. Fix invalid quantity (<= 0) -> clamp to 1
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    bad_qty_mask = df["quantity"].isna() | (df["quantity"] <= 0)
    bad_qty_cnt = int(bad_qty_mask.sum())
    df.loc[bad_qty_mask, "quantity"] = 1
    df["quantity"] = df["quantity"].astype(int)
    df.loc[bad_qty_mask, "data_quality_flag"] = "Invalid quantity reset to 1"
    log_issue(
        logs,
        "invalid_item_quantity",
        "Reset non-positive quantity values (<= 0) to 1 and flagged affected line items.",
        bad_qty_cnt,
    )

    # 4. Repair missing or negative unit_price from products.csv catalog
    price_map = dict(zip(products_df["product_id"], products_df["unit_price"]))
    raw_price_str = df["unit_price"].astype("string").str.strip()
    missing_price_mask = df["unit_price"].isna() | (raw_price_str == "")
    missing_price_cnt = int(missing_price_mask.sum())

    parsed_price = pd.to_numeric(df["unit_price"], errors="coerce")
    neg_price_mask = (~missing_price_mask) & (parsed_price.isna() | (parsed_price <= 0))
    neg_price_cnt = int(neg_price_mask.sum())

    repair_mask = missing_price_mask | neg_price_mask
    parsed_price.loc[repair_mask] = df.loc[repair_mask, "product_id"].map(price_map)
    df["unit_price"] = parsed_price.round(2)

    if missing_price_mask.any():
        cur = df.loc[missing_price_mask, "data_quality_flag"]
        df.loc[missing_price_mask, "data_quality_flag"] = cur.where(cur == "", cur + "; ") + "Imputed missing unit_price"
    if neg_price_mask.any():
        cur = df.loc[neg_price_mask, "data_quality_flag"]
        df.loc[neg_price_mask, "data_quality_flag"] = cur.where(cur == "", cur + "; ") + "Replaced negative unit_price"

    log_issue(
        logs,
        "missing_item_unit_price",
        "Imputed missing unit_price in transaction_items.csv from products.csv catalog.",
        missing_price_cnt,
    )
    log_issue(
        logs,
        "invalid_negative_item_price",
        "Replaced negative/invalid unit_price values from products.csv catalog and flagged rows.",
        neg_price_cnt,
    )

    # 5. Ensure no duplicate (transaction_id, product_id) pairs or orphan transaction_ids
    dup_pair_mask = df.duplicated(subset=["transaction_id", "product_id"], keep="first")
    dup_pair_cnt = int(dup_pair_mask.sum())
    if dup_pair_cnt > 0:
        df = df.loc[~dup_pair_mask].copy()
    log_issue(
        logs,
        "duplicate_basket_product_lines",
        "Checked and removed duplicate (transaction_id, product_id) pairs within a basket.",
        dup_pair_cnt,
    )

    orphan_txn_cnt = int((~df["transaction_id"].isin(set(transactions_df["transaction_id"]))).sum())
    log_issue(
        logs,
        "orphan_transaction_items",
        "Verified all line items match a valid transaction_id in cleaned transactions.csv.",
        orphan_txn_cnt,
    )

    df["line_total"] = (df["quantity"] * df["unit_price"]).round(2)
    df["data_quality_flag"] = df["data_quality_flag"].replace("", "Clean")
    return df.sort_values(["transaction_id", "product_id"]).reset_index(drop=True)


def enrich_transaction_totals(transactions_df: pd.DataFrame, items_df: pd.DataFrame) -> pd.DataFrame:
    """Compute item_count, unique_skus, gross_amount, and net_amount per basket."""
    agg = (
        items_df.groupby("transaction_id")
        .agg(
            unique_skus=("product_id", "count"),
            item_count=("quantity", "sum"),
            gross_amount=("line_total", "sum"),
        )
        .reset_index()
    )
    merged = transactions_df.merge(agg, on="transaction_id", how="left")
    merged["unique_skus"] = merged["unique_skus"].fillna(0).astype(int)
    merged["item_count"] = merged["item_count"].fillna(0).astype(int)
    merged["gross_amount"] = merged["gross_amount"].fillna(0.0).round(2)
    merged["net_amount"] = (merged["gross_amount"] * (1.0 - merged["discount_pct"] / 100.0)).round(2)
    return merged


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    logs: list[dict] = []

    customers_df = clean_customers(logs)
    products_df = clean_products(logs)
    transactions_df = clean_transactions(customers_df, logs)
    items_df = clean_transaction_items(transactions_df, products_df, logs)
    transactions_df = enrich_transaction_totals(transactions_df, items_df)

    customers_df.to_csv(CLEAN_DIR / "customers.csv", index=False)
    products_df.to_csv(CLEAN_DIR / "products.csv", index=False)
    transactions_df.to_csv(CLEAN_DIR / "transactions.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")
    items_df.to_csv(CLEAN_DIR / "transaction_items.csv", index=False)

    log_df = pd.DataFrame(logs, columns=["issue", "rule_applied", "rows_affected"])
    log_df.to_csv(CLEAN_DIR / "data_quality_log.csv", index=False)

    print("Cleaned retail files written to data/clean/:")
    print(f"  customers.csv: {len(customers_df)} rows")
    print(f"  products.csv: {len(products_df)} rows")
    print(f"  transactions.csv: {len(transactions_df)} rows")
    print(f"  transaction_items.csv: {len(items_df)} rows")
    print(f"  data_quality_log.csv: {len(log_df)} rules logged")
    print("\nData quality summary:")
    print(log_df.to_string(index=False))


if __name__ == "__main__":
    main()
