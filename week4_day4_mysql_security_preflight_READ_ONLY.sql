-- Week 4 Day 4: READ-ONLY preflight; run only in authorized MySQL environment.
-- These are prerequisites for RLS integration, NOT SQL-side user policies.
-- Assumes Gitika's Week 4 documented model object names and MySQL 8.0+.
-- It does not create, truncate, update, or grant access to any table.

-- 1) Fact row-count, unique warehouse primary key and monetary control totals.
SELECT COUNT(*) AS billing_rows,
       COUNT(DISTINCT Spend_ID) AS distinct_spend_ids,
       ROUND(SUM(BilledCost), 2) AS billed_usd,
       ROUND(SUM(EffectiveCost), 2) AS effective_usd,
       SUM(CASE WHEN Service_ID IS NULL THEN 1 ELSE 0 END) AS null_service_keys,
       SUM(CASE WHEN Tenant_ID IS NULL THEN 1 ELSE 0 END) AS null_tenant_keys,
       SUM(CASE WHEN Region_Key IS NULL THEN 1 ELSE 0 END) AS null_region_keys
FROM multi_cloud_finops.dbt_fact_spend;
-- Expected IF database is aligned to the verified offline dataset:
-- 4433 rows, 4433 distinct Spend_ID, billed 332678.83, effective 213887.47.
-- Missing FK cardinalities must be investigated, NOT filled with fake mappings.

-- 2) Fact -> dimension cardinality / unmatched keys. Verify before relationships.
SELECT
  COUNT(*) AS fact_rows,
  SUM(CASE WHEN ds.Service_ID IS NULL THEN 1 ELSE 0 END) AS missing_service_joins,
  SUM(CASE WHEN dt.Tenant_ID IS NULL THEN 1 ELSE 0 END) AS missing_tenant_joins,
  SUM(CASE WHEN dr.Region_Key IS NULL THEN 1 ELSE 0 END) AS missing_region_joins
FROM multi_cloud_finops.dbt_fact_spend f
LEFT JOIN multi_cloud_finops.dbt_dim_service ds ON f.Service_ID=ds.Service_ID
LEFT JOIN multi_cloud_finops.dbt_dim_tenant dt ON f.Tenant_ID=dt.Tenant_ID
LEFT JOIN multi_cloud_finops.dbt_dim_region dr ON f.Region_Key=dr.Region_Key;
-- If rows multiply because dimension keys are duplicated, check those first.

-- 3) Detect duplicate dimension surrogate keys.
SELECT 'service' AS dim_table, COUNT(*) AS total_rows, COUNT(DISTINCT Service_ID) AS unique_keys
FROM multi_cloud_finops.dbt_dim_service
UNION ALL
SELECT 'tenant', COUNT(*), COUNT(DISTINCT Tenant_ID)
FROM multi_cloud_finops.dbt_dim_tenant
UNION ALL
SELECT 'region', COUNT(*), COUNT(DISTINCT Region_Key)
FROM multi_cloud_finops.dbt_dim_region;

-- 4) Identify available, missing and malformed allocation tags on the live fact.
SELECT
  COUNT(*) AS total_rows,
  SUM(CASE WHEN Tags IS NULL OR TRIM(Tags)='' THEN 1 ELSE 0 END) AS blank_tags,
  SUM(CASE WHEN Tags IS NOT NULL AND TRIM(Tags)<>'' AND JSON_VALID(Tags)=0
           THEN 1 ELSE 0 END) AS invalid_json_tags,
  SUM(CASE WHEN JSON_VALID(Tags)=1 THEN
           CASE WHEN JSON_TYPE(JSON_EXTRACT(Tags, '$.team'))='STRING'
             AND NULLIF(TRIM(JSON_UNQUOTE(JSON_EXTRACT(Tags, '$.team'))),'') IS NOT NULL
             THEN 1 ELSE 0 END
           ELSE 0 END) AS records_with_team_tag
FROM multi_cloud_finops.dbt_fact_spend;

-- 5) Preview potential tenant/team sharing requiring cost-center-specific RLS.
SELECT ds.ProviderName, dt.BillingAccountId, COALESCE(dt.SubAccountId,'') AS SubAccountId,
       COUNT(DISTINCT CASE WHEN JSON_VALID(f.Tags)=1 THEN
           CASE WHEN JSON_TYPE(JSON_EXTRACT(f.Tags,'$.team'))='STRING'
             THEN LOWER(TRIM(JSON_UNQUOTE(JSON_EXTRACT(f.Tags,'$.team')))) END
           ELSE NULL END) AS distinct_teams,
       COUNT(*) AS fact_records
FROM multi_cloud_finops.dbt_fact_spend f
JOIN multi_cloud_finops.dbt_dim_service ds ON f.Service_ID=ds.Service_ID
JOIN multi_cloud_finops.dbt_dim_tenant dt ON f.Tenant_ID=dt.Tenant_ID
GROUP BY ds.ProviderName, dt.BillingAccountId, COALESCE(dt.SubAccountId,'')
HAVING distinct_teams>1;

-- NOT EXECUTED against live MySQL by Taeyun's local Day 4 package.
-- Do NOT promote any approved-center mapping merely because these queries pass.
