# Taeyun — Week 3 Daily Plan

**Track:** What-If Scenario Simulations & Infrastructure Cost Optimization  
**Integration partner:** Gitika — Forecasting & Automated Threshold Alerting

| Day | Main activity | Deliverable | Coordination with Gitika |
|---|---|---|---|
| 1 | Review cleaned FOCUS data, analyze cost fields, extract commitment facts and define scenario requirements | Validated usage/charge baseline, commitment inventory, assumptions register, README | Agree source granularity and cost basis with forecasting output |
| 2 | Compare reserved versus on-demand options for **the same workload, provider and term**; identify measurable versus hypothetical inputs | Pricing/cost-comparison framework, on-demand counterfactual inputs and assumptions documentation | Ask which pricing and forecast assumptions can be shared |
| 3 | Code and test reserved-coverage what-if scenarios (e.g. low/medium/high coverage), account for unused commitments | Python simulation, scenario table, checks and notebook | Align model period and service definitions |
| 4 | Simulate demand changes, safe downscaling, peak scaling, fixed versus variable charges | Scaling scenarios with stated utilization/SLA assumptions | Incorporate forecast daily/monthly demand patterns if justified |
| 5 | Compare baseline against scenarios, assess modeled savings, implementation limitations and sensitivity | Savings comparison, break-even analysis and ranked conditional recommendations | Review whether alerts/forecasts influence optimal scaling thresholds |
| 6 | Test model invariants and edge cases, quantify uncertainty, reconcile input/output cost basis | Validation report, scenario regression tests and integration notes | Joint check scenario assumptions against forecasting outputs |
| 7 | Final documentation and packaging, handoff and review | GitHub scripts, scenario outputs, limitations, methodology, final Week 3 report | Prepare integrated project-review narrative |

**Important:** The source data is synthetic and provides no live cloud rate cards or resource-utilization telemetry. Until those inputs are defined, simulated savings are **illustrative**, not observed business improvements.
