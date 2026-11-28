"""Checks Week 3 Day 1 generated outputs against publisher's CSV and Week 1 cleaned CSV."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'data/taeyun/week3'
SCRIPT=ROOT/'scripts/taeyun_week3_day1_prepare_baseline.py'

def read_csv(p):
    with p.open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))

class Day1BaselineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.output=Path(cls.tmp.name)
        result=subprocess.run([sys.executable,str(SCRIPT),
              '--original',str(SRC/'focus_exercise_2026-q3.csv'),
              '--cleaned',str(SRC/'focus_cleaned_2026-q3.csv'),
              '--orders',str(SRC/'northwind_orders_2026-q3.csv'),
              '--output',str(cls.output)],capture_output=True,text=True)
        if result.returncode:raise AssertionError(result.stdout+'\n'+result.stderr)
        cls.s=json.loads((cls.output/'day1_baseline_summary.json').read_text())
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_source_rows(self):self.assertEqual(self.s['counts']['billing_rows'],4433)
    def test_reconciled_money(self):
        self.assertEqual(self.s['totals_usd']['BilledCost'],'332678.83')
        self.assertEqual(self.s['totals_usd']['EffectiveCost'],'213887.47')
    def test_no_duplicates(self):self.assertEqual(self.s['counts']['duplicates_exact'],0)
    def test_expected_providers(self):self.assertEqual(self.s['counts']['providers'],{'AWS':2675,'Microsoft':927,'Google Cloud':831})
    def test_all_checks_pass(self):self.assertTrue(all(self.s['checks'].values()))
    def test_ledger_totals(self):
        rows=read_csv(self.output/'day1_provider_charge_ledger.csv')
        self.assertEqual(sum(int(x['billing_rows']) for x in rows),4433)
        self.assertEqual(sum((Decimal(x['EffectiveCost_USD']) for x in rows),Decimal(0)),Decimal('213887.47'))
    def test_service_aggregates(self):
        rows=read_csv(self.output/'day1_usage_service_baseline.csv')
        self.assertEqual(sum(int(x['usage_rows']) for x in rows),4418)
        self.assertEqual(sum((Decimal(x['EffectiveCost_USD']) for x in rows),Decimal(0)),Decimal('197534.13'))
        self.assertTrue(all(x['PricingUnit'] or x['missing_resource_rows']=='0' for x in rows if x['usage_rows']=='0'))
    def test_daily_aggregates(self):
        rows=read_csv(self.output/'day1_daily_usage_baseline.csv')
        self.assertEqual(sum(int(x['usage_rows']) for x in rows),4418)
        self.assertEqual(sum((Decimal(x['EffectiveCost_USD']) for x in rows),Decimal(0)),Decimal('197534.13'))
    def test_purchase_and_commitments(self):
        rows=read_csv(self.output/'day1_commitment_inventory.csv')
        self.assertEqual(len(rows),2)
        self.assertEqual(sum((Decimal(x['PurchaseBilledCost_USD']) for x in rows),Decimal(0)),Decimal('152719.00'))
    def test_no_unjustified_savings(self):
        s=read_csv(self.output/'day1_assumptions_register.csv')
        self.assertEqual(len(s),8)
        self.assertTrue(all(x['status']=='NEEDS_INPUT' for x in s))
        self.assertEqual(self.s['status'],'LOCAL_SOURCE_DATA_VALIDATED; SCENARIOS_NOT_YET_SIMULATED')

if __name__=='__main__': unittest.main()
