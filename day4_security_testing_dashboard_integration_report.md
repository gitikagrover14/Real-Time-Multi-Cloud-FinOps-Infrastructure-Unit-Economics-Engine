# Week 4 — Day 4: Security Testing & Power BI Dashboard Integration

**Project:** Real-Time Multi-Cloud FinOps & Infrastructure Unit Economics Engine  
**Contributor:** Taeyun  
**Assignment:** Role-Based Access Control (RBAC), Row-Level Security (RLS) — security verification and dashboard integration support  
**Test date:** 2026-12-10  
**Evidence status:** **OFFLINE TESTING COMPLETE; LIVE POWER BI SECURITY NOT YET CERTIFIED**

## 1. Objective

Independently test the Day 1–3 proposed security structure, prepare Gitika's Power BI integration steps, and define acceptance criteria before any department-level financial report is released to Viewer accounts. The activity must not grant real user access or silently approve cost-center ownership.

## 2. Sources reviewed

- Original cleaned FOCUS Q3 2026 billing data and the Week 4 Day 2 source-derived mapping audit.
- Week 4 Day 2 candidate mappings, *unapproved* cost-center dimension, and *empty* real entitlement file.
- Week 4 Day 3 dynamic DAX cost-center RLS rule and deployment guide.
- Gitika's GitHub `main` branch, checked 2026-12-10: `MULTI_CLOUD_FINOPS_POWER_BI_DASHBOARD.pbix` (319,200 bytes, GitHub blob `95612f52b2c2cd47286f8e956fa903d017fe8d27`), `WEEK4_DAY1_DASHBOARD_STRUCTURE.md` and `WEEK4_DAY1_DATA_REVIEW.md`.
- Microsoft Learn guidance on Power BI/Fabric RLS and relationships (links below).

**Scope restriction:** The PBIX package was identified in the repository; the live published semantic model, Power BI Desktop configuration, page filter paths, role membership, and actual Viewer behavior were **not** accessed or modified. A repository upload or PBIX file does not itself establish that RLS is active.

## 3. Source and mapping controls

| Check | Result | Interpretation |
|---|---:|---|
| Billing rows | **4,433** | All local source-derived audit records available |
| Proposed mapped scopes | **15** | Candidate cost centers only, not approved departments |
| Dimension members | **16** | 15 candidates + `CC_UNALLOCATED` |
| Multi-team tenant scopes | **5** | Tenant-only RLS would be too permissive |
| Cost-allocation exceptions | **10** | Must remain blocked until an approved allocation exists |
| Billed cost control | **$332,678.83** | Source-reconciled, including positive and negative charges |
| Effective cost control | **$213,887.47** | Source-reconciled |
| Unallocated billed cost | **$16,665.74** | Blocked for ordinary scoped viewers |
| Approved production cost centers | **0** | No ownership signoffs provided |
| Actual user entitlement grants | **0** | No user has been approved to access costs |

**Important:** `LocalSourceRowOrdinal` in the audit file is a local CSV position, **not** the MySQL `Spend_ID`. A secured Power BI fact must derive `CostCenterKey` from the actual warehouse record and retain original `Spend_ID` values. Do not join the audit CSV to the warehouse on row order.

## 4. Security model and expected enforcement

```mermaid
flowchart LR
    A[Approved user identity] --> B[Single dynamic Power BI RLS role]
    C[UserCostCenterAccess: approved grants] -.identity-specific role filter.-> B
    B --> D[Dim_CostCenter: approved cost centers]
    D -->|active single-direction 1-to-many| E[FactSpend_Secured]
    F[Service / tenant / region dimensions] --> E
    G[Unrestricted fact, aggregates, global forecasts, alerts] --> H[BLOCK from scoped Viewer model]
```

The role on `Dim_CostCenter` uses the existing **Day 3 DAX**, checking current principal, active grant, approval status, approval date, expiry, independent approver and approved center. The **Day 4 companion DAX** adds a filter on `UserCostCenterAccess` itself so a Viewer cannot enumerate entitlements for other users. Both filters belong to **the same single role** (`FinOps_CostCenter_Viewer`); they are not alternate Power BI roles. RLS restrictions depend on an **active** relationship to `FactSpend_Secured`.

### Critical dashboard exposure risks

- **Original `dbt_fact_spend`:** if a report measure still uses it, a cost-center filter on `FactSpend_Secured` is insufficient. Remove or block unrestricted fact copies from the scoped semantic model.
- **Preaggregated `service_unit_economics` / `resource_unit_economics`:** unscoped spending can bypass row-level fact filtering. Recompute from the secured fact or exclude them.
- **Forecasting and alert CSVs:** these are whole-cloud outputs without approved cost-center attribution. Keep in a separate executive-only semantic model until access rules exist.
- **Dimensions and slicers:** unrelated dimension metadata (tenants, services, resources) may still list other departments; test page visuals, field lists, tooltips, drill-through, export and Build/Analyze in Excel.
- **Multiple Power BI RLS roles:** their permissions combine, so an unrestricted second role can accidentally widen access.

