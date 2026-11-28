#!/usr/bin/env python3
"""Week 3 Day 1: provenance-aware baseline for *future* FinOps what-if scenarios.

This script does NOT estimate actual savings or claim any production cloud pricing.
It preserves charge-category boundaries and original FOCUS identifiers.
Requires Python 3.9+ standard library only.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
from collections import defaultdict, Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

FOCUS_FIELDS = [
    'BillingAccountId','SubAccountId','ProviderName','InvoiceIssuerName',
    'ServiceCategory','ServiceName','RegionId','ChargeCategory','ChargeFrequency',
    'ChargePeriodStart','ChargePeriodEnd','BillingPeriodStart','BillingPeriodEnd',
    'BillingCurrency','ListCost','ContractedCost','BilledCost','EffectiveCost',
    'PricingQuantity','PricingUnit','CommitmentDiscountId',
    'CommitmentDiscountCategory','CommitmentDiscountStatus','ResourceId','Tags','x_Credits',
]
MONEY_FIELDS = ('ListCost','ContractedCost','BilledCost','EffectiveCost')
ZERO = Decimal('0')
CENTS = Decimal('0.01')

def sha(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''): h.update(chunk)
    return h.hexdigest()

def dec(value: str) -> Decimal:
    if value.strip() == '': return ZERO
    try: return Decimal(value)
    except InvalidOperation as e: raise ValueError(f'Invalid number: {value!r}') from e

def usd(value: Decimal) -> str: return format(value.quantize(CENTS), 'f')
def qty(value: Decimal) -> str: return format(value.normalize(), 'f') if value else '0'

def load(path: Path):
    with path.open('r',encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        cols=reader.fieldnames or []
        if cols != FOCUS_FIELDS:
            raise ValueError(f'Expected 26 canonical FOCUS fields in order; got {cols}')
        rows=list(reader)
    return rows

def group_aggregates(rows, keys, usage_only=False):
    result=defaultdict(lambda:{'rows':0,'resource_ids':set(),'missing_resource_rows':0,
                               'measures':{m:ZERO for m in MONEY_FIELDS},'pricing_quantity':ZERO,
                               'used_effective':ZERO,'unused_effective':ZERO})
    for r in rows:
        if usage_only and r['ChargeCategory']!='Usage': continue
        key=tuple(r[k] for k in keys)
        obj=result[key]; obj['rows']+=1
        obj['missing_resource_rows']+=int(not r['ResourceId'].strip())
        if r['ResourceId'].strip():obj['resource_ids'].add(r['ResourceId'].strip())
        for m in MONEY_FIELDS:obj['measures'][m]+=dec(r[m])
        obj['pricing_quantity']+=dec(r['PricingQuantity'])
        if r['CommitmentDiscountStatus']=='Used': obj['used_effective']+=dec(r['EffectiveCost'])
        if r['CommitmentDiscountStatus']=='Unused': obj['unused_effective']+=dec(r['EffectiveCost'])
    return result

def write_csv(path,headers,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(headers);w.writerows(rows)

def main(argv=None):
    pa=argparse.ArgumentParser(description=__doc__)
    pa.add_argument('--cleaned', type=Path,required=True,help='Week 1 finalized 26-column CSV')
    pa.add_argument('--original',type=Path,required=True,help='Unmodified publisher 26-column CSV')
    pa.add_argument('--orders',type=Path,default=None,help='Optional 92-day orders file')
    pa.add_argument('--output',type=Path,required=True)
    args=pa.parse_args(argv); out=args.output;out.mkdir(parents=True,exist_ok=True)
    cleaned=load(args.cleaned);original=load(args.original)
    assert len(cleaned)==len(original)==4433, 'Unexpected source row count; investigate input'
    assert all(r['BillingCurrency']=='USD' for r in cleaned), 'Mixed currencies: do not aggregate without FX'
    assert len({tuple(r.values()) for r in cleaned})==len(cleaned), 'Duplicate rows require review'
    dates=[r['ChargePeriodStart'][:10] for r in cleaned]
    for dt in dates: datetime.strptime(dt,'%Y-%m-%d')
    assert min(dates)=='2026-07-01' and max(dates)=='2026-09-30'
    totals={field:sum((dec(r[field]) for r in cleaned),ZERO) for field in MONEY_FIELDS}
    rawtotals={field:sum((dec(r[field]) for r in original),ZERO) for field in MONEY_FIELDS}
    assert all(totals[f]==rawtotals[f] for f in MONEY_FIELDS), 'Raw-vs-cleaned financial reconciliation failed'
    assert Counter((r['ProviderName'],r['ChargeCategory']) for r in cleaned)==Counter((r['ProviderName'],r['ChargeCategory']) for r in original)
    provider_counts=Counter(r['ProviderName'] for r in cleaned)
    category_counts=Counter(r['ChargeCategory'] for r in cleaned)
    assert provider_counts=={'AWS':2675,'Microsoft':927,'Google Cloud':831}
    assert category_counts['Usage']==4418
    order_info={}
    if args.orders:
        with args.orders.open(encoding='utf-8-sig',newline='') as f: orders=list(csv.DictReader(f))
        assert len(orders)==92 and len({r['date'] for r in orders})==92
        order_info={'rows':len(orders),'total_orders':sum(int(r['orders']) for r in orders),'date_range':[min(r['date'] for r in orders), max(r['date'] for r in orders)]}

    # Every provider+charge category, including non-usage items, as a ledger.
    pc_keys=['ProviderName','ChargeCategory']
    ledger=group_aggregates(cleaned,pc_keys)
    headers=pc_keys+['billing_rows','resource_missing_rows','ListCost_USD','ContractedCost_USD','BilledCost_USD','EffectiveCost_USD','UsedEffectiveCost_USD','UnusedEffectiveCost_USD']
    pc_rows=[]
    for key,v in sorted(ledger.items()):
        pc_rows.append([*key,v['rows'],v['missing_resource_rows'],*[usd(v['measures'][m]) for m in MONEY_FIELDS],usd(v['used_effective']),usd(v['unused_effective'])])
    write_csv(out/'day1_provider_charge_ledger.csv',headers,pc_rows)

    # Service scope: usage ONLY; group by provider, service, quantity unit and frequency.
    # Pricing quantities only summed WITHIN a homogeneous unit group, never across units.
    svc_keys=['ProviderName','ServiceCategory','ServiceName','PricingUnit','ChargeFrequency']
    svcs=group_aggregates(cleaned,svc_keys,usage_only=True)
    svc_rows=[]
    for key,v in sorted(svcs.items()):
        svc_rows.append([*key,v['rows'],len(v['resource_ids']),v['missing_resource_rows'],
              qty(v['pricing_quantity']),*[usd(v['measures'][m]) for m in MONEY_FIELDS],
              usd(v['used_effective']),usd(v['unused_effective'])])
    write_csv(out/'day1_usage_service_baseline.csv',svc_keys+['usage_rows','distinct_nonblank_resource_ids',
              'missing_resource_rows','pricing_quantity_within_unit','ListCost_USD','ContractedCost_USD','BilledCost_USD','EffectiveCost_USD','UsedEffectiveCost_USD','UnusedEffectiveCost_USD'],svc_rows)

    # Daily billing series for future scenario design, not yet a simulation.
    daily_keys=['ChargeDate','ProviderName','ServiceCategory','ServiceName','PricingUnit','ChargeFrequency']
    extra=[]
    for r in cleaned:
        if r['ChargeCategory']=='Usage':
            c=dict(r);c['ChargeDate']=r['ChargePeriodStart'][:10];extra.append(c)
    daily=group_aggregates(extra,daily_keys)
    daily_rows=[]
    for key,v in sorted(daily.items()):
        daily_rows.append([*key,v['rows'],qty(v['pricing_quantity']),*[usd(v['measures'][m]) for m in MONEY_FIELDS],
                           usd(v['used_effective']),usd(v['unused_effective'])])
    write_csv(out/'day1_daily_usage_baseline.csv',daily_keys+['usage_rows','pricing_quantity_within_unit',
              'ListCost_USD','ContractedCost_USD','BilledCost_USD','EffectiveCost_USD','UsedEffectiveCost_USD','UnusedEffectiveCost_USD'],daily_rows)

    # Commitment-specific observations, not discounts/projection recommendations.
    commits=defaultdict(lambda: {'purchase_count':0,'usage_count':0,'purchase_billed':ZERO,'used_effective':ZERO,'unused_effective':ZERO,'other_effective':ZERO,'dates':set()})
    for r in cleaned:
        key=r['CommitmentDiscountId'].strip()
        if not key: continue
        a=commits[(r['ProviderName'],key)]
        a['dates'].add(r['ChargePeriodStart'][:10])
        if r['ChargeCategory']=='Purchase':
            a['purchase_count']+=1;a['purchase_billed']+=dec(r['BilledCost'])
        if r['ChargeCategory']=='Usage':
            a['usage_count']+=1
            if r['CommitmentDiscountStatus']=='Used': a['used_effective']+=dec(r['EffectiveCost'])
            elif r['CommitmentDiscountStatus']=='Unused': a['unused_effective']+=dec(r['EffectiveCost'])
            else: a['other_effective']+=dec(r['EffectiveCost'])
    commit_rows=[]
    for (provider,ident),v in sorted(commits.items()):
        commit_rows.append([provider,ident,v['purchase_count'],v['usage_count'],
         min(v['dates']),max(v['dates']),usd(v['purchase_billed']),usd(v['used_effective']),
         usd(v['unused_effective']),usd(v['other_effective'])])
    write_csv(out/'day1_commitment_inventory.csv', ['ProviderName','CommitmentDiscountId','PurchaseRows',
             'UsageRows','FirstObservedChargeDate','LastObservedChargeDate','PurchaseBilledCost_USD',
             'CoveredUsedEffectiveCost_USD','UnusedEffectiveCost_USD','OtherUsageEffectiveCost_USD'],commit_rows)

    # Explicit model assumptions are DEFERRED: no provider-specific rates have been supplied.
    assumptions=[
       ('on_demand_unit_rate','Rate for the same provider/service/unit and comparable workload','USD per pricing unit','NEEDS_INPUT','Actual rate card or justified synthetic case assumption','Do not treat ListCost as a verified market price'),
       ('reservation_rate','Reservation price for same workload and term','USD per period','NEEDS_INPUT','Provider offer or illustrative discount explicitly disclosed','Do not add amortized EffectiveCost to cash Purchase BilledCost'),
       ('reservation_term','Commitment duration','months','NEEDS_INPUT','Contract or assumption','Existing AWS example includes a 365-day commitment'),
       ('reservation_coverage','Share of eligible demand assigned to reserved commitment','0..1','NEEDS_INPUT','Model design','Assess underuse and overage separately'),
       ('scenario_demand_multiplier','Demand versus observed baseline','multiplier','NEEDS_INPUT','Hypothetical scenario','No observed utilization or auto-scaling telemetry in CSV'),
       ('minimum_capacity','Capacity floor under scale-down','units','NEEDS_INPUT','Workload and SLA requirements','Cannot infer real CPU/RAM capacity from PricingQuantity'),
       ('scaling_cost_elasticity','Fraction of baseline spend assumed variable with load','0..1','NEEDS_INPUT','Workload classification','Apply only to demonstrably scalable usage costs'),
       ('fixed_commitment_cost','Contract cost that does not change with utilization','USD per period','NEEDS_INPUT','Finance/contract terms','Keep unused commitment cost visible'),
    ]
    write_csv(out/'day1_assumptions_register.csv', ['assumption_id','meaning','unit','status','how_to_establish','safety_note'], assumptions)

    # Cross-output invariants
    usage_total={m:sum((dec(r[m]) for r in cleaned if r['ChargeCategory']=='Usage'),ZERO) for m in MONEY_FIELDS}
    nonusage_total={m:totals[m]-usage_total[m] for m in MONEY_FIELDS}
    assert sum(v['rows'] for v in ledger.values())==len(cleaned)
    assert sum(v['rows'] for v in svcs.values())==category_counts['Usage']
    assert all(sum((v['measures'][m] for v in svcs.values()),ZERO)==usage_total[m] for m in MONEY_FIELDS)
    assert all(sum((v['measures'][m] for v in daily.values()),ZERO)==usage_total[m] for m in MONEY_FIELDS)
    missing_resource=[r for r in cleaned if not r['ResourceId'].strip()]
    missing_tags=[r for r in cleaned if not r['Tags'].strip()]
    google_credits=sum((dec(r['x_Credits']) for r in cleaned if r['ProviderName']=='Google Cloud'),ZERO)
    summary={
      'task':'Week 3 Day 1 - scenario baseline and feasibility',
      'status':'LOCAL_SOURCE_DATA_VALIDATED; SCENARIOS_NOT_YET_SIMULATED',
      'source':{'cleaned_path':args.cleaned.name,'cleaned_sha256':sha(args.cleaned),'original_path':args.original.name,
                'original_sha256':sha(args.original),'third_party_dataset':'The FinOps Desk FOCUS exercise, CC BY 4.0, synthetic Q3 2026'},
      'period':{'start':min(dates),'end':max(dates),'days':len(set(dates))},
      'counts':{'billing_rows':len(cleaned),'source_columns':len(FOCUS_FIELDS),'duplicates_exact':len(cleaned)-len({tuple(r.values()) for r in cleaned}),
                'providers':dict(provider_counts),'charge_categories':dict(category_counts),
                'blank_region_rows':sum(not r['RegionId'].strip() for r in cleaned),
                'blank_resource_rows':len(missing_resource),'blank_tags_rows':len(missing_tags),
                'commitment_ids':len(commits),'service_usage_groups':len(svcs),'daily_usage_groups':len(daily)},
      'totals_usd':{m:usd(v) for m,v in totals.items()},
      'usage_totals_usd':{m:usd(v) for m,v in usage_total.items()},
      'nonusage_totals_usd':{m:usd(v) for m,v in nonusage_total.items()},
      'blank_resource_effective_cost_usd':usd(sum((dec(r['EffectiveCost']) for r in missing_resource),ZERO)),
      'google_flattened_credits_usd':usd(google_credits),
      'commitment_purchase_billed_usd':usd(sum((dec(r['BilledCost']) for r in cleaned if r['ChargeCategory']=='Purchase'),ZERO)),
      'observed_orders':order_info,
      'checks':{'cleaned_original_row_count_equal':True,'cleaned_original_financial_totals_equal':True,
                'cleaned_original_provider_charge_counts_equal':True,'currency_single_usd':True,
                'exact_duplicates_absent':True,'usage_service_aggregate_reconciled':True,
                'usage_daily_aggregate_reconciled':True,'all_source_rows_in_charge_ledger':True},
      'limitations':['Synthetic data, no actual provider prices or SLA/CPU utilization',
         'ListCost is not a verified current on-demand tariff',
         'EffectiveCost amortizes commitments while BilledCost captures cash purchases; never sum both indiscriminately',
         'All monetary data USD; aggregate PricingQuantity only when PricingUnit is identical',
         'Commitment purchase costs and non-usage charges must remain separate from incremental usage scenarios',
         'Google credits use a synthetic flattened x_Credits convention',
         'No Week 3 savings amount has been estimated; assumptions require sign-off'],
    }
    (out/'day1_baseline_summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'status':'PASS','rows':len(cleaned),'service_groups':len(svcs),
         'daily_groups':len(daily),'commitments':len(commits),'checks_passed':sum(summary['checks'].values()),
         'BilledCost_USD':summary['totals_usd']['BilledCost'],'EffectiveCost_USD':summary['totals_usd']['EffectiveCost']},indent=2))
    return summary

if __name__=='__main__': main()
