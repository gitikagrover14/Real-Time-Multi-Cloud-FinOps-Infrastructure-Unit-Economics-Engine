-- Week 3 Day 4: optional READ-ONLY checks in Gitika's MySQL warehouse.
-- No tables are created, updated, deleted, or replaced.
-- This is NOT a direct execution of the Python dynamic-scaling model.
-- Source table assumed from existing team repository: multi_cloud_finops.stg_focus_billing
USE multi_cloud_finops;

-- 1) Scope and the FOCUS synthetic dataset calendar.
SELECT COUNT(*) AS billing_rows,
       COUNT(DISTINCT LEFT(ChargePeriodStart, 10)) AS billing_days,
       MIN(LEFT(ChargePeriodStart, 10)) AS first_billing_date,
       MAX(LEFT(ChargePeriodStart, 10)) AS last_billing_date
FROM stg_focus_billing;

-- 2) Commitment-matched covered and unused usage, by provider.
SELECT ProviderName,
       SUM(CASE WHEN ChargeCategory = 'Usage' AND CommitmentDiscountStatus = 'Used'
                THEN CAST(NULLIF(ListCost, '') AS DECIMAL(18,2)) ELSE 0 END) AS covered_usage_list_proxy,
       SUM(CASE WHEN ChargeCategory = 'Usage'
                     AND CommitmentDiscountStatus IN ('Used','Unused')
                THEN CAST(NULLIF(EffectiveCost, '') AS DECIMAL(18,2)) ELSE 0 END) AS amortized_q3_commitment,
       SUM(CASE WHEN ChargeCategory = 'Usage' AND CommitmentDiscountStatus = 'Unused'
                THEN CAST(NULLIF(EffectiveCost, '') AS DECIMAL(18,2)) ELSE 0 END) AS unused_commitment_effective
FROM stg_focus_billing
WHERE ProviderName IN ('AWS','Microsoft')
GROUP BY ProviderName
ORDER BY ProviderName;

-- 3) Source daily demand proxies for the same matched cohort as Day 3.
-- Day 4's capacity unit is a USD/day covered-usage ListCost proxy, NOT instance counts.
SELECT ProviderName, LEFT(ChargePeriodStart,10) AS usage_date,
       SUM(CASE WHEN ChargeCategory = 'Usage' AND CommitmentDiscountStatus = 'Used'
           THEN CAST(NULLIF(ListCost,'') AS DECIMAL(18,2)) ELSE 0 END) AS eligible_on_demand_list_proxy
FROM stg_focus_billing
WHERE ProviderName IN ('AWS','Microsoft')
GROUP BY ProviderName, LEFT(ChargePeriodStart,10)
ORDER BY ProviderName, usage_date;

-- Note: the Day 4 scenarios are hypothetical and include 14-day calibration,
-- 78-day evaluation, emergency premiums and switching overhead. Their modeled
-- totals will NOT equal these original raw 92-day source totals.
