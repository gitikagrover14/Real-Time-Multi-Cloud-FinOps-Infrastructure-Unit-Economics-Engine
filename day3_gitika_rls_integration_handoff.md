# Week 4 Day 3 — Handoff to Gitika (Power BI access control)

## Ready to integrate

1. `powerbi/week4_day3_dynamic_rls_ROLE_FILTER.dax` — proposed **single role**, `FinOps_CostCenter_Viewer`, filtered on `Dim_CostCenter`.
2. `powerbi/week4_day3_powerbi_security_deployment_guide.md` — model relationships, typed columns, deployment controls, and Viewer test scenarios.
3. `outputs/taeyun/week4/day3_rbac_role_matrix.csv` — financial user-role permissions without bypass.
4. `outputs/taeyun/week4/day3_user_entitlements_AWAITING_APPROVAL.csv` — **empty** approved user entitlement template. Do not auto-fill.
5. `outputs/taeyun/week4/day3_offline_security_acceptance_results.csv` — 16 synthetic local test results, including cross-scope isolation and default deny.
6. `sql/week4_day3_mysql_rls_preflight_READ_ONLY.sql` — read-only queries to verify existing warehouse shape; not executed on your MySQL instance.
7. `outputs/taeyun/week4/day3_security_surface_inventory.csv` — tables and visualizations to protect or exclude in the scoped model.

## Required decisions / integration blockers

- **Cost-center ownership:** 15 proposed scopes are only tag-derived. No approved departments yet; you should not turn `IsProductionApproved` TRUE without Finance/business-owner sign-off.
- **Actual user access:** no real employee UPNs or grants are provided, and no people were invented in the handoff.
- **Fact enrichment:** use the original Day 2 SQL query to calculate a cost-center key using the actual `Spend_ID`. Never join a local billing-row ordinal to a warehouse fact key.
- **Model security:** confirm `Dim_CostCenter[CostCenterKey]` -> `FactSpend_Secured[CostCenterKey]` active 1:* single direction. Keep `UserCostCenterAccess` disconnected.
- **Remove bypasses:** `dbt_fact_spend`, service/resource aggregates and unscoped forecast/alert CSVs can expose otherwise restricted financial data. Separate or secure them before releasing a scoped viewer report.
- **Role testing:** Power BI workspace **Viewer** users should be used for final acceptance. Workspace Admin/Member/Contributor tests are not RLS evidence.
- **No policy is live:** The DAX and Python mock policy were not installed in the current GitHub PBIX and were not tested in Power BI.

## Suggested next joint action

During Day 4, review approved cost-center owners, create real user grants through an authorized data-owner process, import the secured fact and permission tables, paste the DAX into a single scoped role, and test the dashboard using actual authorized and unauthorized Viewer accounts.

**Expected current behavior if loaded with provided UNAPPROVED mappings and EMPTY grants:** zero visible financial records for every ordinary scoped viewer. This is intentional and correct.
