# Week 4 — Day 6: Financial Optimization & Margin Impact Analysis

**Project:** Real-Time Multi-Cloud FinOps & Infrastructure Unit Economics Engine  
**Contributor:** Taeyun Kim (Member 2 — RBAC/RLS & Financial Optimization)  
**Status:** Completed **local financial analysis and reproducibility testing**; no production savings, profit margin, procurement changes, live Power BI RLS, or MySQL executions verified.  
**Reporting:** USD; original Q3 billing **1 July–30 September 2026 (92 days)**; simulated cost comparisons **15 July–30 September 2026 (78 evaluation days)**, following a 14-day model-calibration window.  
**Source:** The FinOps Desk synthetic Northwind Analytics FOCUS billing export, daily synthetic Northwind order counts, and Taeyun's Week 3 Day 5 scenario scorecard.

## 1. Assignment and deliverables

Consolidate reserved-versus-on-demand purchasing and dynamic resource-scaling scenarios from Week 3; distinguish underlying procurement effects from scaling effects; evaluate cost advantages relative to **two distinct baseline definitions**; assess operational trade-offs and potential waste; contextualize unit economics; model **illustrative** financial-margin sensitivity without assuming nonexistent revenue; prepare Gitika's Power BI handoff and a reproducible testing package.

These are **scenario studies**, not verified recoverable or forecast savings. The original source is fictional; actual SKU prices, usable capacity, service levels, implementation costs, revenue and profit are absent.

## 2. Source reconciliation and separate cost bases

| 92-day Q3 source measure | USD |
|---|---:|
| Total BilledCost — all charge categories | **$332,678.83** |
| Total EffectiveCost — all charge categories | **$213,887.47** |
| Total ListCost — all charge categories | **$384,715.51** |
| BilledCost — usage charges only | **$163,606.49** |
| EffectiveCost — usage charges only | **$197,534.13** |
| Synthetic Northwind order count, 92 days | **4,595,393** |

**Do not combine these indiscriminately:** `BilledCost` and `EffectiveCost` represent different accounting views. The usage-only series feeding Gitika's forecasting work is not the same denominator as full invoiced expenditure. `Purchase` commitments are cash amounts, not costs to add again to amortized `EffectiveCost`.

### Historical covered-commitment cohorts (Q3, 92 days)

| Provider | ListCost-equivalent covered on-demand proxy | Amortized used + unused commitment cost | Illustrative Q3 historical cost advantage |
|---|---:|---:|---:|
| AWS | $46,950.00 | $37,720.00 | **$9,230.00** |
| Microsoft Azure | $5,086.68 | $3,069.00 | **$2,017.68** |
| **Combined** | **$52,036.68** | **$40,789.00** | **$11,247.68** |

AWS has **$3,917.00 of unused-commitment EffectiveCost** in this source. The July AWS $149,650 upfront purchase belongs to **cash flow** (a 365-day prepayment) and must **not** be counted in addition to the Q3 amortized cost. These historical figures must **not** be added to the 78-day scenario differences as if they were separate savings — they are different analyses of related workloads.

## 3. Purchasing and dynamic-scaling results (78 days only)

The Week 3 scenario scorecard comprises **72 cells**: four demand profiles × three purchasing plans × six scaling methods. Twelve perfect-knowledge oracle cells are **excluded** from implementable policy comparisons, leaving 60 hypothetical candidates.

Two benchmarks are used for each demand scenario:

1. **Fixed-capacity all on-demand:** assumed permanently provisioned peak-capacity cost during the same 78 days; *not a measured provider invoice*.
2. **Exact-usage all on-demand:** synthetic ListCost-equivalent pay-for-exact-consumption proxy, before idle capacity or scaling overhead. This is an important counterfactual because cloud pay-as-you-go services may not charge like the fixed-capacity benchmark.

### Lowest-cost non-oracle policy for each alternative demand profile

| Demand profile | Purchasing / scaling strategy | Cost | Difference vs fixed-capacity baseline | Emergency provider-days |
|---|---|---:|---:|---:|
| 20% lower | AWS 75% / Azure 100%; previous-day +10% buffer | **$27,594.70** | $11,390.95 lower (29.22%) | 0 |
| Historical demand | AWS 75% / Azure 100%; previous-day +10% buffer | **$33,248.24** | $15,483.82 lower (31.77%) | **7** |
| 20% higher | AWS 100% / Azure 100%; previous-day +10% buffer | **$39,547.11** | $18,931.36 lower (32.37%) | 0 |
| Hypothetical 5-day spike | AWS 75% / Azure 100%; previous-day +10% buffer | **$35,364.75** | $14,654.60 lower (29.30%) | **8** |

Each row is a **different alternative 78-day simulation**, not another period or incremental opportunity. **Do not sum the savings amounts across rows.** Purchasing percentages are hypothetical plans selected in advance: the source does not establish that the real up-front AWS plan can be retroactively resized.

