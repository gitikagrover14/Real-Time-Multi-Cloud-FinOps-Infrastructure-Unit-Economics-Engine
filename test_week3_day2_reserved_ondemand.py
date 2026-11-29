"""Regression tests for Taeyun's Week 3 Day 2 source comparisons.

Run from repository root:
  python -m unittest discover -s tests -p 'test_week3_day2_reserved_ondemand.py' -v
"""
import csv
import importlib.util
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
MOD = HERE / 'scripts' / 'taeyun_week3_day2_reserved_ondemand.py'
SOURCE = HERE / 'data' / 'taeyun' / 'week3' / 'focus_exercise_2026-q3.csv'
spec = importlib.util.spec_from_file_location('day2', MOD)
day2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(day2)


class TestDay2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        cls.result = day2.build(SOURCE, cls.dir)
        cls.cols, cls.rows = day2.read_billing(SOURCE)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_row_count(self):
        self.assertEqual(len(self.rows), 4433)

    def test_26_columns(self):
        self.assertEqual(len(self.cols), 26)

    def test_all_internal_validation(self):
        self.assertEqual(self.result['checks_passed'], self.result['checks_total'])
        self.assertGreaterEqual(self.result['checks_total'], 25)

    def test_list_baseline(self):
        self.assertEqual(self.result['historical_cost_baseline_usd']['ListCost'], '384715.51')

    def test_billed_baseline(self):
        self.assertEqual(self.result['historical_cost_baseline_usd']['BilledCost'], '332678.83')

    def test_effective_baseline(self):
        self.assertEqual(self.result['historical_cost_baseline_usd']['EffectiveCost'], '213887.47')

    def test_aws_used_and_unused(self):
        aws=self.result['comparison_rows'][0]
        self.assertEqual(aws['commitment_used_effective_usd'], '33803.00')
        self.assertEqual(aws['commitment_unused_effective_usd'], '3917.00')

    def test_aws_cash_vs_accrual(self):
        aws=self.result['comparison_rows'][0]
        self.assertEqual(aws['commitment_purchase_cash_billed_usd'], '149650.00')
        self.assertEqual(aws['commitment_total_effective_usd'], '37720.00')

    def test_aws_list_proxy_difference(self):
        aws=self.result['comparison_rows'][0]
        self.assertEqual(aws['on_demand_list_proxy_usd'], '46950.00')
        self.assertEqual(aws['q3_comparison_difference_usd'], '9230.00')

    def test_aws_daily_92_days_constant(self):
        with (self.dir/'day2_aws_daily_commitment.csv').open() as f:
            data=list(csv.DictReader(f))
        self.assertEqual(len(data),92)
        self.assertEqual(set(x['commitment_total_effective_usd'] for x in data),{'410.00'})

    def test_aws_unused_starts_aug_15(self):
        with (self.dir/'day2_aws_daily_commitment.csv').open() as f:
            data=list(csv.DictReader(f))
        days=[x['billing_date'] for x in data if int(x['unused_commitment_rows'])>0]
        self.assertEqual(len(days),47)
        self.assertEqual(min(days),'2026-08-15')

    def test_azure_reserved_cost_and_proxy(self):
        az=self.result['comparison_rows'][1]
        self.assertEqual(az['on_demand_list_proxy_usd'],'5086.68')
        self.assertEqual(az['commitment_total_effective_usd'],'3069.00')
        self.assertEqual(az['commitment_purchase_cash_billed_usd'],'3069.00')

    def test_azure_three_months(self):
        with (self.dir/'day2_azure_monthly_reservation.csv').open() as f:
            data=list(csv.DictReader(f))
        self.assertEqual([x['month'] for x in data], ['2026-07','2026-08','2026-09'])
        self.assertEqual([x['reservation_purchase_cash_usd'] for x in data],['1023.00']*3)

    def test_combined_advantage(self):
        total=self.result['comparison_rows'][2]
        self.assertEqual(total['q3_comparison_difference_usd'],'11247.68')
        self.assertEqual(total['savings_percent_of_list_proxy'],'21.61')

    def test_current_purchase_not_added_into_accrual(self):
        aws=self.result['comparison_rows'][0]
        self.assertLess(Decimal(aws['commitment_total_effective_usd']),Decimal(aws['commitment_purchase_cash_billed_usd']))

    def test_google_is_outside_comparison(self):
        self.assertNotIn('Google Cloud',[x['provider'] for x in self.result['comparison_rows']])

    def test_scenario_inputs_mark_future_rates_as_unknown(self):
        with (self.dir/'day2_scenario_input_contract.csv').open() as f:
            rows=list(csv.DictReader(f))
        a={r['input_id']:r for r in rows}
        self.assertEqual(a['on_demand_future_rate']['status'],'REQUIRES_HYPOTHESIS_OR_QUOTE')
        self.assertEqual(a['on_demand_future_rate']['value'],'')

    def test_bad_numeric_value_rejected(self):
        self.assertRaises(ValueError,day2.dec,'not a number')

    def test_removed_billing_column_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bad=Path(d)/'invalid.csv'
            bad.write_text('ProviderName,ListCost\nAWS,10\n',encoding='utf-8')
            with self.assertRaises(ValueError):
                day2.read_billing(bad)

    def test_validation_results_json(self):
        info=json.loads((self.dir/'day2_validation_results.json').read_text(encoding='utf-8'))
        self.assertEqual(info['checks_passed'],31)


if __name__=='__main__':
    unittest.main()
