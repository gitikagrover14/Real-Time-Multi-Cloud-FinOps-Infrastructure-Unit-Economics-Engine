"""Independent checks of the offline Day 7 evidence package. Run from any path."""
import csv
import importlib.util
import json
import shutil
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MODPATH=ROOT/'scripts'/'taeyun_week4_day7_final_review_audit.py'
spec=importlib.util.spec_from_file_location('day7_audit',MODPATH)
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
DATA=ROOT/'inputs'/'taeyun'/'week4'

class Day7ReviewTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.report=mod.generate(ROOT)
  cls.ob=cls.report['observed']
  cls.billing=mod.load_csv(DATA/'focus_exercise_2026-q3.csv')
  cls.scenarios=mod.load_csv(DATA/'day6_modeled_strategy_comparison.csv')
  cls.centers=mod.load_csv(DATA/'day2_dim_cost_center_UNAPPROVED.csv')

 def test_results_all_pass(self): self.assertEqual(self.report['checks_passed'],self.report['checks_total'])
 def test_validated_checks_not_empty(self): self.assertGreaterEqual(self.report['checks_total'],30)
 def test_source_rows(self): self.assertEqual(len(self.billing),4433)
 def test_source_columns(self): self.assertEqual(len(self.billing[0]),26)
 def test_cost_totals_independent(self):
  self.assertEqual(sum((Decimal(r['BilledCost'] or '0') for r in self.billing),Decimal('0')),Decimal('332678.83'))
  self.assertEqual(sum((Decimal(r['EffectiveCost'] or '0') for r in self.billing),Decimal('0')),Decimal('213887.47'))
 def test_sources_are_usd(self): self.assertEqual(set(x['BillingCurrency'] for x in self.billing),{'USD'})
 def test_no_production_cost_center_approved(self):
  self.assertEqual(len(self.centers),16)
  self.assertTrue(all(x['IsProductionApproved']=='FALSE' for x in self.centers))
 def test_unallocated_center_blocked(self):
  x=[x for x in self.centers if x['CostCenterKey']=='CC_UNALLOCATED']
  self.assertEqual(len(x),1);self.assertEqual(x[0]['ApprovalStatus'],'BLOCKED')
 def test_empty_real_entitlements(self): self.assertEqual(len(mod.load_csv(DATA/'day2_user_cost_center_access_EMPTY_TEMPLATE.csv')),0)
 def test_acceptance_stays_pending(self):
  rows=mod.load_csv(DATA/'day4_powerbi_live_acceptance_PENDING.csv')
  self.assertEqual(len(rows),26)
  self.assertTrue(all(x['Status']=='PENDING_LIVE_VIEWER_TEST' for x in rows))
 def test_scenario_reconciliation(self):
  for x in self.scenarios:
   self.assertEqual(Decimal(x['fixed_capacity_all_ondemand_benchmark_78d_usd'])-Decimal(x['simulation_cost_78d_usd']),Decimal(x['modeled_difference_vs_fixed_capacity_usd']))
 def test_78_day_model_does_not_claim_real_world_savings(self):
  self.assertTrue(all('not realized' in x['scope'] for x in self.scenarios))
 def test_cost_priority_tradeoff(self):
  rows={x['selection_rule']:x for x in self.scenarios if x['demand_profile']=='1.00'}
  self.assertEqual(Decimal(rows['minimum_emergency_days_then_cost']['simulation_cost_78d_usd'])-Decimal(rows['lowest_cost_nonoracle']['simulation_cost_78d_usd']),Decimal('916.79'))
  self.assertEqual(rows['minimum_emergency_days_then_cost']['emergency_provider_days'],'0')
 def test_source_order_count(self):
  self.assertEqual(sum(int(x['orders']) for x in mod.load_csv(DATA/'northwind_orders_2026-q3.csv')),4595393)
 def test_verification_fails_with_corrupt_source(self):
  with tempfile.TemporaryDirectory() as td:
   temp=Path(td)
   dst=temp/'inputs'/'taeyun'/'week4';dst.mkdir(parents=True)
   for s in DATA.iterdir():shutil.copy2(s,dst/s.name)
   p=dst/'day6_modeled_strategy_comparison.csv'
   rows=mod.load_csv(p)
   self.assertGreater(len(rows),1)
   rows[0]['simulation_cost_78d_usd']='123.45'
   with p.open('w',newline='',encoding='utf8') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
   with self.assertRaises(AssertionError):mod.generate(temp)
 def test_sha256_is_64_hex_digits(self):
  self.assertTrue(all(len(x)==64 and set(x)<=(set('0123456789abcdef')) for x in self.report['file_sha256'].values()))
 def test_no_false_live_certification(self):
  self.assertIn('HOLD',self.report['release_status'])
  self.assertEqual(self.ob['live_viewer_tests_recorded_pass'],0)

if __name__=='__main__': unittest.main()
