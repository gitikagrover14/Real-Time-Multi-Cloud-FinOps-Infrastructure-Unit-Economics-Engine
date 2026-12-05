"""Independent acceptance tests for the Day 7 consolidated Week 3 handoff."""
from decimal import Decimal as D
from pathlib import Path
import csv
import json
import unittest
import importlib.util

BASE=Path(__file__).resolve().parents[1]
INPUTS=BASE/'data/taeyun/week3'
OUTPUT=BASE/'outputs/taeyun/week3'

def rows(name):
    with (OUTPUT/name).open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))

class Week3Day7Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.billing=list(csv.DictReader((INPUTS/'focus_exercise_2026-q3.csv').open(newline='',encoding='utf-8')))
        cls.recs=rows('day5_policy_recommendations.csv')
        cls.score=rows('day5_scenario_scorecard.csv')
        cls.stress=rows('day6_forecast_bridge_scenarios.csv')
        cls.final=rows('day7_forecast_stress_summary.csv')

    def test_source_rows(self): self.assertEqual(len(self.billing),4433)
    def test_source_costs(self):
        self.assertEqual(sum((D(r['BilledCost']) for r in self.billing),D(0)),D('332678.83'))
        self.assertEqual(sum((D(r['EffectiveCost']) for r in self.billing),D(0)),D('213887.47'))
    def test_usage_only_cost(self):
        self.assertEqual(sum((D(r['BilledCost']) for r in self.billing if r['ChargeCategory']=='Usage'),D(0)),D('163606.49'))
    def test_scenario_key_cardinality(self):
        keys={(r['demand_profile'],r['purchasing_plan'],r['scaling_policy']) for r in self.score}
        self.assertEqual(len(keys),72)
        self.assertEqual(len(self.score),72)
    def test_source_scenario_nonnegative(self):
        self.assertTrue(all(D(r['simulation_cost_78d_usd'])>=0 for r in self.score))
    def test_counterfactual_not_oracle(self):
        self.assertTrue(all(r['scaling_policy']!='perfect_daily_oracle' for r in self.recs if r['status']=='feasible'))
    def test_historical_best_policy(self):
        best=next(r for r in self.recs if r['demand_profile']=='1.00' and r['selection_rule']=='lowest_modeled_cost_nonoracle')
        self.assertEqual(D(best['modeled_cost_78d_usd']),D('33248.24'))
        self.assertEqual(int(best['emergency_provider_days']),7)
    def test_safe_policy_premium(self):
        b=next(r for r in self.recs if r['demand_profile']=='1.00' and r['selection_rule']=='lowest_modeled_cost_nonoracle')
        s=next(r for r in self.recs if r['demand_profile']=='1.00' and r['selection_rule']=='lowest_cost_zero_emergency')
        self.assertEqual(D(s['modeled_cost_78d_usd'])-D(b['modeled_cost_78d_usd']),D('916.79'))
        self.assertEqual(s['emergency_provider_days'],'0')
    def test_forecast_scenario_count(self):self.assertEqual(len(self.stress),135)
    def test_forecast_index_normalized(self):
        x=next(x for x in rows('day6_forecast_growth_factors.csv') if x['quarter']=='2026Q4' and x['forecast_band']=='central')
        self.assertEqual(D(x['relative_demand_stress_index']),D('1'))
    def test_final_forecast_summary_coverage(self):
        self.assertEqual(len(self.final),18)
        self.assertEqual({r['quarter'] for r in self.final},{'2026Q4','2027Q1','2027Q2'})
    def test_final_forecast_summary_not_mislabeled_as_actual(self):
        self.assertTrue(all('NOT_FORECAST_SPEND' in x['important_scope'] for x in self.final))
    def test_cost_and_reliability_tradeoff(self):
        self.assertTrue(any(r['status']=='no_tested_policy_meets_constraint' for r in self.recs))
    def test_reproduced_upstream_json(self):
        for name,key in [('day3_validation_results.json','validation_checks'),('day4_scaling_validation.json','checks'),('day5_validation_results.json','checks'),('day6_validation_results.json','checks')]:
            info=json.loads((OUTPUT/name).read_text());self.assertTrue(all(x['passed'] for x in info[key]),name)
    def test_forecast_only_from_local_snapshot(self):
        # The scenario import is a forecast-growth stress bridge, not observed cloud usage.
        with (INPUTS/'gitika_quarterly_spending_forecast_snapshot.csv').open(newline='',encoding='utf-8') as f:
            vals=list(csv.DictReader(f))
        self.assertEqual(len(vals),3)
        self.assertGreater(D(vals[2]['projected_spending']),D(vals[0]['projected_spending']))

if __name__=='__main__':unittest.main()
