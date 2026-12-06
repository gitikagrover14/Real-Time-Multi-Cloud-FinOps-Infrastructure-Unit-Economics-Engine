# Week 4 – Day 1: FinOps Data Review

## Objective
Review the existing FinOps warehouse and previously generated analytical outputs, identify dashboard-ready metrics, and document data-model and integration dependencies for the Power BI dashboard.

## 1. Warehouse overview

| Object | Verified details |
|---|---|
| Database | `multi_cloud_finops` |
| Source table | `stg_focus_billing` |
| Staging table | `stg_billing` — 4,433 rows |
| Fact table | `dbt_fact_spend` — 4,433 rows |
| Service dimension | `dbt_dim_service` — 28 rows |
| Tenant dimension | `dbt_dim_tenant` — 10 rows |
| Region dimension | `dbt_dim_region` — 8 rows |
| Historical period | 2026-07-01 to 2026-09-30 (92 days) |

### Fact table fields

The verified fact table schema includes:
- Keys: `Spend_ID`, `Service_ID`, `Tenant_ID`, `Region_Key`
- Dates: `ChargePeriodStart`, `ChargePeriodEnd`, `BillingPeriodStart`, `BillingPeriodEnd`
- Charge details: `ChargeCategory`, `ChargeFrequency`, `BillingCurrency`
- Cost measures: `ListCost`, `ContractedCost`, `BilledCost`, `EffectiveCost`
- Usage/resource details: `PricingQuantity`, `PricingUnit`, `ResourceId`, `Tags`
- Commitment/credits: `CommitmentDiscountId`, `CommitmentDiscountCategory`, `CommitmentDiscountStatus`, `x_Credits`

Note: the region key is named `Region_Key` (not `region_id`).

## 2. Historical spending findings

Provider-level summary:
| Provider | Records | Services | Billed cost (USD) | Effective cost (USD) |
|---|---:|---:|---:|---:|
| AWS | 2,675 | 13 | 251,040.07 | 139,110.07 |
| Google Cloud | 831 | 7 | 45,349.27 | 38,487.91 |
| Microsoft | 927 | 8 | 36,289.49 | 36,289.49 |
| **Total** | **4,433** | — | **332,678.83** | **213,887.47** |

Important interpretation notes:
- July billed spend is heavily affected by a one-time AWS Savings Plans charge of $149,650 (effective cost $3,917). Separate this from recurring operational spend in trend visuals.
- A daily billed-spend increase was observed from September 13–18, reaching $5,011.46 on September 18. This is a spike candidate; its cause has not been established.
- The daily historical export contains 92 rows and these columns: `billing_date`, `total_records`, `daily_billed_cost`, `daily_effective_cost`, `usage_billed_cost`, `daily_recurring_billed_cost`.
- Reported daily-series billed total is $159,283.41 and daily-series effective total is $193,211.05. These differ from provider-level totals because the daily series applies charge-frequency handling. Do not mix these totals without explaining the different calculation scope.

## 3. Forecasting outputs

Files generated previously:
- `multi_quarter_daily_forecast.csv` — 273 daily forecast rows, 2026-10-01 through 2027-06-30.
- `quarterly_spending_forecast.csv`

Quarterly forecast:
| Quarter | Forecast spend (USD) |
|---|---:|
| Q4 2026 | 198,056.62 |
| Q1 2027 | 226,755.84 |
| Q2 2027 | 262,855.77 |
| **Total** | **687,668.23** |

Chronological holdout model validation:
| Model | MAE (USD) | RMSE (USD) | MAPE |
|---|---:|---:|---:|
| ARIMA(1,1,1) | 473.25 | 967.05 | 15.05% |
| Prophet | 400.82 | 938.53 | 11.11% |

These results are from one 19-day holdout period and should be described as preliminary validation, not proof that one model will always outperform the other.

## 4. Alerting outputs and caveats

Previously generated files:
- `spending_threshold_alerts.csv`
- `runaway_workload_alerts.csv`
- `orphaned_resource_candidates.csv`

Known methodology:
- Spending threshold alerts use a rolling 7-day average plus 2 standard deviations, with a minimum 25% increase condition. HIGH severity is assigned at an increase of 100% or more; otherwise MEDIUM.
- Runaway workload alerts compare service-level usage-based spend with the preceding 7 observations (minimum 3); increases above 150% of baseline are flagged. This is a billing-based proxy, not actual SQL/query telemetry.
- Orphaned resource results are candidates based on billing/resource metadata, not confirmed unused assets.

The exact row counts and full schemas of these three alert CSVs have not yet been verified in this review. Inspect them before loading into Power BI.

## 5. Dashboard scope

The planned report contains five pages:
1. Executive Overview
2. Tenant Analysis
3. Service Analysis
4. Resource Analysis
5. Forecasting & Alerts

The detailed KPI list and page-level structure are provided in the companion files:
- `WEEK4_DAY1_DASHBOARD_KPI_REQUIREMENTS.csv`
- `WEEK4_DAY1_DASHBOARD_STRUCTURE.md`

## 6. Data-model and integration considerations

- Use `dbt_fact_spend` as the central fact table and connect dimensions using the actual keys.
- Confirm provider/service attributes in `dbt_dim_service` before finalizing provider-level relationships.
- Use `ChargePeriodStart` consistently for charge-date analysis; keep billing-period analysis distinct where required.
- Distinguish usage-based, recurring, and one-time charges to avoid misleading daily trends.
- Department-to-cost-center mappings and RLS roles depend on coordination with Taeyun; their presence in the warehouse is not yet verified.
- Do not show budget utilization until an approved budget source is available.
- Do not label orphan candidates as confirmed waste or runaway workload billing proxies as actual query-level workload events.

## 7. Pending verification

1. Record the latest SQL validation outputs for distinct tenant/service/region/resource keys and null counts.
2. Confirm exact provider and service columns in `dbt_dim_service`.
3. Inspect alert CSVs for exact row counts, column names, and data types.
4. Confirm department-to-cost-center mapping and RLS requirements with Taeyun.

## Day 1 outcome

The warehouse review, available historical and forecasting findings, dashboard scope, core KPI categories, and key data limitations have been documented. Dashboard development can proceed with the confirmed fields, while the pending checks should be completed before finalizing relationships and alert visuals.
