#!/usr/bin/env python3
"""Week 4 Day 6 | Financial optimization & illustrative margin analysis.

Uses the original synthetic Q3 FOCUS CSV, Northwind order counts, and Taeyun's
Week 3 Day 5 simulated purchasing/scaling results. No live cloud rates or revenue
are available. Costs and savings from scenarios are NEVER labeled realized.
Requires Python 3.9+ standard library only.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "taeyun" / "week4"
OUT = ROOT / "outputs" / "taeyun" / "week4"
CENT = Decimal("0.01")
ZERO = Decimal("0")


def dec(value):
    if value is None or value == "":
        return ZERO
    return Decimal(str(value).strip())


def money(value):
    return dec(value).quantize(CENT, rounding=ROUND_HALF_UP)


def as_money(value):
    return f"{money(value):.2f}"


def pct(value):
    return f"{dec(value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):.2f}"


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(filename, fields, records):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / filename).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in records:
            w.writerow({k: r.get(k, "") for k in fields})


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assert_eq(actual, expected, message):
    if actual != expected:
        raise AssertionError(f"{message}: {actual!r} != {expected!r}")


def assert_close(actual, expected, message, tolerance=Decimal("0.03")):
    if abs(dec(actual) - dec(expected)) > tolerance:
        raise AssertionError(f"{message}: {actual!r} vs {expected!r}")


def prepare():
    names = ["focus_exercise_2026-q3.csv", "northwind_orders_2026-q3.csv", "week3_day5_scenario_scorecard.csv"]
    paths = {name: DATA / name for name in names}
    for path in paths.values():
        if not path.is_file():
            raise FileNotFoundError(f"Missing source: {path}")

    billing = read_csv(paths[names[0]])
    orders = read_csv(paths[names[1]])
    scenarios = read_csv(paths[names[2]])
    checks = []

    def check(name, condition, evidence=""):
        if not condition:
            raise AssertionError(f"FAIL: {name} | {evidence}")
        checks.append({"check": name, "result": "PASS", "evidence": str(evidence)})

    check("FOCUS has 4433 rows", len(billing) == 4433, len(billing))
    check("Original FOCUS 26-column schema", len(billing[0]) == 26 and len(set(billing[0])) == 26, list(billing[0]))
    check("All source billing currency USD", {r["BillingCurrency"] for r in billing} == {"USD"})
    billed = money(sum((dec(r["BilledCost"]) for r in billing), ZERO))
    effective = money(sum((dec(r["EffectiveCost"]) for r in billing), ZERO))
    list_cost = money(sum((dec(r["ListCost"]) for r in billing), ZERO))
    check("Original billed-cost total", billed == Decimal("332678.83"), billed)
    check("Original effective-cost total", effective == Decimal("213887.47"), effective)
    check("Original list-cost total", list_cost == Decimal("384715.51"), list_cost)
    cat_count = Counter(r["ChargeCategory"] for r in billing)
    check("All categories accounted for", sum(cat_count.values()) == 4433, dict(cat_count))
    usage_billed = money(sum((dec(r["BilledCost"]) for r in billing if r["ChargeCategory"] == "Usage"), ZERO))
    usage_effective = money(sum((dec(r["EffectiveCost"]) for r in billing if r["ChargeCategory"] == "Usage"), ZERO))
    check("Usage-only billed reconciliation", usage_billed == Decimal("163606.49"), usage_billed)
    check("Usage-only effective reconciliation", usage_effective == Decimal("197534.13"), usage_effective)

    ord_dates = [date.fromisoformat(r["date"]) for r in orders]
    check("Order file covers 92 unique daily dates", len(orders) == 92 and len(set(ord_dates)) == 92)
    check("Orders dates 2026 Q3 only", min(ord_dates) == date(2026, 7, 1) and max(ord_dates) == date(2026, 9, 30))
    check("All order quantities nonnegative", all(int(r["orders"]) >= 0 for r in orders))
    q3_orders = sum(int(r["orders"]) for r in orders)
    eval_orders = sum(int(r["orders"]) for r in orders if r["date"] >= "2026-07-15")
    check("Q3 synthetic orders reconciled", q3_orders == 4595393, q3_orders)
    check("78-day synthetic orders reconciled", eval_orders == 3979022, eval_orders)

    check("Week 3 scenario count", len(scenarios) == 72, len(scenarios))
    keys = [(r["demand_profile"], r["purchasing_plan"], r["scaling_policy"]) for r in scenarios]
    check("Unique scenario identity", len(keys) == len(set(keys)))
    profiles = {r["demand_profile"] for r in scenarios}
    check("All four demand profiles", profiles == {"0.80", "1.00", "1.20", "spike_sep14_18"}, profiles)
    check("Each demand profile contains 18 scenarios", Counter(r["demand_profile"] for r in scenarios) == {p: 18 for p in profiles})
    oracle = [r for r in scenarios if r["benchmark_unattainable_oracle"].strip().lower() == "true"]
    implementable = [r for r in scenarios if r["benchmark_unattainable_oracle"].strip().lower() == "false"]
    check("Oracle excluded from strategy choices", len(oracle) == 12 and len(implementable) == 60)

    for i, r in enumerate(scenarios):
        c = dec(r["simulation_cost_78d_usd"])
        cost_parts = sum((dec(r[p]) for p in ["fixed_commitment_cost_78d_usd", "on_demand_capacity_charge_78d_usd", "emergency_charge_78d_usd", "resize_overhead_78d_usd"]), ZERO)
        assert_close(c, cost_parts, f"Cost decomposition at row {i}")
        fixed_base = dec(r["all_ondemand_fixed_peak_reference_78d_usd"])
        assert_close(fixed_base - c, dec(r["combined_difference_vs_all_ondemand_fixed_peak_usd"]), f"Benchmark reconciliation at row {i}")
        purchase = dec(r["purchasing_effect_vs_fixed_peak_usd"])
        scaling = dec(r["scaling_effect_vs_same_plan_fixed_peak_usd"])
        assert_close(purchase + scaling, dec(r["combined_difference_vs_all_ondemand_fixed_peak_usd"]), f"Savings components at row {i}")
        check(f"Scenario {i+1:02d}: valid nonnegative cost and emergency count", c >= ZERO and int(r["emergency_provider_days"]) >= 0)

    # Recompute matched historical AWS/Azure committed-cohort advantage directly from FOCUS.
    provider_rows = []
    for provider in ["AWS", "Microsoft"]:
        used = [r for r in billing if r["ProviderName"] == provider and r["ChargeCategory"] == "Usage" and r["CommitmentDiscountStatus"] == "Used" and r["CommitmentDiscountId"]]
        unused = [r for r in billing if r["ProviderName"] == provider and r["ChargeCategory"] == "Usage" and r["CommitmentDiscountStatus"] == "Unused" and r["CommitmentDiscountId"]]
        purchases = [r for r in billing if r["ProviderName"] == provider and r["ChargeCategory"] == "Purchase"]
        reference = money(sum((dec(r["ListCost"]) for r in used), ZERO))
        used_effective = money(sum((dec(r["EffectiveCost"]) for r in used), ZERO))
        unused_effective = money(sum((dec(r["EffectiveCost"]) for r in unused), ZERO))
        amortized = money(used_effective + unused_effective)
        advantage = money(reference - amortized)
        purchase_cash = money(sum((dec(r["BilledCost"]) for r in purchases), ZERO))
        provider_rows.append({
            "provider": provider,
            "covered_ondemand_list_proxy_usd": as_money(reference),
            "covered_used_effective_cost_usd": as_money(used_effective),
            "unused_commitment_effective_cost_usd": as_money(unused_effective),
            "total_commitment_effective_cost_usd": as_money(amortized),
            "q3_illustrative_advantage_usd": as_money(advantage),
            "advantage_pct": pct(advantage / reference * 100),
            "purchase_cash_billed_usd_NOT_ADDITIVE": as_money(purchase_cash),
            "used_records": len(used), "unused_records": len(unused), "purchase_records": len(purchases)
        })
    check("Historical AWS commitment effective cost", provider_rows[0]["total_commitment_effective_cost_usd"] == "37720.00")
    check("Historical Azure commitment effective cost", provider_rows[1]["total_commitment_effective_cost_usd"] == "3069.00")
    check("Historical combined illustrative cost advantage", sum((dec(x["q3_illustrative_advantage_usd"]) for x in provider_rows),ZERO) == Decimal("11247.68"))

    # Selection: all comparisons are at the same demand profile over the SAME 78 days.
    rank = {"0.80": 0, "1.00": 1, "1.20": 2, "spike_sep14_18": 3}
    choices = []
    full_scorecard = []
    def chosen_record(r, label, reference):
        return {
            "demand_profile": r["demand_profile"], "selection_rule": label,
            "purchasing_plan": r["purchasing_plan"], "scaling_policy": r["scaling_policy"],
            "simulation_cost_78d_usd": as_money(r["simulation_cost_78d_usd"]),
            "fixed_capacity_all_ondemand_benchmark_78d_usd": as_money(reference["all_ondemand_fixed_peak_reference_78d_usd"]),
            "exact_usage_all_ondemand_benchmark_78d_usd": as_money(reference["all_ondemand_exact_usage_reference_78d_usd"]),
            "modeled_difference_vs_fixed_capacity_usd": as_money(dec(reference["all_ondemand_fixed_peak_reference_78d_usd"])-dec(r["simulation_cost_78d_usd"])),
            "modeled_difference_vs_fixed_capacity_pct": pct((dec(reference["all_ondemand_fixed_peak_reference_78d_usd"])-dec(r["simulation_cost_78d_usd"]))/dec(reference["all_ondemand_fixed_peak_reference_78d_usd"])*100),
            "modeled_difference_vs_exact_usage_usd": as_money(dec(reference["all_ondemand_exact_usage_reference_78d_usd"])-dec(r["simulation_cost_78d_usd"])),
            "modeled_difference_vs_exact_usage_pct": pct((dec(reference["all_ondemand_exact_usage_reference_78d_usd"])-dec(r["simulation_cost_78d_usd"]))/dec(reference["all_ondemand_exact_usage_reference_78d_usd"])*100),
            "purchasing_component_vs_fixed_capacity_usd": as_money(r["purchasing_effect_vs_fixed_peak_usd"]),
            "scaling_component_vs_same_plan_fixed_usd": as_money(r["scaling_effect_vs_same_plan_fixed_peak_usd"]),
            "emergency_provider_days": int(r["emergency_provider_days"]),
            "resizing_operations": int(r["resizing_operations"]),
            "scope": "78d synthetic selected AWS/Azure cohort; not realized invoice savings"
        }

    for profile in sorted(profiles, key=lambda x:rank[x]):
        subset = [r for r in implementable if r["demand_profile"] == profile]
        reference = next(r for r in subset if r["purchasing_plan"] == "all_on_demand" and r["scaling_policy"] == "fixed_peak_calibration")
        best_cost = min(subset, key=lambda x:(dec(x["simulation_cost_78d_usd"]), int(x["emergency_provider_days"])))
        min_emer = min(int(r["emergency_provider_days"]) for r in subset)
        conservative = min((r for r in subset if int(r["emergency_provider_days"]) == min_emer), key=lambda x:dec(x["simulation_cost_78d_usd"]))
        for r, lab in [(best_cost,"lowest_cost_nonoracle"), (conservative, "minimum_emergency_days_then_cost")]:
            choices.append(chosen_record(r,lab,reference))
        for r in subset:
            z = chosen_record(r, "candidate_nonoracle", reference)
            z["benchmark_unattainable_oracle"] = False
            full_scorecard.append(z)

    check("Eight decision outcomes", len(choices) == 8)
    hist_low = next(r for r in choices if r["demand_profile"] == "1.00" and r["selection_rule"]=="lowest_cost_nonoracle")
    hist_low_emer = next(r for r in choices if r["demand_profile"] == "1.00" and r["selection_rule"]=="minimum_emergency_days_then_cost")
    check("Reproduce historical-demand low-cost strategy", hist_low["simulation_cost_78d_usd"] == "33248.24" and hist_low["emergency_provider_days"] == 7)
    check("Reproduce conservative historical-demand strategy", hist_low_emer["simulation_cost_78d_usd"] == "34165.03" and hist_low_emer["emergency_provider_days"] == 0)
    risk_cost = money(dec(hist_low_emer["simulation_cost_78d_usd"]) - dec(hist_low["simulation_cost_78d_usd"]))
    check("Seven emergency provider-day elimination price", risk_cost == Decimal("916.79"), risk_cost)

    # Order-volume denominator is the WHOLE synthetic company; cohort/order is only an illustrative normalization.
    unit_rows = [
        {"measure":"Q3 all-charge billed cost per Northwind order","window":"92d Q3", "numerator_usd":as_money(billed), "order_denominator":q3_orders,"usd_per_order":f"{billed/Decimal(q3_orders):.6f}","cost_basis":"FOCUS BilledCost all charges","interpretation":"descriptive ratio; no invoice-to-order mapping"},
        {"measure":"Q3 all-charge effective cost per Northwind order","window":"92d Q3", "numerator_usd":as_money(effective), "order_denominator":q3_orders,"usd_per_order":f"{effective/Decimal(q3_orders):.6f}","cost_basis":"FOCUS EffectiveCost all charges","interpretation":"descriptive ratio; includes different accounting treatment"}
    ]
    for selection in [hist_low, hist_low_emer]:
        unit_rows.append({
            "measure": "78d modeled selected-cohort cost per Northwind order: "+selection["selection_rule"],
            "window": "78d Jul15–Sep30",
            "numerator_usd":selection["simulation_cost_78d_usd"],"order_denominator":eval_orders,
            "usd_per_order": f"{dec(selection['simulation_cost_78d_usd']) / Decimal(eval_orders):.6f}",
            "cost_basis":"hypothetical selected AWS/Azure pricing/capacity proxy",
            "interpretation":"NOT actual cost per customer order; eligible workload ↔ order attribution unverified"
        })
    unit_rows.insert(2,{
        "measure":"78d modeled fixed-capacity cohort benchmark cost per Northwind order","window":"78d Jul15–Sep30", "numerator_usd":hist_low["fixed_capacity_all_ondemand_benchmark_78d_usd"],"order_denominator":eval_orders,
        "usd_per_order":f"{dec(hist_low['fixed_capacity_all_ondemand_benchmark_78d_usd']) / Decimal(eval_orders):.6f}",
        "cost_basis":"hypothetical fixed-peak all on-demand capacity proxy",
        "interpretation":"NOT actual cost per customer order; cohort-to-order attribution unverified"
    })

    # Revenue is NOT part of the provided source. These are explicit hypothetical same-period amounts.
    revenues = [Decimal("60000"),Decimal("100000"),Decimal("150000")]
    migration_costs = [Decimal("0"),Decimal("1000"),Decimal("5000")]
    baseline = dec(hist_low["fixed_capacity_all_ondemand_benchmark_78d_usd"])
    exact = dec(hist_low["exact_usage_all_ondemand_benchmark_78d_usd"])
    margin_rows = []
    for revenue in revenues:
        for rule, cost in [("fixed_capacity_all_ondemand",baseline),("exact_usage_all_ondemand",exact),("cost_priority_model",dec(hist_low["simulation_cost_78d_usd"])),("zero_emergency_model",dec(hist_low_emer["simulation_cost_78d_usd"]))]:
            # This is not a full-company profit margin.
            margin_rows.append({
                "hypothetical_78d_revenue_usd":as_money(revenue),"policy":rule,
                "model_cohort_cost_78d_usd":as_money(cost),
                "illustrative_cloud_only_contribution_usd":as_money(revenue-cost),
                "illustrative_cloud_only_contribution_margin_pct":pct((revenue-cost)/revenue*100),
                "difference_in_margin_vs_fixed_capacity_percentage_points":pct((baseline-cost)/revenue*100),
                "revenue_actual_or_observed":"NO — hypothetical amount",
                "excludes_all_other_business_expenses":"YES",
            })

    implementation_rows=[]
    for plan,cost,emer in [("cost_priority_model",dec(hist_low["simulation_cost_78d_usd"]),hist_low["emergency_provider_days"]),("zero_emergency_model",dec(hist_low_emer["simulation_cost_78d_usd"]),hist_low_emer["emergency_provider_days"])]:
        for deploy in migration_costs:
            diff_fixed = baseline - cost - deploy
            diff_exact = exact - cost - deploy
            implementation_rows.append({
                "strategy":plan,"hypothetical_one_time_implementation_cost_usd":as_money(deploy),
                "net_modeled_difference_vs_fixed_benchmark_usd":as_money(diff_fixed),
                "net_modeled_difference_vs_exact_usage_benchmark_usd":as_money(diff_exact),
                "emergency_provider_days":emer,
                "actual_implementation_cost_known":"NO",
                "scope":"one simulated 78-day window; excludes downtime/migration risks"
            })
    check("Illustrative revenue grid populated", len(margin_rows)==12)
    check("Hypothetical implementation cost grid populated", len(implementation_rows)==6)

    # Machine-readable security/governance warning for Power BI data owners.
    kpis=[
        {"metric":"Actual Q3 billed cost","value":as_money(billed),"unit":"USD","coverage":"all providers, 92d, all charges","source":"FOCUS BilledCost","security":"respect approved RLS; raw global figure for authorized executives only"},
        {"metric":"Actual Q3 effective cost","value":as_money(effective),"unit":"USD","coverage":"all providers, 92d, all charges","source":"FOCUS EffectiveCost","security":"respect approved RLS; raw global figure for authorized executives only"},
        {"metric":"Synthetic selected-cohort fixed baseline","value":as_money(baseline),"unit":"USD","coverage":"AWS+Azure selected workloads, 78d","source":"Week 3 Day 5 model","security":"do not treat as tenant-level RLS-ready"},
        {"metric":"Synthetic selected-cohort cost-priority strategy","value":hist_low["simulation_cost_78d_usd"],"unit":"USD","coverage":"AWS+Azure selected workloads, 78d","source":"Week 3 Day 5 model","security":"do not expose to unauthorized tenants as though filtered"},
        {"metric":"Modeled difference vs fixed-capacity baseline","value":hist_low["modeled_difference_vs_fixed_capacity_usd"],"unit":"USD","coverage":"AWS+Azure selected workloads, 78d","source":"Week 3 Day 5 model","security":"global research scenario only, no approved per-cost-center breakdown"},
        {"metric":"Modeled difference vs exact-usage baseline","value":hist_low["modeled_difference_vs_exact_usage_usd"],"unit":"USD","coverage":"AWS+Azure selected workloads, 78d","source":"Week 3 Day 5 model","security":"global research scenario only, no approved per-cost-center breakdown"},
        {"metric":"Cost to remove seven emergency provider-days","value":as_money(risk_cost),"unit":"USD","coverage":"AWS+Azure selected workloads, 78d historical-demand replay","source":"Week 3 Day 5 model","security":"global research scenario only"},
        {"metric":"Actual profit margin","value":"UNAVAILABLE","unit":"percent","coverage":"no revenue or total operating costs in supplied data","source":"not observed","security":"never derive from billing alone"},
    ]

    write_csv("day6_historical_commitment_reconciliation.csv",list(provider_rows[0]),provider_rows)
    write_csv("day6_modeled_strategy_comparison.csv",list(choices[0]),choices)
    write_csv("day6_nonoracle_candidate_scorecard.csv",list(full_scorecard[0]),full_scorecard)
    write_csv("day6_unit_cost_context.csv",list(unit_rows[0]),unit_rows)
    write_csv("day6_illustrative_margin_sensitivity.csv",list(margin_rows[0]),margin_rows)
    write_csv("day6_implementation_cost_sensitivity.csv",list(implementation_rows[0]),implementation_rows)
    write_csv("day6_dashboard_kpi_data_contract.csv",list(kpis[0]),kpis)

    results={
        "status":"PASS_LOCAL_REPRODUCTION_NOT_REAL_SAVINGS_OR_LIVE_DATABASE_VERIFICATION",
        "source_dataset":"The FinOps Desk FOCUS Q3 2026 synthetic Northwind Analytics",
        "source_license":"CC BY 4.0",
        "input_sha256":{n:sha256(p) for n,p in paths.items()},
        "checks":checks,
        "number_of_checks_passed":len(checks),
        "input_counts":{"billing_rows":len(billing),"billing_columns":len(billing[0]),"order_rows":len(orders),"scenario_rows":len(scenarios),"nonoracle_rows":len(implementable)},
        "actual_synthetic_source_financials_usd":{"billed":as_money(billed),"effective":as_money(effective),"list":as_money(list_cost),"usage_billed":as_money(usage_billed),"usage_effective":as_money(usage_effective)},
        "source_category_counts":dict(cat_count),
        "order_context":{"q3_orders":q3_orders,"evaluation_78d_orders":eval_orders},
        "historical_commitment_summary":provider_rows,
        "historical_demand_strategy":{"cost_priority":hist_low,"minimum_emergency":hist_low_emer,"premium_to_remove_emergency_days_usd":as_money(risk_cost)},
        "dataset_warnings":[
            "Cash purchases and accrual/amortized commitment EffectiveCost must NOT be added together",
            "Actual revenue, gross profit, net profit, and implementation costs are unavailable; margin grid is hypothetical cloud-only contribution only",
            "Simulation refers to AWS/Azure selected cohort and a 78-day evaluation, not Q3 all-charge billing or future quarters",
            "Perfect-information oracle scenarios are excluded from implementable choices",
            "Order count is whole-company synthetic volume, not verified attribution to AWS/Azure simulated cohort",
            "Power BI aggregation must not bypass cost-center row-level security or silently present global scenario totals as tenant-scoped",
            "No real cloud SKU pricing, commitments cancellation options, infrastructure utilization, physical capacity, or service-level data were supplied",
            "No live MySQL, dbt, or Power BI model was executed as part of this package"
        ]
    }
    OUT.joinpath("day6_local_validation_results.json").write_text(json.dumps(results,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return results


if __name__ == "__main__":
    out=prepare()
    print(f"PASS — {out['number_of_checks_passed']} local checks")
    print(json.dumps({"selected_78d":out['historical_demand_strategy'],"outputs_directory":str(OUT)},indent=2))
