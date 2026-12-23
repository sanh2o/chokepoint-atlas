"""
ChokepointAtlas — Deterministic Maritime, Inland-Waterway & Border Queueing Physics.

Zero-LLM, exact physical equations with explicit epistemic tags (MEASURED/ESTIMATED/ASSUMED).
Mirrored byte-for-logic in main/web/js/physics_client.js (parity tested to < 1e-6).
"""
from __future__ import annotations

import math
from typing import Any

# Emission factor: IMO Fourth GHG Study (2020) VLSFO / HFO tank-to-wake factor
CO2_PER_TONNE_FUEL_VLSFO = 3.114  # t CO2 / t fuel (ASSUMED standard VLSFO factor)
NM_PER_DAY_AT_1_KNOT = 24.0


def admiralty_detour_metrics(
    base_distance_nm: float,
    detour_distance_nm: float,
    speed_knots: float,
    ref_speed_knots: float = 18.0,
    ref_fuel_t_per_day: float = 110.0,
    base_roundtrip_days: float = 65.0,
    annual_voyages: float = 2200.0,
    disruption_share: float = 1.0,
    fuel_price_usd_per_t: float = 600.0,
    feu_per_voyage: float = 6500.0,
) -> dict[str, Any]:
    """
    Admiralty cube-law voyage physics:
      P(v) = P_0 * (v / v_0)^3          [propulsion power]
      F_daily(v) = F_0 * (v / v_0)^3    [daily bunker consumption, t/day]
      E_voyage(d, v) = (d / (24*v)) * F_0 * (v / v_0)^3 = (d / 24) * F_0 * v^2 / v_0^3

    Also computes fleet capacity absorption (extra roundtrip time / baseline roundtrip)
    and equivalent extra speed needed to hold transit schedule constant.
    """
    if base_distance_nm <= 0 or detour_distance_nm < 0 or speed_knots <= 0 or ref_speed_knots <= 0:
        raise ValueError("Distances and speeds must be positive (detour >= 0).")
    if not (0.0 <= disruption_share <= 1.0):
        raise ValueError("disruption_share must be in [0, 1].")

    total_distance_nm = base_distance_nm + detour_distance_nm
    base_days = base_distance_nm / (NM_PER_DAY_AT_1_KNOT * speed_knots)
    detour_days = total_distance_nm / (NM_PER_DAY_AT_1_KNOT * speed_knots)
    extra_days_one_way = detour_days - base_days
    extra_days_roundtrip = 2.0 * extra_days_one_way

    speed_ratio = speed_knots / ref_speed_knots
    daily_fuel_t = ref_fuel_t_per_day * (speed_ratio ** 3)
    base_voyage_fuel_t = base_days * daily_fuel_t
    detour_voyage_fuel_t = detour_days * daily_fuel_t
    extra_fuel_one_way_t = detour_voyage_fuel_t - base_voyage_fuel_t
    extra_co2_one_way_t = extra_fuel_one_way_t * CO2_PER_TONNE_FUEL_VLSFO

    # Effective fleet capacity absorbed (%) for a service loop under given disruption_share
    fleet_absorption_pct = 100.0 * disruption_share * (extra_days_roundtrip / base_roundtrip_days)

    # Speed required to keep the ONE-WAY voyage time unchanged (schedule-holding speed-up)
    schedule_hold_speed_kn = speed_knots * (total_distance_nm / base_distance_nm)
    schedule_hold_fuel_multiplier = (total_distance_nm / base_distance_nm) ** 3

    # Annualized aggregate impact (one-way voyages diverted = annual_voyages * disruption_share)
    diverted_voyages = annual_voyages * disruption_share
    annual_extra_fuel_mt = (diverted_voyages * extra_fuel_one_way_t) / 1e6
    annual_extra_co2_mt = (diverted_voyages * extra_co2_one_way_t) / 1e6
    extra_fuel_cost_per_voyage_usd = extra_fuel_one_way_t * fuel_price_usd_per_t
    extra_fuel_cost_per_feu_usd = extra_fuel_cost_per_voyage_usd / max(feu_per_voyage, 1.0)

    return {
        "truth_tier": "ESTIMATED",
        "inputs": {
            "base_distance_nm": base_distance_nm,
            "detour_distance_nm": detour_distance_nm,
            "speed_knots": speed_knots,
            "ref_speed_knots": ref_speed_knots,
            "ref_fuel_t_per_day": ref_fuel_t_per_day,
            "base_roundtrip_days": base_roundtrip_days,
            "disruption_share": disruption_share,
            "fuel_price_usd_per_t": fuel_price_usd_per_t,
        },
        "base_days_one_way": round(base_days, 6),
        "detour_days_one_way": round(detour_days, 6),
        "extra_days_one_way": round(extra_days_one_way, 6),
        "extra_days_roundtrip": round(extra_days_roundtrip, 6),
        "daily_fuel_t": round(daily_fuel_t, 6),
        "base_voyage_fuel_t": round(base_voyage_fuel_t, 6),
        "detour_voyage_fuel_t": round(detour_voyage_fuel_t, 6),
        "extra_fuel_one_way_t": round(extra_fuel_one_way_t, 6),
        "extra_co2_one_way_t": round(extra_co2_one_way_t, 6),
        "fleet_absorption_pct": round(fleet_absorption_pct, 6),
        "schedule_hold_speed_kn": round(schedule_hold_speed_kn, 6),
        "schedule_hold_fuel_multiplier": round(schedule_hold_fuel_multiplier, 6),
        "annual_extra_fuel_mt": round(annual_extra_fuel_mt, 6),
        "annual_extra_co2_mt": round(annual_extra_co2_mt, 6),
        "extra_fuel_cost_per_voyage_usd": round(extra_fuel_cost_per_voyage_usd, 2),
        "extra_fuel_cost_per_feu_usd": round(extra_fuel_cost_per_feu_usd, 4),
    }


