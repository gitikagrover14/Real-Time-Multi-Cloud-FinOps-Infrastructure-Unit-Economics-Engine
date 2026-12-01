"""One-time reproducible builder for the Day 4 analysis notebook."""
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]

def md(s):return {'cell_type':'markdown','metadata':{},'source':s}
def code(s):return {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s}

cells=[
 md('# Week 3 – Day 4: Dynamic scaling what-if simulations\n**Owner:** Taeyun | **Scope:** AWS/Azure synthetic covered workloads only.\n\nThis notebook explores the scenario engine; all modeled costs are **78-day evaluations after 14 calibration days**, not actual AWS/Azure bills or deployable resource changes. The model uses a USD/day covered-ListCost proxy, **not vCPU or physical capacity**.'),
 code('''from pathlib import Path
import subprocess, sys
import pandas as pd
import matplotlib.pyplot as plt

root = Path.cwd()
if not (root / "scripts" / "taeyun_week3_day4_dynamic_scaling.py").exists():
    root = root.parent
assert (root / "data" / "taeyun" / "week3" / "day3_daily_scenario_detail.csv").exists(), "Extract the full ZIP first"
print("Root:", root.resolve())'''),
 md('## 1. Re-run the standalone scenario engine\nThe core simulator requires only the Python standard library. The notebook uses pandas and matplotlib for displaying results.'),
 code('''result = subprocess.run(
    [sys.executable, "scripts/taeyun_week3_day4_dynamic_scaling.py"],
    cwd=root, capture_output=True, text=True, check=True
)
print(result.stdout)'''),
 md('## 2. Compare six scaling policies at observed demand\nThe comparison baseline is *hypothetical always-on provisioned capacity*, not Day 3 exact-pay-per-usage cloud billing.'),
 code('''results = pd.read_csv(root / "outputs/taeyun/week3/day4_scaling_policy_results.csv")
cols = ["purchasing_plan", "scaling_policy", "simulation_total_usd", "difference_vs_static_peak_usd", "emergency_days"]
comparison = results[(results.demand_profile == "1.00") & (
    results.purchasing_plan.isin(["all_on_demand", "mixed_aws75_azure100"]))]
display(comparison[cols].round(2))'''),
 md('## 3. Visualize modeled cost under the six strategies'),
 code('''for plan in ["all_on_demand", "mixed_aws75_azure100"]:
    selected = comparison[comparison.purchasing_plan==plan]
    fig,ax=plt.subplots(figsize=(11,4))
    ax.bar(selected.scaling_policy, selected.simulation_total_usd)
    ax.set_title(f"78-day modeled scaling cost: {plan}")
    ax.set_ylabel("USD, synthetic scenario")
    ax.tick_params(axis="x",rotation=60)
    ax.grid(axis="y",alpha=.2)
    plt.tight_layout()
    plt.show()'''),
 md('## 4. Demand-spike sensitivity and emergency-provider-day risk\nThe `spike_sep14_18` scenario adds a hypothetical 60% demand shock on five dates in September. Emergency capacity is assumed available at 1.25× the proxy rate; no production SLA is validated.'),
 code('''spikes = results[(results.demand_profile=="spike_sep14_18") & (
    results.purchasing_plan == "all_on_demand")]
display(spikes[["scaling_policy","simulation_total_usd", "difference_vs_static_peak_usd", "emergency_days"]].round(2))'''),
 md('## 5. Automated validation evidence'),
 code('''import json
validation=json.loads((root / "outputs/taeyun/week3/day4_scaling_validation.json").read_text())
print("Internal checks:", validation["totals"]["checks_passed"])
print("Provider-day cases:", validation["totals"]["provider_day_rows"])
assert all(c["passed"] for c in validation["checks"])
print("PASS: all checks")'''),
 md('## 6. Interpretation and handoff\n- **Fixed commitments do not scale** in these operational policies; only residual on-demand capacity is varied.\n- A savings figure exists **only relative to the synthetic provisioned-capacity baseline**. The Day 3 exact-usage reference is lower than simulated provision costs.\n- There are no physical capacity, utilization or SLA measurements, and no real provider prices.\n- Gitika’s whole-cloud `predicted_daily_spending` is **BilledCost**, whereas this notebook needs provider-level eligible **ListCost** demand; do not directly substitute forecasts.\n- Next: Day 5 evaluates cost-and-risk trade-offs and operational feasibility.'),
]
obj={'cells':cells,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python','version':'3.11'}},'nbformat':4,'nbformat_minor':5}
path=root/'notebooks'/'week3_day4_dynamic_scaling.ipynb'
path.write_text(json.dumps(obj,indent=2)+'\n')
print('Created',path)
