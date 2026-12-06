#!/usr/bin/env python3
"""Local Day 1 security design tests (NOT live Power BI RLS tests)."""
import csv
import json
import tempfile
import unittest
from pathlib import Path
from taeyun_week4_day1_rls_readiness import (
    BLOCKED, cost_center_key, mock_authorized, parse_team_tags, review
)

SOURCE=Path(__file__).resolve().parents[1]/'data/taeyun/week4/focus_cleaned_2026-q3.csv'


class SecurityDay1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.out=Path(cls.tmp.name)
        cls.profile=review(SOURCE,cls.out)
        with (cls.out/'day1_candidate_cost_center_mappings.csv').open(newline='',encoding='utf-8') as f:
            cls.mapping=list(csv.DictReader(f))
        cls.centers=[r for r in cls.mapping if r['CostCenterKey']!=BLOCKED]
        cls.cc1=cost_center_key('AWS','100000000000','100000000101','checkout')
        cls.cc2=cost_center_key('AWS','100000000000','100000000101','platform')
        cls.cc3=cost_center_key('AWS','100000000000','100000000103','checkout')
        cls.grants=[{'UPN':'analyst@example.invalid','CostCenterKey':cls.cc1,
                     'BusinessRole':'CostCenter_Analyst','ApprovalStatus':'APPROVED','IsActive':'TRUE'},
                    {'UPN':'manager@example.invalid','CostCenterKey':cls.cc1,
                     'BusinessRole':'Department_Manager','ApprovalStatus':'APPROVED','IsActive':'TRUE'},
                    {'UPN':'manager@example.invalid','CostCenterKey':cls.cc2,
                     'BusinessRole':'Department_Manager','ApprovalStatus':'APPROVED','IsActive':'TRUE'},
                    {'UPN':'reviewer@example.invalid','CostCenterKey':BLOCKED,
                     'BusinessRole':'Finance_Executive','ApprovalStatus':'PENDING','IsActive':'TRUE'}]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_record_count(self):self.assertEqual(self.profile['source_rows'],4433)
    def test_source_field_count(self):self.assertEqual(self.profile['source_columns'],26)
    def test_financial_totals(self):self.assertEqual(self.profile['cost_totals_usd']['BilledCost'],'332678.83')
    def test_effective_totals(self):self.assertEqual(self.profile['cost_totals_usd']['EffectiveCost'],'213887.47')
    def test_no_duplicates(self):self.assertEqual(self.profile['exact_duplicate_rows'],0)
    def test_eight_teams(self):self.assertEqual(self.profile['distinct_team_tags'],8)
    def test_multi_team_tenants(self):self.assertGreater(self.profile['mixed_team_tenant_scopes'],0)
    def test_missing_tag_rows(self):self.assertEqual(self.profile['unallocated_records'],10)
    def test_candidate_center_keys_unique(self):self.assertEqual(len(set(x['CostCenterKey'] for x in self.centers)),len(self.centers))
    def test_no_real_grants(self):
        with (self.out/'day1_user_cost_center_access_TEMPLATE.csv').open(newline='',encoding='utf-8') as f:
            self.assertEqual(len(list(csv.DictReader(f))),0)
    def test_unknown_user_is_denied(self):self.assertFalse(mock_authorized('unknown@example.invalid',self.cc1,self.grants))
    def test_case_insensitive_user_identity(self):self.assertTrue(mock_authorized('ANALYST@EXAMPLE.INVALID',self.cc1,self.grants))
    def test_analyst_allowed_center(self):self.assertTrue(mock_authorized('analyst@example.invalid',self.cc1,self.grants))
    def test_other_team_same_tenant_denied(self):self.assertFalse(mock_authorized('analyst@example.invalid',self.cc2,self.grants))
    def test_same_team_other_tenant_denied(self):self.assertFalse(mock_authorized('analyst@example.invalid',self.cc3,self.grants))
    def test_manager_multiple_centers(self):
        self.assertTrue(mock_authorized('manager@example.invalid',self.cc1,self.grants))
        self.assertTrue(mock_authorized('manager@example.invalid',self.cc2,self.grants))
    def test_unallocated_denied_by_default(self):self.assertFalse(mock_authorized('analyst@example.invalid',BLOCKED,self.grants))
    def test_unallocated_pending_denied(self):self.assertFalse(mock_authorized('reviewer@example.invalid',BLOCKED,self.grants))
    def test_unallocated_explicit_finance(self):
        grants=self.grants+[{'UPN':'fin@example.invalid','CostCenterKey':BLOCKED,
                              'BusinessRole':'Finance_Executive','ApprovalStatus':'APPROVED','IsActive':'TRUE'}]
        self.assertTrue(mock_authorized('fin@example.invalid',BLOCKED,grants))
    def test_approved_non_finance_cannot_see_unallocated(self):
        grants=self.grants+[{'UPN':'fake@example.invalid','CostCenterKey':BLOCKED,
                              'BusinessRole':'CostCenter_Analyst','ApprovalStatus':'APPROVED','IsActive':'TRUE'}]
        self.assertFalse(mock_authorized('fake@example.invalid',BLOCKED,grants))
    def test_inactive_denied(self):
        grants=[dict(self.grants[0],IsActive='FALSE')]
        self.assertFalse(mock_authorized('analyst@example.invalid',self.cc1,grants))
    def test_pending_denied(self):
        grants=[dict(self.grants[0],ApprovalStatus='PENDING')]
        self.assertFalse(mock_authorized('analyst@example.invalid',self.cc1,grants))
    def test_costcenter_same_team_different_tenants_differs(self):self.assertNotEqual(self.cc1,self.cc3)
    def test_no_tag_blocked(self):self.assertEqual(cost_center_key('AWS','a','b',None),BLOCKED)
    def test_tags_parse(self):self.assertEqual(parse_team_tags('{"team":"web","env":"prod"}'),('web','prod','VALID'))
    def test_invalid_tags_block(self):self.assertEqual(parse_team_tags('{invalid')[2],'INVALID_JSON')
    def test_center_record_reconciliation(self):self.assertEqual(sum(int(x['Records']) for x in self.mapping),4433)
    def test_exception_csv_rows(self):
        with (self.out/'day1_unattributed_charge_exceptions.csv').open(newline='',encoding='utf-8') as f:
            self.assertEqual(len(list(csv.DictReader(f))),10)
    def test_roles_not_live(self):
        with (self.out/'day1_proposed_rbac_role_matrix.csv').open(newline='',encoding='utf-8') as f:
            self.assertTrue(all(x['LiveProvisioned']=='NO' for x in csv.DictReader(f)))


if __name__=='__main__':unittest.main(verbosity=2)
