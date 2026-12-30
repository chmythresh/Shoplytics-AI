import json
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
REPORT_DIR = PROJECT_ROOT / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

REQUIRED_FILES = [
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

def inspect_file(filename):
    file_path = RAW_DIR / filename

    if not file_path.exists():
        print(f"\nMISSING: {filename}")
        return None

    print(f"\n{'=' * 70}")
    print(f"INSPECTING: {filename}")
    print("=" * 70)

    df = pd.read_csv(file_path, low_memory=False)

    missing = df.isnull().sum()
    missing_columns = {
        column: int(count)
        for column, count in missing.items()
        if count > 0
    }

    profile = {
        "file_name": filename,
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "duplicate_rows": int(df.duplicated().sum()),
        "memory_usage_mb": round(
            float(df.memory_usage(deep=True).sum()) / (1024 ** 2), 2
        ),
        "missing_cells": int(df.isnull().sum().sum()),
        "missing_columns": missing_columns,
        "column_details": {
            column: {
                "data_type": str(df[column].dtype),
                "missing_values": int(df[column].isnull().sum()),
                "unique_values": int(df[column].nunique())
            }
            for column in df.columns
        },
        "sample_records": df.head(3).fillna("").to_dict(orient="records")
    }

    print(f"Rows: {profile['rows']:,}")
    print(f"Columns: {profile['columns']}")
    print(f"Duplicate rows: {profile['duplicate_rows']:,}")
    print(f"Missing cells: {profile['missing_cells']:,}")
    print(f"Memory usage: {profile['memory_usage_mb']} MB")

    print("\nColumn names and data types:")
    for column, details in profile["column_details"].items():
        print(f"  {column}: {details['data_type']}")

    if missing_columns:
        print("\nColumns containing missing values:")
        for column, count in missing_columns.items():
            print(f"  {column}: {count:,}")

    print("\nFirst 3 records:")
    print(df.head(3).to_string(index=False))

    del df
    return profile


def main():
    print("\nSHOPLYTICS AI - DATASET PROFILING")
    print("=" * 70)

    all_profiles = []

    for filename in REQUIRED_FILES:
        profile = inspect_file(filename)
        if profile is not None:
            all_profiles.append(profile)

    json_path = REPORT_DIR / "dataset_profile.json"
    csv_path = REPORT_DIR / "dataset_summary.csv"

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(all_profiles, file, indent=4, ensure_ascii=False)

    summary = pd.DataFrame([
        {
            "file_name": item["file_name"],
            "rows": item["rows"],
            "columns": item["columns"],
            "duplicate_rows": item["duplicate_rows"],
            "missing_cells": item["missing_cells"],
            "memory_usage_mb": item["memory_usage_mb"]
        }
        for item in all_profiles
    ])

    summary.to_csv(csv_path, index=False)

    print("\n" + "=" * 70)
    print("DATASET PROFILING COMPLETED")
    print("=" * 70)
    print(summary.to_string(index=False))
    print(f"\nJSON report: {json_path}")
    print(f"CSV report:  {csv_path}")
    print(f"\nSuccessfully inspected: {len(all_profiles)}/{len(REQUIRED_FILES)} files")


if __name__ == "__main__":
    main()
