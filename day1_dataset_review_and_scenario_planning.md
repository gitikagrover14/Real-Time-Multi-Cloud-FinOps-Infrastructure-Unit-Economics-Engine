# Week 3 — Day 1: Dataset Review & What-If Scenario Planning

**Owner:** Taeyun (Member 2)  
**Project:** Real-Time Multi-Cloud FinOps & Infrastructure Unit Economics Engine  
**Focus:** What-if scenario simulations and infrastructure cost optimization  
**Status:** Day 1 source review, baseline generation and scenario planning **completed**; Day 2–7 simulations **not yet run**.

## 1. Objective and scope

Prepare an auditable baseline and document inputs needed to compare **reserved commitments against on-demand purchasing**, and later evaluate **dynamic scaling**, without changing Gitika's dbt/forecasting work. Day 1 includes dataset inspection, cost-basis separation, eligibility mapping, source verification, and scenario assumptions—not yet projected savings.

## 2. Dataset and provenance

- **Primary files:** `focus_exercise_2026-q3.csv` (publisher source), `focus_cleaned_2026-q3.csv` (Taeyun's Week 1 processing), `northwind_orders_2026-q3.csv` (supplementary business activity).
- **Source:** The FinOps Desk, *FOCUS Analysis Exercise*, fictional Northwind Analytics. The publisher marks all costs and usage values as **synthetic** and distributes the data under **CC BY 4.0**.
- **Period:** 2026-07-01 through 2026-09-30 (92 days). **4,433 rows, 26 source columns**, three providers (AWS 2,675; Microsoft 927; Google Cloud 831). All costs USD.
- **Gitika's related GitHub assets (reviewed on `main`):** `historical_cloud_spending.csv`, `day1_week3_forecasting_eda.ipynb`, `stg_billing.sql`, `service_unit_economics.sql`, `resource_unit_economics.sql`. Her historical daily extract is for forecasting; the **billing ledger** below is the authoritative Day 1 scenario baseline. Do not equate time-series columns to full-quarter financial totals without reconciling filters and included charge types.

## 3. Verified financial baseline

| Cost basis | All charges, Q3 2026 | Usage charges only |
|---|---:|---:|
| ListCost | $384,715.51 | $215,643.17 |
| ContractedCost | $384,715.51 | $215,643.17 |
| BilledCost | $332,678.83 | $163,606.49 |
| EffectiveCost | $213,887.47 | $197,534.13 |

**Interpretation:** BilledCost captures invoice cash (including an AWS one-year up-front purchase). EffectiveCost reflects attributed/amortized usage. These figures are *not interchangeable* and **must not be added together**. Scenarios should compare costs with matching workload, time horizon and cost definition.

| Charge category | Rows | Treatment in future simulations |
|---|---:|---|
| Usage | 4,418 | Main starting point; distinguish covered, uncovered, unused and recurring usage |
| Purchase | 4 | Model cash commitments separately from amortized usage |
| Tax | 9 | Keep outside workload scaling; set separate tax assumptions if modeling future invoices |
| Credit | 1 | Keep discrete one-off rather than treating as recurring usage savings |
| Adjustment | 1 | Keep separately unless a recurrence assumption is justified |

### Observed commitment facts (not vendor price quotes)

- **AWS Savings Plan:** One synthetic all-upfront purchase with **$149,650.00 BilledCost**; associated quarter **$33,803.00 Used + $3,917.00 Unused EffectiveCost = $37,720.00**. Its modeled duration is 365 days, so the quarter recognizes only part of the one-year cash commitment. Its 47 unused commitment rows begin 2026-08-15.
- **Microsoft Azure reservation:** Three synthetic monthly purchase rows, **$3,069.00 BilledCost** for the quarter; covered VM usage reflects **$3,069.00 Used EffectiveCost**.
- **Google Cloud:** No commitment ID in the source; flattened `x_Credits` totals **-$6,861.36**. This is a **dataset-specific simplification**, not a price quote or directly comparable reserved-capacity purchase.

## 4. Data readiness findings

- **Original vs. cleaned:** Same **4,433** rows, unchanged four main monetary totals and unchanged provider/charge counts; **0 exact duplicates**.
- **Missing information:** **58 blank regions**, **333 blank ResourceId records**, **10 blank Tags**. Missing values are retained as such; they are not imputed as real regions, machines or teams.
- **Daily order metrics:** Optional **92** records available for later business-unit economics. Do not join daily orders directly to raw billing rows; first aggregate billing by date to avoid fan-out.
- **PricingQuantity:** Values span **different units** (`Hours`, `GB`, `TiB`, `vCPU-Seconds`, etc.). Only sum or divide quantities **within a common `PricingUnit`**, service and workload group.
- **Cloud unit rates:** The file contains synthetic costs and pricing quantities, but not verified live rate cards, negotiated reservation offers, capacity utilization, SLA requirements or workload forecasting assumptions.

## 5. Proposed modeling approach for Days 2–6

| Candidate comparison | Baseline source | Needed for valid simulation | Planned treatment |
|---|---|---|---|
| AWS compute: on-demand vs. Savings Plan | EC2 Usage, Purchase, Used/Unused commitments | Like-for-like workload, annual term, on-demand tariff and commitment coverage | Separate current amortized cost from sunk upfront payment; show underutilization risk |
| Azure VM: on-demand vs. reservation | VM Usage, monthly Purchase rows | Same SKU/region, hourly requirement, reservation term/price | Compare full-term options on a common date and workload basis |
| Google compute commitment scenario | Compute Engine usage and synthetic `x_Credits` | Comparable on-demand/commitment conditions | Treat existing credit data as contextual; do not infer actual CUD pricing |
| Dynamic scaling | Usage-only daily service/resource series | Demand forecast, resource load/capacity, min capacity and SLA | Use clearly disclosed **hypothetical** elasticity or utilization assumptions; not “actual savings” |
| Combined purchasing + scaling | Above model outputs | Consistent scenario dates, resource eligibility and cost basis | Report baseline, simulated cost, incremental savings, sensitivity and residual risk |

**Scenario assumptions register:** See `outputs/taeyun/week3/day1_assumptions_register.csv`. The price, term, coverage, demand and elasticity inputs are all explicitly marked `NEEDS_INPUT` until adopted with Gitika. No provider prices or achieved savings are invented at Day 1.

## 6. Generated artifacts

| File | Purpose |
|---|---|
| `day1_baseline_summary.json` | Counts, USD reconciliations, checks and input SHA-256 hashes |
| `day1_provider_charge_ledger.csv` | Provider/charge-category totals, including non-usage items |
| `day1_usage_service_baseline.csv` | **Usage-only** service-level data, separated by pricing unit and frequency |
| `day1_daily_usage_baseline.csv` | **Usage-only**, date-granular input for later scenario calculations |
| `day1_commitment_inventory.csv` | Purchase, used and unused commitment observations |
| `day1_assumptions_register.csv` | Explicit outstanding parameters for Day 2 onward |
| `day1_scenario_data_contract.csv` | Model input dictionary and relationship to Gitika's models |
| `scripts/taeyun_week3_day1_prepare_baseline.py` | Reproducible, standard-library Python pipeline |
| `tests/test_week3_day1_prepare_baseline.py` | Automated regression tests |
| `notebooks/week3_day1_scenario_baseline.ipynb` | Interactive review and visualization |

## 7. Validation completed

- All **8** internal baseline/aggregation checks passed.
- All **10** automated regression tests passed.
- The service and daily usage aggregates independently reconcile to the same **$197,534.13 Usage EffectiveCost**.
- Output provenance includes SHA-256 fingerprints of both source and cleaned CSV files.

**Limit of validation:** This is local source-data validation. It does not assert that a live MySQL or dbt run completed, nor that any forecast, reservation scenario or scaling policy was executed.

## 8. Handoff and next steps

**Day 2:** Work with Gitika to confirm the common period and `EffectiveCost` vs. `BilledCost` basis; compare AWS/Azure commitment examples against an explicitly defined on-demand counterfactual. Confirm whether future prices are illustrative vs. actual provider quotes.  
**Day 3:** Implement documented what-if calculations and scenario outputs.  
**Day 4:** Add hypothetical scaling parameters and workload constraints.  
**Day 5:** Quantify *modeled potential* savings and sensitivities.  
**Day 6:** Integrate forecast drivers (if available) and validate assumptions.  
**Day 7:** Finalize reproducible scripts, notebook, tables and documentation for the next project review.

### Attribution

- The FinOps Desk, *FOCUS Analysis Exercise* — https://finopscourse.com/resources/focus-analysis-exercise — dataset CC BY 4.0.
- FinOps Foundation, FOCUS specification — https://focus.finops.org/.
