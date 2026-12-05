#!/usr/bin/env python3
"""Week 3 Day 7 reproducible final testing and academic handoff.

Usage from an extracted package/repository root:
    python scripts/taeyun_week3_day7_final_validation.py
    python scripts/taeyun_week3_day7_final_validation.py --skip-upstream

Default reruns Days 3-6 and then the complete Week 3 unittest suite.
Uses only the Python standard library. Chart generation is optional and separate.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime
from decimal import Decimal as D
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
IN = ROOT/'data/taeyun/week3'
OUT = ROOT/'outputs/taeyun/week3'
LOGS = OUT/'day7_runlogs'
SRC_REPO = 'gitikagrover14/Real-Time-Multi-Cloud-FinOps-Infrastructure-Unit-Economics-Engine'
REPO_TREE_REVIEWED = 'd6a97858e5e3bec3585fa010e50658f69022a340'  # tree SHA at review, not a commit id
UPSTREAM = [
    ('day3','scripts/taeyun_week3_day3_what_if_simulation.py'),
    ('day4','scripts/taeyun_week3_day4_dynamic_scaling.py'),
    ('day5','scripts/taeyun_week3_day5_optimization.py'),
    ('day6','scripts/taeyun_week3_day6_validation_integration.py'),
]

def read_csv(p):
    with p.open(newline='',encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def load_json(p):
    return json.loads(p.read_text(encoding='utf-8'))

def write_csv(p,rows):
    if not rows: raise ValueError(f'Cannot write empty CSV: {p}')
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def sha256(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def money(v):
    return str(D(str(v)).quantize(D('.01')))

def assert_eq(a,b,name):
    if a!=b: raise ValueError(f'{name}: expected {b!r}, found {a!r}')

def verify_one(checks,name,passed,details):
    checks.append({'name':name,'passed':bool(passed),'details':str(details)})
    if not passed: raise ValueError(f'CHECK FAILED {name}: {details}')

def execute(command,log_path):
    proc=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,check=False)
    log_path.parent.mkdir(parents=True,exist_ok=True)
    log_path.write_text('COMMAND: '+' '.join(command)+'\nEXIT CODE: '+str(proc.returncode)+'\n\nSTDOUT\n'+proc.stdout+'\nSTDERR\n'+proc.stderr,encoding='utf-8')
    if proc.returncode:
        raise RuntimeError(f'Command failed: {command}; see {log_path}: {proc.stderr[-1200:]}')
    return proc

def run_upstream():
    for tag,relative in UPSTREAM:
        execute([sys.executable,relative],LOGS/f'{tag}_rerun.txt')

def run_unittests():
    proc=execute([sys.executable,'-m','unittest','discover','-s','tests','-p','test_week3_*.py','-v'],LOGS/'unittest_suite.txt')
    # Python unittest prints its summary to stderr by default.
    import re
    match=re.search(r'Ran\s+(\d+)\s+tests?\s+in',proc.stdout+proc.stderr)
    if not match: raise ValueError('Unable to verify unittest case count from runner output')
    return int(match.group(1))

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--skip-upstream',action='store_true',help='Use prepared Day 3-6 outputs without rerunning; still verifies and tests')
    ap.add_argument('--skip-unittests',action='store_true',help='Use for independent development; should NOT be used for final acceptance')
    args=ap.parse_args(argv)
    OUT.mkdir(parents=True,exist_ok=True)
    if not args.skip_upstream:run_upstream()
    day3=load_json(OUT/'day3_validation_results.json')
    day4=load_json(OUT/'day4_scaling_validation.json')
    day5=load_json(OUT/'day5_validation_results.json')
    day6=load_json(OUT/'day6_validation_results.json')
    summary_counts=[
        ('Day 3 what-if simulation',day3['validation_passed'],day3['validation_total'],OUT/'day3_validation_results.json'),
        ('Day 4 dynamic scaling',day4['totals']['checks_passed'],len(day4['checks']),OUT/'day4_scaling_validation.json'),
        ('Day 5 cost optimization',day5['tests_passed'],day5['tests_total'],OUT/'day5_validation_results.json'),
        ('Day 6 forecast bridge',day6['tests_passed'],day6['tests_total'],OUT/'day6_validation_results.json'),
    ]
    checks=[]
    score=[]
    for name,p,t,path in summary_counts:
        verify_one(checks,name+' original audit checks all pass',p==t and t>0,f'{p}/{t}')
        score.append({'workstream':name,'checks_passed':p,'checks_total':t,'result':'PASS' if p==t else 'FAIL','evidence_path':str(path.relative_to(ROOT))})
    billing=read_csv(IN/'focus_exercise_2026-q3.csv')
    verify_one(checks,'Original FOCUS billing row count',len(billing)==4433,len(billing))
    verify_one(checks,'Original FOCUS column count',len(billing[0])==26,len(billing[0]))
    all_billed=sum((D(r['BilledCost']) for r in billing),D(0))
    all_effective=sum((D(r['EffectiveCost']) for r in billing),D(0))
    usage_billed=sum((D(r['BilledCost']) for r in billing if r['ChargeCategory']=='Usage'),D(0))
    usage_effective=sum((D(r['EffectiveCost']) for r in billing if r['ChargeCategory']=='Usage'),D(0))
    verify_one(checks,'Raw all-charge billed cost exact',all_billed==D('332678.83'),money(all_billed))
    verify_one(checks,'Raw all-charge effective cost exact',all_effective==D('213887.47'),money(all_effective))
    verify_one(checks,'Raw usage-only billed cost exact',usage_billed==D('163606.49'),money(usage_billed))
    verify_one(checks,'Raw usage-only effective cost exact',usage_effective==D('197534.13'),money(usage_effective))
    day3_daily=read_csv(OUT/'day3_daily_scenario_detail.csv')
    day4_rows=read_csv(OUT/'day4_scaling_policy_results.csv')
    day5_rows=read_csv(OUT/'day5_scenario_scorecard.csv')
    day5_recs=read_csv(OUT/'day5_policy_recommendations.csv')
    day6_sens=read_csv(OUT/'day6_assumption_sensitivity.csv')
    day6_stress=read_csv(OUT/'day6_forecast_bridge_scenarios.csv')
    day6_choices=read_csv(OUT/'day6_forecast_bridge_policy_choices.csv')
    day6_factors=read_csv(OUT/'day6_forecast_growth_factors.csv')
    expected={'Day 3 provider-day simulations':(len(day3_daily),5520),'Day 4 combined scenarios':(len(day4_rows),72),
              'Day 5 scenarios':(len(day5_rows),72),'Day 6 operational sensitivities':(len(day6_sens),1620),
              'Day 6 forecast stress cases':(len(day6_stress),135),'Day 6 forecast indices':(len(day6_factors),9)}
    for name,(obs,exp) in expected.items():verify_one(checks,name,obs==exp,obs)
    def key(r):return (r['demand_profile'],r['purchasing_plan'],r['scaling_policy'])
    day4idx={key(r):r for r in day4_rows}
    verify_one(checks,'All Day 5 keys exist exactly once in Day 4',len(day4idx)==72 and {key(r) for r in day5_rows}==set(day4idx),len(day4idx))
    verify_one(checks,'Day 4 and 5 costs match all scenarios',all(abs(D(x['simulation_cost_78d_usd'])-D(day4idx[key(x)]['simulation_total_usd']))<=D('.01') for x in day5_rows),'72 matched')
    verify_one(checks,'All Day 5 scenario costs nonnegative',all(D(x['simulation_cost_78d_usd'])>=0 for x in day5_rows),'72 matched')
    verify_one(checks,'Day 6 central forecast decision outputs exist',len([r for r in day6_choices if r['forecast_band']=='central' and r['selection_rule']=='min_cost' and r['status']=='feasible'])==3,'3 quarters')
    verify_one(checks,'No oracle recommended in Day 5',all(r['scaling_policy']!='perfect_daily_oracle' for r in day5_recs if r['status']=='feasible'),'oracle excluded')
    verify_one(checks,'No oracle recommended in Day 6 forecast bridge',all(r['scaling_policy']!='perfect_daily_oracle' for r in day6_choices if r['status']=='feasible'),'oracle excluded')
    verify_one(checks,'Day 6 transfer uses Q4-centered index of 1.0',any(r['quarter']=='2026Q4' and r['forecast_band']=='central' and D(r['relative_demand_stress_index'])==D(1) for r in day6_factors),'quarterly')
    verify_one(checks,'All Day 6 scenario costs nonnegative',all(D(x['modeled_total_78d_usd'])>=0 for x in day6_sens+day6_stress),'1,755 cases')
    verify_one(checks,'Every Day 6 stress row flagged as stress test',all('STRESS' in x['interpretation'] for x in day6_stress),'135')
    verify_one(checks,'Unittest files available',all((ROOT/'tests'/f'test_week3_day{i}_{s}.py').exists() for i,s in [(3,'what_if_simulation'),(4,'dynamic_scaling'),(5,'optimization'),(6,'validation_integration'),(7,'finalization')]),'five test modules')
    # Final recommendation rows selected only from validated Day 5 output.
    decision=[]
    for demand in ('0.80','1.00','1.20','spike_sep14_18'):
        rr=[r for r in day5_recs if r['demand_profile']==demand]
        for rule in ('lowest_modeled_cost_nonoracle','lowest_cost_zero_emergency','lowest_modeled_emergency_days'):
            matched=[r for r in rr if r['selection_rule']==rule]
            # Some Day 5 rule names differ; include available selection rules without inventing anything.
            if not matched:continue
            v=matched[0]
            decision.append({'demand_profile':demand,'selection_rule':rule,'status':v['status'],
              'purchasing_plan':v['purchasing_plan'],'scaling_policy':v['scaling_policy'],
              'modeled_cost_78d_usd':v['modeled_cost_78d_usd'],'emergency_provider_days':v['emergency_provider_days'],
              'interpretation':'HYPOTHETICAL_Q3_78_DAY_REPLAY_NOT_ACTUAL_SAVINGS'})
    verify_one(checks,'Decision matrix includes all demand profiles',set(x['demand_profile'] for x in decision)=={'0.80','1.00','1.20','spike_sep14_18'},len(decision))
    write_csv(OUT/'day7_optimization_decision_matrix.csv',decision)
    growth_index={(r['quarter'],r['forecast_band']):r['relative_demand_stress_index'] for r in day6_factors}
    stress_summary=[]
    for x in day6_choices:
        if x['selection_rule'] not in ('min_cost','min_cost_zero_emergency'):continue
        stress_summary.append({'quarter':x['quarter'],'forecast_band':x['forecast_band'],
          'growth_index_vs_q4_central':growth_index[(x['quarter'],x['forecast_band'])],
          'selection_rule':x['selection_rule'],'status':x['status'],
          'purchasing_plan':x['purchasing_plan'],'scaling_policy':x['scaling_policy'],
          'hypothetical_cost_78d_usd':x['modeled_total_78d_usd'],
          'emergency_provider_days':x['emergency_provider_days'],
          'important_scope':'78_DAY_Q3_REPLAY_WITH_FORECAST_DERIVED_DEMAND_MULTIPLIER_NOT_FORECAST_SPEND'})
    verify_one(checks,'Forecast stress decision table contains 18 rows',len(stress_summary)==18,len(stress_summary))
    write_csv(OUT/'day7_forecast_stress_summary.csv',stress_summary)
    write_csv(OUT/'day7_validation_scorecard.csv',score)
    provenance=[]
    for label,path,meaning in [
      ('original_synthetic_billing','data/taeyun/week3/focus_exercise_2026-q3.csv','Source Q3 synthetic billing. CC BY 4.0 The FinOps Desk'),
      ('gitika_forecast_snapshot','data/taeyun/week3/gitika_quarterly_spending_forecast_snapshot.csv','Whole-cloud usage-only billed-spend forecast snapshot; NOT observed demand'),
      ('day3_simulator','scripts/taeyun_week3_day3_what_if_simulation.py','Purchasing model'),
      ('day4_simulator','scripts/taeyun_week3_day4_dynamic_scaling.py','Scaling model'),
      ('day5_optimizer','scripts/taeyun_week3_day5_optimization.py','Ranking and sensitivity model'),
      ('day6_bridge','scripts/taeyun_week3_day6_validation_integration.py','Forecast-growth stress bridge'),
      ('day7_finalizer','scripts/taeyun_week3_day7_final_validation.py','Final QA runner'),
    ]:
        file=ROOT/path
        provenance.append({'item':label,'relative_path':path,'sha256':sha256(file),'interpretation':meaning})
    write_csv(OUT/'day7_source_provenance.csv',provenance)
    tests_run=None
    if not args.skip_unittests:tests_run=run_unittests()
    verify_one(checks,'Independent unittest runner passed' if not args.skip_unittests else 'Tests deliberately skipped',bool(tests_run and tests_run>=88) if not args.skip_unittests else True,f'{tests_run} test cases' if tests_run else 'SKIPPED; NOT ACCEPTANCE')
    central={x['quarter']:x for x in stress_summary if x['forecast_band']=='central' and x['selection_rule']=='min_cost'}
    historic={r['selection_rule']:r for r in day5_recs if r['demand_profile']=='1.00'}
    best=historic['lowest_modeled_cost_nonoracle'];safe=historic['lowest_cost_zero_emergency']
    difference=D(safe['modeled_cost_78d_usd'])-D(best['modeled_cost_78d_usd'])
    result={'workstream':'Taeyun Week 3 what-if simulations and infrastructure cost optimization',
       'date_prepared':'2026-12-05','project':'Real-Time Multi-Cloud FinOps & Infrastructure Unit Economics Engine',
       'github_repo':SRC_REPO,'github_tree_reviewed':REPO_TREE_REVIEWED,
       'execution_scope':'Local rerun of historical synthetic Q3 scenario models. Does not connect to Gitika live MySQL, dbt, or retrain Prophet/ARIMA.',
       'source_cost_definitions':{'all_charge_billed_cost_usd':money(all_billed),'all_charge_effective_cost_usd':money(all_effective),
         'usage_only_billed_cost_usd':money(usage_billed),'usage_only_effective_cost_usd':money(usage_effective)},
       'horizon':'14-day calibration (2026-07-01–14) then 78-day evaluation (2026-07-15–2026-09-30)',
       'upstream_internal_checks':{'day3':day3['validation_passed'],'day4':day4['totals']['checks_passed'],'day5':day5['tests_passed'],'day6':day6['tests_passed'],'total':sum(p for _,p,_,_ in summary_counts)},
       'day7_integrity_checks_passed':len(checks),'day7_integrity_checks':checks,
       'automated_unittest_cases_passed':tests_run,
       'scenario_counts':{'day3_provider_day_rows':len(day3_daily),'day4_combined_scenarios':len(day4_rows),
           'day5_combined_scenarios':len(day5_rows),'day6_operational_sensitivities':len(day6_sens),
           'day6_forecast_stress_cases':len(day6_stress)},
       'historical_demand_reference':{'minimum_non_oracle_cost_78d_usd':best['modeled_cost_78d_usd'],
           'minimum_non_oracle_plan':best['purchasing_plan'],'minimum_non_oracle_scaler':best['scaling_policy'],
           'minimum_cost_emergency_provider_days':best['emergency_provider_days'],
           'lowest_cost_zero_emergency_78d_usd':safe['modeled_cost_78d_usd'],
           'zero_emergency_plan':safe['purchasing_plan'],'zero_emergency_scaler':safe['scaling_policy'],
           'cost_of_zero_emergency_constraint_78d_usd':money(difference)},
       'central_forecast_stress_cases':{k:{'growth_index_vs_q4_central':v['growth_index_vs_q4_central'],
          'best_non_oracle_78d_cost_usd':v['hypothetical_cost_78d_usd'],
          'plan':v['purchasing_plan'],'scaler':v['scaling_policy'],
          'emergency_provider_days':v['emergency_provider_days']} for k,v in central.items()},
       'provenance':provenance,
       'limitations':['All billing numbers/prices are synthetic; modeled savings are not cash savings or real cloud quotations.',
         'Only selected AWS/Azure workloads are in the optimization model; forecast spans all three clouds.',
         'Forecast is for whole-cloud usage-only BilledCost, not ListCost or workload utilization; its index transfer is only a stress-test assumption.',
         'Forecast estimates are multi-quarter but each optimization replay is the same 78-day Q3 pattern, not a future quarter cash forecast.',
         'Commitment levels are hypothetical and already-purchased AWS/Azure contracts cannot be resized retroactively.',
         'Scaling capacity is a synthetic dollar-equivalent proxy, not observed vCPU/instances; modeled emergency is an assumed capacity gap, not a demonstrated outage.',
         'Oracle/perfect-information strategy excluded from operational recommendations.',
         'Gitika live database / dbt / Prophet / ARIMA tests not run here; her separately documented validation is not independently re-executed.'],
       'status':'LOCAL_PASS' if not args.skip_unittests else 'LOCAL_CHECKS_ONLY_UNITTESTS_SKIPPED'}
    (OUT/'day7_final_validation_results.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(f"Week 3 Day 7 completed: 4 upstream workflows, {result['upstream_internal_checks']['total']} upstream checks, {len(checks)} final checks, {tests_run} unittest cases, all PASS")
    return result

if __name__=='__main__':main()
