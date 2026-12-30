# Shoplytics AI
### End-to-End E-Commerce Business Intelligence & Customer Analytics Platform

Shoplytics AI is a data analytics and machine learning project built using the Olist Brazilian E-Commerce Public Dataset. It transforms raw e-commerce transactions into actionable business insights through data preparation, exploratory analysis, customer segmentation, sales forecasting and experimental repeat-purchase prediction.

## Project Objectives

- Analyze e-commerce sales and business performance.
- Understand customer behaviour using RFM segmentation.
- Identify product category and geographic sales trends.
- Forecast monthly sales using time-series models.
- Analyze customer retention and repeat-purchase behaviour.
- Develop an experimental machine learning model for repeat-purchase prediction.
- Integrate analytical results with SQL and Power BI.

## Technology Stack

| Area | Technologies |
|---|---|
| Programming | Python 3.11 |
| Data Analysis | Pandas, NumPy |
| Visualization | Matplotlib, Seaborn, Plotly |
| Machine Learning | Scikit-learn |
| Forecasting | Statsmodels, ARIMA |
| Model Persistence | Joblib |
| Database | MySQL (integration in progress) |
| Business Intelligence | Power BI (integration in progress) |
| Version Control | Git, GitHub |

## Dataset

**Olist Brazilian E-Commerce Public Dataset**

Source: [Kaggle - Olist Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

The dataset contains approximately 100,000 orders from a Brazilian e-commerce marketplace, with nine CSV files covering customers, orders, products, sellers, payments, reviews, delivery and geolocation.

Raw datasets are not committed to this repository.

## Project Modules

### 1. Data Profiling and Quality Assessment
- Inspected all nine source datasets.
- Analyzed missing values, duplicates and data distributions.
- Validated primary keys and table relationships.
- Audited order statuses and missing timestamps.
- Identified join fan-out risks.

### 2. Data Cleaning and Preparation
- Removed exact duplicate geolocation records.
- Converted date fields to datetime.
- Standardized selected text columns.
- Corrected inconsistent product column names.
- Preserved missing values without inventing data.

### 3. Master Analytics Dataset
- Enriched order items with product, category and seller information.
- Aggregated items, payments and reviews before joining.
- Validated one-row-per-order analytics output.
- Reconciled order values with payment totals.

### 4. Exploratory Data Analysis
- Order status analysis.
- Monthly sales trends.
- Product category performance.
- Geographic sales analysis.
- Review score distribution.
- Delivery performance.
- Payment reconciliation.

### 5. Customer Segmentation using RFM

Applied Recency, Frequency and Monetary analysis to delivered orders.

Segments:
- Champions
- Loyal Customers
- Potential Loyalists
- New Customers
- Need Attention
- At Risk
- Hibernating

### 6. Sales Forecasting

Evaluated multiple time-series models:
- Naive Baseline
- Seasonal Naive
- ARIMA (1,1,0)
- ARIMA (0,1,1)
- ARIMA (1,1,1)
- ARIMA (1,0,0)
- ARIMA (0,1,0)

ARIMA (1,1,0) achieved the lowest MAE among the evaluated models on the selected six-month holdout period.

### 7. Customer Retention Analytics
- Monthly customer activity.
- Cohort retention analysis.
- Customer purchase frequency.
- Time to second purchase.
- Observed repeat-customer rate.

### 8. Repeat-Purchase Prediction

Built an experimental classification pipeline to investigate whether a customer makes another delivered purchase within 90 days of their first delivered order.

Models evaluated:
- Majority Class Baseline
- Logistic Regression
- Random Forest

The workflow includes chronological splitting, validation-based threshold selection, ranking evaluation and permutation feature importance.

**Limitation:** Predictive performance is currently weak. This model is an experimental baseline, not a production-ready customer targeting system.

## Key Analytical Results

Results from the Python analytics phase:

| Metric | Result |
|---|---:|
| Total Orders | 99,441 |
| Delivered Orders | 96,478 |
| Unique Delivered Customers | 93,358 |
| Delivered Item Revenue | R$13,221,498.11 |
| Delivered Freight Revenue | R$2,198,275.64 |
| Delivered Gross Order Value | R$15,419,773.75 |
| Average Delivered Order Value | R$159.83 |
| Average Delivery Time | 12.56 days |
| Observed Repeat-Customer Rate | 3.00% |

### Sales Forecasting Evaluation

| Model | Test WAPE |
|---|---:|
| ARIMA (1,1,0) | 6.704% |
| ARIMA (0,1,1) | 8.047% |
| Naive Baseline | 9.528% |
| ARIMA (1,0,0) | 23.478% |
| ARIMA (1,1,1) | 25.671% |
| Seasonal Naive | 52.020% |

The evaluation covers only six test months, so these results are exploratory and not a guarantee of future forecasting accuracy.

### Repeat-Purchase Model Evaluation

Final Logistic Regression test results:

| Metric | Result |
|---|---:|
| Test Customers | 15,064 |
| Actual Repeat Buyers | 243 |
| Accuracy | 89.14% |
| Precision | 2.39% |
| Recall | 14.40% |
| F1-Score | 4.10% |
| PR-AUC | 0.02153 |
| ROC-AUC | 0.54485 |

The low precision and ROC-AUC indicate limited predictive ability. Accuracy alone is misleading because repeat buyers represent a small minority of the test dataset.

## Visualizations

Generated charts are available in `reports/figures/`.

### Monthly Sales
![Monthly Sales](reports/figures/monthly_sales.png)

### Product Category Performance
![Product Category Performance](reports/figures/top_categories.png)

### RFM Customer Segmentation
![RFM Segmentation](reports/figures/rfm_segment_distribution.png)

### Cohort Retention
![Cohort Retention](reports/figures/cohort_retention_heatmap.png)

### Sales Forecast
![Sales Forecast](reports/figures/sales_forecast_comparison.png)

### Repeat-Purchase Class Distribution
![Repeat Purchase Class Balance](reports/figures/repeat_purchase_90d_class_balance.png)

## Project Structure

```text
Shoplytics-AI/
├── data/
│   ├── raw/
│   └── processed/
├── models/
├── notebooks/
├── powerbi/
│   └── dashboards/
├── reports/
│   └── figures/
├── sql/
├── src/
│   ├── analytics/
│   ├── data_processing/
│   ├── forecasting/
│   ├── retention/
│   ├── segmentation/
│   └── utils/
├── tests/
├── .gitignore
├── README.md
└── requirements.txt
## Roadmap

- [x] Dataset profiling and data quality audit
- [x] Data cleaning and preparation
- [x] Master analytics dataset
- [x] Exploratory data analysis
- [x] RFM customer segmentation
- [x] Sales forecasting
- [x] Customer retention analytics
- [x] Repeat-purchase prediction baseline
- [x] Python analytics branch pushed to GitHub
- [ ] SQL schema and database integration
- [ ] Business intelligence queries
- [ ] Power BI dashboards
- [ ] End-to-end integration testing
- [ ] Final project documentation and demonstration

## Contributors

**Shoplytics AI — Team Project**

- Python Analytics and Machine Learning
- SQL Database and Business Intelligence
- Integration and Documentation

## Disclaimer

This project is developed for educational and analytical purposes using a historical public dataset. Forecasting and machine-learning results are exploratory and should not be treated as guaranteed business outcomes.
