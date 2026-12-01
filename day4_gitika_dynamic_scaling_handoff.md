# Gitika Handoff — Week 3 Day 4 Dynamic Scaling Simulation

**Owner:** Taeyun  
**Project:** Real-Time Multi-Cloud FinOps & Infrastructure Unit Economics Engine  
**Status:** Local model complete and tested; not committed to GitHub or executed in the team's MySQL environment.

## What I am sharing

- `scripts/taeyun_week3_day4_dynamic_scaling.py` — main standalone 92-day historical replay, with 14-day calibration and 78-day evaluation, no extra dependencies.
- `tests/test_week3_day4_dynamic_scaling.py` — 25 `unittest` cases.
- `notebooks/week3_day4_dynamic_scaling.ipynb` — explanation and chart exploration.
- `outputs/taeyun/week3/day4_scaling_policy_results.csv` — 72 combined policy outcomes.
- `outputs/taeyun/week3/day4_provider_policy_results.csv` — 144 provider-specific outcomes.
- `outputs/taeyun/week3/day4_daily_scaling_detail.csv` — 11,232 provider-day rows.
- `outputs/taeyun/week3/day4_scaling_validation.json` — 23 internal check results, input SHA hashes and assumptions.
- `data/taeyun/week3/` — copies of two Day 3 derived CSV inputs. The original source is synthetic FOCUS Q3 2026.

## Key observations

At unchanged historical demand, an all-on-demand plan with **previous-day +10%** scaling cost $47,748.04 versus a hypothetical **fixed peak** $48,732.06 on the same 78 scored days (difference $984.02). With a mixed 75% AWS and 100% Azure commitment plan, the modeled difference is $4,448.62 but there are **seven provider-days needing emergency capacity**. Cost reductions are relative to the *fictional provisioned-capacity comparator*, **not actual savings on existing cloud bills**.

## Required coordination

1. **Metric alignment:** Your `multi_quarter_daily_forecast.csv` has `predicted_daily_spending` for *all billed cloud spending*, whereas my input is provider-specific *covered eligible ListCost* in a USD/day proxy. Direct substitution is not valid. We need an eligible-workload share by provider or a separately trained provider/workload forecast.
2. **Horizon:** This Day 4 analysis evaluates July 15–September 30, 2026. A future Q4 forecast would require a distinct date calendar and calibration/continuity rules; do not merge periods without date alignment.
3. **Risk indicators:** My `emergency_days` are **provider-day** events (at most 156 for each 78-day combined scenario), not incident counts or observed outages. Simulated capacity always serves demand at a hypothetical 25% premium; this is *not an SLA confirmation*.
4. **Fixed commitment:** Day 3 commitment costs are held constant in each Day 4 comparison. A hypothetical alternative 75% AWS reservation is not a real renegotiation of the prepaid 365-day Savings Plan.
5. **Next-day updates:** For an automated pipeline, pass measured provider-level demands and physically meaningful capacity requirements. Confirm whether on-demand capacity incurs charge while idle, since usage-metered services have different economics.
6. **Integration tests:** Continue to reconcile source/provider/date/metric definitions and do not treat 92-day original quarterly totals as equal to 78-day evaluation totals.

## Validation and run commands

```bash
python scripts/taeyun_week3_day4_dynamic_scaling.py
python -m unittest discover -s tests -p test_week3_day4_dynamic_scaling.py -v
```

Local result: **23/23 internal checks** and **25/25 tests** passed. Gitika's live MySQL/dbt models and forecast were **not** executed or altered.
