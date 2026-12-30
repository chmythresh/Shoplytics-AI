import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.metrics import mean_absolute_error, mean_squared_error
from statsmodels.tsa.arima.model import ARIMA

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[2]

DATA_FILE = ROOT / "reports" / "monthly_sales.csv"
OUTPUT_DIR = ROOT / "reports"
FIGURE_DIR = OUTPUT_DIR / "figures"

FIGURE_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 70)
print("SHOPLYTICS AI - MONTHLY SALES FORECASTING")
print("=" * 70)

# --------------------------------------------------
# 1. LOAD MONTHLY SALES DATA
# --------------------------------------------------

df = pd.read_csv(DATA_FILE)

df["month"] = pd.to_datetime(df["month"], format="%Y-%m")

df = df.sort_values("month").set_index("month")

# --------------------------------------------------
# 2. CREATE CONTINUOUS MONTHLY TIMELINE
# --------------------------------------------------

monthly_index = pd.date_range(
    start=df.index.min(),
    end=df.index.max(),
    freq="MS"
)

df = df.reindex(monthly_index)

df.index.name = "month"

# November 2016 was verified to have zero orders.
# Fill missing monthly observations with zero.
df[["orders", "customers", "item_revenue",
    "freight_revenue", "gross_order_value"]] = (
    df[["orders", "customers", "item_revenue",
        "freight_revenue", "gross_order_value"]]
    .fillna(0)
)

df["orders"] = df["orders"].astype(int)
df["customers"] = df["customers"].astype(int)

sales = df["gross_order_value"].astype(float)

print("\n1. DATA PREPARATION")
print("Total calendar months:", len(sales))
print("Start month:", sales.index.min().strftime("%Y-%m"))
print("End month:", sales.index.max().strftime("%Y-%m"))
print("Missing months after preparation:", sales.isna().sum())
print("Zero-sales months:", int((sales == 0).sum()))

df.reset_index().to_csv(
    OUTPUT_DIR / "forecasting_monthly_dataset.csv",
    index=False
)

# --------------------------------------------------
# 3. CHRONOLOGICAL TRAIN-TEST SPLIT
# --------------------------------------------------

TEST_MONTHS = 6

train = sales.iloc[:-TEST_MONTHS]
test = sales.iloc[-TEST_MONTHS:]

print("\n2. TRAIN-TEST SPLIT")
print("Training months:", len(train))
print("Testing months:", len(test))
print("Training ends:", train.index.max().strftime("%Y-%m"))
print("Testing starts:", test.index.min().strftime("%Y-%m"))

# --------------------------------------------------
# 4. BASELINE FORECAST
# --------------------------------------------------

# Naive baseline: repeat the last training month's sales.

baseline_predictions = np.repeat(
    train.iloc[-1],
    len(test)
)

# --------------------------------------------------
# 5. ARIMA MODEL COMPARISON
# --------------------------------------------------

candidate_orders = [
    (1, 1, 0),
    (0, 1, 1),
    (1, 1, 1),
    (1, 0, 0),
    (0, 1, 0)
]

results = []

best_model = None
best_order = None
best_mae = float("inf")
best_predictions = None

print("\n3. ARIMA MODEL EVALUATION")

for order in candidate_orders:

    try:
        model = ARIMA(
            train,
            order=order,
            enforce_stationarity=False,
            enforce_invertibility=False
        )

        fitted_model = model.fit()

        predictions = fitted_model.forecast(
            steps=len(test)
        )

        predictions = np.maximum(
            np.asarray(predictions, dtype=float),
            0
        )

        mae = mean_absolute_error(
            test,
            predictions
        )

        rmse = np.sqrt(
            mean_squared_error(test, predictions)
        )

        wape = (
            np.abs(test.values - predictions).sum()
            / np.abs(test.values).sum()
            * 100
            if np.abs(test.values).sum() > 0
            else np.nan
        )

        results.append({
            "model": f"ARIMA{order}",
            "MAE": float(mae),
            "RMSE": float(rmse),
            "WAPE_percentage": float(wape)
        })

        print(
            f"ARIMA{order} | "
            f"MAE: {mae:,.2f} | "
            f"RMSE: {rmse:,.2f} | "
            f"WAPE: {wape:.2f}%"
        )

        if mae < best_mae:
            best_mae = mae
            best_model = fitted_model
            best_order = order
            best_predictions = predictions

    except Exception as error:
        print(f"ARIMA{order} failed: {error}")

if best_model is None:
    raise RuntimeError("All ARIMA models failed.")

# --------------------------------------------------
# 6. BASELINE EVALUATION
# --------------------------------------------------

baseline_mae = mean_absolute_error(
    test,
    baseline_predictions
)

baseline_rmse = np.sqrt(
    mean_squared_error(test, baseline_predictions)
)

baseline_wape = (
    np.abs(test.values - baseline_predictions).sum()
    / np.abs(test.values).sum()
    * 100
)

results.append({
    "model": "Naive Baseline",
    "MAE": float(baseline_mae),
    "RMSE": float(baseline_rmse),
    "WAPE_percentage": float(baseline_wape)
})

