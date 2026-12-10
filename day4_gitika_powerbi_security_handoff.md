# Gitika Handoff — Week 4 Day 4 Power BI RLS Integration

**Purpose:** Give Gitika a concrete and safe security integration plan for her already-imported seven datasets. Nothing in this package enables real user access or changes the PBIX.

## What I verified locally

- 4,433 source billing rows, $332,678.83 billed and $213,887.47 effective cost.
- 15 proposed cost-center scopes, **16** dimension members including restricted `CC_UNALLOCATED`.
- Five tenant scopes contain multiple team allocations. Tenant-only RLS is unsafe.
- Ten unattributed records (billed $16,665.74) are restricted.
- 42/42 offline checks and 32/32 regression tests pass. Only synthetic identities/approvals were used in positive tests.
- No production grants or approved departments exist in the delivered files.

## Steps to coordinate

| Stage | Owner | Required action | Evidence |
|---|---|---|---|
| Warehouse validation | Gitika | Run read-only SQL preflight in live MySQL, verify primary key, joins and totals | Query results |
| Allocation signoff | Authorized department/finance owner | Approve exact team/cost-center mapping | Dated approval record |
| Identity entitlement | Authorized access owner | Populate real UPN-based grants with separated approver | Reviewed grants table |
| PBIX integration | Gitika + Taeyun | Add secured fact, approved dimension, disconnected grants | Screenshot of model diagram |
| Dynamic RLS | Gitika + Taeyun | Add Day 3 `Dim_CostCenter` predicate and Day 4 grants-table predicate **to one role** | Role screenshot |
| Surface isolation | Gitika | Replace/remove unscoped fact and aggregates; separate global forecast/alerts | List of report visuals & their source tables |
| Acceptance | Both | Run all PBI-01..PBI-26 using true Viewer accounts | Completed CSV with observed result and screenshots |
| Release | Approved owner | Sign off only if all actual required tests pass | Final approval |

## Integration steps

1. **Backup first:** Work on a copy of `MULTI_CLOUD_FINOPS_POWER_BI_DASHBOARD.pbix`. Repo blob checked on 2026-12-10: `95612f52b2c2cd47286f8e956fa903d017fe8d27`.
2. **Use real warehouse keys:** `FactSpend_Secured[Spend_ID]` must originate in the database, *not* `LocalSourceRowOrdinal` from a CSV.
3. **Configure relationships:** `Dim_CostCenter[CostCenterKey]` one-to-many active/single to `FactSpend_Secured[CostCenterKey]`. Service, tenant and region remain compatible with fact, but metadata visibility must be tested separately.
4. **Create exactly one role:** `FinOps_CostCenter_Viewer` with the Day 3 dimension predicate; add the Day 4 DAX expression as a *second table filter in that same role* on disconnected `UserCostCenterAccess`.
5. **Current expected result:** empty user entitlements + no approved centers = zero rows for any scoped Viewer. Do not activate fake approvals to make visuals look populated.
6. **Protect whole-cloud outputs:** Forecasts, alert lists, service and resource aggregates must not remain independently queryable by restricted viewers. Keep the executive dashboard/report in a separate authorized semantic model when necessary.
7. **Viewer tests:** Use actual Power BI Service Viewer accounts; Admin/Member/Contributor behavior does not test RLS. Include View as, real identity tests, invalid grants, export, drilldown, filters, tooltips, and Build access.

## High-priority acceptance criteria

- 4,433 records in raw warehouse remain reconciled before RLS; Viewer sees only scoped rows after RLS.
- No unauthorized other-team rows even when teams share one tenant.
- `CC_UNALLOCATED` never shown to ordinary scoped viewers.
- No unrestricted forecasts, alert sources, raw fact or preaggregates exposed through any of five pages.
- Entitlement table cannot reveal other users' grants; use the companion RLS filter and restrict unneeded Build permissions.
- Every test in `outputs/taeyun/week4/day4_powerbi_live_acceptance_PENDING.csv` is either supported with observed evidence or explicitly marked blocked. Do not manufacture PASS results.

## Current limitations

The GitHub file is not proof of deployed security. No named user permissions or authoritative department owners have been received. I did not edit the PBIX, test the live Power BI semantic model, or execute Gitika's MySQL database in this assignment.
