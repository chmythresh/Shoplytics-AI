import json
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]

DATA_FILE = ROOT / "data" / "processed" / "order_analytics.csv"
OUTPUT_FILE = ROOT / "data" / "processed" / "repeat_purchase_90d_dataset.csv"
REPORT_DIR = ROOT / "reports"
FIGURE_DIR = REPORT_DIR / "figures"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
FIGURE_DIR.mkdir(parents=True, exist_ok=True)

HORIZON_DAYS = 90

print("=" * 70)
print("SHOPLYTICS AI - 90-DAY REPEAT PURCHASE DATASET")
print("=" * 70)

# 1. LOAD DATA
df = pd.read_csv(DATA_FILE)

required_columns = [
    "order_id",
    "customer_unique_id",
    "order_status",
    "order_purchase_timestamp",
    "customer_state",
    "item_count",
    "unique_products",
    "unique_sellers",
    "category_count",
    "item_revenue",
    "freight_revenue",
    "gross_order_value",
    "payment_total",
    "payment_record_count",
    "payment_type_count"
]

missing_columns = [
    column for column in required_columns
    if column not in df.columns
]

if missing_columns:
    raise ValueError(f"Missing required columns: {missing_columns}")

df["order_purchase_timestamp"] = pd.to_datetime(
    df["order_purchase_timestamp"],
    errors="coerce"
)

orders = df[
    (df["order_status"] == "delivered")
    & df["customer_unique_id"].notna()
    & df["order_purchase_timestamp"].notna()
].copy()

orders = orders.drop_duplicates(subset=["order_id"])

orders = orders.sort_values(
    ["order_purchase_timestamp", "order_id"]
).reset_index(drop=True)

observation_end = orders["order_purchase_timestamp"].max()
cutoff_date = observation_end - pd.Timedelta(days=HORIZON_DAYS)

print("\n1. DATA PREPARATION")
print("Master dataset rows:", len(df))
print("Delivered orders:", len(orders))
print("Unique delivered customers:", orders["customer_unique_id"].nunique())
print("Observation end:", observation_end)
print("90-day eligibility cutoff:", cutoff_date)

# 2. IDENTIFY EACH CUSTOMER'S FIRST DELIVERED ORDER
first_orders = (
    orders.sort_values(["order_purchase_timestamp", "order_id"])
    .drop_duplicates(subset=["customer_unique_id"], keep="first")
    .copy()
)

first_orders = first_orders.rename(
    columns={
        "order_id": "first_order_id",
        "order_purchase_timestamp": "snapshot_timestamp"
    }
)

first_orders["prediction_window_end"] = (
    first_orders["snapshot_timestamp"]
    + pd.Timedelta(days=HORIZON_DAYS)
)

# Only include customers with a complete 90-day future window.
eligible = first_orders[
    first_orders["prediction_window_end"] <= observation_end
].copy()

excluded_count = len(first_orders) - len(eligible)

print("\n2. CUSTOMER SNAPSHOTS")
print("All first-time customer records:", len(first_orders))
print("Eligible customer snapshots:", len(eligible))
print("Excluded due to incomplete 90-day window:", excluded_count)

if eligible.empty:
    raise RuntimeError("No eligible customer snapshots found.")

# 3. IDENTIFY REPEAT PURCHASES WITHIN 90 DAYS
future_orders = orders[
    ["order_id", "customer_unique_id", "order_purchase_timestamp"]
].merge(
    eligible[
        [
            "customer_unique_id",
            "snapshot_timestamp",
            "prediction_window_end"
        ]
    ],
    on="customer_unique_id",
    how="inner"
)

valid_repeat_orders = future_orders[
    (future_orders["order_purchase_timestamp"] > future_orders["snapshot_timestamp"])
    & (
        future_orders["order_purchase_timestamp"]
        <= future_orders["prediction_window_end"]
    )
]

positive_customers = set(
    valid_repeat_orders["customer_unique_id"].unique()
)

eligible["repeat_within_90d"] = (
    eligible["customer_unique_id"]
    .isin(positive_customers)
    .astype(int)
)

# 4. BUILD FIRST-ORDER FEATURES
eligible["first_order_purchase_hour"] = (
    eligible["snapshot_timestamp"].dt.hour
)

eligible["first_order_purchase_day_of_week"] = (
    eligible["snapshot_timestamp"].dt.day_of_week
)

eligible["first_order_purchase_month"] = (
    eligible["snapshot_timestamp"].dt.month
)

eligible["first_order_is_weekend"] = (
    eligible["first_order_purchase_day_of_week"] >= 5
).astype(int)

feature_columns = [
    "customer_state",
    "first_order_purchase_hour",
    "first_order_purchase_day_of_week",
    "first_order_purchase_month",
    "first_order_is_weekend",
    "item_count",
    "unique_products",
    "unique_sellers",
    "category_count",
    "item_revenue",
    "freight_revenue",
    "gross_order_value",
    "payment_total",
    "payment_record_count",
    "payment_type_count"
]

# Rename first-order business features for clarity.
rename_features = {
    column: f"first_order_{column}"
    for column in feature_columns
    if column not in [
        "customer_state",
        "first_order_purchase_hour",
        "first_order_purchase_day_of_week",
        "first_order_purchase_month",
        "first_order_is_weekend"
    ]
}

eligible = eligible.rename(columns=rename_features)

