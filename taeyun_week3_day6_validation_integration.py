#!/usr/bin/env python3
"""Week 3 Day 6: reproducible what-if sensitivity + forecast-growth stress bridge.

Uses the actual Day 3 provider/day scenarios, reconciles Day 4 and Day 5
published results, then replays Day 4's model under altered assumptions.
Gitika's whole-cloud usage-only BilledCost forecast is used as a GROWTH INDEX,
never as a directly additive simulated dollar amount.

Requires only Python 3.9+ standard library and the bundled Day 4 engine.
Run from any directory:
    python scripts/taeyun_week3_day6_validation_integration.py
    python -m unittest discover -s tests -p test_week3_day6*.py -v
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date
from decimal import Decimal as D, ROUND_HALF_UP, InvalidOperation
from pathlib import Path

import taeyun_week3_day4_dynamic_scaling as day4

Z=D('0'); CENT=D('0.01'); TOL=D('0.03')
BASE_PREMIUM=D('1.25'); BASE_BUFFER=D('1.10'); BASE_RESIZE=D('0.02')
PREMIUMS=(D('1.00'),D('1.25'),D('1.50'))
BUFFERS=(D('1.00'),D('1.10'),D('1.20'))
RESIZES=(D('0.00'),D('0.02'),D('0.05'))
FORECAST_BANDS=('lower_estimate','projected_spending','upper_estimate')
NONORACLE=tuple(p for p in day4.POLICIES if p!='perfect_daily_oracle')
EXPECTED_USAGE_BILLED=D('163606.49')
EXPECTED_USAGE_EFFECTIVE=D('197534.13')
EXPECTED_TOTAL_BILLED=D('332678.83')
EXPECTED_TOTAL_EFFECTIVE=D('213887.47')
FORECAST_SOURCE_GITHUB_BLOB='7268d334b0b154bf470482eb3f5af5387f8b0cbb'
FORECAST_REPO='gitikagrover14/Real-Time-Multi-Cloud-FinOps-Infrastructure-Unit-Economics-Engine'


def dec(v):
    try: x=D(str(v))
    except (ValueError,InvalidOperation) as ex: raise ValueError(f'Invalid number {v!r}') from ex
    if not x.is_finite(): raise ValueError(f'Non-finite number {v!r}')
    return x


def cents(x): return str(dec(x).quantize(CENT,rounding=ROUND_HALF_UP))
def ratio(x): return str(dec(x).quantize(D('.000001'),rounding=ROUND_HALF_UP))
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_csv(path):
    with Path(path).open('r',encoding='utf-8-sig',newline='') as fh:
        rd=csv.DictReader(fh)
        cols=rd.fieldnames or []
        if len(set(cols))!=len(cols): raise ValueError(f'Duplicate columns in {path}')
        return list(rd)


def write_csv(path,rows):
    if not rows: raise ValueError(f'Empty CSV {path}')
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',encoding='utf-8',newline='') as fh:
        w=csv.DictWriter(fh,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def check_source_finances(path):
    rows=read_csv(path)
    n=len(rows)
    all_b=sum((dec(r['BilledCost']) for r in rows),Z)
    all_e=sum((dec(r['EffectiveCost']) for r in rows),Z)
    usage_b=sum((dec(r['BilledCost']) for r in rows if r['ChargeCategory']=='Usage'),Z)
    usage_e=sum((dec(r['EffectiveCost']) for r in rows if r['ChargeCategory']=='Usage'),Z)
    return {'records':n,'billed':all_b,'effective':all_e,'usage_billed':usage_b,'usage_effective':usage_e,
            'usage_records':sum(r['ChargeCategory']=='Usage' for r in rows)}


def get_baseline(grouped,profile,plan,provider):
    return day4.get_profile_series(grouped,provider,day4.PURCHASING_PLANS[plan][provider],profile)


def simulate(series,policy,buffer=BASE_BUFFER,premium=BASE_PREMIUM,resize=BASE_RESIZE):
    """Use Day 4's exact equation and policy definitions with local assumption overrides."""
    old=(day4.SAFETY_BUFFER,day4.EMERGENCY_PREMIUM,day4.RESIZE_OVERHEAD_RATE)
    try:
        day4.SAFETY_BUFFER=buffer
        day4.EMERGENCY_PREMIUM=premium
        day4.RESIZE_OVERHEAD_RATE=resize
        result,_=day4.simulate_provider(series,policy)
        return result
    finally:
        day4.SAFETY_BUFFER,day4.EMERGENCY_PREMIUM,day4.RESIZE_OVERHEAD_RATE=old


