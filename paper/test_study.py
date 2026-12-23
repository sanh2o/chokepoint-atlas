"""Verification tests for ChokepointAtlas reproducible study outputs & SHA256SUMS."""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

PAPER = Path(__file__).resolve().parent
RESULTS = PAPER / "results" / "study_results.json"
PDF = PAPER / "chokepoint_atlas_study.pdf"
SUMS = PAPER / "SHA256SUMS.txt"


class TestChokepointStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(RESULTS.read_text(encoding="utf-8"))

    def test_seed_and_structure(self):
        self.assertEqual(self.data["seed"], 20261223)
        for k in ["exp1_concentration", "exp2_red_sea", "exp3_climate", "exp4_borders", "exp5_taxonomy", "exp6_macro_passthrough"]:
            self.assertIn(k, self.data)

    def test_exp1_completeness(self):
        e1 = self.data["exp1_concentration"]
        self.assertEqual(e1["n_chokepoints"], 28)
        self.assertGreaterEqual(e1["n_global_ports"], 2000)
        self.assertGreater(e1["daily_rows"], 75000)
        self.assertGreater(e1["chokepoint_concentration"]["hhi"], 0)

    def test_exp2_red_sea_directionality(self):
        e2 = self.data["exp2_red_sea"]
        # Real-world Red Sea natural experiment: Bab el-Mandeb & Suez collapsed, Cape surged
        self.assertLess(e2["corridors"]["bab_el_mandeb"]["n_total"]["pct_change"], -30.0)
        self.assertLess(e2["corridors"]["suez"]["n_total"]["pct_change"], -25.0)
        self.assertGreater(e2["corridors"]["cape_good_hope"]["n_total"]["pct_change"], 15.0)
        self.assertGreater(e2["absorption_bab_el_mandeb_to_cape"]["n_total"]["absorption_pct"], 25.0)

    def test_exp3_climate_and_negative_controls(self):
        e3 = self.data["exp3_climate"]
        best = e3["panama_rolling_lags"][e3["panama_best_lag"]]
        self.assertGreater(best["pearson_r"], 0.15)
        self.assertLess(e3["panama_drought_2023_2024_transits"]["pct_change"], -10.0)
        # Bering thaw should carry far more transits than freezing days
        self.assertGreater(e3["bering_thaw_multiplier"], 1.5)
        # Open-ocean negative control should be much weaker than Panama's drought signal
        self.assertLess(abs(e3["negative_control_malacca_180d"]["pearson_r"]), abs(best["pearson_r"]))

    def test_exp4_borders_and_exp5_taxonomy(self):
        e4 = self.data["exp4_borders"]
        self.assertGreater(e4["borders"]["US-Mexico Border"]["top_ports"][0]["share_pct"], 25.0)
        e5 = self.data["exp5_taxonomy"]
        self.assertEqual(len(e5["taxonomy"]), 28)

    def test_v2_decomp_waterways_and_macro(self):
        cd = self.data["exp3_climate"]["confounding_decomposition"]
        for k in ["panama_180d", "malacca_180d", "gibraltar_180d"]:
            self.assertIn("M3_month_fe_redsea", cd[k])
        ms = self.data["exp3_climate"]["mississippi_waterway"]
        self.assertGreater(ms["n_days"], 2500)
        self.assertLess(ms["thebes_record_min_ft"], 5.0)
        stl = self.data["exp3_climate"]["st_lawrence_freeze"]
        self.assertGreater(stl["mean_days_lt_0c_per_yr"], 40.0)
        e6 = self.data["exp6_macro_passthrough"]
        self.assertGreater(len(e6["monthly_series"]), 70)
        self.assertIn("PCU483111483111", e6["modal_deltas"])

    def test_pdf_and_sha256sums(self):
        self.assertTrue(PDF.exists() and PDF.stat().st_size > 100_000)
        self.assertTrue(SUMS.exists())
        for line in SUMS.read_text(encoding="utf-8").strip().splitlines():
            digest, rel = line.split(None, 1)
            p = PAPER / rel.strip()
            self.assertTrue(p.exists(), f"Missing checksum target: {p}")
            actual = hashlib.sha256(p.read_bytes()).hexdigest()
            self.assertEqual(actual, digest, f"SHA-256 mismatch on {rel}")


if __name__ == "__main__":
    unittest.main()
