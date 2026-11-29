# Gitika Handoff — Week 3 Day 2 (Taeyun)

**Owner:** Taeyun  
**Branch reviewed:** shared `main` on 2026-11-29  
**Scope:** Read-only, independent commitment price/cost analysis. Gitika retains ownership of forecasting / alerting and existing dbt models.

## Inputs for your forecasting and scenario integration

- Use `day2_monthly_eligible_comparison.csv` for **provider-specific, covered-compute** price proxy versus amortized cost only. Its rows are NOT the company's full monthly cloud bill.
- Use `day2_aws_daily_commitment.csv` for **92 daily AWS** commitment calculations and under-utilization, for possible linkage to demand projections on matching dates.
- Use `day2_scenario_input_contract.csv` to see which fields are **observed** and which must be **hypothetical or sourced from a vendor** before future savings can be projected.
- Keep `ListCost` on *Used* records as an illustrative on-demand proxy. Do not mix it with vendor price quotes or assume it equals actual AWS/Azure on-demand tariffs.
- Distinguish `BilledCost` purchase cash from commitment `EffectiveCost` (used + unused). Mixing them double-counts the reservation payment.

## Reconciliation checkpoint

| Metric | Expected synthetic Q3 result |
|---|---:|
| Source row count | 4,433 |
| All-charge BilledCost | $332,678.83 |
| All-charge EffectiveCost | $213,887.47 |
| AWS covered ListCost | $46,950.00 |
| AWS used + unused EffectiveCost | $37,720.00 |
| AWS recognized unused EffectiveCost | $3,917.00 |
| Azure covered ListCost | $5,086.68 |
| Azure used EffectiveCost | $3,069.00 |
| Combined illustrative Q3 cost advantage | $11,247.68 |

**Run in MySQL:** `scripts/day2_gitika_mysql_reconciliation.sql`. This script changes **no tables**. Actual database execution remains pending, so do not call the MySQL/dbt integration complete on the strength of the local CSV tests alone.

## Specific coordination requests

1. Confirm the meaning and full-data reconciliation of `historical_cloud_spending.csv` before using its daily trend as the scenario demand curve. It is not a substitute for the 4,433-row charge ledger.
2. Share a forecast of the **eligible AWS EC2 and Azure VM usage cohort** (or a stated hypothetical multiplier), rather than overall cloud spend without service eligibility filtering.
3. Agree whether Day 3–4 scenarios are **illustrative** or informed by actual vendor commitment quotes; currently only illustrative results can be justified.
4. Model fixed payment/unused capacity and on-demand overflow separately; AWS usage changed from 15 August.

No existing dbt models or shared GitHub files have been overwritten. Suggested GitHub paths: `docs/taeyun/week3/`, `scripts/`, `tests/`, `notebooks/`, and `outputs/taeyun/week3/`.
