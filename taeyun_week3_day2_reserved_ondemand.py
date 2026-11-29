#!/usr/bin/env python3
"""Week 3 Day 2: FOCUS synthetic commitment vs list-rate analysis (no external dependencies).

Run from the repository root:
  python scripts/taeyun_week3_day2_reserved_ondemand.py \
      --billing data/taeyun/week3/focus_exercise_2026-q3.csv \
      --output outputs/taeyun/week3

This is a quarter-level, like-for-like *synthetic* list-cost proxy, not a quote
from AWS/Azure or a prospective full-term commitment ROI estimate.
"""
from __future__ import print_function
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

CENT = Decimal('0.01')
ZERO = Decimal('0.00')
MONEY_FIELDS = ('ListCost', 'ContractedCost', 'BilledCost', 'EffectiveCost')
REQUIRED = (
    'ProviderName', 'ChargeCategory', 'ChargePeriodStart', 'ServiceName',
    'ListCost', 'BilledCost', 'EffectiveCost', 'CommitmentDiscountId',
    'CommitmentDiscountStatus', 'BillingCurrency', 'PricingQuantity'
)


def dec(value):
    if value is None or str(value).strip() == '':
        return ZERO
    try:
        return Decimal(str(value).strip())
    except InvalidOperation:
        raise ValueError('Non-numeric input: {!r}'.format(value))


def money(x):
    return str(x.quantize(CENT, rounding=ROUND_HALF_UP))


def percent(numerator, denominator):
    if not denominator:
        return ''
    return str((Decimal('100') * numerator / denominator).quantize(CENT))


