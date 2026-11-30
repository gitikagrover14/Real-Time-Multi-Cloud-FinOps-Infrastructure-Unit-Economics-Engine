"""Independent standard-library regression tests for Week 3 Day 3 scenario modeling.

From repository root: python -m unittest discover -s tests -p test_week3_day3_what_if_simulation.py -v
"""
import csv
import json
import sys
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import taeyun_week3_day3_what_if_simulation as m

BILLING=ROOT/'data/taeyun/week3/focus_exercise_2026-q3.csv'
DAY2=ROOT/'data/taeyun/week3/day2_purchasing_comparison.csv'

class SimulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inp,cls.rows=m.load_reference_inputs(BILLING,DAY2)

    def test_01_source_rows(self): self.assertEqual(len(self.rows),4433)
    def test_02_provider_keys(self): self.assertEqual(set(self.inp),{'AWS','Microsoft'})
    def test_03_history_days(self): self.assertEqual([len(x['daily']) for x in self.inp.values()],[92,92])
    def test_04_aws_proxy_demand(self): self.assertEqual(self.inp['AWS']['historical_demand'],D('46950.00'))
    def test_05_azure_proxy_demand(self): self.assertEqual(self.inp['Microsoft']['historical_demand'],D('5086.68'))
    def test_06_aws_commitment_q3(self): self.assertEqual(self.inp['AWS']['historical_commitment'],D('37720.00'))
    def test_07_azure_commitment_q3(self): self.assertEqual(self.inp['Microsoft']['historical_commitment'],D('3069.00'))
    def test_08_aws_unused_cost(self): self.assertEqual(self.inp['AWS']['historical_unused'],D('3917.00'))
    def test_09_aws_capacity_calibration(self): self.assertEqual(self.inp['AWS']['capacity_proxy'],D('569.48'))
    def test_10_azure_capacity_calibration(self): self.assertEqual(self.inp['Microsoft']['capacity_proxy'],D('55.29'))
    def test_11_aws_cash_vs_accrual(self):self.assertEqual(self.inp['AWS']['purchase_cash'],D('149650.00'))
    def test_12_zero_commitment_equals_on_demand(self):
        for p in self.inp:
            r,_=m.simulate_provider(self.inp[p],D('0'),D('1.0'))
            self.assertEqual(r['scenario_total_usd'],r['on_demand_only_usd'])
            self.assertEqual(r['scenario_advantage_usd'],D('0'))
    def test_13_reference_size_matches_observed_cost(self):
        for p in self.inp:
            r,_=m.simulate_provider(self.inp[p],D('1'),D('1'))
            self.assertEqual(r['scenario_total_usd'],self.inp[p]['historical_commitment'])
    def test_14_high_demand_with_reference_commitment_overflows(self):
        for p in self.inp:
            r,_=m.simulate_provider(self.inp[p],D('1'),D('1.5'))
            self.assertGreater(r['overflow_on_demand_usd'],0)
    def test_15_low_demand_with_reference_commitment_is_underused(self):
        for p in self.inp:
            r,_=m.simulate_provider(self.inp[p],D('1'),D('0.60'))
            self.assertGreater(r['unused_capacity_proxy_usd_days'],0)
    def test_16_negative_capacity_rejected(self):
        with self.assertRaises(ValueError): m.simulate_provider(self.inp['AWS'],D('-0.2'),D('1'))
    def test_17_negative_demand_rejected(self):
        with self.assertRaises(ValueError): m.simulate_provider(self.inp['AWS'],D('1'),D('-1'))
    def test_18_nonfinite_rejected(self):
        with self.assertRaises(ValueError): m.simulate_provider(self.inp['AWS'],'NaN',D('1'))
    def test_19_zero_demand_still_pays_fixed_commitment(self):
        r,_=m.simulate_provider(self.inp['Microsoft'],D('1'),D('0'))
        self.assertEqual(r['scenario_total_usd'],D('3069.00'))
        self.assertEqual(r['on_demand_only_usd'],0)
        self.assertEqual(r['scenario_advantage_usd'],D('-3069.00'))
    def test_20_demand_and_covered_plus_overflow(self):
        for demand in m.DEMAND_MULTIPLIERS:
            for frac in m.COVERAGE_FRACTIONS:
                r,_=m.simulate_provider(self.inp['AWS'],frac,demand)
                self.assertEqual(r['covered_list_proxy_usd']+r['overflow_on_demand_usd'],r['on_demand_only_usd'])
    def test_21_cost_fixed_plus_overflow(self):
        for frac in m.COVERAGE_FRACTIONS:
            r,_=m.simulate_provider(self.inp['Microsoft'],frac,D('1.2'))
            self.assertEqual(r['fixed_commitment_usd']+r['overflow_on_demand_usd'],r['scenario_total_usd'])
    def test_22_savings_matches_counterfactual(self):
        for frac in m.COVERAGE_FRACTIONS:
            r,_=m.simulate_provider(self.inp['AWS'],frac,D('0.8'))
            self.assertEqual(r['on_demand_only_usd']-r['scenario_total_usd'],r['scenario_advantage_usd'])
    def test_23_no_daily_mutation(self):
        snap=list(self.inp['AWS']['daily'])
        old=[row.copy() for row in snap]
        m.simulate_provider(self.inp['AWS'],D('0.5'),D('1.5'))
        self.assertEqual(snap,old)
    def test_24_detail_has_92_days(self):
        _,detail=m.simulate_provider(self.inp['Microsoft'],D('0.75'),D('1'),include_daily=True)
        self.assertEqual(len(detail),92)
        self.assertEqual(detail[0]['date'],'2026-07-01')
        self.assertEqual(detail[-1]['date'],'2026-09-30')
    def test_25_full_build_and_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            result=m.build(BILLING,DAY2,tmp)
            self.assertEqual(result['validation_total'],23)
            self.assertEqual(result['validation_passed'],23)
            self.assertEqual(result['simulation_grid']['combined_scenarios'],180)
            self.assertEqual(result['simulation_grid']['daily_scenario_detail_rows'],5520)
            with open(Path(tmp)/'day3_combined_scenario_matrix.csv',newline='') as f:
                self.assertEqual(len(list(csv.DictReader(f))),180)
    def test_26_reject_inconsistent_day2_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            with DAY2.open(newline='') as source:
                rows=list(csv.DictReader(source))
            rows[0]['commitment_total_effective_usd']='123.45'
            p=Path(tmp)/'corrupted_day2.csv'
            with p.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
            with self.assertRaisesRegex(ValueError,'Day 2 reconciliation mismatch'):
                m.load_reference_inputs(BILLING,p)
    def test_27_reject_missing_billing_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'bad.csv'
            p.write_text('ProviderName,ListCost\nAWS,100.00\n')
            with self.assertRaisesRegex(ValueError,'Missing source columns'):
                m.read_csv(p)

if __name__=='__main__':unittest.main()
