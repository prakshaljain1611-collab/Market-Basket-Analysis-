"""Synthetic Retail Transaction Dataset Generator for Market Basket Analysis.

Generates 4 relational CSV files into data/raw/ using a fixed seed (42):
    - customers.csv (500 rows)
    - products.csv (30 SKUs across 6 categories)
    - transactions.csv (4,000 base baskets + 60 duplicates = 4,060 rows)
    - transaction_items.csv (basket line items with realistic co-purchase bundles + duplicates)

Intentionally injects duplicates, missing values, invalid values, and
inconsistent text/date formats for data cleaning practice.
"""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 42
OUTPUT_DIR = Path("data/raw")
NUM_CUSTOMERS = 500
NUM_BASE_TRANSACTIONS = 4000


def generate_customers(rng: random.Random) -> tuple[list[dict], dict[str, int]]:
    """Generate 500 customer records with minor text/missing defects."""
    first_names = [
        "Aarav", "Priya", "Rohan", "Sneha", "Vikram", "Ananya", "Karthik", "Meera",
        "Arjun", "Divya", "Nikhil", "Pooja", "Rahul", "Kavya", "Siddharth", "Neha",
        "Aditya", "Ritu", "Varun", "Isha", "Karan", "Tanya", "Manish", "Shreya",
    ]
    last_names = [
        "Sharma", "Patel", "Verma", "Nair", "Reddy", "Gupta", "Iyer", "Mehta",
        "Joshi", "Rao", "Kumar", "Singh", "Das", "Kulkarni", "Bhat", "Menon",
        "Chawla", "Agarwal", "Kapoor", "Malhotra", "Bose", "Sen", "Pillai", "Desai",
    ]
    region_cities = {
        "North": ["Delhi", "Chandigarh", "Jaipur", "Lucknow"],
        "South": ["Bengaluru", "Chennai", "Hyderabad", "Kochi"],
        "East": ["Kolkata", "Bhubaneswar", "Patna", "Guwahati"],
        "West": ["Mumbai", "Pune", "Ahmedabad", "Surat"],
    }
    regions = list(region_cities.keys())
    segments = ["Regular", "VIP", "New"]

    customers = []
    base_signup = datetime(2022, 1, 1)
    for i in range(1, NUM_CUSTOMERS + 1):
        region = rng.choice(regions)
        customers.append({
            "customer_id": f"CUST-{i:04d}",
            "customer_name": f"{rng.choice(first_names)} {rng.choice(last_names)}",
            "segment": rng.choices(segments, weights=[0.62, 0.20, 0.18])[0],
            "region": region,
            "city": rng.choice(region_cities[region]),
            "signup_date": (base_signup + timedelta(days=rng.randint(0, 1080))).strftime("%Y-%m-%d"),
        })

    cust_issues = {"inconsistent_customer_segment": 0, "missing_customer_city": 0}
    idx_pool = list(range(len(customers)))
    rng.shuffle(idx_pool)

    seg_variants = {
        "Regular": ["regular", " REGULAR ", "Reg"],
        "VIP": ["vip", " VIP ", "V.I.P"],
        "New": ["new", " NEW ", "New "],
    }
    for i in idx_pool[:25]:
        orig = customers[i]["segment"]
        customers[i]["segment"] = rng.choice(seg_variants[orig])
        cust_issues["inconsistent_customer_segment"] += 1

    for i in idx_pool[25:35]:
        customers[i]["city"] = ""
        cust_issues["missing_customer_city"] += 1

    return customers, cust_issues


