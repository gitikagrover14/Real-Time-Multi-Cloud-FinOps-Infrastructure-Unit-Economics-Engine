"""Independent tests for Taeyun Week 3 Day 4 what-if scaling scenario engine."""
import csv
import importlib.util
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MOD=ROOT/'scripts'/'taeyun_week3_day4_dynamic_scaling.py'
spec=importlib.util.spec_from_file_location('day4_scaling',MOD)
scaling=importlib.util.module_from_spec(spec);spec.loader.exec_module(scaling)
DATA=ROOT/'data'/'taeyun'/'week3'/'day3_daily_scenario_detail.csv'
MATRIX=ROOT/'data'/'taeyun'/'week3'/'day3_combined_scenario_matrix.csv'

class Day4ValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grouped=scaling.read_day3(DATA)

    def setUp(self):
        self.aws=scaling.get_profile_series(self.grouped,'AWS','0','1.00')

    def test_source_has_60_provider_policies(self):self.assertEqual(len(self.grouped),60)
    def test_source_5520_provider_days(self):self.assertEqual(sum(map(len,self.grouped.values())),5520)
    def test_source_has_full_q3_range(self):
        self.assertEqual(self.aws[0]['date'].isoformat(),'2026-07-01')
        self.assertEqual(self.aws[-1]['date'].isoformat(),'2026-09-30')
    def test_78_days_after_14_day_calibration(self):
        stats,rows=scaling.simulate_provider(self.aws,'fixed_peak_calibration')
        self.assertEqual(stats['evaluation_days'],78)
        self.assertEqual(rows[0]['date'],'2026-07-15')
    def test_day3_awslists_sum(self):
        d=sum((r['demand'] for r in self.aws),D('0'))
        self.assertEqual(d,D('46950.00'))
    def test_day3_azure_list_sum(self):
        x=scaling.get_profile_series(self.grouped,'Microsoft','0','1.00')
        self.assertEqual(sum((r['demand'] for r in x),D('0')),D('5086.68'))
    def test_zero_commitment_no_fixed_cost(self):
        self.assertEqual(sum((r['fixed'] for r in self.aws),D('0')),0)
    def test_reference_commitment_fixed_reconciles(self):
        a=scaling.get_profile_series(self.grouped,'AWS','1.00','1.00')
        z=scaling.get_profile_series(self.grouped,'Microsoft','1.00','1.00')
        self.assertEqual(sum((x['fixed'] for x in a+z),D('0')),D('40789.00'))
    def test_spike_only_5_days(self):
        ordinary=scaling.get_profile_series(self.grouped,'AWS','0','1.00')
        shock=scaling.get_profile_series(self.grouped,'AWS','0','spike_sep14_18')
        changed=[(a,b) for a,b in zip(ordinary,shock) if a['demand']!=b['demand']]
        self.assertEqual(len(changed),5)
        self.assertEqual(changed[0][0]['date'].isoformat(),'2026-09-14')
    def test_spike_demand_multiplied_1point6(self):
        base=scaling.get_profile_series(self.grouped,'AWS','0','1.00')[75]
        shock=scaling.get_profile_series(self.grouped,'AWS','0','spike_sep14_18')[75]
        self.assertEqual(shock['demand'],base['demand']*D('1.60'))
    def test_unknown_scaler_fails(self):
        with self.assertRaises(ValueError):
            scaling.provision('bad_name',[D('10')]*92,14,D('10'),D('9'),D('9'))
    def test_non_numeric_rejected(self):
        with self.assertRaises(ValueError):scaling.dec('not a number')
    def test_non_finite_rejected(self):
        with self.assertRaises(ValueError):scaling.dec('NaN')
    def test_nearest_rank_p90(self):
        self.assertEqual(scaling.nearest_rank([D(i) for i in range(1,11)],D('.90')),D(9))
    def test_fixed_peak_is_constant(self):
        stats,rows=scaling.simulate_provider(self.aws,'fixed_peak_calibration')
        self.assertEqual(len({r['planned_on_demand_capacity_proxy_usd'] for r in rows}),1)
        self.assertEqual(stats['scale_changes'],0)
    def test_lag1_does_not_use_current_day(self):
        series=[D('1')]*92
        series[14]=D('150')
        capacity=scaling.provision('lag1_buffer_10pct',series,14,D('1'),D('1'),D('1'))
        self.assertEqual(capacity,D('1.1'))
    def test_emergency_fallback_preserves_required_usage(self):
        stats,rows=scaling.simulate_provider(self.aws,'lag1_buffer_10pct')
        self.assertTrue(all(r['emergency_on_demand_proxy_usd'] +
            r['planned_on_demand_capacity_proxy_usd'] >=
            r['required_on_demand_proxy_usd'] for r in rows))
    def test_oracle_has_zero_emergency(self):
        _,rows=scaling.simulate_provider(self.aws,'perfect_daily_oracle')
        self.assertTrue(all(r['emergency_on_demand_proxy_usd']==0 for r in rows))
    def test_fixed_commitment_is_same_across_scaling_policies(self):
        a,_=scaling.simulate_provider(self.aws,'fixed_peak_calibration')
        b,_=scaling.simulate_provider(self.aws,'lag1_buffer_10pct')
        self.assertEqual(a['fixed_commitment_cost_usd'],b['fixed_commitment_cost_usd'])
    def test_cost_identity_daily(self):
        _,rows=scaling.simulate_provider(self.aws,'ramp_limited_lag1')
        for r in rows:
            self.assertEqual(r['simulation_total_usd'],r['fixed_commitment_cost_usd']+
               r['planned_capacity_charge_usd']+r['emergency_charge_usd']+r['resize_overhead_usd'])
    def test_simulation_no_negative_spend(self):
        for policy in scaling.POLICIES:
            _,rows=scaling.simulate_provider(self.aws,policy)
            self.assertTrue(all(r['simulation_total_usd']>=0 for r in rows))
    def test_source_malformed_shape_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'tiny.csv';path.write_text('provider,date\nAWS,2026-07-01\n')
            with self.assertRaises(ValueError):scaling.read_day3(path)
    def test_build_recreates_expected_counts_and_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            s,rows=scaling.build(DATA,MATRIX,out)
            self.assertEqual(len(rows),72)
            self.assertEqual(s['totals']['provider_scenarios'],144)
            self.assertEqual(s['totals']['provider_day_rows'],11232)
            self.assertTrue(all(c['passed'] for c in s['checks']))
            with (out/'day4_scaling_policy_results.csv').open() as f:
                observed=list(csv.DictReader(f))
            self.assertEqual(len(observed),72)
    def test_comparator_no_double_count_fixed_cost(self):
        with tempfile.TemporaryDirectory() as tmp:
            _,rows=scaling.build(DATA,MATRIX,Path(tmp))
            baseline=[r for r in rows if r['demand_profile']=='1.00' and r['purchasing_plan']=='reference_size']
            self.assertTrue(all(D(r['fixed_commitment_cost_usd'])==D('34587.00') for r in baseline))
            self.assertTrue(all(D(r['required_on_demand_proxy_usd'])==D(0) for r in baseline))
    def test_stagnant_full_commitment_has_no_scaling_advantage(self):
        with tempfile.TemporaryDirectory() as tmp:
            _,rows=scaling.build(DATA,MATRIX,Path(tmp))
            cases=[r for r in rows if r['demand_profile']=='1.00' and r['purchasing_plan']=='reference_size']
            self.assertTrue(all(D(r['difference_vs_static_peak_usd'])==0 for r in cases))

if __name__=='__main__':unittest.main()
