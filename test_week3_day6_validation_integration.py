"""Independent regressions for Taeyun Week 3 Day 6; unittest, no third-party deps."""
import csv
import json
import sys
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import taeyun_week3_day6_validation_integration as d6

class TestDay6(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src=ROOT/'data/taeyun/week3'
        cls.out=ROOT/'outputs/taeyun/week3'
        cls.groups=d6.day4.read_day3(cls.src/'day3_daily_scenario_detail.csv')
        cls.prior4=d6.read_csv(cls.src/'day4_scaling_policy_results.csv')
        cls.prior5=d6.read_csv(cls.src/'day5_scenario_scorecard.csv')
        cls.forecast=d6.read_forecast_quarters(cls.src/'gitika_quarterly_spending_forecast_snapshot.csv')
        cls.report=json.loads((cls.out/'day6_validation_results.json').read_text())
    def test_bill_scope_difference(self):
        x=d6.check_source_finances(self.src/'focus_exercise_2026-q3.csv')
        self.assertEqual(x['records'],4433)
        self.assertEqual(x['usage_billed'],D('163606.49'))
        self.assertEqual(x['billed'],D('332678.83'))
        self.assertNotEqual(x['usage_billed'],x['billed'])
    def test_day3_daily_source_coverage(self):
        self.assertEqual(sum(len(x) for x in self.groups.values()),5520)
        self.assertEqual(len(self.groups),60)
    def test_day4_day5_baselines_reproduced(self):
        self.assertEqual(len(d6.source_regression(self.groups,self.prior4,self.prior5)),72)
    def test_regression_detects_tampered_day4_cost(self):
        tampered=[dict(x) for x in self.prior4]
        tampered[0]['simulation_total_usd']=str(D(tampered[0]['simulation_total_usd'])+D('100'))
        with self.assertRaises(AssertionError):d6.source_regression(self.groups,tampered,self.prior5)
    def test_baseline_neutral_case_matches_prior_model(self):
        x=d6.combined(self.groups,'1.00','mixed_aws75_azure100','lag1_buffer_10pct')
        self.assertEqual(d6.cents(x['simulation_total_usd']),'33248.24')
        self.assertEqual(x['emergency_days'],7)
    def test_day4_model_globals_are_restored(self):
        before=(d6.day4.SAFETY_BUFFER,d6.day4.EMERGENCY_PREMIUM,d6.day4.RESIZE_OVERHEAD_RATE)
        d6.combined(self.groups,'1.00','reference_size','lag1_buffer_10pct',D('1.2'),D('1.5'),D('0.05'))
        after=(d6.day4.SAFETY_BUFFER,d6.day4.EMERGENCY_PREMIUM,d6.day4.RESIZE_OVERHEAD_RATE)
        self.assertEqual(before,after)
    def test_all_21_validation_checks_pass(self):
        self.assertEqual(self.report['tests_total'],21)
        self.assertTrue(all(x['passed'] for x in self.report['checks']))
    def test_sensitivity_grid_and_uniqueness(self):
        s=d6.read_csv(self.out/'day6_assumption_sensitivity.csv')
        self.assertEqual(len(s),1620)
        keys=[(r['demand_profile'],r['purchasing_plan'],r['scaling_policy'],r['buffer_multiplier'],r['emergency_price_multiplier'],r['resize_overhead_fraction']) for r in s]
        self.assertEqual(len(set(keys)),len(s))
    def test_cost_component_additivity(self):
        s=d6.read_csv(self.out/'day6_assumption_sensitivity.csv')
        for r in s:
            total=sum((D(r[k]) for k in ('fixed_commitment_cost_usd','planned_capacity_charge_usd','emergency_charge_usd','resize_overhead_usd')),D(0))
            self.assertLessEqual(abs(D(r['modeled_total_78d_usd'])-total),D('.02'))
    def test_forecast_index_monotonic(self):
        x={(v['quarter'],v['forecast_band']):D(v['relative_demand_stress_index']) for v in self.forecast}
        self.assertEqual(x['2026Q4','central'],D(1))
        self.assertTrue(x['2026Q4','central']<x['2027Q1','central']<x['2027Q2','central'])
        self.assertTrue(all(x[q,'lower']<x[q,'central']<x[q,'upper'] for q in ('2026Q4','2027Q1','2027Q2')))
    def test_negative_or_invalid_forecast_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'invalid.csv'
            p.write_text('quarter,projected_spending,lower_estimate,upper_estimate\n2026Q4,10,20,30\n2027Q1,20,10,30\n2027Q2,40,30,50\n')
            with self.assertRaises(ValueError):d6.read_forecast_quarters(p)
    def test_duplicate_forecast_quarters_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'invalid.csv'
            p.write_text('quarter,projected_spending,lower_estimate,upper_estimate\n2026Q4,10,9,12\n2027Q1,20,18,23\n2027Q1,40,36,47\n')
            with self.assertRaises(ValueError):d6.read_forecast_quarters(p)
    def test_no_oracle_and_scenario_count(self):
        r=d6.read_csv(self.out/'day6_forecast_bridge_scenarios.csv')
        self.assertEqual(len(r),135)
        self.assertTrue(all(x['scaling_policy']!='perfect_daily_oracle' for x in r))
    def test_no_implied_future_cost_forecast(self):
        r=d6.read_csv(self.out/'day6_forecast_bridge_scenarios.csv')
        self.assertTrue(all('78-day Q3-pattern STRESS replay' in x['interpretation'] for x in r))
    def test_scaling_costs_change_under_growth(self):
        lo=d6.combined(self.groups,'1.00','reference_size','lag1_buffer_10pct',forecast_index=D('.8'))
        hi=d6.combined(self.groups,'1.00','reference_size','lag1_buffer_10pct',forecast_index=D('1.5'))
        self.assertLess(lo['simulation_total_usd'],hi['simulation_total_usd'])
    def test_full_coverage_forecast_recommendations(self):
        r=d6.read_csv(self.out/'day6_forecast_bridge_policy_choices.csv')
        self.assertEqual(len(r),27)
        self.assertEqual({x['selection_rule'] for x in r},{'min_cost','min_cost_zero_emergency','min_emergencies_then_cost'})
    def test_demand_risk_tradeoff_identified(self):
        r=d6.read_csv(self.out/'day6_forecast_bridge_policy_choices.csv')
        lo=next(x for x in r if (x['quarter'],x['forecast_band'],x['selection_rule'])==('2026Q4','central','min_cost'))
        safe=next(x for x in r if (x['quarter'],x['forecast_band'],x['selection_rule'])==('2026Q4','central','min_cost_zero_emergency'))
        self.assertEqual(lo['emergency_provider_days'],'7')
        self.assertEqual(safe['emergency_provider_days'],'0')
        self.assertGreater(D(safe['modeled_total_78d_usd']),D(lo['modeled_total_78d_usd']))

if __name__=='__main__':unittest.main()
