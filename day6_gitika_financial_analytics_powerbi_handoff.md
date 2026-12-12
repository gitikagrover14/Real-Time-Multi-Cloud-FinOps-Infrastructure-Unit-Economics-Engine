# Week 4 Day 6 — Financial Analysis Handoff for Gitika (Power BI)

**Contributor:** Taeyun  
**Dashboard owner:** Gitika  
**Status:** Local analytical outputs tested; live Power BI data model and production RLS are not modified.

## Files to integrate

| File | Rows | Power BI use | Data sensitivity / note |
|---|---:|---|---|
| `day6_historical_commitment_reconciliation.csv` | 2 | Historical AWS/Azure commitment analysis | 92-day Q3 synthetic; cash and amortized cost are separate |
| `day6_modeled_strategy_comparison.csv` | 8 | Executive what-if scenario card/table | 78-day **model**, not actual savings; global cohort |
| `day6_nonoracle_candidate_scorecard.csv` | 60 | Optional scenario comparison visual | Candidate policies; no perfect-information oracle |
| `day6_unit_cost_context.csv` | 5 | Unit economics supporting note | Q3 descriptive ratios and hypothetical cohort/order normalization |
| `day6_illustrative_margin_sensitivity.csv` | 12 | **Clearly labeled hypothetical** contribution-margin page | Revenue is invented; **not actual company margin** |
| `day6_implementation_cost_sensitivity.csv` | 6 | Optional assumptions selector | Implementation costs are hypothetical only |
| `day6_dashboard_kpi_data_contract.csv` | 8 | KPI definitions and provenance | Explicit scope; access restrictions |
| `day6_local_validation_results.json` | 1 | Audit trail | 100 local checks; no live deployment evidence |

## Key measures

- Q3 full-billing total `BilledCost`: **$332,678.83**, all providers/charges, **92 days**.
- Q3 full-billing total `EffectiveCost`: **$213,887.47**, **92 days**.
- Q3 `Usage` BilledCost: **$163,606.49** — comparable to the source definition used in Gitika's daily historical forecast, not to all-charge cash billing.
- Week 3 selected AWS/Azure simulated historical-demand cost-priority: **$33,248.24**, **78 modeled days**.
- Simulated difference vs hypothetical fixed-capacity benchmark: **$15,483.82**, or 31.77% of that benchmark.
- Simulated difference vs synthetic exact-usage benchmark: **$10,041.78**, or 23.20% of that benchmark.
- Zero-emergency-in-replay alternative costs **$916.79** more over the same 78 days.
- Actual enterprise profit margin: **unavailable**. Do not display a real profit-margin KPI.

## RLS and authorization gate (critical)

1. None of the scenario result files includes an authorized `CostCenterKey`, `Tenant_ID` or independently approved department-to-cost-center allocation for each modeled cost value.
2. **Do not place them as globally unfiltered aggregates in a Viewer-facing tenant/service/resource report.** A fact-table RLS policy does not automatically secure disconnected scenario tables, independent forecast CSVs, exported summary files, or other static global totals.
3. Until a formally approved per-cost-center dataset exists, load these as a **separate executive-only demonstration/report** or omit sensitive totals from restricted role views entirely. A restricted page tab, hidden visual, DAX slicer or client-side security measure is **not an authorization boundary**.
4. The cost-center mapping from Days 1–4 remains **PROPOSED** and user grants **unapproved**. Do not publish a security-complete claim or fabricate authorized UPNs.
5. If new security mapping is approved, design an explicit secure bridge for analytics outputs, rebuild scenario computations over authorized data partitions, then validate Viewer RLS in Power BI Service for each test account. Pages and semantic-model permissions both matter.

## Helpful dashboard labels / footnotes

- `Modeled savings vs fixed-capacity counterfactual — synthetic, 78 days, not realized`
- `Modeled savings vs exact-usage on-demand proxy — different baseline`
- `Historical FOCUS Q3 BilledCost (all-charge; 92 days)`
- `Illustrative cloud-only contribution margin (assumed revenue; excludes non-cloud costs)`
- `Emergency provider-days in simulated historical replay (not SLA incidents)`
- `Scenario results are global for the selected AWS/Azure cohort; not tenant-authorized allocations`

## Team integration checklist

- [x] Local source and 72-scenario input reconciliation.
- [x] Two compatible baseline definitions recorded.
- [x] Procurement + scaling cost components reconciled without double-counting.
- [x] Hypothetical margin/implementation cost sensitivities labeled as unobserved.
- [x] Read-only MySQL comparison checks provided.
- [ ] Gitika verify live `dbt_fact_spend` totals using `sql/week4_day6_readonly_financial_reconciliation.sql`.
- [ ] Gitika confirm revenue/finance-approved business KPI source if real margin is requested.
- [ ] Department owners approve cost-center assignments and real viewer identities.
- [ ] Real Power BI Viewer acceptance tests and cross-table leakage checks pass.
- [ ] Gitika and Taeyun jointly validate final dashboard interpretations before final review.

Use the source chart PNGs under `charts/`; they are static and not RLS-aware.
