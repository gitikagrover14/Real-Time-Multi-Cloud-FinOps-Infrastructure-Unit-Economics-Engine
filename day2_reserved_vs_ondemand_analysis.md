# Week 3 — Day 2: Reserved vs. On-Demand Cost Analysis

**Owner:** Taeyun — Member 2 (What-If Scenario Simulations & Infrastructure Cost Optimization)  
**Project:** Real-Time Multi-Cloud FinOps & Infrastructure Unit Economics Engine  
**Period:** 2026-07-01 through 2026-09-30 (Q3, 92 days)  
**Status:** Day 2 historical analysis and scenario-input preparation **completed**; live MySQL/dbt and future procurement decisions **not validated**.

## 1. Objective

Identify existing cloud commitments, compare their **Q3 amortized cost** with a **synthetic, list-cost-equivalent on-demand proxy** for the *same covered usage*, and prepare a verified basis for Days 3–6 what-if simulations. This is **not** an estimate of actual vendor market savings or a recommendation to enter a future annual contract.

## 2. Source and method

- **Primary authoritative source:** `data/taeyun/week3/focus_exercise_2026-q3.csv`, the original FinOps Desk *Northwind Analytics* FOCUS-format training dataset (4,433 records, 26 columns). All values and cloud billing conditions are **fictional**.
- **Day 1 predecessor:** Taeyun's `day1_dataset_review_and_scenario_planning.md`; costs and definitions were reconciled rather than replaced.
- **Shared GitHub `main` review:** Gitika's `historical_cloud_spending.csv`, `service_unit_economics.sql`, `resource_unit_economics.sql` and dbt-related SQL files were reviewed. Those models focus on warehousing and historic cost reporting, while this Day 2 task models **covered commitment cohorts**. These two cost bases must not be interchanged without reconciling filters.
- **On-demand equivalent:** sum `ListCost` **only for usage rows marked `CommitmentDiscountStatus='Used'` with a commitment ID**. This is the dataset's synthetic list-cost *proxy*, **not a verified on-demand rate card**.
- **Commitment cost:** sum `EffectiveCost` for those `Used` rows **plus** corresponding `Unused` usage rows. This captures the amortized fixed commitment liability including unused portions, **without adding `Purchase` cash again**.
- **Purchase cash:** sum `BilledCost` on commitment `Purchase` rows separately, exclusively as a cash-flow reconciliation.
- All comparisons cover the **same 92-day period**, USD, and each provider's own covered workload. No cross-provider price efficiency claim is made.

### Formula

`Illustrative Q3 cost advantage = ListCost(covered Used usage) - [EffectiveCost(Used commitment usage) + EffectiveCost(Unused commitment usage)]`

`Advantage % = Illustrative cost advantage / ListCost(covered Used usage) × 100`

## 3. Observed purchasing and cost comparison

| Metric | AWS Savings Plan | Microsoft Azure VM reservation | Combined selected workloads |
|---|---:|---:|---:|
| Covered-usage on-demand list proxy | $46,950.00 | $5,086.68 | $52,036.68 |
| Used commitment EffectiveCost | $33,803.00 | $3,069.00 | $36,872.00 |
| Unused commitment EffectiveCost | $3,917.00 | $0.00 | $3,917.00 |
| **Total Q3 commitment EffectiveCost** | **$37,720.00** | **$3,069.00** | **$40,789.00** |
| **Q3 illustrative cost advantage** | **$9,230.00** | **$2,017.68** | **$11,247.68** |
| Advantage as % of on-demand list proxy | 19.66% | 39.67% | 21.61% |
| Purchase rows | 1 | 3 | 4 |
| Purchase BilledCost (cash, **not** added to Q3 commitment cost) | $149,650.00 | $3,069.00 | $152,719.00 |

**Important:** The combined difference is for these two **separate** synthetic eligible cohorts, not the entire cloud estate. It is not necessarily incremental savings achievable from changing existing commitments or an annual return on investment. The synthetic AWS full-term $149,650 up-front payment was made in July and covers 365 days. Only $37,720 is attributed across Q3 ($410 × 92 days), leaving $111,930 of synthetic, **not-yet-recognized** commitment cost beyond this quarter. No future usage was supplied, so do not project its full-term benefit from this three-month snapshot alone.

### AWS commitment: diminishing advantage and unused capacity

| Month | Covered ListCost proxy | Used + Unused EffectiveCost | Unused EffectiveCost | Illustrative Q3 advantage |
|---|---:|---:|---:|---:|
| July | $17,653.64 | $12,710.00 | $0.00 | $4,943.64 |
| August | $15,653.32 | $12,710.00 | $1,439.92 | $2,943.32 |
| September | $13,643.04 | $12,300.00 | $2,477.08 | $1,343.04 |
| **Q3 total** | **$46,950.00** | **$37,720.00** | **$3,917.00** | **$9,230.00** |

