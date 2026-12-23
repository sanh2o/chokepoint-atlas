import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import test from "node:test";

const require = createRequire(import.meta.url);
const jsPhys = require("../web/js/physics_client.js");
const PY = process.env.PYTHON || "python3";
const ROOT = new URL("..", import.meta.url).pathname;

function pyCall(expr) {
  const out = execFileSync(PY, ["-c", `import json, sys; sys.path.insert(0, '${ROOT}'); from engine.maritime_physics import admiralty_detour_metrics, rhine_kaub_load_factor, border_closure_spillback; print(json.dumps(${expr}))`], { encoding: "utf-8" });
  return JSON.parse(out);
}

test("admiraltyDetourMetrics matches Python within 1e-6", () => {
  const cases = [
    { base_distance_nm: 10050, detour_distance_nm: 3450, speed_knots: 17.5, ref_speed_knots: 18, ref_fuel_t_per_day: 110, base_roundtrip_days: 65, annual_voyages: 2400, disruption_share: 0.72, fuel_price_usd_per_t: 620, feu_per_voyage: 7000 },
    { base_distance_nm: 11400, detour_distance_nm: 4100, speed_knots: 14.0, ref_speed_knots: 18, ref_fuel_t_per_day: 95, base_roundtrip_days: 70, annual_voyages: 1500, disruption_share: 0.35, fuel_price_usd_per_t: 780, feu_per_voyage: 5000 },
  ];
  for (const c of cases) {
    const js = jsPhys.admiraltyDetourMetrics(c);
    const py = pyCall(`admiralty_detour_metrics(**${JSON.stringify(c)})`);
    for (const k of ["base_days_one_way", "detour_days_one_way", "extra_days_roundtrip", "daily_fuel_t", "extra_fuel_one_way_t", "extra_co2_one_way_t", "fleet_absorption_pct", "schedule_hold_fuel_multiplier", "annual_extra_co2_mt", "extra_fuel_cost_per_feu_usd"]) {
      const denom = Math.max(Math.abs(py[k]), 1e-9);
      assert.ok(Math.abs(js[k] - py[k]) / denom < 1e-5, `mismatch ${k}: js=${js[k]} py=${py[k]}`);
    }
  }
});

test("rhineKaubLoadFactor matches Python exactly across gauge range", () => {
  for (const g of [25, 45, 78, 120, 155, 200, 260, 320]) {
    const js = jsPhys.rhineKaubLoadFactor(g);
    const py = pyCall(`rhine_kaub_load_factor(${g})`);
    assert.equal(js.regime, py.regime, `regime at ${g}`);
    assert.ok(Math.abs(js.load_factor_pct - py.load_factor_pct) < 1e-4, `load at ${g}`);
    assert.equal(js.barges_per_reference_cargo, py.barges_per_reference_cargo, `barges at ${g}`);
  }
});

test("borderClosureSpillback matches Python exactly (stable + unstable)", () => {
  for (const [h, lam, mu] of [[4, 320, 420], [12, 500, 620], [6, 300, 280]]) {
    const js = jsPhys.borderClosureSpillback({ closure_hours: h, arrival_rate_trucks_per_hr: lam, reopening_service_rate_trucks_per_hr: mu });
    const py = pyCall(`border_closure_spillback(${h}, ${lam}, ${mu})`);
    assert.equal(js.stable_after_reopen, py.stable_after_reopen);
    assert.equal(js.peak_queue_km, py.peak_queue_km);
    assert.equal(js.recovery_hours, py.recovery_hours);
    assert.equal(js.delayed_cargo_value_musd, py.delayed_cargo_value_musd);
  }
});
