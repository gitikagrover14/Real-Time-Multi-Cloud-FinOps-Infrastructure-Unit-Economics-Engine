# Week 4 Day 7 — Suggested presenter notes (about 7–9 minutes)

**Slide 1 — Introduction (30 seconds).** Our final project integrates cloud billing analysis, forecasting, scenario optimization and a dashboard security design. Today's evidence is a reproducible educational prototype, not a live vendor optimization deployment.

**Slide 2 — End-to-end architecture (45 seconds).** Billing records enter a common FOCUS schema, then warehouse tables support service/tenant/region analysis. Gitika's forecasting and anomaly pipelines work on a specifically defined usage-based series. My simulation and RBAC/RLS work are separate modules. Security approval must occur before external viewer deployment.

**Slide 3 — Data integrity (45 seconds).** Discuss the 4,433 rows, all-category billed $332,678.83, effective $213,887.47, 163,606.49 usage-only billed. Different measures and time horizons must not be combined.

**Slide 4 — Department security (60 seconds).** Explain 15 candidate cost centers; none approved, and no real access grants. Ten missing-tag charges totaling $16,665.74 are blocked for scoped viewers. All local checks passed; 26 actual Viewer tests are outstanding. We should not claim production RBAC is active.

**Slide 5 — Optimization analysis (60 seconds).** Compare 78-day hypothetical fixed capacity ($48,732.06), exact usage ($43,290.02), cost-first ($33,248.24), lower-emergency ($34,165.03). The difference vs fixed is $15,483.82; vs exact is $10,041.78. One financial advantage cannot be added twice.

**Slide 6 — Reliability tradeoff (60 seconds).** The cost-first policy had seven emergency provider-days in the synthetic replay. The lower-emergency policy costs an extra $916.79 and avoided those in the replay. Without SLA or provisioning data, these are inputs to decision-making, not operational guarantees.

**Slide 7 — Forecast and unit-economics integration (60 seconds).** Gitika's Prophet forecast covers whole-cloud usage-only spending across Q4 2026 to Q2 2027, while my optimization is a 78-day selected AWS/Azure cohort. Use indexed growth only for stress tests. Cloud spend per synthetic order is descriptive; no revenue exists for actual margins.

**Slide 8 — Delivery status and tests (45 seconds).** 35 independent Day 7 checks and 17 automated tests passed. No approved cost-center grants exist. The PBIX is in GitHub but no independent live Viewer sign-in was performed.

**Slide 9 — Final recommendations (45 seconds).** Agree on actual owners and access, secure all report data paths, run 26 live tests, obtain current provider terms and cost data, and then release any executive dashboard. The report and presentation are ready for the team review.

**Questions you may receive**

- *Are the modeled savings real?* No. They are illustrative differences under synthetic purchasing and capacity assumptions and alternative baselines.
- *Does Power BI have RLS enabled?* The role, relationships and acceptance plan are prepared locally, but the live PBIX/Service still needs deployment and signed-in testing.
- *Why are 10 charges blocked?* The missing cost-allocation tags prevent defensible departmental attribution.
- *Can we calculate profit margins?* Not from these materials. We lack verified revenue, expenses and service-to-order attribution.
- *Why not combine Gitika's projected cloud spending with your cost benefits?* The forecasts use a different cloud-spend base and time horizon. We only use relative demand-growth assumptions as a stress test.
