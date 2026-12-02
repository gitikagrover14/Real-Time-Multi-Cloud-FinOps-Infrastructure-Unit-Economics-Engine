#!/usr/bin/env python3
"""Week 3 Day 5: auditable what-if optimization over the Day 4 78-day simulation.

Python 3.9+. Standard library only. Assumptions are inherited UNCHANGED from
Day 4. No real cloud prices, committed entitlements, or live warehouse required.

python scripts/taeyun_week3_day5_optimization.py
python -m unittest discover -s tests -p 'test_week3_day5*.py' -v
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from decimal import Decimal as D, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

CENT=D('0.01'); TOL=D('0.01'); Z=D('0')
PROFILES=('0.80','1.00','1.20','spike_sep14_18')
PLANS=('all_on_demand','reference_size','mixed_aws75_azure100')
POLICIES=('fixed_peak_calibration','fixed_p90_calibration','lag1_buffer_10pct',
          'rolling7_max_buffer_10pct','ramp_limited_lag1','perfect_daily_oracle')
ORACLE='perfect_daily_oracle'
FIXED='fixed_peak_calibration'
NUMS=('eligible_demand_proxy_usd','fixed_commitment_cost_usd',
      'required_on_demand_proxy_usd','planned_on_demand_capacity_proxy_usd',
      'emergency_on_demand_proxy_usd','idle_planned_capacity_proxy_usd',
      'planned_capacity_charge_usd','emergency_charge_usd','resize_overhead_usd',
      'simulation_total_usd','exact_usage_day3_reference_usd','fixed_peak_comparator_usd',
      'difference_vs_static_peak_usd','difference_vs_static_peak_pct',
      'additional_cost_vs_exact_usage_usd')
INTS=('emergency_days','capacity_idle_days','scale_changes')
KEY=('demand_profile','purchasing_plan','scaling_policy')
PENALTIES=(D('0'),D('100'),D('250'),D('500'))


def as_decimal(raw):
    try: v=D(str(raw))
    except (ValueError,InvalidOperation) as ex: raise ValueError(f'Invalid number: {raw!r}') from ex
    if not v.is_finite(): raise ValueError(f'Non-finite number: {raw!r}')
    return v


def m(value): return str(value.quantize(CENT,rounding=ROUND_HALF_UP))


def pct(diff,base): return str((D(100)*diff/base).quantize(CENT,rounding=ROUND_HALF_UP)) if base else ''


def close(a,b,tol=TOL): return abs(a-b)<=tol


def read_input(path):
    p=Path(path)
    with p.open('r',encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        cols=reader.fieldnames or []
        required=set(KEY)|set(NUMS)|set(INTS)|{'aws_commitment_fraction','azure_commitment_fraction'}
        if len(set(cols))!=len(cols) or not required.issubset(cols):
            raise ValueError('Day 4 input does not match the expected unique-column schema')
        records=[]
        for raw in reader:
            r=dict(raw)
            if any(not (r[k] or '').strip() for k in KEY): raise ValueError('Empty scenario key')
            for k in NUMS: r[k]=as_decimal(r[k])
            for k in INTS:
                if not str(r[k]).isdigit(): raise ValueError(f'Invalid count {k}: {r[k]}')
                r[k]=int(r[k])
            records.append(r)
    return records


def validate(rows):
    checks=[]
    def ck(name,passed,details=''):
        checks.append({'name':name,'passed':bool(passed),'details':str(details)})
        if not passed: raise AssertionError(f'Validation failed: {name}; {details}')
    keys=[tuple(r[k] for k in KEY) for r in rows]
    ck('72 Day 4 aggregate scenarios',len(rows)==72,len(rows))
    ck('Unique scenario keys',len(set(keys))==len(keys))
    ck('Full scenario grid',set(keys)=={(p,a,b) for p in PROFILES for a in PLANS for b in POLICIES})
    ck('No negative costs, amounts, or operational counts',all(
        all(r[n]>=Z for n in NUMS if n not in ('difference_vs_static_peak_usd','difference_vs_static_peak_pct','additional_cost_vs_exact_usage_usd'))
        and all(r[n]>=0 for n in INTS) for r in rows))
    ck('78-day plan coverage source metadata',all(r['emergency_days']<=156 and r['capacity_idle_days']<=156 for r in rows))
    ck('Cost components reconcile within cent',all(close(
        r['simulation_total_usd'],sum((r[n] for n in (
        'fixed_commitment_cost_usd','planned_capacity_charge_usd',
        'emergency_charge_usd','resize_overhead_usd')),Z)) for r in rows))
    ck('Required residual and committed costs reconcile to exact Day3 usage',all(close(
        r['exact_usage_day3_reference_usd'],r['fixed_commitment_cost_usd']+r['required_on_demand_proxy_usd']) for r in rows))
    ck('Day4 fixed-peak differences match cost identities',all(close(
        r['difference_vs_static_peak_usd'],r['fixed_peak_comparator_usd']-r['simulation_total_usd']) for r in rows))
    ck('Day4 extra cost over exact usage matches source',all(close(
        r['additional_cost_vs_exact_usage_usd'],r['simulation_total_usd']-r['exact_usage_day3_reference_usd']) for r in rows))
    indexed={tuple(r[k] for k in KEY):r for r in rows}
    ck('Fixed peak comparator points to same-profile same-plan row',all(close(
        r['fixed_peak_comparator_usd'],indexed[(r['demand_profile'],r['purchasing_plan'],FIXED)]['simulation_total_usd']) for r in rows))
    ck('Oracle has no emergency provider-days',all(r['emergency_days']==0 for r in rows if r['scaling_policy']==ORACLE))
    ck('Recognized commitment is invariant to scaling policy in same plan and demand',all(len({indexed[(p,a,b)]['fixed_commitment_cost_usd'] for b in POLICIES})==1 for p in PROFILES for a in PLANS))
    ck('On-demand fixed-peak is positive in every demand scenario',all(indexed[(p,'all_on_demand',FIXED)]['simulation_total_usd']>0 for p in PROFILES))
    ck('Common all-on-demand exact-usage reference is stable across scaling policies',all(
        len({indexed[(p,'all_on_demand',b)]['exact_usage_day3_reference_usd'] for b in POLICIES})==1 for p in PROFILES))
    ck('Nonoracle provisioned-capacity costs not below same-plan exact-usage reference',all(r['simulation_total_usd']+TOL>=r['exact_usage_day3_reference_usd'] for r in rows if r['scaling_policy']!=ORACLE))
    return checks


def eligible(rows): return [r for r in rows if r['scaling_policy']!=ORACLE]


def best(rows,metric='simulation_total_usd'):
    if not rows:return None
    return min(rows,key=lambda r:(r[metric],r['emergency_days'],r['scale_changes'],r['purchasing_plan'],r['scaling_policy']))


def choose(rows):
    indexed={tuple(r[k] for k in KEY):r for r in rows}
    scored=[]
    for r in rows:
        p=r['demand_profile'];plan=r['purchasing_plan']
        fixed_plan=indexed[(p,plan,FIXED)]
        fixed_all=indexed[(p,'all_on_demand',FIXED)]
        exact_all=fixed_all['exact_usage_day3_reference_usd']
        c=r['simulation_total_usd']
        purchasing=fixed_all['simulation_total_usd']-fixed_plan['simulation_total_usd']
        scaling=fixed_plan['simulation_total_usd']-c
        total=fixed_all['simulation_total_usd']-c
        if not close(purchasing+scaling,total):raise AssertionError('Savings bridge mismatch')
        scored.append({
          **{k:r[k] for k in KEY},
          'aws_commitment_fraction':r['aws_commitment_fraction'],
          'azure_commitment_fraction':r['azure_commitment_fraction'],
          'benchmark_unattainable_oracle':r['scaling_policy']==ORACLE,
          'simulation_cost_78d_usd':m(c),
          'fixed_commitment_cost_78d_usd':m(r['fixed_commitment_cost_usd']),
          'on_demand_capacity_charge_78d_usd':m(r['planned_capacity_charge_usd']),
          'emergency_charge_78d_usd':m(r['emergency_charge_usd']),
          'resize_overhead_78d_usd':m(r['resize_overhead_usd']),
          'all_ondemand_fixed_peak_reference_78d_usd':m(fixed_all['simulation_total_usd']),
          'all_ondemand_exact_usage_reference_78d_usd':m(exact_all),
          'purchasing_effect_vs_fixed_peak_usd':m(purchasing),
          'scaling_effect_vs_same_plan_fixed_peak_usd':m(scaling),
          'combined_difference_vs_all_ondemand_fixed_peak_usd':m(total),
          'combined_difference_vs_all_ondemand_fixed_peak_pct':pct(total,fixed_all['simulation_total_usd']),
          'difference_vs_exact_usage_reference_usd':m(exact_all-c),
          'difference_vs_exact_usage_reference_pct':pct(exact_all-c,exact_all),
          'emergency_provider_days':r['emergency_days'],
          'capacity_idle_provider_days':r['capacity_idle_days'],
          'resizing_operations':r['scale_changes'],
          'operational_flag':'emergency_required' if r['emergency_days'] else 'no_emergency_in_replay',
        })
    result=[]
    for p in PROFILES:
        candidates=[r for r in eligible(rows) if r['demand_profile']==p]
        cheapest=best(candidates)
        zero=best([r for r in candidates if r['emergency_days']==0])
        min_em=min(r['emergency_days'] for r in candidates)
        least=best([r for r in candidates if r['emergency_days']==min_em])
        under2=best([r for r in candidates if r['emergency_days']<=2])
        baseline=indexed[(p,'all_on_demand',FIXED)]
        for kind,b in [('lowest_modeled_cost_nonoracle',cheapest),
                       ('lowest_cost_zero_emergency',zero),
                       ('lowest_cost_max_two_emergency',under2),
                       ('minimum_emergencies_then_cost',least)]:
            result.append({
              'demand_profile':p,'selection_rule':kind,
              'status':'feasible' if b else 'no_tested_policy_meets_constraint',
              'purchasing_plan':b['purchasing_plan'] if b else '',
              'scaling_policy':b['scaling_policy'] if b else '',
              'modeled_cost_78d_usd':m(b['simulation_total_usd']) if b else '',
              'emergency_provider_days':b['emergency_days'] if b else '',
              'resizing_operations':b['scale_changes'] if b else '',
              'difference_vs_all_ondemand_fixed_peak_usd':m(baseline['simulation_total_usd']-b['simulation_total_usd']) if b else '',
              'difference_vs_all_ondemand_exact_usage_usd':m(baseline['exact_usage_day3_reference_usd']-b['simulation_total_usd']) if b else '',
              'minimum_possible_emergency_provider_days':min_em,
            })
    risk=[]
    for p in PROFILES:
        subset=[r for r in eligible(rows) if r['demand_profile']==p]
        for price in PENALTIES:
            selection=min(subset,key=lambda r:(r['simulation_total_usd']+price*D(r['emergency_days']),r['emergency_days'],r['scale_changes'],r['purchasing_plan'],r['scaling_policy']))
            risk.append({'demand_profile':p,'extra_reliability_penalty_per_emergency_provider_day_usd':m(price),
                'purchasing_plan':selection['purchasing_plan'],'scaling_policy':selection['scaling_policy'],
                'modeled_cost_78d_usd':m(selection['simulation_total_usd']),
                'emergency_provider_days':selection['emergency_days'],
                'illustrative_risk_adjusted_score_usd':m(selection['simulation_total_usd']+price*D(selection['emergency_days'])),
                'risk_penalty_is_hypothetical':True})
    # Cost and emergency days Pareto frontier, per demand, with oracle excluded.
    pareto=[]
    for p in PROFILES:
        group=[r for r in eligible(rows) if r['demand_profile']==p]
        for r in group:
            dominated_by=[x for x in group if (x is not r and
                x['simulation_total_usd']<=r['simulation_total_usd'] and
                x['emergency_days']<=r['emergency_days'] and
                (x['simulation_total_usd']<r['simulation_total_usd'] or x['emergency_days']<r['emergency_days']))]
            if not dominated_by:
                pareto.append({'demand_profile':p,'purchasing_plan':r['purchasing_plan'],
                        'scaling_policy':r['scaling_policy'],'cost_78d_usd':m(r['simulation_total_usd']),
                        'emergency_provider_days':r['emergency_days'],'resizing_operations':r['scale_changes'],
                        'definition':'Not dominated on simulated cost and emergency provider-days; resize count not a dominance criterion'})
    # Robust min-max regret; every profile is given equal strategic importance (not likelihood).
    regrets=[]
    opt={p:best([r for r in eligible(rows) if r['demand_profile']==p])['simulation_total_usd'] for p in PROFILES}
    for plan in PLANS:
        for policy in POLICIES:
            if policy==ORACLE:continue
            group=[indexed[(p,plan,policy)] for p in PROFILES]
            rr=[r['simulation_total_usd']-opt[r['demand_profile']] for r in group]
            regrets.append({'purchasing_plan':plan,'scaling_policy':policy,
                'max_cost_regret_across_profiles_usd':m(max(rr)),
                'sum_cost_regret_across_profiles_usd':m(sum(rr,Z)),
                'max_emergency_provider_days':max(r['emergency_days'] for r in group),
                'total_emergency_provider_days_across_profiles':sum(r['emergency_days'] for r in group),
                'regret_method':'Scenario-wise gap to cheapest tested non-oracle policy; no scenario probabilities'})
    regrets.sort(key=lambda r:(as_decimal(r['max_cost_regret_across_profiles_usd']),r['max_emergency_provider_days']))
    # Report checks involving derived artifacts.
    dchecks=[]
    def add(n,x):
        dchecks.append({'name':n,'passed':bool(x)})
        if not x:raise AssertionError(n)
    add('72 scored scenarios',len(scored)==72)
    add('16 rule-based selection records',len(result)==len(PROFILES)*4)
    add('16 risk-penalty selection records',len(risk)==len(PROFILES)*len(PENALTIES))
    add('15 cross-profile procurement-scaling policies assessed',len(regrets)==len(PLANS)*(len(POLICIES)-1))
    add('0.8x 1.0x 1.2x all have zero-emergency feasible policy',all(any(x['demand_profile']==p and x['selection_rule']=='lowest_cost_zero_emergency' and x['status']=='feasible' for x in result) for p in PROFILES[:3]))
    add('Spike has NO zero-emergency nonoracle solution',not any(x['demand_profile']=='spike_sep14_18' and x['selection_rule']=='lowest_cost_zero_emergency' and x['status']=='feasible' for x in result))
    add('Oracle excluded from operational recommendations',all(ORACLE!=x['scaling_policy'] for x in result if x['status']=='feasible'))
    add('Oracle excluded from risk sensitivity',all(ORACLE!=x['scaling_policy'] for x in risk))
    add('Cost bridge consistent on scored scenarios',all(close(as_decimal(x['purchasing_effect_vs_fixed_peak_usd'])+as_decimal(x['scaling_effect_vs_same_plan_fixed_peak_usd']),as_decimal(x['combined_difference_vs_all_ondemand_fixed_peak_usd'])) for x in scored))
    add('Nonempty nondominated set for every demand profile',all(any(x['demand_profile']==p for x in pareto) for p in PROFILES))
    add('All reliability penalty selections use enumerated candidates',all((x['demand_profile'],x['purchasing_plan'],x['scaling_policy']) in indexed for x in risk))
    add('Every feasible recommendation maps to a source scenario at the recorded cost',all(
        (r['demand_profile'],r['purchasing_plan'],r['scaling_policy']) in indexed and
        close(as_decimal(r['modeled_cost_78d_usd']),indexed[(r['demand_profile'],r['purchasing_plan'],r['scaling_policy'])]['simulation_total_usd'])
        for r in result if r['status']=='feasible'))
    return scored,result,risk,pareto,regrets,dchecks


def write_csv(path,rows):
    if not rows:raise ValueError(f'No rows for {path}')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf-8') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    base=Path(__file__).resolve().parents[1]
    ap.add_argument('--input',type=Path,default=base/'data/taeyun/week3/day4_scaling_policy_results.csv')
    ap.add_argument('--output-dir',type=Path,default=base/'outputs/taeyun/week3')
    args=ap.parse_args(argv)
    rows=read_input(args.input)
    original_checks=validate(rows)
    score,selection,risk,frontier,regrets,derived=choose(rows)
    output=args.output_dir;output.mkdir(parents=True,exist_ok=True)
    output_files={
      'day5_scenario_scorecard.csv':score,
      'day5_policy_recommendations.csv':selection,
      'day5_operational_penalty_sensitivity.csv':risk,
      'day5_cost_reliability_frontier.csv':frontier,
      'day5_cross_demand_robustness.csv':regrets,
    }
    for name,rowsout in output_files.items():write_csv(output/name,rowsout)
    checks=original_checks+derived
    meta={'project':'FinOps Week 3 Day 5 – Cost Savings and Optimization',
      'source':'FinOps Week 3 Day 4 scaling_policy_results (synthetic 78-day evaluation, not invoiced actuals)',
      'source_file':str(args.input.relative_to(base)) if args.input.is_relative_to(base) else str(args.input),'source_sha256':hashlib.sha256(args.input.read_bytes()).hexdigest(),
      'evaluation':'2026-07-15 to 2026-09-30 (78 days); calibration 2026-07-01 to 2026-07-14 (14 days)',
      'scenario_count':len(score),'operational_scenario_count':len(eligible(read_input(args.input))),
      'tests_passed':sum(r['passed'] for r in checks),'tests_total':len(checks),'checks':checks,
      'hypotheses':['fictitious AWS/Azure list-price-equivalent capacity',
        'fixed commitments hypothetically selectable; not cancellable in reality',
        'emergency capacity always available at Day4 assumed 25% premium',
        'Day4 assumed 2% rescaling overhead, not provider terms',
        'Reliability penalty is incremental sensitivity only, not cash spend'],
      'caveats':['Dollar differences are modeled and are NOT realized/cloud invoice savings',
        'Do not combine with whole-cloud billed-cost forecasts without common scope/cost basis',
        'Perfect-daily oracle is hindsight benchmark, excluded from recommendations',
        'For spike profile no tested implementable scaler avoids emergency-capacity use',
        'Policy regret is computed over four separate scenarios, not time-weighted actual probabilities']}
    (output/'day5_validation_results.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
    print('Day 5',len(score),'scenarios',len(checks),'checks PASS; outputs in',output)
    for s in selection:
        if s['selection_rule'] in ('lowest_modeled_cost_nonoracle','lowest_cost_zero_emergency'):
            print(s['demand_profile'],s['selection_rule'],s['status'],s['purchasing_plan'],s['scaling_policy'],s['modeled_cost_78d_usd'],s['emergency_provider_days'])
    return meta

if __name__=='__main__':main()
