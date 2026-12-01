#!/usr/bin/env python3
"""Optional charts for Day 4. Needs pandas/matplotlib; core simulator does not."""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
root=Path(__file__).resolve().parents[1]
out=root/'outputs'/'taeyun'/'week3'
df=pd.read_csv(out/'day4_scaling_policy_results.csv')
labels={
 'fixed_peak_calibration':'Fixed peak (14d)',
 'fixed_p90_calibration':'Fixed p90 (14d)',
 'lag1_buffer_10pct':'Previous day +10%',
 'rolling7_max_buffer_10pct':'7-day max +10%',
 'ramp_limited_lag1':'Ramp-limited +10%',
 'perfect_daily_oracle':'Perfect daily (oracle)'}
order=list(labels.keys())

def bar_chart(plan,filename,title):
    z=df[(df.demand_profile=='1.00') & (df.purchasing_plan==plan)].set_index('scaling_policy').loc[order]
    fig,ax=plt.subplots(figsize=(11,6))
    ax.barh([labels[k] for k in order],z['simulation_total_usd'])
    ax.invert_yaxis(); ax.set_xlabel('Modeled 78-day cost (USD)')
    ax.set_title(title);ax.grid(axis='x',alpha=.25)
    for i,value in enumerate(z['simulation_total_usd']):
        ax.text(value+250,i,'${:,.0f}'.format(value),va='center',fontsize=9)
    ax.set_xlim(0,max(z['simulation_total_usd'])*1.17)
    fig.tight_layout();fig.savefig(out/filename,dpi=150);plt.close(fig)

bar_chart('all_on_demand','day4_scaling_costs_all_on_demand.png','All on-demand: same workloads, six scaling policies')
bar_chart('mixed_aws75_azure100','day4_scaling_costs_mixed_commitment.png','Mixed 75% AWS / 100% Azure commitments: scaling policy costs')

fig,ax=plt.subplots(figsize=(11,6))
scenarios=['0.80','1.00','1.20','spike_sep14_18']
for plan,name in [('all_on_demand','All on-demand'),('mixed_aws75_azure100','Mixed commitments')]:
    z=df[(df.purchasing_plan==plan)&(df.scaling_policy=='lag1_buffer_10pct')].set_index('demand_profile').loc[scenarios]
    ax.plot(range(4),z['difference_vs_static_peak_pct'],marker='o',label=name)
ax.axhline(0,color='gray',linewidth=.8)
ax.set_xticks(range(4),['80% demand','100% demand','120% demand','5-day spike'])
ax.set_ylabel('Modeled reduction vs fixed peak (%)')
ax.set_title('Reactive scaling sensitivity across simulated demand cases')
ax.legend();ax.grid(alpha=.25)
fig.tight_layout();fig.savefig(out/'day4_scaling_sensitivity.png',dpi=150);plt.close(fig)
print('Created 3 static charts in',out)
