import json
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"

FIGURES.mkdir(parents=True, exist_ok=True)


def recency_score(series):
    percentile = series.rank(method="average", pct=True)

    return pd.cut(
        percentile,
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
        labels=[5, 4, 3, 2, 1],
        include_lowest=True
    ).astype(int)


def monetary_score(series):
    percentile = series.rank(method="average", pct=True)

    return pd.cut(
        percentile,
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
        labels=[1, 2, 3, 4, 5],
        include_lowest=True
    ).astype(int)


def frequency_score(frequency):
    if frequency == 1:
        return 1
    elif frequency == 2:
        return 2
    elif frequency == 3:
        return 3
    elif frequency <= 5:
        return 4
    else:
        return 5


def assign_segment(row):
    r = row["R_score"]
    f = row["F_score"]

    if r >= 4 and f >= 4:
        return "Champions"

    elif r >= 3 and f >= 4:
        return "Loyal Customers"

    elif r >= 4 and f == 2:
        return "Potential Loyalists"

    elif r == 5 and f == 1:
        return "New Customers"

    elif r <= 2 and f >= 2:
        return "At Risk"

    elif r <= 2 and f == 1:
        return "Hibernating"

    else:
        return "Need Attention"


def main():
    print("=" * 70)
    print("SHOPLYTICS AI - IMPROVED CUSTOMER RFM SEGMENTATION")
    print("=" * 70)

    orders = pd.read_csv(
        DATA / "order_analytics.csv",
        low_memory=False
    )

    orders["order_purchase_timestamp"] = pd.to_datetime(
        orders["order_purchase_timestamp"],
        errors="coerce"
    )

    delivered = orders[
        orders["order_status"].eq("delivered")
    ].copy()

    delivered = delivered.dropna(
        subset=[
            "customer_unique_id",
            "order_purchase_timestamp",
            "gross_order_value"
        ]
    )

    snapshot_date = (
        delivered["order_purchase_timestamp"].max()
        + pd.Timedelta(days=1)
    )

    rfm = delivered.groupby("customer_unique_id").agg(
        last_purchase=("order_purchase_timestamp", "max"),
        frequency=("order_id", "nunique"),
        monetary=("gross_order_value", "sum")
    ).reset_index()

    rfm["recency"] = (
        snapshot_date - rfm["last_purchase"]
    ).dt.days

    # Improved scoring.
    rfm["R_score"] = recency_score(rfm["recency"])
    rfm["F_score"] = rfm["frequency"].apply(frequency_score)
    rfm["M_score"] = monetary_score(rfm["monetary"])

    rfm["RFM_score"] = (
        rfm["R_score"].astype(str)
        + rfm["F_score"].astype(str)
        + rfm["M_score"].astype(str)
    )

    rfm["segment"] = rfm.apply(
        assign_segment,
        axis=1
    )

    # Save customer-level data.
    rfm_output = DATA / "customer_rfm.csv"
    rfm.to_csv(rfm_output, index=False)

    # Segment summary.
    segment_summary = rfm.groupby(
        "segment",
        observed=True
    ).agg(
        customer_count=("customer_unique_id", "count"),
        average_recency_days=("recency", "mean"),
        average_frequency=("frequency", "mean"),
        average_monetary=("monetary", "mean"),
        total_revenue=("monetary", "sum")
    ).reset_index()

    segment_summary["customer_percentage"] = (
        segment_summary["customer_count"] / len(rfm) * 100
    )

    segment_summary = segment_summary.sort_values(
        "customer_count",
        ascending=False
    )

    summary_output = REPORTS / "rfm_segment_summary.csv"
    segment_summary.to_csv(summary_output, index=False)

    # Frequency distribution.
    frequency_distribution = (
        rfm["frequency"]
        .value_counts()
        .sort_index()
        .rename_axis("delivered_orders")
        .reset_index(name="customer_count")
    )

    frequency_output = REPORTS / "customer_frequency_distribution.csv"
    frequency_distribution.to_csv(frequency_output, index=False)

    # Segment chart.
    plt.figure(figsize=(11, 6))
    plt.bar(
        segment_summary["segment"],
        segment_summary["customer_count"]
    )
    plt.title("Customer Distribution by Improved RFM Segment")
    plt.xlabel("Customer Segment")
    plt.ylabel("Number of Customers")
    plt.xticks(rotation=35, ha="right")
    plt.tight_layout()

    chart_output = FIGURES / "rfm_segment_distribution.png"
    plt.savefig(chart_output, dpi=150, bbox_inches="tight")
    plt.close()

    # Summary report.
    repeat_customers = int((rfm["frequency"] > 1).sum())

    result = {
        "snapshot_date": str(snapshot_date),
        "customers_analyzed": int(len(rfm)),
        "unique_customer_ids": int(rfm["customer_unique_id"].nunique()),
        "duplicate_customer_rows": int(
            rfm["customer_unique_id"].duplicated().sum()
        ),
        "repeat_customers": repeat_customers,
        "repeat_customer_percentage": float(
            repeat_customers / len(rfm) * 100
        ),
        "frequency_scoring": {
            "1_order": 1,
            "2_orders": 2,
            "3_orders": 3,
            "4_to_5_orders": 4,
            "6_or_more_orders": 5
        },
        "segments": {
            str(row["segment"]): {
                "customers": int(row["customer_count"]),
                "percentage": float(row["customer_percentage"]),
                "revenue": float(row["total_revenue"])
            }
            for _, row in segment_summary.iterrows()
        }
    }

    report_output = REPORTS / "rfm_analysis.json"

    with open(report_output, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=4)

    print("\n1. RFM VALIDATION")
    print(f"Snapshot date: {snapshot_date}")
    print(f"Customers analyzed: {len(rfm):,}")
    print(f"Unique customer IDs: {rfm['customer_unique_id'].nunique():,}")
    print(f"Duplicate customer rows: {rfm['customer_unique_id'].duplicated().sum():,}")
    print(f"Repeat customers: {repeat_customers:,}")
    print(f"Repeat customer percentage: {repeat_customers / len(rfm) * 100:.2f}%")

    print("\n2. FREQUENCY DISTRIBUTION")
    print(frequency_distribution.to_string(index=False))

    print("\n3. IMPROVED RFM SEGMENT SUMMARY")
    print(segment_summary.round(2).to_string(index=False))

    print("\n" + "=" * 70)
    print("IMPROVED RFM ANALYSIS COMPLETED")
    print("=" * 70)
    print(f"Customer RFM: {rfm_output}")
    print(f"Segment summary: {summary_output}")
    print(f"Frequency distribution: {frequency_output}")
    print(f"Chart: {chart_output}")
    print(f"Validation report: {report_output}")


if __name__ == "__main__":
    main()