def generate_products() -> list[dict]:
    """Return 30 retail SKUs across 6 grocery/supermarket categories."""
    catalog = [
        # Dairy
        ("SKU-101", "Whole Milk 1L", "Dairy", 3.20, 2.10),
        ("SKU-102", "Salted Butter 250g", "Dairy", 4.50, 2.90),
        ("SKU-103", "Cheddar Cheese 200g", "Dairy", 5.20, 3.40),
        ("SKU-104", "Greek Yogurt 400g", "Dairy", 3.80, 2.30),
        ("SKU-105", "Farm Eggs (12 Pack)", "Dairy", 4.10, 2.70),
        # Bakery
        ("SKU-106", "Brown Bread Loaf", "Bakery", 2.80, 1.50),
        ("SKU-107", "Croissant (4 Pack)", "Bakery", 4.90, 2.60),
        ("SKU-108", "Burger Buns (6 Pack)", "Bakery", 3.10, 1.70),
        ("SKU-109", "Garlic Bread", "Bakery", 3.60, 1.95),
        ("SKU-110", "Multigrain Bagels", "Bakery", 4.20, 2.20),
        # Beverages
        ("SKU-111", "Arabica Coffee Beans 250g", "Beverages", 8.50, 5.10),
        ("SKU-112", "Green Tea (25 Bags)", "Beverages", 4.40, 2.40),
        ("SKU-113", "Cola 1.5L", "Beverages", 2.50, 1.30),
        ("SKU-114", "Orange Juice 1L", "Beverages", 3.90, 2.35),
        ("SKU-115", "Sparkling Water (6 Pack)", "Beverages", 4.80, 2.70),
        # Snacks
        ("SKU-116", "Salted Potato Chips", "Snacks", 2.40, 1.15),
        ("SKU-117", "Chocolate Chip Cookies", "Snacks", 3.50, 1.80),
        ("SKU-118", "Roasted Almonds 200g", "Snacks", 6.80, 4.30),
        ("SKU-119", "Salted Peanuts 250g", "Snacks", 3.20, 1.75),
        ("SKU-120", "Dark Chocolate Bar", "Snacks", 3.90, 2.10),
        # Fresh Produce & Pantry
        ("SKU-121", "Bananas (1 kg)", "Fresh Produce", 2.10, 1.20),
        ("SKU-122", "Red Apples (1 kg)", "Fresh Produce", 3.40, 2.00),
        ("SKU-123", "Rolled Oats 500g", "Fresh Produce", 3.70, 2.05),
        ("SKU-124", "Penne Pasta 500g", "Fresh Produce", 2.90, 1.45),
        ("SKU-125", "Tomato Pasta Sauce 400g", "Fresh Produce", 3.60, 1.90),
        ("SKU-126", "Extra Virgin Olive Oil 500ml", "Fresh Produce", 9.20, 5.80),
        # Household
        ("SKU-127", "Dishwashing Liquid 750ml", "Household", 3.80, 1.95),
        ("SKU-128", "Laundry Detergent 1L", "Household", 7.90, 4.50),
        ("SKU-129", "Paper Towels (4 Rolls)", "Household", 5.40, 3.10),
        ("SKU-130", "Refined Sugar 1kg", "Household", 2.60, 1.55),
    ]
    return [
        {
            "product_id": pid,
            "product_name": name,
            "category": cat,
            "unit_price": f"{price:.2f}",
            "unit_cost": f"{cost:.2f}",
        }
        for pid, name, cat, price, cost in catalog
    ]


def sample_transaction_datetime(rng: random.Random) -> datetime:
    """Sample a 2025 retail timestamp with weekend and holiday-season peaks."""
    start = datetime(2025, 1, 1, 8, 0, 0)
    while True:
        day_offset = rng.randint(0, 364)
        cand = start + timedelta(days=day_offset)
        # Higher traffic on Fri-Sun and Oct-Dec festive season
        dow_weight = [0.65, 0.65, 0.70, 0.75, 0.88, 1.00, 0.96][cand.weekday()]
        month_boost = 1.0 if cand.month in (10, 11, 12) else 0.82
        if rng.random() <= dow_weight * month_boost:
            break

    hour = rng.choices(
        range(8, 22),
        weights=[3, 5, 8, 10, 9, 8, 7, 8, 11, 14, 16, 15, 10, 5],
    )[0]
    return cand.replace(hour=hour, minute=rng.randint(0, 59), second=rng.randint(0, 59))