def combined(grouped,profile,plan,policy,buffer=BASE_BUFFER,premium=BASE_PREMIUM,resize=BASE_RESIZE,forecast_index=None):
    results=[]
    for prov in day4.PROVIDERS:
        series=get_baseline(grouped,profile,plan,prov)
        if forecast_index is not None:
            # Q3 pattern transfer: preserve committed fixed charge and size, vary ONLY demand.
            # Future dates are not modeled; output is a normalized 78-day Q3-pattern replay.
            updated=[]
            for s in series:
                demand=s['demand']*forecast_index
                updated.append({**s,'demand':demand,'residual':max(Z,demand-s['committed_capacity'])})
            series=updated
        results.append(simulate(series,policy,buffer,premium,resize))
    num_keys=('simulation_total_usd','fixed_commitment_cost_usd','planned_capacity_charge_usd',
              'emergency_charge_usd','resize_overhead_usd','required_on_demand_proxy_usd',
              'exact_usage_day3_reference_usd','emergency_on_demand_proxy_usd','idle_planned_capacity_proxy_usd')
    aggregate={k:sum((r[k] for r in results),Z) for k in num_keys}
    for k in ('emergency_days','scale_changes','capacity_idle_days'):
        aggregate[k]=sum(r[k] for r in results)
    return aggregate


def source_regression(grouped,day4_rows,day5_rows):
    d4_index={(r['demand_profile'],r['purchasing_plan'],r['scaling_policy']):r for r in day4_rows}
    d5_index={(r['demand_profile'],r['purchasing_plan'],r['scaling_policy']):r for r in day5_rows}
    expected={(p,plan,policy) for p in day4.DEMAND_PROFILES for plan in day4.PURCHASING_PLANS for policy in day4.POLICIES}
    if set(d4_index)!=expected or set(d5_index)!=expected:
        raise AssertionError('Day 4 / Day 5 scenario keys missing or duplicated')
    audit=[]
    for p,plan,policy in sorted(expected):
        sim=combined(grouped,p,plan,policy)
        r4=d4_index[(p,plan,policy)]
        r5=d5_index[(p,plan,policy)]
        actual=sim['simulation_total_usd']
        old4=dec(r4['simulation_total_usd'])
        old5=dec(r5['simulation_cost_78d_usd'])
        if abs(actual-old4)>TOL or abs(actual-old5)>TOL:
            raise AssertionError(f'Day4/5 regression mismatch: {p}/{plan}/{policy} new={actual} day4={old4} day5={old5}')
        for k in ('emergency_days','scale_changes'):
            if sim[k]!=int(r4[k]):raise AssertionError(f'Metric regression {k}: {p}/{plan}/{policy}')
        if abs(actual-(sim['fixed_commitment_cost_usd']+sim['planned_capacity_charge_usd']+
                       sim['emergency_charge_usd']+sim['resize_overhead_usd']))>D('.00001'):
            raise AssertionError('Model cost components do not reconcile')
        audit.append({'demand_profile':p,'purchasing_plan':plan,'scaling_policy':policy,
                      'day6_replayed_usd':cents(actual),'day4_published_usd':cents(old4),
                      'day5_published_usd':cents(old5),'absolute_day4_difference_usd':cents(abs(actual-old4)),
                      'emergency_provider_days':sim['emergency_days'],
                      'result':'PASS'})
    return audit


