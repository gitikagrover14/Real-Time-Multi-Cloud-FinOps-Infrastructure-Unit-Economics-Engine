#!/usr/bin/env python3
"""Week 4 Day 7 evidence audit: offline only; never activates Power BI permissions.

Usage: python scripts/taeyun_week4_day7_final_review_audit.py
Optional: --root /path/to/FinOps_Week4_Day7_Taeyun
Requires only the Python standard library. All source data is synthetic.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import Any

EXPECTED = {
    "rows": 4433,
    "cols": 26,
    "providers": 3,
    "billed_usd": Decimal("332678.83"),
    "effective_usd": Decimal("213887.47"),
    "usage_billed_usd": Decimal("163606.49"),
    "candidate_cost_centers": 15,
    "cost_center_members": 16,
    "unallocated_rows": 10,
    "unallocated_billed_usd": Decimal("16665.74"),
    "unallocated_effective_usd": Decimal("16665.74"),
    "pricing_example_cost_priority": Decimal("33248.24"),
    "pricing_example_low_emergency": Decimal("34165.03"),
    "fixed_cost_example": Decimal("48732.06"),
    "exact_cost_example": Decimal("43290.02"),
}


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def dec(value: str | None) -> Decimal:
    if value in (None, ""):
        return Decimal("0")
    return Decimal(value)


def dollars(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.01")))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate(root: Path, strict: bool = True) -> dict[str, Any]:
    dat = root / "inputs" / "taeyun" / "week4"
    out = root / "outputs" / "taeyun" / "week4"
    out.mkdir(parents=True, exist_ok=True)
    files = {
        "billing": dat / "focus_exercise_2026-q3.csv",
        "orders": dat / "northwind_orders_2026-q3.csv",
        "mapping": dat / "day2_billing_row_mapping_AUDIT_ONLY.csv",
        "centers": dat / "day2_dim_cost_center_UNAPPROVED.csv",
        "entitlements": dat / "day2_user_cost_center_access_EMPTY_TEMPLATE.csv",
        "live": dat / "day4_powerbi_live_acceptance_PENDING.csv",
        "scenarios": dat / "day6_modeled_strategy_comparison.csv",
        "margins": dat / "day6_illustrative_margin_sensitivity.csv",
    }
    v = {k: load_csv(p) for k, p in files.items()}
    billing, mapping, centers = v["billing"], v["mapping"], v["centers"]
    scenarios, live, orders = v["scenarios"], v["live"], v["orders"]
    observed = {
        "source_rows": len(billing),
        "source_columns": len(billing[0]) if billing else 0,
        "providers": sorted(set(row["ProviderName"] for row in billing)),
        "billed_total_usd": dollars(sum((dec(row["BilledCost"]) for row in billing), Decimal("0"))),
        "effective_total_usd": dollars(sum((dec(row["EffectiveCost"]) for row in billing), Decimal("0"))),
        "usage_billed_usd": dollars(sum((dec(row["BilledCost"]) for row in billing if row["ChargeCategory"] == "Usage"), Decimal("0"))),
        "missing_region_rows": sum(not x["RegionId"].strip() for x in billing),
        "missing_resource_rows": sum(not x["ResourceId"].strip() for x in billing),
        "mapping_rows": len(mapping),
        "candidate_centers": len([x for x in centers if x["CostCenterKey"] != "CC_UNALLOCATED"]),
        "center_members": len(centers),
        "approved_center_members": sum(x["IsProductionApproved"].upper() == "TRUE" for x in centers),
        "real_user_grants": len(v["entitlements"]),
        "unallocated_rows": sum(x["CostCenterKey"] == "CC_UNALLOCATED" for x in mapping),
        "unallocated_billed_usd": dollars(sum((dec(x["SourceBilledCostUSD"]) for x in mapping if x["CostCenterKey"] == "CC_UNALLOCATED"), Decimal("0"))),
        "unallocated_effective_usd": dollars(sum((dec(x["SourceEffectiveCostUSD"]) for x in mapping if x["CostCenterKey"] == "CC_UNALLOCATED"), Decimal("0"))),
        "planned_live_viewer_tests": len(live),
        "live_viewer_tests_recorded_pass": sum(x["Status"].upper() == "PASS" and bool(x["ObservedResult"].strip()) for x in live),
        "simulated_strategy_rows": len(scenarios),
        "order_days": len(orders),
        "order_total": sum(int(x["orders"]) for x in orders),
    }
    checks: list[dict[str, Any]] = []
    def ck(name: str, ok: bool, area: str, critical: bool = True):
        checks.append({"check": name, "area": area, "result": "PASS" if ok else "FAIL", "critical": critical})

    ck("Expected FOCUS source rows", len(billing) == EXPECTED["rows"], "SOURCE")
    ck("Expected FOCUS source columns", len(billing) > 0 and len(billing[0]) == EXPECTED["cols"], "SOURCE")
    ck("Three cloud providers", len(observed["providers"]) == EXPECTED["providers"], "SOURCE")
    ck("One currency (USD)", set(x["BillingCurrency"] for x in billing) == {"USD"}, "SOURCE")
    ck("FOCUS billed total equals locked baseline", dec(observed["billed_total_usd"]) == EXPECTED["billed_usd"], "FINANCE")
    ck("FOCUS effective total equals locked baseline", dec(observed["effective_total_usd"]) == EXPECTED["effective_usd"], "FINANCE")
    ck("Usage-only billed total equals separately defined base", dec(observed["usage_billed_usd"]) == EXPECTED["usage_billed_usd"], "FINANCE")
    ck("No duplicate mapping ordinals", len({x["LocalSourceRowOrdinal"] for x in mapping}) == len(mapping), "SECURITY")
    ck("Mapping covers each source record", len(mapping) == len(billing), "SECURITY")
    ck("Mapping does not claim Spend_ID", all(x["NotWarehouseSpendID"] == "YES_DO_NOT_JOIN_BY_ROW_NUMBER" for x in mapping), "SECURITY")
    ck("Mapping amounts agree row-by-row (audit order only)", all(dec(a["BilledCost"]) == dec(b["SourceBilledCostUSD"]) and dec(a["EffectiveCost"]) == dec(b["SourceEffectiveCostUSD"]) for a,b in zip(billing,mapping)), "SECURITY")
    ck("Every mapped row has center key", all(x["CostCenterKey"] for x in mapping), "SECURITY")
    ck("All mapped keys occur in candidate dimension", all(x["CostCenterKey"] in {c["CostCenterKey"] for c in centers} for x in mapping), "SECURITY")
    ck("Cost-center dimension keys unique", len({x["CostCenterKey"] for x in centers}) == len(centers), "SECURITY")
    ck("Fifteen proposed scopes", observed["candidate_centers"] == EXPECTED["candidate_cost_centers"], "SECURITY")
    ck("Sixteen cost-center dimension rows including exception", observed["center_members"] == EXPECTED["cost_center_members"], "SECURITY")
    ck("Exception center exists and is blocked", len([x for x in centers if x["CostCenterKey"] == "CC_UNALLOCATED" and x["ApprovalStatus"] == "BLOCKED"]) == 1, "SECURITY")
    ck("No center approved", observed["approved_center_members"] == 0, "SECURITY")
    ck("No real user entitlements", observed["real_user_grants"] == 0, "SECURITY")
    ck("Ten unattributed records", observed["unallocated_rows"] == EXPECTED["unallocated_rows"], "SECURITY")
    ck("Unallocated BilledCost reconciles", dec(observed["unallocated_billed_usd"]) == EXPECTED["unallocated_billed_usd"], "SECURITY")
    ck("Unallocated EffectiveCost reconciles", dec(observed["unallocated_effective_usd"]) == EXPECTED["unallocated_effective_usd"], "SECURITY")
    ck("Production access remains default-denied", observed["approved_center_members"] == 0 and observed["real_user_grants"] == 0, "SECURITY")
    ck("All live acceptance tests still clearly pending", len(live) == 26 and all(x["Status"] == "PENDING_LIVE_VIEWER_TEST" for x in live), "SECURITY")
    ck("Scenario scorecard has eight selected rows", len(scenarios) == 8, "SCENARIO")
    ck("All scenarios correctly reconciled to both comparators", all(dec(x["fixed_capacity_all_ondemand_benchmark_78d_usd"]) - dec(x["simulation_cost_78d_usd"]) == dec(x["modeled_difference_vs_fixed_capacity_usd"]) and dec(x["exact_usage_all_ondemand_benchmark_78d_usd"]) - dec(x["simulation_cost_78d_usd"]) == dec(x["modeled_difference_vs_exact_usage_usd"]) for x in scenarios), "SCENARIO")
    ck("Cost decomposition reconciles", all(dec(x["purchasing_component_vs_fixed_capacity_usd"]) + dec(x["scaling_component_vs_same_plan_fixed_usd"]) == dec(x["modeled_difference_vs_fixed_capacity_usd"]) for x in scenarios), "SCENARIO")
    ck("Historical-demand pair present", {x["selection_rule"] for x in scenarios if x["demand_profile"] == "1.00"} == {"lowest_cost_nonoracle","minimum_emergency_days_then_cost"}, "SCENARIO")
    at_base = {x["selection_rule"]:x for x in scenarios if x["demand_profile"] == "1.00"}
    cheap = at_base.get("lowest_cost_nonoracle", {})
    safe = at_base.get("minimum_emergency_days_then_cost", {})
    ck("Historical cost-priority model matches prior audit", dec(cheap.get("simulation_cost_78d_usd")) == EXPECTED["pricing_example_cost_priority"], "SCENARIO")
    ck("Historical low-emergency model matches prior audit", dec(safe.get("simulation_cost_78d_usd")) == EXPECTED["pricing_example_low_emergency"], "SCENARIO")
    ck("Both baselines fixed to same 78-day history", dec(cheap.get("fixed_capacity_all_ondemand_benchmark_78d_usd")) == EXPECTED["fixed_cost_example"] and dec(cheap.get("exact_usage_all_ondemand_benchmark_78d_usd")) == EXPECTED["exact_cost_example"], "SCENARIO")
    ck("Operational tradeoff recorded", int(cheap.get("emergency_provider_days", "-1")) == 7 and int(safe.get("emergency_provider_days", "-1")) == 0 and (dec(safe.get("simulation_cost_78d_usd")) - dec(cheap.get("simulation_cost_78d_usd"))) == Decimal("916.79"), "SCENARIO")
    ck("92 daily order rows", observed["order_days"] == 92, "UNIT_ECONOMICS")
    ck("Order count reconciles", observed["order_total"] == 4595393, "UNIT_ECONOMICS")
    ck("No negative actual billing dates", all(x["ChargePeriodStart"].startswith("2026-") for x in billing), "SOURCE")
    failed = [x for x in checks if x["result"] == "FAIL"]
    report = {
        "project": "FinOps | Taeyun Week 4 Day 7 final local validation",
        "source_classification": "synthetic_educational_data",
        "test_scope": "Offline CSV/source mapping and scenario reconciliation only; no Power BI Service, PBIX RLS activation, MySQL execution or approved permissions tested",
        "checks_passed": len(checks) - len(failed),
        "checks_total": len(checks),
        "checks": checks,
        "observed": observed,
        "release_status": "HOLD: Do not release secured Viewer dashboard; business approvals and real Viewer tests outstanding",
        "github_upload_status": "NOT_PUSHED",
        "file_sha256": {k: sha256(p) for k,p in files.items()},
    }
    (out / "day7_final_validation.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    with (out / "day7_validation_checks.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=["check","area","result","critical"]);w.writeheader();w.writerows(checks)
    with (out / "day7_financial_strategy_summary.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=["demand_profile","selection_rule","purchasing_plan","scaling_policy","cost_78d_usd","difference_vs_fixed_78d_usd","difference_vs_exact_78d_usd","emergency_provider_days","interpretation"])
        w.writeheader()
        for r in scenarios:
            w.writerow({"demand_profile":r["demand_profile"],"selection_rule":r["selection_rule"],"purchasing_plan":r["purchasing_plan"],"scaling_policy":r["scaling_policy"],"cost_78d_usd":r["simulation_cost_78d_usd"],"difference_vs_fixed_78d_usd":r["modeled_difference_vs_fixed_capacity_usd"],"difference_vs_exact_78d_usd":r["modeled_difference_vs_exact_usage_usd"],"emergency_provider_days":r["emergency_provider_days"],"interpretation":"Illustrative synthetic 78-day selected AWS/Azure cohort; not realized savings"})
    if strict and failed:
        raise AssertionError(f"{len(failed)} final review checks failed: {[a['check'] for a in failed]}")
    return report


def main():
    a=argparse.ArgumentParser();a.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1]);a.add_argument("--allow-fail",action="store_true");args=a.parse_args()
    r=generate(args.root,strict=not args.allow_fail)
    print(f"Day 7 local checks: {r['checks_passed']}/{r['checks_total']} PASS. Release: HOLD (pending actual Power BI approvals and live Viewer tests).")

if __name__ == "__main__":
    main()
