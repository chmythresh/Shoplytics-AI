import json
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"

FIGURES.mkdir(parents=True, exist_ok=True)


def save_chart(filename):
    plt.tight_layout()
    plt.savefig(FIGURES / filename, dpi=150, bbox_inches="tight")
    plt.close()


def main():
    print("=" * 70)
    print("SHOPLYTICS AI - EXPLORATORY DATA ANALYSIS")
    print("=" * 70)

    orders = pd.read_csv(
        DATA / "order_analytics.csv",
        low_memory=False
    )

    items = pd.read_csv(
        DATA / "order_items_enriched.csv",
        low_memory=False
    )

    # Convert dates after loading CSV files.
    orders["order_purchase_timestamp"] = pd.to_datetime(
        orders["order_purchase_timestamp"], errors="coerce"
    )

    orders["order_delivered_customer_date"] = pd.to_datetime(
        orders["order_delivered_customer_date"], errors="coerce"
    )

    orders["order_estimated_delivery_date"] = pd.to_datetime(
        orders["order_estimated_delivery_date"], errors="coerce"
    )

    # Main commercial analysis population.
    delivered = orders[
        orders["order_status"].eq("delivered")
    ].copy()

    delivered_items = items[
        items["order_id"].isin(delivered["order_id"])
    ].copy()

    print("\n1. DATASET OVERVIEW")
    print(f"Total orders: {len(orders):,}")
    print(f"Delivered orders: {len(delivered):,}")
    print(f"All item rows: {len(items):,}")
    print(f"Delivered item rows: {len(delivered_items):,}")

    # --------------------------------------------------
    # 2. EXECUTIVE KPIs
    # --------------------------------------------------

    delivered_revenue = float(
        delivered["item_revenue"].sum()
    )

    delivered_freight = float(
        delivered["freight_revenue"].sum()
    )

    delivered_gross_value = float(
        delivered["gross_order_value"].sum()
    )

    delivered_order_count = int(len(delivered))

    unique_customers = int(
        delivered["customer_unique_id"].nunique()
    )

    average_order_value = (
        delivered_gross_value / delivered_order_count
        if delivered_order_count else 0
    )

    average_items_per_order = (
        delivered["item_count"].mean()
        if delivered_order_count else 0
    )

    average_review_score = float(
        delivered["average_review_score"].mean()
    )

    kpis = {
        "total_orders_all_statuses": int(len(orders)),
        "delivered_orders": delivered_order_count,
        "delivered_unique_customers": unique_customers,
        "delivered_item_revenue": delivered_revenue,
        "delivered_freight_revenue": delivered_freight,
        "delivered_gross_order_value": delivered_gross_value,
        "delivered_average_order_value": float(average_order_value),
        "average_items_per_delivered_order": float(
            average_items_per_order
        ),
        "average_delivered_order_review_score": average_review_score
    }

    print("\n2. EXECUTIVE KPIs")
    for name, value in kpis.items():
        if isinstance(value, float):
            print(f"{name}: {value:,.2f}")
        else:
            print(f"{name}: {value:,}")

    with open(
        REPORTS / "executive_kpis.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(kpis, file, indent=4)

    # --------------------------------------------------
    # 3. ORDER STATUS ANALYSIS
    # --------------------------------------------------

    status_report = (
        orders.groupby("order_status")
        .agg(order_count=("order_id", "count"))
        .reset_index()
        .sort_values("order_count", ascending=False)
    )

    status_report.to_csv(
        REPORTS / "order_status_analysis.csv",
        index=False
    )

    print("\n3. ORDER STATUS ANALYSIS")
    print(status_report.to_string(index=False))

    plt.figure(figsize=(10, 5))
    plt.bar(
        status_report["order_status"],
        status_report["order_count"]
    )
    plt.title("Orders by Status")
    plt.xlabel("Order Status")
    plt.ylabel("Number of Orders")
    plt.xticks(rotation=35)
    save_chart("order_status.png")

    # --------------------------------------------------
    # 4. MONTHLY SALES ANALYSIS
    # --------------------------------------------------

    monthly_source = delivered.dropna(
        subset=["order_purchase_timestamp"]
    ).copy()

    monthly_source["month"] = (
        monthly_source["order_purchase_timestamp"]
        .dt.to_period("M")
        .astype(str)
    )

    monthly_sales = (
        monthly_source.groupby("month")
        .agg(
            orders=("order_id", "nunique"),
            customers=("customer_unique_id", "nunique"),
            item_revenue=("item_revenue", "sum"),
            freight_revenue=("freight_revenue", "sum"),
            gross_order_value=("gross_order_value", "sum")
        )
        .reset_index()
        .sort_values("month")
    )

    monthly_sales.to_csv(
        REPORTS / "monthly_sales.csv",
        index=False
    )

    print("\n4. MONTHLY SALES")
    print(monthly_sales.to_string(index=False))

    plt.figure(figsize=(12, 5))
    plt.plot(
        monthly_sales["month"],
        monthly_sales["gross_order_value"],
        marker="o"
    )
    plt.title("Monthly Delivered Gross Order Value")
    plt.xlabel("Month")
    plt.ylabel("Gross Order Value (R$)")
    plt.xticks(rotation=60)
    save_chart("monthly_sales.png")

    # --------------------------------------------------
    # 5. PRODUCT CATEGORY ANALYSIS
    # --------------------------------------------------

    category_report = (
        delivered_items.groupby("product_category_name_english")
        .agg(
            items_sold=("order_item_id", "count"),
            orders=("order_id", "nunique"),
            item_revenue=("price", "sum")
        )
        .reset_index()
        .sort_values("item_revenue", ascending=False)
    )

    category_report.to_csv(
        REPORTS / "category_performance.csv",
        index=False
    )

    print("\n5. TOP 10 PRODUCT CATEGORIES")
    print(category_report.head(10).to_string(index=False))

    top_categories = category_report.head(10).sort_values(
        "item_revenue"
    )

    plt.figure(figsize=(11, 7))
    plt.barh(
        top_categories["product_category_name_english"],
        top_categories["item_revenue"]
    )
    plt.title("Top 10 Product Categories by Item Revenue")
    plt.xlabel("Item Revenue (R$)")
    plt.ylabel("Product Category")
    save_chart("top_categories.png")

    # --------------------------------------------------
    # 6. CUSTOMER STATE ANALYSIS
    # --------------------------------------------------

    state_report = (
        delivered.groupby("customer_state")
        .agg(
            orders=("order_id", "nunique"),
            customers=("customer_unique_id", "nunique"),
            gross_order_value=("gross_order_value", "sum")
        )
        .reset_index()
        .sort_values("gross_order_value", ascending=False)
    )

    state_report.to_csv(
        REPORTS / "state_performance.csv",
        index=False
    )

    print("\n6. TOP 10 CUSTOMER STATES")
    print(state_report.head(10).to_string(index=False))

    # --------------------------------------------------
    # 7. REVIEW ANALYSIS
    # --------------------------------------------------

    review_report = (
        delivered.dropna(subset=["average_review_score"])
        .groupby("average_review_score")
        .agg(orders=("order_id", "count"))
        .reset_index()
        .sort_values("average_review_score")
    )

    review_report.to_csv(
        REPORTS / "review_score_distribution.csv",
        index=False
    )

    print("\n7. REVIEW SCORE DISTRIBUTION")
    print(review_report.to_string(index=False))

    plt.figure(figsize=(8, 5))
    plt.bar(
        review_report["average_review_score"].astype(str),
        review_report["orders"]
    )
    plt.title("Delivered Orders by Average Review Score")
    plt.xlabel("Average Review Score")
    plt.ylabel("Number of Orders")
    save_chart("review_scores.png")

    # --------------------------------------------------
    # 8. DELIVERY PERFORMANCE
    # --------------------------------------------------

    delivery_data = delivered.dropna(
        subset=[
            "order_purchase_timestamp",
            "order_delivered_customer_date",
            "order_estimated_delivery_date"
        ]
    ).copy()

    delivery_data["delivery_days"] = (
        delivery_data["order_delivered_customer_date"]
        - delivery_data["order_purchase_timestamp"]
    ).dt.total_seconds() / 86400

    delivery_data["delivery_delay_days"] = (
        delivery_data["order_delivered_customer_date"]
        - delivery_data["order_estimated_delivery_date"]
    ).dt.total_seconds() / 86400

    valid_delivery = delivery_data[
        delivery_data["delivery_days"] >= 0
    ].copy()

    delivery_kpis = {
        "delivered_orders_with_delivery_dates": int(
            len(delivery_data)
        ),
        "valid_nonnegative_delivery_duration_orders": int(
            len(valid_delivery)
        ),
        "average_delivery_days": float(
            valid_delivery["delivery_days"].mean()
        ) if len(valid_delivery) else None,
        "median_delivery_days": float(
            valid_delivery["delivery_days"].median()
        ) if len(valid_delivery) else None,
        "delivered_after_estimated_date": int(
            (delivery_data["delivery_delay_days"] > 0).sum()
        ),
        "delivered_on_or_before_estimated_date": int(
            (delivery_data["delivery_delay_days"] <= 0).sum()
        )
    }

    with open(
        REPORTS / "delivery_performance.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(delivery_kpis, file, indent=4)

    print("\n8. DELIVERY PERFORMANCE")
    for name, value in delivery_kpis.items():
        print(f"{name}: {value}")

    # --------------------------------------------------
    # 9. PAYMENT RECONCILIATION
    # --------------------------------------------------

    payment_difference = (
        delivered["payment_total"]
        - delivered["gross_order_value"]
    )

    payment_report = {
        "delivered_item_revenue": delivered_revenue,
        "delivered_freight_revenue": delivered_freight,
        "delivered_gross_order_value": delivered_gross_value,
        "delivered_payment_total": float(
            delivered["payment_total"].sum()
        ),
        "payment_minus_gross_order_value": float(
            payment_difference.sum()
        ),
        "orders_with_payment_difference_over_0_01": int(
            (payment_difference.abs() > 0.01).sum()
        )
    }

    with open(
        REPORTS / "payment_reconciliation.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(payment_report, file, indent=4)

    print("\n9. PAYMENT RECONCILIATION")
    for name, value in payment_report.items():
        print(f"{name}: {value:,.2f}")

    # --------------------------------------------------
    # 10. COMPLETION
    # --------------------------------------------------

    print("\n" + "=" * 70)
    print("EDA COMPLETED SUCCESSFULLY")
    print("=" * 70)
    print(f"Reports folder: {REPORTS}")
    print(f"Charts folder: {FIGURES}")


if __name__ == "__main__":
    main()
