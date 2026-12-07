# Week 4, Day 2 — Cost-Center Mapping Development

**Project:** Real-Time Multi-Cloud FinOps & Infrastructure Unit Economics Engine  
**Contributor:** Taeyun  
**Status:** Local mapping complete; business ownership and live Power BI RLS approval pending  
**Reviewed repository:** `gitikagrover14/Real-Time-Multi-Cloud-FinOps-Infrastructure-Unit-Economics-Engine`, `main`, 2026-12-07

## Objective and division of work

Gitika owns the Power BI executive dashboard and the connection to the MySQL/dbt warehouse. Taeyun's Week 4 Day 2 contribution is to define cost-center security scopes, connect the proposed cost centers to the original billing records, prepare model-ready lookup files, and ensure the cost-center structure can be used to protect tenant/service/resource views in Power BI. Activation and user provisioning are reserved for later days after authorized business approval.

## Source review

Gitika reports importing seven datasets into Power BI and has committed `MULTI_CLOUD_FINOPS_POWER_BI_DASHBOARD.pbix`. Her Day 1 documents identify `dbt_fact_spend`, `dbt_dim_tenant`, `dbt_dim_service`, `dbt_dim_region` and dashboard pages for Executive Overview, Tenant Analysis, Service Analysis, Resource Analysis, and Forecasting & Alerts. The PBIX binary and live semantic-model relationships were **not** opened or modified as part of this local work.

This contribution uses the **cleaned 2026 Q3 synthetic FOCUS dataset** generated in Week 1. It is an offline source with 4,433 billing rows and the same 26 source columns. The fact table in Gitika's MySQL warehouse should be connected by its actual `Spend_ID` and dimension foreign keys; an ordinal assigned to the CSV rows **must never** be assumed to equal MySQL `Spend_ID`.

## Day 2 measured results

| Measure | Confirmed local result |
|---|---:|
| Q3 billing records | 4,433 |
| Input columns | 26 |
| Valid team/environment tag records | 4,423 |
| Candidate cost-center scopes | 15 |
| Unique center dimension members | 16 (15 candidates plus deny-only unallocated) |
| Missing/unallocatable tag records | 10 |
| Unallocated billed/effective cost | $16,665.74 / $16,665.74 |
| All-source billed cost | $332,678.83 |
| All-source effective cost | $213,887.47 |
| Scope-attributed billed cost (not yet ownership-approved) | $316,013.09 |
| Scope-attributed effective cost (not yet ownership-approved) | $197,221.73 |
| Approved department owners | 0 |
| Live/production user grants | 0 |

**Important:** A valid tag supports identifying a *candidate* security scope, not an actual corporate department. There is no authoritative department ownership or actual user assignment file in the source materials. The 15 scopes are unapproved. No user has been granted access.

## Mapping logic

1. Parse the `Tags` JSON object and require nonblank string values for both `team` and `env`.
2. Normalize provider, billing account ID, subaccount ID and team to lowercase and trim surrounding whitespace.
3. For each valid record, create a deterministic `CostCenterKey` from the exact four-part scope:

   `ProviderName | BillingAccountId | SubAccountId | TeamTag`

   Calculate SHA-256 of that lowercase delimiter-separated string, take its first 12 hexadecimal characters, uppercase them and prefix `CC_`.
4. If the tag is absent/invalid, account or provider is missing, or identifier contains an unsafe delimiter, assign `CC_UNALLOCATED` and block scoped access pending finance review.
5. Create one unique `Dim_CostCenter` member for each proposed key, and one additional deny-only unallocated member. Do **not** treat the four different unattributed source scopes as four different cost-center dimension members with the same primary key.
6. Export a row-level mapping for auditing. It retains a **local CSV row ordinal only**; an SQL Power BI source query uses the existing fact-to-dimension joins to reconstruct keys for `Spend_ID` without relying on row order.

The local engine preserves all records including tax/credit entries. No source totals were modified.

## Proposed table contract

| File/table | Grain | Intended use | Security status |
|---|---|---|---|
| `day2_scope_to_cost_center_PROPOSED.csv` | one valid tagged provider/account/subaccount/team scope | Business approval and source mapping reference | Pending ownership review |
| `day2_dim_cost_center_UNAPPROVED.csv` | one row per unique `CostCenterKey` | Power BI RLS dimension | All `IsProductionApproved = FALSE` |
| `day2_billing_row_mapping_AUDIT_ONLY.csv` | one local billing source record | Reconciliation and local tests, not warehouse relational key | Offline review only |
| `day2_unallocated_exceptions.csv` | one unattributed billing record | Exception review with Finance | All `CC_UNALLOCATED` |
| `day2_department_ownership_APPROVAL_TEMPLATE.csv` | one candidate scope | Actual business department approval process | Empty owner/approver identities |
| `day2_user_cost_center_access_EMPTY_TEMPLATE.csv` | one approved user-center entitlement | Later explicit RLS grants | Zero rows |

## Validation and controls

- **10/10 internal mapping assertions passed**, including record retention, distinct keys, cost preservation, missing-tag protections and default-deny behavior.
- **32/32 standalone tests passed**, including wrong-user access, cross-team isolation, cross-tenant isolation, inactive/unapproved/expired grants, and unallocated denial. These are **offline simulations**, not Power BI deployment or security certifications.
- The approved scope-to-department mapping and grant list have deliberately not been fabricated.
- Do not expose a parallel, unrestricted copy of `dbt_fact_spend`, materialized service/resource aggregates, raw forecast CSVs or alert CSVs in a department-scoped model without separate security planning. The security filter on one fact does **not** automatically protect unrelated imported tables.

## Handoff dependencies for Gitika

1. Confirm the actual names/data types of the seven tables imported into the PBIX and whether `dbt_fact_spend`, `dbt_dim_service`, `dbt_dim_tenant` exist as named in her Day 1 documentation.
2. Obtain Finance/business-owner approval of each candidate center-to-department mapping; only after approval can `IsProductionApproved` change to TRUE.
3. Confirm the employee identity-to-center access list. The template is intentionally empty.
4. If using a scoped Power BI semantic model, replace the raw fact import with the enriched `FactSpend_Secured` SQL query, then relate `Dim_CostCenter[CostCenterKey]` (1) to `FactSpend_Secured[CostCenterKey]` (*) with single-direction security propagation.
5. Keep `UserCostCenterAccess` disconnected from the fact; use the documented dynamic role on `Dim_CostCenter`.
6. Run SQL and Power BI cross-role acceptance tests. Report users must be Viewer-class users for RLS to apply.

## Conclusion

Day 2 data mapping and schema preparation are complete locally, including repeatable source-to-scope calculations and safe templates. **Real department mapping, user assignments and live Power BI RLS are not completed and must not be reported as deployed.** The next activity is Day 3 RBAC and RLS configuration after legitimate assignments are approved.
