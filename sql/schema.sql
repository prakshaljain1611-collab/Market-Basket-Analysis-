-- Star Schema DDL for Retail Market Basket Analysis (SQLite)
-- Note: For Oracle, replace TEXT -> VARCHAR2(n), INTEGER -> NUMBER(10)/NUMBER(1),
-- REAL -> NUMBER(10,2), date/timestamp TEXT -> DATE/TIMESTAMP, and remove PRAGMA.

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_transaction_items;
DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS dim_region;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_date;

CREATE TABLE dim_date (
    date_key     INTEGER PRIMARY KEY,                     -- YYYYMMDD
    full_date    TEXT    NOT NULL UNIQUE,                 -- YYYY-MM-DD
    year_num     INTEGER NOT NULL,
    quarter_num  INTEGER NOT NULL,
    month_num    INTEGER NOT NULL,
    month_name   TEXT    NOT NULL,
    day_of_week  INTEGER NOT NULL,                        -- 1=Mon .. 7=Sun
    day_name     TEXT    NOT NULL,
    is_weekend   INTEGER NOT NULL,                        -- 0 or 1
    CONSTRAINT chk_date_quarter CHECK (quarter_num BETWEEN 1 AND 4),
    CONSTRAINT chk_date_month   CHECK (month_num BETWEEN 1 AND 12),
    CONSTRAINT chk_date_dow     CHECK (day_of_week BETWEEN 1 AND 7),
    CONSTRAINT chk_date_weekend CHECK (is_weekend IN (0, 1))
);

CREATE TABLE dim_customer (
    customer_id   TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    segment       TEXT NOT NULL,
    region        TEXT NOT NULL,
    city          TEXT NOT NULL,
    signup_date   TEXT,                                   -- NULL allowed for Guest ('CUST-0000')
    CONSTRAINT chk_cust_segment CHECK (segment IN ('Regular', 'VIP', 'New', 'Guest')),
    CONSTRAINT chk_cust_region  CHECK (region IN ('North', 'South', 'East', 'West', 'Unknown'))
);

CREATE TABLE dim_product (
    product_id   TEXT PRIMARY KEY,
    product_name TEXT NOT NULL,
    category     TEXT NOT NULL,
    unit_price   REAL NOT NULL,
    unit_cost    REAL NOT NULL,
    CONSTRAINT chk_prod_cat   CHECK (category IN (
        'Dairy', 'Bakery', 'Beverages', 'Snacks', 'Fresh Produce', 'Household'
    )),
    CONSTRAINT chk_prod_price CHECK (unit_price > 0),
    CONSTRAINT chk_prod_cost  CHECK (unit_cost > 0 AND unit_cost <= unit_price)
);

CREATE TABLE dim_region (
    region_key  INTEGER PRIMARY KEY,
    region_name TEXT NOT NULL UNIQUE,
    CONSTRAINT chk_region_name CHECK (region_name IN ('North', 'South', 'East', 'West', 'Unknown'))
);

CREATE TABLE fact_transactions (
    transaction_id    TEXT PRIMARY KEY,
    date_key          INTEGER NOT NULL,
    customer_id       TEXT    NOT NULL,
    region_key        INTEGER NOT NULL,
    transaction_at    TEXT    NOT NULL,                   -- YYYY-MM-DD HH:MM:SS
    payment_method    TEXT    NOT NULL,
    discount_pct      INTEGER NOT NULL DEFAULT 0,
    is_returned       INTEGER NOT NULL DEFAULT 0,
    unique_skus       INTEGER NOT NULL,
    item_count        INTEGER NOT NULL,
    gross_amount      REAL    NOT NULL,
    net_amount        REAL    NOT NULL,
    data_quality_flag TEXT    NOT NULL,

    CONSTRAINT fk_txn_date     FOREIGN KEY (date_key)    REFERENCES dim_date(date_key),
    CONSTRAINT fk_txn_customer FOREIGN KEY (customer_id) REFERENCES dim_customer(customer_id),
    CONSTRAINT fk_txn_region   FOREIGN KEY (region_key)  REFERENCES dim_region(region_key),

    CONSTRAINT chk_txn_pay      CHECK (payment_method IN ('UPI', 'Card', 'Cash', 'Wallet', 'Unknown')),
    CONSTRAINT chk_txn_discount CHECK (discount_pct BETWEEN 0 AND 100),
    CONSTRAINT chk_txn_returned CHECK (is_returned IN (0, 1)),
    CONSTRAINT chk_txn_skus     CHECK (unique_skus >= 0),
    CONSTRAINT chk_txn_items    CHECK (item_count >= 0),
    CONSTRAINT chk_txn_gross    CHECK (gross_amount >= 0),
    CONSTRAINT chk_txn_net      CHECK (net_amount >= 0 AND net_amount <= gross_amount + 0.01)
);

CREATE TABLE fact_transaction_items (
    line_id           TEXT PRIMARY KEY,
    transaction_id    TEXT    NOT NULL,
    product_id        TEXT    NOT NULL,
    date_key          INTEGER NOT NULL,
    customer_id       TEXT    NOT NULL,
    quantity          INTEGER NOT NULL,
    unit_price        REAL    NOT NULL,
    line_total        REAL    NOT NULL,
    data_quality_flag TEXT    NOT NULL,

    CONSTRAINT fk_item_txn      FOREIGN KEY (transaction_id) REFERENCES fact_transactions(transaction_id),
    CONSTRAINT fk_item_product  FOREIGN KEY (product_id)     REFERENCES dim_product(product_id),
    CONSTRAINT fk_item_date     FOREIGN KEY (date_key)       REFERENCES dim_date(date_key),
    CONSTRAINT fk_item_customer FOREIGN KEY (customer_id)    REFERENCES dim_customer(customer_id),

    CONSTRAINT chk_item_qty   CHECK (quantity > 0),
    CONSTRAINT chk_item_price CHECK (unit_price > 0),
    CONSTRAINT chk_item_total CHECK (line_total > 0)
);
