import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

DATA_FILE = ROOT / "data" / "processed" / "repeat_purchase_90d_dataset.csv"
OUTPUT_DIR = ROOT / "data" / "processed"
REPORT_DIR = ROOT / "reports"

print("=" * 70)
print("SHOPLYTICS AI - CHRONOLOGICAL MODEL DATA PREPARATION")
print("=" * 70)

# 1. LOAD DATASET
df = pd.read_csv(DATA_FILE)
df["snapshot_timestamp"] = pd.to_datetime(df["snapshot_timestamp"])

df = df.sort_values(
    ["snapshot_timestamp", "customer_unique_id"]
).reset_index(drop=True)

TARGET = "repeat_within_90d"

FEATURES = [
    "customer_state",
    "first_order_purchase_hour",
    "first_order_purchase_day_of_week",
    "first_order_purchase_month",
    "first_order_is_weekend",
    "first_order_item_count",
    "first_order_unique_products",
    "first_order_unique_sellers",
    "first_order_category_count",
    "first_order_item_revenue",
    "first_order_freight_revenue",
    "first_order_gross_order_value",
    "first_order_payment_total",
    "first_order_payment_record_count",
    "first_order_payment_type_count"
]

IDENTIFIERS = [
    "customer_unique_id",
    "first_order_id",
    "snapshot_timestamp",
    "prediction_window_end"
]

required = FEATURES + [TARGET] + IDENTIFIERS
missing = [col for col in required if col not in df.columns]

if missing:
    raise ValueError(f"Missing columns: {missing}")

if df["customer_unique_id"].duplicated().any():
    raise ValueError("Duplicate customer snapshots detected.")

if df[TARGET].isna().any():
    raise ValueError("Missing target labels detected.")

if not df[TARGET].isin([0, 1]).all():
    raise ValueError("Target must contain only 0 and 1.")

# 2. CHRONOLOGICAL 80/20 SPLIT
split_position = int(len(df) * 0.80)

split_timestamp = df.iloc[split_position]["snapshot_timestamp"]

train = df[
    df["snapshot_timestamp"] < split_timestamp
].copy()

test = df[
    df["snapshot_timestamp"] >= split_timestamp
].copy()

if train.empty or test.empty:
    raise RuntimeError("Train or test dataset is empty.")

if train["snapshot_timestamp"].max() >= test["snapshot_timestamp"].min():
    raise AssertionError("Chronological split validation failed.")

if train["customer_unique_id"].isin(test["customer_unique_id"]).any():
    raise AssertionError("Customer overlap detected.")

# 3. CLASS DISTRIBUTION
def class_summary(data):
    counts = data[TARGET].value_counts().to_dict()
    positive = int(counts.get(1, 0))
    negative = int(counts.get(0, 0))

    return {
        "total": int(len(data)),
        "positive": positive,
        "negative": negative,
        "positive_percentage": float(positive / len(data) * 100),
        "negative_percentage": float(negative / len(data) * 100)
    }

train_summary = class_summary(train)
test_summary = class_summary(test)

# 4. SAVE SPLIT DATASETS
train.to_csv(
    OUTPUT_DIR / "repeat_purchase_90d_train.csv",
    index=False
)

test.to_csv(
    OUTPUT_DIR / "repeat_purchase_90d_test.csv",
    index=False
)

# 5. SAVE VALIDATION REPORT
report = {
    "analysis": "Chronological Train-Test Split",
    "method": "80/20 chronological split",
    "split_timestamp": split_timestamp.isoformat(),
    "total_customers": int(len(df)),
    "training": {
        **train_summary,
        "start": train["snapshot_timestamp"].min().isoformat(),
        "end": train["snapshot_timestamp"].max().isoformat()
    },
    "testing": {
        **test_summary,
        "start": test["snapshot_timestamp"].min().isoformat(),
        "end": test["snapshot_timestamp"].max().isoformat()
    },
    "feature_count": len(FEATURES),
    "features": FEATURES,
    "target": TARGET,
    "customer_overlap": 0,
    "chronological_order_valid": True,
    "preprocessing": "Not fitted yet. Must be fitted using training data only."
}

with open(
    REPORT_DIR / "repeat_purchase_90d_split_report.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(report, file, indent=4)

# 6. DISPLAY RESULTS
print("\n1. DATASET OVERVIEW")
print("Total customers:", len(df))
print("Total features:", len(FEATURES))
print("Target:", TARGET)

print("\n2. CHRONOLOGICAL SPLIT")
print("Split timestamp:", split_timestamp)
print("Training customers:", len(train))
print("Testing customers:", len(test))

print("\n3. TRAINING PERIOD")
print("Start:", train["snapshot_timestamp"].min())
print("End:", train["snapshot_timestamp"].max())
print("Positive customers:", train_summary["positive"])
print("Negative customers:", train_summary["negative"])
print(f"Positive rate: {train_summary['positive_percentage']:.2f}%")

print("\n4. TESTING PERIOD")
print("Start:", test["snapshot_timestamp"].min())
print("End:", test["snapshot_timestamp"].max())
print("Positive customers:", test_summary["positive"])
print("Negative customers:", test_summary["negative"])
print(f"Positive rate: {test_summary['positive_percentage']:.2f}%")

print("\n5. VALIDATION")
print("Duplicate customer snapshots:", df["customer_unique_id"].duplicated().sum())
print("Customer overlap:", len(set(train["customer_unique_id"]) & set(test["customer_unique_id"])))
print("Chronological order valid:", train["snapshot_timestamp"].max() < test["snapshot_timestamp"].min())

print("\n" + "=" * 70)
print("CHRONOLOGICAL SPLIT COMPLETED")
print("=" * 70)

print("\nGenerated files:")
print("1. data/processed/repeat_purchase_90d_train.csv")
print("2. data/processed/repeat_purchase_90d_test.csv")
print("3. reports/repeat_purchase_90d_split_report.json")

print("\nNo model has been trained yet.")
