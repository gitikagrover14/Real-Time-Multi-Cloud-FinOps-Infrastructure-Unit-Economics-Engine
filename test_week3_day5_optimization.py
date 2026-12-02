"""Independent unittest checks for the packaged Week 3 Day 5 optimization."""
import csv
import importlib.util
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MOD=ROOT/'scripts/taeyun_week3_day5_optimization.py'
spec=importlib.util.spec_from_file_location('day5',MOD)
day5=importlib.util.module_from_spec(spec);spec.loader.exec_module(day5)
SOURCE=ROOT/'data/taeyun/week3/day4_scaling_policy_results.csv'

class OptimizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=day5.read_input(SOURCE)
        cls.scored,cls.choices,cls.penalties,cls.frontier,cls.robust,cls.extra=day5.choose(cls.rows)

    def test_source_full_grid(self): self.assertEqual(len(day5.validate(self.rows)),15)
    def test_72_scenarios(self): self.assertEqual(len(self.rows),72)
    def test_60_realistic_candidates(self): self.assertEqual(len(day5.eligible(self.rows)),60)
    def test_correct_demand_profiles(self): self.assertEqual(set(x['demand_profile'] for x in self.rows),set(day5.PROFILES))
    def test_fixed_comparator_reconciles(self):
        for r in self.scored:
            self.assertLessEqual(abs(D(r['purchasing_effect_vs_fixed_peak_usd'])+D(r['scaling_effect_vs_same_plan_fixed_peak_usd'])-D(r['combined_difference_vs_all_ondemand_fixed_peak_usd'])),D('.01'))
    def test_spike_has_no_zero_emergency_policy(self):
        row=next(x for x in self.choices if x['demand_profile']=='spike_sep14_18' and x['selection_rule']=='lowest_cost_zero_emergency')
        self.assertEqual(row['status'],'no_tested_policy_meets_constraint')
    def test_unattainable_oracle_not_recommended(self):
        self.assertTrue(all(x['scaling_policy']!=day5.ORACLE for x in self.choices if x['status']=='feasible'))
    def test_historical_cheapest_policy(self):
        row=next(x for x in self.choices if x['demand_profile']=='1.00' and x['selection_rule']=='lowest_modeled_cost_nonoracle')
        self.assertEqual((row['purchasing_plan'],row['scaling_policy'],row['modeled_cost_78d_usd'],row['emergency_provider_days']),('mixed_aws75_azure100','lag1_buffer_10pct','33248.24',7))
    def test_historical_no_emergency_option(self):
        row=next(x for x in self.choices if x['demand_profile']=='1.00' and x['selection_rule']=='lowest_cost_zero_emergency')
        self.assertEqual((row['scaling_policy'],row['modeled_cost_78d_usd'],row['emergency_provider_days']),('rolling7_max_buffer_10pct','34165.03',0))
    def test_higher_demand_100pct_commitment(self):
        row=next(x for x in self.choices if x['demand_profile']=='1.20' and x['selection_rule']=='lowest_modeled_cost_nonoracle')
        self.assertEqual((row['purchasing_plan'],row['modeled_cost_78d_usd']),('reference_size','39547.11'))
    def test_penalty_switches_historical_policy(self):
        p={x['extra_reliability_penalty_per_emergency_provider_day_usd']:x for x in self.penalties if x['demand_profile']=='1.00'}
        self.assertEqual(p['0.00']['scaling_policy'],'lag1_buffer_10pct')
        self.assertEqual(p['250.00']['scaling_policy'],'rolling7_max_buffer_10pct')
    def test_penalty_switches_spike_policy(self):
        p={x['extra_reliability_penalty_per_emergency_provider_day_usd']:x for x in self.penalties if x['demand_profile']=='spike_sep14_18'}
        self.assertEqual(p['0.00']['purchasing_plan'],'mixed_aws75_azure100')
        self.assertEqual(p['250.00']['purchasing_plan'],'reference_size')
    def test_pareto_no_dominated_candidates(self):
        for c in self.frontier:
            group=[r for r in day5.eligible(self.rows) if r['demand_profile']==c['demand_profile']]
            for other in group:
                self.assertFalse(other['simulation_total_usd']<D(c['cost_78d_usd']) and other['emergency_days']<=c['emergency_provider_days'])
    def test_input_rejects_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/'tampered.csv'
            with SOURCE.open(newline='') as f:r=list(csv.DictReader(f));columns=list(r[0].keys())
            r[0]['simulation_total_usd']='-20.00'
            with dest.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=columns);w.writeheader();w.writerows(r)
            with self.assertRaises(AssertionError):day5.validate(day5.read_input(dest))
    def test_input_rejects_missing_scenario(self):
        with self.assertRaises(AssertionError):day5.validate(self.rows[:-1])
    def test_output_generation(self):
        with tempfile.TemporaryDirectory() as d:
            meta=day5.main(['--input',str(SOURCE),'--output-dir',d]);out=Path(d)
            self.assertEqual(meta['tests_passed'],meta['tests_total']);self.assertEqual(meta['tests_total'],27)
            for name in ('day5_scenario_scorecard.csv','day5_policy_recommendations.csv','day5_operational_penalty_sensitivity.csv','day5_cost_reliability_frontier.csv','day5_cross_demand_robustness.csv','day5_validation_results.json'):
                self.assertTrue((out/name).exists(),name)
    def test_nan_rejected(self):
        with self.assertRaises(ValueError): day5.as_decimal('nan')
    def test_minimax_retains_15_candidates(self):self.assertEqual(len(self.robust),15)
    def test_cost_saving_baseline_correct(self):
        baseline=next(x for x in self.scored if x['demand_profile']=='1.00' and x['purchasing_plan']=='all_on_demand' and x['scaling_policy']=='fixed_peak_calibration')
        self.assertEqual(baseline['simulation_cost_78d_usd'],'48732.06')
        self.assertEqual(baseline['combined_difference_vs_all_ondemand_fixed_peak_usd'],'0.00')

if __name__=='__main__':unittest.main()
