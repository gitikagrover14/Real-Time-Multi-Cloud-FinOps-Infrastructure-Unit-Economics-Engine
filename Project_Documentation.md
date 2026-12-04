# Real-Time Multi-Cloud FinOps & Infrastructure Unit Economics Engine

## 1. Project Overview

The Real-Time Multi-Cloud FinOps & Infrastructure Unit Economics Engine is designed to analyse cloud spending, forecast future expenditure, identify unusual spending patterns, and support cloud cost optimization across multiple cloud providers.

This project focuses on analysing historical billing data from:

- Amazon Web Services (AWS)
- Google Cloud Platform (GCP)
- Microsoft Azure

The primary objective of my contribution is to develop a cloud spending forecasting and automated alerting module that helps monitor cloud expenditure, predict future spending trends, and identify potentially unnecessary or unusual cloud costs.

The module combines historical billing analysis, time-series forecasting, spending threshold detection, and model validation to support better cloud financial management.

---

## 2. Project Objectives

The major objectives of this module are:

1. Analyse historical multi-cloud billing data.
2. Identify cloud spending trends and patterns.
3. Develop and compare time-series forecasting models.
4. Predict future cloud spending across multiple quarters.
5. Estimate monthly and annualized cloud spending run rates.
6. Implement automated spending threshold alerts.
7. Identify potential runaway workloads through service-level spending anomalies.
8. Identify potentially orphaned cloud resources using billing metadata.
9. Validate forecasting models and alerting conditions.
10. Prepare forecasting outputs for integration with what-if cost optimization simulations.

---

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data analysis and forecasting |
| Pandas | Data manipulation and processing |
| NumPy | Numerical calculations |
| Matplotlib | Data visualization |
| MySQL | Historical billing data storage |
| Jupyter Notebook | Development and experimentation |
| Prophet | Time-series forecasting |
| ARIMA | Statistical forecasting |
| Scikit-learn | Model evaluation |
| GitHub | Version control and project management |

---

## 4. Dataset Description

The project uses multi-cloud billing data stored in MySQL.

The primary billing tables include:

- `stg_focus_billing`
- `stg_billing`
- `dbt_fact_spend`

The dataset contains billing information from AWS, Google Cloud, and Microsoft Azure.

Important dataset attributes include:

- Provider Name
- Service Name
- Region ID
- Resource ID
- Charge Category
- Charge Frequency
- Charge Period Start
- Charge Period End
- Billing Currency
- List Cost
- Billed Cost
- Effective Cost
- Pricing Quantity
- Pricing Unit

### Historical Dataset Summary

| Parameter | Value |
|---|---:|
| Total Historical Billing Records | 4,433 |
| Historical Period | July–September 2026 |
| Historical Daily Observations | 92 |
| Cloud Providers | 3 |
| Billing Currency | USD |
| Missing Region IDs | 58 |
| Missing Resource IDs | 333 |

The historical daily spending dataset was prepared using usage-based billing records and applicable daily recurring charges.

One-time charges and monthly recurring charges were excluded from the daily forecasting series to avoid artificial daily spending spikes.

The resulting historical daily dataset contains:

- Billing Date
- Total Records
- Daily Billed Cost
- Daily Effective Cost
- Usage-Based Billed Cost
- Daily Recurring Billed Cost

---

## 5. Project Methodology

### Day 1 – Historical Billing Data Extraction and Initial EDA

The first stage involved extracting historical billing data and performing initial exploratory data analysis.

Activities performed:

- Loaded billing data from MySQL.
- Inspected dataset structure and column information.
- Checked missing values and duplicate records.
- Analysed billing date coverage.
- Examined charge frequency categories.
- Prepared daily cloud spending data.
- Exported historical spending data for forecasting.

Key findings:

- 4,433 historical billing records were available.
- The billing period covered 92 consecutive days.
- Daily billed and effective costs were analysed.
- Missing resource and region metadata were identified.

**Output:** `historical_cloud_spending.csv`

### Day 2 – Exploratory Time-Series Analysis

The second stage focused on identifying spending trends and patterns.

Activities performed:

- Monthly cloud spending analysis.
- Provider-wise spending analysis.
- Service-wise spending analysis.
- Resource-wise spending analysis.
- Weekday and weekend spending comparison.
- Identification of unusual spending variations.
- Visualization of historical spending patterns.

Key findings:

- AWS represented the largest share of total billed expenditure.
- July spending was significantly influenced by a one-time AWS Savings Plans charge.
- Friday showed the highest average daily spending among weekdays.
- Saturday showed the lowest average daily spending.
- Spending patterns varied across cloud providers and services.

**Output files:**

- `Service_wise_spending.csv`
- `Monthly_Service_wise_spending.csv`
- `Resource_wise_spending.csv`

### Day 3 – Time-Series Forecasting Model Development

The third stage involved developing and comparing two forecasting models:

1. ARIMA
2. Prophet

