-- Week 3 Day 2 — READ ONLY. To run inside Gitika's MySQL session after the raw
-- staging import. This cannot be considered verified until executed there.
-- The source contains synthetic FOCUS charges and source list-price proxies.
USE multi_cloud_finops;

-- (A) Confirm exact raw-source row and commitment-status counts.
SELECT
    ProviderName,
    ChargeCategory,
    COALESCE(NULLIF(CommitmentDiscountStatus,''), '(blank)') AS commitment_status,
    COUNT(*) AS billing_rows
FROM stg_focus_billing
WHERE ProviderName IN ('AWS', 'Microsoft')
GROUP BY ProviderName, ChargeCategory, commitment_status
ORDER BY ProviderName, ChargeCategory, commitment_status;

-- (B) Used-covered list-cost proxy vs. accrued Used+Unused commitment cost.
-- Avoid adding Purchase BilledCost to usage EffectiveCost (double counting).
SELECT
    ProviderName,
    ROUND(SUM(CASE WHEN ChargeCategory='Usage'
        AND CommitmentDiscountStatus='Used' AND NULLIF(CommitmentDiscountId,'') IS NOT NULL
        THEN CAST(NULLIF(ListCost,'') AS DECIMAL(18,2)) ELSE 0 END),2) AS covered_list_proxy,
    ROUND(SUM(CASE WHEN ChargeCategory='Usage'
        AND CommitmentDiscountStatus IN ('Used','Unused')
        AND NULLIF(CommitmentDiscountId,'') IS NOT NULL
        THEN CAST(NULLIF(EffectiveCost,'') AS DECIMAL(18,2)) ELSE 0 END),2) AS recognized_commitment_cost,
    ROUND(SUM(CASE WHEN ChargeCategory='Usage'
        AND CommitmentDiscountStatus='Unused'
        THEN CAST(NULLIF(EffectiveCost,'') AS DECIMAL(18,2)) ELSE 0 END),2) AS recognized_unused_cost,
    ROUND(SUM(CASE WHEN ChargeCategory='Purchase'
        AND NULLIF(CommitmentDiscountId,'') IS NOT NULL
        THEN CAST(NULLIF(BilledCost,'') AS DECIMAL(18,2)) ELSE 0 END),2) AS commitment_purchase_cash
FROM stg_focus_billing
WHERE ProviderName IN ('AWS','Microsoft')
GROUP BY ProviderName
ORDER BY ProviderName;
-- Expected AWS: 46950.00 | 37720.00 | 3917.00 | 149650.00
-- Expected Microsoft: 5086.68 | 3069.00 | 0.00 | 3069.00

-- (C) Reconcile quarter-level totals against raw billing and transformed fact.
-- Fact_Spend may omit a record if its dimension INNER JOINs fail, so compare.
SELECT COUNT(*) AS raw_count,
       ROUND(SUM(CAST(NULLIF(BilledCost,'') AS DECIMAL(18,2))),2) AS raw_billed,
       ROUND(SUM(CAST(NULLIF(EffectiveCost,'') AS DECIMAL(18,2))),2) AS raw_effective
FROM stg_focus_billing;
-- Expected 4433 / 332678.83 / 213887.47

SELECT COUNT(*) AS fact_count,
       ROUND(SUM(BilledCost),2) AS fact_billed,
       ROUND(SUM(EffectiveCost),2) AS fact_effective
FROM Fact_Spend;
-- Expected 4433 / 332678.83 / 213887.47 (only if fact fully loaded)
