# Week 3 Day 1 — Scenario Baseline Handoff to Gitika

## Shared inputs

- Day 1 exports are in `outputs/taeyun/week3/`.
- `day1_daily_usage_baseline.csv`: Date × Provider × ServiceCategory × ServiceName × PricingUnit × ChargeFrequency. Includes **Usage** charges only. This avoids mixing commitment purchases and taxes into workloads that may scale.
- `day1_usage_service_baseline.csv`: Same cost measures, grouped across Q3 2026.
- `day1_commitment_inventory.csv`: AWS Savings Plan and Azure VM reservation cash versus used/unused EffectiveCost.
- `day1_provider_charge_ledger.csv`: Full-quarter bridge to **all charges**.

## Required alignment before Day 2

1. Confirm whether the optimization baseline should use **Usage EffectiveCost** (quarter recognized, preferred for operational comparison) or **BilledCost** (cash view). Never add cash Purchase to an already amortized usage cost.
2. Gitika's `historical_cloud_spending.csv` contains `daily_billed_cost` and `daily_effective_cost`. Verify source filters and charge categories before comparing with the Day 1 `Usage` series; identical date labels do not imply identical financial scopes.
3. Use date-based and provider/service-specific joins. Do **not** join forecasts to raw resource rows directly without an aggregation/grain check.
4. Pricing quantity has mixed units and must be kept grouped by `PricingUnit`.
5. The source includes 333 blank-resource records and 58 blank-region records. They are **not** evidence of truly idle/orphaned resources; absence of ID is not a scaling opportunity.
6. Scenario assumptions such as future on-demand rates, reserved-term prices, variable spend and capacity floor are pending. The provided register deliberately contains no invented rate assumptions.
7. Gitika's uploaded Week 3 notebook currently reads `data/historical_cloud_spending.csv` while the repository currently stores the CSV at its root. If Gitika is running the notebook in a local `data/` folder this is fine, but a fresh GitHub checkout may need a path adjustment or copying the input to `data/`.

## Day 1 readiness conclusion

The **local input baseline passed 8 internal checks + 10 regression tests**. No live MySQL/dbt or hypothetical savings calculation was certified in this package.
