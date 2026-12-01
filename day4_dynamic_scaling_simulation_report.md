# Week 3 — Day 4: Dynamic Scaling Simulations

**Project:** Real-Time Multi-Cloud FinOps & Infrastructure Unit Economics Engine  
**Member:** Taeyun — What-If Scenario Simulations & Infrastructure Cost Optimization  
**Week 3 task:** Simulate dynamic scaling based on workload usage; evaluate how changing on-demand capacity affects modeled infrastructure spend.  
**Source period:** 2026 Q3, synthetic Northwind Analytics / FinOps Desk data (CC BY 4.0).

## 1. Work completed

Developed a reproducible Python what-if simulation that builds on Taeyun's Week 3 Day 3 commitment-vs-on-demand daily model. Reviewed the latest team GitHub `main` branch, including Gitika's forecasting notebooks and new multi-quarter spending outputs. **No production cloud account, service metrics, or live MySQL/dbt system was accessed or changed.**

The simulator measures the consequences of provisioning flexible *on-demand capacity* in addition to *fixed modeled commitment capacity*. It evaluates fixed, reactive, rolling-history, rate-limited, and unattainable perfect-knowledge scaling policies. It explicitly adds possible emergency overflow and a change-management charge; it does not presume all demand reduction is achievable cost saving.

## 2. Dataset and evaluation approach

- **Input:** `data/taeyun/week3/day3_daily_scenario_detail.csv`, the verified **5,520-row** provider/day/scenario result from Day 3. Second source: `day3_combined_scenario_matrix.csv`, used for **nine 92-day cross-checks** against the previous model.
- **Providers modeled:** AWS and Microsoft Azure. Google Cloud, other on-demand workloads, taxes, credits, and unrelated services are outside the matched Day 3 cohort.
- **Source coverage:** July 1–September 30, 2026, 92 daily dates.
- **Calibration:** July 1–14, 14 days; initial baseline provisioning levels are determined **only from these 14 days**.
- **Evaluation:** July 15–September 30, 78 days. **All scenario costs in this report are for these 78 days only.**
- **Validation:** **23/23 internal** checks and **25/25 independent unit tests** passed.
- **Outcome grid:** 4 demand profiles × 3 purchasing configurations × 6 scaling policies = **72 combined scenarios**, 144 provider-policy scenarios, **11,232 provider-day outputs** (2 × 78 × 72).

**Important limitation:** The Day 3 commitment capacity itself was calibrated retrospectively to Q3 historical covered ListCost peaks. Therefore, this is a *historical hypothetical replay*, not a rigorous production or out-of-sample financial forecast. The 14-day split avoids using future evaluation-day demand when setting **Day 4 fixed provision baselines**, but it does not eliminate the Day 3 retrospective commitment calibration.

## 3. Model definitions and assumptions

The only measured input is synthetic cost data. The available source does **not** contain a consistent measured per-day vCPU, RAM, container concurrency, instance capacity, compute utilization, queue backlog, or SLA requirement. Therefore, **capacity is represented by a USD/day equivalent of covered workload `ListCost`**, not by physical infrastructure units. It is not suitable for real instance sizing without additional engineering metrics.

The Day 3 model already splits eligible workload demand into:

```text
eligible_demand_proxy[t]          = covered_list_rate_demand[t]
committed_capacity_proxy[t]       = hypothetical fixed commitment size
required_on_demand_proxy[t]       = max(0, eligible_demand_proxy[t] - committed_capacity_proxy[t])
fixed_commitment_cost[t]          = historical amortized EffectiveCost × commitment fraction
```

Day 4 independently models the provisioning of that residual *on-demand* requirement:

```text
planned_on_demand_capacity[t]     = scaling_policy(previous observed demands, calibration data)
emergency_on_demand[t]            = max(0, required_on_demand_proxy[t] - planned_capacity[t])
idle_capacity[t]                  = max(0, planned_capacity[t] - required_on_demand_proxy[t])
provision_cost[t]                 = planned_capacity[t] × 1.00  (hypothetical unit price)
emergency_cost[t]                 = emergency_on_demand[t] × 1.25  (hypothetical premium)
resize_fee[t]                     = |planned_capacity[t] - planned_capacity[t-1]| × 0.02
scenario_cost[t]                  = fixed_commitment_cost[t] + provision_cost[t] + emergency_cost[t] + resize_fee[t]
exact_usage_day3_reference[t]     = fixed_commitment_cost[t] + required_on_demand_proxy[t]
```

