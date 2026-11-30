# Week 3 — Day 3: What-If Scenario Model Development

**Task owner:** Taeyun (Member 2)  
**Workstream:** What-If Scenario Simulations & Infrastructure Cost Optimization  
**Project:** Real-Time Multi-Cloud FinOps & Infrastructure Unit Economics Engine  
**Status:** Completed **local scenario development and validation**; live MySQL/dbt integration and future procurement decisions not performed.  
**Baseline:** Northwind Analytics synthetic billing data, 1 July–30 September 2026 (92 days).

## 1. Objective and scope

Build a reproducible Python model comparing alternative **commitment sizes**, **on-demand overflow**, and **hypothetical changes in covered workload demand**. The design allows AWS and Azure commitment decisions to be varied **independently**, rather than assuming both must follow the same purchasing policy. This is a fixed-capacity purchasing *what-if* exercise; automated day-to-day scaling is reserved for **Day 4**.

This report addresses only the synthetic AWS Savings Plan and Azure VM reservation cohorts. It does **not** project the entire cloud estate, reproduce market prices, modify existing contracts, or calculate a full-term return on a commitment. The source's FOCUS field names are used without treating the practical subset as a complete production FOCUS implementation.

## 2. Source verification

- Source: `data/taeyun/week3/focus_exercise_2026-q3.csv`, 4,433 records, 26 columns, AWS/Microsoft/Google Cloud; **fictional training data** released by The FinOps Desk under CC BY 4.0.
- Reconciliation: `data/taeyun/week3/day2_purchasing_comparison.csv` from the completed Day 2 analysis. The model **fails** if the two files disagree on eligible covered costs or Q3 recognized commitment costs.
- GitHub `main` review on 30 November 2026: Gitika's `day3_forecasting_models.ipynb`, `historical_cloud_spending.csv`, and unit-economics SQL models. Her forecast currently targets overall daily **BilledCost**, whereas the present comparisons use *eligible commitment-covered* **ListCost**. They are **different bases** and must not be joined without the correct eligibility filters and units.

| Verified historical input | AWS Savings Plan | Microsoft Azure reservation |
|---|---:|---:|
| Q3 covered usage at synthetic `ListCost` (on-demand equivalent proxy) | $46,950.00 | $5,086.68 |
| Q3 recognized fixed commitment `EffectiveCost` | $37,720.00 | $3,069.00 |
| Observed unused commitment `EffectiveCost` | $3,917.00 | $0.00 |
| Historical purchase cash billed | $149,650.00 (one-year upfront) | $3,069.00 (three monthly payments) |
| Maximum observed covered daily `ListCost` | $569.48/day | $55.29/day |

**Accounting safeguard:** The AWS $149,650 upfront purchase and Azure purchase rows are **not added again** to Q3 commitment `EffectiveCost`. AWS's modeled Q3 recognized cost is $410 × 92 days = $37,720. The historical *cash* position and *amortized cost* position are distinct.

## 3. Simulation assumptions and formulas

### Parameters

1. **Demand multipliers:** `0.60`, `0.80`, `1.00`, `1.20`, `1.50` of each provider's actual Q3 eligible daily synthetic ListCost. These represent -40%, -20%, no change, +20% and +50% demand sensitivity, **not forecasts**.
2. **Commitment sizing:** `0`, `0.25`, `0.50`, `0.75`, `1.00`, `1.25` of a reference commitment. `0` is all on-demand; `1` is historical reference-sized commitment; `1.25` is an over-commitment example.
3. **Capacity proxy:** For each provider, maximum observed *daily covered ListCost*: AWS `$569.48/day`, Azure `$55.29/day`. This is a calibration in **USD of on-demand-equivalent covered usage**, **not** measured vCPU, RAM or storage capacity, SKU entitlement or contractual utilization.
4. **Fixed commitment spend:** Daily Q3 historical used plus unused `EffectiveCost`, multiplied by the chosen fraction. The assumption that a new partial commitment is available at *exactly proportional price and capacity* is fictional and unverified.
5. **Overage:** Eligible demand above the hypothetical covered capacity uses the same synthetic `ListCost` proxy as on-demand spend. All other provider spending is held outside the matched cohort comparison.