final_feature_columns = [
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

# 5. CREATE FINAL DATASET
output_columns = [
    "customer_unique_id",
    "first_order_id",
    "snapshot_timestamp",
    "prediction_window_end"
] + final_feature_columns + ["repeat_within_90d"]

dataset = eligible[output_columns].copy()

dataset = dataset.sort_values("snapshot_timestamp").reset_index(drop=True)

# 6. VALIDATION
if dataset["customer_unique_id"].duplicated().any():
    raise AssertionError("Duplicate customer snapshots found.")

if dataset["repeat_within_90d"].isna().any():
    raise AssertionError("Missing target labels found.")

if not dataset["repeat_within_90d"].isin([0, 1]).all():
    raise AssertionError("Target must contain only 0 and 1.")

if (
    dataset["prediction_window_end"] > observation_end
).any():
    raise AssertionError("Incomplete observation window found.")

if dataset[final_feature_columns].isna().all(axis=1).any():
    raise AssertionError("A row has no available feature values.")

dataset.to_csv(OUTPUT_FILE, index=False)

# 7. CLASS BALANCE
class_counts = (
    dataset["repeat_within_90d"]
    .value_counts()
    .sort_index()
    .rename_axis("target")
    .reset_index(name="customer_count")
)

class_counts["percentage"] = (
    class_counts["customer_count"] / len(dataset) * 100
)

class_counts["class_name"] = class_counts["target"].map({
    0: "No repeat purchase within 90 days",
    1: "Repeat purchase within 90 days"
})

class_counts.to_csv(
    REPORT_DIR / "repeat_purchase_90d_class_balance.csv",
    index=False
)

positive_count = int(
    (dataset["repeat_within_90d"] == 1).sum()
)

negative_count = int(
    (dataset["repeat_within_90d"] == 0).sum()
)

positive_rate = positive_count / len(dataset) * 100

# 8. FEATURE QUALITY CHECK
feature_missing = (
    dataset[final_feature_columns]
    .isna()
    .sum()
    .to_dict()
)

# 9. CLASS BALANCE CHART
plt.figure(figsize=(9, 6))

plt.bar(
    ["No Repeat (0)", "Repeat (1)"],
    [negative_count, positive_count]
)

plt.title("90-Day Repeat Purchase Class Distribution")
plt.xlabel("Prediction Target")
plt.ylabel("Number of Customers")
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "repeat_purchase_90d_class_balance.png",
    dpi=300
)

plt.close()

# 10. VALIDATION REPORT
report = {
    "analysis": "90-Day Repeat Purchase Prediction Dataset",
    "prediction_target": (
        "At least one subsequent delivered order within 90 days "
        "after the first delivered order purchase timestamp."
    ),
    "observation_end": observation_end.isoformat(),
    "eligibility_cutoff": cutoff_date.isoformat(),
    "prediction_horizon_days": HORIZON_DAYS,
    "total_delivered_orders": int(len(orders)),
    "all_unique_customers": int(len(first_orders)),
    "eligible_customer_snapshots": int(len(dataset)),
    "excluded_incomplete_windows": int(excluded_count),
    "positive_customers": positive_count,
    "negative_customers": negative_count,
    "positive_rate_percentage": float(positive_rate),
    "negative_rate_percentage": float(100 - positive_rate),
    "class_imbalance_ratio_negative_to_positive": (
        round(negative_count / positive_count, 2)
        if positive_count else None
    ),
    "unique_customer_snapshots": int(
        dataset["customer_unique_id"].nunique()
    ),
    "duplicate_customer_snapshots": int(
        dataset["customer_unique_id"].duplicated().sum()
    ),
    "missing_feature_values": {
        key: int(value)
        for key, value in feature_missing.items()
    },
    "model_feature_columns": final_feature_columns,
    "identifier_columns_excluded_from_model": [
        "customer_unique_id",
        "first_order_id"
    ],
    "timestamp_columns_excluded_from_model": [
        "snapshot_timestamp",
        "prediction_window_end"
    ],
    "methodology": [
        "One snapshot per customer, based on their first delivered order.",
        "Only information from the first order is used as a feature.",
        "A positive label requires a later delivered order within 90 days.",
        "Customers without a complete 90-day observation window are excluded.",
        "Customer and order identifiers are retained for traceability, not model training."
    ],
    "limitations": [
        "The dataset covers historical Brazilian e-commerce activity.",
        "The target measures repeat purchase within 90 days, not permanent churn.",
        "The positive class may be small and require careful evaluation.",
        "Historical customer behaviour may not represent current market behaviour."
    ]
}

with open(
    REPORT_DIR / "repeat_purchase_90d_validation.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(report, file, indent=4)

# 11. DISPLAY RESULTS
print("\n3. TARGET LABELS")
print("Positive customers:", positive_count)
print("Negative customers:", negative_count)
print(f"Positive class rate: {positive_rate:.2f}%")
print(f"Negative class rate: {100 - positive_rate:.2f}%")

print("\n4. FEATURE VALIDATION")
print("Model feature count:", len(final_feature_columns))
print("Duplicate customer snapshots:", dataset["customer_unique_id"].duplicated().sum())
print("Missing feature values:")

for column, count in feature_missing.items():
    if count > 0:
        print(f"  {column}: {count}")

if sum(feature_missing.values()) == 0:
    print("  None")

print("\n5. CLASS DISTRIBUTION")
print(class_counts.to_string(index=False))

print("\n6. DATASET PREVIEW")
print(dataset.head(5).to_string(index=False))

print("\n" + "=" * 70)
print("90-DAY REPEAT PURCHASE DATASET CREATED")
print("=" * 70)

print("\nGenerated files:")
print("1. data/processed/repeat_purchase_90d_dataset.csv")
print("2. reports/repeat_purchase_90d_validation.json")
print("3. reports/repeat_purchase_90d_class_balance.csv")
print("4. reports/figures/repeat_purchase_90d_class_balance.png")

print("\nNo machine-learning model has been trained yet.")
