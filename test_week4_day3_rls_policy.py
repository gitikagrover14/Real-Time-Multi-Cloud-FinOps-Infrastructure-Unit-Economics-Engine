"""Local offline security regression tests, NOT Power BI live RLS certification."""
from __future__ import annotations

import csv
import json
import sys
from copy import deepcopy
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from taeyun_week4_day3_security_engine import (  # noqa: E402
    UNALLOCATED,approved_center,approved_grant,demonstration,load_csv,
    make_grant,money,run,summary,visible_keys,visible_records
)


@pytest.fixture(scope='module')
def dataset():
    p=ROOT/'inputs/taeyun/week4'
    centers=load_csv(p/'day2_dim_cost_center_UNAPPROVED.csv',{'CostCenterKey','IsProductionApproved','ApprovalStatus','ApprovedDepartment'})
    rows=load_csv(p/'day2_billing_row_mapping_AUDIT_ONLY.csv',{'CostCenterKey','SourceBilledCostUSD','SourceEffectiveCostUSD','LocalSourceRowOrdinal'})
    grants=load_csv(p/'day2_user_cost_center_access_EMPTY_TEMPLATE.csv',{'UPN','CostCenterKey','ApprovalStatus'})
    return centers,rows,grants


def test_source_count(dataset):assert len(dataset[1])==4433

def test_source_all_cost_centers_mapped(dataset):assert {r['CostCenterKey'] for r in dataset[1]}<={c['CostCenterKey'] for c in dataset[0]}

def test_no_duplicate_dim_keys(dataset):assert len({c['CostCenterKey'] for c in dataset[0]})==len(dataset[0])

def test_candidate_count(dataset):assert len(dataset[0])==16

def test_unallocated_row_count(dataset):assert sum(r['CostCenterKey']==UNALLOCATED for r in dataset[1])==10

def test_source_billed_total(dataset):assert money(dataset[1],'SourceBilledCostUSD')==Decimal('332678.83')

def test_source_effective_total(dataset):assert money(dataset[1],'SourceEffectiveCostUSD')==Decimal('213887.47')

def test_no_production_centers(dataset):assert not any(approved_center(c) for c in dataset[0])

def test_no_real_grants(dataset):assert dataset[2]==[]

def test_default_denial(dataset):assert visible_records('analyst@example.invalid',dataset[0],dataset[2],dataset[1])==[]


def test_unallocated_denial_even_in_demo(dataset):
    d,g,_=demonstration(dataset[0],dataset[1]);
    assert UNALLOCATED not in visible_keys('blocked@example.invalid',d,g)


def test_tampered_unallocated_approval_denied(dataset):
    d,g,_=demonstration(dataset[0],dataset[1]);
    for c in d:
        if c['CostCenterKey']==UNALLOCATED:
            c.update(IsProductionApproved='TRUE',ApprovalStatus='APPROVED',ApprovedDepartment='BAD_DEMO')
    assert not visible_keys('blocked@example.invalid',d,g)


def test_manager_two_center_union(dataset):
    d,g,_=demonstration(dataset[0],dataset[1]);
    assert len(visible_keys('manager@example.invalid',d,g))==2


def test_finance_no_automatic_access(dataset):
    d,_,_=demonstration(dataset[0],dataset[1]);
    assert visible_keys('finance@example.invalid',d,[])==set()


def test_security_auditor_no_spend(dataset):
    d,g,_=demonstration(dataset[0],dataset[1]);
    assert visible_records('auditor@example.invalid',d,g,dataset[1])==[]


def test_cross_team_denial(dataset):
    d,g,_=demonstration(dataset[0],dataset[1]);
    rows=visible_records('analyst@example.invalid',d,g,dataset[1]);
    allowed=visible_keys('analyst@example.invalid',d,g)
    assert len(allowed)==1 and rows and all(r['CostCenterKey'] in allowed for r in rows)
    assert len(rows)<len(dataset[1])


def test_real_source_test_cases_all_pass(dataset):
    d,g,cases=demonstration(dataset[0],dataset[1]);
    assert len(cases)==16 and all(z['pass_test'] for z in cases)


