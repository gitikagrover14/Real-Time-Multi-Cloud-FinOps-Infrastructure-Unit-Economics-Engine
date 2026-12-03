#!/usr/bin/env python3
"""Optional charts for Week 3 Day 6 results. Requires matplotlib and pandas."""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
O=ROOT/'outputs/taeyun/week3'

f=pd.read_csv(O/'day6_forecast_growth_factors.csv')
q=['2026Q4','2027Q1','2027Q2']
fig,ax=plt.subplots(figsize=(8,4.7))
for band in ('lower','central','upper'):
    x=f[f['forecast_band']==band].set_index('quarter').loc[q]
    ax.plot(q,x['relative_demand_stress_index'],marker='o',label=band.capitalize())
ax.axhline(1,ls='--',linewidth=.8)
ax.set(title='Forecast-derived demand stress assumptions',xlabel='Forecast quarter',ylabel='Demand index (Q4 central = 1.0)')
ax.legend();ax.grid(alpha=.22);fig.tight_layout()
fig.savefig(O/'day6_forecast_growth_indices.png',dpi=180)
plt.close(fig)

r=pd.read_csv(O/'day6_assumption_policy_choices.csv')
r=r[(r.demand_profile=='1.00') & (r.buffer_multiplier==1.10) & (r.resize_overhead_fraction==0.02)]
fig,ax=plt.subplots(figsize=(8,4.7))
for kind in ('min_cost','min_cost_zero_emergency'):
    x=r[r.selection_rule==kind].sort_values('emergency_price_multiplier')
    ax.plot(x.emergency_price_multiplier,x.modeled_total_78d_usd,marker='o',label=kind.replace('_',' '))
ax.set(title='Historical demand: cost vs emergency price assumption',xlabel='Emergency price multiplier',ylabel='Modeled cost over 78 days (synthetic USD)')
ax.grid(alpha=.22);ax.legend();fig.tight_layout()
fig.savefig(O/'day6_emergency_price_sensitivity.png',dpi=180)
plt.close(fig)

r=pd.read_csv(O/'day6_forecast_bridge_policy_choices.csv')
r=r[(r['forecast_band']=='central') & (r['selection_rule'].isin(['min_cost','min_cost_zero_emergency']))]
fig,ax=plt.subplots(figsize=(8,4.7))
for kind in ('min_cost','min_cost_zero_emergency'):
    x=r[r.selection_rule==kind].set_index('quarter').loc[q]
    ax.plot(q,x.modeled_total_78d_usd,marker='o',label=kind.replace('_',' '))
ax.set(title='78-day replay costs under normalized forecast growth',xlabel='Forecast-driven demand assumption',ylabel='78-day replay cost (synthetic USD)')
ax.legend();ax.grid(alpha=.22);fig.tight_layout()
fig.savefig(O/'day6_forecast_stress_cost_comparison.png',dpi=180)
plt.close(fig)
print('Created 3 charts in',O)
