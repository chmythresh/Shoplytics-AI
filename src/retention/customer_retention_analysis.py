import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = ROOT / "data" / "processed" / "order_analytics.csv"
OUTPUT_DIR = ROOT / "reports"
FIGURE_DIR = OUTPUT_DIR / "figures"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FIGURE_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 70)
print("SHOPLYTICS AI - CUSTOMER RETENTION ANALYTICS")
print("=" * 70)

# 1. LOAD AND PREPARE DATA
df = pd.read_csv(DATA_FILE)

required_columns = [
    "order_id",
    "customer_unique_id",
    "order_status",
    "order_purchase_timestamp"
]

missing_columns = [
    col for col in required_columns if col not in df.columns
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

orders = orders.sort_values("order_purchase_timestamp")

orders["order_month"] = (
    orders["order_purchase_timestamp"].dt.to_period("M")
)

print("\n1. DATA PREPARATION")
print("Master dataset rows:", len(df))
print("Delivered orders used:", len(orders))
print("Unique delivered customers:", orders["customer_unique_id"].nunique())
print(
    "Observation period:",
    orders["order_purchase_timestamp"].min().strftime("%Y-%m"),
    "to",
    orders["order_purchase_timestamp"].max().strftime("%Y-%m")
)

# 2. CUSTOMER PURCHASE FREQUENCY
customer_summary = (
    orders.groupby("customer_unique_id")
    .agg(
        order_count=("order_id", "nunique"),
        first_purchase=("order_purchase_timestamp", "min"),
        last_purchase=("order_purchase_timestamp", "max"),
        total_spend=("gross_order_value", "sum")
    )
    .reset_index()
)

customer_summary["customer_type"] = np.where(
    customer_summary["order_count"] >= 2,
    "Repeat Customer",
    "One-Time Customer"
)

frequency_distribution = (
    customer_summary["order_count"]
    .value_counts()
    .sort_index()
    .rename_axis("order_frequency")
    .reset_index(name="customer_count")
)

frequency_distribution.to_csv(
    OUTPUT_DIR / "retention_frequency_distribution.csv",
    index=False
)

total_customers = len(customer_summary)
repeat_customers = int(
    (customer_summary["order_count"] >= 2).sum()
)
one_time_customers = total_customers - repeat_customers

repeat_rate = (
    repeat_customers / total_customers * 100
    if total_customers else 0
)

# 3. TIME BETWEEN FIRST AND SECOND PURCHASE
purchase_gaps = []

for customer_id, group in orders.groupby("customer_unique_id"):
    customer_orders = (
        group[["order_id", "order_purchase_timestamp"]]
        .drop_duplicates(subset=["order_id"])
        .sort_values("order_purchase_timestamp")
    )

    if len(customer_orders) >= 2:
        first_purchase_date = customer_orders.iloc[0]["order_purchase_timestamp"]
        second_purchase_date = customer_orders.iloc[1]["order_purchase_timestamp"]

        gap_days = (
            second_purchase_date - first_purchase_date
        ).total_seconds() / 86400

        purchase_gaps.append({
            "customer_unique_id": customer_id,
            "days_to_second_purchase": gap_days
        })

purchase_gap_df = pd.DataFrame(purchase_gaps)

purchase_gap_df.to_csv(
    OUTPUT_DIR / "time_to_second_purchase.csv",
    index=False
)

if not purchase_gap_df.empty:
    average_gap = float(
        purchase_gap_df["days_to_second_purchase"].mean()
    )
    median_gap = float(
        purchase_gap_df["days_to_second_purchase"].median()
    )
else:
    average_gap = None
    median_gap = None

# 4. COHORT ASSIGNMENT
first_purchase = (
    orders.groupby("customer_unique_id")["order_month"]
    .min()
    .rename("cohort_month")
)

orders = orders.join(
    first_purchase,
    on="customer_unique_id"
)

orders["cohort_index"] = (
    (orders["order_month"].dt.year - orders["cohort_month"].dt.year) * 12
    + (orders["order_month"].dt.month - orders["cohort_month"].dt.month)
)

# 5. BUILD COHORT RETENTION MATRIX
cohort_data = (
    orders.groupby(["cohort_month", "cohort_index"])
    ["customer_unique_id"]
    .nunique()
    .reset_index(name="active_customers")
)

cohort_counts = cohort_data.pivot(
    index="cohort_month",
    columns="cohort_index",
    values="active_customers"
)

cohort_sizes = (
    customer_summary
    .assign(
        cohort_month=customer_summary["first_purchase"].dt.to_period("M")
    )
    .groupby("cohort_month")["customer_unique_id"]
    .nunique()
)

cohort_sizes = cohort_sizes.reindex(cohort_counts.index)

retention_matrix = cohort_counts.div(cohort_sizes, axis=0) * 100

retention_matrix.index = retention_matrix.index.astype(str)
retention_matrix.columns = [
    f"Month_{int(col)}" for col in retention_matrix.columns
]

retention_matrix.to_csv(
    OUTPUT_DIR / "cohort_retention_matrix.csv"
)

cohort_sizes.rename("cohort_size").to_csv(
    OUTPUT_DIR / "cohort_sizes.csv"
)

# 6. MONTHLY CUSTOMER ACTIVITY
monthly_activity = (
    orders.groupby("order_month")
    .agg(
        active_customers=("customer_unique_id", "nunique"),
        delivered_orders=("order_id", "nunique")
    )
    .reset_index()
)

monthly_activity["month"] = monthly_activity["order_month"].astype(str)
monthly_activity = monthly_activity.drop(columns=["order_month"])

monthly_activity.to_csv(
    OUTPUT_DIR / "monthly_customer_activity.csv",
    index=False
)

# 7. RETENTION MILESTONES
milestones = {}

for month_number in [1, 3, 6, 12]:
    column = f"Month_{month_number}"

    if column in retention_matrix.columns:
        valid = retention_matrix[column].dropna()

        if len(valid) > 0:
            weighted_values = []

            for cohort_name, retention_value in valid.items():
                cohort_period = pd.Period(cohort_name, freq="M")
                latest_period = orders["order_month"].max()
                cohort_age = (
                    (latest_period.year - cohort_period.year) * 12
                    + latest_period.month - cohort_period.month
                )

                if cohort_age >= month_number:
                    cohort_size = cohort_sizes.loc[cohort_period]
                    weighted_values.append(
                        (retention_value, cohort_size)
                    )

            if weighted_values:
                weighted_retention = (
                    sum(rate * size for rate, size in weighted_values)
                    / sum(size for rate, size in weighted_values)
                )
            else:
                weighted_retention = None
        else:
            weighted_retention = None
    else:
        weighted_retention = None

    milestones[f"month_{month_number}_retention_percentage"] = (
        float(weighted_retention)
        if weighted_retention is not None
        else None
    )

# 8. VISUALIZATION - COHORT RETENTION HEATMAP
plt.figure(figsize=(16, 9))

sns.heatmap(
    retention_matrix,
    annot=True,
    fmt=".1f",
    cmap="YlGnBu",
    vmin=0,
    vmax=100,
    linewidths=0.5,
    cbar_kws={"label": "Customer Retention (%)"}
)

plt.title("Customer Cohort Retention Analysis", fontsize=16)
plt.xlabel("Months Since First Purchase")
plt.ylabel("Customer Acquisition Cohort")
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "cohort_retention_heatmap.png",
    dpi=300
)
plt.close()

