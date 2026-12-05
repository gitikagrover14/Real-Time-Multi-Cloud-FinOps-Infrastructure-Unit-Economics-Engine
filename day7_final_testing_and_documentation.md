# Week 3 — Day 7 | Final Testing and Documentation

**Project:** Real-Time Multi-Cloud FinOps & Infrastructure Unit Economics Engine  
**Contributor:** Taeyun — What-If Scenario Simulations & Infrastructure Cost Optimization  
**Review date:** 5 December 2026  
**Gitika source reviewed:** [`main`](https://github.com/gitikagrover14/Real-Time-Multi-Cloud-FinOps-Infrastructure-Unit-Economics-Engine), including `Project_Documentation.md` and `week3_day7_final_testing_documentation.ipynb`  
**Status:** Reproducible **local** completion. This does **not** certify Gitika's live MySQL/dbt system or live provider billing.

## 1. Objective

Perform one final end-to-end rerun of Taeyun's Week 3 purchasing, dynamic scaling, cost optimization and forecast-integration modules. Verify the input data, cost definitions, scenario consistency, model outputs and independent tests. Prepare the reproducible files and concise evidence for the next project review.

## 2. Scope and source data

The shared source is The FinOps Desk's **fictional** Q3 2026 FOCUS exercise (`focus_exercise_2026-q3.csv`, CC BY 4.0). It has **4,433 records**, three providers, and a 92-day period (1 July–30 September 2026). These are not real prices or customer bills.

| Q3 2026 source cost basis | Exact total |
|---|---:|
| All charge categories — BilledCost | $332,678.83 |
| All charge categories — EffectiveCost | $213,887.47 |
| **Usage only** — BilledCost | **$163,606.49** |
| **Usage only** — EffectiveCost | **$197,534.13** |

**Important distinction:** Gitika's published historical forecasting input aligns with **whole-cloud usage-only BilledCost**. Taeyun's scenario engine instead models **selected AWS and Microsoft covered workloads using synthetic on-demand ListCost equivalents and hypothetical commitment/capacity policies**. The forecast and optimization dollar totals must never be directly added or subtracted as if they were the same cost measure.

## 3. Reproducibility and test evidence

The following four scripts were **executed again locally in sequence**, followed by complete `unittest` discovery:

```bash
python scripts/taeyun_week3_day3_what_if_simulation.py
python scripts/taeyun_week3_day4_dynamic_scaling.py
python scripts/taeyun_week3_day5_optimization.py
python scripts/taeyun_week3_day6_validation_integration.py
python -m unittest discover -s tests -p 'test_week3_*.py' -v
```

The consolidated Day 7 runner executes the same sequence and validates the expected outputs:

```bash
python scripts/taeyun_week3_day7_final_validation.py
```

| Technical verification | Observed outcome |
|---|---:|
| Day 3 internal checks | 23 / 23 passed |
| Day 4 internal checks | 23 / 23 passed |
| Day 5 internal checks | 27 / 27 passed |
| Day 6 internal checks | 21 / 21 passed |
| **Total preceding workflow checks** | **94 / 94 passed** |
| Day 7 independent consistency checks | 29 / 29 passed |
| **Automated unittest cases, Days 3–7** | **103 / 103 passed** |

The runner writes `day7_final_validation_results.json`, its CSV scorecard, source SHA-256 fingerprints, and execution logs under `outputs/taeyun/week3/day7_runlogs/`. The final test count includes **15 new Day 7 independent tests** alongside 88 previously implemented tests. These are separate from the 94 built-in application checks.

## 4. Week 3 model architecture and achievements

**Day 1 — Baseline preparation.** Inspected spending, source measures, AWS Savings Plan and Azure reserved-instance coverage. Documented that the upfront commitment payment cannot be treated as Q3 operating expense in addition to the Q3 amortization.

**Day 2 — Reserved versus on-demand.** Calculated Q3 list-rate-equivalent comparisons for selected covered AWS and Azure workloads; these are synthetic historical comparisons, not new contract quotes.

**Day 3 — Purchasing what-if engine.** Generated 180 cross-provider commitment/demand combinations from 5 demand assumptions and 6 commitment fractions. The daily underlying data contains 5,520 provider-day records.

**Day 4 — Dynamic scaling.** Simulated 72 combined purchasing + scaling cases across four demand profiles, three purchasing plans and six scaling strategies (five implementable within the model plus one perfect-knowledge benchmark). Only 78 days (15 July–30 September 2026) are scored after a 14-day calibration window.

**Day 5 — Optimization comparisons.** Evaluated lowest modeled cost, reliability-constrained choices, policy regret and switching/resize trade-offs; the perfect-information policy is excluded from deployable recommendations.

**Day 6 — Sensitivity and forecasting bridge.** Replayed and matched the 72 Day 4/5 scenarios; generated 1,620 operating-parameter sensitivity simulations and 135 forecast-derived demand stress cases. Whole-cloud forecast dollar amounts were converted into **relative demand-index assumptions**, not used as AWS/Azure cash forecasts.

## 5. Main optimization findings

**At historical synthetic demand (a Q3-pattern, 78-day replay):**

| Selection criterion | Purchasing and scaling policy | Modeled cost | Emergency provider-days |
|---|---|---:|---:|
| Lowest modeled cost, non-oracle | 75% AWS / 100% Azure reference commitment; previous-day demand + 10% buffer | **$33,248.24** | **7** |
| Lowest cost with zero modeled emergency | 75% AWS / 100% Azure; preceding 7-day maximum + 10% buffer | **$34,165.03** | **0** |

The no-emergency condition adds **$916.79** (about **2.76%**) to the cheapest modeled 78-day cost. Emergency provider-days are *hypothetical instant-capacity fallback requirements*, not actual outages. Zero modeled emergency does not certify high availability.

**Other demand scenarios:**

| Demand pattern | Lowest modeled, non-oracle 78-day cost | Selected commitment/scaling | Emergency provider-days |
|---|---:|---|---:|
| 20% lower | $27,594.70 | Mixed AWS 75% / Azure 100%; previous-day +10% | 0 |
| Historical reference | $33,248.24 | Mixed AWS 75% / Azure 100%; previous-day +10% | 7 |
| 20% higher | $39,547.11 | AWS 100% / Azure 100%; previous-day +10% | 0 |
| Synthetic five-day spike | $35,364.75 | Mixed AWS 75% / Azure 100%; previous-day +10% | 8 |

The spike profile has **no feasible zero-emergency non-oracle strategy among those tested**. More safety buffer or purchasing commitment alone cannot be claimed to eliminate all operational shortfalls.

## 6. Forecast integration with Gitika

Gitika's [`quarterly_spending_forecast.csv`](https://github.com/gitikagrover14/Real-Time-Multi-Cloud-FinOps-Infrastructure-Unit-Economics-Engine/blob/main/quarterly_spending_forecast.csv) forecasts **usage-only BilledCost across all three cloud providers** for Q4 2026–Q2 2027, whereas Taeyun's modeled costs concern selected AWS/Azure workloads only. Our stress bridge converts each quarterly **average daily** forecast into a relative index normalized to Q4 central. It assumes (for demonstration only) that this relative whole-cloud spending change approximates selected workload demand change.

| Gitika forecast reference | Relative central demand index | Lowest modeled cost in a fresh **78-day Q3-pattern replay** | Emergencies |
|---|---:|---:|---:|
| Q4 2026 | 1.000× | $33,248.24 | 7 |
| Q1 2027 | 1.170× | $38,811.64 | 0 |
| Q2 2027 | 1.342× | $45,444.95 | 7 |

**These rows are not future-quarter spending predictions.** The forecast quarters are only labels for hypothetical growth multipliers; each output has the *same 78-day historical pattern and scoring horizon*. Its forecasts were not retrained here. Gitika's own published model validation uses one 73-day training / 19-day testing split (Prophet vs ARIMA) and therefore has limited long-range calibration evidence.

## 7. Data and operational limitations

1. **Synthetic data:** Fictional company, prices, discounts, resource metadata and workloads. No realized savings can be asserted.
2. **Invented commitment flexibility:** The model lets commitment sizes vary fractionally, which does not mean previously purchased one-year contracts can be cancelled or resized.
3. **Capacity proxy:** Uses ListCost-equivalent USD/day, not CPU utilization, machines, instance sizes or service-performance constraints.
4. **Assumed operations:** Capacity fallback availability, emergency cost premium, resizing overhead and buffers are hypothetical.
5. **Scope mismatch:** Gitika's whole-cloud usage-only cash-based forecast cannot be interpreted as physical AWS/Azure demand or combined directly with the simulation cost proxy.
6. **Forecast uncertainty:** Three quarters projected from one synthetic Q3, with a September anomaly and a single holdout split; long-range projections need stronger out-of-sample validation.
7. **No live end-to-end certification:** We did **not** log into Gitika's MySQL/dbt instance, rerun Prophet/ARIMA, or deploy scaling actions.
8. **Current-quarter caveat:** Q4 2026 began on 1 October 2026; by this 5 December 2026 review, some forecast dates have elapsed, but no observed Q4 actual-spend reconciliation was supplied.

## 8. Handoff and next verification steps

- Upload the **new** Day 7 report, finalizer, test, notebook, JSON scorecard, provenance file, summarized result CSVs and charts under their respective `docs/`, `scripts/`, `tests/`, `notebooks/` and `outputs/taeyun/week3/` paths.
- Keep Gitika's original model/source files unchanged; **merge**, do not overwrite. The accompanying ZIP also contains the Day 3–6 dependencies to permit independent reproduction from a clean checkout.
- Gitika should confirm the definition of her forecasting target, source/charge-category exclusions, and whether the project review presents baseline billed cash, amortized EffectiveCost, or an optimization proxy.
- If needed, obtain provider-specific AWS/Azure workload forecasts, real CPU/utilization data and contract price terms before making any operational purchasing recommendations.
- Source and code history are documented in `day7_source_provenance.csv` and `data/taeyun/week3/SOURCE_ATTRIBUTION_DAY6.md`.

## 9. Review visualizations

These diagrams are synthetic-model visualizations, not actual realized cost-savings charts.

![Cost versus simulated emergency-capacity days](../../../outputs/taeyun/week3/day7_cost_reliability_tradeoff.png)

![Lowest-cost hypothetical policy across demand profiles](../../../outputs/taeyun/week3/day7_historical_scenario_comparison.png)

![Quarter-indexed stress-test replay, not quarter cash forecasts](../../../outputs/taeyun/week3/day7_forecast_stress_replay.png)

## 10. Evidence artifacts

- `outputs/taeyun/week3/day7_final_validation_results.json` — final acceptance status, check list and key metrics.
- `outputs/taeyun/week3/day7_validation_scorecard.csv` — internal upstream check totals.
- `outputs/taeyun/week3/day7_optimization_decision_matrix.csv` — historical-demand selection comparison.
- `outputs/taeyun/week3/day7_forecast_stress_summary.csv` — forecast-induced *stress*, not a future cost forecast.
- `outputs/taeyun/week3/day7_source_provenance.csv` — source and script SHA-256 fingerprints.
- `outputs/taeyun/week3/day7_runlogs/` — rerun execution evidence and test output.
- `tests/test_week3_day7_finalization.py` — independent regression tests.

**Attribution:** The FinOps Desk, *FOCUS exercise: Northwind Analytics, Q3 2026*, CC BY 4.0: https://finopscourse.com/resources/focus-analysis-exercise. Forecast output and project documentation: Gitika Grover, project repository. Code/results represent a synthetic educational prototype, not recommendations to buy cloud commitments.
