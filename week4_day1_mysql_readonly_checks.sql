-- Week 4 Day 1 — read-only compatibility and mapping data checks
-- Target: Gitika's MySQL multi_cloud_finops DB; not executed in this package.
-- Run SELECT queries only; do not alter the production schema.
USE multi_cloud_finops;

-- 1) Confirm number of fact rows and amounts from the live dbt warehouse.
SELECT COUNT(*) AS fact_rows,
       ROUND(SUM(BilledCost), 2) AS billed_usd,
       ROUND(SUM(EffectiveCost), 2) AS effective_usd
FROM dbt_fact_spend;

-- 2) Confirm the dimension PKs have expected cardinalities and are unique.
SELECT COUNT(*) AS tenant_rows, COUNT(DISTINCT Tenant_ID) AS tenant_keys FROM dbt_dim_tenant;
SELECT COUNT(*) AS service_rows, COUNT(DISTINCT Service_ID) AS service_keys FROM dbt_dim_service;
SELECT COUNT(*) AS region_rows, COUNT(DISTINCT Region_Key) AS region_keys FROM dbt_dim_region;

-- 3) Discover tenant+team combinations (potential cost-center scopes).
-- Replace NULLs only for grouping display, not source records.
SELECT ds.ProviderName,
       dt.BillingAccountId,
       dt.SubAccountId,
       CASE WHEN JSON_VALID(f.Tags) = 1
            THEN NULLIF(LOWER(TRIM(JSON_UNQUOTE(JSON_EXTRACT(f.Tags, '$.team')))), '')
            ELSE NULL END AS TeamTag,
       COUNT(*) AS BillingRows,
       ROUND(SUM(f.BilledCost),2) AS BilledUSD,
       ROUND(SUM(f.EffectiveCost),2) AS EffectiveUSD
FROM dbt_fact_spend f
LEFT JOIN dbt_dim_service ds ON ds.Service_ID = f.Service_ID
LEFT JOIN dbt_dim_tenant dt ON dt.Tenant_ID = f.Tenant_ID
GROUP BY ds.ProviderName, dt.BillingAccountId, dt.SubAccountId, TeamTag
ORDER BY ds.ProviderName, dt.BillingAccountId, dt.SubAccountId, TeamTag;

-- 4) Missing or invalid tags and non-unique dimension match checks.
SELECT COUNT(*) AS UnallocatedRows,
       ROUND(SUM(f.BilledCost),2) AS UnallocatedBilledUSD,
       ROUND(SUM(f.EffectiveCost),2) AS UnallocatedEffectiveUSD
FROM dbt_fact_spend f
WHERE f.Tags IS NULL OR TRIM(f.Tags) = '' OR JSON_VALID(f.Tags) <> 1
   OR (CASE WHEN JSON_VALID(f.Tags)=1
            THEN NULLIF(TRIM(JSON_UNQUOTE(JSON_EXTRACT(f.Tags, '$.team'))), '')
            ELSE NULL END) IS NULL;

-- 5) Ensure no fact rows are lost through dimension joins; review any issues.
SELECT SUM(ds.Service_ID IS NULL) AS UnmappedService,
       SUM(dt.Tenant_ID IS NULL) AS UnmappedTenant,
       SUM(dr.Region_Key IS NULL) AS UnmappedRegion
FROM dbt_fact_spend f
LEFT JOIN dbt_dim_service ds ON ds.Service_ID=f.Service_ID
LEFT JOIN dbt_dim_tenant dt ON dt.Tenant_ID=f.Tenant_ID
LEFT JOIN dbt_dim_region dr ON dr.Region_Key=f.Region_Key;
