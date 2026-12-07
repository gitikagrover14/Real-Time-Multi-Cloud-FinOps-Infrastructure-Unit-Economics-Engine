#!/usr/bin/env python3
"""Week 4 Day 2: proposed cost-center mapping from Q3 FOCUS data.

Produces review-only mapping and Power BI input artifacts. NO access grants,
production ownership approvals, or live Power BI changes are made.

Usage:
  python scripts/taeyun_week4_day2_cost_center_mapping.py \
    --source data/taeyun/week4/focus_cleaned_2026-q3.csv \
    --out outputs/taeyun/week4
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

ORIGINAL_FIELDS = [
    'BillingAccountId','SubAccountId','ProviderName','InvoiceIssuerName',
    'ServiceCategory','ServiceName','RegionId','ChargeCategory','ChargeFrequency',
    'ChargePeriodStart','ChargePeriodEnd','BillingPeriodStart','BillingPeriodEnd',
    'BillingCurrency','ListCost','ContractedCost','BilledCost','EffectiveCost',
    'PricingQuantity','PricingUnit','CommitmentDiscountId',
    'CommitmentDiscountCategory','CommitmentDiscountStatus','ResourceId','Tags','x_Credits'
]
UNALLOCATED = 'CC_UNALLOCATED'
MONEY_FIELDS = ('ListCost', 'ContractedCost', 'BilledCost', 'EffectiveCost')


def norm(value):
    return (value or '').strip().lower()


def as_money(value):
    raw = (value or '').strip()
    try:
        d = Decimal(raw if raw else '0')
    except InvalidOperation as exc:
        raise ValueError(f'Unexpected numeric value: {value!r}') from exc
    if not d.is_finite():
        raise ValueError(f'Non-finite amount: {value!r}')
    return d


def fmt(d):
    return f'{d.quantize(Decimal("0.01")):.2f}'


def parse_tags(raw):
    if not (raw or '').strip():
        return '', '', 'MISSING'
    try:
        obj = json.loads(raw)
    except (ValueError, TypeError):
        return '', '', 'INVALID_JSON'
    if not isinstance(obj, dict):
        return '', '', 'INVALID_JSON_TYPE'
    team, env = obj.get('team'), obj.get('env')
    if not isinstance(team, str) or not norm(team):
        return '', norm(env) if isinstance(env, str) else '', 'MISSING_TEAM'
    if not isinstance(env, str) or not norm(env):
        return norm(team), '', 'MISSING_ENV'
    return norm(team), norm(env), 'VALID'


def make_key(provider, account, subaccount, team, status='VALID'):
    if status != 'VALID' or not all((norm(provider), norm(account), norm(team))):
        return UNALLOCATED
    items = [norm(provider), norm(account), norm(subaccount), norm(team)]
    if any('|' in x for x in items):
        return UNALLOCATED  # reject delimiter injection rather than ambiguously map
    return 'CC_' + hashlib.sha256('|'.join(items).encode()).hexdigest()[:12].upper()


def write_csv(p, fields, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('w', encoding='utf-8', newline='') as f:
        w=csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        for row in data:
            w.writerow(row)


def get_visible_keys(upn, grants, centers, today=date(2026, 12, 7)):
    """Offline simulation only; production Power BI uses the documented DAX policy."""
    center_status={c['CostCenterKey']: c['IsProductionApproved'] for c in centers}
    result=set()
    for g in grants:
        if norm(g.get('UPN')) != norm(upn) or not norm(upn):
            continue
        key=g.get('CostCenterKey')
        if key == UNALLOCATED or center_status.get(key) != 'TRUE':
            continue
        if g.get('ApprovalStatus') != 'APPROVED' or g.get('IsActive') != 'TRUE':
            continue
        end=g.get('ExpiresOn') or ''
        if end and date.fromisoformat(end) < today:
            continue
        result.add(key)
    return result


def create(source: Path, out: Path):
    if not source.is_file():
        raise FileNotFoundError(source)
    with source.open('r', encoding='utf-8-sig', newline='') as f:
        reader=csv.DictReader(f)
        if reader.fieldnames != ORIGINAL_FIELDS:
            raise ValueError(f'Expected the 26 FOCUS columns in exact source order, got {reader.fieldnames}')
        raw=list(reader)
    if not raw:
        raise ValueError('Empty source')
    scope_counts=defaultdict(lambda:{'Count':0,'Billed':Decimal(0),'Effective':Decimal(0)})
    statuses=Counter()
    candidate_by_key={}
    bridge=[]
    exceptions=[]
    totals={col:Decimal(0) for col in MONEY_FIELDS}
    for ix,r in enumerate(raw,1):
        team,env,tagstatus=parse_tags(r['Tags'])
        provider,account,sub = r['ProviderName'].strip(),r['BillingAccountId'].strip(),r['SubAccountId'].strip()
        cc=make_key(provider,account,sub,team,tagstatus)
        statuses[tagstatus]+=1
        billed,effective=as_money(r['BilledCost']),as_money(r['EffectiveCost'])
        for col in MONEY_FIELDS:
            totals[col]+=as_money(r[col])
        bridge.append({
            'LocalSourceRowOrdinal':ix, 'ProviderName':provider,'BillingAccountId':account,
            'SubAccountId':sub, 'TeamTag':team, 'EnvironmentTag':env,
            'TagStatus':tagstatus, 'CostCenterKey':cc,
            'SourceBilledCostUSD':fmt(billed), 'SourceEffectiveCostUSD':fmt(effective),
            'ChargeCategory':r['ChargeCategory'],
            'NotWarehouseSpendID':'YES_DO_NOT_JOIN_BY_ROW_NUMBER'
        })
        if cc==UNALLOCATED:
            exceptions.append({
                'LocalSourceRowOrdinal':ix,'ProviderName':provider,
                'BillingAccountId':account,'SubAccountId':sub,
                'ChargeCategory':r['ChargeCategory'],'TagStatus':tagstatus,
                'BilledCostUSD':fmt(billed),'EffectiveCostUSD':fmt(effective),
                'CostCenterKey':cc,'ReviewAction':'BLOCK_AND_REQUEST_FINANCE_ALLOCATION_APPROVAL'
            })
        else:
            scope=(provider,account,sub,team)
            if cc in candidate_by_key and candidate_by_key[cc]!=scope:
                raise AssertionError('SHA collision across candidate scopes')
            candidate_by_key[cc]=scope
            o=scope_counts[(cc,*scope)]
            o['Count']+=1;o['Billed']+=billed;o['Effective']+=effective
    # One center per approved source-scope candidate; no department inferred.
    candidates=[]
    for (cc,provider,account,sub,team),stats in sorted(scope_counts.items()):
        candidates.append({
            'CostCenterKey':cc,'ProviderName':provider,'BillingAccountId':account,
            'SubAccountId':sub,'TeamTag':team,
            'ProposedDepartment':'UNCONFIRMED',
            'OwnershipStatus':'PENDING_OWNER_APPROVAL',
            'SourceRecordCount':stats['Count'],
            'BilledCostUSD':fmt(stats['Billed']),'EffectiveCostUSD':fmt(stats['Effective'])
        })
    dim=[]
    for x in candidates:
        dim.append({'CostCenterKey':x['CostCenterKey'],
                    'CostCenterLabel':'Unapproved scope '+x['CostCenterKey'],
                    'ApprovedDepartment':'',
                    'IsProductionApproved':'FALSE',
                    'ApprovalStatus':'PENDING'})
    dim.append({'CostCenterKey':UNALLOCATED,
                'CostCenterLabel':'Unallocated (blocked)',
                'ApprovedDepartment':'',
                'IsProductionApproved':'FALSE',
                'ApprovalStatus':'BLOCKED'})
    assert len({c['CostCenterKey'] for c in dim})==len(dim)
    lookup={c['CostCenterKey'] for c in dim}
    assert all(r['CostCenterKey'] in lookup for r in bridge)
    assert sum(int(x['SourceRecordCount']) for x in candidates)+len(exceptions)==len(raw)
    assert sum((as_money(r['SourceBilledCostUSD']) for r in bridge),Decimal(0))==totals['BilledCost']
    assert sum((as_money(r['SourceEffectiveCostUSD']) for r in bridge),Decimal(0))==totals['EffectiveCost']
    assert not get_visible_keys('anyone@example.invalid',[],dim)
    assert all(d['IsProductionApproved']=='FALSE' for d in dim)
    mapping_fields=['CostCenterKey','ProviderName','BillingAccountId','SubAccountId','TeamTag',
                    'ProposedDepartment','OwnershipStatus','SourceRecordCount','BilledCostUSD','EffectiveCostUSD']
    dim_fields=['CostCenterKey','CostCenterLabel','ApprovedDepartment','IsProductionApproved','ApprovalStatus']
    bridge_fields=['LocalSourceRowOrdinal','ProviderName','BillingAccountId','SubAccountId','TeamTag',
                   'EnvironmentTag','TagStatus','CostCenterKey','SourceBilledCostUSD','SourceEffectiveCostUSD',
                   'ChargeCategory','NotWarehouseSpendID']
    exception_fields=['LocalSourceRowOrdinal','ProviderName','BillingAccountId','SubAccountId',
                      'ChargeCategory','TagStatus','BilledCostUSD','EffectiveCostUSD','CostCenterKey','ReviewAction']
    write_csv(out/'day2_scope_to_cost_center_PROPOSED.csv',mapping_fields,candidates)
    write_csv(out/'day2_dim_cost_center_UNAPPROVED.csv',dim_fields,dim)
    write_csv(out/'day2_billing_row_mapping_AUDIT_ONLY.csv',bridge_fields,bridge)
    write_csv(out/'day2_unallocated_exceptions.csv',exception_fields,exceptions)
    write_csv(out/'day2_user_cost_center_access_EMPTY_TEMPLATE.csv',
              ['UPN','CostCenterKey','BusinessRole','ApprovalStatus','IsActive','Approver','ApprovedOn','ExpiresOn'],[])
    approval=[]
    for row in candidates:
        approval.append({'CostCenterKey':row['CostCenterKey'],'ProviderName':row['ProviderName'],
                         'BillingAccountId':row['BillingAccountId'],'SubAccountId':row['SubAccountId'],
                         'TeamTag':row['TeamTag'],'ApprovedDepartment':'', 'DepartmentOwnerUPN':'',
                         'FinanceApproverUPN':'','ApprovalStatus':'PENDING','ApprovalDate':'',
                         'Notes':'Business owner must approve before enabling RLS.'})
    write_csv(out/'day2_department_ownership_APPROVAL_TEMPLATE.csv',
              ['CostCenterKey','ProviderName','BillingAccountId','SubAccountId','TeamTag',
               'ApprovedDepartment','DepartmentOwnerUPN','FinanceApproverUPN',
               'ApprovalStatus','ApprovalDate','Notes'],approval)
    expected={
      'input_file':str(source.name),
      'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
      'data_classification':'synthetic_finops_billing',
      'source_rows':len(raw), 'source_columns':len(ORIGINAL_FIELDS),
      'tag_status_counts':dict(sorted(statuses.items())),
      'candidate_cost_center_scopes':len(candidates),
      'unique_cost_center_dimension_members':len(dim),
      'unallocated_rows':len(exceptions),
      'unallocated_billed_cost_usd':fmt(sum((as_money(x['BilledCostUSD']) for x in exceptions),Decimal(0))),
      'unallocated_effective_cost_usd':fmt(sum((as_money(x['EffectiveCostUSD']) for x in exceptions),Decimal(0))),
      'financial_totals_usd':{col:fmt(amount) for col,amount in totals.items()},
      'proposed_ownership_approvals':0,'live_user_grants':0,
      'warehouse_spend_id_join_possible_from_csv_only':False,
      'power_bi_deployed':False,'power_bi_rls_tested_with_viewer':False,
      'power_bi_imports_reviewed':'Gitika reported seven imports; published PBIX binary not validated here',
      'status':'LOCAL_MAPPING_READY_FOR_BUSINESS_APPROVAL',
      'validation_checks':{
        'source_shape_correct':len(ORIGINAL_FIELDS)==26 and len(raw)==4433,
        'bridge_has_one_record_per_source_row':len(bridge)==len(raw),
        'cost_center_dimension_unique':len(dim)==len(set(lookup)),
        'cost_center_scope_ids_unique':len(candidates)==len(candidate_by_key),
        'all_fact_rows_have_key':all(r['CostCenterKey'] in lookup for r in bridge),
        'unallocated_rows_protected':all(e['CostCenterKey']==UNALLOCATED for e in exceptions),
        'financial_totals_reconciled':True,
        'default_access_denied':not get_visible_keys('anyone@example.invalid',[],dim),
        'no_unapproved_scope_enabled':all(d['IsProductionApproved']=='FALSE' for d in dim),
        'no_real_users_granted':True
      }
    }
    if not all(expected['validation_checks'].values()):
        raise AssertionError('Validation check failed')
    (out/'day2_mapping_validation_results.json').write_text(
        json.dumps(expected,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    return expected


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source',type=Path,default=Path('data/taeyun/week4/focus_cleaned_2026-q3.csv'))
    ap.add_argument('--out',type=Path,default=Path('outputs/taeyun/week4'))
    a=ap.parse_args()
    r=create(a.source,a.out)
    print(json.dumps({k:v for k,v in r.items() if k not in ('source_sha256',)},indent=2))

if __name__=='__main__':
    main()
