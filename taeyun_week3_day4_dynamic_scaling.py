#!/usr/bin/env python3
"""Week 3 Day 4: transparent, hypothetical dynamic scaling analysis.

Input is the executed Week 3 Day 3 daily scenario file (92 historical days).
Only the *uncovered on-demand* part of eligible AWS/Azure workloads is
scaled; commitment cash and amortized fixed costs remain unchanged.

The capacity unit is a daily USD *list-price-equivalent* proxy, NOT a vCPU,
VM count, committed-use entitlement, measured peak bandwidth, or actual rate.
The model assumes provisioned on-demand capacity is billable even when idle.

Quick start from ZIP/repository root:
  python scripts/taeyun_week3_day4_dynamic_scaling.py

No third-party packages required; no production API calls or credentials.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

D = Decimal
Z = D('0')
ONE = D('1')
CENT = D('0.01')
FOUR = D('0.0001')
CALIBRATION_DAYS = 14
TOTAL_DAYS = 92
EVAL_DAYS = TOTAL_DAYS - CALIBRATION_DAYS
PROVIDERS = ('AWS', 'Microsoft')
DEMAND_PROFILES = ('0.80', '1.00', '1.20', 'spike_sep14_18')
PURCHASING_PLANS = {
    'all_on_demand': {'AWS': '0', 'Microsoft': '0'},
    'reference_size': {'AWS': '1.00', 'Microsoft': '1.00'},
    'mixed_aws75_azure100': {'AWS': '0.75', 'Microsoft': '1.00'},
}
POLICIES = ('fixed_peak_calibration', 'fixed_p90_calibration',
            'lag1_buffer_10pct', 'rolling7_max_buffer_10pct',
            'ramp_limited_lag1', 'perfect_daily_oracle')
# SCENARIO ASSUMPTIONS, not observed cloud prices
EMERGENCY_PREMIUM = D('1.25')
RESIZE_OVERHEAD_RATE = D('0.02')
SAFETY_BUFFER = D('1.10')
RAMP_FRACTION_OF_CALIBRATION_PEAK = D('0.25')
SPIKE_FACTOR = D('1.60')
REQUIRED_COLUMNS = {'provider','demand_multiplier','commitment_fraction','date',
    'eligible_on_demand_proxy_usd','committed_capacity_proxy_usd',
    'covered_demand_proxy_usd','overflow_on_demand_usd',
    'fixed_commitment_amortized_usd','scenario_total_cost_usd'}


def dec(value):
    try:
        x = D(str(value))
    except (InvalidOperation, ValueError) as ex:
        raise ValueError(f'Bad decimal {value!r}') from ex
    if not x.is_finite():
        raise ValueError(f'Non-finite decimal {value!r}')
    return x


def money(value):
    return str(dec(value).quantize(CENT, rounding=ROUND_HALF_UP))


def detail_num(value):
    return str(dec(value).quantize(FOUR, rounding=ROUND_HALF_UP))


def percentage(numerator, denominator):
    return money(D('100') * numerator / denominator) if denominator else ''


def write_csv(path, rows):
    if not rows:
        raise ValueError(f'No rows for {path}')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader();w.writerows(rows)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_day3(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        reader=csv.DictReader(f)
        cols=reader.fieldnames or []
        if set(cols) < REQUIRED_COLUMNS:
            raise ValueError('Missing Day3 columns: '+str(sorted(REQUIRED_COLUMNS-set(cols))))
        if len(set(cols)) != len(cols):
            raise ValueError('Duplicate Day3 columns')
        rows=list(reader)
    if len(rows) != 5520:
        raise ValueError(f'Expected Day3 5520 daily provider-policy rows, got {len(rows)}')
    gr=defaultdict(list)
    for r in rows:
        p=r['provider'];m=r['demand_multiplier'];c=r['commitment_fraction']
        if p not in PROVIDERS:
            raise ValueError('Unknown provider '+p)
        try: d=date.fromisoformat(r['date'])
        except ValueError as ex: raise ValueError(f'Invalid date {r["date"]}') from ex
        rec={'date':d,'demand':dec(r['eligible_on_demand_proxy_usd']),
          'capacity':dec(r['committed_capacity_proxy_usd']),
          'covered':dec(r['covered_demand_proxy_usd']),
          'overflow':dec(r['overflow_on_demand_usd']),
          'fixed':dec(r['fixed_commitment_amortized_usd']),
          'day3_cost':dec(r['scenario_total_cost_usd'])}
        if any(rec[k] < Z for k in ('demand','capacity','covered','overflow','fixed','day3_cost')):
            raise ValueError('Negative primary cost/capacity in Day3')
        if abs(rec['demand']-rec['covered']-rec['overflow']) > FOUR:
            raise ValueError(f'Bad Day3 covered/overflow identity: {r}')
        if abs(rec['day3_cost']-rec['fixed']-rec['overflow']) > FOUR:
            raise ValueError('Bad Day3 cost identity')
        gr[(p,m,c)].append(rec)
    for k,records in gr.items():
        records.sort(key=lambda t:t['date'])
        if len(records) != TOTAL_DAYS or len({r['date'] for r in records}) != TOTAL_DAYS:
            raise ValueError(f'Invalid {k} day coverage')
        if records[0]['date']!=date(2026,7,1) or records[-1]['date']!=date(2026,9,30):
            raise ValueError(f'Invalid {k} range')
    return gr


def get_profile_series(grouped, provider, fraction, profile):
    """Use Day3 scenario inputs; synthetic spike is a NEW explicitly modeled shock."""
    key=(provider, ('1.00' if profile=='spike_sep14_18' else profile), fraction)
    if key not in grouped: raise ValueError(f'Missing Day3 scenario {key}')
    ans=[]
    for src in grouped[key]:
        d=src['demand']
        if profile=='spike_sep14_18' and date(2026,9,14)<=src['date']<=date(2026,9,18):
            d=d*SPIKE_FACTOR
        # Keep Day3 purchase commitments unchanged; resize only excess on-demand.
        residual=max(Z,d-src['capacity'])
        if profile!='spike_sep14_18' and abs(residual-src['overflow'])>FOUR:
            raise AssertionError('Day3 overflow mismatch')
        ans.append({'date':src['date'],'demand':d,'committed_capacity':src['capacity'],
                    'fixed':src['fixed'],'residual':residual})
    return ans


def nearest_rank(values, percentile):
    vals=sorted(values)
    n=len(vals)
    from math import ceil
    return vals[max(0, min(n-1, ceil(float(percentile)*n)-1))]


def provision(policy, residuals, index, cal_peak, cal_p90, previous_plan):
    """All non-oracle decisions use ONLY calibration and prior observed days."""
    assert index>=CALIBRATION_DAYS
    if policy=='fixed_peak_calibration':
        return cal_peak
    if policy=='fixed_p90_calibration':
        return cal_p90
    if policy=='perfect_daily_oracle':
        return residuals[index]  # hindsight, IMPOSSIBLE live benchmark
    if policy=='lag1_buffer_10pct':
        return residuals[index-1]*SAFETY_BUFFER
    if policy=='rolling7_max_buffer_10pct':
        return max(residuals[index-7:index])*SAFETY_BUFFER
    if policy=='ramp_limited_lag1':
        target=residuals[index-1]*SAFETY_BUFFER
        # A declared, arbitrary provisioning slew-rate limit; no SKU timings.
        step=cal_peak*RAMP_FRACTION_OF_CALIBRATION_PEAK
        return max(Z, min(previous_plan+step, max(previous_plan-step,target)))
    raise ValueError(f'Unknown policy {policy}')


def simulate_provider(series, policy):
    if len(series)!=TOTAL_DAYS:raise ValueError('Need 92 days')
    residuals=[r['residual'] for r in series]
    cal_peak=max(residuals[:CALIBRATION_DAYS])
    cal_p90=nearest_rank(residuals[:CALIBRATION_DAYS], D('.90'))
    daily=[]
    prev=cal_p90   # prior-window state for ramp-limited policy
    for i in range(CALIBRATION_DAYS,TOTAL_DAYS):
        r=series[i]
        planned=provision(policy,residuals,i,cal_peak,cal_p90,prev)
        if planned<Z: raise AssertionError('Negative planned capacity')
        required=r['residual']
        emergency=max(Z,required-planned)
        idle=max(Z,planned-required)
        # Emergency capacity is assumed ALWAYS available at a premium: not a real SLA.
        planned_cost=planned
        emergency_cost=emergency*EMERGENCY_PREMIUM
        # First evaluation day has no switching penalty from warm-start state.
        resize_fee=(abs(planned-prev)*RESIZE_OVERHEAD_RATE) if i>CALIBRATION_DAYS else Z
        total=r['fixed']+planned_cost+emergency_cost+resize_fee
        direct_usage_cost=r['fixed']+required   # Day3 pay-for-exact-on-demand baseline
        daily.append({'date':r['date'].isoformat(),
          'eligible_demand_proxy_usd':r['demand'],
          'committed_capacity_proxy_usd':r['committed_capacity'],
          'fixed_commitment_cost_usd':r['fixed'],
          'required_on_demand_proxy_usd':required,
          'planned_on_demand_capacity_proxy_usd':planned,
          'emergency_on_demand_proxy_usd':emergency,
          'idle_planned_capacity_proxy_usd':idle,
          'planned_capacity_charge_usd':planned_cost,
          'emergency_charge_usd':emergency_cost,
          'resize_overhead_usd':resize_fee,
          'simulation_total_usd':total,
          'exact_usage_day3_reference_usd':direct_usage_cost})
        prev=planned
    metrics={}
    for key in ('eligible_demand_proxy_usd','fixed_commitment_cost_usd',
                'required_on_demand_proxy_usd','planned_on_demand_capacity_proxy_usd',
                'emergency_on_demand_proxy_usd','idle_planned_capacity_proxy_usd',
                'planned_capacity_charge_usd','emergency_charge_usd',
                'resize_overhead_usd','simulation_total_usd','exact_usage_day3_reference_usd'):
        metrics[key]=sum((x[key] for x in daily),Z)
    metrics['emergency_days']=sum(1 for x in daily if x['emergency_on_demand_proxy_usd']>Z)
    metrics['capacity_idle_days']=sum(1 for x in daily if x['idle_planned_capacity_proxy_usd']>Z)
    metrics['scale_changes']=sum(1 for i in range(1,len(daily)) if daily[i]['planned_on_demand_capacity_proxy_usd']!=daily[i-1]['planned_on_demand_capacity_proxy_usd'])
    metrics['calibration_peak_proxy_usd']=cal_peak
    metrics['calibration_p90_proxy_usd']=cal_p90
    metrics['evaluation_days']=len(daily)
    return metrics,daily


def build(input_csv, day3_matrix_csv, outdir):
    input_csv=Path(input_csv);outdir=Path(outdir)
    groups=read_day3(input_csv)
    with Path(day3_matrix_csv).open(encoding='utf-8-sig',newline='') as f:
        matrix={(r['demand_multiplier'],r['aws_commitment_fraction'],r['azure_commitment_fraction']):r for r in csv.DictReader(f)}
    if len(matrix)!=180:raise ValueError('Day3 combined matrix incomplete')
    checks=[]
    def ck(name,ok,details=''):
        checks.append({'name':name,'passed':bool(ok),'details':str(details)})
        if not ok: raise AssertionError(f'{name} failed: {details}')
    ck('original Day3 provider/day/policy count',sum(map(len,groups.values()))==5520)
    ck('Day3 180 combined policy outcomes',len(matrix)==180)
    # End-to-end Day3 Q3 reconciliation before simulating different operational rules.
    for plan,fracs in PURCHASING_PLANS.items():
        for profile in DEMAND_PROFILES[:3]:
            a=get_profile_series(groups,'AWS',fracs['AWS'],profile)
            z=get_profile_series(groups,'Microsoft',fracs['Microsoft'],profile)
            modeled=sum((r['fixed']+r['residual'] for r in a+z),Z)
            reference=dec(matrix[(profile,fracs['AWS'],fracs['Microsoft'])]['scenario_total_usd'])
            ck(f'Day3 92-day original match {plan} {profile}',abs(modeled-reference)<=CENT,(modeled,reference))
    provider_rows=[];combined_rows=[];daily_rows=[]
    for profile in DEMAND_PROFILES:
        for plan,fracs in PURCHASING_PLANS.items():
            paired_by_policy={}
            for provider in PROVIDERS:
                series=get_profile_series(groups,provider,fracs[provider],profile)
                for policy in POLICIES:
                    metrics,daily=simulate_provider(series,policy)
                    paired_by_policy[(provider,policy)]=metrics
                    rec={'demand_profile':profile,'purchasing_plan':plan,'provider':provider,
                         'commitment_fraction':fracs[provider],'scaling_policy':policy}
                    for key,v in metrics.items():
                        rec[key]=money(v) if isinstance(v,D) else v
                    provider_rows.append(rec)
                    for day in daily:
                        daily_rows.append({'demand_profile':profile,'purchasing_plan':plan,
                                           'provider':provider,'scaling_policy':policy,
                                           **{k:(detail_num(v) if isinstance(v,D) else v)
                                              for k,v in day.items()}})
            for policy in POLICIES:
                a=paired_by_policy[('AWS',policy)];z=paired_by_policy[('Microsoft',policy)]
                rec={'demand_profile':profile,'purchasing_plan':plan,'scaling_policy':policy,
                     'aws_commitment_fraction':fracs['AWS'],
                     'azure_commitment_fraction':fracs['Microsoft']}
                for key in ('eligible_demand_proxy_usd','fixed_commitment_cost_usd',
                            'required_on_demand_proxy_usd','planned_on_demand_capacity_proxy_usd',
                            'emergency_on_demand_proxy_usd','idle_planned_capacity_proxy_usd',
                            'planned_capacity_charge_usd','emergency_charge_usd',
                            'resize_overhead_usd','simulation_total_usd','exact_usage_day3_reference_usd'):
                    rec[key]=money(a[key]+z[key])
                for key in ('emergency_days','capacity_idle_days','scale_changes'):
                    rec[key]=a[key]+z[key] # provider-days; 2*78 possible
                combined_rows.append(rec)
    # Add savings vs fixed_peak_calibration, within identical profile & procurement.
    baseline={(r['demand_profile'],r['purchasing_plan']):dec(r['simulation_total_usd'])
              for r in combined_rows if r['scaling_policy']=='fixed_peak_calibration'}
    for r in combined_rows:
        cost=dec(r['simulation_total_usd'])
        static=baseline[(r['demand_profile'],r['purchasing_plan'])]
        exact=dec(r['exact_usage_day3_reference_usd'])
        r['fixed_peak_comparator_usd']=money(static)
        r['difference_vs_static_peak_usd']=money(static-cost)
        r['difference_vs_static_peak_pct']=percentage(static-cost,static)
        r['additional_cost_vs_exact_usage_usd']=money(cost-exact)
    ck('72 combined comparisons',len(combined_rows)==len(DEMAND_PROFILES)*len(PURCHASING_PLANS)*len(POLICIES),len(combined_rows))
    ck('144 provider comparisons',len(provider_rows)==2*len(combined_rows),len(provider_rows))
    ck('11232 provider-day evaluations',len(daily_rows)==len(provider_rows)*EVAL_DAYS,len(daily_rows))
    ck('each combined scenario has 78 evaluation days per provider',all(int(r['evaluation_days'])==78 for r in provider_rows))
    ck('simulated cost never below perfect per-usage Day3 proxy',all(
        dec(r['simulation_total_usd'])+CENT>=dec(r['exact_usage_day3_reference_usd']) for r in combined_rows))
    ck('oracle benchmark has no emergency usage',all(
        dec(r['emergency_on_demand_proxy_usd'])==Z for r in combined_rows if r['scaling_policy']=='perfect_daily_oracle'))
    ck('fixed peak has zero resizing operations',all(int(r['scale_changes'])==0 for r in provider_rows if r['scaling_policy']=='fixed_peak_calibration'))
    ck('all-on-demand 1x direct-usage Q3 comparison cost remains grounded',all(
        dec(r['exact_usage_day3_reference_usd'])>Z for r in combined_rows))
    ck('policy cost identities for every provider-day',all(
        abs(dec(r['simulation_total_usd'])-dec(r['fixed_commitment_cost_usd'])
            -dec(r['planned_capacity_charge_usd'])-dec(r['emergency_charge_usd'])
            -dec(r['resize_overhead_usd']))<=FOUR*2 for r in daily_rows))
    ck('no unserved demand, emergency covers every shortfall',all(
        dec(r['emergency_on_demand_proxy_usd'])+dec(r['planned_on_demand_capacity_proxy_usd'])+FOUR>=
        dec(r['required_on_demand_proxy_usd']) for r in daily_rows))
    ck('three purchasing plans x four demand profiles x six scaler rules',set(r['scaling_policy'] for r in combined_rows)==set(POLICIES))
    ck('all difference-vs-static calculations reconcile',all(
        abs(dec(r['difference_vs_static_peak_usd'])-
            (dec(r['fixed_peak_comparator_usd'])-dec(r['simulation_total_usd']))) <=CENT
        for r in combined_rows))
    outdir.mkdir(parents=True,exist_ok=True)
    write_csv(outdir/'day4_scaling_policy_results.csv',combined_rows)
    write_csv(outdir/'day4_provider_policy_results.csv',provider_rows)
    write_csv(outdir/'day4_daily_scaling_detail.csv',daily_rows)
    selection=[r for r in combined_rows if r['demand_profile'] in ('1.00','spike_sep14_18')]
    write_csv(outdir/'day4_baseline_and_spike_comparison.csv',selection)
    winners=[]
    for profile in DEMAND_PROFILES:
        for plan in PURCHASING_PLANS:
            rs=[r for r in combined_rows if r['demand_profile']==profile and r['purchasing_plan']==plan
                and r['scaling_policy'] != 'perfect_daily_oracle']
            best=min(rs,key=lambda r:dec(r['simulation_total_usd']))
            winners.append({'demand_profile':profile,'purchasing_plan':plan,
                            'cheapest_tested_nonoracle_scaler':best['scaling_policy'],
                            'simulation_total_usd':best['simulation_total_usd'],
                            'difference_vs_static_peak_usd':best['difference_vs_static_peak_usd'],
                            'emergency_provider_days':best['emergency_days']})
    write_csv(outdir/'day4_lowest_cost_tested_scalers.csv',winners)
    assumptions=[
      {'parameter':'original_period','value':'2026-07-01 through 2026-09-30','type':'SOURCE','explanation':'Synthetic Day 3 Q3 historical demand replay, not live metering'},
      {'parameter':'calibration_window','value':'2026-07-01 through 2026-07-14 (14 days)','type':'MODEL_DESIGN','explanation':'Only calibration data may set fixed-peak/p90 baseline; excluded from scored spend'},
      {'parameter':'evaluation_window','value':'2026-07-15 through 2026-09-30 (78 days)','type':'MODEL_DESIGN','explanation':'Out-of-calibration comparison for all policies; no training-window cost included'},
      {'parameter':'demand_profiles','value':','.join(DEMAND_PROFILES),'type':'SCENARIO','explanation':'0.8x 1.0x 1.2x, or 1.6x only Sep 14–18'},
      {'parameter':'commitment_plans','value':str(PURCHASING_PLANS),'type':'SCENARIO','explanation':'AWS/Azure fixed commitment fractions; current commitments cannot actually be resized'},
      {'parameter':'capacity_unit','value':'USD/day synthetic on-demand-equivalent ListCost proxy','type':'MAJOR_LIMITATION','explanation':'Not vCPU, RAM, instances, real provisioning, SKU, or measurable resource requirement'},
      {'parameter':'provisioned_capacity_pricing','value':'1.00 USD per unit of list-price-equivalent capacity','type':'HYPOTHETICAL','explanation':'Assumes capacity is billed even when idle; not serverless/per-usage billing'},
      {'parameter':'emergency_fallback','value':str(EMERGENCY_PREMIUM)+'x ListCost proxy','type':'HYPOTHETICAL','explanation':'Emergency capacity always available; availability/SLA unverified'},
      {'parameter':'resize_overhead','value':str(RESIZE_OVERHEAD_RATE)+' × absolute provision change','type':'HYPOTHETICAL','explanation':'Fictional provider switching/friction cost'},
      {'parameter':'lag1_buffer','value':str(SAFETY_BUFFER),'type':'HYPOTHETICAL','explanation':'Next-day capacity = previous-day demand residual plus 10% buffer'},
      {'parameter':'rolling7','value':'last 7 days max × '+str(SAFETY_BUFFER),'type':'HYPOTHETICAL','explanation':'Only prior observed demand is used; buffers uncertain spikes'},
      {'parameter':'ramp_rate','value':str(RAMP_FRACTION_OF_CALIBRATION_PEAK)+' of calibration peak per day','type':'HYPOTHETICAL','explanation':'Caps capacity changes; can require costly emergency service'},
      {'parameter':'perfect_daily_oracle','value':'same-day exact residual','type':'UNATTAINABLE_BENCHMARK','explanation':'Perfect future information; switching friction still charged'},
      {'parameter':'fixed_peak_baseline','value':'max first 14 days residual','type':'COMPARATOR','explanation':'Provisioned on-demand compute capacity kept running at constant level'},
      {'parameter':'other_spend','value':'excluded','type':'LIMITATION','explanation':'Google Cloud, tax, credits, and workloads outside Day 3 eligible cohorts are not modeled'},
      {'parameter':'Gitika_forecast','value':'not substituted','type':'INTEGRATION','explanation':'Whole-cloud daily BilledCost forecasts cannot be used directly as covered ListCost workload units'},
    ]
    write_csv(outdir/'day4_scaling_assumptions_register.csv',assumptions)
    summary={'task':'Week 3 Day 4 – Dynamic Scaling Simulations',
      'source':'Reused Day 3 provider-day demand/commitment scenario CSV',
      'source_sha256':sha256(input_csv),'day3_matrix_sha256':sha256(day3_matrix_csv),
      'calibration_days':14,'evaluation_days':78,
      'providers':list(PROVIDERS),'demand_profiles':list(DEMAND_PROFILES),
      'purchasing_plans':PURCHASING_PLANS,'scaling_policies':list(POLICIES),
      'totals':{'combined_scenarios':len(combined_rows),'provider_scenarios':len(provider_rows),
                'provider_day_rows':len(daily_rows),'checks_passed':len(checks)},
      'checks':checks,'winner_by_demand_and_plan':winners,
      'warnings':['All billing data and original provider prices are 100% synthetic.',
        'Capacity is a list-rate spend proxy rather than actual vCPU, RAM or commitment entitlement.',
        'Evaluated results cover 78 days after 14 days of calibration, not the full 92-day Day 3 quarter.',
        'Savings vs static_peak are hypothetical idle-capacity avoidance, NOT incremental reductions in existing invoiced spending.',
        'Pay-for-exact-usage Day 3 reference is lower than every provisioning policy by construction.',
        'Emergency capacity assumes 100% availability; cannot certify availability or performance.',
        'No real contract resizing or supplier-specific price commitments validated.',
        'Gitika MySQL/dbt and forecasts have not been executed or integrated.']}
    (outdir/'day4_scaling_validation.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    return summary,combined_rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--day3-daily',default='data/taeyun/week3/day3_daily_scenario_detail.csv')
    p.add_argument('--day3-matrix',default='data/taeyun/week3/day3_combined_scenario_matrix.csv')
    p.add_argument('--output',default='outputs/taeyun/week3')
    opts=p.parse_args()
    summary,rows=build(opts.day3_daily,opts.day3_matrix,opts.output)
    print(f"Week 3 Day 4: {summary['totals']['checks_passed']} internal validations passed")
    print(f"Combined cases: {summary['totals']['combined_scenarios']}; "
          f"provider cases: {summary['totals']['provider_scenarios']}; "
          f"provider-day rows: {summary['totals']['provider_day_rows']}")
    for row in rows:
        if row['demand_profile']=='1.00' and row['purchasing_plan']=='all_on_demand':
            print(row['scaling_policy'],row['simulation_total_usd'],row['difference_vs_static_peak_usd'])


if __name__=='__main__':main()
