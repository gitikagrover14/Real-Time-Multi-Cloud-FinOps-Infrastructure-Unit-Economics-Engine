#!/usr/bin/env python3
"""Week 4 Day 1: profile FOCUS data and create PROPOSED security mappings.

This produces NO live RBAC assignments or Power BI security roles. It never grants
access to real identities. The team/tenant derived cost centers are candidates
requiring approval from a legitimate business data owner.

Usage:
  python scripts/taeyun_week4_day1_rls_readiness.py \
     --input data/taeyun/week4/focus_cleaned_2026-q3.csv \
     --output outputs/taeyun/week4
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

EXPECTED_FIELDS = [
    'BillingAccountId','SubAccountId','ProviderName','InvoiceIssuerName',
    'ServiceCategory','ServiceName','RegionId','ChargeCategory','ChargeFrequency',
    'ChargePeriodStart','ChargePeriodEnd','BillingPeriodStart','BillingPeriodEnd',
    'BillingCurrency','ListCost','ContractedCost','BilledCost','EffectiveCost',
    'PricingQuantity','PricingUnit','CommitmentDiscountId',
    'CommitmentDiscountCategory','CommitmentDiscountStatus','ResourceId','Tags','x_Credits'
]
BLOCKED = 'CC_UNALLOCATED'
MONEY_FIELDS = ('ListCost','ContractedCost','BilledCost','EffectiveCost')


def normal(s: str | None) -> str:
    return (s or '').strip().lower()


def cost_center_key(provider: str, billing_id: str, sub_id: str, team: str | None) -> str:
    """Stable key for one provider+account+subaccount+tagged team scope.

    This is an identifier, not encryption. A tagged row is always a proposed
    allocation; approval of cost-center ownership occurs out-of-band.
    """
    if not normal(team):
        return BLOCKED
    parts = [normal(provider), normal(billing_id), normal(sub_id), normal(team)]
    if any('|' in x for x in parts):
        raise ValueError('Unsafe delimiter in source identifier')
    material = '|'.join(parts).encode('utf-8')
    return 'CC_' + hashlib.sha256(material).hexdigest()[:12].upper()


def parse_team_tags(value: str):
    if not value or not value.strip():
        return None, None, 'MISSING'
    try:
        obj = json.loads(value)
    except (ValueError, TypeError):
        return None, None, 'INVALID_JSON'
    if not isinstance(obj, dict):
        return None, None, 'INVALID_TYPE'
    team = obj.get('team')
    env = obj.get('env')
    if not isinstance(team, str) or not normal(team):
        return None, normal(env) or None, 'MISSING_TEAM'
    if not isinstance(env, str) or not normal(env):
        return normal(team), None, 'MISSING_ENV'
    return normal(team), normal(env), 'VALID'


def money(value: str) -> Decimal:
    try:
        return Decimal((value or '').strip() or '0')
    except InvalidOperation as exc:
        raise ValueError(f'Invalid monetary amount: {value!r}') from exc


def write_csv(path: Path, fields: list[str], rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def fmt_decimal(value: Decimal) -> str:
    return f'{value.quantize(Decimal("0.01")):.2f}'


def review(source: Path, destination: Path):
    with source.open('r', newline='', encoding='utf-8-sig') as f:
        rd = csv.DictReader(f)
        if rd.fieldnames != EXPECTED_FIELDS:
            raise ValueError(f'Expected the 26 original FOCUS fields; got {rd.fieldnames}')
        rows = list(rd)
    if not rows:
        raise ValueError('Empty billing file')

    centers = defaultdict(lambda: {'Count': 0, 'Billed': Decimal(0), 'Effective': Decimal(0)})
    combinations = set()
    bad = []
    statuses = Counter()
    teams = Counter()
    providers = Counter()
    tenancies = set()
    environments = Counter()
    all_costs = {m: Decimal(0) for m in MONEY_FIELDS}
    seen_record_encodings = Counter()
    exceptional_groups = set()
    mixed_tenant_teams = defaultdict(set)
    for ordinal, row in enumerate(rows, start=2):  # CSV line index incl. header
        team, environment, state = parse_team_tags(row['Tags'])
        cc = cost_center_key(row['ProviderName'], row['BillingAccountId'], row['SubAccountId'], team)
        scope = (row['ProviderName'].strip(), row['BillingAccountId'].strip(),
                 row['SubAccountId'].strip(), team or '')
        combinations.add(scope)
        tenancies.add(scope[:3])
        mixed_tenant_teams[scope[:3]].add(team) if team else None
        providers[row['ProviderName']] += 1
        statuses[state] += 1
        if team:
            teams[team] += 1
        if environment:
            environments[environment] += 1
        key = (cc, *scope)
        info = centers[key]
        info['Count'] += 1
        for m in MONEY_FIELDS:
            all_costs[m] += money(row[m])
        info['Billed'] += money(row['BilledCost'])
        info['Effective'] += money(row['EffectiveCost'])
        seen_record_encodings[tuple(row[c] for c in EXPECTED_FIELDS)] += 1
        if state != 'VALID':
            exceptional_groups.add(scope)
            bad.append({
                'SourceLineNumber': ordinal, 'ProviderName': row['ProviderName'],
                'BillingAccountId': row['BillingAccountId'],
                'SubAccountId': row['SubAccountId'],
                'ChargeCategory': row['ChargeCategory'],
                'ServiceName': row['ServiceName'],
                'BilledCost': row['BilledCost'],
                'EffectiveCost': row['EffectiveCost'],
                'TagStatus': state,
                'CostCenterKey': BLOCKED,
                'Action': 'DENY_ACCESS_PENDING_BUSINESS_ALLOCATION_REVIEW'
            })

    cc_rows = []
    for (cc, provider, billing, sub, team), x in sorted(centers.items()):
        cc_rows.append({
            'CostCenterKey': cc,
            'ProviderName': provider,
            'BillingAccountId': billing,
            'SubAccountId': sub,
            'TeamTag': team,
            'ProposedDepartment': 'UNCONFIRMED',
            'OwnershipStatus': ('BLOCKED_UNALLOCATED' if cc == BLOCKED else 'PROPOSED_NOT_APPROVED'),
            'Records': x['Count'],
            'BilledCostUSD': fmt_decimal(x['Billed']),
            'EffectiveCostUSD': fmt_decimal(x['Effective']),
            'OwnerApprovalRequired': 'YES',
        })

    unalloc = [x for x in cc_rows if x['CostCenterKey'] == BLOCKED]
    valid = [x for x in cc_rows if x['CostCenterKey'] != BLOCKED]
    all_keys = {x['CostCenterKey'] for x in cc_rows}
    # Strictly no grant allocations in the exported production template.
    access_fields = ['UPN','CostCenterKey','BusinessRole','ApprovalStatus','IsActive','Approver','ApprovedOn','ExpiresOn']
    write_csv(destination/'day1_user_cost_center_access_TEMPLATE.csv', access_fields, [])
    write_csv(destination/'day1_candidate_cost_center_mappings.csv', [
        'CostCenterKey','ProviderName','BillingAccountId','SubAccountId','TeamTag',
        'ProposedDepartment','OwnershipStatus','Records','BilledCostUSD',
        'EffectiveCostUSD','OwnerApprovalRequired'], cc_rows)
    # A *separate* unique dimension is needed: the scope-mapping CSV above
    # deliberately has multiple source scopes with the shared deny-only key.
    unique_dim = []
    unique_centers = sorted({x['CostCenterKey'] for x in cc_rows})
    for key in unique_centers:
        unique_dim.append({
            'CostCenterKey': key,
            'CostCenterLabel': ('Unallocated / pending Finance review' if key == BLOCKED else 'Proposed center ' + key),
            'ApprovalStatus': ('BLOCKED' if key == BLOCKED else 'PENDING'),
            'IsProductionApproved': 'FALSE',
        })
    write_csv(destination/'day1_dim_cost_center_unique.csv',
              ['CostCenterKey','CostCenterLabel','ApprovalStatus','IsProductionApproved'],unique_dim)
    write_csv(destination/'day1_unattributed_charge_exceptions.csv',
              ['SourceLineNumber','ProviderName','BillingAccountId','SubAccountId',
               'ChargeCategory','ServiceName','BilledCost','EffectiveCost','TagStatus',
               'CostCenterKey','Action'], bad)
    roles = [
        {'BusinessRole':'CostCenter_Analyst','AccessScope':'One or more explicitly approved CostCenterKey(s)',
         'UnallocatedAccess':'NO','Approval':'Department owner and Finance data owner',
         'WorkspaceRole':'Viewer only','LiveProvisioned':'NO'},
        {'BusinessRole':'Department_Manager','AccessScope':'Approved set of departmental CostCenterKey(s)',
         'UnallocatedAccess':'NO','Approval':'Finance data owner',
         'WorkspaceRole':'Viewer only','LiveProvisioned':'NO'},
        {'BusinessRole':'Finance_Executive','AccessScope':'Approved enterprise-wide visible cost centers',
         'UnallocatedAccess':'Separate explicit approval only','Approval':'Finance data owner + security owner',
         'WorkspaceRole':'Viewer only (unless separately designated workspace admin)','LiveProvisioned':'NO'},
        {'BusinessRole':'Security_Auditor','AccessScope':'Security metadata/tests; no financial facts by default',
         'UnallocatedAccess':'NO','Approval':'Security owner',
         'WorkspaceRole':'Viewer only for dedicated audit artifact','LiveProvisioned':'NO'},
    ]
    write_csv(destination/'day1_proposed_rbac_role_matrix.csv',
              ['BusinessRole','AccessScope','UnallocatedAccess','Approval','WorkspaceRole','LiveProvisioned'], roles)
    cases = [
        ('T01','Unknown UPN','No entitlement','DENY','Default deny'),
        ('T02','Approved analyst','Assigned tenant+team scope','ALLOW','Exact center match only'),
        ('T03','Approved analyst','Different team in same tenant','DENY','Tenant-only filter insufficient'),
        ('T04','Approved analyst','Same team in another tenant','DENY','Scope includes tenant'),
        ('T05','Inactive assignment','Any center','DENY','Inactive overrides mapping'),
        ('T06','Pending assignment','Any center','DENY','Approval is required'),
        ('T07','Approved manager','Two approved centers','ALLOW','Multiple grants union'),
        ('T08','Unallocated charge','Standard analyst or manager','DENY','Finance review required'),
        ('T09','Approved finance executive','Unallocated charge','PENDING','Requires explicit, separate permission'),
        ('T10','Dashboard viewer','Historical fact filtered but totals from separate forecast CSV','DENY','Separate model/table needs RLS or admin-only access'),
        ('T11','Workspace Contributor','RLS-only protection assumed','FAIL','Power BI RLS bypass risk; Viewer required'),
        ('T12','Unauthorized user','Access through drill-through/export/Build','DENY','Test every channel'),
    ]
    write_csv(destination/'day1_rls_acceptance_test_matrix.csv',
              ['TestId','PrincipalScenario','RequestedAccess','Expected','ControlPurpose'],
              [dict(zip(['TestId','PrincipalScenario','RequestedAccess','Expected','ControlPurpose'],x)) for x in cases])

    duplicates = sum(n-1 for n in seen_record_encodings.values() if n>1)
    unalloc_billed = sum((x['Billed'] for (key,*_),x in centers.items() if key==BLOCKED), Decimal(0))
    unalloc_effective = sum((x['Effective'] for (key,*_),x in centers.items() if key==BLOCKED), Decimal(0))
    profile = {
        'source_file':source.name,
        'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'source_columns':len(EXPECTED_FIELDS),
        'source_rows':len(rows),
        'exact_duplicate_rows':duplicates,
        'provider_record_counts':dict(sorted(providers.items())),
        'distinct_tenant_scopes':len(tenancies),
        'distinct_team_tags':len(teams),
        'team_tag_counts':dict(sorted(teams.items())),
        'environment_tag_counts':dict(sorted(environments.items())),
        'tag_status_counts':dict(sorted(statuses.items())),
        'missing_subaccount_rows':sum(1 for r in rows if not r['SubAccountId'].strip()),
        'distinct_source_tenant_team_scopes_including_untagged':len(combinations),
        'proposed_tagged_cost_center_scopes':len(valid),
        'unique_cost_center_dimension_members_including_unallocated':len(unique_dim),
        'blocked_unallocated_source_scopes':len(unalloc),
        'unallocated_records':len(bad),
        'unallocated_billed_cost_usd':fmt_decimal(unalloc_billed),
        'unallocated_effective_cost_usd':fmt_decimal(unalloc_effective),
        'mixed_team_tenant_scopes':sum(len(v)>1 for v in mixed_tenant_teams.values()),
        'cost_totals_usd':{k:fmt_decimal(v) for k,v in all_costs.items()},
        'covered_by_generated_mapping':sum(int(x['Records']) for x in cc_rows),
        'mapping_keys_unique_per_tagged_scope':len({x['CostCenterKey'] for x in valid})==len(valid),
        'source_currency_values':sorted({x['BillingCurrency'] for x in rows}),
        'all_generated_access_grants':0,
        'access_policy_status':'PROPOSED_ONLY_NOT_DEPLOYED',
        'owner_approval_status':'PENDING',
        'evidence':'local CSV inspection; Gitika live Power BI/MySQL access not tested',
        'schema_note':'The team tag is not an authoritative department/cost-center mapping.'
    }
    assert len(rows) == profile['covered_by_generated_mapping'], 'Missing rows in candidate map'
    assert profile['mapping_keys_unique_per_tagged_scope'], 'Hash collision in tagged scope keys'
    assert len(valid) + len(unalloc) == len(cc_rows)
    assert len(bad) == sum(v for k,v in statuses.items() if k != 'VALID')
    destination.mkdir(parents=True,exist_ok=True)
    (destination/'day1_security_readiness_profile.json').write_text(
        json.dumps(profile,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    return profile


def mock_authorized(upn: str, cost_center: str, grants: list[dict]) -> bool:
    """Pure local *simulation*, not Power BI authorization."""
    return bool(upn and any(
        normal(g.get('UPN')) == normal(upn)
        and g.get('CostCenterKey') == cost_center
        and g.get('ApprovalStatus') == 'APPROVED'
        and str(g.get('IsActive')).upper() == 'TRUE'
        and (cost_center != BLOCKED or g.get('BusinessRole') == 'Finance_Executive')
        for g in grants
    ))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    args=p.parse_args()
    profile=review(args.input,args.output)
    print(json.dumps({
        'rows':profile['source_rows'],
        'tagged_cost_center_scopes':profile['proposed_tagged_cost_center_scopes'],
        'unallocated_records':profile['unallocated_records'],
        'exact_duplicates':profile['exact_duplicate_rows'],
        'total_billed_usd':profile['cost_totals_usd']['BilledCost'],
        'status':profile['access_policy_status']
    },indent=2))


if __name__=='__main__':
    main()