def rhine_kaub_load_factor(
    gauge_cm: float,
    max_draft_cm: float = 280.0,
    empty_draft_cm: float = 55.0,
    keel_clearance_cm: float = 20.0,
    channel_offset_cm: float = 110.0,
) -> dict[str, Any]:
    """
    Physical inland-barge payload load-factor curve at Rhine Kaub (km 546.23).

    Water depth above channel bed ≈ gauge_cm + channel_offset_cm.
    Usable draft = clip(water_depth - keel_clearance_cm, empty_draft_cm, max_draft_cm).
    Note: Actual hull block coefficient is slightly nonlinear; linear immersion above
    empty draft captures the dominant low-water capacity cliff (standard river-transport
    engineering approximation; e.g., Jonkeren et al. 2007).
    """
    if max_draft_cm <= empty_draft_cm:
        raise ValueError("max_draft_cm must exceed empty_draft_cm.")
    water_depth_cm = gauge_cm + channel_offset_cm
    available_draft_cm = water_depth_cm - keel_clearance_cm
    effective_draft_cm = max(empty_draft_cm, min(max_draft_cm, available_draft_cm))
    load_fraction = (effective_draft_cm - empty_draft_cm) / (max_draft_cm - empty_draft_cm)
    # Navigable cliff: below 15% payload many large 110m vessels stop commercial calls
    barges_needed_multiplier = (1.0 / load_fraction) if load_fraction > 0.05 else math.inf
    return {
        "truth_tier": "ESTIMATED",
        "gauge_cm": float(gauge_cm),
        "water_depth_cm": round(water_depth_cm, 2),
        "effective_draft_cm": round(effective_draft_cm, 2),
        "load_factor_pct": round(load_fraction * 100.0, 4),
        "barges_per_reference_cargo": None if math.isinf(barges_needed_multiplier) else round(barges_needed_multiplier, 4),
        "regime": (
            "full_draft" if load_fraction >= 0.99
            else "minor_restriction" if load_fraction >= 0.70
            else "severe_low_water" if load_fraction >= 0.35
            else "critical_cliff"
        ),
    }


