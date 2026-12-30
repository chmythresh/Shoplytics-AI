import json
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = ROOT / "data" / "processed"
REPORT_DIR = ROOT / "reports"
MODEL_DIR = ROOT / "models"

MODEL_DIR.mkdir(exist_ok=True)

TRAIN_FILE = DATA_DIR / "repeat_purchase_90d_train.csv"
TEST_FILE = DATA_DIR / "repeat_purchase_90d_test.csv"

TARGET = "repeat_within_90d"

CATEGORICAL_FEATURES = [
    "customer_state"
]

NUMERICAL_FEATURES = [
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

FEATURES = CATEGORICAL_FEATURES + NUMERICAL_FEATURES

print("=" * 70)
print("SHOPLYTICS AI - 90-DAY REPEAT PURCHASE MODEL TRAINING")
print("=" * 70)

# 1. LOAD TRAINING AND TEST DATA
print("\n1. LOADING DATA")

train = pd.read_csv(TRAIN_FILE)
test = pd.read_csv(TEST_FILE)

X_train = train[FEATURES].copy()
X_test = test[FEATURES].copy()

y_train = train[TARGET].astype(int)
y_test = test[TARGET].astype(int)

print("Training rows:", len(X_train))
print("Testing rows:", len(X_test))
print("Training positive rate:", round(y_train.mean() * 100, 2), "%")
print("Testing positive rate:", round(y_test.mean() * 100, 2), "%")

if y_train.nunique() != 2 or y_test.nunique() != 2:
    raise ValueError("Both training and testing data must contain both classes.")

# 2. BUILD PREPROCESSING PIPELINE
print("\n2. BUILDING PREPROCESSING PIPELINE")

numeric_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler())
])

categorical_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="most_frequent")),
    ("encoder", OneHotEncoder(handle_unknown="ignore"))
])

preprocessor = ColumnTransformer([
    ("numeric", numeric_pipeline, NUMERICAL_FEATURES),
    ("categorical", categorical_pipeline, CATEGORICAL_FEATURES)
])

print("Numerical features:", len(NUMERICAL_FEATURES))
print("Categorical features:", len(CATEGORICAL_FEATURES))
print("Total input features:", len(FEATURES))
print("Missing numerical values will be imputed using training medians.")
print("Categorical values will be imputed and one-hot encoded.")

# 3. DEFINE MODELS
models = {
    "Majority Baseline": DummyClassifier(strategy="most_frequent"),

    "Logistic Regression": Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", LogisticRegression(
            class_weight="balanced",
            max_iter=2000,
            random_state=42
        ))
    ]),

    "Random Forest": Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", RandomForestClassifier(
            n_estimators=300,
            max_depth=12,
            min_samples_leaf=10,
            class_weight="balanced_subsample",
            random_state=42,
            n_jobs=-1
        ))
    ])
}

# 4. TRAIN AND EVALUATE
print("\n3. TRAINING AND EVALUATING MODELS")

results = []
predictions = pd.DataFrame({
    "customer_unique_id": test["customer_unique_id"],
    "first_order_id": test["first_order_id"],
    "snapshot_timestamp": test["snapshot_timestamp"],
    "actual_repeat_within_90d": y_test
})

trained_models = {}

for name, model in models.items():

    print(f"\nTraining: {name}")

    model.fit(X_train, y_train)

    predicted = model.predict(X_test)

    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba(X_test)[:, 1]
    else:
        probabilities = predicted.astype(float)

    tn, fp, fn, tp = confusion_matrix(
        y_test,
        predicted,
        labels=[0, 1]
    ).ravel()

    metrics = {
        "model": name,
        "accuracy": float(accuracy_score(y_test, predicted)),
        "precision": float(precision_score(
            y_test, predicted, zero_division=0
        )),
        "recall": float(recall_score(
            y_test, predicted, zero_division=0
        )),
        "f1_score": float(f1_score(
            y_test, predicted, zero_division=0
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

    results.append(metrics)

    safe_name = name.lower().replace(" ", "_")

    predictions[f"{safe_name}_prediction"] = predicted
    predictions[f"{safe_name}_probability"] = probabilities

    trained_models[name] = model

    print("Accuracy:", round(metrics["accuracy"], 4))
    print("Precision:", round(metrics["precision"], 4))
    print("Recall:", round(metrics["recall"], 4))
    print("F1 Score:", round(metrics["f1_score"], 4))
    print("PR-AUC:", round(metrics["pr_auc_average_precision"], 4))
    print("ROC-AUC:", round(metrics["roc_auc"], 4))
    print(f"Confusion Matrix: TN={tn}, FP={fp}, FN={fn}, TP={tp}")

# 5. SAVE COMPARISON
print("\n4. SAVING MODEL RESULTS")

comparison = pd.DataFrame(results).sort_values(
    "pr_auc_average_precision",
    ascending=False
)

comparison.to_csv(
    REPORT_DIR / "repeat_purchase_model_comparison.csv",
    index=False
)

predictions.to_csv(
    REPORT_DIR / "repeat_purchase_test_predictions.csv",
    index=False
)

# 6. SAVE TRAINED MODELS
for name, model in trained_models.items():
    safe_name = name.lower().replace(" ", "_")

    joblib.dump(
        model,
        MODEL_DIR / f"repeat_purchase_{safe_name}.joblib"
    )

# 7. SAVE JSON REPORT
report = {
    "project": "Shoplytics AI",
    "task": "Predict repeat delivered purchase within 90 days",
    "training_rows": int(len(train)),
    "testing_rows": int(len(test)),
    "feature_count": int(len(FEATURES)),
    "positive_training_rate": float(y_train.mean()),
    "positive_testing_rate": float(y_test.mean()),
    "evaluation_threshold": 0.5,
    "model_selection_metric": "PR-AUC / Average Precision",
    "models": results,
    "caution": (
        "Initial exploratory evaluation on one chronological holdout. "
        "Results are not a guarantee of future performance."
    )
}

with open(
    REPORT_DIR / "repeat_purchase_model_report.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(report, file, indent=4)

# 8. DISPLAY COMPARISON
print("\n5. MODEL COMPARISON")
print(
    comparison[
        [
            "model",
            "precision",
            "recall",
            "f1_score",
            "pr_auc_average_precision",
            "roc_auc"
        ]
    ].to_string(index=False)
)

print("\n" + "=" * 70)
print("MODEL TRAINING AND EVALUATION COMPLETED")
print("=" * 70)

print("\nGenerated files:")
print("1. reports/repeat_purchase_model_comparison.csv")
print("2. reports/repeat_purchase_test_predictions.csv")
print("3. reports/repeat_purchase_model_report.json")
print("4. models/repeat_purchase_*.joblib")

print("\nNote: Models use a default classification threshold of 0.5.")
print("Threshold tuning and interpretation will be handled separately.")
