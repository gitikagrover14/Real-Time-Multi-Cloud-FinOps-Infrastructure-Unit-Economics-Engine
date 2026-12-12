#!/usr/bin/env python3
"""Optional figures for GitHub documentation; matplotlib only."""
from pathlib import Path
import csv
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
O=ROOT/'outputs'/'taeyun'/'week4'
CH=ROOT/'charts';CH.mkdir(parents=True,exist_ok=True)
def load(n):
    with (O/n).open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
a=load('day6_modeled_strategy_comparison.csv')
selected=[x for x in a if x['demand_profile']=='1.00']
best=next(x for x in selected if x['selection_rule']=='lowest_cost_nonoracle')
cons=next(x for x in selected if x['selection_rule']=='minimum_emergency_days_then_cost')
labels=['All on-demand\nfixed capacity','All on-demand\nexact usage','Cost-priority\ncommitment + scaling','Zero-emergency\ncommitment + scaling']
values=[float(best['fixed_capacity_all_ondemand_benchmark_78d_usd']),float(best['exact_usage_all_ondemand_benchmark_78d_usd']),float(best['simulation_cost_78d_usd']),float(cons['simulation_cost_78d_usd'])]
fig,ax=plt.subplots(figsize=(11,6));bars=ax.bar(labels,values);ax.set_title('78-day modeled cloud cost | historical-demand replay');ax.set_ylabel('Synthetic modeled USD (NOT realized savings)');ax.set_ylim(0,60000)
for b,v in zip(bars,values):ax.text(b.get_x()+b.get_width()/2,v+700,f'${v:,.0f}',ha='center',fontsize=10)
fig.text(.08,.02,'Selected AWS/Azure cohort; hypothetical purchasing and scaling conditions. Different baseline definitions.',fontsize=9)
fig.tight_layout(rect=(0,.06,1,1));fig.savefig(CH/'day6_historical_strategy_cost_comparison.png',dpi=180);plt.close(fig)

m=load('day6_illustrative_margin_sensitivity.csv')
revs=sorted(set(float(x['hypothetical_78d_revenue_usd']) for x in m))
fig,ax=plt.subplots(figsize=(10.5,6))
for policy,label in [('fixed_capacity_all_ondemand','Fixed-capacity model'),('exact_usage_all_ondemand','Exact-usage model'),('cost_priority_model','Cost-priority model'),('zero_emergency_model','Zero-emergency model')]:
 data=sorted((x for x in m if x['policy']==policy),key=lambda x:float(x['hypothetical_78d_revenue_usd']))
 ax.plot([float(x['hypothetical_78d_revenue_usd'])/1000 for x in data],[float(x['illustrative_cloud_only_contribution_margin_pct']) for x in data],marker='o',label=label)
ax.set_xlabel('ASSUMED 78-day selected-cohort revenue ($000s)');ax.set_ylabel('Illustrative cloud-only contribution margin (%)');ax.set_title('Margin sensitivity — illustrative revenue, excludes other expenses');ax.legend();ax.grid(alpha=.22);fig.tight_layout();fig.savefig(CH/'day6_illustrative_cloud_only_margin_sensitivity.png',dpi=180);plt.close(fig)
print('Created 2 financial charts')
