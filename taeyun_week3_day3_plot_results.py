#!/usr/bin/env python3
"""Optional visualization helper (requires matplotlib, not required for simulation)."""
import argparse
import csv
from pathlib import Path


def load_csv(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def draw(output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    out=Path(output)
    data=load_csv(out/'day3_combined_scenario_matrix.csv')
    best=load_csv(out/'day3_best_policies_by_demand.csv')
    fractions=('0','0.25','0.50','0.75','1.00','1.25')
    demands=('0.60','0.80','1.00','1.20','1.50')
    fig,ax=plt.subplots(figsize=(11,6))
    for demand in demands:
        points=[next(row for row in data if row['demand_multiplier']==demand and
                     row['aws_commitment_fraction']==frac and row['azure_commitment_fraction']==frac)
                for frac in fractions]
        ax.plot([float(f)*100 for f in fractions],
                [float(r['scenario_advantage_usd']) for r in points],marker='o',label=f'Demand ×{demand}')
    ax.axhline(0,linewidth=.7,linestyle='--')
    ax.set(title='What-if scenario sensitivity — equal AWS/Azure commitment levels',
           xlabel='Hypothetical commitment sizing (% of reference)',
           ylabel='Modeled cost advantage vs all on-demand (USD, Q3 replay)')
    ax.legend(ncol=3,fontsize=9);ax.grid(True,alpha=.25);fig.tight_layout()
    fig.savefig(out/'day3_commitment_sensitivity.png',dpi=180)
    plt.close(fig)

    fig,ax=plt.subplots(figsize=(10.7,6))
    xs=[float(r['demand_multiplier']) for r in best]
    all_on_demand=[float(r['on_demand_only_usd']) for r in best]
    grid_best=[float(r['scenario_total_usd']) for r in best]
    current=[]
    for d in demands:
        r=next(x for x in data if x['demand_multiplier']==d and x['aws_commitment_fraction']=='1.00' and x['azure_commitment_fraction']=='1.00')
        current.append(float(r['scenario_total_usd']))
    ax.plot(xs,all_on_demand,marker='o',label='All on-demand proxy')
    ax.plot(xs,current,marker='s',label='Reference-sized commitments')
    ax.plot(xs,grid_best,marker='^',label='Lowest modeled cost in tested grid')
    ax.set(title='Modeled purchasing cost vs hypothetical demand',xlabel='Demand multiplier vs synthetic Q3 workload',ylabel='92-day eligible workload cost (USD)')
    ax.grid(True,alpha=.25);ax.legend();fig.tight_layout()
    fig.savefig(out/'day3_policy_cost_frontier.png',dpi=180)
    plt.close(fig)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',default='outputs/taeyun/week3')
    draw(p.parse_args().output)
