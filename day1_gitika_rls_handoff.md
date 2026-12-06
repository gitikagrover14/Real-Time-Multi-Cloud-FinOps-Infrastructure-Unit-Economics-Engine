# Day 1 Handoff to Gitika — Power BI / RLS Integration

**Owner:** Taeyun | **2026-12-06** | **Scope:** Week 4 Day 1 preparation only.

## What I verified against your Day 1 dashboard plan

- Five-page structure and the key measures/relationships in `WEEK4_DAY1_DASHBOARD_STRUCTURE.md` and `WEEK4_DAY1_DASHBOARD_KPI_REQUIREMENTS.csv`.
- The MySQL/dbt model uses `dbt_fact_spend`, `dbt_dim_tenant`, `dbt_dim_service` and `dbt_dim_region`; expected fact key `Spend_ID` and join keys `Tenant_ID`, `Service_ID`, `Region_Key`.
- The source contains 4,433 FOCUS rows, eight team tags, five multiteam tenant scopes and 10 unattributed records totaling $16,665.74.

## Model design for your Power BI Day 2–4

1. **Keep the Fact grain unchanged.** Derive/merge one `CostCenterKey` per spend row. Never use tenant-only filters as the exclusive security boundary.
2. **Confirm owners.** The 15 tagged scopes are candidate center IDs. `day1_candidate_cost_center_mappings.csv` is *not an approved department master*; `day1_dim_cost_center_unique.csv` contains the unique dimension values.
3. **Proposed relationship:** `Dim_CostCenter[CostCenterKey] (1)` → `FactSpend_Secured[CostCenterKey] (*)`, single direction. Use verified UPN-to-center grants with dynamic RLS on `Dim_CostCenter`.
4. **Never import unfiltered copies** of `dbt_fact_spend` or pre-aggregated company-wide `service_unit_economics`, `resource_unit_economics`, global forecasts and alerts into the restricted consumer model without equivalent RLS. A hide action is *not* security.
5. **Lock down unallocated:** all 10 untagged records initially map to `CC_UNALLOCATED`, not an operational department. Exclude them from the scoped dashboard pending a separate Finance review decision.
6. **Test** actual viewer identities (not workspace contributors), data visibility, tenant/service/resource drill-through, slicers, exports and company totals before claiming Power BI RLS is working.

## Day 1 files for your repo

- `docs/taeyun/week4/day1_security_requirements_mapping_design.md`
- `docs/taeyun/week4/day1_powerbi_rls_design.md`
- `outputs/taeyun/week4/day1_candidate_cost_center_mappings.csv` (19 source groupings)
- `outputs/taeyun/week4/day1_dim_cost_center_unique.csv` (16 distinct security dimension values)
- `outputs/taeyun/week4/day1_user_cost_center_access_TEMPLATE.csv` (empty: no access grants)
- `outputs/taeyun/week4/day1_unattributed_charge_exceptions.csv` (10 exceptions)
- `outputs/taeyun/week4/day1_security_readiness_profile.json`
- `scripts/taeyun_week4_day1_rls_readiness.py` and `scripts/test_week4_day1_security.py`
- `scripts/week4_day1_mysql_readonly_checks.sql`

## Immediate requested confirmations

**Please confirm the actual department↔cost-center ownership mapping, acceptable security roles, how to treat unallocated tax/credit, and which report tabs should be executive-only.** No real user UPNs or business approvals exist in the source files, so production assignments should not yet be populated.

**Important:** Locally all 29 security-design tests passed, but the live MySQL view and Power BI RLS require joint testing in Days 2–4.
