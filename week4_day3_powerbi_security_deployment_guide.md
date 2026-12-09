# Week 4 Day 3 — Power BI RLS deployment guide (proposed; not deployed)

**Owner:** Taeyun — RBAC/RLS implementation preparation  
**Dashboard owner:** Gitika  
**Semantic model:** `MULTI_CLOUD_FINOPS_POWER_BI_DASHBOARD.pbix` (published to GitHub `main`; live model not edited here)  
**State:** STOP — department approvals, named user entitlements and Power BI Viewer testing are outstanding.

## Required model architecture

```mermaid
flowchart LR
    User[Signed-in user, Viewer] --> Role[FinOps_CostCenter_Viewer DAX role]
    Grants[UserCostCenterAccess, disconnected] -.-> Role
    Role --> Centers[Dim_CostCenter, unique CostCenterKey]
    Centers -->|Active 1 to many, single direction| Fact[FactSpend_Secured, CostCenterKey]
    Tenant[dbt_dim_tenant] --> Fact
    Service[dbt_dim_service] --> Fact
    Region[dbt_dim_region] --> Fact
```

**Important:** Dynamic role goes on `Dim_CostCenter` only, with entitlement table intentionally disconnected. `FactSpend_Secured` must be a **different, RLS-enriched fact source** with `CostCenterKey` derived on the **actual warehouse Spend_ID** via SQL (not a local CSV row number). The original unrestricted `dbt_fact_spend` must **not** remain exposed through any report page, measure, or export in the scoped viewer model. Protect or remove unscoped service/resource aggregate tables, forecasts and alert CSVs. Column hiding is NOT authorization.

### Prerequisite tables

| Table | Needed fields and types | Source/Status |
|---|---|---|
| `Dim_CostCenter` | `CostCenterKey` Text unique; `IsProductionApproved` Boolean; `ApprovalStatus` Text; `ApprovedDepartment` Text | Day 2 CSV, **all 16 rows unapproved** |
| `UserCostCenterAccess` | `UPN`, `CostCenterKey`, `BusinessRole`, `ApprovalStatus`, `Approver` Text; `IsActive` Boolean; `ApprovedOn`, `ExpiresOn` Date | Day 3 empty grants template; **no users granted** |
| `FactSpend_Secured` | Original fact fields plus `CostCenterKey` Text; one row per actual `Spend_ID` | SQL query from Week 4 Day 2, **not executed in live MySQL** |
| `dbt_dim_service`, `dbt_dim_tenant`, `dbt_dim_region` | `Service_ID`, `Tenant_ID`, `Region_Key` | Verify exact imported names, mapping and cardinality in PBIX |

## How to configure in Power BI Desktop once approvals are received

1. Open a copy of Gitika's PBIX in Power BI Desktop. Confirm the seven imported datasets and all measures; document any unrestricted alternatives to the secured fact. Back up the PBIX. Do not treat GitHub presence as live RLS deployment.
2. Import/transform the **approved** cost-center CSV. Do not replace Boolean `FALSE` with `TRUE` simply for demonstration. Do **not** import the files under `tests/fixtures/` — they contain synthetic grants and deliberately fake approvals.
3. Import approved actual `UserCostCenterAccess`; there must be a valid approved business owner for each allowed center, a distinct approver, a valid approval date, the user's actual UPN, and active/valid grant status. Treat empty or malformed attributes as deny.
4. Execute and reconcile the Day 2 read-only secured fact query in the authorized MySQL environment. It must preserve **4,433** source rows, **$332,678.83** billed, **$213,887.47** effective; compare `Spend_ID` uniqueness. Only then import it as `FactSpend_Secured`.
5. Relationship: `Dim_CostCenter[CostCenterKey]` **1** to `FactSpend_Secured[CostCenterKey]` **many**, active, **Single** direction (from cost-center dimension to fact). Keep `UserCostCenterAccess` **disconnected**; the DAX filter accesses it directly.
6. In Power BI Desktop, **Manage roles → New** role `FinOps_CostCenter_Viewer`. Choose `Dim_CostCenter`, switch to the DAX filter and paste **the expression from** `powerbi/week4_day3_dynamic_rls_ROLE_FILTER.dax` (not the surrounding comments). Use exactly one scoped financial role; multiple Power BI RLS roles grant a **union** of access.
7. Until centers and grants are approved, **View as** the role: expected **zero billing rows** for all principals. This is safe default-deny, not a bug. In a separate nonproduction test model, use only synthetic fixtures to verify policy behavior.
8. Confirm all five report pages, navigation, drill-through, tooltips, underlying data exports, Q&A and model measures do not expose unrestricted source tables. Block scoped users from unprotected global forecasting and alerts pages (or use an executive-only semantic model).
9. Publish the scoped model and assign only **Viewer-class** users to the role. Workspace Admin/Member/Contributor privileges can bypass RLS; they are inappropriate substitutes for Viewer access testing.
10. Test with actual authorized and unauthorized Viewer accounts. Microsoft warns that service **Test as role** does not accurately impersonate another user's `USERPRINCIPALNAME()` context for all scenarios (notably B2B guests); sign in with real test users for final verification. Capture screenshots and actual record counts in the Day 4 acceptance log.

## DAX and roles

- **Role:** `FinOps_CostCenter_Viewer` applied to `Dim_CostCenter`.
- **Supported roles requiring explicit grants:** `CostCenter_Analyst`, `Department_Manager`, `Finance_Executive`.
- **Not permitted to view spending under this role:** `Security_Auditor` (separate metadata-only report).
- **Never permitted through ordinary scoped role:** `CC_UNALLOCATED` (ten source rows needing Finance review).
- **No automatic full access:** A finance executive sees only cost centers included in an explicit approved grant set.
- **Expiry:** ApprovedOn <= current date; ExpiresOn blank or >= current date. Invalid or self-approved grants deny access.

## Day 4 live acceptance checklist (NOT executed)

| Acceptance case | Expected behavior | Observed |
|---|---|---|
| No approved centers or grants | 0 billing rows | PENDING IN POWER BI |
| Valid analyst, 1 approved center | Only their own cost center | PENDING IN POWER BI |
| Manager, 2 explicit grants | Union of two centers, no others | PENDING IN POWER BI |
| Finance executive, no grants | 0 billing rows | PENDING IN POWER BI |
| Wrong identity | 0 billing rows | PENDING IN POWER BI |
| Expired, inactive, pending or self-approved grant | 0 billing rows | PENDING IN POWER BI |
| Security auditor in financial report | 0 billing rows | PENDING IN POWER BI |
| Unallocated charges (`CC_UNALLOCATED`) | Never visible | PENDING IN POWER BI |
| Viewer opens service/resource drill-through/export | No unauthorized spend disclosure | PENDING IN POWER BI |
| Viewer opens global forecast and alerts | Not exposed unless independently scoped | PENDING IN POWER BI |
| Admin/Member/Contributor comparison | Does NOT count as RLS test | PENDING IN POWER BI |

## Official implementation reference

- [Microsoft Learn — Row-level security in Power BI](https://learn.microsoft.com/en-us/power-bi/desktop-rls)
- [Microsoft Learn — RLS guidance](https://learn.microsoft.com/en-us/power-bi/guidance/rls-guidance)
- [Microsoft Learn — Power BI workspace roles](https://learn.microsoft.com/en-us/power-bi/collaborate-share/service-roles-new-workspaces)

**The DAX and local tests are ready for integration. Real enterprise security is not complete until the model, approval records, report surfaces and actual Viewer behavior have been verified.**