### Historical-demand reconciliation, with both baselines

| 78-day model | Cost | Model difference vs fixed-capacity $48,732.06 | Model difference vs exact-usage $43,290.02 | Emergency provider-days |
|---|---:|---:|---:|---:|
| Fixed-capacity all on-demand | $48,732.06 | — | — | 0 |
| Exact-usage all on-demand | $43,290.02 | $5,442.04 | — | n/a |
| **Cost-priority:** AWS 75% / Azure 100%; previous-day scaling | **$33,248.24** | **$15,483.82** | **$10,041.78** | **7** |
| **Low-emergency:** same commitments; rolling-seven-day maximum | **$34,165.03** | **$14,567.03** | **$9,124.99** | **0** |

The cost-priority model's $15,483.82 improvement vs the fixed-capacity benchmark decomposes as:

- **Hypothetical purchasing contribution:** **$11,035.20** (same fixed-capacity scaling policy, different commitment mix).
- **Hypothetical scaling contribution:** **$4,448.62** (same commitment mix, different capacity policy).
- **Sum:** **$15,483.82**. The components form **one** modeled difference and must not be added again to the grand total.

Changing from the cheapest policy to the rolling-seven-day conservative policy increases the cost by **$916.79** over 78 days but eliminates **seven emergency provider-days in this synthetic replay**. The latter is not a production availability or SLA guarantee.

![Model cost comparison](../../../charts/day6_historical_strategy_cost_comparison.png)

### Operational costs and sensitivity

The simulator already assumes a **1.25× emergency-capacity price multiplier**, resizing overhead of **2%** of capacity changes and a **10%** buffer in both highlighted lagged strategies; these are not verified real provider charges. The Day 5 report separately varied a non-cash operational-risk penalty. A cost-first plan with seven emergency provider-days becomes less attractive than the zero-emergency alternative once the hypothetical consequence of each avoided emergency provider-day exceeds roughly **$130.97** ($916.79 ÷ 7). The penalty is a *decision preference*, not an additional invoice.

For the five-day spike, no modeled implementable policy achieves zero emergencies. The minimum-emergency strategy has two emergency provider-days at **$35,986.33**, $621.58 above the cheapest eight-emergency solution.

## 4. Unit-economics context

Daily synthetic Northwind order data gives **4,595,393** orders for the 92-day quarter and **3,979,022** for the separate 78-day model window. These files contain *order volume*, **not revenue, margin, fulfillment service mapping or cloud cost-center allocation**.

| Measure | Descriptive ratio |
|---|---:|
| Q3 billed cost / all synthetic Q3 orders | **$0.072394 per order** |
| Q3 effective cost / all synthetic Q3 orders | **$0.046544 per order** |
| Fixed-capacity modeled cohort cost / 78-day synthetic orders | $0.012247 per order |
| Cost-priority modeled cohort cost / same orders | $0.008356 per order |
| Low-emergency modeled cohort cost / same orders | $0.008586 per order |

The first two ratios are *cross-file descriptive summaries* of the synthetic organization. The last three are **illustrative normalization only**, not a proven cost per order: no evidence ties all Northwind orders to the selected AWS/Azure capacity being simulated. A true customer/order unit margin requires verified service attribution and sales revenue.

Cost per cloud *pricing unit* is separate from cost per customer order. Do not mix `PricingUnit='Hours'`, `GB` and other usage dimensions. The team's Week 2 service and resource models should continue grouping costs and quantities by provider/service/pricing unit, with zero quantity returning a blank rate; resource models exclude unidentifiable resources, whose aggregate costs need reconciliation.

## 5. Profit-margin impact: explicit hypothetical sensitivity only

**Profit margin cannot be computed from the provided documents.** There is no verified revenue, cost of goods sold, full expense statement, taxes paid, migration expenses or real cost savings. Instead, the `day6_illustrative_margin_sensitivity.csv` file computes the **cloud-only contribution margin**, using three expressly invented 78-day revenue inputs of $60,000, $100,000 and $150,000 for the **same selected workload cohort**.

`Illustrative cloud-only contribution margin = (assumed revenue − modeled cohort cloud cost) / assumed revenue`.

Example with **assumed $100,000 revenue** (not observed revenue):

| Strategy | Illustrative cloud-only contribution margin | Change vs fixed-capacity benchmark |
|---|---:|---:|
| Fixed-capacity all on-demand | 51.27% | — |
| Exact-usage all on-demand | 56.71% | +5.44 percentage points |
| Cost-priority modeled strategy | **66.75%** | **+15.48 percentage points** |
| Low-emergency modeled strategy | **65.83%** | **+14.57 percentage points** |

These are **not gross, operating or net company margins**. All expenses beyond the isolated hypothetical cloud cost are excluded. They do not prove improvements in customer-unit margins. Revenue consistency is an assumption and is *not* demonstrated by this model.

