import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
REPORTS = ROOT / "reports"

REPORTS.mkdir(exist_ok=True, parents=True)

def load(name):
    return pd.read_csv(RAW / name, low_memory=False)

def main():
    print("\nSHOPLYTICS AI - DATA QUALITY AUDIT")
    print("=" * 65)

    customers = load("olist_customers_dataset.csv")
    orders = load("olist_orders_dataset.csv")
    items = load("olist_order_items_dataset.csv")
    payments = load("olist_order_payments_dataset.csv")
    reviews = load("olist_order_reviews_dataset.csv")
    products = load("olist_products_dataset.csv")
    sellers = load("olist_sellers_dataset.csv")
    geo = load("olist_geolocation_dataset.csv")

    audit = {}

    # 1. Primary key checks
    print("\n1. PRIMARY KEY CHECKS")

    key_checks = {
        "customers.customer_id": customers["customer_id"].is_unique,
        "customers.customer_unique_id": customers["customer_unique_id"].is_unique,
        "orders.order_id": orders["order_id"].is_unique,
        "products.product_id": products["product_id"].is_unique,
        "sellers.seller_id": sellers["seller_id"].is_unique,
    }

    audit["primary_key_checks"] = {}

    for name, result in key_checks.items():
        status = "UNIQUE" if result else "NOT UNIQUE"
        print(f"{name}: {status}")
        audit["primary_key_checks"][name] = bool(result)

    # 2. Geolocation investigation
    print("\n2. GEOLOCATION INVESTIGATION")

    exact_duplicates = int(geo.duplicated().sum())
    duplicate_zip_rows = int(
        geo.duplicated(subset=["geolocation_zip_code_prefix"]).sum()
    )
    unique_zip_codes = int(
        geo["geolocation_zip_code_prefix"].nunique()
    )

    audit["geolocation"] = {
        "total_rows": len(geo),
        "exact_duplicate_rows": exact_duplicates,
        "duplicate_zip_rows_beyond_first": duplicate_zip_rows,
        "unique_zip_codes": unique_zip_codes,
        "rows_with_repeated_zip_codes": int(
            geo["geolocation_zip_code_prefix"].duplicated(keep=False).sum()
        )
    }

    print(f"Total rows: {len(geo):,}")
    print(f"Exact duplicate rows: {exact_duplicates:,}")
    print(f"Duplicate ZIP rows beyond first: {duplicate_zip_rows:,}")
    print(f"Unique ZIP codes: {unique_zip_codes:,}")

    # 3. Order status and missing delivery dates
    print("\n3. ORDER STATUS INVESTIGATION")

    date_columns = [
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
    ]

    status_report = orders.groupby("order_status").agg(
        total_orders=("order_id", "count"),
        **{
            f"missing_{column}": (column, lambda x: int(x.isna().sum()))
            for column in date_columns
        }
    )

    print(status_report.to_string())

    audit["order_status"] = {
        str(status): {
            column: int(value)
            for column, value in row.items()
        }
        for status, row in status_report.to_dict(orient="index").items()
    }

    # 4. Foreign key checks
    print("\n4. RELATIONSHIP CHECKS")

    order_ids = set(orders["order_id"])
    customer_ids = set(customers["customer_id"])
    product_ids = set(products["product_id"])
    seller_ids = set(sellers["seller_id"])

    relationship_checks = {
        "orders_without_customer": int(
            (~orders["customer_id"].isin(customer_ids)).sum()
        ),
        "items_without_order": int(
            (~items["order_id"].isin(order_ids)).sum()
        ),
        "items_without_product": int(
            (~items["product_id"].isin(product_ids)).sum()
        ),
        "items_without_seller": int(
            (~items["seller_id"].isin(seller_ids)).sum()
        ),
        "payments_without_order": int(
            (~payments["order_id"].isin(order_ids)).sum()
        ),
        "reviews_without_order": int(
            (~reviews["order_id"].isin(order_ids)).sum()
        ),
    }

    audit["relationship_checks"] = relationship_checks

    for name, count in relationship_checks.items():
        print(f"{name}: {count:,}")

    # 5. Order and review cardinality
    print("\n5. ORDER AND REVIEW CARDINALITY")

    cardinality = {
        "orders_with_multiple_items": int(
            (items.groupby("order_id").size() > 1).sum()
        ),
        "orders_with_multiple_payment_records": int(
            (payments.groupby("order_id").size() > 1).sum()
        ),
        "orders_with_multiple_review_records": int(
            (reviews.groupby("order_id").size() > 1).sum()
        )
    }

    audit["cardinality"] = cardinality

    for name, count in cardinality.items():
        print(f"{name}: {count:,}")

    # Save audit report
    output_path = REPORTS / "data_quality_audit.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(audit, file, indent=4, ensure_ascii=False)

    print("\n" + "=" * 65)
    print("DATA QUALITY AUDIT COMPLETED")
    print(f"Report saved: {output_path}")
    print("=" * 65)


if __name__ == "__main__":
    main()