def read_forecast_quarters(path):
    r=read_csv(path)
    expected=('2026Q4','2027Q1','2027Q2')
    if len(r)!=3 or {x.get('quarter') for x in r}!=set(expected):raise ValueError('Forecast quarter input is missing/duplicated')
    q={x['quarter']:x for x in r}
    days={'2026Q4':92,'2027Q1':90,'2027Q2':91}
    base=dec(q['2026Q4']['projected_spending'])/D(days['2026Q4'])
    if base<=0:raise ValueError('Nonpositive Q4 baseline')
    series=[]
    for name in expected:
        vals={k:dec(q[name][k]) for k in FORECAST_BANDS}
        if not (Z<=vals['lower_estimate']<=vals['projected_spending']<=vals['upper_estimate']):
            raise ValueError('Forecast interval out of order')
        for band in FORECAST_BANDS:
            daily=vals[band]/D(days[name])
            series.append({'quarter':name,'forecast_band':{'lower_estimate':'lower','projected_spending':'central','upper_estimate':'upper'}[band],
                           'quarter_days':days[name],'whole_cloud_usage_billed_forecast_usd':cents(vals[band]),
                           'whole_cloud_usage_billed_per_day_usd':cents(daily),
                           'relative_demand_stress_index':ratio(daily/base),
                           'method':'quarter-average forecast normalized to Q4 central daily average; transferred to AWS/Azure eligible list-cost demand as an ASSUMPTION'})
    return series


def sensitivity(grouped):
    out=[]
    for p in day4.DEMAND_PROFILES:
        for buffer in BUFFERS:
            for premium in PREMIUMS:
                for resize in RESIZES:
                    for plan in day4.PURCHASING_PLANS:
                        for policy in NONORACLE:
                            r=combined(grouped,p,plan,policy,buffer,premium,resize)
                            out.append({'demand_profile':p,'purchasing_plan':plan,'scaling_policy':policy,
                              'buffer_multiplier':ratio(buffer),'emergency_price_multiplier':ratio(premium),
                              'resize_overhead_fraction':ratio(resize),'modeled_total_78d_usd':cents(r['simulation_total_usd']),
                              'fixed_commitment_cost_usd':cents(r['fixed_commitment_cost_usd']),
                              'planned_capacity_charge_usd':cents(r['planned_capacity_charge_usd']),
                              'emergency_charge_usd':cents(r['emergency_charge_usd']),
                              'resize_overhead_usd':cents(r['resize_overhead_usd']),
                              'emergency_provider_days':r['emergency_days'],'resizing_operations':r['scale_changes']})
    return out


def best_rules(rows,scope_fields):
    keys=defaultdict(list)
    for r in rows:keys[tuple(r[k] for k in scope_fields)].append(r)
    out=[]
    for key,rs in sorted(keys.items()):
        idx=lambda r:(dec(r['modeled_total_78d_usd']),int(r['emergency_provider_days']),int(r['resizing_operations']),r['purchasing_plan'],r['scaling_policy'])
        cost=min(rs,key=idx)
        zero=[r for r in rs if int(r['emergency_provider_days'])==0]
        safest=min(rs,key=lambda r:(int(r['emergency_provider_days']),*idx(r)))
        for label,pick in [('min_cost',cost),('min_cost_zero_emergency',min(zero,key=idx) if zero else None),('min_emergencies_then_cost',safest)]:
            out.append({**dict(zip(scope_fields,key)),'selection_rule':label,
                        'status':'feasible' if pick else 'not_found_in_grid',
                        'purchasing_plan':pick['purchasing_plan'] if pick else '',
                        'scaling_policy':pick['scaling_policy'] if pick else '',
                        'modeled_total_78d_usd':pick['modeled_total_78d_usd'] if pick else '',
                        'emergency_provider_days':pick['emergency_provider_days'] if pick else '',
                        'resizing_operations':pick['resizing_operations'] if pick else ''})
    return out


def forecast_stress(grouped,forecasts):
    out=[]
    for f in forecasts:
        ix=dec(f['relative_demand_stress_index'])
        if ix<=0: raise ValueError('Nonpositive forecast stress index')
        for plan in day4.PURCHASING_PLANS:
            for policy in NONORACLE:
                r=combined(grouped,'1.00',plan,policy,forecast_index=ix)
                out.append({'quarter':f['quarter'],'forecast_band':f['forecast_band'],
                  'relative_demand_stress_index':f['relative_demand_stress_index'],
                  'purchasing_plan':plan,'scaling_policy':policy,
                  'modeled_total_78d_usd':cents(r['simulation_total_usd']),
                  'fixed_commitment_cost_usd':cents(r['fixed_commitment_cost_usd']),
                  'planned_capacity_charge_usd':cents(r['planned_capacity_charge_usd']),
                  'emergency_charge_usd':cents(r['emergency_charge_usd']),
                  'resize_overhead_usd':cents(r['resize_overhead_usd']),
                  'emergency_provider_days':r['emergency_days'],
                  'resizing_operations':r['scale_changes'],
                  'interpretation':'normalized 78-day Q3-pattern STRESS replay, not quarter forecast and not cost savings'})
    return out