![Illustrative margin sensitivity](../../../charts/day6_illustrative_cloud_only_margin_sensitivity.png)

### Unobserved implementation costs

The separate sensitivity table explores one-time hypothetical transition costs of $0, $1,000 and $5,000. For the cost-priority strategy, the net modeled difference against the **fixed-capacity** benchmark becomes **$15,483.82**, **$14,483.82** and **$10,483.82**, respectively. Against the **exact-usage** benchmark, it becomes **$10,041.78**, **$9,041.78** and **$5,041.78**. These do not include migrations, performance failures, workforce costs or provider penalties. The real implementation cost is unknown.

## 6. Financial optimization implications

1. **Avoid commitment overbuying.** The Q3 source's $3,917 unused AWS commitment cost signals under-utilized *contracted spend*, not necessarily a cancellable invoice item. The relevant decision may be how to size the *next* purchase or use remaining covered hours, subject to commercial conditions.
2. **Optimize against a credible counterfactual.** The difference vs perfect exact-usage demand is smaller than the difference vs permanently provisioned fixed peak. Only compare like-for-like workloads with consistent accounting and time horizons.
3. **Account for reliability.** The minimum-cost historical-demand model requires seven provider-days of emergency capacity. A $916.79 fictional premium removes these in-sample, but the project has no actual SLA or capacity logs.
4. **Do not present unsupported savings as cash.** The cloud estate's actual invoiced amount is not proven reducible by any amount in the scenario matrix. Savings must be validated against production vendor pricing, existing contract constraints, migration costs and finance-approved baselines.
5. **Profit-margin analysis needs revenue.** The attached sensitivity shows how a reduction in a cost component *would* change a cloud-only margin under constant hypothetical revenue; real customer profit margins require sales and other cost allocations.
6. **Security remains separate.** Gitika's Power BI dashboard should not display these global scenario values within a tenant-level RLS context as if they were filtered to that tenant. Use a protected executive-only analysis page or re-run the optimization against genuinely approved cost-center-scoped inputs.

## 7. Gitika / Power BI handoff and next validation

- Use `day6_dashboard_kpi_data_contract.csv` to document cost definitions and authorization scope.
- `day6_modeled_strategy_comparison.csv` has **eight selection rows** (best cost and minimum emergency across four independent demand profiles), 78-day values only.
- `day6_nonoracle_candidate_scorecard.csv` has **60 implementable-in-principle model candidates** and excludes 12 oracle rows.
- Never join scenario output to `dbt_dim_tenant` on a fabricated account key or apply a visual-only filter as a substitute for RLS.
- Historical source full-company revenue and real margin remain **unavailable**; label any margin visual **illustrative** and default to an executive training/demo page.
- Gitika's Prophet forecast covers whole-cloud **usage-only BilledCost** and is **not the same scope** as our selected-cohort ListCost capacity proxy. Only use normalized growth indices as assumptions, per the separate Week 3 Day 6 analysis; do not sum their dollars.
- A live MySQL `dbt_fact_spend` check and RLS verification with a Viewer identity remain outstanding. Read-only SQL and the checklist are provided.

## 8. Reproducibility

This package contains its own copies of the input CSVs and scripts. Run from the package root:

```bash
python scripts/taeyun_week4_day6_financial_optimization.py
python -m unittest discover -s tests -p 'test_week4_day6*.py' -v
# Optional plots, requires matplotlib:
python scripts/taeyun_week4_day6_make_charts.py
```

Expected: **100/100 internal local checks** and **22/22 automated unit tests** passing, including an intentional-corruption rejection test. All result files go to `outputs/taeyun/week4/`. The package does **not** execute Gitika's MySQL, dbt, or Power BI environment. It does not activate RLS or grant any financial permissions.

## 9. Inputs, provenance and license

- The FinOps Desk, *FOCUS Analysis Exercise*, Q3 2026 fictional Northwind Analytics billing dataset. Source: https://finopscourse.com/resources/focus-analysis-exercise — **CC BY 4.0**. Its figures do not represent actual AWS, Microsoft or Google rates.
- `northwind_orders_2026-q3.csv` — synthetic daily Northwind order volumes provided for this project.
- `week3_day5_scenario_scorecard.csv` — generated from Taeyun's independently tested Week 3 Day 3–5 purchasing/scaling simulator; its parameters and caveats are documented in the previous GitHub-ready package.
- Shared team repository: https://github.com/gitikagrover14/Real-Time-Multi-Cloud-FinOps-Infrastructure-Unit-Economics-Engine . Reviewed `main` for dashboard and data-model alignment; no tracked team file overwritten.

**Final Day 6 conclusion:** The deliverable is an academically reproducible **scenario-based financial optimization and illustrative margin sensitivity analysis**, not verified company profit, realized cost savings, production RLS, or a recommendation to change existing commitments without further evidence.