The first evaluation day has no artificial initial switching charge. The emergency capacity is **assumed always available** and is not evidence that any real service can instantly provision capacity or meet SLA. The 25% premium and 2% reconfiguration surcharge are **scenario assumptions, not cloud-provider quotes**.

### Policies tested

| Scaling policy | Rule | Notes |
|---|---|---|
| `fixed_peak_calibration` | Keep on-demand capacity equal to highest demand in first 14 days | Main always-on comparator |
| `fixed_p90_calibration` | Keep capacity equal to the nearest-rank 90th percentile of first 14 days | Can incur emergency premiums |
| `lag1_buffer_10pct` | Plan tomorrow using yesterday's residual need × 1.10 | Causal, reactive one-day lag |
| `rolling7_max_buffer_10pct` | Plan tomorrow using maximum of the seven prior days × 1.10 | More conservative; may keep excess capacity after bursts |
| `ramp_limited_lag1` | Same previous-day target, but daily changes limited to 25% of calibration peak | Tests delayed scale-up/scale-down |
| `perfect_daily_oracle` | Provision exactly today's residual demand | **Unattainable** best-information reference, not an implementable policy |

### Demand and purchasing inputs

Demand scenarios: `0.80×`, `1.00×`, `1.20×` of historical eligible daily demand, plus a separate *hypothetical* `1.60×` spike on September 14–18 (otherwise historical demand). The modeled 5-day shock is introduced by this work; it is **not a new observed billing record**.

Commitment configurations: **all on-demand** (AWS 0%, Azure 0%); **reference sized** (AWS 100%, Azure 100%); and **mixed** (AWS 75%, Azure 100%). These are hypothetical alternative procurement plans, not changes to existing binding commitments.

## 4. Results: unchanged historical demand (78 scored days)

### All on-demand purchasing (no fixed commitments)

| Scaling rule | 78-day simulated cost | Difference vs fixed-peak comparator |
|---|---:|---:|
| Fixed calibration peak | **$48,732.06** | $0.00 |
| Fixed calibration p90 | $48,732.06 | $0.00 |
| Previous day + 10% | **$47,748.04** | **$984.02 lower (2.02%)** |
| Rolling seven-day maximum + 10% | $48,962.95 | $230.89 **higher** (0.47%) |
| Ramp-limited previous day | $47,759.53 | $972.53 lower (2.00%) |
| Perfect daily oracle | $43,301.75 | $5,430.31 lower (11.14%) |

The Day 3 **exact usage-based on-demand reference** for the *same 78-day interval* is **$43,290.02**. It is *cheaper* than the dynamic provisioned policies because that baseline assumes paying exactly for consumption with **no** idle or switching overhead. Thus **the $984.02 is not incremental savings versus existing pay-per-use cloud billing**; it is the modeled difference against **hypothetical always-on provisioned capacity**.

![Comparing all-on-demand scaling policies](../../../outputs/taeyun/week3/day4_scaling_costs_all_on_demand.png)

### Mixed 75% AWS and 100% Azure commitments

| Scaling rule | 78-day simulated cost | Difference vs fixed-peak comparator | Emergency provider-days |
|---|---:|---:|---:|
| Fixed calibration peak | **$37,696.86** | $0.00 | 0 |
| Previous day + 10% | **$33,248.24** | **$4,448.62 lower (11.80%)** | **7** |
| Seven-day maximum + 10% | $34,165.03 | $3,531.83 lower (9.37%) | 0 |
| Ramp-limited previous day | $33,414.44 | $4,282.42 lower (11.36%) | 6 |
| Perfect daily oracle | $32,266.55 | $5,430.31 lower (14.41%) | 0 |