def border_closure_spillback(
    closure_hours: float,
    arrival_rate_trucks_per_hr: float,
    reopening_service_rate_trucks_per_hr: float,
    truck_spacing_m: float = 24.0,
    lanes: int = 2,
    cargo_value_per_truck_usd: float = 125000.0,
) -> dict[str, Any]:
    """
    Deterministic fluid-queue spillback model for a temporary border bridge/lane closure
    (or canal lock outage).

    During closure: queue grows at rate lambda = arrival_rate.
    Peak queue = closure_hours * lambda.
    After reopening: net drain rate = mu - lambda.
    If mu <= lambda, queue never clears (unstable regime).
    """
    if closure_hours < 0 or arrival_rate_trucks_per_hr <= 0 or reopening_service_rate_trucks_per_hr <= 0:
        raise ValueError("Rates must be positive and closure_hours >= 0.")
    if lanes <= 0 or truck_spacing_m <= 0:
        raise ValueError("lanes and truck_spacing_m must be positive.")

    peak_queued_trucks = closure_hours * arrival_rate_trucks_per_hr
    peak_queue_km = (peak_queued_trucks * truck_spacing_m) / (1000.0 * lanes)
    delayed_cargo_value_musd = (peak_queued_trucks * cargo_value_per_truck_usd) / 1e6

    net_drain = reopening_service_rate_trucks_per_hr - arrival_rate_trucks_per_hr
    utilization = arrival_rate_trucks_per_hr / reopening_service_rate_trucks_per_hr

    if net_drain <= 0:
        recovery_hours = None
        total_delay_truck_hrs = None
        stable = False
    else:
        recovery_hours = peak_queued_trucks / net_drain
        # Area of triangle = 0.5 * base (closure + recovery) * height (peak_queued_trucks)
        total_delay_truck_hrs = 0.5 * (closure_hours + recovery_hours) * peak_queued_trucks
        stable = True

    return {
        "truth_tier": "ESTIMATED",
        "closure_hours": float(closure_hours),
        "arrival_rate_per_hr": float(arrival_rate_trucks_per_hr),
        "service_rate_per_hr": float(reopening_service_rate_trucks_per_hr),
        "utilization_rho": round(utilization, 6),
        "stable_after_reopen": stable,
        "peak_queued_trucks": round(peak_queued_trucks, 4),
        "peak_queue_km": round(peak_queue_km, 4),
        "recovery_hours": None if recovery_hours is None else round(recovery_hours, 4),
        "total_duration_hours": None if recovery_hours is None else round(closure_hours + recovery_hours, 4),
        "total_delay_truck_hours": None if total_delay_truck_hrs is None else round(total_delay_truck_hrs, 2),
        "delayed_cargo_value_musd": round(delayed_cargo_value_musd, 2),
    }


def canal_slot_queue_check(
    arrival_rate_per_day: float,
    slot_capacity_per_day: float,
    cv_service: float = 0.35,
) -> dict[str, Any]:
    """
    Kingman / Pollaczek-Khinchine style wait-time approximation for canal lock queues
    when daily transit slots are cut (e.g., Panama Canal 36 -> 22 -> 18).
    """
    if slot_capacity_per_day <= 0 or arrival_rate_per_day < 0:
        raise ValueError("Invalid canal arrival/capacity rates.")
    rho = arrival_rate_per_day / slot_capacity_per_day
    if rho >= 1.0:
        return {
            "truth_tier": "ESTIMATED",
            "rho": round(rho, 4),
            "regime": "oversaturated_reroute_or_backlog",
            "expected_wait_days": None,
            "excess_arrivals_per_day": round(arrival_rate_per_day - slot_capacity_per_day, 4),
        }
    # M/G/1 Kingman approximation scaled to single pooled lock queue
    wq_days = (rho / (1.0 - rho)) * ((1.0 + cv_service ** 2) / 2.0) * (1.0 / slot_capacity_per_day)
    return {
        "truth_tier": "ESTIMATED",
        "rho": round(rho, 4),
        "regime": "stable" if rho < 0.85 else "hockey_stick_congestion",
        "expected_wait_days": round(wq_days, 4),
        "excess_arrivals_per_day": 0.0,
    }


def mississippi_memphis_regime(gage_ft: float) -> dict[str, Any]:
    """
    Deterministic operational regime classification for USGS 07032000 (Mississippi River
    at Memphis, TN) calibrated to published USACE / NWS Lower Mississippi low-water thresholds.
    Historic lows: Oct 2022 (~ -10.8 ft), Oct 2023 (~ -12.0 ft).
    """
    g = float(gage_ft)
    if g >= 0.0:
        regime, note = "normal", "Standard tow draft & barge count"
    elif g >= -5.0:
        regime, note = "draft_watch", "Elevated dredging; minor light-loading"
    elif g >= -9.0:
        regime, note = "severe_low_water", "Material tow-size & draft reductions"
    else:
        regime, note = "historic_grounding_cliff", "Channel bottlenecks & temporary closures"
    return {
        "truth_tier": "ESTIMATED",
        "gage_ft": round(g, 2),
        "regime": regime,
        "note": note,
    }