metrics = pd.DataFrame(results)

metrics = metrics.sort_values("MAE")

metrics.to_csv(
    OUTPUT_DIR / "forecast_model_comparison.csv",
    index=False
)

print("\n4. MODEL COMPARISON")
print(metrics.to_string(index=False))

print("\nSelected ARIMA model:", best_order)

# --------------------------------------------------
# 7. TEST PERIOD PREDICTIONS
# --------------------------------------------------

comparison = pd.DataFrame({
    "month": test.index,
    "actual_sales": test.values,
    "baseline_prediction": baseline_predictions,
    "arima_prediction": best_predictions
})

comparison.to_csv(
    OUTPUT_DIR / "forecast_test_predictions.csv",
    index=False
)

# --------------------------------------------------
# 8. FUTURE THREE-MONTH FORECAST
# --------------------------------------------------

# Refit selected ARIMA specification using all available data.

final_model = ARIMA(
    sales,
    order=best_order,
    enforce_stationarity=False,
    enforce_invertibility=False
).fit()

future_values = final_model.forecast(steps=3)

future_values = np.maximum(
    np.asarray(future_values, dtype=float),
    0
)

future_dates = pd.date_range(
    start=sales.index.max() + pd.offsets.MonthBegin(1),
    periods=3,
    freq="MS"
)

future_forecast = pd.DataFrame({
    "month": future_dates,
    "forecast_gross_order_value": future_values
})

future_forecast.to_csv(
    OUTPUT_DIR / "future_sales_forecast.csv",
    index=False
)

print("\n5. NEXT THREE MONTHS FORECAST")
print(future_forecast.to_string(index=False))

# --------------------------------------------------
# 9. VISUALIZATION - ACTUAL VS PREDICTED
# --------------------------------------------------

plt.figure(figsize=(12, 6))

plt.plot(
    train.index,
    train.values,
    label="Training Sales",
    marker="o"
)

plt.plot(
    test.index,
    test.values,
    label="Actual Test Sales",
    marker="o"
)

plt.plot(
    test.index,
    best_predictions,
    label=f"ARIMA{best_order} Predictions",
    marker="s",
    linestyle="--"
)

plt.plot(
    test.index,
    baseline_predictions,
    label="Naive Baseline",
    linestyle=":"
)

plt.title("Monthly Sales Forecast - Actual vs Predicted")
plt.xlabel("Month")
plt.ylabel("Gross Order Value (R$)")
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "sales_forecast_comparison.png",
    dpi=300
)

plt.close()

# --------------------------------------------------
# 10. VISUALIZATION - FUTURE FORECAST
# --------------------------------------------------

plt.figure(figsize=(12, 6))

plt.plot(
    sales.index,
    sales.values,
    label="Historical Sales",
    marker="o"
)

plt.plot(
    future_dates,
    future_values,
    label="Future Forecast",
    marker="s",
    linestyle="--"
)

plt.title("Three-Month Future Sales Forecast")
plt.xlabel("Month")
plt.ylabel("Gross Order Value (R$)")
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "future_sales_forecast.png",
    dpi=300
)

plt.close()

# --------------------------------------------------
# 11. SAVE VALIDATION REPORT
# --------------------------------------------------

report = {
    "analysis": "Monthly Sales Forecasting",
    "target": "Delivered Gross Order Value",
    "currency": "BRL (R$)",
    "total_months": int(len(sales)),
    "training_months": int(len(train)),
    "testing_months": int(len(test)),
    "start_month": sales.index.min().strftime("%Y-%m"),
    "end_month": sales.index.max().strftime("%Y-%m"),
    "zero_sales_months": int((sales == 0).sum()),
    "selected_arima_order": list(best_order),
    "baseline_mae": float(baseline_mae),
    "baseline_rmse": float(baseline_rmse),
    "baseline_wape_percentage": float(baseline_wape),
    "best_arima_mae": float(best_mae),
    "model_comparison": results,
    "forecast_horizon_months": 3,
    "forecast_values": [
        {
            "month": date.strftime("%Y-%m"),
            "gross_order_value": float(value)
        }
        for date, value in zip(future_dates, future_values)
    ],
    "limitations": [
        "Only 24 calendar months of historical data are available.",
        "The test set contains six months.",
        "Model selection on the test period makes performance estimates exploratory.",
        "Future forecasts are extrapolations, not guaranteed outcomes."
    ]
}

with open(
    OUTPUT_DIR / "sales_forecasting_report.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(report, file, indent=4)

print("\n" + "=" * 70)
print("SALES FORECASTING COMPLETED")
print("=" * 70)

print("\nGenerated files:")
print("1. reports/forecasting_monthly_dataset.csv")
print("2. reports/forecast_model_comparison.csv")
print("3. reports/forecast_test_predictions.csv")
print("4. reports/future_sales_forecast.csv")
print("5. reports/sales_forecasting_report.json")
print("6. reports/figures/sales_forecast_comparison.png")
print("7. reports/figures/future_sales_forecast.png")

print("\nNOTE: Forecasts are exploratory due to limited historical data.")
