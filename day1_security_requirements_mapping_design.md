# Week 4, Day 1 — Security Requirements & Cost-Center Mapping Readiness

**Contributor:** Taeyun  
**Status:** Day 1 analysis completed locally; proposed access model only — **NOT deployed to Power BI, MySQL, or organizational identities**.  
**Data:** The FinOps Desk FOCUS Q3 2026 synthetic billing export, standardized in Week 1.  
**Repository reviewed:** `gitikagrover14/Real-Time-Multi-Cloud-FinOps-Infrastructure-Unit-Economics-Engine`, `main` (`WEEK4_DAY1_DATA_REVIEW.md`, `WEEK4_DAY1_DASHBOARD_STRUCTURE.md`, `WEEK4_DAY1_DASHBOARD_KPI_REQUIREMENTS.csv` and SQL/dbt source models; reviewed 2026-12-06).

## 1. Objective and alignment with Gitika

Design the **security model and data boundaries** required for Gitika's planned five-page Power BI dashboard: Executive Overview, Tenant Analysis, Service Analysis, Resource Analysis, Forecasting & Alerts. Establish preliminary role definitions, available allocation fields, exceptions, owner decisions and test criteria. This is planning/verification work, not a claim that RLS is active.

## 2. Source verification

- **4,433** rows; **26** original FOCUS billing columns; three cloud providers; Q3 2026.
- **10** provider + billing account + subaccount scopes (including blank subaccounts used for tax charges).
- **Eight** distinct team tags: `analytics`, `checkout`, `data-eng`, `ml-platform`, `ml-research`, `platform`, `search`, `web`.
- **Five tenant scopes have multiple teams**, so filtering only `Dim_Tenant` is **too broad** for team-level financial security.
- **15** distinct populated `(ProviderName, BillingAccountId, SubAccountId, team)` scopes are potential cost-center allocations.
- **19** source tenant/team grouping rows: the 15 tagged groups plus four separate groups missing a team tag. Those four are mapped to one shared **deny-only** `CC_UNALLOCATED` dimension member.
- **10** missing team-tag records: nine Tax and one Credit; **$16,665.74** BilledCost and EffectiveCost combined. None should be silently assigned to an operational team.
- **9** blank subaccount records; **0** exact duplicate source rows.
- BilledCost **$332,678.83**, EffectiveCost **$213,887.47**, ListCost and ContractedCost **$384,715.51** each; all USD. These totals reconcile against the prior Week 1/2 results.

**Critical gap:** The dataset contains `Tags.team` and `Tags.env`, **not** a verified `Department`, `CostCenterId`, approved data owner or real user identifier. A team tag is useful *evidence for a proposed mapping*, **not proof** of an authorized department or cost center. The sample company and billing data are synthetic.

## 3. Proposed access-control design

**Grain:** use *provider + billing account + subaccount + normalized team tag*, not tenant alone. The code creates stable candidate IDs `CC_<12 SHA-256 hexadecimal characters>` from these four normalized fields, and `CC_UNALLOCATED` for any missing/invalid team. The hash is a stable identifier, **not an encryption or privacy control**.

- `day1_candidate_cost_center_mappings.csv` contains the **19 source groupings**, retaining provider, accounts and tag. All are `PROPOSED_NOT_APPROVED` or `BLOCKED_UNALLOCATED`.
- `day1_dim_cost_center_unique.csv` contains **16 unique keys**: 15 proposed and one unallocated, all unapproved.
- `day1_user_cost_center_access_TEMPLATE.csv` has **zero records** deliberately, so no user has been silently granted access.
- `day1_unattributed_charge_exceptions.csv` lists 10 cases for the Finance data owner to allocate or explicitly restrict.

**No confirmed department names are available.** The `ProposedDepartment` field is `UNCONFIRMED`; the team must obtain real department and cost-center mappings and sign-off before importing them as authoritative.

## 4. Proposed roles and privileges (not provisioned)

| Role | Scope | Requires |
|---|---|---|
| CostCenter_Analyst | Only explicitly approved cost-center keys | Named UPN or controlled group assignment and Finance/department owner approval |
| Department_Manager | Explicitly approved collection of keys, not a blanket tenant | Finance data-owner approval and verified department mapping |
| Finance_Executive | Approved enterprise-wide financial view | Separate, tightly controlled approval; financial exception data handled in a dedicated restricted review route |
| Security_Auditor | Security metadata/test evidence by default; no financial facts | Security owner approval |

