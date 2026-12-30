import joblib
import pandas as pd
from pathlib import Path
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score

ROOT = Path(__file__).resolve().parents[2]

DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
MODELS = ROOT / "models"

test = pd.read_csv(DATA / "repeat_purchase_90d_test.csv")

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

X_test = test[features]
y_test = test["repeat_within_90d"]

model = joblib.load(
    MODELS / "repeat_purchase_logistic_regression.joblib"
)

print("=" * 70)
print("SHOPLYTICS AI - PERMUTATION FEATURE IMPORTANCE")
print("=" * 70)

baseline = average_precision_score(
    y_test,
    model.predict_proba(X_test)[:, 1]
)

print(f"\nBaseline test PR-AUC: {baseline:.5f}")
print("\nCalculating feature importance...")

result = permutation_importance(
    model,
    X_test,
    y_test,
    scoring="average_precision",
    n_repeats=10,
    random_state=42,
    n_jobs=-1
)

importance = pd.DataFrame({
    "feature": features,
    "importance_mean": result.importances_mean,
    "importance_std": result.importances_std
})

importance = importance.sort_values(
    "importance_mean",
    ascending=False
).reset_index(drop=True)

importance.to_csv(
    REPORTS / "repeat_purchase_feature_importance.csv",
    index=False
)

print("\nFEATURE IMPORTANCE RANKING")
print(importance.to_string(index=False))

print("\nInterpretation:")
print("- Positive importance: shuffling the feature reduced PR-AUC.")
print("- Near-zero importance: little measurable contribution.")
print("- Negative importance: shuffling unexpectedly improved PR-AUC.")
print("- Small differences may be noise, especially with rare positive cases.")

print("\nSaved:")
print("reports/repeat_purchase_feature_importance.csv")

print("\n" + "=" * 70)
print("FEATURE IMPORTANCE ANALYSIS COMPLETED")
print("=" * 70)
