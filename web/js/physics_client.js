/* ChokepointAtlas — Client-side Deterministic Maritime, Rhine & Border Physics
 * Mirrors main/engine/maritime_physics.py exactly (parity-tested to < 1e-6).
 * Strictly pure JS, zero external network calls, zero eval.
 */
(function (root, factory) {
  if (typeof module !== "undefined" && module.exports) {
    module.exports = factory();
  } else {
    root.ChokepointPhysics = factory();
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const CO2_PER_TONNE_FUEL_VLSFO = 3.114;
  const NM_PER_DAY_AT_1_KNOT = 24.0;

  function round(val, dec) {
    const f = Math.pow(10, dec);
    return Math.round(val * f) / f;
  }

  function admiraltyDetourMetrics(opts) {
    const base_distance_nm = Number(opts.base_distance_nm);
    const detour_distance_nm = Number(opts.detour_distance_nm);
    const speed_knots = Number(opts.speed_knots);
    const ref_speed_knots = opts.ref_speed_knots !== undefined ? Number(opts.ref_speed_knots) : 18.0;
    const ref_fuel_t_per_day = opts.ref_fuel_t_per_day !== undefined ? Number(opts.ref_fuel_t_per_day) : 110.0;
    const base_roundtrip_days = opts.base_roundtrip_days !== undefined ? Number(opts.base_roundtrip_days) : 65.0;
    const annual_voyages = opts.annual_voyages !== undefined ? Number(opts.annual_voyages) : 2200.0;
    const disruption_share = opts.disruption_share !== undefined ? Number(opts.disruption_share) : 1.0;
    const fuel_price_usd_per_t = opts.fuel_price_usd_per_t !== undefined ? Number(opts.fuel_price_usd_per_t) : 600.0;
    const feu_per_voyage = opts.feu_per_voyage !== undefined ? Number(opts.feu_per_voyage) : 6500.0;

    if (base_distance_nm <= 0 || detour_distance_nm < 0 || speed_knots <= 0 || ref_speed_knots <= 0) {
      throw new Error("Distances and speeds must be positive (detour >= 0).");
    }
    if (disruption_share < 0 || disruption_share > 1) {
      throw new Error("disruption_share must be in [0, 1].");
    }

    const total_distance_nm = base_distance_nm + detour_distance_nm;
    const base_days = base_distance_nm / (NM_PER_DAY_AT_1_KNOT * speed_knots);
    const detour_days = total_distance_nm / (NM_PER_DAY_AT_1_KNOT * speed_knots);
    const extra_days_one_way = detour_days - base_days;
    const extra_days_roundtrip = 2.0 * extra_days_one_way;

    const speed_ratio = speed_knots / ref_speed_knots;
    const daily_fuel_t = ref_fuel_t_per_day * Math.pow(speed_ratio, 3);
    const base_voyage_fuel_t = base_days * daily_fuel_t;
    const detour_voyage_fuel_t = detour_days * daily_fuel_t;
    const extra_fuel_one_way_t = detour_voyage_fuel_t - base_voyage_fuel_t;
    const extra_co2_one_way_t = extra_fuel_one_way_t * CO2_PER_TONNE_FUEL_VLSFO;

    const fleet_absorption_pct = 100.0 * disruption_share * (extra_days_roundtrip / base_roundtrip_days);
    const schedule_hold_speed_kn = speed_knots * (total_distance_nm / base_distance_nm);
    const schedule_hold_fuel_multiplier = Math.pow(total_distance_nm / base_distance_nm, 3);

    const diverted_voyages = annual_voyages * disruption_share;
    const annual_extra_fuel_mt = (diverted_voyages * extra_fuel_one_way_t) / 1e6;
    const annual_extra_co2_mt = (diverted_voyages * extra_co2_one_way_t) / 1e6;
    const extra_fuel_cost_per_voyage_usd = extra_fuel_one_way_t * fuel_price_usd_per_t;
    const extra_fuel_cost_per_feu_usd = extra_fuel_cost_per_voyage_usd / Math.max(feu_per_voyage, 1.0);

    return {
      truth_tier: "ESTIMATED",
      base_days_one_way: round(base_days, 6),
      detour_days_one_way: round(detour_days, 6),
      extra_days_one_way: round(extra_days_one_way, 6),
      extra_days_roundtrip: round(extra_days_roundtrip, 6),
      daily_fuel_t: round(daily_fuel_t, 6),
      base_voyage_fuel_t: round(base_voyage_fuel_t, 6),
      detour_voyage_fuel_t: round(detour_voyage_fuel_t, 6),
      extra_fuel_one_way_t: round(extra_fuel_one_way_t, 6),
      extra_co2_one_way_t: round(extra_co2_one_way_t, 6),
      fleet_absorption_pct: round(fleet_absorption_pct, 6),
      schedule_hold_speed_kn: round(schedule_hold_speed_kn, 6),
      schedule_hold_fuel_multiplier: round(schedule_hold_fuel_multiplier, 6),
      annual_extra_fuel_mt: round(annual_extra_fuel_mt, 6),
      annual_extra_co2_mt: round(annual_extra_co2_mt, 6),
      extra_fuel_cost_per_voyage_usd: round(extra_fuel_cost_per_voyage_usd, 2),
      extra_fuel_cost_per_feu_usd: round(extra_fuel_cost_per_feu_usd, 4),
    };
  }

  function rhineKaubLoadFactor(gauge_cm, opts) {
    const o = opts || {};
    const max_draft_cm = o.max_draft_cm !== undefined ? Number(o.max_draft_cm) : 280.0;
    const empty_draft_cm = o.empty_draft_cm !== undefined ? Number(o.empty_draft_cm) : 55.0;
    const keel_clearance_cm = o.keel_clearance_cm !== undefined ? Number(o.keel_clearance_cm) : 20.0;
    const channel_offset_cm = o.channel_offset_cm !== undefined ? Number(o.channel_offset_cm) : 110.0;
    const water_depth_cm = Number(gauge_cm) + channel_offset_cm;
    const available_draft_cm = water_depth_cm - keel_clearance_cm;
    const effective_draft_cm = Math.max(empty_draft_cm, Math.min(max_draft_cm, available_draft_cm));
    const load_fraction = (effective_draft_cm - empty_draft_cm) / (max_draft_cm - empty_draft_cm);
    const barges_needed_multiplier = load_fraction > 0.05 ? round(1.0 / load_fraction, 4) : null;
    let regime = "critical_cliff";
    if (load_fraction >= 0.99) regime = "full_draft";
    else if (load_fraction >= 0.70) regime = "minor_restriction";
    else if (load_fraction >= 0.35) regime = "severe_low_water";
    return {
      truth_tier: "ESTIMATED",
      gauge_cm: Number(gauge_cm),
      water_depth_cm: round(water_depth_cm, 2),
      effective_draft_cm: round(effective_draft_cm, 2),
      load_factor_pct: round(load_fraction * 100.0, 4),
      barges_per_reference_cargo: barges_needed_multiplier,
      regime: regime,
    };
  }

  function borderClosureSpillback(opts) {
    const closure_hours = Number(opts.closure_hours);
    const arrival_rate = Number(opts.arrival_rate_trucks_per_hr);
    const service_rate = Number(opts.reopening_service_rate_trucks_per_hr);
    const truck_spacing_m = opts.truck_spacing_m !== undefined ? Number(opts.truck_spacing_m) : 24.0;
    const lanes = opts.lanes !== undefined ? Number(opts.lanes) : 2;
    const cargo_value = opts.cargo_value_per_truck_usd !== undefined ? Number(opts.cargo_value_per_truck_usd) : 125000.0;

    if (closure_hours < 0 || arrival_rate <= 0 || service_rate <= 0 || lanes <= 0 || truck_spacing_m <= 0) {
      throw new Error("Invalid border spillback parameters.");
    }
    const peak_queued_trucks = closure_hours * arrival_rate;
    const peak_queue_km = (peak_queued_trucks * truck_spacing_m) / (1000.0 * lanes);
    const delayed_cargo_value_musd = (peak_queued_trucks * cargo_value) / 1e6;
    const net_drain = service_rate - arrival_rate;
    const utilization = arrival_rate / service_rate;
    if (net_drain <= 0) {
      return {
        truth_tier: "ESTIMATED",
        closure_hours,
        arrival_rate_per_hr: arrival_rate,
        service_rate_per_hr: service_rate,
        utilization_rho: round(utilization, 6),
        stable_after_reopen: false,
        peak_queued_trucks: round(peak_queued_trucks, 4),
        peak_queue_km: round(peak_queue_km, 4),
        recovery_hours: null,
        total_duration_hours: null,
        total_delay_truck_hours: null,
        delayed_cargo_value_musd: round(delayed_cargo_value_musd, 2),
      };
    }
    const recovery_hours = peak_queued_trucks / net_drain;
    const total_delay_truck_hrs = 0.5 * (closure_hours + recovery_hours) * peak_queued_trucks;
    return {
      truth_tier: "ESTIMATED",
      closure_hours,
      arrival_rate_per_hr: arrival_rate,
      service_rate_per_hr: service_rate,
      utilization_rho: round(utilization, 6),
      stable_after_reopen: true,
      peak_queued_trucks: round(peak_queued_trucks, 4),
      peak_queue_km: round(peak_queue_km, 4),
      recovery_hours: round(recovery_hours, 4),
      total_duration_hours: round(closure_hours + recovery_hours, 4),
      total_delay_truck_hours: round(total_delay_truck_hrs, 2),
      delayed_cargo_value_musd: round(delayed_cargo_value_musd, 2),
    };
  }

  return {
    CO2_PER_TONNE_FUEL_VLSFO,
    admiraltyDetourMetrics,
    rhineKaubLoadFactor,
    borderClosureSpillback,
  };
});