**Default deny:** unknown users, pending approvals, disabled mappings, missing team tags and cost-center keys without explicit grants receive **no financial data**. `CC_UNALLOCATED` is excluded from the standard scoped viewer dashboard; restricted Finance review happens separately. No real user access files or credentials were created.

## 5. Recommended Power BI data model

```text
UserCostCenterAccess [UPN, CostCenterKey, ApprovalStatus, IsActive]
               | referenced by dynamic RLS filter
Dim_CostCenter [CostCenterKey UNIQUE; IsProductionApproved]  (1)
               |
               | single-direction RLS-filter propagation
               v
FactSpend_Secured [Spend_ID; Tenant_ID; Service_ID; Region_Key;
                   ResourceId; BilledCost; EffectiveCost; CostCenterKey]  (*)
               |                      |                       |
        dbt_dim_tenant          dbt_dim_service          dbt_dim_region
```

Implement a **secure fact view/import** with a `CostCenterKey` derived *per fact record* using `Tags.team` plus its tenant's billing/subaccount identifiers and provider. Use the same key algorithm as `taeyun_week4_day1_rls_readiness.py`, or join the four source fields to the approved mapping. Filter `Dim_CostCenter` by approved UPN-to-center grants and allow its single-direction relationship to restrict all fact measures. Do not rely on filtering `dbt_dim_tenant` alone: multiple teams share tenants. Ensure actual SQL keys are `Tenant_ID`, `Service_ID`, `Region_Key` and `Spend_ID`.

**Security of other data:** avoid importing an unfiltered copy of `dbt_fact_spend` into the consumer semantic model. Pre-aggregated `service_unit_economics` and `resource_unit_economics` are not currently grouped by cost center and can leak cross-department totals. Either regenerate them at secured center grain or restrict them to a separately approved executive report. Forecast, anomaly and orphan-candidate outputs also lack confirmed center allocation; do not expose global results to scoped viewers until protected.

**Important Power BI behavior:** RLS restricts **Viewer** access but does not apply to workspace **Admin, Member or Contributor**. Grant scoped consumers Viewer permissions only, and test using real viewer identities and the published model. Test slicer label leakage, drill-through, export and Build permissions; do not assume hidden tables are security. See [Microsoft Learn — RLS](https://learn.microsoft.com/en-us/fabric/security/service-admin-row-level-security) and [Power BI RLS guidance](https://learn.microsoft.com/en-us/power-bi/guidance/rls-guidance).

## 6. Day 1 security tests and results

Run `python -m unittest discover -s scripts -p 'test_week4_day1_security.py' -v` to reproduce the **29/29 passing local tests**, including source reconciliation, scope-key uniqueness, unknown-user denial, wrong-team and wrong-tenant denial, pending/inactive denial, and unattributed exception controls. These tests are on a **pure-Python illustrative policy**, not a Power BI security deployment or test of real user access. See the 12-case acceptance plan in `day1_rls_acceptance_test_matrix.csv` for the *future live test*.

## 7. Decisions Gitika and the Finance owner must provide

1. Actual department names and accountable cost-center owners for the 15 candidate groups.
2. A signed-off authority table identifying each permitted user/UPN or managed group and cost-center key, with expiry and approval status.
3. Allocation policy for nine untagged tax lines and one untagged AWS credit (currently `CC_UNALLOCATED`).
4. Clarification of who may view whole-cloud forecasts and pre-aggregated analytics that cannot yet be scoped to centers.
5. Choice of Power BI deployment workspace, viewer/test identities, security group integration and dataset refresh strategy.
6. Confirmation whether the team should use SQL-derived `CostCenterKey` or Power Query merge with approved mapping; both require joining Fact, Tenant and Service dimensions.

## 8. Completion status

**Done:** Gitika dashboard-file review, source profiling, candidate and exception files, proposed roles, data-model requirements, risk/acceptance case design, reproducible script and 29 local tests.  
**Not done / gated:** Business approval of departments/cost centers, live MySQL deployment, actual Power BI RLS role configuration, real account test, report security verification. These belong to Days 2–4 once authoritative identity and allocation decisions are supplied.

**Data provenance:** The FinOps Desk synthetic Northwind Analytics FOCUS dataset is licensed CC BY 4.0; it is not real customer billing or provider pricing.
