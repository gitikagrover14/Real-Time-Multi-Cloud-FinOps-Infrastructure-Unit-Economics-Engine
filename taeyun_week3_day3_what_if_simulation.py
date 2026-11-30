#!/usr/bin/env python3
"""Week 3 Day 3: synthetic cloud commitment vs on-demand what-if model.

Uses only Python's standard library. Replays the 92-day 2026-Q3 eligible
AWS Savings Plan and Azure VM reservation cohorts under HYPOTHETICAL
future purchasing levels and demand multipliers. This is a scenario
exercise, NOT an executable change to existing commitments nor an
actual cloud vendor price quote.

From repository root:
 python scripts/taeyun_week3_day3_what_if_simulation.py \
   --billing data/taeyun/week3/focus_exercise_2026-q3.csv \
   --day2 data/taeyun/week3/day2_purchasing_comparison.csv \
   --output outputs/taeyun/week3
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

CENT = Decimal('0.01')
ZERO = Decimal('0')
ONE = Decimal('1')
PROVIDERS = ('AWS', 'Microsoft')
COVERAGE_FRACTIONS = tuple(Decimal(s) for s in ('0', '0.25', '0.50', '0.75', '1.00', '1.25'))
DEMAND_MULTIPLIERS = tuple(Decimal(s) for s in ('0.60', '0.80', '1.00', '1.20', '1.50'))
REQUIRED_COLUMNS = {'ProviderName', 'CommitmentDiscountId', 'CommitmentDiscountStatus',
                    'ChargeCategory', 'ChargePeriodStart', 'BillingCurrency',
                    'ListCost', 'BilledCost', 'EffectiveCost'}


def number(value, field='number'):
    if value is None or str(value).strip() == '':
        return ZERO
    try:
        val = Decimal(str(value).strip())
    except InvalidOperation as exc:
        raise ValueError(f'Invalid {field}: {value!r}') from exc
    if not val.is_finite():
        raise ValueError(f'Non-finite {field}: {value!r}')
    return val


def usd(value):
    return str(value.quantize(CENT, rounding=ROUND_HALF_UP))


def precise(value):
    return str(value.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP))


def pct(num, den):
    return '' if not den else str((Decimal('100') * num / den).quantize(CENT, rounding=ROUND_HALF_UP))


def read_csv(path):
    path = Path(path)
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames or []
        if len(set(cols)) != len(cols):
            raise ValueError('Duplicate CSV columns')
        missing = REQUIRED_COLUMNS - set(cols)
        if missing:
            raise ValueError('Missing source columns: ' + ', '.join(sorted(missing)))
        rows = list(reader)
    if not rows:
        raise ValueError('Empty billing file')
    return cols, rows


def date_ymd(row):
    raw = (row['ChargePeriodStart'] or '').strip()
    try:
        return date.fromisoformat(raw[:10])
    except Exception as exc:
        raise ValueError('Invalid ChargePeriodStart ' + repr(raw)) from exc


def days_of_quarter():
    start = date(2026, 7, 1)
    return [start + timedelta(days=n) for n in range(92)]


def load_reference_inputs(billing, day2=None):
    cols, rows = read_csv(billing)
    if len(rows) != 4433 or len(cols) != 26:
        raise ValueError(f'Unexpected file shape: {len(rows)} rows, {len(cols)} columns')
    days = days_of_quarter()
    day_set = set(days)
    daily = {provider: {d: {'demand': ZERO, 'used': ZERO, 'unused': ZERO}
                        for d in days} for provider in PROVIDERS}
    purchases = defaultdict(lambda: ZERO)
    counts = defaultdict(int)
    commitment_ids = defaultdict(set)
    for r in rows:
        provider = r['ProviderName']
        if provider not in PROVIDERS:
            continue
        d = date_ymd(r)
        if d not in day_set:
            raise ValueError(f'{provider} has out-of-quarter record: {d}')
        if r['BillingCurrency'] != 'USD':
            raise ValueError('Cannot combine currencies without FX conversion')
        status = (r['CommitmentDiscountStatus'] or '').strip()
        charge = (r['ChargeCategory'] or '').strip()
        cid = (r['CommitmentDiscountId'] or '').strip()
        if charge == 'Usage' and status in {'Used', 'Unused'}:
            if not cid:
                raise ValueError('Commitment usage has no identifier')
            counts[(provider, status)] += 1
            commitment_ids[provider].add(cid)
            if status == 'Used':
                daily[provider][d]['demand'] += number(r['ListCost'], 'ListCost')
                daily[provider][d]['used'] += number(r['EffectiveCost'], 'EffectiveCost')
            else:
                daily[provider][d]['unused'] += number(r['EffectiveCost'], 'EffectiveCost')
        if charge == 'Purchase' and cid:
            purchases[provider] += number(r['BilledCost'], 'BilledCost')
            commitment_ids[provider].add(cid)
    result = {}
    for p in PROVIDERS:
        if len(commitment_ids[p]) != 1:
            raise ValueError(f'Expected exactly one {p} synthetic commitment; got {len(commitment_ids[p])}')
        recs = []
        for d in days:
            x = daily[p][d]
            fixed = x['used'] + x['unused']
            if fixed <= ZERO:
                raise ValueError(f'{p} has zero commitment recognized on {d}')
            if x['demand'] <= ZERO:
                raise ValueError(f'{p} has no covered eligible demand on {d}')
            recs.append({'date': d.isoformat(), 'demand': x['demand'],
                         'fixed': fixed, 'used': x['used'], 'unused': x['unused']})
        # Capacity is an assumed calibration: maximum observed daily covered
        # list-rate proxy. It is NOT a measured SKU, vCPU or physical cap.
        cap = max(x['demand'] for x in recs)
        result[p] = {'daily': recs, 'capacity_proxy': cap, 'purchase_cash': purchases[p],
                     'historical_demand': sum((x['demand'] for x in recs), ZERO),
                     'historical_commitment': sum((x['fixed'] for x in recs), ZERO),
                     'historical_unused': sum((x['unused'] for x in recs), ZERO),
                     'commitment_id': list(commitment_ids[p])[0]}
    expected = {'AWS': (Decimal('46950.00'), Decimal('37720.00'), Decimal('3917.00')),
                'Microsoft': (Decimal('5086.68'), Decimal('3069.00'), ZERO)}
    for p, (demand, fixed, unused) in expected.items():
        x = result[p]
        if (x['historical_demand'], x['historical_commitment'], x['historical_unused']) != (demand, fixed, unused):
            raise ValueError(f'Historical baseline does not reconcile for {p}: {x}')
    if (counts[('AWS', 'Used')], counts[('AWS', 'Unused')],
        counts[('Microsoft', 'Used')], counts[('Microsoft', 'Unused')]) != (911, 47, 276, 0):
        raise ValueError('Commitment usage cohort counts changed')
    if result['AWS']['purchase_cash'] != Decimal('149650.00'):
        raise ValueError('AWS one-year upfront cash reconciliation failed')
    if result['Microsoft']['purchase_cash'] != Decimal('3069.00'):
        raise ValueError('Azure reservation cash reconciliation failed')
    if day2 is not None:
        with Path(day2).open(encoding='utf-8-sig', newline='') as f:
            prior = {r['provider']:r for r in csv.DictReader(f) if r['provider'] in PROVIDERS}
        if set(prior) != set(PROVIDERS):
            raise ValueError('Day 2 purchasing comparison missing provider')
        for p in PROVIDERS:
            if (number(prior[p]['on_demand_list_proxy_usd']),
                number(prior[p]['commitment_total_effective_usd'])) != (
                    result[p]['historical_demand'], result[p]['historical_commitment']):
                raise ValueError(f'Day 2 reconciliation mismatch for {p}')
    return result, rows


def simulate_provider(input_data, fraction, demand_multiplier, include_daily=False):
    """Hypothetical new-policy quarter replay; prices/capacity scale linearly."""
    fraction = number(fraction, 'commitment fraction')
    demand_multiplier = number(demand_multiplier, 'demand multiplier')
    if fraction < ZERO or demand_multiplier < ZERO:
        raise ValueError('Negative commitment/demand factors are not valid')
    cap = input_data['capacity_proxy'] * fraction
    total_demand = ZERO
    total_fixed = ZERO
    total_covered = ZERO
    total_overflow = ZERO
    unused_proxy = ZERO
    unused_alloc = ZERO
    detail = []
    for row in input_data['daily']:
        d = row['demand'] * demand_multiplier
        f = row['fixed'] * fraction
        cover = min(d, cap)
        overflow = max(ZERO, d - cap)
        unused = max(ZERO, cap - d)
        # Only an indicative fraction of paid commitment attributed to unused
        # capacity in the USD list-price-proxy space. NOT provider accounting.
        unused_fixed_proxy = (f * unused / cap) if cap > ZERO else ZERO
        total_demand += d
        total_fixed += f
        total_covered += cover
        total_overflow += overflow
        unused_proxy += unused
        unused_alloc += unused_fixed_proxy
        if include_daily:
            detail.append({'date': row['date'], 'eligible_on_demand_proxy_usd': precise(d),
                           'committed_capacity_proxy_usd': precise(cap),
                           'covered_demand_proxy_usd': precise(cover),
                           'overflow_on_demand_usd': precise(overflow),
                           'fixed_commitment_amortized_usd': precise(f),
                           'scenario_total_cost_usd': precise(f + overflow),
                           'unused_capacity_proxy_usd': precise(unused)})
    cost = total_fixed + total_overflow
    saving = total_demand - cost
    summary = {
        'on_demand_only_usd': total_demand,
        'fixed_commitment_usd': total_fixed,
        'covered_list_proxy_usd': total_covered,
        'overflow_on_demand_usd': total_overflow,
        'scenario_total_usd': cost,
        'scenario_advantage_usd': saving,
        'unused_capacity_proxy_usd_days': unused_proxy,
        'indicative_unused_commitment_usd': unused_alloc,
        'coverage_pct': pct(total_covered, total_demand),
        'advantage_pct': pct(saving, total_demand)
    }
    return summary, detail


def result_as_csv(record, provider, demand, fraction):
    obj = {'provider':provider, 'demand_multiplier':str(demand),
           'commitment_fraction':str(fraction),
           'on_demand_only_usd':usd(record['on_demand_only_usd']),
           'fixed_commitment_usd':usd(record['fixed_commitment_usd']),
           'covered_list_proxy_usd':usd(record['covered_list_proxy_usd']),
           'overflow_on_demand_usd':usd(record['overflow_on_demand_usd']),
           'scenario_total_usd':usd(record['scenario_total_usd']),
           'scenario_advantage_usd':usd(number(usd(record['on_demand_only_usd']))-number(usd(record['scenario_total_usd']))),
           'unused_capacity_proxy_usd_days':usd(record['unused_capacity_proxy_usd_days']),
           'indicative_unused_commitment_usd':usd(record['indicative_unused_commitment_usd']),
           'coverage_pct':record['coverage_pct'], 'advantage_pct':record['advantage_pct']}
    return obj


def write_csv(path, rows):
    if not rows:
        raise ValueError(f'Empty CSV output: {path}')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)


def build(billing, day2, output):
    billing = Path(billing).resolve()
    output = Path(output).resolve()
    provider_inputs, rows = load_reference_inputs(billing, day2)
    provider_rows = []
    scenario_rows = []
    daily_rows = []
    results = {}
    for mult in DEMAND_MULTIPLIERS:
        for provider in PROVIDERS:
            for frac in COVERAGE_FRACTIONS:
                summary, detail = simulate_provider(provider_inputs[provider], frac, mult, include_daily=True)
                results[(mult, provider, frac)] = summary
                provider_rows.append(result_as_csv(summary,provider,mult,frac))
                for r in detail:
                    daily_rows.append(dict(provider=provider,demand_multiplier=str(mult),commitment_fraction=str(frac),**r))
        for aws_frac in COVERAGE_FRACTIONS:
            for az_frac in COVERAGE_FRACTIONS:
                a = results[(mult, 'AWS', aws_frac)]
                z = results[(mult, 'Microsoft', az_frac)]
                merged = {key:a[key]+z[key] for key in (
                    'on_demand_only_usd','fixed_commitment_usd', 'covered_list_proxy_usd',
                    'overflow_on_demand_usd','scenario_total_usd','scenario_advantage_usd',
                    'unused_capacity_proxy_usd_days','indicative_unused_commitment_usd')}
                record = {'demand_multiplier':str(mult), 'aws_commitment_fraction':str(aws_frac),
                          'azure_commitment_fraction':str(az_frac)}
                for key,val in merged.items():record[key] = usd(val)
                # Displayed money values reconcile exactly to the cent.
                record['scenario_advantage_usd'] = usd(number(record['on_demand_only_usd']) - number(record['scenario_total_usd']))
                record['coverage_pct']=pct(merged['covered_list_proxy_usd'],merged['on_demand_only_usd'])
                record['advantage_pct']=pct(merged['scenario_advantage_usd'],merged['on_demand_only_usd'])
                scenario_rows.append(record)
    # Cost-minimum policy among the predeclared discrete hypothetical options;
    # not a procurement recommendation or a claim existing contracts can be changed.
    best_rows=[]
    for mult in DEMAND_MULTIPLIERS:
        candidates=[r for r in scenario_rows if r['demand_multiplier']==str(mult)]
        winner=min(candidates,key=lambda r:(number(r['scenario_total_usd']),
                                           number(r['aws_commitment_fraction'])+number(r['azure_commitment_fraction']),
                                           number(r['aws_commitment_fraction'])))
        best_rows.append(winner.copy())
    # Representative distinct purchasing combinations for project demonstration.
    examples=[]
    for mult in (Decimal('0.60'),Decimal('0.80'),Decimal('1.00'),Decimal('1.20'),Decimal('1.50')):
        for afr,zfr,policy in ((ZERO,ZERO,'all_on_demand'),(Decimal('.50'),Decimal('.50'),'hybrid_half'),
                              (ONE,ONE,'reference_size'),(Decimal('.75'),ONE,'mixed_aws_75_azure_100'),
                              (Decimal('1.25'),Decimal('.50'),'overcommit_aws_azure_half')):
            row=next(r for r in scenario_rows if r['demand_multiplier']==str(mult) and
                     number(r['aws_commitment_fraction'])==afr and number(r['azure_commitment_fraction'])==zfr)
            examples.append({'policy':policy,**row})
    baseline = next(r for r in scenario_rows if r['demand_multiplier']=='1.00' and
                    r['aws_commitment_fraction']=='1.00' and r['azure_commitment_fraction']=='1.00')
    checks=[]
    def ck(name, boolean, observed):
        checks.append({'name':name,'passed':bool(boolean),'observed':str(observed)})
    ck('original billing row count',len(rows)==4433,len(rows))
    ck('all synthetic baseline eligible demand matches Day 2',
       sum(x['historical_demand'] for x in provider_inputs.values())==Decimal('52036.68'),
       sum(x['historical_demand'] for x in provider_inputs.values()))
    ck('total historical fixed commitment Q3 matches Day 2',
       sum(x['historical_commitment'] for x in provider_inputs.values())==Decimal('40789.00'),
       sum(x['historical_commitment'] for x in provider_inputs.values()))
    ck('AWS capacity proxy derived from Q3 max list usage',provider_inputs['AWS']['capacity_proxy']==Decimal('569.48'),provider_inputs['AWS']['capacity_proxy'])
    ck('Azure capacity proxy derived from Q3 max list usage',provider_inputs['Microsoft']['capacity_proxy']==Decimal('55.29'),provider_inputs['Microsoft']['capacity_proxy'])
    ck('AWS actual Q3 unused effective cost',provider_inputs['AWS']['historical_unused']==Decimal('3917.00'),provider_inputs['AWS']['historical_unused'])
    ck('92 days in provider inputs',all(len(x['daily'])==92 for x in provider_inputs.values()),'AWS 92 / Azure 92')
    ck('60 provider policy summaries',len(provider_rows)==60,len(provider_rows))
    ck('180 combined purchasing policies',len(scenario_rows)==180,len(scenario_rows))
    ck('5520 daily provider-policy observations',len(daily_rows)==5520,len(daily_rows))
    ck('25 selected examples',len(examples)==25,len(examples))
    ck('5 cost-minimum policies',len(best_rows)==5,len(best_rows))
    ck('current-sized Q3 replay fixed equals source historical committed effective',
       number(baseline['fixed_commitment_usd'])==Decimal('40789.00'),baseline['fixed_commitment_usd'])
    ck('Q3 current-sized replay no on-demand overflow at historical demand',
       number(baseline['overflow_on_demand_usd'])==ZERO,baseline['overflow_on_demand_usd'])
    ck('current-sized Q3 replay scenario cost matches historical commitment',
       number(baseline['scenario_total_usd'])==Decimal('40789.00'),baseline['scenario_total_usd'])
    ck('current-sized Q3 replay reproduces Day 2 cost advantage',
       number(baseline['scenario_advantage_usd'])==Decimal('11247.68'),baseline['scenario_advantage_usd'])
    ck('all on-demand baseline Q3 equals $52036.68',
       all(r['on_demand_only_usd']=='52036.68' for r in scenario_rows if r['demand_multiplier']=='1.00'),
       '52036.68')
    ck('all-on-demand strategy has zero hypothetical savings in each demand case',
       all(number(r['scenario_advantage_usd'])==ZERO for r in scenario_rows if
           r['aws_commitment_fraction']=='0' and r['azure_commitment_fraction']=='0'),
       '0.00')
    ck('combined scenario cost = fixed + overflow',all(
       abs(number(r['scenario_total_usd'])-number(r['fixed_commitment_usd'])-number(r['overflow_on_demand_usd'])) <= CENT
       for r in scenario_rows),'all 180 rows')
    ck('combined savings = on-demand reference minus scenario cost',all(
       abs(number(r['scenario_advantage_usd'])-number(r['on_demand_only_usd'])+number(r['scenario_total_usd'])) <= CENT
       for r in scenario_rows),'all 180 rows')
    ck('each combined scenario cost at least zero',all(number(r['scenario_total_usd'])>=ZERO for r in scenario_rows),'all 180 rows')
    ck('zero commitments produce no unused capacity',all(
       number(r['unused_capacity_proxy_usd_days'])==ZERO for r in scenario_rows if
       r['aws_commitment_fraction']=='0' and r['azure_commitment_fraction']=='0'), 'all all-on-demand strategies')
    ck('low demand can create overcommitment costs',any(
       number(r['scenario_advantage_usd']) < ZERO for r in scenario_rows if
       r['demand_multiplier']=='0.60' and r['aws_commitment_fraction']=='1.25'),
       'at least one hypothetical negative savings case')
    if not all(c['passed'] for c in checks):
        raise AssertionError('Scenario validation failed: '+json.dumps([c for c in checks if not c['passed']],indent=2))
    write_csv(output/'day3_provider_policy_scenarios.csv',provider_rows)
    write_csv(output/'day3_combined_scenario_matrix.csv',scenario_rows)
    write_csv(output/'day3_daily_scenario_detail.csv',daily_rows)
    write_csv(output/'day3_best_policies_by_demand.csv',best_rows)
    write_csv(output/'day3_selected_policy_examples.csv',examples)
    register=[
       {'parameter':'source_period','value':'2026-07-01 to 2026-09-30','provenance':'OBSERVED_SYNTHETIC','meaning':'92-day hypothetical Q3 replay; not future period forecast'},
       {'parameter':'aws_eligible_list_cost','value':usd(provider_inputs['AWS']['historical_demand']),'provenance':'OBSERVED_SYNTHETIC','meaning':'Q3 covered Used usage ListCost; on-demand rate proxy'},
       {'parameter':'azure_eligible_list_cost','value':usd(provider_inputs['Microsoft']['historical_demand']),'provenance':'OBSERVED_SYNTHETIC','meaning':'Q3 covered Used usage ListCost; on-demand rate proxy'},
       {'parameter':'aws_fixed_q3','value':usd(provider_inputs['AWS']['historical_commitment']),'provenance':'OBSERVED_SYNTHETIC','meaning':'Used+Unused Q3 EffectiveCost; not add full upfront cash'},
       {'parameter':'azure_fixed_q3','value':usd(provider_inputs['Microsoft']['historical_commitment']),'provenance':'OBSERVED_SYNTHETIC','meaning':'Q3 amortized reservation usage cost'},
       {'parameter':'aws_capacity_proxy_daily','value':usd(provider_inputs['AWS']['capacity_proxy']),'provenance':'CALIBRATED_ASSUMPTION','meaning':'Maximum observed daily used ListCost; synthetic proxy capacity, not physical cloud capacity'},
       {'parameter':'azure_capacity_proxy_daily','value':usd(provider_inputs['Microsoft']['capacity_proxy']),'provenance':'CALIBRATED_ASSUMPTION','meaning':'Maximum observed daily used ListCost; reservation actual physical capacity unknown'},
       {'parameter':'demand_multipliers','value':','.join(map(str,DEMAND_MULTIPLIERS)),'provenance':'HYPOTHETICAL','meaning':'Proportional change in same eligible workloads and list-rate proxy'},
       {'parameter':'aws_azure_commitment_fractions','value':','.join(map(str,COVERAGE_FRACTIONS)),'provenance':'HYPOTHETICAL','meaning':'Procurement levels: 0=all-on-demand, 1=reference-sized, >1=over-commitment'},
       {'parameter':'linear_price_capacity_scaling','value':'yes','provenance':'HYPOTHETICAL_MODEL_RULE','meaning':'Fractional commitment scales both daily fixed price and USD-list-equivalent proxy capacity'},
       {'parameter':'overflow_pricing','value':'synthetic list proxy dollar-for-dollar','provenance':'HYPOTHETICAL_MODEL_RULE','meaning':'Uncovered consumption billed as on-demand-equivalent list-cost proxy'},
       {'parameter':'fixed_fee_treatment','value':'daily modeled amortized Q3 amount','provenance':'HYPOTHETICAL_MODEL_RULE','meaning':'Treat all commitment fees as fixed per scenario, including unused capacity'},
       {'parameter':'current_contracts','value':'not cancelable in model','provenance':'LIMITATION','meaning':'Already purchased AWS one-year plan and Azure reserved term cannot be resized retroactively; counterfactual only'},
       {'parameter':'discounts_eligibility','value':'unchanged synthetic eligible cohort','provenance':'LIMITATION','meaning':'No other providers, services, new SKU types or resource scheduling constraints assessed'},
       {'parameter':'noncovered_cloud_spend','value':'excluded','provenance':'LIMITATION','meaning':'Non-commitment AWS/Azure usage, Google Cloud, taxes, credits, adjustments excluded from like-for-like comparison'}
    ]
    write_csv(output/'day3_assumptions_register.csv',register)
    output.mkdir(parents=True,exist_ok=True)
    summary={'task':'Week 3 Day 3 — What-If Scenario Model Development',
      'source_csv_name':billing.name,'source_sha256':hashlib.sha256(billing.read_bytes()).hexdigest(),
      'source_billing_records':len(rows),'source_days':92,'calibration':{
        p:{'eligible_list_proxy_usd':usd(provider_inputs[p]['historical_demand']),
           'fixed_q3_effective_usd':usd(provider_inputs[p]['historical_commitment']),
           'historical_unused_q3_usd':usd(provider_inputs[p]['historical_unused']),
           'capacity_proxy_daily_usd':usd(provider_inputs[p]['capacity_proxy']),
           'purchase_cash_full_or_quarter_usd':usd(provider_inputs[p]['purchase_cash'])}
        for p in PROVIDERS},
      'simulation_grid':{'demand_multipliers':list(map(str,DEMAND_MULTIPLIERS)),
                         'commitment_fractions':list(map(str,COVERAGE_FRACTIONS)),
                         'provider_scenarios':len(provider_rows),'combined_scenarios':len(scenario_rows),
                         'daily_scenario_detail_rows':len(daily_rows)},
      'replayed_reference_size':baseline,'best_policy_by_demand':best_rows,
      'validation_checks':checks,'validation_passed':sum(c['passed'] for c in checks),
      'validation_total':len(checks),'warnings':[
        'All source provider prices are fictional and ListCost is only a synthetic on-demand-equivalent proxy.',
        'Capacity proxy is inferred from historical covered ListCost peaks, not vCPU/GB or contract SKU capacity.',
        'The new fractional commitment and proportional discount/price rule are hypothetical; vendors need not offer these contracts.',
        'This is a 92-day Q3 backcast with synthetic demand shocks, NOT a forecast or actual renegotiation of the already-sunk annual AWS purchase.',
        'The model excludes non-covered spending; best-policy rows are only minima within this experimental grid.',
        'Gitika live MySQL/dbt and future forecasting outputs were not accessed or executed.'
      ]}
    (output/'day3_validation_results.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    return summary


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--billing',default='data/taeyun/week3/focus_exercise_2026-q3.csv')
    a.add_argument('--day2',default='data/taeyun/week3/day2_purchasing_comparison.csv',
                   help='Day 2 results to reconcile, or empty string to skip')
    a.add_argument('--output',default='outputs/taeyun/week3')
    opt=a.parse_args()
    s=build(opt.billing,opt.day2 or None,opt.output)
    print('Week3 Day3 completed: {}/{} validation checks passed'.format(s['validation_passed'],s['validation_total']))
    print('Source records: {}, provider scenarios: {}, cross-provider combinations: {}'.format(
        s['source_billing_records'],s['simulation_grid']['provider_scenarios'],s['simulation_grid']['combined_scenarios']))
    b=s['replayed_reference_size']
    print('Q3 historical demand=1, fractions=1: all-on-demand proxy ${}, commitment ${}, cost advantage ${}'.format(
        b['on_demand_only_usd'],b['scenario_total_usd'],b['scenario_advantage_usd']))
    for v in s['best_policy_by_demand']:
        print('Demand {}x: modeled grid minimum ${} (AWS fraction {}, Azure fraction {})'.format(
            v['demand_multiplier'],v['scenario_total_usd'],v['aws_commitment_fraction'],v['azure_commitment_fraction']))


if __name__=='__main__':main()
