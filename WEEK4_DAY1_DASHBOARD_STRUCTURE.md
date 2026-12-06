# Week 4 – Day 1: Power BI Dashboard Structure

## Report objective
Build an interactive FinOps dashboard that helps stakeholders monitor cloud expenditure, understand tenant/service/resource cost drivers, review forecasts, and investigate automated billing alerts.

## Proposed report pages

### 1. Executive Overview
**Purpose:** Give decision-makers a consolidated view of cloud financial performance.

**Suggested visuals**
- KPI cards: Total Billed Cost, Total Effective Cost, Total List Cost (where meaningful), forecasted spend.
- Daily/weekly/monthly spending trend.
- Provider-wise cost distribution.
- Charge-frequency composition (Usage-Based, Recurring, One-Time).
- Alert summary by type/severity, once source schemas are verified.

**Suggested slicers:** Date, provider, tenant.

### 2. Tenant Analysis
**Purpose:** Compare cloud expenditure across tenants and identify major cost contributors.

**Suggested visuals**
- Tenant-wise billed and effective cost.
- Tenant spending trend over time.
- Tenant contribution/share of total spend.
- Tenant-to-service breakdown.
- Drill-through from tenant to its services and then resources.

**Suggested slicers:** Date, tenant, provider, service.

### 3. Service Analysis
**Purpose:** Identify high-cost services and understand their cost patterns.

**Suggested visuals**
- Service-wise billed/effective cost.
- Provider and service cost matrix.
- Service spending trend.
- Charge-frequency breakdown.
- Service-level alert indicators where supported by the alert data.

**Suggested slicers:** Date, provider, service, tenant.

### 4. Resource Analysis
**Purpose:** Support investigation of resource-level spending and potential waste.

**Suggested visuals**
- Resource-wise billed cost.
- Resource usage quantity, separated by pricing unit.
- Highest-cost resources.
- Orphan-resource candidate table with candidate status and supporting fields, if available.

**Suggested slicers:** Date, tenant, service, region, resource.

**Important:** Orphan-resource output contains candidates, not confirmed unused resources. Label it accordingly.

### 5. Forecasting & Alerts
**Purpose:** Present expected future spend and surface unusual billing patterns.

**Suggested visuals**
- Historical actual spend versus forecast.
- Quarterly forecast cards/chart.
- Forecast model validation table (MAE, RMSE, MAPE).
- Spending threshold alert table and severity distribution.
- Runaway-workload billing alert table.
- Alert trend over time, if timestamps are available.

**Important:** The runaway-workload detector uses service-level billing as a proxy; it is not based on actual query/SQL telemetry. Verify alert CSV schemas before importing.

## Data model proposal

- Central fact: `dbt_fact_spend`.
- Dimensions: `dbt_dim_tenant`, `dbt_dim_service`, `dbt_dim_region`.
- Join keys: `Tenant_ID`, `Service_ID`, `Region_Key` (confirm matching dimension key names and uniqueness).
- Date analysis: use the date portion of `ChargePeriodStart` as the primary charge date. Create a separate role-playing date relationship if billing-period reporting is required.
- Forecast and alert CSVs can be imported as separate tables after validating their schemas and date/key compatibility.

## Interaction and navigation

- Add report-level date/provider slicers where applicable.
- Enable drill-down: Tenant → Service → Resource ID, ensuring the relationships support the hierarchy.
- Add drill-through pages or tooltip pages for tenant, service, and resource details.
- Keep consistent cost definitions and currency formatting (historical billing data is USD).
- Distinguish one-time and recurring charges from usage-based charges in trend analysis.

## RLS and coordination dependencies

Coordinate with Taeyun to confirm:
- Department-to-cost-center mapping source and ownership.
- Required user roles and access boundaries.
- Whether the current tenant dimension can support the intended cost-center security model.
- Test users/role scenarios for validation.

Do not assume RLS can be implemented from the existing tenant data alone until the mapping and access rules are confirmed.

## KPI source
The companion file `WEEK4_DAY1_DASHBOARD_KPI_REQUIREMENTS.csv` lists proposed KPIs, calculations, source tables/files, and caveats.

## Items to confirm before finalizing the Power BI model
1. Exact provider and service columns in `dbt_dim_service`.
2. Exact alert CSV schemas and row counts.
3. Dimension key names and one-to-many relationship validity.
4. Department/cost-center mapping and RLS requirements.
5. Approved budget source, if budget utilization is expected.
