"""Independent checks of the Week 4 Day 6 reproducible deliverables."""
import csv
import importlib.util
import json
import shutil
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODPATH = ROOT / "scripts" / "taeyun_week4_day6_financial_optimization.py"
spec=importlib.util.spec_from_file_location("week4_day6",MODPATH)
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def load(name):
    with (ROOT / 'outputs' / 'taeyun' / 'week4' / name).open(newline='',encoding='utf-8') as f:
        return list(csv.DictReader(f))


class FinanceDay6Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=mod.prepare()
        cls.choices=load('day6_modeled_strategy_comparison.csv')
        cls.cohort=load('day6_historical_commitment_reconciliation.csv')
        cls.margins=load('day6_illustrative_margin_sensitivity.csv')
        cls.implementation=load('day6_implementation_cost_sensitivity.csv')
        cls.unit=load('day6_unit_cost_context.csv')
        cls.candidates=load('day6_nonoracle_candidate_scorecard.csv')

    def selection(self, profile='1.00', rule='lowest_cost_nonoracle'):
        return next(x for x in self.choices if x['demand_profile']==profile and x['selection_rule']==rule)

    def test_row_counts(self):
        self.assertEqual(self.result['input_counts']['billing_rows'],4433)
        self.assertEqual(self.result['input_counts']['scenario_rows'],72)
        self.assertEqual(self.result['input_counts']['nonoracle_rows'],60)

    def test_local_checks_all_pass(self):
        self.assertGreaterEqual(self.result['number_of_checks_passed'],100)
        self.assertTrue(all(x['result']=='PASS' for x in self.result['checks']))

    def test_synthetic_source_financials(self):
        self.assertEqual(self.result['actual_synthetic_source_financials_usd']['billed'],'332678.83')
        self.assertEqual(self.result['actual_synthetic_source_financials_usd']['effective'],'213887.47')

    def test_usage_only_costs(self):
        self.assertEqual(self.result['actual_synthetic_source_financials_usd']['usage_billed'],'163606.49')
        self.assertEqual(self.result['actual_synthetic_source_financials_usd']['usage_effective'],'197534.13')

    def test_order_count_and_period(self):
        self.assertEqual(self.result['order_context']['q3_orders'],4595393)
        self.assertEqual(self.result['order_context']['evaluation_78d_orders'],3979022)

    def test_commitment_advantage_reconciliation(self):
        self.assertEqual(sum((D(x['q3_illustrative_advantage_usd']) for x in self.cohort),D('0')),D('11247.68'))

    def test_unused_commitment_not_ignored(self):
        aws=next(x for x in self.cohort if x['provider']=='AWS')
        self.assertEqual(aws['unused_commitment_effective_cost_usd'],'3917.00')
        self.assertEqual(aws['total_commitment_effective_cost_usd'],'37720.00')

    def test_purchase_cash_not_counted_as_amortized_cost(self):
        aws=next(x for x in self.cohort if x['provider']=='AWS')
        self.assertEqual(aws['purchase_cash_billed_usd_NOT_ADDITIVE'],'149650.00')
        self.assertNotEqual(aws['purchase_cash_billed_usd_NOT_ADDITIVE'],aws['total_commitment_effective_cost_usd'])

    def test_four_demand_profiles(self):
        self.assertEqual({x['demand_profile'] for x in self.choices},{'0.80','1.00','1.20','spike_sep14_18'})

    def test_no_oracles_in_candidate_scorecard(self):
        self.assertEqual(len(self.candidates),60)
        self.assertTrue(all(x['benchmark_unattainable_oracle']=='False' for x in self.candidates))

    def test_historical_lowest_cost(self):
        best=self.selection()
        self.assertEqual(best['simulation_cost_78d_usd'],'33248.24')
        self.assertEqual(best['emergency_provider_days'],'7')

    def test_reliability_alternative(self):
        alt=self.selection(rule='minimum_emergency_days_then_cost')
        self.assertEqual(alt['simulation_cost_78d_usd'],'34165.03')
        self.assertEqual(alt['emergency_provider_days'],'0')

    def test_fixed_peak_savings_reconcile(self):
        best=self.selection()
        self.assertEqual(D(best['fixed_capacity_all_ondemand_benchmark_78d_usd'])-D(best['simulation_cost_78d_usd']),D('15483.82'))
        self.assertEqual(D(best['purchasing_component_vs_fixed_capacity_usd'])+D(best['scaling_component_vs_same_plan_fixed_usd']),D('15483.82'))

    def test_exact_usage_benchmark_distinct(self):
        best=self.selection()
        self.assertEqual(D(best['exact_usage_all_ondemand_benchmark_78d_usd']),D('43290.02'))
        self.assertEqual(best['modeled_difference_vs_exact_usage_usd'],'10041.78')

    def test_reliability_premium(self):
        a=self.selection()['simulation_cost_78d_usd']
        b=self.selection(rule='minimum_emergency_days_then_cost')['simulation_cost_78d_usd']
        self.assertEqual(D(b)-D(a),D('916.79'))

    def test_margin_revenue_explicitly_hypothetical(self):
        self.assertEqual(len(self.margins),12)
        self.assertTrue(all(r['revenue_actual_or_observed'].startswith('NO') for r in self.margins))

    def test_no_genuine_company_profit_margin_claim(self):
        self.assertTrue(all(r['excludes_all_other_business_expenses']=='YES' for r in self.margins))
        self.assertIn('Actual profit margin', [r['metric'] for r in load('day6_dashboard_kpi_data_contract.csv')])

    def test_margin_improvement_at_100k_assumed_revenue(self):
        best=next(r for r in self.margins if r['hypothetical_78d_revenue_usd']=='100000.00' and r['policy']=='cost_priority_model')
        self.assertEqual(best['difference_in_margin_vs_fixed_capacity_percentage_points'],'15.48')

    def test_implementation_sensitivity_disclosed(self):
        self.assertEqual(len(self.implementation),6)
        self.assertTrue(all(r['actual_implementation_cost_known']=='NO' for r in self.implementation))

    def test_unit_metrics_do_not_claim_attributable_unit_cost(self):
        self.assertEqual(len(self.unit),5)
        self.assertTrue(any('unverified' in x['interpretation'] for x in self.unit[2:]))

    def test_detect_deliberate_corruption(self):
        """The pipeline must reject changes to the previously verified cost identities."""
        old_data,old_out=mod.DATA,mod.OUT
        with tempfile.TemporaryDirectory() as td:
            tmp=Path(td)
            (tmp/'input').mkdir()
            (tmp/'out').mkdir()
            for name in ['focus_exercise_2026-q3.csv','northwind_orders_2026-q3.csv','week3_day5_scenario_scorecard.csv']:
                shutil.copyfile(old_data/name,tmp/'input'/name)
            p=tmp/'input'/'week3_day5_scenario_scorecard.csv'
            with p.open(encoding='utf-8',newline='') as f:
                reader=csv.DictReader(f); rows=list(reader);fields=reader.fieldnames
            rows[0]['simulation_cost_78d_usd']='999999.99'
            with p.open('w',encoding='utf-8',newline='') as f:
                w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
            try:
                mod.DATA=tmp/'input';mod.OUT=tmp/'out'
                with self.assertRaises(AssertionError):
                    mod.prepare()
            finally:
                mod.DATA=old_data;mod.OUT=old_out

    def test_prepared_outputs_exist(self):
        names=['day6_historical_commitment_reconciliation.csv','day6_modeled_strategy_comparison.csv','day6_nonoracle_candidate_scorecard.csv','day6_unit_cost_context.csv','day6_illustrative_margin_sensitivity.csv','day6_implementation_cost_sensitivity.csv','day6_dashboard_kpi_data_contract.csv','day6_local_validation_results.json']
        self.assertTrue(all((mod.OUT/n).is_file() for n in names))


if __name__=='__main__':
    unittest.main()