Here the historical fixed commitment recognized during the 78 days is **$26,592.00** under the synthetic mixed plan, **regardless of scaling**. The seven emergency provider-days in the previous-day policy represent delayed demand response and must not be interpreted as guaranteed service availability.

![Comparing mixed-commitment scaling policies](../../../outputs/taeyun/week3/day4_scaling_costs_mixed_commitment.png)

### Sensitivity to changed demand

| Demand profile | Purchasing scenario | Previous-day +10% vs fixed peak | Observed emergency provider-days in simulated output |
|---|---|---:|---:|
| 80% of original | All on-demand | $787.22 lower | 0 |
| 100% of original | All on-demand | $984.02 lower | 0 |
| 120% of original | All on-demand | $1,180.83 lower | 0 |
| Five-day 160% spike | All on-demand | $172.52 lower | 2 |
| 100% of original | Mixed commitments | $4,448.62 lower | 7 |

A large, abrupt demand change reduces the modeled advantage of reactive scaling; it can also cause emergency events. The rolling seven-day policy can cost **more** than fixed provisioning because a past spike keeps the reserved headroom elevated even after demand recedes.

![Sensitivity across demand cases](../../../outputs/taeyun/week3/day4_scaling_sensitivity.png)

## 5. Checks and reproducibility

- Day 3 **original 92-day** hypothetical procurement totals reconcile within $0.01 across all **nine** retained combinations of three demand multipliers and three purchasing configurations.
- All six scaling policies preserve constant fixed commitments under a given procurement plan.
- No assumed demand goes unserved mathematically: the model bills any planned-capacity shortfall using the hypothetical emergency rate.
- All cost identities are reconciled, including separate planned capacity, emergency, switching, and fixed commitment amounts.
- Model does not mutate original source files.
- 23 internal checks pass, and 25 independent unit tests pass including tests for bad input, date coverage, lack of future information in reactive rules, spike duration, and cost identities.

Run from the root of the ZIP (Python 3.9+ required):

```bash
python scripts/taeyun_week3_day4_dynamic_scaling.py
python -m unittest discover -s tests -p test_week3_day4_dynamic_scaling.py -v
# Optional charts, requires pandas and matplotlib:
python scripts/taeyun_week3_day4_plot_scaling.py
```

## 6. Limitations and handoff

1. All prices and accounts are **synthetic** and may not resemble AWS/Azure pricing or limits.
2. The capacity proxy is based on cost, **not actual infrastructure utilization**. Future work needs measured per-resource vCPU, utilization, service-level or queue metrics.
3. This models **cost of always-on provisioned capacity**, not existing usage-based invoices. Do not equate theoretical cost differences with realizable business savings.
4. Azure reservations and AWS Savings Plans cannot be dynamically resized or cancelled merely because this model changes the hypothetical procurement plan. AWS's original $149,650 upfront annual commitment remains a separate historical cash event.
5. The model includes only matched AWS/Azure commitment-eligible usage; company-wide FinOps spending must not be inferred from these numbers.
6. Emergency capacity availability, startup delay and penalties are assumed rather than observed. Count emergency days as an operational risk proxy.
7. **Gitika's newly uploaded multi-quarter forecast predicts total daily billed spending**, whereas this scenario uses AWS/Azure eligible workload `ListCost` proxies. A direct substitution of her forecast values into this model would mix metrics and cohorts. For Day 6 integration, obtain provider/workload-specific forecast input or a documented allocation bridge before running forecasts through scenario policies.
8. The live MySQL/dbt pipeline and production environments have not been independently executed during this work.

**Day 5 next step:** Review sensitivity and infrastructure optimization implications, compare costs *and* emergency-provider-day risks, and document which cost policies are robust under changed workload demand. Do not recommend procurement based on the cheapest synthetic scenario alone.

## 7. Source and acknowledgement

Original synthetic FOCUS dataset: The FinOps Desk, *FOCUS Exercise – Northwind Analytics Q3 2026*, CC BY 4.0. https://finopscourse.com/resources/focus-analysis-exercise. Day 3 models and derived inputs prepared by Taeyun. Gitika's shared GitHub `main` branch was reviewed for integration, not modified.
