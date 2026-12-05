#!/usr/bin/env python3
"""Optional review visualizations (matplotlib required; no effect on core tests)."""
from pathlib import Path
import csv
from decimal import Decimal as D
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
O=ROOT/'outputs/taeyun/week3'

def read(name):
    with (O/name).open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))

rec=read('day7_optimization_decision_matrix.csv')
baseline=[r for r in rec if r['demand_profile']=='1.00' and r['status']=='feasible']
assert len(baseline)==2
fig,ax=plt.subplots(figsize=(8,5))
for r in baseline:
    x=int(r['emergency_provider_days']);y=float(D(r['modeled_cost_78d_usd']))
    label='Cost-minimum' if r['selection_rule']=='lowest_modeled_cost_nonoracle' else 'Zero-emergency option'
    ax.scatter([x],[y],s=110,label=label)
    ax.annotate(f'${y:,.2f}',(x,y),xytext=(8,5),textcoords='offset points')
ax.set_xlabel('Modeled emergency provider-days (78-day Q3 replay)');ax.set_ylabel('Modeled cost (USD, synthetic)')
ax.set_title('Trade-off: Lower modeled cost vs. emergency capacity needs')
ax.legend(); ax.grid(alpha=.25);fig.tight_layout();fig.savefig(O/'day7_cost_reliability_tradeoff.png',dpi=180);plt.close(fig)

minimum=[r for r in rec if r['selection_rule']=='lowest_modeled_cost_nonoracle']
names={'0.80':'20% lower','1.00':'Historical','1.20':'20% higher','spike_sep14_18':'Five-day spike'}
fig,ax=plt.subplots(figsize=(9,5))
labels=[names[r['demand_profile']] for r in minimum]
values=[float(D(r['modeled_cost_78d_usd'])) for r in minimum]
ax.bar(labels,values)
ax.set_title('Lowest cost among tested implementable Q3-pattern policies')
ax.set_ylabel('Modeled 78-day cost (USD, synthetic)')
for i,c in enumerate(values):ax.text(i,c+max(values)*.006,f'${c:,.0f}',ha='center',fontsize=9)
ax.set_ylim(0,max(values)*1.13);fig.tight_layout();fig.savefig(O/'day7_historical_scenario_comparison.png',dpi=180);plt.close(fig)

stress=[r for r in read('day7_forecast_stress_summary.csv') if r['forecast_band']=='central' and r['selection_rule']=='min_cost']
fig,ax=plt.subplots(figsize=(9,5))
labels=[r['quarter'] for r in stress];vals=[float(D(r['hypothetical_cost_78d_usd'])) for r in stress]
ax.plot(labels,vals,marker='o')
ax.set_ylim(0,max(vals)*1.17)
ax.set_xlabel('Quarter label used ONLY for forecast-derived demand multiplier')
ax.set_ylabel('Modeled cost for the SAME 78-day Q3 replay (USD)')
ax.set_title('Illustrative forecast-growth stress, NOT future-quarter spending')
for i,v in enumerate(vals):ax.annotate(f'${v:,.0f}',(i,v),xytext=(5,8),textcoords='offset points')
ax.grid(alpha=.25);fig.tight_layout();fig.savefig(O/'day7_forecast_stress_replay.png',dpi=180);plt.close(fig)
print('Created three Day 7 review charts in',O)
