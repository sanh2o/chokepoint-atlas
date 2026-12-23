"""Unit tests for ChokepointAtlas deterministic physics and statistical engines."""
from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.chokepoint_stats import (
    bootstrap_diff_pct,
    concentration_metrics,
    ols_newey_west,
    ols_newey_west_multi,
    paired_absorption_ratio,
)
from engine.maritime_physics import (
    admiralty_detour_metrics,
    border_closure_spillback,
    canal_slot_queue_check,
    mississippi_memphis_regime,
    rhine_kaub_load_factor,
)


class TestMaritimePhysics(unittest.TestCase):
    def test_cube_law_daily_fuel_scaling(self):
        r1 = admiralty_detour_metrics(10000, 0, speed_knots=10.0, ref_speed_knots=20.0, ref_fuel_t_per_day=160.0)
        self.assertAlmostEqual(r1["daily_fuel_t"], 20.0, places=5)  # (1/2)^3 = 1/8

    def test_voyage_fuel_scales_with_distance_and_v_squared(self):
        r_base = admiralty_detour_metrics(10000, 0, speed_knots=16.0, ref_speed_knots=16.0, ref_fuel_t_per_day=100.0)
        r_double_d = admiralty_detour_metrics(20000, 0, speed_knots=16.0, ref_speed_knots=16.0, ref_fuel_t_per_day=100.0)
        self.assertAlmostEqual(r_double_d["base_voyage_fuel_t"], 2.0 * r_base["base_voyage_fuel_t"], places=4)
        r_half_v = admiralty_detour_metrics(10000, 0, speed_knots=8.0, ref_speed_knots=16.0, ref_fuel_t_per_day=100.0)
        self.assertAlmostEqual(r_half_v["base_voyage_fuel_t"], 0.25 * r_base["base_voyage_fuel_t"], places=4)

    def test_zero_detour_zero_penalty(self):
        r = admiralty_detour_metrics(10000, 0, speed_knots=18.0, disruption_share=1.0)
        self.assertAlmostEqual(r["extra_days_one_way"], 0.0, places=6)
        self.assertAlmostEqual(r["extra_co2_one_way_t"], 0.0, places=6)
        self.assertAlmostEqual(r["fleet_absorption_pct"], 0.0, places=6)

    def test_fleet_absorption_linearity_in_share(self):
        r50 = admiralty_detour_metrics(10000, 3500, speed_knots=18.0, disruption_share=0.5)
        r100 = admiralty_detour_metrics(10000, 3500, speed_knots=18.0, disruption_share=1.0)
        self.assertAlmostEqual(r100["fleet_absorption_pct"], 2.0 * r50["fleet_absorption_pct"], places=5)

    def test_schedule_hold_fuel_multiplier_cubed(self):
        r = admiralty_detour_metrics(10000, 5000, speed_knots=16.0)
        self.assertAlmostEqual(r["schedule_hold_speed_kn"], 24.0, places=5)
        self.assertAlmostEqual(r["schedule_hold_fuel_multiplier"], 1.5 ** 3, places=5)

    def test_co2_factor_exact(self):
        r = admiralty_detour_metrics(10000, 3500, speed_knots=18.0)
        self.assertAlmostEqual(r["extra_co2_one_way_t"], r["extra_fuel_one_way_t"] * 3.114, places=3)

    def test_rhine_kaub_monotonic_cliff(self):
        levels = [30, 50, 78, 120, 160, 220, 300]
        loads = [rhine_kaub_load_factor(g)["load_factor_pct"] for g in levels]
        for a, b in zip(loads, loads[1:]):
            self.assertLessEqual(a, b)
        self.assertGreaterEqual(rhine_kaub_load_factor(300)["load_factor_pct"], 99.9)
        self.assertLess(rhine_kaub_load_factor(40)["load_factor_pct"], 35.0)
        self.assertLess(rhine_kaub_load_factor(25)["load_factor_pct"], 30.0)
        self.assertEqual(rhine_kaub_load_factor(25)["regime"], "critical_cliff")

    def test_border_spillback_stable_and_unstable(self):
        r = border_closure_spillback(closure_hours=4.0, arrival_rate_trucks_per_hr=300.0, reopening_service_rate_trucks_per_hr=400.0)
        self.assertTrue(r["stable_after_reopen"])
        self.assertAlmostEqual(r["peak_queued_trucks"], 1200.0)
        self.assertAlmostEqual(r["recovery_hours"], 12.0, places=4)
        self.assertAlmostEqual(r["total_delay_truck_hours"], 9600.0, places=2)

        ru = border_closure_spillback(closure_hours=2.0, arrival_rate_trucks_per_hr=300.0, reopening_service_rate_trucks_per_hr=250.0)
        self.assertFalse(ru["stable_after_reopen"])
        self.assertIsNone(ru["recovery_hours"])

    def test_canal_queue_oversaturation(self):
        stable = canal_slot_queue_check(20.0, 36.0)
        self.assertEqual(stable["regime"], "stable")
        self.assertGreater(stable["expected_wait_days"], 0)
        congested = canal_slot_queue_check(32.0, 36.0)
        self.assertEqual(congested["regime"], "hockey_stick_congestion")
        self.assertGreater(congested["expected_wait_days"], stable["expected_wait_days"])
        over = canal_slot_queue_check(25.0, 22.0)
        self.assertEqual(over["regime"], "oversaturated_reroute_or_backlog")
        self.assertIsNone(over["expected_wait_days"])


