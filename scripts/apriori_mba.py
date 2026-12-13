"""Apriori Algorithm & Association Rule Mining for Market Basket Analysis.

Implements level-wise Apriori frequent itemset generation (k = 1..3) with
downward-closure pruning, then derives association rules (Support, Confidence,
Lift, Leverage, Conviction) and exports:
    - data/outputs/frequent_itemsets.csv
    - data/outputs/association_rules.csv
"""

from collections import defaultdict
from itertools import combinations
from pathlib import Path
import pandas as pd

CLEAN_DIR = Path("data/clean")
OUTPUT_DIR = Path("data/outputs")

# ASSUMPTION: Market Basket Analysis evaluates product presence (binary per basket)
# across all 4,000 cleaned transactions in data/clean/transactions.csv.
MIN_SUPPORT = 0.02      # At least 2% of baskets (80+ transactions)
MAX_ITEMSET_LEN = 3     # Mine 1-, 2-, and 3-itemsets
MIN_CONFIDENCE = 0.30   # At least 30% conditional probability
MIN_LIFT = 1.20         # Positive association stronger than independence


def load_baskets() -> tuple[list[frozenset[str]], int]:
    """Build per-transaction product name sets from cleaned retail CSVs."""
    txns = pd.read_csv(CLEAN_DIR / "transactions.csv", usecols=["transaction_id"])
    items = pd.read_csv(CLEAN_DIR / "transaction_items.csv", usecols=["transaction_id", "product_id"])
    products = pd.read_csv(CLEAN_DIR / "products.csv", usecols=["product_id", "product_name"])

    merged = items.merge(products, on="product_id", how="left")
    grouped = merged.groupby("transaction_id")["product_name"].apply(frozenset)

    baskets = [grouped.get(tid, frozenset()) for tid in txns["transaction_id"]]
    return baskets, len(baskets)


def generate_candidates(prev_frequent: list[frozenset[str]], k: int) -> list[frozenset[str]]:
    """Generate k-item candidates using Apriori join and downward-closure pruning."""
    prev_set = set(prev_frequent)
    candidates: set[frozenset[str]] = set()
    n = len(prev_frequent)
    for i in range(n):
        for j in range(i + 1, n):
            union_set = prev_frequent[i] | prev_frequent[j]
            if len(union_set) == k:
                # Downward-closure check: every (k-1)-subset must be frequent
                if all(frozenset(sub) in prev_set for sub in combinations(union_set, k - 1)):
                    candidates.add(union_set)
    return sorted(candidates, key=lambda s: tuple(sorted(s)))


def run_apriori(
    baskets: list[frozenset[str]],
    n_baskets: int,
    min_support: float,
    max_len: int,
) -> dict[frozenset[str], dict]:
    """Mine all frequent itemsets up to max_len meeting min_support."""
    min_count = min_support * n_baskets
    item_counts: dict[frozenset[str], int] = defaultdict(int)
    for basket in baskets:
        for item in basket:
            item_counts[frozenset([item])] += 1

    frequent: dict[frozenset[str], dict] = {}
    current_frequent = []
    for itemset, count in sorted(item_counts.items(), key=lambda x: (-x[1], tuple(x[0]))):
        if count >= min_count:
            frequent[itemset] = {
                "length": 1,
                "support_count": count,
                "support": count / n_baskets,
            }
            current_frequent.append(itemset)

    for k in range(2, max_len + 1):
        candidates = generate_candidates(current_frequent, k)
        if not candidates:
            break
        cand_counts: dict[frozenset[str], int] = defaultdict(int)
        for basket in baskets:
            if len(basket) < k:
                continue
            for cand in candidates:
                if cand.issubset(basket):
                    cand_counts[cand] += 1

        next_frequent = []
        for cand in candidates:
            count = cand_counts[cand]
            if count >= min_count:
                frequent[cand] = {
                    "length": k,
                    "support_count": count,
                    "support": count / n_baskets,
                }
                next_frequent.append(cand)
        current_frequent = next_frequent
        if not current_frequent:
            break

    return frequent


def generate_rules(
    frequent: dict[frozenset[str], dict],
    min_confidence: float,
    min_lift: float,
) -> pd.DataFrame:
    """Derive association rules (Support, Confidence, Lift) from frequent itemsets."""
    rules = []
    for itemset, meta in frequent.items():
        k = meta["length"]
        if k < 2:
            continue
        sup_xy = meta["support"]
        sup_count = meta["support_count"]

        for r in range(1, k):
            for ant_tuple in combinations(sorted(itemset), r):
                ant = frozenset(ant_tuple)
                cons = itemset - ant
                sup_x = frequent[ant]["support"]
                sup_y = frequent[cons]["support"]
                confidence = sup_xy / sup_x
                lift = confidence / sup_y
                leverage = sup_xy - (sup_x * sup_y)
                conviction = (1.0 - sup_y) / (1.0 - confidence) if confidence < 1.0 else float("inf")

                if confidence >= min_confidence and lift >= min_lift:
                    rules.append({
                        "antecedents": ", ".join(sorted(ant)),
                        "consequents": ", ".join(sorted(cons)),
                        "antecedent_len": len(ant),
                        "consequent_len": len(cons),
                        "support_count": sup_count,
                        "antecedent_support": round(sup_x, 4),
                        "consequent_support": round(sup_y, 4),
                        "support": round(sup_xy, 4),
                        "confidence": round(confidence, 4),
                        "lift": round(lift, 4),
                        "leverage": round(leverage, 4),
                        "conviction": round(conviction, 4),
                    })

    rules_df = pd.DataFrame(rules)
    if not rules_df.empty:
        rules_df = rules_df.sort_values(["lift", "confidence", "support"], ascending=False).reset_index(drop=True)
    return rules_df


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    baskets, n_baskets = load_baskets()
    frequent = run_apriori(baskets, n_baskets, MIN_SUPPORT, MAX_ITEMSET_LEN)

    itemset_rows = [
        {
            "itemset": ", ".join(sorted(iset)),
            "length": meta["length"],
            "support_count": meta["support_count"],
            "support": round(meta["support"], 4),
        }
        for iset, meta in frequent.items()
    ]
    itemsets_df = pd.DataFrame(itemset_rows).sort_values(
        ["length", "support", "itemset"], ascending=[True, False, True]
    ).reset_index(drop=True)

    rules_df = generate_rules(frequent, MIN_CONFIDENCE, MIN_LIFT)

    itemsets_df.to_csv(OUTPUT_DIR / "frequent_itemsets.csv", index=False)
    rules_df.to_csv(OUTPUT_DIR / "association_rules.csv", index=False)

    print(f"Evaluated {n_baskets} baskets (min_support={MIN_SUPPORT}, min_confidence={MIN_CONFIDENCE}, min_lift={MIN_LIFT}):")
    print(f"  frequent_itemsets.csv: {len(itemsets_df)} itemsets (by length: {itemsets_df['length'].value_counts().to_dict()})")
    print(f"  association_rules.csv: {len(rules_df)} rules")
    if not rules_df.empty:
        print("\nTop 10 Association Rules by Lift:")
        print(rules_df.head(10)[["antecedents", "consequents", "support", "confidence", "lift"]].to_string(index=False))


if __name__ == "__main__":
    main()