### Daily calculation (separately for AWS and Azure)

For date *t*, provider *p*, demand multiplier *m*, and hypothetical commitment fraction *f*:

```text
D[t,p]          = historical covered ListCost[t,p] × m
Capacity[p]     = max historical daily covered ListCost[p] × f
Fixed[t,p]      = historical daily recognized commitment EffectiveCost[t,p] × f
Covered[t,p]    = min(D[t,p], Capacity[p])
Overflow[t,p]   = max(0, D[t,p] - Capacity[p])
Unused[t,p]     = max(0, Capacity[p] - D[t,p])  # list-price-proxy capacity, not USD loss
ScenarioCost[p] = SUM_t(Fixed[t,p] + Overflow[t,p])
OnDemand[p]     = SUM_t D[t,p]
CostAdvantage   = OnDemand - ScenarioCost
```

The CSV also provides an **indicative** allocated unused fee derived proportionally from the modeled unused capacity. This is **not the original vendor accounting field**. It is not added as an extra cost, because it is already included in `Fixed`.

**Recalculation discipline:** For each hypothetical demand profile, the corresponding on-demand reference is recomputed. Comparing an increased-demand commitment to the *unchanged* historical on-demand bill would be invalid.

## 4. Results from the completed scenario grid

The model evaluates **60 provider-level cases** (5 demand assumptions × 6 commitment sizes × 2 providers), then all **180 cross-provider purchasing combinations** (5 demand assumptions × 6 AWS sizes × 6 Azure sizes). It also produces **5,520 daily provider-policy observations**, supporting a future time-dependent scaling model.

### At 100% of historical demand (illustrative Q3 replay)

| Purchasing policy | Q3 eligible workload cost | Lower than all on-demand proxy |
|---|---:|---:|
| AWS 0%, Azure 0% (all on-demand) | $52,036.68 | $0.00 |
| AWS 50%, Azure 50% | $43,691.76 | $8,344.92 |
| AWS 100%, Azure 100% (reference size) | $40,789.00 | $11,247.68 |
| **AWS 75%, Azure 100%** | **$39,014.88** | **$13,021.80** |
| AWS 125%, Azure 50% | $51,227.84 | $808.84 |

In this artificial procurement grid, the 75%-AWS/100%-Azure case costs **$1,774.12 less** than the reference-sized case at historical demand, but this **cannot** be interpreted as attainable savings from modifying already purchased commitments. The lower AWS level would generate on-demand overflow that is explicitly included in the modeled cost.

### Lowest modeled cost within the tested grid, by demand sensitivity

| Assumed eligible demand | AWS fraction | Azure fraction | All-on-demand proxy | Minimum modeled cost | Hypothetical cost advantage |
|---|---:|---:|---:|---:|---:|
| 60% | 50% | 50% | $31,222.01 | $23,465.61 | $7,756.40 |
| 80% | 75% | 75% | $41,629.34 | $32,127.13 | $9,502.21 |
| 100% | 75% | 100% | $52,036.68 | $39,014.88 | $13,021.80 |
| 120% | 100% | 125% | $62,444.02 | $46,681.14 | $15,762.88 |
| 150% | 125% | 125% | $78,055.02 | $58,664.03 | $19,390.99 |

*These are minima only across the five discrete demand assumptions and six discrete commitment sizes; they are not optimized vendor purchases or predictive savings estimates.* Under low demand, excessive commitment sizing can produce a **negative** cost advantage because fixed costs persist while covered demand falls.

![Sensitivity of equal-sized commitment strategies](../../../outputs/taeyun/week3/day3_commitment_sensitivity.png)

![Modeled purchasing cost across demand sensitivities](../../../outputs/taeyun/week3/day3_policy_cost_frontier.png)

## 5. Validation, test coverage and reproducibility

