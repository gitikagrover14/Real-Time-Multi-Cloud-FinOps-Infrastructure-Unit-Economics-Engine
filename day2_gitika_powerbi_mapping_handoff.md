# Gitika handoff — Week 4 Day 2 Power BI cost-center mapping

**What is ready:** 15 proposed scoped keys, 16 unique `Dim_CostCenter` members, mapping across 4,433 input rows, 10 blocked unallocated exceptions, SQL import/query preview, RLS policy, and 32 passing local security and relationship tests.

**What is not ready:** business-approved department assignments, authenticated user grants, and live RLS activation. No Power BI file was modified by Taeyun.

## Step-by-step integration into the Power BI model

1. In Power BI Desktop, inspect the seven imported tables and note any imported duplicates of the financial fact or unit-economics summary tables. **Do not activate the role while unrestricted financial tables remain accessible to scoped viewers.**
2. Confirm `dbt_fact_spend` can be joined to `dbt_dim_service` using `Service_ID` and `dbt_dim_tenant` using `Tenant_ID`. These dimensions provide the provider/account IDs needed for the exact key.
3. Review `sql/week4_day2_secured_fact_query_READ_ONLY.sql` with the MySQL owner. It yields the full fact and a new `CostCenterKey` using the same normalized hashing specification as the offline CSV. The SQL has **not** been executed against Gitika's MySQL database.
4. Once its record count (4,433) and financial totals reconcile, import the enriched query as **`FactSpend_Secured`** in the scoped Power BI model. Do **not** join the 4,433-row offline audit to `Spend_ID`; local ordinals are unrelated to warehouse surrogate keys.
5. Import `day2_dim_cost_center_UNAPPROVED.csv` as `Dim_CostCenter`. Ensure `CostCenterKey` is **text**, `IsProductionApproved` is **Boolean**, and `CostCenterKey` is unique. Add the relationship `Dim_CostCenter[CostCenterKey]` **(1)** → `FactSpend_Secured[CostCenterKey]` **(*)**, active and single direction.
6. Import `day2_user_cost_center_access_EMPTY_TEMPLATE.csv` as `UserCostCenterAccess` using explicit column types: `UPN` text, `CostCenterKey` text, `BusinessRole` text, `ApprovalStatus` text, `IsActive` Boolean, `Approver` text, `ApprovedOn` Date, `ExpiresOn` Date. It is intentionally an empty disconnected table.
7. Place the DAX filter in `powerbi/week4_day2_dynamic_rls_policy.dax` on **`Dim_CostCenter`**, in one dynamic role for scoped Viewers. With no approved centers and no grants, the expected result for any scoped Viewer is **zero billing rows**.
8. Obtain signed approval of `day2_department_ownership_APPROVAL_TEMPLATE.csv`, then separately approve user-to-cost-center entitlements and expiry dates. Do not copy fabricated demonstration identities into production.
9. Reconcile approved identity mappings and run Power BI `View as` and **published Viewer-account tests** for same-team/different-tenant, different team within same tenant, inactive user, unapproved center, unallocated records and cross-page exports/drill-through.
10. Ensure forecast and alert CSVs, globally aggregated service/resource views, and totals bypassing the secured fact are protected in a **separate executive report/model** or explicitly secured at the appropriate grain. Hiding fields is not RLS.

## Data relationship contract

```mermaid
flowchart TD
  A[Authorized User - Viewer] --> B[Dynamic Role on Dim_CostCenter]
  C[Disconnected UserCostCenterAccess] -.-> B
  D[Dim_CostCenter: one CostCenterKey] -->|One-to-many security filter| E[FactSpend_Secured: one Spend_ID]
  B --> D
  F[dbt_dim_tenant] -->|Tenant_ID| E
  G[dbt_dim_service] -->|Service_ID| E
  H[dbt_dim_region] -->|Region_Key| E
```

The dashed line is a **DAX lookup**, not a Power BI physical relationship. The fact is enriched in MySQL with the deterministic cost-center key; the dimensions may be used for slicers after an information-disclosure review. Avoid circular or ambiguous bidirectional relationships.

## SQL review checks and expected local figures

| Query target | Expected value |
|---|---:|
| `dbt_fact_spend` original rows | 4,433 |
| `dbt_fact_spend` distinct Spend_ID | 4,433 |
| `FactSpend_Secured` enriched rows | 4,433 |
| Unallocated source rows | 10 |
| Candidate scope keys | 15 |
| Unique cost-center dimension members | 16 |
| Total BilledCost | $332,678.83 |
| Total EffectiveCost | $213,887.47 |

**Use actual query outcomes before claiming successful SQL/Power BI integration.**

## Current dependencies

- Business owner approval of cost-center-to-department mapping (team tag alone is insufficient).
- Approved real user principals with role, active state and expiry.
- Verified Power BI relationship cardinalities and imported model tables.
- Published Service role membership and Viewer-account security testing.
- User access limitations on global forecasts, alerts and preaggregated tables.

**Security reference:** https://learn.microsoft.com/en-us/fabric/security/service-admin-row-level-security