- Source: one **365-day all-upfront AWS Compute Savings Plan**; 911 covered usage rows, 47 `Unused` rows, one `Purchase` row.
- The synthetic commitment recognizes **$410 daily** for all **92 days**.
- `Unused` entries start on **15 August**, following the synthetic EC2 fleet reduction. The underused portion accounts for **10.38%** of Q3 recognized commitment cost.
- Decreasing demand while continuing to pay fixed commitment amounts can narrow or eliminate the modeled benefit; Day 3 needs demand assumptions and a consistent commitment-coverage rule.

### Azure VM reservation: monthly payments and full observed use

| Month | Covered ListCost proxy | Reservation EffectiveCost | Reservation cash billed | Illustrative Q3 advantage |
|---|---:|---:|---:|---:|
| July | $1,713.99 | $1,023.00 | $1,023.00 | $690.99 |
| August | $1,713.99 | $1,023.00 | $1,023.00 | $690.99 |
| September | $1,658.70 | $1,023.00 | $1,023.00 | $635.70 |
| **Q3 total** | **$5,086.68** | **$3,069.00** | **$3,069.00** | **$2,017.68** |

- Synthetic **one-year Azure reserved VM**, modeled with $1,023 per month billed over the observed quarter. Three purchase rows and 276 covered `Used` rows.
- No modeled Azure unused-reservation rows during the observed quarter. This **does not** prove the reservation will remain fully utilized for the rest of the term.
- The covered-usage ListCost and monthly reserved costs are for the same synthetic Azure VM workload. Real eligibility varies by SKU, region, contract scope and term.

### What has *not* been compared

- **Other AWS / Azure usage:** on-demand or non-commitment charges do not enter either side; they would cancel under a like-for-like no-change assumption.
- **Google Cloud:** the dataset represents synthetic `x_Credits` and fee mechanics, not an analogous reserved-instance purchasing contract. Its $6,861.36 synthetic Q3 credit is not treated as an AWS/Azure reservation discount.
- **Tax / Credit / Adjustment:** excluded from the matched workload comparison; these affect invoices, not the modeled covered compute unit tariff in a straightforward way.

## 4. Day 2 outputs for the Day 3 simulation

| Path | Content |
|---|---|
| `outputs/taeyun/week3/day2_purchasing_comparison.csv` | Provider-level historical proxy, accrued committed cost, unused cost and percentage difference |
| `outputs/taeyun/week3/day2_aws_daily_commitment.csv` | All 92 days of AWS covered list proxy, used cost, unused cost, and daily comparison |
| `outputs/taeyun/week3/day2_azure_monthly_reservation.csv` | Three observed Azure reservation monthly reconciliations |
| `outputs/taeyun/week3/day2_monthly_eligible_comparison.csv` | Six provider-month observations, suitable for visualizations / Gitika alignment |
| `outputs/taeyun/week3/day2_scenario_input_contract.csv` | Observed baseline values, separately identified **unknown future inputs** |
| `outputs/taeyun/week3/day2_validation_results.json` | Data hashes, source totals and validation evidence |
| `scripts/taeyun_week3_day2_reserved_ondemand.py` | Reproducible, standard-library-only extraction and calculations |
| `scripts/day2_gitika_mysql_reconciliation.sql` | Read-only verification queries for the team's live MySQL staging and fact tables |
| `tests/test_week3_day2_reserved_ondemand.py` | Automated regression tests |
| `notebooks/week3_day2_reserved_vs_ondemand.ipynb` | Review notebook with tables and charts |

## 5. Data validation and limits

- **31/31 internal validation checks passed**, including row counts, original financial totals, commitment record counts, provider-specific monthly/day consistency and AWS underutilization date.
- **20/20 independent Python `unittest` cases passed**, including negative tests for malformed inputs.
- Raw source financial totals: ListCost **$384,715.51**, BilledCost **$332,678.83**, EffectiveCost **$213,887.47**. These are **all-charge totals**, distinct from the covered compute comparison.
- All processing was executed **locally against the supplied CSV**. Gitika's live MySQL/dbt instance was **not executed** and her full dbt build is not reproduced by this work.
- `ListCost` is a synthetic on-demand *proxy*; true market pricing, SKUs, commitment eligibility, workload demand trajectories, platform performance/SLAs and full-term pricing are **not independently available**.

## 6. Handoff and next step

**Day 3:** Use the historical Q3 input contract as a reference but introduce clearly labeled **hypothetical** future on-demand prices / commitment prices, term and demand/coverage assumptions. Simulate a consistent horizon with separate used commitment, unused commitment, and overflow-on-demand costs. Do **not** multiply a historical percentage by a multi-quarter forecast without matching currency, eligible compute spend and price basis.

**For Gitika:** Please run `scripts/day2_gitika_mysql_reconciliation.sql` against `multi_cloud_finops` to confirm that live raw staging and transformed facts reconcile to the expected source counts/costs. Her `historical_cloud_spending.csv` can supply daily trend context, but its extraction/filter definition should be checked before combining with commitment cohort outputs. No existing Gitika repository file has been modified.

### Source and license

The FinOps Desk, *FOCUS Analysis Exercise* (2026 Q3 synthetic Northwind Analytics), CC BY 4.0: https://finopscourse.com/resources/focus-analysis-exercise. The source is not from Kaggle and its numbers are not real prices. FOCUS: https://focus.finops.org/.