def make_report(data_dir,out_dir):
    src=data_dir/'focus_exercise_2026-q3.csv'
    day3=data_dir/'day3_daily_scenario_detail.csv'
    day4csv=data_dir/'day4_scaling_policy_results.csv'
    day5csv=data_dir/'day5_scenario_scorecard.csv'
    forecastcsv=data_dir/'gitika_quarterly_spending_forecast_snapshot.csv'
    out_dir.mkdir(parents=True,exist_ok=True)
    grouped=day4.read_day3(day3)
    prior4=read_csv(day4csv);prior5=read_csv(day5csv)
    financials=check_source_finances(src)
    checks=[]
    def ck(name,ok,details=''):
        checks.append({'name':name,'passed':bool(ok),'details':str(details)})
        if not ok: raise AssertionError(f'{name}: {details}')
    ck('Exact raw billing record count',financials['records']==4433,financials['records'])
    ck('All-charge billed cost exact',financials['billed']==EXPECTED_TOTAL_BILLED,financials['billed'])
    ck('All-charge effective cost exact',financials['effective']==EXPECTED_TOTAL_EFFECTIVE,financials['effective'])
    ck('Usage-only billed cost matches Gitika historical source',financials['usage_billed']==EXPECTED_USAGE_BILLED,financials['usage_billed'])
    ck('Usage-only effective cost matches Gitika historical source',financials['usage_effective']==EXPECTED_USAGE_EFFECTIVE,financials['usage_effective'])
    ck('92-day source and 5520 Day3 daily series',sum(map(len,grouped.values()))==5520 and len(grouped)==60,len(grouped))
    replay=source_regression(grouped,prior4,prior5)
    ck('All 72 Day4 and Day5 scenarios reproduce to <= $0.03',len(replay)==72)
    sens=sensitivity(grouped)
    ck('Complete stress parameter grid: 1620 scenario combinations',len(sens)==4*3*3*3*3*5,len(sens))
    ck('No perfect-information oracle in operational scenarios',all(r['scaling_policy']!='perfect_daily_oracle' for r in sens))
    ck('All sensitivity costs nonnegative',all(dec(r['modeled_total_78d_usd'])>=0 for r in sens))
    # Higher emergency premium cannot reduce a fixed-policy cost, as capacity decision does not change.
    sens_index={(r['demand_profile'],r['purchasing_plan'],r['scaling_policy'],r['buffer_multiplier'],
                  r['emergency_price_multiplier'],r['resize_overhead_fraction']):r for r in sens}
    premium_monotone=True;resize_monotone=True
    for p in day4.DEMAND_PROFILES:
        for plan in day4.PURCHASING_PLANS:
            for policy in NONORACLE:
                for buffer in BUFFERS:
                    for resize in RESIZES:
                        costs=[dec(sens_index[(p,plan,policy,ratio(buffer),ratio(pr),ratio(resize))]['modeled_total_78d_usd']) for pr in PREMIUMS]
                        premium_monotone &= costs==sorted(costs)
                    for premium in PREMIUMS:
                        costs=[dec(sens_index[(p,plan,policy,ratio(buffer),ratio(premium),ratio(rz))]['modeled_total_78d_usd']) for rz in RESIZES]
                        resize_monotone &= costs==sorted(costs)
    ck('Higher emergency-price multiplier never lowers same-policy cost',premium_monotone)
    ck('Higher resize-fee rate never lowers same-policy cost',resize_monotone)
    choices=best_rules(sens,('demand_profile','buffer_multiplier','emergency_price_multiplier','resize_overhead_fraction'))
    ck('324 parameter-grid decision rows',len(choices)==4*27*3,len(choices))
    factors=read_forecast_quarters(forecastcsv)
    ck('Nine forecast stress indexes',len(factors)==9,len(factors))
    ix={(r['quarter'],r['forecast_band']):dec(r['relative_demand_stress_index']) for r in factors}
    ck('Forecast central growth rises across Q4, Q1, Q2',ix['2026Q4','central']==D('1')<ix['2027Q1','central']<ix['2027Q2','central'])
    ck('Forecast bands are lower < central < upper',all(ix[q,'lower']<ix[q,'central']<ix[q,'upper'] for q in ('2026Q4','2027Q1','2027Q2')))
    stress=forecast_stress(grouped,factors)
    ck('135 quarter-band model stress simulations',len(stress)==3*3*3*5,len(stress))
    ck('Forecast stress costs remain nonnegative',all(dec(r['modeled_total_78d_usd'])>=0 for r in stress))
    stress_choices=best_rules(stress,('quarter','forecast_band'))
    ck('27 forecast stress decision rows',len(stress_choices)==3*3*3,len(stress_choices))
    ck('No future row labeled as actual cloud savings',all('STRESS' in r['interpretation'] for r in stress))
    # Capacity accounting checks all sensitivity rows; cents level after output rounding.
    ck('All 1620 cost components reconcile',all(abs(dec(r['modeled_total_78d_usd'])-
          sum((dec(r[k]) for k in ('fixed_commitment_cost_usd','planned_capacity_charge_usd',
                        'emergency_charge_usd','resize_overhead_usd')),Z))<=D('.02') for r in sens))
    files={'day6_baseline_regression.csv':replay,
           'day6_assumption_sensitivity.csv':sens,
           'day6_assumption_policy_choices.csv':choices,
           'day6_forecast_growth_factors.csv':factors,
           'day6_forecast_bridge_scenarios.csv':stress,
           'day6_forecast_bridge_policy_choices.csv':stress_choices}
    for name,rows in files.items():write_csv(out_dir/name,rows)
    meta={'task':'Week 3 Day 6: Scenario Validation, Sensitivity Analysis and Forecast Integration',
      'execution_type':'Independent local reproduction; NOT executed against remote MySQL/dbt or the forecast model runtime',
      'evaluation':'78-day July 15–Sep 30, 2026 replay, with 14-day July 1–14 calibration',
      'source_sha256':{p.name:sha(p) for p in (src,day3,day4csv,day5csv,forecastcsv)},
      'gitika_forecast_reference':{'repo':FORECAST_REPO,'filename':'quarterly_spending_forecast.csv','git_blob_sha':FORECAST_SOURCE_GITHUB_BLOB},
      'q3_financial_reconciliation':{k:str(v) for k,v in financials.items()},
      'counts':{'day4_day5_baseline_regression':len(replay),'sensitivity_scenarios':len(sens),
                'assumption_policy_choices':len(choices),'forecast_indices':len(factors),
                'forecast_stress_scenarios':len(stress),'forecast_policy_choices':len(stress_choices)},
      'tests_passed':sum(r['passed'] for r in checks),'tests_total':len(checks),'checks':checks,
      'critical_scope_notes':[
        'Gitika trained on total usage-only BilledCost from AWS, Microsoft and Google Cloud ($163,606.49 Q3), not total all-charge BilledCost ($332,678.83)',
        'Taeyun model covers selected AWS + Microsoft workloads at synthetic list-price-equivalent capacity demand, not all-cloud billed dollars',
        'Quarterly forecast averages are normalized to Q4 2026 central and transferred to AWS+Azure eligible demand as an illustrative assumption only',
        'Every future quarter is simulated as the same 78-day Q3 historical demand pattern with a changed demand index (not a genuine future horizon cost forecast)',
        'Forecast lower/upper are NOT calibrated scenario probabilities',
        'Fixed purchased commitment fractions assumed selectable; cannot cancel existing annual purchase',
        'No real autoscaling capacity units, SLAs, pricing quotes or utilization measurements; no guaranteed realized savings',
        'Gitika future forecast output is usage-only billed-cost based; do not directly add or subtract it from modeled scenario costs',
        'Emergency capacity assumes instant availability and a hypothetical premium; does not measure real service-level reliability',
      ]}
    (out_dir/'day6_validation_results.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
    return meta,files


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    base=Path(__file__).resolve().parents[1]
    ap.add_argument('--data-dir',type=Path,default=base/'data/taeyun/week3')
    ap.add_argument('--output-dir',type=Path,default=base/'outputs/taeyun/week3')
    args=ap.parse_args(argv)
    meta,_=make_report(args.data_dir,args.output_dir)
    print(f"Week 3 Day 6 PASS: {meta['tests_passed']}/{meta['tests_total']} checks; 72 source regressions, 1620 sensitivities, 135 forecast stress cases")
    return meta

if __name__=='__main__':main()