# 9. VISUALIZATION - CUSTOMER FREQUENCY
plt.figure(figsize=(10, 6))

sns.barplot(
    data=frequency_distribution,
    x="order_frequency",
    y="customer_count"
)

plt.title("Customer Purchase Frequency Distribution")
plt.xlabel("Number of Delivered Orders")
plt.ylabel("Number of Customers")
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "customer_purchase_frequency.png",
    dpi=300
)
plt.close()

# 10. SAVE RETENTION REPORT
report = {
    "analysis": "Customer Retention and Cohort Analysis",
    "observation_start": orders["order_purchase_timestamp"].min().strftime("%Y-%m-%d"),
    "observation_end": orders["order_purchase_timestamp"].max().strftime("%Y-%m-%d"),
    "delivered_orders": int(orders["order_id"].nunique()),
    "unique_customers": int(total_customers),
    "repeat_customers": int(repeat_customers),
    "one_time_customers": int(one_time_customers),
    "repeat_customer_rate_percentage": float(repeat_rate),
    "average_days_to_second_purchase": average_gap,
    "median_days_to_second_purchase": median_gap,
    "retention_milestones": milestones,
    "methodology": [
        "Only delivered orders are included.",
        "Customer identity uses customer_unique_id.",
        "Cohorts are based on the month of first delivered purchase.",
        "Retention measures a customer's observed purchase activity in a later calendar month.",
        "Cohorts without enough observation time are excluded from applicable milestone averages."
    ],
    "limitations": [
        "The dataset ends in August 2018.",
        "Customers may have purchased outside the observation period.",
        "One-time customers are not automatically classified as churned.",
        "Observed retention is not proof of permanent customer loss.",
        "The dataset has a low observed repeat-purchase rate, which may limit supervised churn modelling."
    ]
}

with open(
    OUTPUT_DIR / "customer_retention_report.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(report, file, indent=4)

# 11. DISPLAY RESULTS
print("\n2. CUSTOMER PURCHASE BEHAVIOUR")
print("Total customers:", total_customers)
print("One-time customers:", one_time_customers)
print("Repeat customers:", repeat_customers)
print(f"Observed repeat customer rate: {repeat_rate:.2f}%")

print("\n3. TIME TO SECOND PURCHASE")
print("Customers with repeat purchases:", len(purchase_gap_df))

if average_gap is not None:
    print(f"Average days to second purchase: {average_gap:.2f}")
    print(f"Median days to second purchase: {median_gap:.2f}")
else:
    print("No repeat purchase intervals available.")

print("\n4. COHORT RETENTION MILESTONES")

for month_number, value in milestones.items():
    if value is not None:
        print(f"{month_number}: {value:.2f}%")
    else:
        print(f"{month_number}: Not enough observation data")

print("\n5. COHORT RETENTION MATRIX")
print(retention_matrix.round(1).to_string())

print("\n" + "=" * 70)
print("CUSTOMER RETENTION ANALYSIS COMPLETED")
print("=" * 70)

print("\nGenerated files:")
print("1. reports/customer_retention_report.json")
print("2. reports/cohort_retention_matrix.csv")
print("3. reports/cohort_sizes.csv")
print("4. reports/monthly_customer_activity.csv")
print("5. reports/retention_frequency_distribution.csv")
print("6. reports/time_to_second_purchase.csv")
print("7. reports/figures/cohort_retention_heatmap.png")
print("8. reports/figures/customer_purchase_frequency.png")
