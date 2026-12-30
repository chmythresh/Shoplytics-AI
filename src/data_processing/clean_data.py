import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

PROCESSED.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

FILES = [
    "olist_customers_dataset.csv",
    "olist_geolocation_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]

DATETIME_COLUMNS = {
    "olist_orders_dataset.csv": [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "olist_order_items_dataset.csv": [
        "shipping_limit_date",
    ],
    "olist_order_reviews_dataset.csv": [
        "review_creation_date",
        "review_answer_timestamp",
    ],
}

TEXT_COLUMNS = {
    "olist_customers_dataset.csv": [
        "customer_city", "customer_state"
    ],
    "olist_geolocation_dataset.csv": [
        "geolocation_city", "geolocation_state"
    ],
    "olist_products_dataset.csv": [
        "product_category_name"
    ],
    "olist_sellers_dataset.csv": [
        "seller_city", "seller_state"
    ],
    "product_category_name_translation.csv": [
        "product_category_name",
        "product_category_name_english"
    ],
}

def clean_file(filename):
    print(f"\nProcessing: {filename}")

    source = RAW / filename
    destination = PROCESSED / filename

    if not source.exists():
        raise FileNotFoundError(f"Required file missing: {source}")

    df = pd.read_csv(source, low_memory=False)

    original_rows = len(df)
    duplicate_rows_removed = 0
    converted_dates = {}

    # Remove only complete, exact duplicate rows.
    if filename == "olist_geolocation_dataset.csv":
        duplicate_rows_removed = int(df.duplicated().sum())
        df = df.drop_duplicates().copy()

    # Standardize selected text columns.
    for column in TEXT_COLUMNS.get(filename, []):
        df[column] = (
            df[column]
            .astype("string")
            .str.strip()
            .str.lower()
        )

    # Parse dates without inventing missing values.
    for column in DATETIME_COLUMNS.get(filename, []):
        before_missing = int(df[column].isna().sum())

        df[column] = pd.to_datetime(
            df[column],
            errors="coerce"
        )

        after_missing = int(df[column].isna().sum())

        converted_dates[column] = {
            "missing_before": before_missing,
            "missing_after": after_missing,
            "newly_unparseable": max(
                0, after_missing - before_missing
            )
        }

    # Correct spelling of product dimension column names.
    if filename == "olist_products_dataset.csv":
        df = df.rename(columns={
            "product_name_lenght": "product_name_length",
            "product_description_lenght": "product_description_length",
        })

    # Record suspicious numeric values for investigation.
    numeric_warnings = {}

    if filename == "olist_order_items_dataset.csv":
        numeric_warnings["negative_price_rows"] = int(
            (df["price"] < 0).sum()
        )
        numeric_warnings["negative_freight_rows"] = int(
            (df["freight_value"] < 0).sum()
        )

    if filename == "olist_order_payments_dataset.csv":
        numeric_warnings["negative_payment_rows"] = int(
            (df["payment_value"] < 0).sum()
        )

    if filename == "olist_order_reviews_dataset.csv":
        numeric_warnings["review_scores_outside_1_to_5"] = int(
            (~df["review_score"].between(1, 5)).sum()
        )

    # Save processed data. Raw data is never modified.
    df.to_csv(destination, index=False)

    result = {
        "file_name": filename,
        "original_rows": int(original_rows),
        "processed_rows": int(len(df)),
        "columns": int(len(df.columns)),
        "duplicate_rows_removed": duplicate_rows_removed,
        "remaining_missing_cells": int(df.isna().sum().sum()),
        "date_conversions": converted_dates,
        "numeric_warnings": numeric_warnings,
        "output_file": str(destination)
    }

    print(f"Original rows: {original_rows:,}")
    print(f"Processed rows: {len(df):,}")
    print(f"Duplicates removed: {duplicate_rows_removed:,}")
    print(f"Remaining missing cells: {df.isna().sum().sum():,}")
    print(f"Saved: {destination.name}")

    return result


def main():
    print("=" * 70)
    print("SHOPLYTICS AI - DATA CLEANING PIPELINE")
    print("=" * 70)

    results = []

    for filename in FILES:
        results.append(clean_file(filename))

    report_path = REPORTS / "cleaning_report.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    summary = pd.DataFrame([
        {
            "file": item["file_name"],
            "original_rows": item["original_rows"],
            "processed_rows": item["processed_rows"],
            "duplicates_removed": item["duplicate_rows_removed"],
            "missing_cells_retained": item["remaining_missing_cells"]
        }
        for item in results
    ])

    print("\n" + "=" * 70)
    print("CLEANING SUMMARY")
    print("=" * 70)
    print(summary.to_string(index=False))

    print(f"\nCleaning report saved: {report_path}")
    print(f"Processed datasets saved in: {PROCESSED}")
    print("\nCLEANING PIPELINE COMPLETED SUCCESSFULLY")


if __name__ == "__main__":
    main()