@pytest.mark.parametrize('bad_patch',[
    {'IsActive':'FALSE'},
    {'ApprovalStatus':'PENDING'},
    {'Approver':''},
    {'Approver':'user@example.invalid'},
    {'ApprovedOn':''},
    {'ApprovedOn':'2026-12-10'},
    {'ApprovedOn':'gibberish'},
    {'ExpiresOn':'2026-12-08'},
    {'ExpiresOn':'not-date'},
    {'BusinessRole':'Security_Auditor'},
    {'BusinessRole':'NotARealRole'},
    {'UPN':'stranger@example.invalid'},
    {'CostCenterKey':''},
    {'IsActive':'not true'},
])
def test_invalid_grants_deny(bad_patch):
    g=make_grant('user@example.invalid','CC_TEST_DEMO',**bad_patch)
    assert not approved_grant(g,'user@example.invalid',date(2026,12,9))


@pytest.mark.parametrize('role',['CostCenter_Analyst','Department_Manager','Finance_Executive'])
def test_valid_financial_roles(role):
    g=make_grant('user@example.invalid','CC_TEST_DEMO',role)
    assert approved_grant(g,'user@example.invalid',date(2026,12,9))


def test_access_expiration_inclusive():
    g=make_grant('user@example.invalid','CC_TEST_DEMO',ExpiresOn='2026-12-09')
    assert approved_grant(g,'user@example.invalid',date(2026,12,9))
    assert not approved_grant(g,'user@example.invalid',date(2026,12,10))


def test_case_insensitive_user_identity():
    g=make_grant('User@Example.Invalid','CC_TEST_DEMO')
    assert approved_grant(g,'USER@EXAMPLE.INVALID',date(2026,12,9))


def test_future_approved_center_denied_without_grant(dataset):
    d=deepcopy(dataset[0]);first=next(c for c in d if c['CostCenterKey']!=UNALLOCATED)
    first.update(IsProductionApproved='TRUE',ApprovalStatus='APPROVED',ApprovedDepartment='DEMO_ONLY')
    assert not visible_keys('somebody@example.invalid',d,[],date(2026,12,9))


def test_unapproved_cost_center_denied_even_with_grant(dataset):
    c=next(x for x in dataset[0] if x['CostCenterKey']!=UNALLOCATED)
    g=make_grant('user@example.invalid',c['CostCenterKey'])
    assert visible_keys('user@example.invalid',dataset[0],[g])==set()


def test_wrong_department_approval_status_denied():
    c={'CostCenterKey':'CC_TEST_DEMO','IsProductionApproved':'TRUE','ApprovalStatus':'PENDING','ApprovedDepartment':'Demo'}
    assert not approved_center(c)


def test_blank_department_denied():
    c={'CostCenterKey':'CC_TEST_DEMO','IsProductionApproved':'TRUE','ApprovalStatus':'APPROVED','ApprovedDepartment':''}
    assert not approved_center(c)


def test_run_output_retains_approvals_zero(dataset):
    report=run(ROOT)
    assert report['approved_production_cost_centers']==0
    assert report['production_user_grants']==0
    assert report['production_access_visible_rows']==0
    assert report['offline_demo_passed']==16


def test_demonstration_identities_never_real(dataset):
    _,demo,_=demonstration(dataset[0],dataset[1])
    assert demo and all(x['UPN'].endswith('@example.invalid') for x in demo)


def test_read_only_inputs_not_modified(dataset):
    assert all(c['IsProductionApproved']=='FALSE' for c in dataset[0])


def test_policy_no_permissive_finance_rule():
    text=(ROOT/'powerbi/week4_day3_dynamic_rls_ROLE_FILTER.dax').read_text(encoding='utf-8')
    assert 'USERPRINCIPALNAME()' in text
    assert 'CC_UNALLOCATED' in text
    assert 'Finance_Executive' in text
    assert 'Security_Auditor' not in text
    assert 'IsProductionApproved' in text


def test_results_json_reports_no_live_deployment():
    p=ROOT/'outputs/taeyun/week4/day3_rls_policy_validation.json'
    a=json.loads(p.read_text(encoding='utf-8'))
    assert a['power_bi_role_deployed'] is False
    assert a['power_bi_viewer_tests_executed'] is False
