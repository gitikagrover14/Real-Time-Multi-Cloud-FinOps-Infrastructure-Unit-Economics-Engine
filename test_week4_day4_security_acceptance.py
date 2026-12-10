"""Day 4 regression suite. Positive access exists only in synthetic fixtures."""
import csv
import importlib.util
import json
from datetime import date
from pathlib import Path
import tempfile
import unittest
from shutil import copytree

ROOT=Path(__file__).resolve().parents[1]
MOD=ROOT/'scripts/taeyun_week4_day4_security_acceptance.py'
spec=importlib.util.spec_from_file_location('d4security',MOD)
app=importlib.util.module_from_spec(spec);spec.loader.exec_module(app)


class Day4SecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=ROOT/'inputs/taeyun/week4'
        cls.centers=app.load_csv(data/'day2_dim_cost_center_UNAPPROVED.csv',('CostCenterKey',))
        cls.grants=app.load_csv(data/'day2_user_cost_center_access_EMPTY_TEMPLATE.csv',('UPN','CostCenterKey'))
        cls.audit=app.load_csv(data/'day2_billing_row_mapping_AUDIT_ONLY.csv',('CostCenterKey',))
        cls.scopes=app.load_csv(data/'day2_scope_to_cost_center_PROPOSED.csv',('CostCenterKey',))
        cls.a,cls.b=[s['CostCenterKey'] for s in cls.scopes[:2]]
        cls.synthetic=[dict(x) for x in cls.centers]
        for c in cls.synthetic:
            if c['CostCenterKey'] in {cls.a,cls.b}:
                c.update(IsProductionApproved='TRUE',ApprovalStatus='APPROVED',ApprovedDepartment='TEST_ONLY')
        cls.ok_grant=app.fake_grant('authorized@example.invalid',cls.a)

    def test_initial_dataset_count(self):self.assertEqual(len(self.audit),4433)
    def test_total_billed(self):self.assertEqual(app.val(self.audit,'SourceBilledCostUSD'),app.REFERENCE['billed'])
    def test_total_effective(self):self.assertEqual(app.val(self.audit,'SourceEffectiveCostUSD'),app.REFERENCE['effective'])
    def test_ten_unallocated(self):self.assertEqual(sum(r['CostCenterKey']==app.UNALLOCATED for r in self.audit),10)
    def test_unallocated_billed(self):self.assertEqual(app.val([r for r in self.audit if r['CostCenterKey']==app.UNALLOCATED],'SourceBilledCostUSD'),app.REFERENCE['unallocated_billed'])
    def test_all_unapproved(self):self.assertFalse(any(app.center_approved(c) for c in self.centers))
    def test_empty_production_grants(self):self.assertEqual(len(self.grants),0)
    def test_default_deny(self):self.assertEqual(app.visible_keys('authorized@example.invalid',self.centers,self.grants,app.AS_OF),set())
    def test_synthetic_grants_do_not_approve_production(self):self.assertEqual(app.visible_keys('authorized@example.invalid',self.centers,[self.ok_grant],app.AS_OF),set())
    def test_approved_synthetic_grant(self):self.assertEqual(app.visible_keys('authorized@example.invalid',self.synthetic,[self.ok_grant],app.AS_OF),{self.a})
    def test_upn_normalization(self):self.assertEqual(app.visible_keys('AUTHORIZED@EXAMPLE.INVALID',self.synthetic,[self.ok_grant],app.AS_OF),{self.a})
    def test_unapproved_user_blocked(self):self.assertFalse(app.visible_keys('notlisted@example.invalid',self.synthetic,[self.ok_grant],app.AS_OF))
    def test_unapproved_center_blocked(self):
        c=next(x['CostCenterKey'] for x in self.centers if x['CostCenterKey'] not in {self.a,self.b,app.UNALLOCATED})
        self.assertFalse(app.visible_keys('authorized@example.invalid',self.synthetic,[app.fake_grant('authorized@example.invalid',c)],app.AS_OF))
    def test_unallocated_never_allowed(self):self.assertFalse(app.visible_keys('authorized@example.invalid',self.synthetic,[app.fake_grant('authorized@example.invalid',app.UNALLOCATED)],app.AS_OF))
    def test_department_manager_explicit_grants(self):
        gs=[app.fake_grant('manager@example.invalid',k,'Department_Manager') for k in (self.a,self.b)]
        self.assertEqual(app.visible_keys('manager@example.invalid',self.synthetic,gs,app.AS_OF),{self.a,self.b})
    def test_finance_no_implicit_access(self):
        gs=[app.fake_grant('finance@example.invalid',self.a,'Finance_Executive')]
        self.assertEqual(app.visible_keys('finance@example.invalid',self.synthetic,gs,app.AS_OF),{self.a})
    def test_auditor_denied(self):self.assertFalse(app.visible_keys('auditor@example.invalid',self.synthetic,[app.fake_grant('auditor@example.invalid',self.a,'Security_Auditor')],app.AS_OF))
    def test_inactive_denied(self):self.assertFalse(app.grant_valid(app.fake_grant('authorized@example.invalid',self.a,IsActive='FALSE'),'authorized@example.invalid',app.AS_OF))
    def test_pending_denied(self):self.assertFalse(app.grant_valid(app.fake_grant('authorized@example.invalid',self.a,ApprovalStatus='PENDING'),'authorized@example.invalid',app.AS_OF))
    def test_expired_denied(self):self.assertFalse(app.grant_valid(app.fake_grant('authorized@example.invalid',self.a,ExpiresOn='2026-12-01'),'authorized@example.invalid',app.AS_OF))
    def test_future_denied(self):self.assertFalse(app.grant_valid(app.fake_grant('authorized@example.invalid',self.a,ApprovedOn='2026-12-20'),'authorized@example.invalid',app.AS_OF))
    def test_self_approval_denied(self):self.assertFalse(app.grant_valid(app.fake_grant('authorized@example.invalid',self.a,Approver='authorized@example.invalid'),'authorized@example.invalid',app.AS_OF))
    def test_missing_approver_denied(self):self.assertFalse(app.grant_valid(app.fake_grant('authorized@example.invalid',self.a,Approver=''),'authorized@example.invalid',app.AS_OF))
    def test_malformed_expiry_denied(self):self.assertFalse(app.grant_valid(app.fake_grant('authorized@example.invalid',self.a,ExpiresOn='INVALID'),'authorized@example.invalid',app.AS_OF))
    def test_empty_identity_denied(self):self.assertFalse(app.visible_keys('',self.synthetic,[self.ok_grant],app.AS_OF))
    def test_null_identity_denied(self):self.assertFalse(app.visible_keys(None,self.synthetic,[self.ok_grant],app.AS_OF))
    def test_case_mismatched_identity_denied(self):self.assertFalse(app.visible_keys('unauthorized@example.invalid',self.synthetic,[self.ok_grant],app.AS_OF))
    def test_no_cross_team_row_leak(self):
        rows=app.visible_audit('authorized@example.invalid',self.synthetic,[self.ok_grant],self.audit,app.AS_OF)
        self.assertTrue(rows and all(r['CostCenterKey']==self.a for r in rows))
    def test_no_unallocated_row_leak(self):
        rows=app.visible_audit('authorized@example.invalid',self.synthetic,[self.ok_grant],self.audit,app.AS_OF)
        self.assertNotIn(app.UNALLOCATED,{r['CostCenterKey'] for r in rows})
    def test_local_run_reproducibility(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            copytree(ROOT/'inputs',root/'inputs')
            record=app.run(root,app.AS_OF)
            self.assertEqual(record['validation_status'],'PASS')
            self.assertEqual(record['local_checks_total'],42)
            self.assertEqual(record['synthetic_authorization_scenarios'],20)
    def test_invalid_tamper_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); copytree(ROOT/'inputs',root/'inputs')
            f=root/'inputs/taeyun/week4/day2_dim_cost_center_UNAPPROVED.csv'
            x=list(csv.DictReader(f.open()));x[0]['IsProductionApproved']='TRUE';x[0]['ApprovalStatus']='APPROVED';x[0]['ApprovedDepartment']='CORRUPTED_TEST'
            with f.open('w',newline='') as h:
                w=csv.DictWriter(h,fieldnames=list(x[0]));w.writeheader();w.writerows(x)
            with self.assertRaises(AssertionError):app.run(root,app.AS_OF)
    def test_report_and_qa_json_generated(self):
        record=json.loads((ROOT/'outputs/taeyun/week4/day4_validation_summary.json').read_text())
        self.assertEqual(record['local_checks_passed'],42)
        self.assertFalse(record['power_bi_live_RLS_deployed'])
        self.assertFalse(record['power_bi_viewer_tests_executed'])

if __name__=='__main__':unittest.main()
