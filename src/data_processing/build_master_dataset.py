from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

REPORTS.mkdir(parents=True, exist_ok=True)


def load(filename):
    return pd.read_csv(DATA / filename, low_memory=False)


def main():
    print("=" * 70)
    print("SHOPLYTICS AI - MASTER ANALYTICS DATASET BUILDER")
    print("=" * 70)

    # 1. Load processed datasets
    orders = load("olist_orders_dataset.csv")
    customers = load("olist_customers_dataset.csv")
    items = load("olist_order_items_dataset.csv")
    payments = load("olist_order_payments_dataset.csv")
    reviews = load("olist_order_reviews_dataset.csv")
    products = load("olist_products_dataset.csv")
    sellers = load("olist_sellers_dataset.csv")
    translations = load("product_category_name_translation.csv")

    print("\nAll datasets loaded successfully.")

    # 2. Enrich order items with product information
    item_details = items.merge(
        products,
        on="product_id",
        how="left",
        validate="many_to_one"
    )

    # Add English product category names
    item_details = item_details.merge(
        translations,
        on="product_category_name",
        how="left",
        validate="many_to_one"
    )

    # Add seller information
    item_details = item_details.merge(
        sellers,
        on="seller_id",
        how="left",
        validate="many_to_one"
    )

    # Keep missing categories identifiable in analysis
    item_details["product_category_name_english"] = (
        item_details["product_category_name_english"]
        .fillna("unknown")
    )

    # Save item-level enriched dataset
    item_output = DATA / "order_items_enriched.csv"
    item_details.to_csv(item_output, index=False)

    print("\n1. ITEM-LEVEL DATASET")
    print(f"Rows: {len(item_details):,}")
    print(f"Saved: {item_output.name}")

    # 3. Aggregate item information to order level
    item_summary = item_details.groupby("order_id").agg(
        item_count=("order_item_id", "count"),
        unique_products=("product_id", "nunique"),
        unique_sellers=("seller_id", "nunique"),
        item_revenue=("price", "sum"),
        freight_revenue=("freight_value", "sum"),
        category_count=("product_category_name_english", "nunique")
    ).reset_index()

    item_summary["gross_order_value"] = (
        item_summary["item_revenue"]
        + item_summary["freight_revenue"]
    )

    # 4. Aggregate payments separately
    payment_summary = payments.groupby("order_id").agg(
        payment_total=("payment_value", "sum"),
        payment_record_count=("payment_sequential", "count"),
        payment_type_count=("payment_type", "nunique")
    ).reset_index()

    # 5. Aggregate reviews separately
    review_summary = reviews.groupby("order_id").agg(
        review_count=("review_id", "count"),
        average_review_score=("review_score", "mean")
    ).reset_index()

    # 6. Attach customer information to orders
    order_data = orders.merge(
        customers,
        on="customer_id",
        how="left",
        validate="many_to_one"
    )

    # 7. Join the already-aggregated summaries
    master = order_data.merge(
        item_summary,
        on="order_id",
        how="left",
        validate="one_to_one"
    )

    master = master.merge(
        payment_summary,
        on="order_id",
        how="left",
        validate="one_to_one"
    )

    master = master.merge(
        review_summary,
        on="order_id",
        how="left",
        validate="one_to_one"
    )

    # 8. Validation
    print("\n2. MASTER DATASET VALIDATION")

    assert len(master) == len(orders), (
        "ERROR: Master dataset row count differs from orders!"
    )

    assert master["order_id"].is_unique, (
        "ERROR: Duplicate order IDs detected!"
    )

    print(f"Original orders: {len(orders):,}")
    print(f"Master dataset rows: {len(master):,}")
    print(f"Unique order IDs: {master['order_id'].nunique():,}")

    # 9. Save master dataset
    master_output = DATA / "order_analytics.csv"
    master.to_csv(master_output, index=False)

    print("\n3. REVENUE SUMMARY")

    print(
        f"Item revenue: "
        f"{master['item_revenue'].sum():,.2f}"
    )
    print(
        f"Freight revenue: "
        f"{master['freight_revenue'].sum():,.2f}"
    )
    print(
        f"Gross order value: "
        f"{master['gross_order_value'].sum():,.2f}"
    )
    print(
        f"Payment total: "
        f"{master['payment_total'].sum():,.2f}"
    )

    # 10. Create a validation report
    report = {
        "source_orders": int(len(orders)),
        "master_rows": int(len(master)),
        "unique_order_ids": int(master["order_id"].nunique()),
        "item_level_rows": int(len(item_details)),
        "orders_without_items": int(master["item_count"].isna().sum()),
        "orders_without_payment_records": int(
            master["payment_record_count"].isna().sum()
        ),
        "orders_without_review_records": int(
            master["review_count"].isna().sum()
        ),
        "item_revenue": float(master["item_revenue"].sum()),
        "freight_revenue": float(master["freight_revenue"].sum()),
        "gross_order_value": float(
            master["gross_order_value"].sum()
        ),
        "payment_total": float(master["payment_total"].sum()),
        "master_order_id_unique": bool(master["order_id"].is_unique)
    }

    report_output = REPORTS / "master_dataset_validation.json"

    import json
    with open(report_output, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n" + "=" * 70)
    print("MASTER DATASET CREATED SUCCESSFULLY")
    print("=" * 70)
    print(f"Order analytics: {master_output}")
    print(f"Enriched items: {item_output}")
    print(f"Validation report: {report_output}")


if __name__ == "__main__":
    main()
