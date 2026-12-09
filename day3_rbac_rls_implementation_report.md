# Project 1 — Week 4, Day 3: RBAC & Row-Level Security Implementation

**Contributor:** Taeyun  
**Scope:** Role policy, dynamic row-level security specification, security regression testing and Power BI handoff  
**Status:** Policy implementation + offline testing **complete**; **live Power BI role activation pending approvals and verified Viewer tests**  
**Repository:** `gitikagrover14/Real-Time-Multi-Cloud-FinOps-Infrastructure-Unit-Economics-Engine`, `main`, reviewed 2026-12-09.

## Objective and team alignment

Gitika is developing the five-page executive dashboard and importing seven data sources into Power BI. Taeyun is responsible for defining, preparing, and validating the financial RBAC/RLS system that can enforce department/cost-center boundaries. The shared PBIX has been uploaded to GitHub; its internal semantic model was not edited here.

The scope for Day 3 is the **security layer**, not designing dashboards or assigning actual employee access.

## Inputs from Week 4 Days 1 and 2

| Source/evidence | Actual result |
|---|---:|
| Historical synthetic FOCUS billing entries | 4,433 |
| Proposed provider/account/subaccount/team cost-center scopes | 15 |
| Cost-center dimension members including deny-only unallocated | 16 |
| Unallocated records with missing team/environment tags | 10 |
| Unallocated billed/effective cost | $16,665.74 |
| Original dataset billed cost | $332,678.83 |
| Original dataset effective cost | $213,887.47 |
| Approved production departments | **0** |
| Approved real users / deployed entitlements | **0** |

The original data provides team metadata, *not an authoritative department-to-cost-center ownership directory*. The department names, approvals and employee identities cannot be inferred. There is deliberately **no production access** at this stage.

## RBAC roles

| Business role | Intended financial access | Authorization rule |
|---|---|---|
| `CostCenter_Analyst` | One or more individually assigned cost centers | Explicit, owner-approved active grant only |
| `Department_Manager` | Approved set of cost centers | No implicit access to all teams inside a tenant |
| `Finance_Executive` | Approved set of visible centers, possibly across departments | Explicit grant for each CostCenterKey; **no blanket bypass** |
| `Security_Auditor` | Metadata and security findings | **No financial fact rows** via scoped financial role |

All grants are time-bound where an expiry is specified and require an independent approver and a valid approval date. Inactive, expired, pending, future-dated, unapproved and self-approved entitlements are rejected.

## Power BI dynamic RLS implementation specification

Created `powerbi/week4_day3_dynamic_rls_ROLE_FILTER.dax` for a single scoped role named `FinOps_CostCenter_Viewer`. It uses `USERPRINCIPALNAME()`, validates department approval on `Dim_CostCenter`, evaluates explicit grants in a disconnected `UserCostCenterAccess` table and blocks `CC_UNALLOCATED` unconditionally.

### Required data flow

1. `Dim_CostCenter`: **one** row per unique `CostCenterKey`, using approved owner-maintained data.
2. `FactSpend_Secured`: **many** rows with the same deterministic `CostCenterKey`, generated from a warehouse SELECT joined by **actual** `Spend_ID` and dimension keys (not local CSV ordinal).
3. Active one-to-many relationship: `Dim_CostCenter[CostCenterKey]` -> `FactSpend_Secured[CostCenterKey]`, single security-filter direction.
4. `UserCostCenterAccess` remains disconnected; the RLS role looks up approved user-to-key entitlements directly.
5. A **single dynamic role** avoids accidentally widening access through Power BI's union-of-role rules.

**The DAX cannot protect other independently imported tables.** The original unrestricted fact, preaggregated service/resource totals, forecasts and alerts must be removed from a department-scoped model, separated into an executive-only model, or secured independently. This needs explicit review of all dashboard pages, slicers, drill-through, underlying data exports and measures.

## Local testing completed

- Executed `scripts/taeyun_week4_day3_security_engine.py` against the actual Day 2 cost-center dimension and 4,433-row billing audit.
- Verified **12 source/safety assertions** including reconciliation, unique keys, zero production grants, and all unallocated rows denied.
- Simulated **16 isolated access scenarios** using deliberately fictional identities under `@example.invalid`. All **16 passed**.
- Ran `tests/test_week4_day3_rls_policy.py`: **45 tests passed**.
- Compared permitted local cost-center rows to the 4,433-row billing audit and denied unrelated records.

**This is offline authorization testing**—not proof that DAX or the published PBIX was executed in Power BI. The demonstration approvals are marked `TEST_ONLY_DO_NOT_DEPLOY` and are stored only under `tests/fixtures`.

## Acceptance criteria and gating

| Criterion | Status |
|---|---|
| Role matrix and deny-by-default rules | Prepared |
| Power BI DAX role definition | Prepared; not installed |
| Cost-center mappings complete for source billing | Local offline mapping done |
| Production department ownership signed off | **Pending** |
| Actual employee UPN-to-center grants approved | **Pending** |
| Secured MySQL fact query reconciled live | **Pending Gitika / DB owner** |
| Existing PBIX unrestricted tables and pages audited | **Pending Gitika** |
| Power BI RLS configured on semantic model | **Not performed** |
| Real Viewer-role users tested | **Not performed** |

**Implementation decision:** Default deny must remain in effect. It would be inaccurate and unsafe to mark organizational RLS as fully deployed without the above dependencies.

## Handoff for Day 4

Gitika should use `powerbi/week4_day3_powerbi_security_deployment_guide.md` and the dynamic DAX role after Finance or the data owner approves center ownership. Then run the 16 test scenarios in a nonproduction model, followed by actual Viewer-account cross-role checks in Power BI. Any unrestricted imported warehouse fact/aggregate/forecast tables should be removed or independently secured before sharing the scoped report.

## Reproduction

```bash
python scripts/taeyun_week4_day3_security_engine.py
python -m pytest -q tests/test_week4_day3_rls_policy.py
```

No network or Power BI credentials are required for these local tests. All real approvals remain unfilled.
