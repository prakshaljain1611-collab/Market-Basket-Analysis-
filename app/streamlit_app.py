"""Interactive Streamlit Dashboard for Retail Market Basket Analysis.

Reads cleaned retail data (data/clean/) and Apriori rules (data/outputs/),
provides sidebar filters, displays 4 dynamically updated KPI tiles, 3 charts,
and an interactive product cross-sell recommender, with data-source captions.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Market Basket Analysis Dashboard",
    page_icon="🛒",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
OUTPUT_DIR = BASE_DIR / "data" / "outputs"


@st.cache_data
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load cleaned retail tables and precomputed Apriori association rules."""
    txns = pd.read_csv(CLEAN_DIR / "transactions.csv", parse_dates=["transaction_date"])
    items = pd.read_csv(CLEAN_DIR / "transaction_items.csv")
    products = pd.read_csv(CLEAN_DIR / "products.csv")
    customers = pd.read_csv(CLEAN_DIR / "customers.csv")
    rules = pd.read_csv(OUTPUT_DIR / "association_rules.csv")
    return txns, items, products, customers, rules


def main() -> None:
    st.title("Retail Market Basket Analysis Dashboard")
    st.caption(
        "Data Sources: `data/clean/transactions.csv`, `data/clean/transaction_items.csv`, "
        "`data/clean/products.csv`, `data/clean/customers.csv`, and `data/outputs/association_rules.csv`."
    )

    required = [
        CLEAN_DIR / "transactions.csv",
        CLEAN_DIR / "transaction_items.csv",
        CLEAN_DIR / "products.csv",
        CLEAN_DIR / "customers.csv",
        OUTPUT_DIR / "association_rules.csv",
    ]
    if any(not p.exists() for p in required):
        st.error("Required cleaned CSVs or association_rules.csv are missing. Run clean_data.py and apriori_mba.py first.")
        st.stop()

    txns, items, products, customers, rules = load_data()

    # Merge customer segment onto transactions (Guest for CUST-0000)
    cust_seg = customers[["customer_id", "segment"]]
    txns_enriched = txns.merge(cust_seg, on="customer_id", how="left")
    txns_enriched["segment"] = txns_enriched["segment"].fillna("Guest")

    items_enriched = items.merge(
        products[["product_id", "product_name", "category", "unit_cost"]],
        on="product_id",
        how="left",
    )

    # ------------------------------------------------------------------
    # Sidebar Filters
    # ------------------------------------------------------------------
    st.sidebar.header("Filter Baskets")

    min_date = txns_enriched["transaction_date"].min().date()
    max_date = txns_enriched["transaction_date"].max().date()
    date_range = st.sidebar.date_input(
        "Transaction Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date = end_date = date_range[0] if isinstance(date_range, (tuple, list)) else date_range

    regions = sorted(txns_enriched["store_region"].dropna().unique())
    selected_regions = st.sidebar.multiselect("Store Region", regions, default=regions)

    categories = sorted(products["category"].dropna().unique())
    selected_categories = st.sidebar.multiselect("Product Category", categories, default=categories)

    segments = sorted(txns_enriched["segment"].dropna().unique())
    selected_segments = st.sidebar.multiselect("Customer Segment", segments, default=segments)

    payments = sorted(txns_enriched["payment_method"].dropna().unique())
    selected_payments = st.sidebar.multiselect("Payment Method", payments, default=payments)

    # Filter baskets matching selected categories
    cat_txn_ids = set(
        items_enriched.loc[items_enriched["category"].isin(selected_categories), "transaction_id"]
    )

    mask = (
        (txns_enriched["transaction_date"].dt.date >= start_date)
        & (txns_enriched["transaction_date"].dt.date <= end_date)
        & (txns_enriched["store_region"].isin(selected_regions))
        & (txns_enriched["segment"].isin(selected_segments))
        & (txns_enriched["payment_method"].isin(selected_payments))
        & (txns_enriched["transaction_id"].isin(cat_txn_ids))
    )
    filtered_txns = txns_enriched.loc[mask].copy()

    if filtered_txns.empty:
        st.warning("No baskets match the selected filters. Adjust your sidebar selections.")
        st.stop()

    filtered_items = items_enriched[
        items_enriched["transaction_id"].isin(filtered_txns["transaction_id"])
        & items_enriched["category"].isin(selected_categories)
    ].copy()

    # ------------------------------------------------------------------
    # 4 Dynamic KPI Tiles
    # ------------------------------------------------------------------
    total_baskets = len(filtered_txns)
    total_net_rev = filtered_txns["net_amount"].sum()
    avg_basket_val = filtered_txns["net_amount"].mean()
    avg_items = filtered_txns["item_count"].mean()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Net Revenue", f"${total_net_rev:,.2f}")
    col2.metric("Total Baskets", f"{total_baskets:,}", f"{100.0 * total_baskets / len(txns_enriched):.1f}% of dataset")
    col3.metric("Avg Basket Value", f"${avg_basket_val:,.2f}")
    col4.metric("Avg Items / Basket", f"{avg_items:.2f}")

    st.divider()

    # ------------------------------------------------------------------
    # 3 Dynamic Charts
    # ------------------------------------------------------------------
    left_col, right_col = st.columns(2)

    with left_col:
        st.subheader("1. Monthly Net Revenue Trend")
        monthly = (
            filtered_txns.assign(month=filtered_txns["transaction_date"].dt.to_period("M").astype(str))
            .groupby("month")["net_amount"]
            .sum()
            .reset_index()
        )
        fig1, ax1 = plt.subplots(figsize=(6.5, 4))
        ax1.plot(monthly["month"], monthly["net_amount"], marker="o", linewidth=2, color="#1f77b4")
        ax1.set_title("Monthly Net Revenue ($)")
        ax1.set_xlabel("Month")
        ax1.set_ylabel("Net Revenue ($)")
        ax1.grid(True, linestyle=":", alpha=0.6)
        plt.setp(ax1.get_xticklabels(), rotation=35, ha="right", fontsize=8)
        plt.tight_layout()
        st.pyplot(fig1)
        plt.close(fig1)

    with right_col:
        st.subheader("2. Gross Revenue by Product Category")
        cat_df = (
            filtered_items.groupby("category")["line_total"]
            .sum()
            .sort_values(ascending=True)
            .reset_index()
        )
        fig2, ax2 = plt.subplots(figsize=(6.5, 4))
        ax2.barh(cat_df["category"], cat_df["line_total"], color="#4c78a8")
        ax2.set_title("Gross Revenue by Selected Categories")
        ax2.set_xlabel("Gross Revenue ($)")
        ax2.set_ylabel("Category")
        ax2.grid(axis="x", linestyle=":", alpha=0.6)
        plt.tight_layout()
        st.pyplot(fig2)
        plt.close(fig2)

    st.subheader("3. Top Apriori Association Rules by Lift")
    selected_product_names = set(
        products.loc[products["category"].isin(selected_categories), "product_name"]
    )
    filtered_rules = rules[
        rules["antecedents"].apply(
            lambda s: any(item.strip() in selected_product_names for item in str(s).split(","))
        )
    ].copy()

    if not filtered_rules.empty:
        top_rules = filtered_rules.sort_values(["lift", "confidence"], ascending=False).head(10).iloc[::-1]
        rule_labels = [f"{r['antecedents']} -> {r['consequents']}" for _, r in top_rules.iterrows()]
        fig3, ax3 = plt.subplots(figsize=(10.5, 4.4))
        bars = ax3.barh(rule_labels, top_rules["lift"], color="#e67e22")
        for bar, (_, row) in zip(bars, top_rules.iterrows()):
            w = bar.get_width()
            ax3.annotate(
                f"Lift {w:.2f} | Conf {row['confidence']*100:.1f}% | Sup {row['support']*100:.1f}%",
                (w, bar.get_y() + bar.get_height() / 2),
                textcoords="offset points",
                xytext=(5, 0),
                va="center",
                fontsize=8.2,
            )
        ax3.axvline(1.0, color="#555555", linestyle="--", linewidth=1)
        ax3.set_title("Top Association Rules (Filtered by Selected Categories)")
        ax3.set_xlabel("Lift")
        ax3.set_ylabel("Rule")
        ax3.set_xlim(0, top_rules["lift"].max() * 1.55)
        ax3.grid(axis="x", linestyle=":", alpha=0.6)
        plt.tight_layout()
        st.pyplot(fig3)
        plt.close(fig3)
    else:
        st.info("No association rules match the currently selected product categories.")

    st.divider()

    # Interactive Cross-Sell Recommender
    st.subheader("Product Cross-Sell Recommender")
    all_prods = sorted(products["product_name"].unique())
    chosen_item = st.selectbox("Select an anchor product to view recommended companion items:", all_prods)
    recs = rules[
        rules["antecedents"].apply(lambda s: chosen_item in [x.strip() for x in str(s).split(",")])
    ][["antecedents", "consequents", "support", "confidence", "lift"]].head(5)
    if not recs.empty:
        st.dataframe(recs, width="stretch", hide_index=True)
    else:
        st.info(f"No Apriori rules above thresholds found with '{chosen_item}' as antecedent.")

    st.caption(
        f"Showing {total_baskets:,} of {len(txns_enriched):,} baskets | "
        "Sources: `data/clean/transactions.csv`, `data/clean/transaction_items.csv`, `data/outputs/association_rules.csv`"
    )


if __name__ == "__main__":
    main()
