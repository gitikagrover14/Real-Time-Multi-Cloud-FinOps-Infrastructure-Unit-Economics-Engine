-- PROPOSED, UNTESTED MySQL 8+ design: DO NOT RUN IN PRODUCTION WITHOUT REVIEW.
-- This is a reference for Day 2 integration with Power BI and must be reviewed
-- by Gitika for real warehouse schema, data types, and performance.
-- The hash matches the Python key: lowercase(trim(provider|billing|subaccount|team)).
-- Characters '|' in identifiers are rejected by the Python generator and must
-- also be ruled out in production source data before using this view.

USE multi_cloud_finops;

CREATE OR REPLACE VIEW vw_taeyun_proposed_secured_fact AS
WITH fact_enriched AS (
    SELECT
        f.*, ds.ProviderName, dt.BillingAccountId, dt.SubAccountId,
        CASE WHEN JSON_VALID(f.Tags) = 1
             THEN NULLIF(LOWER(TRIM(JSON_UNQUOTE(JSON_EXTRACT(f.Tags, '$.team')))), '')
             ELSE NULL
        END AS TeamTag
    FROM dbt_fact_spend f
    LEFT JOIN dbt_dim_service ds ON ds.Service_ID = f.Service_ID
    LEFT JOIN dbt_dim_tenant dt ON dt.Tenant_ID = f.Tenant_ID
)
SELECT
    fact_enriched.*,
    CASE
        WHEN ProviderName IS NULL OR BillingAccountId IS NULL OR TeamTag IS NULL
          THEN 'CC_UNALLOCATED'
        ELSE CONCAT('CC_', UPPER(LEFT(SHA2(CONCAT(
             LOWER(TRIM(ProviderName)), '|',
             LOWER(TRIM(BillingAccountId)), '|',
             LOWER(TRIM(COALESCE(SubAccountId, ''))), '|',
             LOWER(TRIM(TeamTag))
             ), 256), 12)))
    END AS CostCenterKey
FROM fact_enriched;

-- Once reviewed and deployed, compare keys with
-- outputs/taeyun/week4/day1_candidate_cost_center_mappings.csv.
-- Do NOT grant app viewers access to the underlying unrestricted fact table.
