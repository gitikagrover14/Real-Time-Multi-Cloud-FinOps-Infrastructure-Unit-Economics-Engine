# Week 3 Project Review — Taeyun's Contribution (Presentation Brief)

**Theme:** What-if purchasing simulations, dynamic scaling and infrastructure cost optimization  
**Scope:** Synthetic Q3 2026 AWS and Microsoft workload subset; Week 3 final check on 5 December 2026

## Executive summary (60-second version)

I developed a reproducible scenario framework to compare hypothetical AWS and Azure reserved-capacity strategies against on-demand cost equivalents, then extended it to dynamic capacity scaling. The model tests alternative purchasing sizes, demand levels and provisioning strategies. At unchanged historical demand, the cheapest tested **non-oracle** option costs $33,248.24 over a **78-day** simulation but needs emergency capacity on seven provider-days. A more conservative scaling policy eliminates these modeled emergencies for an additional $916.79. I also stress-tested the results using the relative growth of Gitika's whole-cloud forecasts without combining incompatible spending measures. Final local reruns passed **94/94 workflow checks**, **29/29 consolidation checks**, and **103/103 independent automated tests**. All figures come from fictional billing and scenario assumptions, not realized financial savings.

## Suggested review structure

1. **Objective & responsibilities.** Gitika: forecasting and threshold alerts. Taeyun: purchasing/scaling counterfactuals and cost optimization. Both workstreams remain distinct but exchange source definitions and stress indices.
2. **Data inputs.** 4,433 synthetic FOCUS records (Q3 2026). Confirm the difference between all-charge BilledCost ($332,678.83), usage-only BilledCost ($163,606.49), and the eligible AWS/Azure ListCost workload proxy.
3. **Scenario architecture.** Day 3: 180 purchasing/demand combinations. Day 4: 72 purchasing/scaling scenarios (14 calibration + 78 evaluation days). Day 5: decision scorecards. Day 6: 1,620 operating sensitivities + 135 growth-index stress cases.
4. **Pivotal trade-off.** Cost-first: $33,248.24 / 7 emergency provider-days. Zero-emergency: $34,165.03 / 0. Difference $916.79 (~2.76%). Show `day7_cost_reliability_tradeoff.png`.
5. **Demand growth sensitivity.** Under higher forecast-derived assumed demand, the tested minimum shifts to full reference-sized commitments. Use `day7_forecast_stress_replay.png` to show Q4/Q1/Q2 **78-day replays**, not future quarter cash forecasts.
6. **Testing and evidence.** Four historical simulation scripts rerun cleanly; 94 internal checks; 29 final consistency checks; 103 unittests, no errors. Source hashes and command logs preserved.
7. **Limitations and roadmap.** Synthetic provider pricing and capacity proxy; unknown physical utilization, SLA, real reservations, non-cancellable existing commitments; forecast basis mismatch; need actual provider-specific demand and incremental runtime data before production.

## Key questions and model-grounded answers

**Did we save $916.79 by changing policies?** No. $916.79 is a modeled **incremental cost** to eliminate emergency provider-days compared with the cheapest tested strategy, not an actual expenditure or a real savings estimate.

**Why not take the perfect daily scaler?** That policy sees same-day exact future demand and is therefore a hindsight benchmark, excluded from implementation decisions.

**Why not directly apply Gitika's $198k / $227k / $263k forecast to our model?** That forecast measures **all three providers' usage-only BilledCost**. Our scenario cost is a **selected AWS/Azure synthetic list-price capacity proxy**, and the models use different horizons and cost definitions. We transfer growth factors only, explicitly as an assumption.

**Are these forecasts trustworthy across several quarters?** They show one synthetic-data extrapolation, not production validation. The project still needs rolling-origin forecasts, provider-level demand drivers, and actual cloud bills to make decisions reliably.

**Are the anomalies and orphaned resources confirmed?** No. Gitika's flags are investigation candidates based on billing metadata and spending thresholds, not verified query logs or resource-liveness data.

## Suggested close

The Week 3 prototype demonstrates a technical foundation for comparing cloud-cost strategies and showing their potential reliability trade-offs. The next step is improving measurement realism and deploying a common cost/usage data contract, not claiming production-level cost savings.
