"""Day 2 local security-scope tests. These do not replace Power BI Viewer testing."""
import csv
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import taeyun_week4_day2_cost_center_mapping as mod

SOURCE=ROOT/'data/taeyun/week4/focus_cleaned_2026-q3.csv'
OUT=ROOT/'outputs/taeyun/week4'


def load(name):
    with (OUT/name).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))


class TestCostCenterMapping(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results=mod.create(SOURCE,OUT)
        cls.mapping=load('day2_scope_to_cost_center_PROPOSED.csv')
        cls.dim=load('day2_dim_cost_center_UNAPPROVED.csv')
        cls.fact=load('day2_billing_row_mapping_AUDIT_ONLY.csv')
        cls.errors=load('day2_unallocated_exceptions.csv')

    def test_source_rows(self): self.assertEqual(len(self.fact),4433)
    def test_candidate_centers(self): self.assertEqual(len(self.mapping),15)
    def test_dimension_unique(self): self.assertEqual(len({x['CostCenterKey'] for x in self.dim}),16)
    def test_map_keys_stable_day1(self):
        self.assertIn('CC_0684511BA4F4',{x['CostCenterKey'] for x in self.mapping})
    def test_unallocated_count(self): self.assertEqual(len(self.errors),10)
    def test_unallocated_cost(self): self.assertEqual(self.results['unallocated_billed_cost_usd'],'16665.74')
    def test_total_billed(self): self.assertEqual(self.results['financial_totals_usd']['BilledCost'],'332678.83')
    def test_total_effective(self): self.assertEqual(self.results['financial_totals_usd']['EffectiveCost'],'213887.47')
    def test_all_rows_mapped(self):
        keys={x['CostCenterKey'] for x in self.dim}
        self.assertTrue(all(x['CostCenterKey'] in keys for x in self.fact))
    def test_all_centers_unapproved(self): self.assertTrue(all(x['IsProductionApproved']=='FALSE' for x in self.dim))
    def test_access_template_empty(self): self.assertEqual(len(load('day2_user_cost_center_access_EMPTY_TEMPLATE.csv')),0)
    def test_no_default_visibility(self):
        self.assertFalse(mod.get_visible_keys('unknown@example.invalid',[],self.dim))
    def test_grant_without_approved_center_is_denied(self):
        g=[self._grant(self.mapping[0]['CostCenterKey'])]
        self.assertEqual(mod.get_visible_keys('test.user@example.invalid',g,self.dim),set())
    def test_approved_principal_sees_exact_scope(self):
        key=self.mapping[0]['CostCenterKey']
        centers=self._approved(key)
        visible=mod.get_visible_keys('test.user@example.invalid',[self._grant(key)],centers)
        self.assertEqual(visible,{key})
        self.assertGreater(sum(x['CostCenterKey'] in visible for x in self.fact),0)
        self.assertLess(sum(x['CostCenterKey'] in visible for x in self.fact),len(self.fact))
    def test_cross_team_isolation(self):
        first=self.mapping[0]
        same_tenant=[m for m in self.mapping if m['ProviderName']==first['ProviderName'] and m['BillingAccountId']==first['BillingAccountId'] and m['SubAccountId']==first['SubAccountId'] and m['CostCenterKey']!=first['CostCenterKey']]
        self.assertTrue(same_tenant)
        allowed=mod.get_visible_keys('test.user@example.invalid',[self._grant(first['CostCenterKey'])],self._approved(first['CostCenterKey']))
        self.assertFalse(any(m['CostCenterKey'] in allowed for m in same_tenant))
    def test_cross_tenant_isolation(self):
        pair=None
        for m in self.mapping:
            for n in self.mapping:
                if m['TeamTag']==n['TeamTag'] and m['BillingAccountId']!=n['BillingAccountId']:
                    pair=(m,n);break
            if pair:break
        # Team names may recur across different subaccounts under one billing account,
        # so check the complete tenant scope if there is no cross-account team pair.
        if pair is None:
            for m in self.mapping:
                for n in self.mapping:
                    if m['TeamTag']==n['TeamTag'] and (m['BillingAccountId'],m['SubAccountId'])!=(n['BillingAccountId'],n['SubAccountId']):
                        pair=(m,n);break
                if pair:break
        self.assertIsNotNone(pair)
        self.assertNotEqual(pair[0]['CostCenterKey'],pair[1]['CostCenterKey'])
    def test_inactive_grant_denied(self):
        key=self.mapping[0]['CostCenterKey']; g=self._grant(key);g['IsActive']='FALSE'
        self.assertFalse(mod.get_visible_keys(g['UPN'],[g],self._approved(key)))
    def test_pending_grant_denied(self):
        key=self.mapping[0]['CostCenterKey'];g=self._grant(key);g['ApprovalStatus']='PENDING'
        self.assertFalse(mod.get_visible_keys(g['UPN'],[g],self._approved(key)))
    def test_expired_grant_denied(self):
        key=self.mapping[0]['CostCenterKey'];g=self._grant(key);g['ExpiresOn']='2026-01-01'
        self.assertFalse(mod.get_visible_keys(g['UPN'],[g],self._approved(key)))
    def test_wrong_principal_denied(self):
        key=self.mapping[0]['CostCenterKey']
        self.assertFalse(mod.get_visible_keys('other@example.invalid',[self._grant(key)],self._approved(key)))
    def test_two_center_grants_are_union(self):
        keys=[m['CostCenterKey'] for m in self.mapping[:2]]
        visibility=mod.get_visible_keys('test.user@example.invalid',[self._grant(x) for x in keys],self._approved(*keys))
        self.assertEqual(visibility,set(keys))
    def test_unallocated_always_denied(self):
        dim=self._approved(mod.UNALLOCATED);g=self._grant(mod.UNALLOCATED)
        self.assertFalse(mod.get_visible_keys(g['UPN'],[g],dim))
    def test_missing_env_denied(self):
        t,e,s=mod.parse_tags('{"team":"platform"}')
        self.assertEqual(s,'MISSING_ENV');self.assertEqual(mod.make_key('AWS','account','sub',t,s),mod.UNALLOCATED)
    def test_invalid_json_denied(self):
        t,e,s=mod.parse_tags('{bad');self.assertEqual(mod.make_key('AWS','account','sub',t,s),mod.UNALLOCATED)
    def test_scope_delimiter_denied(self):
        self.assertEqual(mod.make_key('AWS','acc|inject','sub','team'),mod.UNALLOCATED)
    def test_invalid_money_denied(self):
        with self.assertRaises(ValueError): mod.as_money('NaN')
    def test_local_ordinals_are_not_spend_id(self):
        self.assertEqual(self.fact[0]['NotWarehouseSpendID'],'YES_DO_NOT_JOIN_BY_ROW_NUMBER')

    def _grant(self,key):
        return {'UPN':'test.user@example.invalid','CostCenterKey':key,'ApprovalStatus':'APPROVED','IsActive':'TRUE','ExpiresOn':'2027-01-01'}

    def _approved(self,*keys):
        return [{**c,'IsProductionApproved':('TRUE' if c['CostCenterKey'] in keys else 'FALSE')} for c in self.dim]

if __name__=='__main__':unittest.main(verbosity=2)
