import json
import joblib
import numpy as np
import pandas as pd

from pathlib import Path
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score, recall_score, f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
MODELS = ROOT / "models"

df = pd.read_csv(DATA / "repeat_purchase_90d_train.csv")
df["snapshot_timestamp"] = pd.to_datetime(df["snapshot_timestamp"])
df = df.sort_values("snapshot_timestamp").reset_index(drop=True)

target = "repeat_within_90d"

categorical = ["customer_state"]

numerical = [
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

features = categorical + numerical

print("=" * 70)
print("SHOPLYTICS AI - VALIDATION THRESHOLD ANALYSIS")
print("=" * 70)

# Chronological 80/20 split within training data
split = int(len(df) * 0.80)

fit_data = df.iloc[:split].copy()
validation_data = df.iloc[split:].copy()

X_fit = fit_data[features]
y_fit = fit_data[target].astype(int)

X_validation = validation_data[features]
y_validation = validation_data[target].astype(int)

if y_fit.nunique() != 2 or y_validation.nunique() != 2:
    raise ValueError("Both partitions must contain positive and negative cases.")

print("\n1. VALIDATION SPLIT")
print("Model-fitting rows:", len(fit_data))
print("Validation rows:", len(validation_data))
print("Model-fitting positive rate:", f"{y_fit.mean():.2%}")
print("Validation positive rate:", f"{y_validation.mean():.2%}")
print("Fitting period ends:", fit_data["snapshot_timestamp"].max())
print("Validation period starts:", validation_data["snapshot_timestamp"].min())

# Build preprocessing pipeline
numeric_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler())
])

categorical_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="most_frequent")),
    ("encoder", OneHotEncoder(handle_unknown="ignore"))
])

preprocessor = ColumnTransformer([
    ("numeric", numeric_pipeline, numerical),
    ("categorical", categorical_pipeline, categorical)
])

model = Pipeline([
    ("preprocessor", preprocessor),
    ("classifier", LogisticRegression(
        class_weight="balanced",
        max_iter=2000,
        random_state=42
    ))
])

# Fit only on the earlier training partition
print("\n2. FITTING LOGISTIC REGRESSION")
model.fit(X_fit, y_fit)

probabilities = model.predict_proba(X_validation)[:, 1]

# Evaluate thresholds
print("\n3. VALIDATION THRESHOLD COMPARISON")

results = []

for threshold in np.arange(0.01, 0.501, 0.01):
    predictions = (probabilities >= threshold).astype(int)

    precision = precision_score(
        y_validation, predictions, zero_division=0
    )
    recall = recall_score(
        y_validation, predictions, zero_division=0
    )
    f1 = f1_score(
        y_validation, predictions, zero_division=0
    )

    results.append({
        "threshold": round(float(threshold), 2),
        "precision": float(precision),
        "recall": float(recall),
        "f1_score": float(f1),
        "predicted_positive": int(predictions.sum())
    })

comparison = pd.DataFrame(results)

comparison.to_csv(
    REPORTS / "repeat_purchase_threshold_validation.csv",
    index=False
)

# Select threshold with highest validation F1
best = comparison.sort_values(
    ["f1_score", "precision"],
    ascending=False
).iloc[0]

# Save validation model and selected threshold for the next stage
joblib.dump(
    model,
    MODELS / "repeat_purchase_validation_logistic.joblib"
)

report = {
    "method": "Chronological validation within training data",
    "fit_rows": int(len(fit_data)),
    "validation_rows": int(len(validation_data)),
    "fit_positive_rate": float(y_fit.mean()),
    "validation_positive_rate": float(y_validation.mean()),
    "selected_threshold": float(best["threshold"]),
    "validation_precision": float(best["precision"]),
    "validation_recall": float(best["recall"]),
    "validation_f1": float(best["f1_score"]),
    "predicted_positive": int(best["predicted_positive"]),
    "selection_method": "Highest validation F1; precision breaks ties"
}

with open(
    REPORTS / "repeat_purchase_threshold_report.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(report, file, indent=4)

print("\n4. BEST VALIDATION THRESHOLD")
print("Threshold:", best["threshold"])
print(f"Precision: {best['precision']:.2%}")
print(f"Recall: {best['recall']:.2%}")
print(f"F1-score: {best['f1_score']:.4f}")
print("Predicted repeat buyers:", int(best["predicted_positive"]))

print("\n5. SAVED FILES")
print("reports/repeat_purchase_threshold_validation.csv")
print("reports/repeat_purchase_threshold_report.json")
print("models/repeat_purchase_validation_logistic.joblib")

print("\n" + "=" * 70)
print("VALIDATION THRESHOLD ANALYSIS COMPLETED")
print("=" * 70)
print("The final test set was not used for threshold selection.")
