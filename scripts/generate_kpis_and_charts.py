"""Retail KPI Computation and Visualization Script for Market Basket Analysis.

Reads cleaned CSVs (data/clean/) and Apriori outputs (data/outputs/), saves
KPIs to reports/kpis.json, and generates 4 labeled PNG charts into reports/:
    1. chart1_monthly_trend.png
    2. chart2_by_region.png
    3. chart3_by_category.png
    4. chart4_top_association_rules.png
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

CLEAN_DIR = Path("data/clean")
OUTPUT_DIR = Path("data/outputs")
REPORTS_DIR = Path("reports")

# ASSUMPTION 1: KPIs cover all 4,000 cleaned transactions in data/clean/transactions.csv.
# ASSUMPTION 2: Category gross revenue and gross profit are computed pre-discount from
# line_total and product unit_cost, while overall net revenue reflects transaction discount_pct.
# ASSUMPTION 3: Apriori association rules use MIN_SUPPORT=0.02, MIN_CONFIDENCE=0.30, MIN_LIFT=1.20.
# ASSUMPTION 4: Transactions with missing store_region are grouped under 'Unknown' instead of dropped.


def compute_kpis(
    txns: pd.DataFrame,
    items: pd.DataFrame,
    products: pd.DataFrame,
    itemsets: pd.DataFrame,
    rules: pd.DataFrame,
) -> dict:
    """Compute retail & Market Basket Analysis KPIs."""
    merged_items = items.merge(products[["product_id", "category", "unit_cost"]], on="product_id", how="left")
    merged_items["line_cost"] = (merged_items["quantity"] * merged_items["unit_cost"]).round(2)
    merged_items["gross_profit"] = (merged_items["line_total"] - merged_items["line_cost"]).round(2)

    total_baskets = int(len(txns))
    total_units = int(items["quantity"].sum())
    total_gross_rev = round(float(txns["gross_amount"].sum()), 2)
    total_net_rev = round(float(txns["net_amount"].sum()), 2)
    total_cost = round(float(merged_items["line_cost"].sum()), 2)
    total_gross_profit = round(total_gross_rev - total_cost, 2)
    gross_margin_pct = round(100.0 * total_gross_profit / total_gross_rev, 2)

    avg_basket_val = round(float(txns["net_amount"].mean()), 2)
    avg_items_per_basket = round(float(txns["item_count"].mean()), 2)
    avg_unique_skus = round(float(txns["unique_skus"].mean()), 2)
    return_rate_pct = round(100.0 * txns["is_returned"].mean(), 2)
    registered_customers = int(txns.loc[txns["customer_id"] != "CUST-0000", "customer_id"].nunique())

    cat_df = (
        merged_items.groupby("category")
        .agg(
            baskets=("transaction_id", "nunique"),
            units_sold=("quantity", "sum"),
            gross_revenue=("line_total", "sum"),
            gross_profit=("gross_profit", "sum"),
        )
        .reset_index()
    )
    cat_df["gross_revenue"] = cat_df["gross_revenue"].round(2)
    cat_df["gross_profit"] = cat_df["gross_profit"].round(2)
    cat_df["gross_margin_pct"] = (100.0 * cat_df["gross_profit"] / cat_df["gross_revenue"]).round(2)

    reg_df = (
        txns.groupby("store_region")
        .agg(
            baskets=("transaction_id", "count"),
            net_revenue=("net_amount", "sum"),
            avg_basket_value=("net_amount", "mean"),
        )
        .reset_index()
    )
    reg_df["net_revenue"] = reg_df["net_revenue"].round(2)
    reg_df["avg_basket_value"] = reg_df["avg_basket_value"].round(2)

    top_cat = cat_df.sort_values("gross_revenue", ascending=False).iloc[0]["category"]
    top_reg = reg_df.sort_values("net_revenue", ascending=False).iloc[0]["store_region"]

    top_lift_row = rules.sort_values(["lift", "confidence"], ascending=False).iloc[0]
    top_sup_row = rules.sort_values(["support", "confidence"], ascending=False).iloc[0]

    return {
        "summary_kpis": {
            "total_baskets": total_baskets,
            "total_line_items": int(len(items)),
            "total_units_sold": total_units,
            "unique_registered_customers": registered_customers,
            "total_gross_revenue": total_gross_rev,
            "total_net_revenue": total_net_rev,
            "total_gross_profit": total_gross_profit,
            "gross_margin_pct": gross_margin_pct,
            "avg_basket_value": avg_basket_val,
            "avg_items_per_basket": avg_items_per_basket,
            "avg_unique_skus_per_basket": avg_unique_skus,
            "return_rate_pct": return_rate_pct,
            "top_revenue_category": str(top_cat),
            "top_revenue_region": str(top_reg),
            "frequent_itemsets_count": int(len(itemsets)),
            "association_rules_count": int(len(rules)),
            "top_rule_by_lift": f"{top_lift_row['antecedents']} -> {top_lift_row['consequents']} (lift={top_lift_row['lift']}, conf={top_lift_row['confidence']})",
            "top_rule_by_support": f"{top_sup_row['antecedents']} -> {top_sup_row['consequents']} (sup={top_sup_row['support']}, lift={top_sup_row['lift']})",
        },
        "by_category": cat_df.to_dict(orient="records"),
        "by_region": reg_df.to_dict(orient="records"),
        "assumptions": [
            "All 4,000 cleaned transactions are included in retail and Market Basket KPIs.",
            "Category gross revenue/profit are pre-discount line totals; total net revenue applies transaction discount_pct.",
            "Apriori mining uses min_support=0.02, min_confidence=0.30, and min_lift=1.20.",
            "Missing store_region values are preserved under 'Unknown' rather than dropped.",
        ],
    }


def plot_monthly_trend(txns: pd.DataFrame, out_path: Path) -> None:
    """Chart 1: Monthly net revenue and basket count trend across 2025."""
    monthly = (
        txns.assign(month=txns["transaction_date"].dt.to_period("M").astype(str))
        .groupby("month")
        .agg(net_revenue=("net_amount", "sum"), baskets=("transaction_id", "count"))
        .reset_index()
    )

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(monthly["month"], monthly["net_revenue"], marker="o", linewidth=2.2, color="#1f77b4")
    mean_rev = monthly["net_revenue"].mean()
    ax.axhline(mean_rev, color="#d62728", linestyle="--", linewidth=1.2, label=f"Monthly Avg (${mean_rev:,.0f})")

    for x, y in zip(monthly["month"], monthly["net_revenue"]):
        ax.annotate(f"${y:,.0f}", (x, y), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8)

    ax.set_title("Monthly Retail Net Revenue Trend (2025)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Month", fontsize=11)
    ax.set_ylabel("Net Revenue ($)", fontsize=11)
    ax.set_ylim(0, monthly["net_revenue"].max() * 1.18)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend()
    plt.xticks(rotation=35, ha="right")
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_by_region(txns: pd.DataFrame, out_path: Path) -> None:
    """Chart 2: Net revenue and basket count by store region."""
    reg = (
        txns.groupby("store_region")
        .agg(net_revenue=("net_amount", "sum"), baskets=("transaction_id", "count"))
        .sort_values("net_revenue", ascending=False)
        .reset_index()
    )

    fig, ax = plt.subplots(figsize=(8.8, 5))
    bars = ax.bar(reg["store_region"], reg["net_revenue"], color="#2ca02c", alpha=0.88)
    for bar, b_cnt in zip(bars, reg["baskets"]):
        h = bar.get_height()
        ax.annotate(
            f"${h:,.0f}\n({int(b_cnt)} baskets)",
            (bar.get_x() + bar.get_width() / 2, h),
            textcoords="offset points",
            xytext=(0, 5),
            ha="center",
            fontsize=8.5,
        )

    ax.set_title("Net Revenue & Basket Count by Store Region", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Store Region", fontsize=11)
    ax.set_ylabel("Net Revenue ($)", fontsize=11)
    ax.set_ylim(0, reg["net_revenue"].max() * 1.18)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_by_category(items: pd.DataFrame, products: pd.DataFrame, out_path: Path) -> None:
    """Chart 3: Gross revenue and gross margin % by product category."""
    merged = items.merge(products[["product_id", "category", "unit_cost"]], on="product_id", how="left")
    merged["profit"] = merged["line_total"] - merged["quantity"] * merged["unit_cost"]
    cat = (
        merged.groupby("category")
        .agg(gross_revenue=("line_total", "sum"), profit=("profit", "sum"))
        .sort_values("gross_revenue", ascending=True)
        .reset_index()
    )
    cat["margin_pct"] = 100.0 * cat["profit"] / cat["gross_revenue"]

    fig, ax = plt.subplots(figsize=(9.5, 5))
    bars = ax.barh(cat["category"], cat["gross_revenue"], color="#4c78a8")
    for bar, m_pct in zip(bars, cat["margin_pct"]):
        w = bar.get_width()
        ax.annotate(
            f"${w:,.0f}  (Margin: {m_pct:.1f}%)",
            (w, bar.get_y() + bar.get_height() / 2),
            textcoords="offset points",
            xytext=(6, 0),
            va="center",
            fontsize=9,
        )

    ax.set_title("Gross Revenue & Margin (%) by Product Category", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Gross Revenue ($)", fontsize=11)
    ax.set_ylabel("Product Category", fontsize=11)
    ax.set_xlim(0, cat["gross_revenue"].max() * 1.32)
    ax.grid(axis="x", linestyle=":", alpha=0.6)
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_top_association_rules(rules: pd.DataFrame, out_path: Path) -> None:
    """Chart 4: Top 10 Apriori association rules ranked by Lift."""
    top10 = rules.sort_values(["lift", "confidence"], ascending=False).head(10).iloc[::-1]
    labels = [f"{r['antecedents']}  ->  {r['consequents']}" for _, r in top10.iterrows()]

    fig, ax = plt.subplots(figsize=(12, 5.8))
    bars = ax.barh(labels, top10["lift"], color="#e67e22")
    for bar, (_, row) in zip(bars, top10.iterrows()):
        w = bar.get_width()
        ax.annotate(
            f"Lift {w:.2f} | Conf {row['confidence']*100:.1f}% | Sup {row['support']*100:.1f}%",
            (w, bar.get_y() + bar.get_height() / 2),
            textcoords="offset points",
            xytext=(6, 0),
            va="center",
            fontsize=8.2,
        )

    ax.axvline(1.0, color="#555555", linestyle="--", linewidth=1.0, label="Independence Baseline (Lift = 1.0)")
    ax.set_title("Top 10 Apriori Association Rules by Lift", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Lift", fontsize=11)
    ax.set_ylabel("Rule (Antecedent -> Consequent)", fontsize=11)
    ax.set_xlim(0, top10["lift"].max() * 1.65)
    ax.grid(axis="x", linestyle=":", alpha=0.6)
    ax.legend(loc="lower right", framealpha=0.95)
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    txns = pd.read_csv(CLEAN_DIR / "transactions.csv", parse_dates=["transaction_date"])
    items = pd.read_csv(CLEAN_DIR / "transaction_items.csv")
    products = pd.read_csv(CLEAN_DIR / "products.csv")
    itemsets = pd.read_csv(OUTPUT_DIR / "frequent_itemsets.csv")
    rules = pd.read_csv(OUTPUT_DIR / "association_rules.csv")

    kpis = compute_kpis(txns, items, products, itemsets, rules)
    (REPORTS_DIR / "kpis.json").write_text(json.dumps(kpis, indent=2), encoding="utf-8")

    plot_monthly_trend(txns, REPORTS_DIR / "chart1_monthly_trend.png")
    plot_by_region(txns, REPORTS_DIR / "chart2_by_region.png")
    plot_by_category(items, products, REPORTS_DIR / "chart3_by_category.png")
    plot_top_association_rules(rules, REPORTS_DIR / "chart4_top_association_rules.png")

    print("Saved retail KPIs and 4 charts to reports/:")
    for k, v in kpis["summary_kpis"].items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