class TestChokepointStats(unittest.TestCase):
    def test_concentration_uniform_vs_monopoly(self):
        u = concentration_metrics([10, 10, 10, 10])
        self.assertAlmostEqual(u["hhi"], 2500.0, places=2)
        self.assertAlmostEqual(u["effective_n"], 4.0, places=3)
        self.assertAlmostEqual(u["gini"], 0.0, places=3)
        self.assertAlmostEqual(u["top1_share"], 0.25, places=4)

        m = concentration_metrics([1000, 0, 0])
        self.assertAlmostEqual(m["hhi"], 10000.0, places=2)
        self.assertAlmostEqual(m["effective_n"], 1.0, places=3)
        self.assertAlmostEqual(m["top1_share"], 1.0, places=4)

    def test_concentration_hhi_bounds(self):
        c = concentration_metrics([500, 200, 150, 100, 40, 10])
        self.assertTrue(0 < c["hhi"] <= 10000)
        self.assertTrue(1 <= c["effective_n"] <= 6)
        self.assertTrue(0 <= c["gini"] <= 1)

    def test_bootstrap_diff_pct_detects_drop(self):
        rng = np.random.default_rng(42)
        base = rng.normal(100, 5, size=200)
        shock = rng.normal(50, 5, size=200)
        res = bootstrap_diff_pct(base, shock, n_boot=500, seed=42)
        self.assertTrue(-55.0 < res["pct_change"] < -45.0)
        self.assertLess(res["welch_p"], 1e-20)

    def test_paired_absorption_ratio(self):
        p = paired_absorption_ratio(-40.0, 30.0)
        self.assertTrue(p["primary_declined"])
        self.assertAlmostEqual(p["absorption_ratio"], 0.75, places=4)
        self.assertAlmostEqual(p["absorption_pct"], 75.0, places=2)
        no = paired_absorption_ratio(10.0, 5.0)
        self.assertFalse(no["primary_declined"])

    def test_newey_west_recovers_slope(self):
        rng = np.random.default_rng(123)
        x = rng.normal(0, 1, size=300)
        noise = np.zeros(300)
        for i in range(1, 300):
            noise[i] = 0.6 * noise[i - 1] + rng.normal(0, 0.5)
        y = 10.0 + 2.5 * x + noise
        res = ols_newey_west(x, y, max_lag=10)
        self.assertAlmostEqual(res["slope"], 2.5, delta=0.25)
        self.assertLess(res["slope_p_nw"], 1e-10)
        self.assertGreater(res["r2"], 0.8)

    def test_mississippi_memphis_regime(self):
        self.assertEqual(mississippi_memphis_regime(12.0)["regime"], "normal")
        self.assertEqual(mississippi_memphis_regime(0.0)["regime"], "normal")
        self.assertEqual(mississippi_memphis_regime(-2.5)["regime"], "draft_watch")
        self.assertEqual(mississippi_memphis_regime(-7.0)["regime"], "severe_low_water")
        self.assertEqual(mississippi_memphis_regime(-11.5)["regime"], "historic_grounding_cliff")

    def test_newey_west_multi_matches_univariate_and_controls_confounder(self):
        rng = np.random.default_rng(7)
        x = rng.normal(0, 1, size=360)
        y = 5.0 + 1.8 * x + rng.normal(0, 0.4, size=360)
        u = ols_newey_west(x, y, max_lag=10)
        X = np.column_stack([np.ones(len(x)), x])
        m = ols_newey_west_multi(X, y, ["intercept", "x"], max_lag=10)
        self.assertAlmostEqual(u["slope"], m["coefficients"]["x"]["beta"], places=5)
        self.assertAlmostEqual(u["slope_se_nw"], m["coefficients"]["x"]["se_nw"], places=5)
        self.assertAlmostEqual(u["r2"], m["r2"], places=4)

        # Confounded regime shift: x drops by 2 and y drops by 10 after t=180, true slope = 0
        regime = (np.arange(360) >= 180).astype(float)
        xc = -2.0 * regime + rng.normal(0, 0.8, size=360)
        yc = 50.0 - 10.0 * regime + rng.normal(0, 1.0, size=360)
        raw = ols_newey_west(xc, yc, max_lag=10)
        self.assertGreater(raw["slope"], 2.0)  # spurious positive slope without control
        Xc = np.column_stack([np.ones(360), xc, regime])
        ctrl = ols_newey_west_multi(Xc, yc, ["intercept", "xc", "regime"], max_lag=10)
        self.assertAlmostEqual(ctrl["coefficients"]["xc"]["beta"], 0.0, delta=0.25)

    def test_invalid_inputs_raise(self):
        with self.assertRaises(ValueError):
            admiralty_detour_metrics(10000, -100, 18.0)
        with self.assertRaises(ValueError):
            admiralty_detour_metrics(10000, 100, 18.0, disruption_share=1.5)
        with self.assertRaises(ValueError):
            border_closure_spillback(-1, 100, 200)


if __name__ == "__main__":
    unittest.main()