def generate_transactions_and_items(
    rng: random.Random,
    customers: list[dict],
    products: list[dict],
) -> tuple[list[dict], list[dict], dict[str, int]]:
    """Generate 4,000 base baskets and realistic co-purchased items, then inject issues."""
    prod_lookup = {p["product_id"]: p for p in products}
    all_skus = [p["product_id"] for p in products]

    # Realistic co-purchase bundles to create clear Apriori rules (Support, Confidence, Lift)
    bundles = [
        (["SKU-101", "SKU-106", "SKU-102", "SKU-105"], 0.24),  # Milk + Bread + Butter + Eggs
        (["SKU-111", "SKU-101", "SKU-130"], 0.16),             # Coffee + Milk + Sugar
        (["SKU-124", "SKU-125", "SKU-126", "SKU-103"], 0.15),  # Pasta + Sauce + Olive Oil + Cheddar
        (["SKU-116", "SKU-113", "SKU-117"], 0.17),             # Chips + Cola + Cookies
        (["SKU-127", "SKU-128", "SKU-129"], 0.13),             # Dish Soap + Detergent + Paper Towels
        (["SKU-121", "SKU-104", "SKU-123"], 0.14),             # Bananas + Greek Yogurt + Oats
        (["SKU-107", "SKU-111", "SKU-114"], 0.10),             # Croissant + Coffee + Orange Juice
    ]
    bundle_lists = [b[0] for b in bundles]
    bundle_weights = [b[1] for b in bundles]

    payments = ["UPI", "Card", "Cash", "Wallet"]
    discounts = [0, 5, 10, 15, 20]

    transactions = []
    items = []
    line_counter = 1

    for idx in range(1, NUM_BASE_TRANSACTIONS + 1):
        txn_id = f"TXN-{10000 + idx}"
        txn_dt = sample_transaction_datetime(rng)
        cust = rng.choice(customers)
        # Clean region lookup from customer even if customer city is dirty
        region = cust["region"]
        payment = rng.choices(payments, weights=[0.42, 0.30, 0.16, 0.12])[0]
        discount = rng.choices(discounts, weights=[0.52, 0.18, 0.16, 0.09, 0.05])[0]
        # Higher discount orders slightly more likely to be returned
        return_prob = 0.07 if discount >= 15 else 0.03
        is_returned = 1 if rng.random() < return_prob else 0

        transactions.append({
            "transaction_id": txn_id,
            "transaction_date": txn_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "customer_id": cust["customer_id"],
            "store_region": region,
            "payment_method": payment,
            "discount_pct": str(discount),
            "is_returned": str(is_returned),
        })

        # Build realistic basket SKUs
        chosen_bundle = rng.choices(bundle_lists, weights=bundle_weights)[0]
        basket_skus = set()
        # Keep 2 to all items from the primary bundle
        keep_n = rng.randint(min(2, len(chosen_bundle)), len(chosen_bundle))
        basket_skus.update(rng.sample(chosen_bundle, keep_n))

        # Sometimes pair a snack/produce item alongside
        extra_count = rng.choices([0, 1, 2], weights=[0.45, 0.38, 0.17])[0]
        if extra_count > 0:
            basket_skus.update(rng.sample(all_skus, extra_count))

        for sku in sorted(basket_skus):
            qty = rng.choices([1, 2, 3, 4], weights=[0.66, 0.22, 0.08, 0.04])[0]
            items.append({
                "line_id": f"LINE-{line_counter:05d}",
                "transaction_id": txn_id,
                "product_id": sku,
                "quantity": str(qty),
                "unit_price": prod_lookup[sku]["unit_price"],
            })
            line_counter += 1

    issues = {
        "missing_customer_id": 0,
        "missing_store_region": 0,
        "missing_payment_method": 0,
        "invalid_unknown_customer_id": 0,
        "invalid_discount_pct": 0,
        "inconsistent_region_text": 0,
        "inconsistent_payment_text": 0,
        "inconsistent_transaction_date_format": 0,
        "exact_duplicate_transactions": 0,
        "near_duplicate_transactions": 0,
        "missing_item_unit_price": 0,
        "invalid_item_quantity": 0,
        "invalid_negative_item_price": 0,
        "invalid_unknown_product_id": 0,
        "duplicate_transaction_items": 0,
    }

    # --- Inject defects into transactions.csv ---
    t_idx = list(range(len(transactions)))
    rng.shuffle(t_idx)
    cursor = 0

    def take_t(n: int) -> list[int]:
        nonlocal cursor
        s = t_idx[cursor:cursor + n]
        cursor += n
        return s

    for i in take_t(120):
        transactions[i]["customer_id"] = ""
        issues["missing_customer_id"] += 1

    for i in take_t(80):
        transactions[i]["store_region"] = ""
        issues["missing_store_region"] += 1

    for i in take_t(80):
        transactions[i]["payment_method"] = ""
        issues["missing_payment_method"] += 1

    for i in take_t(25):
        transactions[i]["customer_id"] = "CUST-9999"
        issues["invalid_unknown_customer_id"] += 1

    for i in take_t(30):
        transactions[i]["discount_pct"] = rng.choice(["-5", "120"])
        issues["invalid_discount_pct"] += 1

    reg_variants = {
        "North": ["north", " NORTH ", "Nrt"],
        "South": ["south", " SOUTH ", "Sth"],
        "East": ["east", " EAST ", "East "],
        "West": ["west", " WEST ", "Wst"],
    }
    for i in take_t(160):
        orig = transactions[i]["store_region"]
        if orig in reg_variants:
            transactions[i]["store_region"] = rng.choice(reg_variants[orig])
            issues["inconsistent_region_text"] += 1

    pay_variants = {
        "UPI": ["upi", " UPI ", "Upi"],
        "Card": ["card", "Credit Card", " CARD "],
        "Cash": ["cash", " CASH ", "Cash "],
        "Wallet": ["wallet", " WALLET ", "E-Wallet"],
    }
    for i in take_t(140):
        orig = transactions[i]["payment_method"]
        if orig in pay_variants:
            transactions[i]["payment_method"] = rng.choice(pay_variants[orig])
            issues["inconsistent_payment_text"] += 1

    for i in take_t(80):
        dt = datetime.strptime(transactions[i]["transaction_date"], "%Y-%m-%d %H:%M:%S")
        transactions[i]["transaction_date"] = dt.strftime("%d/%m/%Y %H:%M")
        issues["inconsistent_transaction_date_format"] += 1

    dup_txns = rng.sample(transactions, 60)
    for row in dup_txns[:40]:
        transactions.append(dict(row))
        issues["exact_duplicate_transactions"] += 1
    for row in dup_txns[40:]:
        near = dict(row)
        near["payment_method"] = f" {near['payment_method']} "
        transactions.append(near)
        issues["near_duplicate_transactions"] += 1

    # --- Inject defects into transaction_items.csv ---
    i_idx = list(range(len(items)))
    rng.shuffle(i_idx)
    icursor = 0

    def take_i(n: int) -> list[int]:
        nonlocal icursor
        s = i_idx[icursor:icursor + n]
        icursor += n
        return s

    for i in take_i(220):
        items[i]["unit_price"] = ""
        issues["missing_item_unit_price"] += 1

    for i in take_i(45):
        items[i]["quantity"] = rng.choice(["0", "-1", "-2"])
        issues["invalid_item_quantity"] += 1

    for i in take_i(30):
        items[i]["unit_price"] = f"-{items[i]['unit_price']}"
        issues["invalid_negative_item_price"] += 1

    for i in take_i(20):
        items[i]["product_id"] = "SKU-999"
        issues["invalid_unknown_product_id"] += 1

    for row in rng.sample(items, 90):
        items.append(dict(row))
        issues["duplicate_transaction_items"] += 1

    rng.shuffle(transactions)
    rng.shuffle(items)
    return transactions, items, issues


def write_csv(path: Path, rows: list[dict]) -> None:
    """Write rows to a UTF-8 CSV file."""
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    rng = random.Random(SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    customers, cust_issues = generate_customers(rng)
    products = generate_products()
    transactions, items, txn_issues = generate_transactions_and_items(rng, customers, products)

    write_csv(OUTPUT_DIR / "customers.csv", customers)
    write_csv(OUTPUT_DIR / "products.csv", products)
    write_csv(OUTPUT_DIR / "transactions.csv", transactions)
    write_csv(OUTPUT_DIR / "transaction_items.csv", items)

    print("Generated retail files in data/raw/:")
    print(f"  customers.csv: {len(customers)} rows")
    print(f"  products.csv: {len(products)} rows")
    print(f"  transactions.csv: {len(transactions)} rows")
    print(f"  transaction_items.csv: {len(items)} rows")
    print("\nInjected data-quality issues:")
    for k, v in {**cust_issues, **txn_issues}.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
