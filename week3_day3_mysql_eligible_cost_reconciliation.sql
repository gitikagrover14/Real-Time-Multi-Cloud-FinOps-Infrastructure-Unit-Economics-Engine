-- Week 3 Day 3: read-only MySQL 8+ verification queries for Gitika.
-- No schema/table modifications; run on actual stg_focus_billing *after* verifying one-time CSV import.
-- Do not run these queries as a substitute for the Python scenario model.
USE multi_cloud_finops;

-- Expected: 4,433 rows if staging has been loaded exactly once.
SELECT COUNT(*) AS staging_rows FROM stg_focus_billing;

-- Reference eligible cohort totals (USD, Q3 2026):
-- AWS: List proxy 46950.00, Used+Unused EffectiveCost 37720.00, cash Purchase 149650.00.
-- Microsoft: List proxy 5086.68, Used+Unused EffectiveCost 3069.00, cash Purchase 3069.00.
SELECT
  ProviderName,
  SUM(CASE WHEN ChargeCategory = 'Usage' AND CommitmentDiscountStatus = 'Used' THEN 1 ELSE 0 END) AS used_rows,
  SUM(CASE WHEN ChargeCategory = 'Usage' AND CommitmentDiscountStatus = 'Unused' THEN 1 ELSE 0 END) AS unused_rows,
  SUM(CASE WHEN ChargeCategory = 'Usage' AND CommitmentDiscountStatus = 'Used'
           THEN CAST(NULLIF(ListCost, '') AS DECIMAL(18,2)) ELSE 0 END) AS eligible_list_proxy_usd,
  SUM(CASE WHEN ChargeCategory = 'Usage' AND CommitmentDiscountStatus IN ('Used','Unused')
           THEN CAST(NULLIF(EffectiveCost, '') AS DECIMAL(18,2)) ELSE 0 END) AS fixed_commitment_q3_usd,
  SUM(CASE WHEN ChargeCategory = 'Usage' AND CommitmentDiscountStatus = 'Unused'
           THEN CAST(NULLIF(EffectiveCost, '') AS DECIMAL(18,2)) ELSE 0 END) AS historical_unused_q3_usd,
  SUM(CASE WHEN ChargeCategory = 'Purchase' AND CommitmentDiscountId IS NOT NULL AND CommitmentDiscountId <> ''
           THEN CAST(NULLIF(BilledCost, '') AS DECIMAL(18,2)) ELSE 0 END) AS commitment_purchase_cash_usd
FROM stg_focus_billing
WHERE ProviderName IN ('AWS', 'Microsoft')
GROUP BY ProviderName;

-- Eligible daily ListCost proxy; use to reconcile simulated provider capacity proxies.
-- Expected MAX AWS 569.48 and Microsoft 55.29.
WITH daily_used AS (
  SELECT ProviderName, LEFT(ChargePeriodStart, 10) AS usage_date,
         SUM(CAST(NULLIF(ListCost, '') AS DECIMAL(18,2))) AS daily_eligible_list_usd
  FROM stg_focus_billing
  WHERE ProviderName IN ('AWS','Microsoft')
    AND ChargeCategory='Usage'
    AND CommitmentDiscountStatus='Used'
  GROUP BY ProviderName, LEFT(ChargePeriodStart, 10)
)
SELECT ProviderName, COUNT(*) AS observed_days,
       MAX(daily_eligible_list_usd) AS synthetic_daily_capacity_proxy_usd
FROM daily_used
GROUP BY ProviderName;
