-- Week 4 Day 6 — READ-ONLY, for Gitika to execute in the real MySQL warehouse.
-- This file has NOT been executed against Gitika's database.
-- Do NOT modify live fact/dimension data. Compare results with source CSV.

USE multi_cloud_finops;

-- (1) Basic integrity: expected 4,433 rows if the fact has been populated correctly.
SELECT COUNT(*) AS fact_rows,
       ROUND(SUM(BilledCost), 2) AS billed_cost_all_categories_usd,
       ROUND(SUM(EffectiveCost), 2) AS effective_cost_all_categories_usd,
       ROUND(SUM(ListCost), 2) AS list_cost_all_categories_usd
FROM dbt_fact_spend;
-- Expected from CSV: 4433 / 332678.83 / 213887.47 / 384715.51.
-- If these disagree, investigate integration and filters; don't claim success.

-- (2) Charge accounting / category bridge, do not mix accrual and purchase cash.
SELECT ChargeCategory, COUNT(*) AS rows_in_category,
       ROUND(SUM(BilledCost), 2) AS billed_usd,
       ROUND(SUM(EffectiveCost), 2) AS effective_usd
FROM dbt_fact_spend
GROUP BY ChargeCategory
ORDER BY ChargeCategory;

-- (3) Resource attribution exclusions relevant to service and resource unit economics.
SELECT
  SUM(CASE WHEN ResourceId IS NULL OR TRIM(ResourceId) = '' THEN 1 ELSE 0 END) AS missing_resource_rows,
  ROUND(SUM(CASE WHEN ResourceId IS NULL OR TRIM(ResourceId) = '' THEN EffectiveCost ELSE 0 END), 2) AS unidentified_resource_effective_cost_usd
FROM dbt_fact_spend;
-- CSV expected: 333 rows / 38597.49 effective cost.

-- (4) Dim/fact totals by provider; only safe after approved relationship verification.
SELECT ds.ProviderName, COUNT(*) AS records,
       ROUND(SUM(f.BilledCost), 2) AS billed_usd,
       ROUND(SUM(f.EffectiveCost), 2) AS effective_usd
FROM dbt_fact_spend f
JOIN dbt_dim_service ds ON f.Service_ID = ds.Service_ID
GROUP BY ds.ProviderName
ORDER BY ds.ProviderName;

-- These checks DO NOT implement RLS. Never expose unrestricted totals to a Viewer
-- through disconnected scenario CSV tables or globally aggregated Power BI visuals.
