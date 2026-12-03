# Day 6 technical handoff — Taeyun to Gitika

## What is ready

I independently replayed your teammates' Day 3–5 simulation chain, reproduced **72/72** historical scenarios, and generated **1,620** operational-parameter sensitivity scenarios and **135** forecast-derived stress cases. **21/21** built-in audit checks and **17/17** separate automated tests passed locally.

## Which datasets mean what

| Dataset | Cost definition | Scope | Horizon | Can add dollar totals to scenario? |
|---|---|---|---|---|
| `historical_cloud_spending.csv` (Gitika) | Usage-only BilledCost | AWS, Microsoft, Google Cloud | Q3 2026 daily | **No** |
| `quarterly_spending_forecast.csv` (Gitika) | Forecast of historical usage-only billed-cost target | Whole cloud | 2026Q4–2027Q2 | **No** |
| Day 3 / Day 4 Taeyun inputs | Synthetic eligible **list-price-equivalent** demand and hypothetical fixed commitments | Selected AWS and Azure workloads | Q3 2026, 14d calibration + 78d replay | N/A |

**Check:** Q3 historical usage-only BilledCost is **$163,606.49**; full FOCUS Q3 BilledCost including Purchase, Tax, Credit and Adjustment is **$332,678.83**. Neither measure is interchangeable with selected AWS/Azure capacity proxy.

## Integration method implemented

1. Read Gitika's published three-quarter forecast and calculate average daily predicted usage cost by quarter (92, 90, 91 days).
2. Normalize the forecast to Q4 central daily average, producing relative demand indexes. Q1 central **1.170346×** and Q2 central **1.341759×**.
3. Treat each growth index as an *assumption* on Taeyun's selected AWS/Azure list-price-equivalent demand proxy, not as the actual budget burn.
4. Re-run the existing 78-day Day 4 scaling equations, with reference fixed commitments unchanged.
5. Compare cost-first, zero-emergency, and minimum-emergency selections. Label the outputs as **standardized 78-day replays**, never actual future quarter totals.

## Results to discuss

- Historical reference demand: **$33,248.24** minimum modeled cost, mixed commitment / previous-day scaling, **7** emergency provider-days.
- Same demand, zero modeled emergency provider-days: **$34,165.03**, mixed commitment / seven-day maximum, **$916.79** higher.
- Q1 demand growth index (+17.0%): minimum shifts to reference-size commitments; **$38,811.64** per 78-day replay.
- Q2 demand growth index (+34.2%): reference-size commitments; **$45,444.95** per 78-day replay, with **7** emergency provider-days.
- The synthetic September spike cannot be fully absorbed by any non-oracle tested scaler under the current parameters.

## Requests for joint review

- Confirm that the forecast target remains `daily_billed_cost` for **Usage only** and that future provider filtering is possible. If you have AWS-only/Azure-only usage forecasts, those would be more defensible than whole-cloud growth.
- Confirm which billing/contract definition the final review should emphasize: all-charge BilledCost, usage-only BilledCost, or EffectiveCost. Do not mix bases in a single savings claim.
- Keep the data and scenario scripts under separate paths (`docs/taeyun/week3/`, `scripts/`, `data/taeyun/week3/`, `tests/`, `outputs/taeyun/week3/`) without overwriting existing models.
- Decide whether to retain **no-emergency** constraints as a scenario objective. The present emergency provider-days are simulated capacity gaps immediately served at a premium, not real outages.
- For Day 7, cross-check assumptions and run everything again from a clean GitHub checkout. This does **not** require live MySQL to reproduce the Taeyun scenario module.

## Commands

```bash
python scripts/taeyun_week3_day6_validation_integration.py
python -m unittest discover -s tests -p 'test_week3_day6*.py' -v
```

Python 3.9+ only; the engine and tests use the standard library. Optional charts use `pandas` and `matplotlib`.

*These local outputs were prepared for upload, not pushed to your GitHub repository. They do not prove Gitika's remote dbt/forecast pipeline was re-executed.*
