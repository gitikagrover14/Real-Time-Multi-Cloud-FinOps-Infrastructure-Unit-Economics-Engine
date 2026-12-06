# Proposed Power BI Dynamic RLS Design — Review Only

> **NOT APPLIED.** This is a safe starter design requiring approved business assignments and testing inside Gitika's Power BI semantic model. Do not label Day 1 as a production RLS deployment.

## Tables

- `FactSpend_Secured`: a **single** fact table containing *all* original fact measures and a derived `CostCenterKey`. Derive the key using `ProviderName`, `BillingAccountId`, `SubAccountId`, `Tags.team`, as described in the companion SQL preview and Python script.
- `Dim_CostCenter`: unique center records (15 candidate centers plus one `CC_UNALLOCATED` row), `CostCenterKey` as unique key, `IsProductionApproved` Boolean. Initially all false.
- `UserCostCenterAccess`: `UPN`, `CostCenterKey`, `BusinessRole`, `ApprovalStatus`, `IsActive`, owner and expiry. The template is intentionally **empty**.

Create **one-to-many, single-direction** relationship from `Dim_CostCenter[CostCenterKey]` to `FactSpend_Secured[CostCenterKey]`. Keep source dimensions joined to `FactSpend_Secured` via `Tenant_ID`, `Service_ID`, and `Region_Key`. The latter dimension tables can contain unfiltered labels; review potential slicer/value disclosure before release.

## Suggested single dynamic role (DAX filter on `Dim_CostCenter`)

```dax
VAR CurrentUPN = LOWER(USERPRINCIPALNAME())
VAR CurrentKey = 'Dim_CostCenter'[CostCenterKey]
RETURN
    CurrentKey <> "CC_UNALLOCATED"
    && 'Dim_CostCenter'[IsProductionApproved] = TRUE()
    && COUNTROWS(
        FILTER(
            'UserCostCenterAccess',
            LOWER('UserCostCenterAccess'[UPN]) = CurrentUPN
            && 'UserCostCenterAccess'[CostCenterKey] = CurrentKey
            && 'UserCostCenterAccess'[ApprovalStatus] = "APPROVED"
            && 'UserCostCenterAccess'[IsActive] = TRUE()
        )
    ) > 0
```

**Why default deny works:** All `Dim_CostCenter` members are initially unapproved, and `UserCostCenterAccess` contains no users. With the above filter, all financial fact rows are blocked until the team explicitly populates *and approves* both tables. In particular, every `CC_UNALLOCATED` row is always denied to scoped viewers. Finance review should use a separate and appropriately restricted report, not this viewer role.

**Security note:** Do not create an unrestricted second role (`TRUE()`) without separately validating memberships, because multiple Power BI roles combine permissions. Power BI workspace **Admin, Member and Contributor** users are not restricted by RLS; limited-access report consumers must use the **Viewer** role or app audience with valid RLS. Use the published-model `Test as role` experience and authorized viewer test identities.

## Suggested JSON team tag extraction

The existing warehouse fact table stores `Tags` as JSON text and contains `Tenant_ID`/`Service_ID` keys. The SQL *preview only* in `scripts/week4_day1_proposed_secure_fact_view.sql` derives the same key as the Python report, joining those dimensions and using MySQL's JSON functions. If you instead use Power Query, merge the approved source-scope mapping by normalized `(ProviderName, BillingAccountId, SubAccountId, TeamTag)` and assign unmatched rows to `CC_UNALLOCATED`.

## Mandatory integration controls

1. Do not mix `FactSpend_Secured` with an unrestricted duplicate of the underlying fact in the same scoped semantic model.
2. The existing aggregated service/resource unit-economics dbt views do **not** contain cost-center keys. Rebuild them at secured grain or restrict their dashboards to separately approved full-finance viewers.
3. Global forecasting and alert CSVs also lack cost-center-level ownership; keep them on an executive-only page/model until separately mapped/secured.
4. Test for unwanted propagation of unrelated dimension labels via slicers, drillthrough, exports, Build permission and external data connections.
5. Document refresh and account-provisioning failures; revoke deleted/expired access promptly.
6. Historical dataset is synthetic and source identities are invented; production authorization cannot be inferred from its `team` tag.

References: [Microsoft Power BI RLS](https://learn.microsoft.com/en-us/fabric/security/service-admin-row-level-security) and [Power BI RLS Guidance](https://learn.microsoft.com/en-us/power-bi/guidance/rls-guidance).