The historical daily billed cost dataset was used as the forecasting target.

Data preparation:

- Converted billing dates into datetime format.
- Prepared the time-series dataset.
- Used chronological 80:20 training and testing split.
- Training observations: 73 days.
- Testing observations: 19 days.

Prophet was configured with:

- Yearly Seasonality: Disabled
- Weekly Seasonality: Enabled
- Daily Seasonality: Disabled

Both models were evaluated using:

- Mean Absolute Error (MAE)
- Root Mean Squared Error (RMSE)
- Mean Absolute Percentage Error (MAPE)

#### Model Comparison Results

| Evaluation Metric | ARIMA | Prophet |
|---|---:|---:|
| MAE | 473.25 | 400.82 |
| RMSE | 967.05 | 938.53 |
| MAPE | 15.05% | 11.11% |

Prophet achieved lower error values across all three evaluation metrics on the selected chronological holdout dataset.

Therefore, Prophet was selected for subsequent multi-quarter forecasting.

These results represent preliminary model performance on a single holdout split.

**Output:** `day3_forecasting_models.ipynb`

### Day 4 – Multi-Quarter Cloud Spending Forecasting

The fourth stage focused on generating future cloud spending predictions using the selected Prophet model.

The model was retrained using all 92 historical observations.

Forecasting period:

- Start Date: 1 October 2026
- End Date: 30 June 2027
- Total Forecast Horizon: 273 Days

The forecasting period covers:

- Q4 2026
- Q1 2027
- Q2 2027

#### Quarterly Spending Forecast

| Quarter | Projected Spending |
|---|---:|
| Q4 2026 | $198,056.62 |
| Q1 2027 | $226,755.84 |
| Q2 2027 | $262,855.77 |
| **Total** | **$687,668.23** |

#### Monthly Run Rate

| Quarter | Monthly Run Rate |
|---|---:|
| Q4 2026 | $65,530.93 |
| Q1 2027 | $76,693.88 |
| Q2 2027 | $87,926.55 |

The monthly run rate was estimated using average daily projected spending multiplied by 30.44.

The annualized run rate was calculated using average daily projected spending multiplied by 365.

#### Visualizations Developed

- Historical and Multi-Quarter Cloud Spending Forecast
- Projected Cumulative Cloud Spending
- Actual vs Predicted Cloud Spending

Model performance was also evaluated using the same chronological holdout approach used during Day 3.

**Output files:**

- `multi_quarter_daily_forecast.csv`
- `quarterly_spending_forecast.csv`

### Day 5 – Automated Threshold Alerting

The fifth stage focused on identifying unusual cloud spending increases and potentially unnecessary cloud expenditure.

#### A. Spending Threshold Detection

A rolling 7-day historical average and standard deviation were used to calculate spending thresholds.

The original alert conditions were:

- Current daily spending greater than the rolling average plus two standard deviations.
- Current daily spending greater than 125% of the rolling average.

When both conditions were satisfied, an unusual spending alert was generated.

Alert severity was classified using the percentage increase:

- HIGH: Increase of 100% or more.
- MEDIUM: Increase below 100% that satisfies the alert conditions.

#### B. Potential Runaway Workload Detection

Service-level daily spending was analysed to identify unusual increases.

A service-level baseline was calculated using the previous seven observations, with a minimum of three observations.

A potential runaway workload alert was generated when daily service spending exceeded 150% of its historical baseline.

These alerts identify potential spending anomalies and do not confirm actual runaway SQL queries because individual query execution logs were not available.

#### C. Potential Orphaned Resource Identification

Resource-level billing metadata was analysed using:

- Resource ID
- Provider Name
- Service Name
- Total Billed Cost
- Pricing Quantity
- Charge Frequency

Resources with positive billed costs but zero recorded usage quantity, and certain zero-cost billing records, were flagged for further investigation.

Missing resource IDs were also identified during the analysis.

These records are potential investigation candidates rather than confirmed orphaned cloud assets.

#### Output Files

- `spending_threshold_alerts.csv`
- `runaway_workload_alerts.csv`
- `orphaned_resource_candidates.csv`

### Day 6 – Model Validation and Integration

The sixth stage focused on validating forecasting results, testing alert conditions, and preparing integration with what-if cost optimization simulations.

Activities performed:

1. Revalidated ARIMA and Prophet models using historical data.
2. Compared MAE, RMSE, and MAPE.
3. Reviewed historical spending alerts.
4. Tested different spending threshold configurations.
5. Simulated normal, moderate, high, and severe spending increases.
6. Evaluated alert sensitivity.
7. Prepared a shared forecasting baseline dataset for integration.

#### Threshold Configurations Tested

| Configuration | Standard Deviation Multiplier | Percentage Multiplier |
|---|---:|---:|
| Original | 2.0 | 1.25 |
| Moderate | 2.5 | 1.30 |
| Strict | 3.0 | 1.40 |

