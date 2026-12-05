# Week 3 Dataset and Forecast Attribution

- **Billing data:** The FinOps Desk, *FOCUS exercise: Northwind Analytics, Q3 2026*, 4,433 fictional billing records. Creative Commons Attribution 4.0 (CC BY 4.0): https://finopscourse.com/resources/focus-analysis-exercise and https://creativecommons.org/licenses/by/4.0/.
- **Dataset interpretation:** No quoted price is an official AWS, Microsoft Azure or Google Cloud price; all numbers are generated for education.
- **Forecast source:** Gitika Grover, `quarterly_spending_forecast.csv` in https://github.com/gitikagrover14/Real-Time-Multi-Cloud-FinOps-Infrastructure-Unit-Economics-Engine (source Git blob SHA `7268d334b0b154bf470482eb3f5af5387f8b0cbb` at final review). The local `gitika_quarterly_spending_forecast_snapshot.csv` is a versioned input snapshot for offline testing, not an independently trained forecast.
- **Calculation provenance:** Days 3–7 code, assumptions and source hashes are in this package and `outputs/taeyun/week3/day7_source_provenance.csv`.
- **Limitations:** Forecasted all-cloud usage-only BilledCost is converted to relative stress indices solely as a hypothesis; it does not supply provider-specific utilization or realized AWS/Azure optimization savings.
