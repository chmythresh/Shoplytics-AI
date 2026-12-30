import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.metrics import precision_score, recall_score, f1_score

ROOT = Path(__file__).resolve().parents[2]

train = pd.read_csv(
    ROOT / "data/processed/repeat_purchase_90d_train.csv"
)

train["snapshot_timestamp"] = pd.to_datetime(
    train["snapshot_timestamp"]
)

train = train.sort_values(
    ["snapshot_timestamp", "customer_unique_id"]
).reset_index(drop=True)

split_position = int(len(train) * 0.80)
validation = train.iloc[split_position:].copy()

features = [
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

model = joblib.load(
    ROOT / "models/repeat_purchase_validation_logistic.joblib"
)

X_val = validation[features]
y_val = validation["repeat_within_90d"]

probabilities = model.predict_proba(X_val)[:, 1]

results = []

for threshold in np.arange(0.01, 1.00, 0.01):
    predictions = (probabilities >= threshold).astype(int)

    results.append({
        "threshold": round(float(threshold), 2),
        "precision": precision_score(
            y_val, predictions, zero_division=0
        ),
        "recall": recall_score(
            y_val, predictions, zero_division=0
        ),
        "f1_score": f1_score(
            y_val, predictions, zero_division=0
        ),
        "predicted_positive": int(predictions.sum())
    })

result = pd.DataFrame(results)

result.to_csv(
    ROOT / "reports/repeat_purchase_extended_thresholds.csv",
    index=False
)

best = result.loc[result["f1_score"].idxmax()]

print("=" * 70)
print("SHOPLYTICS AI - EXTENDED VALIDATION THRESHOLD ANALYSIS")
print("=" * 70)

print("\nBest F1 threshold across 0.01-0.99:")
print(best.to_string())

print("\nSelected threshold comparisons:")
print(
    result[
        result["threshold"].isin([0.50, 0.60, 0.70, 0.80, 0.90])
    ].to_string(index=False)
)

print("\nTop 10 thresholds by F1-score:")
print(
    result.sort_values("f1_score", ascending=False)
    .head(10)
    .to_string(index=False)
)

print("\nSaved: reports/repeat_purchase_extended_thresholds.csv")
print("\nFinal test set was not used.")
print("=" * 70)