## 5. Executed tests and evidence

| Test category | Count | Status |
|---|---:|---|
| Offline source, mapping and policy invariants | 22 | PASS |
| Synthetic user/role isolation scenarios | 20 | PASS |
| **Total Day 4 policy acceptance checks** | **42** | **PASS** |
| Independent Python unit/regression tests | **32** | **PASS** |
| Actual Power BI Viewer acceptance tests | **26 planned** | **PENDING** |
| Live Power BI Desktop/Service role deployment | — | **NOT DONE** |
| Live MySQL security mapping preflight | — | **NOT RUN** |

The 20 positive and negative access scenarios use **only fictitious `@example.invalid` identities and explicitly synthetic cost-center approvals**. These fixtures never write to the real approval, entitlement or dashboard files. Scenarios cover one- and two-scope grants; finance roles requiring explicit grants; denial for unknown, inactive, expired, pending, future-dated, self-approved and malformed grants; protection of `CC_UNALLOCATED`; no unauthorized same-tenant team access; and no cross-tenant access.

### Decision: default-deny remains in effect

All 16 cost-center members remain unapproved and the real user grant file has zero rows. The correct production behavior **today** is zero financial data visibility for a scoped Viewer until real owners and authorizers approve allocations and entitlements. This is a safe acceptance state, not completion of live deployment.

## 6. Gitika handoff / Power BI implementation

1. Open a **copy** of `MULTI_CLOUD_FINOPS_POWER_BI_DASHBOARD.pbix` (never overwrite Gitika's original until she approves changes).
2. Confirm actual imported table names, relationships and measures, and document unscoped source tables. Her documented intended model is `dbt_fact_spend`, `dbt_dim_service`, `dbt_dim_tenant`, and `dbt_dim_region` with additional forecast/alert sources.
3. Run `sql/week4_day4_mysql_security_preflight_READ_ONLY.sql` in her authorized MySQL session. Validate source rows, cost totals, `Spend_ID` uniqueness, and dimension relationships. Correct any discrepancies before using RLS.
4. Construct `FactSpend_Secured` via the earlier **Week 4 Day 2** secured-fact query using *actual* `Spend_ID`; verify every row maps to exactly one `CostCenterKey`. Do not use the local source-row ordinal.
5. Load the approved dimension and real entitlement file only **after approval**. For an initial fail-closed dry run, keep all approval Booleans `FALSE` and the real grant table empty.
6. Make the `Dim_CostCenter[CostCenterKey]` (1) -> `FactSpend_Secured[CostCenterKey]` (*) active single-direction relationship. Keep grants disconnected, and implement both the Day 3 main RLS filter and Day 4 entitlement-table hardening filter in **one role**.
7. Ensure **all five report pages** use the secured model or are explicitly inaccessible to scoped viewers. Restrict global forecasts and alerts until cost-center scoping exists.
8. Preview the model in Desktop with **View as**; then publish to an isolated test workspace and assign **Viewer**, not Admin/Member/Contributor. Run all 26 acceptance cases with actual signed-in test identities and collect evidence.
9. Record screenshot links, observed row counts, the tester, test date, and any failures in `day4_powerbi_live_acceptance_PENDING.csv`; switch a case to PASS only after it has really run in the target service.
10. Require Gitika and the actual cost-center owner to sign off before using the security model for real users.

## 7. Files delivered

- Python: `scripts/taeyun_week4_day4_security_acceptance.py`
- Regression tests: `tests/test_week4_day4_security_acceptance.py`
- Validation results: `outputs/taeyun/week4/day4_validation_summary.json` and `day4_offline_security_acceptance.csv`
- Test coverage: `day4_test_scope_coverage.csv`, `day4_dashboard_security_surface_matrix.csv`
- Live test plan: `day4_powerbi_live_acceptance_PENDING.csv`
- Relationship plan: `day4_powerbi_relationship_plan.csv`
- DAX hardening filter: `powerbi/week4_day4_entitlement_table_rls_HARDENING.dax`
- Live SQL preflight: `sql/week4_day4_mysql_security_preflight_READ_ONLY.sql`
- Integration handoff: `docs/taeyun/week4/day4_gitika_powerbi_security_handoff.md`

## 8. Outstanding work / release decision

**DO NOT RELEASE A COST-CENTER-SCOPED VIEWER DASHBOARD YET.** Approvals, actual MySQL-secured mapping, internal PBIX role and relationship inspection, positive and negative Power BI Viewer tests, and unscoped visual/measure audits are required. The scope of this submission is **offline acceptance and integration preparation**, not an enterprise-security certification.

**Microsoft references**

- https://learn.microsoft.com/en-us/fabric/security/service-admin-row-level-security
- https://learn.microsoft.com/en-us/power-bi/guidance/rls-guidance
- https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-relationships-understand
