#!/usr/bin/env python3
"""Optional visualizations for Week 3 Day 5. Requires matplotlib/pandas.
Run from anywhere: python scripts/taeyun_week3_day5_plot_results.py
"""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
O=ROOT/'outputs/taeyun/week3'
sc=pd.read_csv(O/'day5_scenario_scorecard.csv')
choices=pd.read_csv(O/'day5_policy_recommendations.csv')
risk=pd.read_csv(O/'day5_operational_penalty_sensitivity.csv')

# 1. Scenario-wise cost comparison with consistent within-demand comparator.
profiles=['0.80','1.00','1.20','spike_sep14_18'];labels=['-20% demand','Historical','+20% demand','5-day spike']
fig,ax=plt.subplots(figsize=(11,6))
x=list(range(4));vals=[]
for p in profiles:
 part=choices[choices.demand_profile==p]
 base=float(sc[(sc.demand_profile==p)&(sc.purchasing_plan=='all_on_demand')&(sc.scaling_policy=='fixed_peak_calibration')]['simulation_cost_78d_usd'].iloc[0])
 low=float(part[part.selection_rule=='lowest_modeled_cost_nonoracle']['modeled_cost_78d_usd'].iloc[0])
 zero=part[part.selection_rule=='lowest_cost_zero_emergency']['modeled_cost_78d_usd'].iloc[0]
 vals.append((base,low,float(zero) if pd.notna(zero) else float('nan')))
width=.26
for j,name in enumerate(['Fixed-capacity all on-demand','Lowest modeled cost','Lowest cost with no emergency']):
 ax.bar([i+(j-1)*width for i in x],[r[j] for r in vals],width,label=name)
ax.set_xticks(x,labels);ax.set_ylabel('Simulated 78-day cost (USD)')
ax.set_title('Hypothetical purchasing + scaling: scenario-wise comparisons')
ax.legend();ax.grid(axis='y',alpha=.25);fig.tight_layout();fig.savefig(O/'day5_cost_optimization_comparison.png',dpi=180);plt.close(fig)

# 2. Cost/emergency trade-off (historical demand) with nonoracle policies only.
scs=sc[(sc.demand_profile=='1.00')&(~sc.benchmark_unattainable_oracle)].copy()
fig,ax=plt.subplots(figsize=(11,6))
for name,sub in scs.groupby('purchasing_plan'):
 ax.scatter(sub.emergency_provider_days,sub.simulation_cost_78d_usd,label=name,s=52)
front=pd.read_csv(O/'day5_cost_reliability_frontier.csv');front=front[front.demand_profile=='1.00']
for _,r in front.iterrows():
 ax.annotate(r.scaling_policy.replace('_',' '),(r.emergency_provider_days,r.cost_78d_usd),fontsize=8,xytext=(5,4),textcoords='offset points')
ax.set_title('Historical demand: cost vs emergency-capacity provider-days')
ax.set_xlabel('Emergency provider-days across AWS + Azure (78 days each)')
ax.set_ylabel('Modeled 78-day cost (USD)');ax.grid(alpha=.25);ax.legend();fig.tight_layout();fig.savefig(O/'day5_cost_reliability_frontier.png',dpi=180);plt.close(fig)

# 3. Reliability penalty sensitivity (hypothetical $ per emergency provider-day).
fig,ax=plt.subplots(figsize=(10,5))
for p,lab in [('1.00','Historical'),('spike_sep14_18','Five-day spike')]:
 sub=risk[risk.demand_profile==p]
 ax.plot(sub.extra_reliability_penalty_per_emergency_provider_day_usd,sub.illustrative_risk_adjusted_score_usd,marker='o',label=lab)
ax.set_title('Illustrative reliability penalty sensitivity (NOT cash charges)')
ax.set_xlabel('Hypothetical additional penalty per emergency provider-day (USD)')
ax.set_ylabel('Simulated cost + hypothetical penalty (USD)')
ax.grid(alpha=.25);ax.legend();fig.tight_layout();fig.savefig(O/'day5_reliability_penalty_sensitivity.png',dpi=180);plt.close(fig)
print('Charts saved to',O)