The different configurations were compared to understand how threshold sensitivity affects the number of generated alerts.

#### Spending Scenarios

The alerting mechanism was tested against:

- Normal Spending
- Moderate Increase
- High Increase
- Severe Increase

#### Integration with What-If Simulations

A shared forecasting baseline dataset was prepared for integration with Taeyun's cloud cost optimization simulations.

The shared dataset includes:

- Forecast Date
- Baseline Forecast Cost
- Lower Estimate
- Upper Estimate
- Quarter

The dataset enables the optimization module to compare baseline projected expenditure with alternative cost optimization scenarios.

**Output files:**

- `forecast_baseline_for_scenarios.csv`
- `model_validation_results.csv`
- `threshold_sensitivity_results.csv`
- `spending_scenario_validation.csv`

---

## 6. Key Project Findings

The major findings from the forecasting and alerting module are:

1. Historical cloud spending varies significantly across providers and services.
2. AWS represents the largest portion of total billed expenditure in the analysed dataset.
3. One-time commitment charges can significantly influence monthly billing totals.
4. Prophet performed better than ARIMA on the selected historical holdout evaluation.
5. The multi-quarter forecast indicates an increasing projected spending trend across the forecasted quarters.
6. Rolling statistical thresholds provide a mechanism for identifying unusual spending increases.
7. Service-level spending analysis can help identify potentially unusual workload expenditure.
8. Billing metadata can highlight resources that require further investigation.
9. Forecasting outputs can be shared with what-if optimization simulations to support cloud cost planning.

---

## 7. Limitations and Assumptions

The following limitations should be considered while interpreting the results:

- Historical billing data covers only three months.
- Nine-month forecasting results are indicative projections based on limited historical observations.
- The forecasting series excludes one-time charges and monthly recurring charges.
- Forecast accuracy may change as additional historical billing data becomes available.
- Historical holdout performance does not guarantee future forecasting accuracy.
- Individual SQL query execution logs were not available for direct runaway query detection.
- Cloud inventory and utilization metadata were not available to confirm orphaned resources.
- Actual budget utilization cannot be calculated without an approved budget amount.
- Daily forecast uncertainty estimates should not be interpreted as statistically calibrated quarterly confidence intervals.
- Spending alerts require operational investigation before being classified as genuine incidents or false positives.

---

## 8. Conclusion

The forecasting and automated alerting module provides an analytical approach to monitoring and understanding multi-cloud expenditure.

By combining historical billing analysis, ARIMA and Prophet forecasting, multi-quarter spending projections, and automated threshold-based alerts, the module helps identify unusual spending patterns and estimate future cloud expenditure.

The integration-ready forecasting baseline also provides a foundation for combining projected spending with what-if cost optimization simulations.

Overall, this module supports better cloud cost visibility, expenditure planning, anomaly investigation, and FinOps decision-making.

---

## 9. Project Deliverables

The major deliverables developed during this contribution include:

| Deliverable | Description |
|---|---|
| Historical Spending Dataset | Prepared historical daily billing data |
| Exploratory Data Analysis | Provider, service, resource, and time-based analysis |
| Forecasting Models | ARIMA and Prophet |
| Multi-Quarter Forecast | Future cloud spending projections |
| Spending Threshold Alerts | Unusual spending detection |
| Runaway Workload Alerts | Service-level spending anomaly detection |
| Orphaned Resource Candidates | Potential unnecessary resource spending identification |
| Model Validation | Forecasting performance and threshold sensitivity evaluation |
| Scenario Validation | Simulated spending increase testing |
| Integration Dataset | Shared forecast baseline for what-if simulations |
| Documentation | Project methodology, findings, and limitations |

---

## 10. Repository Structure

The project repository contains the following major components:

```text
Real-Time-Multi-Cloud-FinOps-Infrastructure-Unit-Economics-Engine/
│
├── data/
│   ├── historical_cloud_spending.csv
│   ├── Service_wise_spending.csv
│   ├── Monthly_Service_wise_spending.csv
│   ├── Resource_wise_spending.csv
│   ├── multi_quarter_daily_forecast.csv
│   ├── quarterly_spending_forecast.csv
│   ├── spending_threshold_alerts.csv
│   ├── runaway_workload_alerts.csv
│   ├── orphaned_resource_candidates.csv
│   ├── forecast_baseline_for_scenarios.csv
│   ├── model_validation_results.csv
│   ├── threshold_sensitivity_results.csv
│   └── spending_scenario_validation.csv
│
├── day1_forecasting_eda.ipynb
├── day2_exploratory_time_series_analysis.ipynb
├── day3_forecasting_models.ipynb
├── day4_multi_quarter_forecasting.ipynb
├── day5_automated_threshold_alerting.ipynb
├── day6_model_validation_integration.ipynb
├── day7_final_testing_documentation.ipynb
│
└── PROJECT_DOCUMENTATION.md
```