- **23/23 internal checks passed**, covering source and Day 2 reconciliation, expected cohort costs and capacity proxies, row counts, model identities, all-on-demand behavior, current-sized baseline replay, and low-demand downside risk.
- **27/27 independent `unittest` cases passed**, covering invalid inputs, source schema and Day 2 mismatch detection, zero commitment, zero demand, overflow, capacity underutilization, cost identities, daily row count and full build outputs.
- Historical 100%-size scenario at 100% demand produces **$40,789.00** commitment cost, **$52,036.68** synthetic on-demand-equivalent cost and **$11,247.68** difference, matching the prior Day 2 result.
- The full source billing dataset remains **unaltered**. All scenario metrics are derived into separate CSV/JSON outputs; Python `Decimal` is used for accurate monetary arithmetic and displayed results are rounded to cents.

Run from the root of the package (Python 3.9+; core model uses standard library only):

```bash
python scripts/taeyun_week3_day3_what_if_simulation.py
python -m unittest discover -s tests -p test_week3_day3_what_if_simulation.py -v
# Optional plots: requires matplotlib
python scripts/taeyun_week3_day3_plot_results.py
```

## 6. Scope, risks and next steps

**Do not turn this scenario ranking into a real purchase recommendation:** the dataset is entirely synthetic, the capacity calibration is an on-demand-cost proxy rather than entitlement units, and real provider minimums, cancellation policies, prices, financing costs, SKU/region compatibility and long-run usage are unknown. Existing AWS capacity is **prepaid for a full year**; hypothetical size changes do not undo that cash commitment. Azure reserved capacity similarly cannot be assumed fractionally divisible at unchanged pricing. Google Cloud synthetic `x_Credits`, taxes, credits, adjustments and unrelated on-demand spend are excluded from this matched comparison.

**Day 4:** Add dynamic scaling driven by daily load/usage requirements, capacity floors, scale-up/down costs and resource-level operational constraints; do not assume spending can always be scaled proportionally to demand.

**Days 5–6:** Perform sensitivity/financial-risk comparisons. To incorporate Gitika's forecasts, request a provider/eligible-workload-specific **future daily demand estimate** or a justified bridge from her total daily **BilledCost** forecast into the same eligible `ListCost` units and a matching forecast date horizon. A whole-cloud BilledCost forecast cannot be substituted directly for covered usage demand in this model.

## 7. Files delivered

| File | Purpose |
|---|---|
| `scripts/taeyun_week3_day3_what_if_simulation.py` | Reproducible, provider-specific what-if engine; no third-party dependencies |
| `scripts/taeyun_week3_day3_plot_results.py` | Optional chart generator |
| `tests/test_week3_day3_what_if_simulation.py` | Automated regression tests |
| `notebooks/week3_day3_what_if_scenarios.ipynb` | Interactive analysis and visualization |
| `outputs/taeyun/week3/day3_provider_policy_scenarios.csv` | All 60 provider-level cost and coverage cases |
| `outputs/taeyun/week3/day3_combined_scenario_matrix.csv` | All 180 combined policy outcomes |
| `outputs/taeyun/week3/day3_daily_scenario_detail.csv` | All 5,520 provider-day-policy rows |
| `outputs/taeyun/week3/day3_selected_policy_examples.csv` | 25 illustrative choices for review |
| `outputs/taeyun/week3/day3_best_policies_by_demand.csv` | Five grid-minimum results, not vendor recommendations |
| `outputs/taeyun/week3/day3_assumptions_register.csv` | Explicit source facts, modeling hypotheses and limitations |
| `outputs/taeyun/week3/day3_validation_results.json` | Data hashes, calibration and internal checks |
| `scripts/week3_day3_mysql_eligible_cost_reconciliation.sql` | Read-only optional MySQL verification for Gitika |

## 8. Attribution

Dataset: The FinOps Desk, *FOCUS Exercise – Northwind Analytics 2026 Q3*, CC BY 4.0. Original source and attribution: <https://finopscourse.com/resources/focus-analysis-exercise>. No production provider prices or real customer billing information are represented.
