# Week 3 — Day 6 | Scenario Validation, Sensitivity Analysis & Forecast Integration

**Project:** Real-Time Multi-Cloud FinOps & Infrastructure Unit Economics Engine  
**Workstream:** Taeyun — What-if Simulations and Infrastructure Cost Optimization  
**Basis:** Q3 2026 synthetic FOCUS dataset; Gitika's GitHub `main` branch reviewed 3 December 2026.  
**Result status:** **Local checks passed.** Not a live MySQL/dbt run, production deployment, or actual cloud savings calculation.

## 1. Objective and scope

Validate Taeyun's Week 3 Days 3–5 historical purchasing/scaling scenarios, test whether scenario selections change when operational assumptions vary, and connect the optimization analysis to Gitika's multi-quarter usage-spend forecasts **without mixing incompatible monetary measures or time horizons**.

The original model is a **78-day comparison** (15 July–30 September 2026), calibrated using the preceding 14 days. The source billing data is wholly synthetic. Capacity and usage are expressed in **fictional on-demand list-price-equivalent USD**, not measured cloud CPU hours, instance counts, or actual procurement quotations.

## 2. Source verification

| Input | Observation | Check |
|---|---:|---|
| Q3 original billing export | 4,433 records | Read and reconciled |
| All charge categories: BilledCost | $332,678.83 | Exact |
| All charge categories: EffectiveCost | $213,887.47 | Exact |
| Usage-only BilledCost | $163,606.49 | Matches Gitika's 92-day historical spending dataset |
| Usage-only EffectiveCost | $197,534.13 | Matches her usage-only effective-cost series |
| Day 3 daily scenario records | 5,520 | 60 provider-demand-commitment series × 92 days |
| Day 4 original combined scenario results | 72 | All replayed and reconciled |
| Day 5 original scenario scorecard | 72 | All replayed and reconciled |

**Financial scope warning:** Gitika's training target is **whole-cloud usage-only BilledCost**, whereas Taeyun's purchasing/scaling model covers a *selected AWS and Microsoft* list-price proxy. The dollar differences from these two analyses must **not** be added, subtracted, or compared as if they were the same spending measure.

## 3. Tests performed and outcomes

- **21/21** built-in validation checks passed. They include source total reconciliation, all 72 Day 4/5 regression comparisons, forecast interval plausibility, cost-component identities, fully enumerated scenario keys, and nonnegative costs.
- **17/17** additional automated unittest cases passed. These explicitly include a corrupted-source detection case, data integrity, forecast-interval error handling, original baseline recovery and non-oracle policy filtering.
- The original default **75% AWS / 100% Azure + previous-day scaling** replay was reproduced at **$33,248.24**, with **7 emergency provider-days**.
- The lowest-cost strategy with **zero** emergency days at historical demand was **75% AWS / 100% Azure + seven-day rolling-maximum scaling** at **$34,165.03**, a modeled **$916.79** higher cost.
- No modeled non-oracle policy in the **five-day September spike** scenario achieves zero emergency provider-days. This reflects the model's information and response assumptions, not verified cloud service availability.

## 4. Sensitivity analysis — operational assumptions

The existing Day 4 simulation engine was run without changing its demand-generation logic or financial accounting. Three assumptions were varied independently:

| Assumption | Tested settings | Meaning |
|---|---|---|
| Provisioning safety buffer | 1.00×, 1.10×, 1.20× | Planned on-demand coverage above a prior-demand estimate |
| Emergency price multiplier | 1.00×, 1.25×, 1.50× | Hypothetical cost of unplanned capacity |
| Resizing overhead rate | 0%, 2%, 5% | Hypothetical cost associated with capacity changes |

Together with four demand profiles, three purchasing plans and five **operationally implementable** scaling policies, this yields **1,620 scenario combinations** (4 × 3 × 3 × 3 × 3 × 5). The perfect-information 'oracle' remains excluded from the deployable rankings. Policy names such as `lag1_buffer_10pct` identify the existing policy family; **the actual tested buffer is given by `buffer_multiplier`**, which may differ from 10% in the sensitivity output.

At historical demand, an emergency multiplier of 1.25×, and 2% resizing overhead:

| Buffer | Lowest-cost plan | Cost in 78-day simulation | Emergency provider-days |
|---|---|---:|---:|
| 0% | 75% AWS / 100% Azure + previous-day scaling | $32,672.56 | 11 |
| 10% | 75% AWS / 100% Azure + previous-day scaling | $33,248.24 | 7 |
| 20% | 75% AWS / 100% Azure + previous-day scaling | $33,824.07 | 7 |

A larger buffer increases planned-capacity costs and does not guarantee complete avoidance of shortfalls. The base purchasing/scaling selection is stable under the 27 tested combinations of buffer, emergency premium and resize overhead at historical demand. This is **model robustness within a narrow scenario grid**, not evidence of real-world optimality.

## 5. Integrating Gitika's forecast as a *growth index*

Gitika's [`quarterly_spending_forecast.csv`](https://github.com/gitikagrover14/Real-Time-Multi-Cloud-FinOps-Infrastructure-Unit-Economics-Engine/blob/main/quarterly_spending_forecast.csv) provides projected **whole-cloud usage-billed spending** for Q4 2026, Q1 2027, and Q2 2027, with lower and upper estimates.

