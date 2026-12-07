-- Week 4 Day 2 | Power BI source query preview (READ-ONLY; not deployed)
-- SQL dialect: MySQL 8.0+. Source table aliases match Gitika's repo.
-- Execute only after verifying table names in Gitika's deployed warehouse.
-- Important: returns ALL 4,433 records, with a CostCenterKey for Power BI RLS.
-- No permissions are granted by this query. It is not a standalone security barrier.
-- Requires the separate Dim_CostCenter / UserCostCenterAccess DAX role.
-- This query is intended to REPLACE the fact imported into the restricted model.

WITH SourceFact AS (
  SELECT
    f.*,
    ds.ProviderName AS RLS_ProviderName,
    dt.BillingAccountId AS RLS_BillingAccountId,
    dt.SubAccountId AS RLS_SubAccountId,
    CASE WHEN JSON_VALID(f.Tags) = 1 THEN
      CASE WHEN JSON_TYPE(JSON_EXTRACT(f.Tags, '$.team')) = 'STRING'
        THEN NULLIF(LOWER(TRIM(JSON_UNQUOTE(JSON_EXTRACT(f.Tags, '$.team')))), '')
      END
    END AS RLS_TeamTag,
    CASE WHEN JSON_VALID(f.Tags) = 1 THEN
      CASE WHEN JSON_TYPE(JSON_EXTRACT(f.Tags, '$.env')) = 'STRING'
        THEN NULLIF(LOWER(TRIM(JSON_UNQUOTE(JSON_EXTRACT(f.Tags, '$.env')))), '')
      END
    END AS RLS_EnvironmentTag
  FROM multi_cloud_finops.dbt_fact_spend f
  LEFT JOIN multi_cloud_finops.dbt_dim_service ds ON f.Service_ID = ds.Service_ID
  LEFT JOIN multi_cloud_finops.dbt_dim_tenant dt ON f.Tenant_ID = dt.Tenant_ID
)
SELECT
  sf.*,
  CASE
    WHEN sf.RLS_TeamTag IS NULL OR sf.RLS_EnvironmentTag IS NULL
      OR NULLIF(TRIM(sf.RLS_ProviderName), '') IS NULL
      OR NULLIF(TRIM(sf.RLS_BillingAccountId), '') IS NULL
      OR LOCATE('|', COALESCE(sf.RLS_ProviderName, '')) > 0
      OR LOCATE('|', COALESCE(sf.RLS_BillingAccountId, '')) > 0
      OR LOCATE('|', COALESCE(sf.RLS_SubAccountId, '')) > 0
      OR LOCATE('|', COALESCE(sf.RLS_TeamTag, '')) > 0
      THEN 'CC_UNALLOCATED'
    ELSE CONCAT(
      'CC_', UPPER(LEFT(SHA2(CONCAT(
        LOWER(TRIM(sf.RLS_ProviderName)), '|',
        LOWER(TRIM(sf.RLS_BillingAccountId)), '|',
        LOWER(TRIM(COALESCE(sf.RLS_SubAccountId, ''))), '|',
        sf.RLS_TeamTag
      ), 256), 12))
    )
  END AS CostCenterKey
FROM SourceFact sf;

-- Explanatory only: Source CSV row numbers are NOT Spend_IDs.
-- Do not join the offline row audit by ordinal to this fact table.
