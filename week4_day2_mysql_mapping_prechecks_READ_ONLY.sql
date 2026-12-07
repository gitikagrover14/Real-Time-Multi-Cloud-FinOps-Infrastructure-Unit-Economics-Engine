-- Week 4 Day 2: read-only warehouse prechecks for Gitika to execute in MySQL.
-- Test result values should be captured before the Power BI role is activated.
USE multi_cloud_finops;

-- A. Confirm original granularity and aggregate measures.
SELECT COUNT(*) AS SourceRows, COUNT(DISTINCT Spend_ID) AS UniqueSpendIDs,
       SUM(BilledCost) AS TotalBilledCostUSD,
       SUM(EffectiveCost) AS TotalEffectiveCostUSD
FROM dbt_fact_spend;
-- Expected for supplied dataset: 4433 rows, billed 332678.83, effective 213887.47.

-- B. Confirm left joins to PK dimensions do not drop or multiply billing rows.
SELECT COUNT(*) AS JoinedRows,
       COUNT(DISTINCT f.Spend_ID) AS DistinctSpendIDs,
       SUM(ds.Service_ID IS NULL) AS UnmatchedServiceIDs,
       SUM(dt.Tenant_ID IS NULL) AS UnmatchedTenantIDs
FROM dbt_fact_spend f
LEFT JOIN dbt_dim_service ds ON f.Service_ID = ds.Service_ID
LEFT JOIN dbt_dim_tenant dt ON f.Tenant_ID = dt.Tenant_ID;
-- JoinedRows must equal 4433; each unmatched identifier needs review/deny handling.

-- C. Check validity of JSON cost-allocation tags in fact records.
SELECT
    SUM(COALESCE(JSON_VALID(Tags), 0) = 0) AS MissingOrInvalidTagJSON,
    COUNT(*) AS TotalFactRows
FROM dbt_fact_spend;
-- Do not infer department ownership from tag values alone.

-- D. Verify per-cost-center row counts and financial totals in Power BI
-- AFTER the READ-ONLY query has been imported as FactSpend_Secured:
-- SUM(FactSpend_Secured[BilledCost]) and SUM(FactSpend_Secured[EffectiveCost])
-- must match baseline when viewed as the unrestricted model owner.
-- A Viewer with no approved grants must see ZERO financial fact rows.