The bridge computes:

`scenario_demand_index = (forecast_quarter_spend / days_in_quarter) / (Q4_2026_central_forecast_spend / 92)`

and applies that index to Day 3's Q3 **selected-provider eligible demand proxy**, holding hypothetical commitments fixed. Every result remains a **78-day Q3-pattern replay** with a stress multiplier, *not an actual calendar-quarter forecast*. It is an assumption that whole-cloud usage-billed growth approximates selected AWS/Azure list-price workload growth.

| Forecast quarter | Lower index | Central index | Upper index |
|---|---:|---:|---:|
| Q4 2026 | 0.764× | 1.000× | 1.236× |
| Q1 2027 | 0.935× | 1.170× | 1.405× |
| Q2 2027 | 1.105× | 1.342× | 1.577× |

Nine forecast-band assumptions × three procurement plans × five deployable scaling policies produce **135 additional stress cases**. The forecast's lower/upper estimates are **not scenario probabilities** and are not calibrated for this transferred workload.

**Central-band stress replay (same 78-day horizon in each row):**

| Forecast-derived demand | Lowest tested modeled cost | Plan and scaler | Emergency provider-days |
|---|---:|---|---:|
| Q4 2026 central (1.000×) | $33,248.24 | 75% AWS / 100% Azure; previous-day | 7 |
| Q1 2027 central (1.170×) | $38,811.64 | 100% AWS / 100% Azure; previous-day | 0 |
| Q2 2027 central (1.342×) | $45,444.95 | 100% AWS / 100% Azure; previous-day | 7 |

These **are not forecasts of Q4/Q1/Q2 spend**; they measure the sensitivity of the **same 78-day simulated Q3 purchasing/capacity experiment** to forecast-derived growth rates. The Q1–Q2 switch reflects modeled demand covering more commitment capacity; it cannot establish that an existing Savings Plan can be modified.

## 6. Findings, coordination and limitations

1. **Financial reconciliation:** Original all-charge totals and Gitika's usage-only totals are different by construction. The correct common basis must be selected before presenting a combined forecast/optimization dashboard.
2. **Policy trade-off:** At the historical baseline, eliminating modeled emergency-capacity days costs an additional $916.79 over the 78-day simulation relative to the cheapest tested policy.
3. **Demand growth sensitivity:** Higher forecast-derived demand favors the modeled reference-sized commitments in the restricted tested grid. This is a hypothetical purchasing decision, not a financial procurement recommendation.
4. **Risk calibration:** Emergency premium, resize cost, response times, and safety buffers were assumed. No real instance inventory, burst performance, SLA penalties, reservation contract terms or on-demand price quotes were available.
5. **Forecast uncertainty:** Gitika's historical model uses only one synthetic quarter; large anomalies and an extrapolation to multiple quarters limit trust in longer-run scenario conclusions.
6. **Practical integration:** Gitika may export usage-cost growth indexes or provider-specific eligible demand forecasts. The preferred future improvement is **provider/charge-appropriate** forecasts, rather than multiplying the entire multi-cloud historical spend forecast into only AWS and Azure workloads.
7. **No live database claim:** Gitika's published forecast was read from the repository. No direct MySQL or dbt connection was available to independently re-execute her pipeline.

## 7. GitHub-ready outputs

- `scripts/taeyun_week3_day6_validation_integration.py`: main fully reproducible audit and integration logic.
- `scripts/taeyun_week3_day4_dynamic_scaling.py`: unmodified dependency for reproducibility of the earlier dynamic scaling model.
- `tests/test_week3_day6_validation_integration.py`: 17 independent tests.
- `outputs/taeyun/week3/day6_baseline_regression.csv`: 72 legacy Day 4/5 scenario reconciliations.
- `outputs/taeyun/week3/day6_assumption_sensitivity.csv`: 1,620 parameter combinations.
- `outputs/taeyun/week3/day6_assumption_policy_choices.csv`: cost-first and reliability-first selections.
- `outputs/taeyun/week3/day6_forecast_growth_factors.csv`: nine growth indexes derived from Gitika's quarterly forecast.
- `outputs/taeyun/week3/day6_forecast_bridge_scenarios.csv`: 135 Q3-pattern stress replays.
- `outputs/taeyun/week3/day6_forecast_bridge_policy_choices.csv`: stress-test selection comparisons.
- `outputs/taeyun/week3/day6_validation_results.json`: 21 successful built-in tests and complete source hashes.
- `notebooks/week3_day6_validation_integration.ipynb`: reproducible walkthrough.

**Interpretation:** All calculations are locally validated and suitable for academic scenario analysis. Live environment re-execution and Gitika's approval of the forecast-to-demand assumption remain to be completed jointly.

## Attribution

Dataset: The FinOps Desk, *FOCUS exercise: Northwind Analytics, 2026 Q3*, CC BY 4.0, https://finopscourse.com/resources/focus-analysis-exercise. Forecast snapshot and dbt context: Gitika Grover, project repository. All cloud prices and company records are synthetic; no actual client billing or real rate quotes are represented.