def read_billing(path):
    p = Path(path)
    with p.open('r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames or []
        if len(cols) != len(set(cols)):
            raise ValueError('Duplicate column names')
        missing = [c for c in REQUIRED if c not in cols]
        if missing:
            raise ValueError('Missing source columns: ' + ', '.join(missing))
        rows = list(reader)
    for i, row in enumerate(rows, 1):
        if None in row:
            raise ValueError('Malformed extra CSV cells in billing row {}'.format(i))
        if row['ChargePeriodStart'][:10] == '':
            raise ValueError('Missing ChargePeriodStart in row {}'.format(i))
        for c in MONEY_FIELDS:
            dec(row[c])
    return cols, rows


def is_used(row, provider):
    return (row['ProviderName'] == provider and row['ChargeCategory'] == 'Usage'
            and row['CommitmentDiscountStatus'] == 'Used'
            and row['CommitmentDiscountId'].strip() != '')


def is_unused(row, provider):
    return (row['ProviderName'] == provider and row['ChargeCategory'] == 'Usage'
            and row['CommitmentDiscountStatus'] == 'Unused'
            and row['CommitmentDiscountId'].strip() != '')


def is_purchase(row, provider):
    return (row['ProviderName'] == provider and row['ChargeCategory'] == 'Purchase'
            and row['CommitmentDiscountId'].strip() != '')


def sums(rows, field):
    return sum((dec(r[field]) for r in rows), ZERO)


def group_aws_daily(rows):
    lookup = defaultdict(lambda: {'used': [], 'unused': [], 'purchase': []})
    for r in rows:
        dt = r['ChargePeriodStart'][:10]
        if is_used(r, 'AWS'):
            lookup[dt]['used'].append(r)
        if is_unused(r, 'AWS'):
            lookup[dt]['unused'].append(r)
        if is_purchase(r, 'AWS'):
            lookup[dt]['purchase'].append(r)
    result = []
    for dt in sorted(lookup):
        g = lookup[dt]
        li = sums(g['used'], 'ListCost')
        used = sums(g['used'], 'EffectiveCost')
        unused = sums(g['unused'], 'EffectiveCost')
        cst = used + unused
        result.append(dict(
            billing_date=dt,
            covered_usage_rows=len(g['used']),
            unused_commitment_rows=len(g['unused']),
            purchase_rows=len(g['purchase']),
            on_demand_list_proxy_usd=money(li),
            commitment_used_effective_usd=money(used),
            commitment_unused_effective_usd=money(unused),
            commitment_total_effective_usd=money(cst),
            q3_comparison_difference_usd=money(li-cst),
            savings_percent_of_list_proxy=percent(li-cst, li)
        ))
    return result


def group_azure_monthly(rows):
    lookup = defaultdict(lambda: {'used': [], 'purchase': []})
    for r in rows:
        if is_used(r, 'Microsoft'):
            lookup[r['ChargePeriodStart'][:7]]['used'].append(r)
        if is_purchase(r, 'Microsoft'):
            lookup[r['ChargePeriodStart'][:7]]['purchase'].append(r)
    result = []
    for month in sorted(lookup):
        g = lookup[month]
        li = sums(g['used'], 'ListCost')
        eff = sums(g['used'], 'EffectiveCost')
        paid = sums(g['purchase'], 'BilledCost')
        result.append(dict(
            month=month,
            covered_usage_rows=len(g['used']),
            reservation_purchase_rows=len(g['purchase']),
            on_demand_list_proxy_usd=money(li),
            reserved_usage_effective_usd=money(eff),
            reservation_purchase_cash_usd=money(paid),
            q3_comparison_difference_usd=money(li-eff),
            savings_percent_of_list_proxy=percent(li-eff, li)
        ))
    return result


def compare(rows):
    output = []
    for name, prov, contract_label in [
        ('AWS Savings Plan (365-day term)', 'AWS', 'AWS Compute Savings Plan'),
        ('Azure VM reservation (monthly billing)', 'Microsoft', 'Azure reserved VM')
    ]:
        used = [r for r in rows if is_used(r, prov)]
        unused = [r for r in rows if is_unused(r, prov)]
        purch = [r for r in rows if is_purchase(r, prov)]
        list_proxy = sums(used, 'ListCost')
        eff_used = sums(used, 'EffectiveCost')
        eff_unused = sums(unused, 'EffectiveCost')
        committed = eff_used + eff_unused
        purchase_paid = sums(purch, 'BilledCost')
        output.append(dict(
            provider=prov,
            arrangement=contract_label,
            comparison_period='2026 Q3 (92 days)',
            used_rows=len(used),
            unused_rows=len(unused),
            purchase_rows=len(purch),
            on_demand_list_proxy_usd=money(list_proxy),
            commitment_used_effective_usd=money(eff_used),
            commitment_unused_effective_usd=money(eff_unused),
            commitment_total_effective_usd=money(committed),
            commitment_purchase_cash_billed_usd=money(purchase_paid),
            q3_comparison_difference_usd=money(list_proxy-committed),
            savings_percent_of_list_proxy=percent(list_proxy-committed, list_proxy),
            unused_percent_of_commitment=percent(eff_unused, committed),
            basis='Covered-usage ListCost vs Used+Unused EffectiveCost; purchases excluded from accrued cost'
        ))
    return output


def validate(cols, rows, comp, aws_daily, azure_monthly):
    findings = []
    def check(label, passed, observed):
        findings.append(dict(check=label, passed=bool(passed), observed=str(observed)))

    costs = {c: sums(rows, c) for c in MONEY_FIELDS}
    dates = sorted(set(r['ChargePeriodStart'][:10] for r in rows))
    check('Original billing rows', len(rows) == 4433, len(rows))
    check('Original FOCUS column count', len(cols) == 26, len(cols))
    check('Three cloud providers', set(r['ProviderName'] for r in rows) == {'AWS','Microsoft','Google Cloud'}, sorted(set(r['ProviderName'] for r in rows)))
    check('Billing dates cover 92 days', len(dates) == 92 and dates[0] == '2026-07-01' and dates[-1] == '2026-09-30', '{}..{} ({} dates)'.format(dates[0],dates[-1],len(dates)))
    check('All billing currencies USD', set(r['BillingCurrency'] for r in rows) == {'USD'}, set(r['BillingCurrency'] for r in rows))
    check('No identical raw rows', len({tuple(r.values()) for r in rows}) == len(rows), len(rows)-len({tuple(r.values()) for r in rows}))
    check('Original billed-cost total', costs['BilledCost'] == Decimal('332678.83'), money(costs['BilledCost']))
    check('Original effective-cost total', costs['EffectiveCost'] == Decimal('213887.47'), money(costs['EffectiveCost']))
    check('Original list-cost total', costs['ListCost'] == Decimal('384715.51'), money(costs['ListCost']))
    aws, azure = comp
    check('AWS covered records', aws['used_rows'] == 911, aws['used_rows'])
    check('AWS unused commitment rows', aws['unused_rows'] == 47, aws['unused_rows'])
    check('AWS purchase rows', aws['purchase_rows'] == 1, aws['purchase_rows'])
    check('AWS commitment purchase payment', dec(aws['commitment_purchase_cash_billed_usd']) == Decimal('149650.00'), aws['commitment_purchase_cash_billed_usd'])
    check('AWS recognized quarter fixed-cost', dec(aws['commitment_total_effective_usd']) == Decimal('37720.00'), aws['commitment_total_effective_usd'])
    check('AWS unused recognized commitment cost', dec(aws['commitment_unused_effective_usd']) == Decimal('3917.00'), aws['commitment_unused_effective_usd'])
    check('AWS covered list-rate proxy', dec(aws['on_demand_list_proxy_usd']) == Decimal('46950.00'), aws['on_demand_list_proxy_usd'])
    check('AWS modeled advantage', dec(aws['q3_comparison_difference_usd']) == Decimal('9230.00'), aws['q3_comparison_difference_usd'])
    check('AWS 92-day daily ledger', len(aws_daily) == 92, len(aws_daily))
    check('AWS daily commitment recognition is $410', all(x['commitment_total_effective_usd'] == '410.00' for x in aws_daily), 'daily min/max='+str(sorted(set(x['commitment_total_effective_usd'] for x in aws_daily))))
    unused_dates = [x['billing_date'] for x in aws_daily if int(x['unused_commitment_rows']) > 0]
    check('AWS unused commitment begins 15 Aug', len(unused_dates) == 47 and min(unused_dates) == '2026-08-15', str(min(unused_dates)))
    check('Azure covered records', azure['used_rows'] == 276, azure['used_rows'])
    check('Azure purchase rows', azure['purchase_rows'] == 3, azure['purchase_rows'])
    check('Azure reservation cost equals 3 months purchase cash', dec(azure['commitment_total_effective_usd']) == dec(azure['commitment_purchase_cash_billed_usd']) == Decimal('3069.00'), azure['commitment_total_effective_usd'])
    check('Azure covered list-rate proxy', dec(azure['on_demand_list_proxy_usd']) == Decimal('5086.68'), azure['on_demand_list_proxy_usd'])
    check('Azure modeled advantage', dec(azure['q3_comparison_difference_usd']) == Decimal('2017.68'), azure['q3_comparison_difference_usd'])
    check('Azure 3-month reconciliation', len(azure_monthly) == 3 and all(x['reserved_usage_effective_usd'] == x['reservation_purchase_cash_usd'] == '1023.00' for x in azure_monthly), str([(x['month'],x['reserved_usage_effective_usd']) for x in azure_monthly]))
    check('All used rows zero billed cost', all(dec(r['BilledCost']) == ZERO for r in rows if r['CommitmentDiscountStatus'] == 'Used'), 'all used rows')
    check('Commitment quarter advantage equals sum provider advantages', sum((dec(x['q3_comparison_difference_usd']) for x in comp), ZERO) == Decimal('11247.68'), '11247.68')
    check('No non-commitment charge included in comparison', all(x['used_rows']+x['unused_rows']+x['purchase_rows'] == (959 if x['provider']=='AWS' else 279) for x in comp), 'AWS 959, Azure 279')
    check('AWS used + unused effective recognized 92-day fixed total', sum((dec(x['commitment_total_effective_usd']) for x in aws_daily),ZERO) == Decimal('37720.00'), '37720.00')
    check('Azure monthly rows reconcile to 3-month sum', sum((dec(x['reserved_usage_effective_usd']) for x in azure_monthly),ZERO) == Decimal('3069.00'), '3069.00')
    return findings


def write_csv(path, rows):
    if not rows:
        raise ValueError('Cannot write empty report: ' + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def build(billing, output):
    billing = Path(billing).resolve(); output = Path(output).resolve()
    cols, rows = read_billing(billing)
    comp = compare(rows)
    aws_daily = group_aws_daily(rows)
    az_monthly = group_azure_monthly(rows)
    checks = validate(cols, rows, comp, aws_daily, az_monthly)
    if not all(c['passed'] for c in checks):
        raise AssertionError('Data validation failed: ' + json.dumps([c for c in checks if not c['passed']],indent=2))
    total_list = sum((dec(x['on_demand_list_proxy_usd']) for x in comp), ZERO)
    total_committed = sum((dec(x['commitment_total_effective_usd']) for x in comp), ZERO)
    total_delta = total_list - total_committed
    combined = dict(provider='AWS + Microsoft', arrangement='Combined eligible commitments (illustrative)',comparison_period='2026 Q3 (92 days)',
                    used_rows=sum(x['used_rows'] for x in comp), unused_rows=sum(x['unused_rows'] for x in comp),
                    purchase_rows=sum(x['purchase_rows'] for x in comp),on_demand_list_proxy_usd=money(total_list),
                    commitment_used_effective_usd=money(sum((dec(x['commitment_used_effective_usd']) for x in comp),ZERO)),
                    commitment_unused_effective_usd=money(sum((dec(x['commitment_unused_effective_usd']) for x in comp),ZERO)),
                    commitment_total_effective_usd=money(total_committed),
                    commitment_purchase_cash_billed_usd=money(sum((dec(x['commitment_purchase_cash_billed_usd']) for x in comp),ZERO)),
                    q3_comparison_difference_usd=money(total_delta),savings_percent_of_list_proxy=percent(total_delta,total_list),
                    unused_percent_of_commitment=percent(dec(comp[0]['commitment_unused_effective_usd']),total_committed),
                    basis='Illustrative sum of two distinct vendor workloads; not a provider price comparison')
    months = sorted(set(x['billing_date'][:7] for x in aws_daily))
    aws_mon = []
    for month in months:
        entries = [r for r in aws_daily if r['billing_date'].startswith(month)]
        li = sum((dec(r['on_demand_list_proxy_usd']) for r in entries), ZERO)
        eff = sum((dec(r['commitment_total_effective_usd']) for r in entries), ZERO)
        used = sum((dec(r['commitment_used_effective_usd']) for r in entries), ZERO)
        unused = sum((dec(r['commitment_unused_effective_usd']) for r in entries), ZERO)
        aws_mon.append(dict(provider='AWS',month=month,days=len(entries),on_demand_list_proxy_usd=money(li),committed_effective_usd=money(eff),used_effective_usd=money(used),unused_effective_usd=money(unused), modeled_advantage_usd=money(li-eff),advantage_pct=percent(li-eff,li)))
    for r in az_monthly:
        aws_mon.append(dict(provider='Microsoft',month=r['month'],days={'2026-07':31,'2026-08':31,'2026-09':30}[r['month']], on_demand_list_proxy_usd=r['on_demand_list_proxy_usd'],committed_effective_usd=r['reserved_usage_effective_usd'],used_effective_usd=r['reserved_usage_effective_usd'],unused_effective_usd='0.00',modeled_advantage_usd=r['q3_comparison_difference_usd'],advantage_pct=r['savings_percent_of_list_proxy']))

    assumptions = [
        dict(input_id='historical_aws_covered_usage_list_proxy',provider='AWS',value=comp[0]['on_demand_list_proxy_usd'],unit='USD_Q3',status='OBSERVED_SYNTHETIC_LIST_COST',description='Sum ListCost over Used AWS Savings Plan usage; illustrative on-demand proxy, not verified rate card'),
        dict(input_id='historical_aws_commitment_accrued_cost',provider='AWS',value=comp[0]['commitment_total_effective_usd'],unit='USD_Q3',status='OBSERVED_SYNTHETIC_EFFECTIVE_COST',description='Used + Unused effective cost; includes sunk/unused commitment'),
        dict(input_id='historical_aws_unutilized_amount',provider='AWS',value=comp[0]['commitment_unused_effective_usd'],unit='USD_Q3',status='OBSERVED_SYNTHETIC_EFFECTIVE_COST',description='Unutilized fixed commitment; not savings'),
        dict(input_id='aws_upfront_full_term_billed',provider='AWS',value=comp[0]['commitment_purchase_cash_billed_usd'],unit='USD_365_DAYS',status='OBSERVED_SYNTHETIC_PURCHASE',description='Full 365-day upfront invoice; exclude from quarter accrued comparison'),
        dict(input_id='historical_azure_covered_usage_list_proxy',provider='Microsoft',value=comp[1]['on_demand_list_proxy_usd'],unit='USD_Q3',status='OBSERVED_SYNTHETIC_LIST_COST',description='Synthetic VM covered-usage ListCost'),
        dict(input_id='historical_azure_committed_effective',provider='Microsoft',value=comp[1]['commitment_total_effective_usd'],unit='USD_Q3',status='OBSERVED_SYNTHETIC_EFFECTIVE_COST',description='Used reservation effective cost; not full future term'),
        dict(input_id='on_demand_future_rate',provider='AWS + Microsoft',value='',unit='USD_PER_COMPARABLE_UNIT',status='REQUIRES_HYPOTHESIS_OR_QUOTE',description='Provider/SKU/region/term-specific future on-demand rate required Day 3'),
        dict(input_id='reservation_future_term_cost',provider='AWS + Microsoft',value='',unit='USD_PER_TERM',status='REQUIRES_HYPOTHESIS_OR_QUOTE',description='Quote or explicit synthetic assumption for new commitment required Day 3'),
        dict(input_id='future_eligible_usage_multiplier',provider='AWS + Microsoft',value='',unit='MULTIPLIER',status='REQUIRES_FORECAST_OR_ASSUMPTION',description='Day 3 forecast or stated hypothetical demand; no extrapolation of Q3 alone'),
        dict(input_id='commitment_coverage_fraction',provider='AWS + Microsoft',value='',unit='0_TO_1',status='REQUIRES_HYPOTHESIS',description='Must model unused capacity and on-demand overflow separately'),
        dict(input_id='capacity_sla_constraints',provider='AWS + Microsoft',value='',unit='TEXT',status='REQUIRES_EXTERNAL_INPUT',description='Scaling strategies require load telemetry and SLA/capacity floor; not inferable from FOCUS'),
        dict(input_id='google_commitment',provider='Google Cloud',value='',unit='USD_Q3',status='OUT_OF_SCOPE',description='Google x_Credits is a synthetic flattened credit mechanism and is not directly comparable reservation rate')
    ]
    output.mkdir(parents=True,exist_ok=True)
    write_csv(output/'day2_purchasing_comparison.csv',comp+[combined])
    write_csv(output/'day2_aws_daily_commitment.csv',aws_daily)
    write_csv(output/'day2_azure_monthly_reservation.csv',az_monthly)
    write_csv(output/'day2_monthly_eligible_comparison.csv',aws_mon)
    write_csv(output/'day2_scenario_input_contract.csv',assumptions)
    summary = {
        'day':'Week 3 Day 2', 'source_file':str(billing.name),
        'source_sha256':hashlib.sha256(billing.read_bytes()).hexdigest(),
        'source_rows':len(rows),'source_columns':len(cols),
        'historical_period':'2026-07-01 through 2026-09-30',
        'historical_cost_baseline_usd':{c:money(sums(rows,c)) for c in MONEY_FIELDS},
        'comparison_rows':comp+[combined],
        'checks':checks,'checks_passed':sum(c['passed'] for c in checks),'checks_total':len(checks),
        'notes':['Synthetic billing data only; ListCost used on eligible commitment-covered Usage rows is a hypothetical on-demand price proxy.',
                 'Commitment effective cost includes AWS unused recognized cost; Purchase billed cost tracked separately, never added to EffectiveCost.',
                 'This is a 92-day ex-post counterfactual, not a full-term forward-looking procurement recommendation.',
                 'Gitika live MySQL and dbt pipeline not executed here.']
    }
    (output/'day2_validation_results.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--billing',default='data/taeyun/week3/focus_exercise_2026-q3.csv')
    parser.add_argument('--output',default='outputs/taeyun/week3')
    args=parser.parse_args()
    s=build(args.billing,args.output)
    print('Day 2 completed: {}/{} checks passed'.format(s['checks_passed'],s['checks_total']))
    for p in s['comparison_rows']:
        print('{}: list-proxy ${}, commitment ${}, advantage ${} ({}%)'.format(p['provider'],p['on_demand_list_proxy_usd'],p['commitment_total_effective_usd'],p['q3_comparison_difference_usd'],p['savings_percent_of_list_proxy']))

if __name__ == '__main__':
    main()
