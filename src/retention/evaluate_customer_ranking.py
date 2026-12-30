import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

path = ROOT / "reports" / "repeat_purchase_test_predictions.csv"
df = pd.read_csv(path)

target = "actual_repeat_within_90d"
total_positive = df[target].sum()
base_rate = df[target].mean()

models = {
    "Logistic Regression": "logistic_regression_probability",
    "Random Forest": "random_forest_probability"
}

print("=" * 75)
print("SHOPLYTICS AI - CUSTOMER RANKING AND LIFT ANALYSIS")
print("=" * 75)

print(f"\nTest customers: {len(df):,}")
print(f"Actual repeat buyers: {total_positive:,}")
print(f"Overall repeat purchase rate: {base_rate:.2%}")

for model_name, probability_column in models.items():

    ranked = df.sort_values(
        probability_column,
        ascending=False
    ).reset_index(drop=True)

    print(f"\n{'=' * 75}")
    print(model_name.upper())
    print("=" * 75)

    print(
        f"{'Top Group':<12}"
        f"{'Customers':>12}"
        f"{'Repeat Buyers':>16}"
        f"{'Precision':>13}"
        f"{'Recall':>12}"
        f"{'Lift':>10}"
    )

    for percentage in [1, 5, 10, 20]:

        count = max(1, int(len(ranked) * percentage / 100))
        group = ranked.head(count)

        buyers = int(group[target].sum())
        precision = buyers / count
        recall = buyers / total_positive if total_positive else 0
        lift = precision / base_rate if base_rate else 0

        print(
            f"{percentage}%".ljust(12)
            + f"{count:>12,}"
            + f"{buyers:>16,}"
            + f"{precision:>12.2%}"
            + f"{recall:>12.2%}"
            + f"{lift:>9.2f}x"
        )

print("\n" + "=" * 75)
print("RANKING ANALYSIS COMPLETED")
print("=" * 75)
