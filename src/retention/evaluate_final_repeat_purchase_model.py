import json
import joblib
import pandas as pd

from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score
)

ROOT = Path(__file__).resolve().parents[2]

DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
MODELS = ROOT / "models"

THRESHOLD = 0.55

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

print("=" * 70)
print("SHOPLYTICS AI - FINAL REPEAT PURCHASE MODEL EVALUATION")
print("=" * 70)

# 1. LOAD UNTOUCHED TEST DATA
test = pd.read_csv(DATA / "repeat_purchase_90d_test.csv")

X_test = test[FEATURES]
y_test = test["repeat_within_90d"].astype(int)

# 2. LOAD MODEL TRAINED ON FULL TRAINING SET
model = joblib.load(
    MODELS / "repeat_purchase_logistic_regression.joblib"
)

# 3. GENERATE TEST PROBABILITIES
probabilities = model.predict_proba(X_test)[:, 1]

# Apply validation-selected threshold
predictions = (probabilities >= THRESHOLD).astype(int)

# 4. CALCULATE METRICS
tn, fp, fn, tp = confusion_matrix(
    y_test,
    predictions,
    labels=[0, 1]
).ravel()

metrics = {
    "threshold": THRESHOLD,
    "test_customers": int(len(test)),
    "actual_repeat_buyers": int(y_test.sum()),
    "predicted_repeat_buyers": int(predictions.sum()),
    "accuracy": float(accuracy_score(y_test, predictions)),
    "precision": float(precision_score(
        y_test, predictions, zero_division=0
    )),
    "recall": float(recall_score(
        y_test, predictions, zero_division=0
    )),
    "f1_score": float(f1_score(
        y_test, predictions, zero_division=0
    )),
    "pr_auc_average_precision": float(
        average_precision_score(y_test, probabilities)
    ),
    "roc_auc": float(roc_auc_score(y_test, probabilities)),
    "true_negatives": int(tn),
    "false_positives": int(fp),
    "false_negatives": int(fn),
    "true_positives": int(tp)
}

# 5. SAVE TEST PREDICTIONS
output = test[
    [
        "customer_unique_id",
        "first_order_id",
        "snapshot_timestamp"
    ]
].copy()

output["actual_repeat_within_90d"] = y_test
output["predicted_repeat_probability"] = probabilities
output["predicted_repeat_within_90d"] = predictions
output["classification_threshold"] = THRESHOLD

output.to_csv(
    REPORTS / "repeat_purchase_final_test_evaluation.csv",
    index=False
)

# 6. SAVE REPORT
report = {
    "project": "Shoplytics AI",
    "model": "Logistic Regression",
    "evaluation": "Final chronological holdout test",
    "threshold_selection": "Validation set only",
    "test_threshold": THRESHOLD,
    "metrics": metrics,
    "confusion_matrix": {
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "true_positives": int(tp)
    },
    "limitations": [
        "The dataset has a highly imbalanced target.",
        "The model uses only first-order customer features.",
        "The evaluation covers one historical chronological holdout.",
        "Performance should not be interpreted as guaranteed future performance."
    ]
}

with open(
    REPORTS / "repeat_purchase_final_test_report.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(report, file, indent=4)

# 7. DISPLAY RESULTS
print("\n1. TEST DATA")
print("Customers:", len(test))
print("Actual repeat buyers:", int(y_test.sum()))
print(f"Actual repeat rate: {y_test.mean():.2%}")

print("\n2. FINAL CLASSIFICATION THRESHOLD")
print("Validation-selected threshold:", THRESHOLD)

print("\n3. FINAL TEST METRICS")
for key in [
    "accuracy",
    "precision",
    "recall",
    "f1_score",
    "pr_auc_average_precision",
    "roc_auc"
]:
    print(f"{key}: {metrics[key]:.5f}")

print("\n4. CONFUSION MATRIX")
print("True negatives:", tn)
print("False positives:", fp)
print("False negatives:", fn)
print("True positives:", tp)

print("\n5. CUSTOMER IDENTIFICATION")
print("Predicted repeat buyers:", int(predictions.sum()))
print("Actual repeat buyers:", int(y_test.sum()))

print("\n6. SAVED FILES")
print("reports/repeat_purchase_final_test_evaluation.csv")
print("reports/repeat_purchase_final_test_report.json")

print("\n" + "=" * 70)
print("FINAL TEST EVALUATION COMPLETED")
print("=" * 70)
