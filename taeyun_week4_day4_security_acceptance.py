#!/usr/bin/env python3
"""Week 4 Day 4 offline Power BI RLS acceptance checks.

Uses Week 4 Day 2 source-derived proposed cost centers and an EMPTY real
access-grants template. All approvals, identities, and grants used in local
positive tests are isolated synthetic fixtures; the script never edits PBIX,
MySQL, or Power BI Service.

Run: python scripts/taeyun_week4_day4_security_acceptance.py --root .
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict, Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

INPUT = Path('inputs/taeyun/week4')
OUT = Path('outputs/taeyun/week4')
UNALLOCATED = 'CC_UNALLOCATED'
FINANCIAL_ROLES = {'CostCenter_Analyst', 'Department_Manager', 'Finance_Executive'}
REFERENCE = {
    'billing_rows': 4433, 'dim_members': 16, 'candidate_scopes': 15,
    'unallocated_rows': 10, 'billed': Decimal('332678.83'),
    'effective': Decimal('213887.47'), 'unallocated_billed': Decimal('16665.74')
}
AS_OF = date(2026, 12, 10)


def load_csv(path: Path, required: tuple[str, ...]) -> list[dict[str, str]]:
    with path.open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        cols = set(reader.fieldnames or [])
        if not set(required).issubset(cols):
            raise AssertionError(f'{path.name}: required columns missing: {sorted(set(required) - cols)}')
        return list(reader)


def write_csv(path: Path, fields: list[str], rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader(); w.writerows(rows)


def normalize_upn(x):
    return str(x or '').strip().lower()


def is_true(x):
    return x is True or (isinstance(x,str) and x.strip().upper()=='TRUE')


def parse_date(x):
    x = str(x or '').strip()
    if not x: return None
    try: return date.fromisoformat(x)
    except ValueError: return None


def center_approved(c):
    return (c.get('CostCenterKey') not in ('', None, UNALLOCATED)
            and is_true(c.get('IsProductionApproved'))
            and str(c.get('ApprovalStatus','')).strip() == 'APPROVED'
            and bool(str(c.get('ApprovedDepartment', '')).strip()))


def grant_valid(g, upn, as_of):
    who = normalize_upn(upn)
    if not who or normalize_upn(g.get('UPN')) != who: return False
    if g.get('BusinessRole') not in FINANCIAL_ROLES: return False
    if not is_true(g.get('IsActive')) or g.get('ApprovalStatus') != 'APPROVED': return False
    approver = normalize_upn(g.get('Approver'))
    if not approver or who == approver: return False
    start = parse_date(g.get('ApprovedOn'))
    if start is None or start > as_of: return False
    raw_end = str(g.get('ExpiresOn') or '').strip()
    end = parse_date(raw_end)
    if raw_end and end is None: return False
    if end is not None and (end < as_of or end < start): return False
    return bool(str(g.get('CostCenterKey','')).strip())


def visible_keys(upn, centers, grants, as_of):
    approved = {c['CostCenterKey'] for c in centers if center_approved(c)}
    return {str(g['CostCenterKey']).strip() for g in grants
            if grant_valid(g,upn,as_of)
            and str(g['CostCenterKey']).strip() in approved}


def visible_audit(upn, centers, grants, audit, as_of):
    allowed = visible_keys(upn,centers,grants,as_of)
    return [r for r in audit if r['CostCenterKey'] in allowed]


def val(rows, col):
    return sum((Decimal(row[col]) for row in rows), Decimal('0'))


def fake_grant(upn, key, role='CostCenter_Analyst', **kwargs):
    row = dict(UPN=upn,CostCenterKey=key,BusinessRole=role,ApprovalStatus='APPROVED',
               IsActive='TRUE',Approver='supervisor@example.invalid',
               ApprovedOn='2026-12-01',ExpiresOn='2027-01-31')
    row.update(kwargs)
    return row


def run(root: Path, as_of=AS_OF):
    data = root / INPUT
    out = root / OUT
    centers = load_csv(data/'day2_dim_cost_center_UNAPPROVED.csv',
                       ('CostCenterKey','IsProductionApproved','ApprovalStatus','ApprovedDepartment'))
    grants = load_csv(data/'day2_user_cost_center_access_EMPTY_TEMPLATE.csv',
                      ('UPN','CostCenterKey','BusinessRole','ApprovalStatus','IsActive','Approver','ApprovedOn','ExpiresOn'))
    audit = load_csv(data/'day2_billing_row_mapping_AUDIT_ONLY.csv',
                     ('LocalSourceRowOrdinal','CostCenterKey','ProviderName','BillingAccountId','SubAccountId',
                      'TeamTag','SourceBilledCostUSD','SourceEffectiveCostUSD','NotWarehouseSpendID'))
    proposals = load_csv(data/'day2_scope_to_cost_center_PROPOSED.csv',
                         ('CostCenterKey','ProviderName','BillingAccountId','SubAccountId','TeamTag'))
    checks = {}
    def check(label, condition):
        checks[label] = bool(condition)
        if not condition: raise AssertionError(f'FAILED: {label}')
    centerkeys=[c['CostCenterKey'] for c in centers]
    ordinals=[r['LocalSourceRowOrdinal'] for r in audit]
    unalloc=[r for r in audit if r['CostCenterKey']==UNALLOCATED]
    by_tenant=defaultdict(set)
    for r in audit:
        by_tenant[(r['ProviderName'], r['BillingAccountId'],r['SubAccountId'])].add(r['CostCenterKey'])
    multi_team_tenants=[t for t,keys in by_tenant.items() if len(keys - {UNALLOCATED})>1]
    check('source_row_count',len(audit)==REFERENCE['billing_rows'])
    check('source_ordinal_uniqueness',len(set(ordinals))==len(ordinals))
    check('source_ordinal_not_warehouse_key',all(r['NotWarehouseSpendID'].startswith('YES_') for r in audit))
    check('cost_center_dim_count',len(centers)==REFERENCE['dim_members'])
    check('candidate_scope_count',len(proposals)==REFERENCE['candidate_scopes'])
    check('unique_cost_center_keys',len(centerkeys)==len(set(centerkeys)))
    check('all_proposals_have_dimension',all(r['CostCenterKey'] in centerkeys for r in proposals))
    check('all_source_records_mapped',all(r['CostCenterKey'] in centerkeys for r in audit))
    check('unallocated_row_count',len(unalloc)==REFERENCE['unallocated_rows'])
    check('unallocated_not_approved',not center_approved(next(c for c in centers if c['CostCenterKey']==UNALLOCATED)))
    check('unallocated_cost_total',val(unalloc,'SourceBilledCostUSD')==REFERENCE['unallocated_billed'])
    check('full_billed_reconciliation',val(audit,'SourceBilledCostUSD')==REFERENCE['billed'])
    check('full_effective_reconciliation',val(audit,'SourceEffectiveCostUSD')==REFERENCE['effective'])
    check('no_production_approvals',not any(center_approved(c) for c in centers))
    check('no_production_grants',len(grants)==0)
    check('no_unapproved_default_visibility',not visible_audit('unknown@example.invalid',centers,grants,audit,as_of))
    check('multi_team_tenants_detected',len(multi_team_tenants)==5)
    check('all_15_scopes_have_rows',all(int(r['SourceRecordCount'])>0 for r in proposals if 'SourceRecordCount' in r))
    # Synthetic test fixtures never overwrite the unapproved source files.
    tenant=sorted(multi_team_tenants)[0]
    options=sorted(x for x in by_tenant[tenant] if x!=UNALLOCATED)
    a,b=options[0],options[1]
    c=next(x for x in sorted(centerkeys) if x not in {a,b,UNALLOCATED})
    check('same_tenant_multi_team_test_fixture',len(options)>=2)
    sandbox=[dict(x) for x in centers]
    for entry in sandbox:
        if entry['CostCenterKey'] in {a,b,c}:
            entry.update(IsProductionApproved='TRUE',ApprovalStatus='APPROVED',ApprovedDepartment='TEST_ONLY')
    fake=[fake_grant('analyst@example.invalid',a),
          fake_grant('manager@example.invalid',a,'Department_Manager'),
          fake_grant('manager@example.invalid',b,'Department_Manager'),
          fake_grant('finance@example.invalid',a,'Finance_Executive'),
          fake_grant('finance@example.invalid',b,'Finance_Executive'),
          fake_grant('auditor@example.invalid',a,'Security_Auditor'),
          fake_grant('unallocated@example.invalid',UNALLOCATED),
          fake_grant('inactive@example.invalid',a,IsActive='FALSE'),
          fake_grant('pending@example.invalid',a,ApprovalStatus='PENDING'),
          fake_grant('expired@example.invalid',a,ExpiresOn='2026-12-01'),
          fake_grant('future@example.invalid',a,ApprovedOn='2026-12-20'),
          fake_grant('self@example.invalid',a,Approver='self@example.invalid'),
          fake_grant('blankapprover@example.invalid',a,Approver=''),
          fake_grant('malformed@example.invalid',a,ExpiresOn='not-a-date'),
          fake_grant('unapproved@example.invalid',next(x for x in centerkeys if x not in {a,b,c,UNALLOCATED})),
          fake_grant('paststart@example.invalid',a,ApprovedOn='2027-01-01',ExpiresOn='2026-01-01')]
    cases=[
        ('analyst@example.invalid',{a},'one team only'),
        ('ANALYST@EXAMPLE.INVALID',{a},'UPN case-insensitive'),
        ('manager@example.invalid',{a,b},'manager with explicit two-team grants'),
        ('finance@example.invalid',{a,b},'finance has no implicit third-team bypass'),
        ('auditor@example.invalid',set(),'auditor no financial access'),
        ('unallocated@example.invalid',set(),'unallocated always hidden'),
        ('inactive@example.invalid',set(),'inactive access denied'),
        ('pending@example.invalid',set(),'pending grant denied'),
        ('expired@example.invalid',set(),'expired grant denied'),
        ('future@example.invalid',set(),'future-dated grant denied'),
        ('self@example.invalid',set(),'self-approved grant denied'),
        ('blankapprover@example.invalid',set(),'missing approver denied'),
        ('malformed@example.invalid',set(),'malformed expiry denied'),
        ('unapproved@example.invalid',set(),'unapproved center denied'),
        ('paststart@example.invalid',set(),'invalid date window denied'),
        ('stranger@example.invalid',set(),'nonlisted principal denied'),
        ('',set(),'missing UPN denied'),
        ('analyst@example.invalid',{a},'same tenant other-team cost isolated'),
        ('manager@example.invalid',{a,b},'no cross-tenant scope leak'),
        ('finance@example.invalid',{a,b},'no executive implicit access'),
    ]
    results=[]
    for idx,(principal,expected,description) in enumerate(cases,1):
        observed=visible_keys(principal,sandbox,fake,as_of)
        filtered=visible_audit(principal,sandbox,fake,audit,as_of)
        visible_centers={r['CostCenterKey'] for r in filtered}
        allowed=observed==expected and visible_centers.issubset(expected)
        if 'same tenant other-team' in description: allowed=allowed and b not in observed
        if 'no cross-tenant' in description: allowed=allowed and c not in observed
        if 'no executive implicit' in description: allowed=allowed and c not in observed
        label=f'sim_{idx:02d}_{description.replace(" ", "_")}'
        check(label,allowed)
        results.append(dict(TestId=f'D4-{idx:02}',Category='SIMULATED_RLS',Principal=normalize_upn(principal),
                            Scenario=description,ExpectedCostCenters=';'.join(sorted(expected)),
                            ObservedCostCenters=';'.join(sorted(observed)),
                            VisibleRows=len(filtered),VisibleBilledCostUSD=str(val(filtered,'SourceBilledCostUSD')),
                            VisibleEffectiveCostUSD=str(val(filtered,'SourceEffectiveCostUSD')),
                            Status='PASS' if allowed else 'FAIL',EvidenceType='LOCAL_SYNTHETIC_ONLY'))
    check('real_no_access_even_under_synthetic_grants',
          not any(center_approved(x) for x in centers)
          and not visible_audit('analyst@example.invalid',centers,fake,audit,as_of))
    check('synthetic_fixtures_isolated',all(g['UPN'].endswith('@example.invalid') for g in fake))
    check('total_covered_plus_unallocated',
          val([r for r in audit if r['CostCenterKey']!=UNALLOCATED],'SourceBilledCostUSD')+
          val(unalloc,'SourceBilledCostUSD') ==REFERENCE['billed'])
    out.mkdir(parents=True,exist_ok=True)
    write_csv(out/'day4_offline_security_acceptance.csv',
              ['TestId','Category','Principal','Scenario','ExpectedCostCenters','ObservedCostCenters','VisibleRows','VisibleBilledCostUSD',
               'VisibleEffectiveCostUSD','Status','EvidenceType'],results)
    write_csv(out/'day4_test_scope_coverage.csv',
              ['CostCenterKey','RecordCount','BilledCostUSD','EffectiveCostUSD','Status'],[
                  {'CostCenterKey':key,'RecordCount':len(by),
                   'BilledCostUSD':f'{val(by,"SourceBilledCostUSD"):.2f}',
                   'EffectiveCostUSD':f'{val(by,"SourceEffectiveCostUSD"):.2f}',
                   'Status':'PENDING_APPROVAL' if key!=UNALLOCATED else 'RESTRICTED_UNALLOCATED'}
                  for key,by in sorted(((key,[x for x in audit if x['CostCenterKey']==key]) for key in centerkeys),key=lambda p:p[0])])
    record={
      'task':'Week 4 Day 4 offline security acceptance and Power BI integration preparation',
      'snapshot_date':as_of.isoformat(),
      'source_rows':len(audit),
      'candidate_cost_centers':len(proposals),
      'unapproved_dimension_members':len(centers),
      'pending_allocation_rows':len(unalloc),
      'pending_allocation_billed_usd':str(val(unalloc,'SourceBilledCostUSD')),
      'all_billed_usd':str(val(audit,'SourceBilledCostUSD')),
      'all_effective_usd':str(val(audit,'SourceEffectiveCostUSD')),
      'multi_team_tenant_scopes':len(multi_team_tenants),
      'security_design_checks':len(checks)-len(results),
      'synthetic_authorization_scenarios':len(results),
      'local_checks_total':len(checks),
      'local_checks_passed':sum(checks.values()),
      'validation_status':'PASS' if all(checks.values()) else 'FAIL',
      'real_cost_center_approvals':0,'real_user_grants':len(grants),
      'power_bi_live_RLS_deployed':False,'power_bi_viewer_tests_executed':False,
      'gitika_PBIX_modified':False,'mysql_live_tests_executed':False,
      'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in sorted(data.glob('*.csv'))},
      'caveats':['Local record ordinal is not MySQL Spend_ID',
                 'All positive-access demonstrations are synthetic and not for production',
                 'RLS-filtered fact must replace unrestricted fact/aggregation sources for scoped viewers',
                 'Forecast and alert outputs lack approved cost-center attribution',
                 'A passing local simulation does not establish Power BI service enforcement']
    }
    (out/'day4_validation_summary.json').write_text(json.dumps(record,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    return record


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--as-of',type=date.fromisoformat,default=AS_OF)
    args=parser.parse_args()
    print(json.dumps(run(args.root,args.as_of),indent=2))

if __name__=='__main__': main()
