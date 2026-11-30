# Week 3 — Day 3: Handoff to Gitika

**From:** Taeyun — What-If Scenario Simulation workstream  
**Scope:** Synthetic 92-day procurement policy comparison, **not** a live MySQL change.

## Files for shared project review

- `outputs/taeyun/week3/day3_combined_scenario_matrix.csv`: **180** AWS/Azure commitment combinations across **five** hypothetical eligible-demand levels; main comparison table.
- `outputs/taeyun/week3/day3_provider_policy_scenarios.csv`: **60** provider-specific cases, useful for provider-level dashboards.
- `outputs/taeyun/week3/day3_daily_scenario_detail.csv`: **5,520** day/provider/commitment/demand cases for future linkage to forecasting and scaling.
- `outputs/taeyun/week3/day3_best_policies_by_demand.csv`: **grid minima only**; not confirmed purchasable commitments or realizable savings.
- `outputs/taeyun/week3/day3_assumptions_register.csv` and `day3_validation_results.json`: model provenance and **23/23** internal checks.
- `scripts/taeyun_week3_day3_what_if_simulation.py`: executable standard-library model; `tests/` contains **27** independent automated tests.

## What the outputs mean

- **eligible_on_demand_proxy_usd**: synthetic ListCost on the *existing AWS/Azure covered commitment cohorts only*, shocked by a demand multiplier.
- **fixed_commitment_usd**: reference Q3 amortized commitment EffectiveCost scaled by a **hypothetical** new purchasing fraction.
- **overflow_on_demand_usd**: modeled uncovered eligible demand paid at the synthetic ListCost proxy.
- **scenario_total_usd**: fixed commitment plus overflow (not whole-estate spend).
- **scenario_advantage_usd**: counterfactual cost difference vs all-on-demand for **that same** demand level, **not realized cash savings**.

## Integration guidance with your Week 3 forecasting work

I reviewed your `day3_forecasting_models.ipynb` on `main`. It forecasts daily **BilledCost** from `historical_cloud_spending.csv`; my model compares covered-usage **ListCost** for the selected AWS/Azure commitments. These two series are not interchangeable. Please provide separate forecasted eligible on-demand-equivalent demand (USD/day) for AWS and Azure, or agree on and document a validated mapping from your broader daily spending series. Forecast horizons need matching dates; the current simulation replays Q3 2026 instead of forecasting Q4.

### Suggested joining contract for Days 4/6

| Column | Meaning |
|---|---|
| `date` | Calendar day in UTC |
| `provider` | `AWS` or `Microsoft` |
| `eligible_list_proxy_usd` | Modeled on-demand-equivalent demand for eligible commitment cohort |
| `forecast_source` | Model and source lineage |
| `scenario_label` | Reference / low / high demand scenario |

Do **not** sum whole-estate BilledCost, commitment purchase cash and already-amortized EffectiveCost into the same scenario cost. Existing AWS upfront contractual spend remains sunk: new sizing decisions are prospective hypothetical comparisons, not changes to existing terms.

## Requested Gitika verification (optional)

Run the read-only `scripts/week3_day3_mysql_eligible_cost_reconciliation.sql` to verify that live MySQL raw staging reflects the same eligibility filters and amounts. The local simulation and 27 unit tests have run; **no live MySQL or dbt execution was performed for this Day 3 package**.

## Repo placement

The ZIP preserves each target relative path, using separate `docs/taeyun/week3`, `scripts`, `tests`, `notebooks`, and `outputs/taeyun/week3` directories. Please keep Gitika's forecasting files unchanged.
