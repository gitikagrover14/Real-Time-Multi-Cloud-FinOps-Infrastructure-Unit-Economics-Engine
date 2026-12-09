-- Week 4 Day 3 | Read-only checks for Gitika's MySQL warehouse (NOT EXECUTED)
-- All MySQL identifiers based on Gitika's repository sources + Day 1 documentation.
-- Execute with a read-only database account; do not make DDL or user grants here.
USE multi_cloud_finops;

-- 1. Fact identity and reconciliation; expected 4,433 rows, no duplicate Spend_ID,
--    $332,678.83 billed and $213,887.47 effective.
SELECT COUNT(*) AS SourceRows,
       COUNT(DISTINCT Spend_ID) AS UniqueSpendIds,
       ROUND(SUM(BilledCost), 2) AS BilledUSD,
       ROUND(SUM(EffectiveCost), 2) AS EffectiveUSD
FROM dbt_fact_spend;

-- 2. Source keys must link to the expected dimensional entities before
--    the cost-center key is reconstructed using dim attributes.
SELECT COUNT(*) AS FactRows,
       SUM(s.Service_ID IS NULL) AS UnmatchedService,
       SUM(t.Tenant_ID IS NULL) AS UnmatchedTenant
FROM dbt_fact_spend f
LEFT JOIN dbt_dim_service s ON f.Service_ID = s.Service_ID
LEFT JOIN dbt_dim_tenant t ON f.Tenant_ID = t.Tenant_ID;

-- 3. Count JSON tag exceptions; expected local source count is 10.
-- Note: NULL or blank resource IDs are NOT automatically cost-center errors.
SELECT COUNT(*) AS TotalBillingRecords,
       SUM(CASE WHEN JSON_VALID(Tags) = 0 OR Tags IS NULL THEN 1
                WHEN NULLIF(TRIM(JSON_UNQUOTE(JSON_EXTRACT(Tags, '$.team'))),'') IS NULL
                  OR NULLIF(TRIM(JSON_UNQUOTE(JSON_EXTRACT(Tags, '$.env'))),'') IS NULL
                THEN 1 ELSE 0 END) AS InvalidOrMissingAllocationTags
FROM dbt_fact_spend;

-- 4. IMPORTANT: the enriched FactSpend_Secured query is provided in Day 2.
-- Do NOT join Day 2 CSV local row ordinals to Spend_ID.
-- Do NOT assume this SQL is a row-level security boundary by itself;
-- enforce the DAX role in the Power BI model and test as a Viewer.
