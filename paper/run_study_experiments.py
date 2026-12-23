#!/usr/bin/env python3
"""
ChokepointAtlas — Five Reproducible Empirical Experiments (Seed 20261223)
Produces single-source-of-truth main/paper/results/study_results.json used by
the LaTeX monograph, publication figures, web observatory, and short script.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data_raw"
OUT_JSON = ROOT / "paper" / "results" / "study_results.json"
WEB_PAPER = ROOT / "web" / "paper"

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

SEED = 20261223

# Assumed detour distances (nm) and corridor benchmarks — explicitly tagged ASSUMED/ESTIMATED
CORRIDOR_DETOUR_SPECS: dict[str, dict[str, Any]] = {
    "chokepoint1": {"name": "Suez Canal", "detour_nm": 3450, "has_sea_bypass": True, "bypass_label": "Cape of Good Hope", "region": "EMEA"},
    "chokepoint2": {"name": "Panama Canal", "detour_nm": 4500, "has_sea_bypass": True, "bypass_label": "Cape Horn / US Landbridge", "region": "Americas"},
    "chokepoint3": {"name": "Bosporus Strait", "detour_nm": 9999, "has_sea_bypass": False, "bypass_label": "None (land rail/pipe only)", "region": "EMEA"},
    "chokepoint4": {"name": "Bab el-Mandeb Strait", "detour_nm": 3450, "has_sea_bypass": True, "bypass_label": "Cape of Good Hope", "region": "EMEA"},
    "chokepoint5": {"name": "Malacca Strait", "detour_nm": 1200, "has_sea_bypass": True, "bypass_label": "Lombok / Sunda / Makassar", "region": "Asia-Pacific"},
    "chokepoint6": {"name": "Strait of Hormuz", "detour_nm": 9999, "has_sea_bypass": False, "bypass_label": "Limited pipelines only", "region": "EMEA"},
    "chokepoint7": {"name": "Cape of Good Hope", "detour_nm": 0, "has_sea_bypass": True, "bypass_label": "Open Southern Ocean", "region": "EMEA"},
    "chokepoint8": {"name": "Gibraltar Strait", "detour_nm": 9999, "has_sea_bypass": False, "bypass_label": "None (Suez East only)", "region": "EMEA"},
    "chokepoint9": {"name": "Dover Strait", "detour_nm": 400, "has_sea_bypass": True, "bypass_label": "No sea bypass (wide lane)", "region": "EMEA"},
    "chokepoint10": {"name": "Oresund Strait", "detour_nm": 150, "has_sea_bypass": True, "bypass_label": "Great Belt", "region": "EMEA"},
    "chokepoint11": {"name": "Taiwan Strait", "detour_nm": 350, "has_sea_bypass": True, "bypass_label": "East of Taiwan / Luzon", "region": "Asia-Pacific"},
    "chokepoint12": {"name": "Korea Strait", "detour_nm": 600, "has_sea_bypass": True, "bypass_label": "Pacific coast of Japan", "region": "Asia-Pacific"},
    "chokepoint13": {"name": "Tsugaru Strait", "detour_nm": 450, "has_sea_bypass": True, "bypass_label": "La Perouse / Pacific", "region": "Asia-Pacific"},
    "chokepoint14": {"name": "Luzon Strait", "detour_nm": 900, "has_sea_bypass": True, "bypass_label": "Philippine Sea / Mindoro", "region": "Asia-Pacific"},
    "chokepoint15": {"name": "Lombok Strait", "detour_nm": 250, "has_sea_bypass": True, "bypass_label": "Malacca / Ombai", "region": "Asia-Pacific"},
    "chokepoint16": {"name": "Ombai Strait", "detour_nm": 300, "has_sea_bypass": True, "bypass_label": "Lombok / Wetar", "region": "Asia-Pacific"},
    "chokepoint17": {"name": "Bohai Strait", "detour_nm": 9999, "has_sea_bypass": False, "bypass_label": "None (inland Bohai Sea)", "region": "Asia-Pacific"},
    "chokepoint18": {"name": "Torres Strait", "detour_nm": 1600, "has_sea_bypass": True, "bypass_label": "South of Australia", "region": "Asia-Pacific"},
    "chokepoint19": {"name": "Sunda Strait", "detour_nm": 350, "has_sea_bypass": True, "bypass_label": "Malacca / Lombok", "region": "Asia-Pacific"},
    "chokepoint20": {"name": "Makassar Strait", "detour_nm": 400, "has_sea_bypass": True, "bypass_label": "Java Sea / Maluku", "region": "Asia-Pacific"},
    "chokepoint21": {"name": "Magellan Strait", "detour_nm": 350, "has_sea_bypass": True, "bypass_label": "Cape Horn / Drake Passage", "region": "Americas"},
    "chokepoint22": {"name": "Yucatan Channel", "detour_nm": 550, "has_sea_bypass": True, "bypass_label": "Florida / Windward", "region": "Americas"},
    "chokepoint23": {"name": "Windward Passage", "detour_nm": 300, "has_sea_bypass": True, "bypass_label": "Mona Passage", "region": "Americas"},
    "chokepoint24": {"name": "Mona Passage", "detour_nm": 300, "has_sea_bypass": True, "bypass_label": "Windward / Anegada", "region": "Americas"},
    "chokepoint25": {"name": "Balabac Strait", "detour_nm": 400, "has_sea_bypass": True, "bypass_label": "Makassar / Mindoro", "region": "Asia-Pacific"},
    "chokepoint26": {"name": "Bering Strait", "detour_nm": 3800, "has_sea_bypass": True, "bypass_label": "Suez / Panama (winter ice)", "region": "Arctic"},
    "chokepoint27": {"name": "Mindoro Strait", "detour_nm": 350, "has_sea_bypass": True, "bypass_label": "Balabac / Luzon", "region": "Asia-Pacific"},
    "chokepoint28": {"name": "Kerch Strait", "detour_nm": 9999, "has_sea_bypass": False, "bypass_label": "None (Sea of Azov)", "region": "EMEA"},
}


def exp1_global_concentration(meta: pd.DataFrame, daily: pd.DataFrame, ports: pd.DataFrame, bts: pd.DataFrame) -> dict[str, Any]:
    # Annualized cargo capacity & vessel counts across 28 chokepoints (use 2019-2025 full years if available, else all days annualized)
    daily["year"] = pd.to_datetime(daily["date"]).dt.year
    # Compute full-year 2023 baseline and latest 365-day window
    max_date = pd.to_datetime(daily["date"]).max()
    win_start = max_date - pd.Timedelta(days=364)
    recent = daily[pd.to_datetime(daily["date"]) >= win_start]
    pre = daily[(daily["year"] >= 2019) & (daily["year"] <= 2022)]

    cp_summary = []
    for _, row in meta.iterrows():
        pid = row["portid"]
        sub_all = daily[daily["portid"] == pid]
        sub_pre = pre[pre["portid"] == pid]
        sub_rec = recent[recent["portid"] == pid]
        n_days = max(len(sub_all), 1)
        ann_cap_mt = (sub_all["capacity"].sum() / n_days) * 365.0 / 1e6
        ann_transits = (sub_all["n_total"].sum() / n_days) * 365.0
        rec_cap_mt = (sub_rec["capacity"].sum() / max(len(sub_rec), 1)) * 365.0 / 1e6
        pre_cap_mt = (sub_pre["capacity"].sum() / max(len(sub_pre), 1)) * 365.0 / 1e6
        mix = {
            k: round(float(sub_all[f"n_{k}"].sum() / max(sub_all["n_total"].sum(), 1) * 100.0), 2)
            for k in ["container", "tanker", "dry_bulk", "roro", "general_cargo"]
        }
        cp_summary.append({
            "portid": pid,
            "name": row["portname"],
            "lat": round(float(row["lat"]), 4),
            "lon": round(float(row["lon"]), 4),
            "ann_capacity_mt": round(float(ann_cap_mt), 2),
            "ann_transits": round(float(ann_transits), 1),
            "pre_2019_2022_cap_mt": round(float(pre_cap_mt), 2),
            "recent_365d_cap_mt": round(float(rec_cap_mt), 2),
            "pct_change_cap_vs_pre": round(float((rec_cap_mt - pre_cap_mt) / pre_cap_mt * 100.0), 2) if pre_cap_mt > 0 else 0.0,
            "daily_cv_transits": round(float(sub_all["n_total"].std() / max(sub_all["n_total"].mean(), 1e-9)), 4),
            "vessel_mix_pct": mix,
            "industry_top1": "" if pd.isna(row.get("industry_top1")) else str(row.get("industry_top1")),
            "industry_top2": "" if pd.isna(row.get("industry_top2")) else str(row.get("industry_top2")),
            "industry_top3": "" if pd.isna(row.get("industry_top3")) else str(row.get("industry_top3")),
        })
    cp_summary.sort(key=lambda d: -d["ann_capacity_mt"])
    cp_conc = concentration_metrics([d["ann_capacity_mt"] for d in cp_summary])

    # Port concentration across countries (PortWatch 2,071 ports)
    ports["share_imp"] = pd.to_numeric(ports["share_country_maritime_import"], errors="coerce").fillna(0)
    ports["share_exp"] = pd.to_numeric(ports["share_country_maritime_export"], errors="coerce").fillna(0)
    ports["vessel_total"] = pd.to_numeric(ports["vessel_count_total"], errors="coerce").fillna(0)

    country_rows = []
    for iso3, g in ports.groupby("ISO3"):
        if not isinstance(iso3, str) or len(iso3) != 3:
            continue
        imp_vals = g["share_imp"].values
        tot_imp = float(imp_vals.sum())
        if tot_imp <= 0:
            imp_vals = g["vessel_total"].values
        c_met = concentration_metrics(imp_vals)
        top_port = g.sort_values("share_imp", ascending=False).iloc[0]
        if c_met["n"] == 0:
            continue
        country_rows.append({
            "iso3": iso3,
            "country": str(top_port["country"]),
            "continent": str(top_port.get("continent", "")),
            "n_ports": int(len(g)),
            "top_port_name": str(top_port["portname"]),
            "top1_import_share_pct": round(c_met["top1_share"] * 100.0, 2),
            "hhi": c_met["hhi"],
            "effective_ports": round(c_met["effective_n"], 2),
        })
    country_rows.sort(key=lambda d: -d["top1_import_share_pct"])
    single_port_ge70 = sum(1 for c in country_rows if c["top1_import_share_pct"] >= 70.0)
    single_port_ge50 = sum(1 for c in country_rows if c["top1_import_share_pct"] >= 50.0)
    multi_port_countries = [c for c in country_rows if c["n_ports"] >= 3]
    multi_ge50 = sum(1 for c in multi_port_countries if c["top1_import_share_pct"] >= 50.0)
    multi_ge70 = sum(1 for c in multi_port_countries if c["top1_import_share_pct"] >= 70.0)

    # Global port vessel-count concentration
    port_global_conc = concentration_metrics(ports["vessel_total"].values)

    # US-Canada & US-Mexico BTS truck concentration (2019-2026)
    bts_trucks = bts[bts["measure"] == "Trucks"].copy()
    border_conc = {}
    for bname, gb in bts_trucks.groupby("border"):
        by_port = gb.groupby(["port_code", "port_name", "state"], as_index=False)["value"].sum().sort_values("value", ascending=False)
        cm = concentration_metrics(by_port["value"].values)
        border_conc[str(bname)] = {
            **cm,
            "top5_ports": [
                {"port_code": str(r["port_code"]), "port_name": str(r["port_name"]), "state": str(r["state"]),
                 "total_trucks": int(r["value"]), "share_pct": round(float(r["value"] / by_port["value"].sum() * 100.0), 2)}
                for _, r in by_port.head(5).iterrows()
            ],
        }

    return {
        "truth_tier": "MEASURED",
        "daily_rows": int(len(daily)),
        "date_min": str(daily["date"].min()),
        "date_max": str(daily["date"].max()),
        "n_chokepoints": int(len(cp_summary)),
        "chokepoint_concentration": cp_conc,
        "chokepoints_ranked": cp_summary,
        "n_global_ports": int(len(ports)),
        "n_countries": int(len(country_rows)),
        "global_port_vessel_concentration": port_global_conc,
        "countries_top1_ge70_pct": int(single_port_ge70),
        "countries_top1_ge50_pct": int(single_port_ge50),
        "multi_port_countries_n": int(len(multi_port_countries)),
        "multi_port_ge50_pct": int(multi_ge50),
        "multi_port_ge70_pct": int(multi_ge70),
        "median_country_top1_share_pct": round(float(np.median([c["top1_import_share_pct"] for c in country_rows])), 2),
        "countries_concentration": country_rows,
        "bts_border_concentration": border_conc,
    }


def exp2_red_sea_experiment(daily: pd.DataFrame) -> dict[str, Any]:
    """
    Natural Experiment: Nov 2023 Red Sea crisis (Suez chokepoint1, Bab el-Mandeb chokepoint4)
    vs. Cape of Good Hope (chokepoint7).
    Baseline: 2022-01-01 to 2023-10-31 (normal post-COVID pre-crisis).
    Crisis: 2024-01-01 to latest date in dataset.
    """
    d = daily.copy()
    d["dt"] = pd.to_datetime(d["date"])
    base_mask = (d["dt"] >= "2022-01-01") & (d["dt"] <= "2023-10-31")
    crisis_mask = d["dt"] >= "2024-01-01"

    corridors = {"suez": "chokepoint1", "bab_el_mandeb": "chokepoint4", "cape_good_hope": "chokepoint7"}
    vessel_classes = ["n_total", "n_container", "n_tanker", "n_dry_bulk", "n_roro", "n_general_cargo", "capacity"]

    results: dict[str, Any] = {}
    for label, pid in corridors.items():
        sub = d[d["portid"] == pid]
        res_c = {}
        for col in vessel_classes:
            b = sub.loc[base_mask.loc[sub.index], col].values
            c = sub.loc[crisis_mask.loc[sub.index], col].values
            res_c[col] = bootstrap_diff_pct(b, c, n_boot=2000, seed=SEED)
        results[label] = res_c

    # Paired rerouting absorption: Bab el-Mandeb -> Cape of Good Hope
    absorption_bem = {}
    absorption_suez = {}
    for col in ["n_total", "n_container", "n_tanker", "n_dry_bulk", "n_roro", "capacity"]:
        absorption_bem[col] = paired_absorption_ratio(
            results["bab_el_mandeb"][col]["delta_abs"],
            results["cape_good_hope"][col]["delta_abs"],
        )
        absorption_suez[col] = paired_absorption_ratio(
            results["suez"][col]["delta_abs"],
            results["cape_good_hope"][col]["delta_abs"],
        )

    # Cube-law physics sweep across ship speeds 14..21 kn for Asia-Europe (10,050 nm base + 3,450 nm detour)
    speed_sweep = []
    # Scale annual diverted one-way voyages from measured container drop at Bab el-Mandeb
    bem_cont_drop_per_day = max(0.0, -results["bab_el_mandeb"]["n_container"]["delta_abs"])
    annual_diverted_containers = bem_cont_drop_per_day * 365.0
    for spd in [14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0]:
        phys = admiralty_detour_metrics(
            base_distance_nm=10050.0,
            detour_distance_nm=3450.0,
            speed_knots=spd,
            ref_speed_knots=18.0,
            ref_fuel_t_per_day=110.0,
            base_roundtrip_days=65.0,
            annual_voyages=annual_diverted_containers,
            disruption_share=1.0,
            fuel_price_usd_per_t=600.0,
            feu_per_voyage=6500.0,
        )
        speed_sweep.append({
            "speed_kn": spd,
            "extra_days_one_way": round(phys["extra_days_one_way"], 2),
            "extra_days_roundtrip": round(phys["extra_days_roundtrip"], 2),
            "fleet_absorption_pct": round(phys["fleet_absorption_pct"], 2),
            "extra_fuel_one_way_t": round(phys["extra_fuel_one_way_t"], 1),
            "extra_co2_one_way_t": round(phys["extra_co2_one_way_t"], 1),
            "annual_extra_co2_mt": round(phys["annual_extra_co2_mt"], 2),
            "extra_fuel_cost_per_feu_usd": round(phys["extra_fuel_cost_per_feu_usd"], 1),
        })

    # Monthly smoothed curves for chart/paper (2019-2026)
    d["month"] = d["dt"].dt.strftime("%Y-%m-01")
    monthly = {}
    for label, pid in corridors.items():
        m = d[d["portid"] == pid].groupby("month", as_index=False).agg(
            n_total=("n_total", "mean"),
            n_container=("n_container", "mean"),
            n_tanker=("n_tanker", "mean"),
            n_dry_bulk=("n_dry_bulk", "mean"),
            cap_mt=("capacity", lambda s: s.mean() / 1e6),
        )
        monthly[label] = [
            {
                "date": r["month"],
                "n_total": round(float(r["n_total"]), 2),
                "n_container": round(float(r["n_container"]), 2),
                "n_tanker": round(float(r["n_tanker"]), 2),
                "n_dry_bulk": round(float(r["n_dry_bulk"]), 2),
                "cap_mt": round(float(r["cap_mt"]), 3),
            }
            for _, r in m.iterrows()
        ]

    # Ever Given blockage week check (2021-03-23 to 2021-03-29)
    eg_sub = d[(d["portid"] == "chokepoint1") & (d["dt"] >= "2021-03-23") & (d["dt"] <= "2021-03-29")]
    eg_pre = d[(d["portid"] == "chokepoint1") & (d["dt"] >= "2021-02-01") & (d["dt"] <= "2021-03-22")]
    ever_given = {
        "blockage_mean_transits": round(float(eg_sub["n_total"].mean()), 2) if len(eg_sub) else None,
        "pre_mean_transits": round(float(eg_pre["n_total"].mean()), 2) if len(eg_pre) else None,
        "min_day_transits": int(eg_sub["n_total"].min()) if len(eg_sub) else None,
    }

    return {
        "truth_tier": "ESTIMATED",
        "baseline_window": "2022-01-01 to 2023-10-31",
        "crisis_window": f"2024-01-01 to {d['date'].max()}",
        "corridors": results,
        "absorption_bab_el_mandeb_to_cape": absorption_bem,
        "absorption_suez_to_cape": absorption_suez,
        "measured_diverted_container_voyages_per_yr": round(float(annual_diverted_containers), 1),
        "cube_law_speed_sweep": speed_sweep,
        "ever_given_2021": ever_given,
        "monthly_series": monthly,
    }


def exp3_climate_elasticity(daily: pd.DataFrame, climate: pd.DataFrame, pegel: dict[str, Any]) -> dict[str, Any]:
    """
    Hydro-climate elasticity across:
    - Panama Canal (chokepoint2) vs Gatun Lake rolling rainfall anomaly (30/90/180/365d)
    - Bering Strait (chokepoint26) vs daily temperature (freeze-thaw window)
    - Negative Controls: Malacca (chokepoint5) & Gibraltar (chokepoint8) rainfall vs transits
    - Rhine Kaub live PEGELONLINE gauge calibration + draft-load cliff table
    """
    clim = climate.copy()
    clim["precip_mm"] = pd.to_numeric(clim["precip_mm"], errors="coerce").fillna(0)
    clim["temp_c"] = pd.to_numeric(clim["temp_c"], errors="coerce")
    clim["gust_max_kmh"] = pd.to_numeric(clim["gust_max_kmh"], errors="coerce")

    def merge_node(node_id: str, cp_id: str) -> pd.DataFrame:
        c = clim[clim["node_id"] == node_id].sort_values("date").copy()
        for w in [30, 90, 180, 365]:
            roll = c["precip_mm"].rolling(w, min_periods=max(10, w // 2)).sum()
            mu, sd = roll.mean(), roll.std()
            c[f"precip_z_{w}d"] = (roll - mu) / (sd if sd > 1e-9 else 1.0)
            c[f"temp_roll_{w}d"] = c["temp_c"].rolling(w, min_periods=max(10, w // 2)).mean()
        p = daily[daily["portid"] == cp_id][["date", "n_total", "capacity", "n_container", "n_tanker", "n_dry_bulk"]].copy()
        m = pd.merge(p, c, on="date", how="inner").sort_values("date").reset_index(drop=True)
        m["cap_mt"] = m["capacity"] / 1e6
        return m

    # Panama rolling lag sweep
    pan = merge_node("panama_gatun", "chokepoint2")
    pan_lags = {}
    best_lag, best_r = None, -1.0
    for w in [30, 90, 180, 365]:
        col = f"precip_z_{w}d"
        sub = pan.dropna(subset=[col, "n_total"])
        reg = ols_newey_west(sub[col].values, sub["n_total"].values, max_lag=30)
        pan_lags[f"{w}d"] = reg
        if abs(reg["pearson_r"]) > best_r:
            best_r = abs(reg["pearson_r"])
            best_lag = f"{w}d"

    # Panama 2023-24 drought peak vs pre-drought 2019-2022
    pan["dt"] = pd.to_datetime(pan["date"])
    pan_drought = pan[(pan["dt"] >= "2023-11-01") & (pan["dt"] <= "2024-05-31")]
    pan_base = pan[(pan["dt"] >= "2019-01-01") & (pan["dt"] <= "2022-12-31")]
    pan_shock = bootstrap_diff_pct(pan_base["n_total"].values, pan_drought["n_total"].values, n_boot=2000, seed=SEED)
    pan_cap_shock = bootstrap_diff_pct(pan_base["cap_mt"].values, pan_drought["cap_mt"].values, n_boot=2000, seed=SEED)

    # Queue check during Panama slot restriction (36 -> 22 -> 18 daily slots)
    pan_queues = {
        "normal_36": canal_slot_queue_check(29.0, 36.0),
        "restricted_24": canal_slot_queue_check(29.0, 24.0),
        "peak_drought_22": canal_slot_queue_check(22.0, 24.0),
        "severe_18": canal_slot_queue_check(24.0, 18.0),
    }

    # Negative controls: Malacca & Gibraltar rainfall 180d anomaly vs daily transits
    mal = merge_node("malacca_strait", "chokepoint5")
    gib = merge_node("gibraltar_strait", "chokepoint8")
    mal_reg = ols_newey_west(mal.dropna(subset=["precip_z_180d"])["precip_z_180d"].values, mal.dropna(subset=["precip_z_180d"])["n_total"].values, max_lag=30)
    gib_reg = ols_newey_west(gib.dropna(subset=["precip_z_180d"])["precip_z_180d"].values, gib.dropna(subset=["precip_z_180d"])["n_total"].values, max_lag=30)

    # Bering Strait temperature freeze-thaw control
    ber = merge_node("bering_strait", "chokepoint26")
    ber_reg = ols_newey_west(ber.dropna(subset=["temp_c"])["temp_c"].values, ber.dropna(subset=["temp_c"])["n_total"].values, max_lag=30)
    ber_sub = ber.copy()
    ber_sub["season"] = np.where(ber_sub["temp_c"] >= 0.0, "thaw_ge_0c", "freeze_lt_0c")
    ber_thaw_mean = float(ber_sub[ber_sub["season"] == "thaw_ge_0c"]["n_total"].mean())
    ber_frz_mean = float(ber_sub[ber_sub["season"] == "freeze_lt_0c"]["n_total"].mean())

    # Cape of Good Hope wind-gust hazard (> 60 km/h gale days per year)
    cape = clim[clim["node_id"] == "cape_good_hope"].copy()
    cape["year"] = pd.to_datetime(cape["date"]).dt.year
    cape_gale_days_per_yr = float((cape["gust_max_kmh"] >= 60.0).sum() / max(cape["year"].nunique(), 1))
    bem_c = clim[clim["node_id"] == "bab_el_mandeb"].copy()
    bem_gale_days_per_yr = float((bem_c["gust_max_kmh"] >= 60.0).sum() / max(pd.to_datetime(bem_c["date"]).dt.year.nunique(), 1))

    # Rhine Kaub live PEGELONLINE calibration + cliff curve
    cur_meas = None
    for ts in pegel.get("station", {}).get("timeseries", []):
        if ts.get("shortname") == "W":
            cur_meas = ts.get("currentMeasurement")
    hist = pegel.get("measurements_p30d", [])
    hist_vals = [float(x["value"]) for x in hist if x.get("value") is not None]
    kaub_latest_cm = float(cur_meas["value"]) if cur_meas and cur_meas.get("value") is not None else (hist_vals[-1] if hist_vals else 140.0)
    kaub_curve = [rhine_kaub_load_factor(g) for g in [25, 40, 60, 78, 100, 120, 150, 180, 210, 240, 280]]

    # Monthly Panama series for plots
    pan["month"] = pan["dt"].dt.strftime("%Y-%m-01")
    pan_monthly = pan.groupby("month", as_index=False).agg(
        n_total=("n_total", "mean"),
        cap_mt=("cap_mt", "mean"),
        precip_z_180d=("precip_z_180d", "mean"),
        precip_z_365d=("precip_z_365d", "mean"),
        precip_mm=("precip_mm", "sum"),
    )
    pan_monthly_list = [
        {
            "date": r["month"],
            "n_total": round(float(r["n_total"]), 2),
            "cap_mt": round(float(r["cap_mt"]), 3),
            "precip_z_180d": round(float(r["precip_z_180d"]), 3) if pd.notna(r["precip_z_180d"]) else None,
            "precip_z_365d": round(float(r["precip_z_365d"]), 3) if pd.notna(r["precip_z_365d"]) else None,
            "precip_mm": round(float(r["precip_mm"]), 1),
        }
        for _, r in pan_monthly.iterrows()
    ]

    def _nested_models(df_node: pd.DataFrame, col: str) -> dict[str, Any]:
        sub = df_node.dropna(subset=[col, "n_total"]).copy()
        dts = pd.to_datetime(sub["date"])
        xv = sub[col].values
        yv = sub["n_total"].values
        months = dts.dt.month.values
        red_sea = (dts >= pd.Timestamp("2023-11-15")).astype(float).values
        m1 = ols_newey_west_multi(np.column_stack([np.ones(len(xv)), xv]), yv, ["intercept", "x"], max_lag=30)
        # 11 calendar-month dummies (Jan = reference)
        fe_cols = [(months == m).astype(float) for m in range(2, 13)]
        m2_names = ["intercept", "x"] + [f"m{m}" for m in range(2, 13)]
        m2 = ols_newey_west_multi(np.column_stack([np.ones(len(xv)), xv, *fe_cols]), yv, m2_names, max_lag=30)
        m3_names = m2_names + ["red_sea"]
        m3 = ols_newey_west_multi(np.column_stack([np.ones(len(xv)), xv, *fe_cols, red_sea]), yv, m3_names, max_lag=30)
        out_m = {}
        for key, mod in [("M1_raw", m1), ("M2_month_fe", m2), ("M3_month_fe_redsea", m3)]:
            cx = mod["coefficients"]["x"]
            out_m[key] = {
                "n": mod["n"],
                "beta": cx["beta"],
                "se_nw": cx["se_nw"],
                "t_nw": cx["t_nw"],
                "p_nw": cx["p_nw"],
                "r2": mod["r2"],
                "red_sea_beta": mod["coefficients"]["red_sea"]["beta"] if "red_sea" in mod["coefficients"] else None,
                "red_sea_p_nw": mod["coefficients"]["red_sea"]["p_nw"] if "red_sea" in mod["coefficients"] else None,
            }
        return out_m

    confounding_decomp = {
        "panama_180d": _nested_models(pan, "precip_z_180d"),
        "panama_365d": _nested_models(pan, "precip_z_365d"),
        "malacca_180d": _nested_models(mal, "precip_z_180d"),
        "gibraltar_180d": _nested_models(gib, "precip_z_180d"),
    }

    # USGS Mississippi River (Thebes 07022000 gage ft + Memphis 07032000 discharge cfs)
    miss_path = RAW / "usgs_mississippi_memphis.parquet"
    miss_out: dict[str, Any] = {}
    if miss_path.exists():
        ms = pd.read_parquet(miss_path).sort_values("date").copy()
        ms["dt"] = pd.to_datetime(ms["date"])
        ms["year"] = ms["dt"].dt.year
        ms["month"] = ms["dt"].dt.strftime("%Y-%m-01")
        th = ms.dropna(subset=["thebes_gage_ft"])
        mm = ms.dropna(subset=["memphis_cfs"])
        th_min_row = th.loc[th["thebes_gage_ft"].idxmin()]
        mm_min_row = mm.loc[mm["memphis_cfs"].idxmin()]
        annual_stats = []
        for yr, g in ms.groupby("year"):
            gt = g["thebes_gage_ft"].dropna()
            gm = g["memphis_cfs"].dropna()
            annual_stats.append({
                "year": int(yr),
                "thebes_min_ft": round(float(gt.min()), 2) if len(gt) else None,
                "thebes_days_lt_5ft": int((gt < 5.0).sum()),
                "thebes_days_lt_2ft": int((gt < 2.0).sum()),
                "memphis_min_kcfs": round(float(gm.min() / 1000.0), 1) if len(gm) else None,
            })
        ms_monthly = ms.groupby("month", as_index=False).agg(
            thebes_mean_ft=("thebes_gage_ft", "mean"),
            thebes_min_ft=("thebes_gage_ft", "min"),
            memphis_mean_kcfs=("memphis_cfs", lambda s: s.mean() / 1000.0),
        )
        miss_out = {
            "truth_tier": "MEASURED",
            "sites": "USGS 07022000 (Thebes, IL gage ft) & 07032000 (Memphis, TN discharge cfs)",
            "n_days": int(len(ms)),
            "date_min": str(ms["date"].min()),
            "date_max": str(ms["date"].max()),
            "thebes_latest_ft": round(float(th.iloc[-1]["thebes_gage_ft"]), 2),
            "thebes_record_min_ft": round(float(th_min_row["thebes_gage_ft"]), 2),
            "thebes_record_min_date": str(th_min_row["date"]),
            "thebes_days_lt_5ft": int((th["thebes_gage_ft"] < 5.0).sum()),
            "thebes_days_lt_2ft": int((th["thebes_gage_ft"] < 2.0).sum()),
            "memphis_latest_kcfs": round(float(mm.iloc[-1]["memphis_cfs"] / 1000.0), 1),
            "memphis_record_min_kcfs": round(float(mm_min_row["memphis_cfs"] / 1000.0), 1),
            "memphis_record_min_date": str(mm_min_row["date"]),
            "memphis_days_lt_200kcfs": int((mm["memphis_cfs"] < 200000.0).sum()),
            "memphis_p10_kcfs": round(float(np.percentile(mm["memphis_cfs"], 10) / 1000.0), 1),
            "annual": annual_stats,
            "monthly": [
                {
                    "date": str(r["month"]),
                    "thebes_mean_ft": round(float(r["thebes_mean_ft"]), 2) if pd.notna(r["thebes_mean_ft"]) else None,
                    "thebes_min_ft": round(float(r["thebes_min_ft"]), 2) if pd.notna(r["thebes_min_ft"]) else None,
                    "memphis_mean_kcfs": round(float(r["memphis_mean_kcfs"]), 1) if pd.notna(r["memphis_mean_kcfs"]) else None,
                }
                for _, r in ms_monthly.iterrows()
            ],
        }

    # St. Lawrence Seaway (Cornwall ERA5 winter freeze window)
    stl_out: dict[str, Any] = {}
    stl = clim[clim["node_id"] == "st_lawrence_cornwall"].copy()
    if not stl.empty:
        stl["year"] = pd.to_datetime(stl["date"]).dt.year
        stl_annual = []
        for yr, g in stl.groupby("year"):
            t = pd.to_numeric(g["temp_c"], errors="coerce").dropna()
            fdd = float(np.sum(np.maximum(0.0, -t.values)))
            stl_annual.append({
                "year": int(yr),
                "days_lt_0c": int((t < 0.0).sum()),
                "days_lt_m5c": int((t < -5.0).sum()),
                "fdd_c_days": round(fdd, 1),
                "min_temp_c": round(float(t.min()), 1),
            })
        stl_out = {
            "truth_tier": "MEASURED",
            "node": "St. Lawrence Seaway / Cornwall (45.02N, 74.73W)",
            "mean_days_lt_0c_per_yr": round(float(np.mean([a["days_lt_0c"] for a in stl_annual])), 1),
            "mean_fdd_c_days": round(float(np.mean([a["fdd_c_days"] for a in stl_annual])), 1),
            "typical_closure_note": "Seaway locks typically close late Dec to late Mar (~80–90 d winter ice outage).",
            "annual": stl_annual,
        }

    return {
        "truth_tier": "ESTIMATED",
        "panama_best_lag": best_lag,
        "panama_rolling_lags": pan_lags,
        "confounding_decomposition": confounding_decomp,
        "panama_drought_2023_2024_transits": pan_shock,
        "panama_drought_2023_2024_capacity_mt": pan_cap_shock,
        "panama_slot_queues": pan_queues,
        "panama_monthly": pan_monthly_list,
        "negative_control_malacca_180d": mal_reg,
        "negative_control_gibraltar_180d": gib_reg,
        "bering_temp_regression": ber_reg,
        "bering_thaw_mean_transits": round(ber_thaw_mean, 3),
        "bering_freeze_mean_transits": round(ber_frz_mean, 3),
        "bering_thaw_multiplier": round(ber_thaw_mean / max(ber_frz_mean, 0.001), 2),
        "cape_gale_days_per_yr_ge60kmh": round(cape_gale_days_per_yr, 1),
        "bab_el_mandeb_gale_days_per_yr_ge60kmh": round(bem_gale_days_per_yr, 1),
        "rhine_kaub_latest_cm": kaub_latest_cm,
        "rhine_kaub_latest_load": rhine_kaub_load_factor(kaub_latest_cm),
        "rhine_kaub_p30d_min_cm": round(min(hist_vals), 1) if hist_vals else None,
        "rhine_kaub_p30d_max_cm": round(max(hist_vals), 1) if hist_vals else None,
        "rhine_kaub_cliff_curve": kaub_curve,
        "mississippi_waterway": miss_out,
        "st_lawrence_freeze": stl_out,
    }


def exp4_land_borders(bts: pd.DataFrame) -> dict[str, Any]:
    """
    US-Canada & US-Mexico BTS monthly border crossings (2019-2026) +
    deterministic bridge closure spillback curves.
    """
    b = bts.copy()
    b["dt"] = pd.to_datetime(b["date"])
    trucks = b[b["measure"] == "Trucks"].copy()
    trains = b[b["measure"] == "Trains"].copy()

    borders_out = {}
    for border_name in ["US-Canada Border", "US-Mexico Border"]:
        gt = trucks[trucks["border"] == border_name]
        gr = trains[trains["border"] == border_name]
        by_port = gt.groupby(["port_code", "port_name", "state", "lat", "lon"], as_index=False)["value"].sum().sort_values("value", ascending=False)
        conc = concentration_metrics(by_port["value"].values)
        monthly = gt.groupby("date", as_index=False)["value"].sum().sort_values("date")
        borders_out[border_name] = {
            "concentration": conc,
            "total_trucks_2019_2026": int(gt["value"].sum()),
            "total_trains_2019_2026": int(gr["value"].sum()),
            "top_ports": [
                {
                    "port_code": str(r["port_code"]),
                    "port_name": str(r["port_name"]),
                    "state": str(r["state"]),
                    "lat": round(float(r["lat"]), 4),
                    "lon": round(float(r["lon"]), 4),
                    "trucks_total": int(r["value"]),
                    "avg_trucks_per_day": round(float(r["value"] / (max(gt["date"].nunique(), 1) * 30.4375)), 1),
                    "share_pct": round(float(r["value"] / by_port["value"].sum() * 100.0), 2),
                }
                for _, r in by_port.head(10).iterrows()
            ],
            "monthly_trucks": [{"date": str(r["date"]), "value": int(r["value"])} for _, r in monthly.iterrows()],
        }

    # Detroit (port_code 3801) Feb 2022 Ambassador Bridge blockade check vs Feb 2019/2021/2023 baseline
    det = trucks[trucks["port_code"].astype(str) == "3801"].copy()
    det_feb22 = det[det["date"] == "2022-02-01"]["value"].sum()
    det_feb_base = det[det["date"].isin(["2019-02-01", "2023-02-01", "2024-02-01"])]["value"].mean()
    det_apr20 = det[det["date"] == "2020-04-01"]["value"].sum()
    det_apr_base = det[det["date"].isin(["2019-04-01", "2022-04-01", "2023-04-01"])]["value"].mean()

    # Deterministic closure spillback sweeps (2, 6, 12, 24, 48, 72, 144 h)
    # Using approximate peak-hour truck arrival rates scaled from observed BTS monthly counts
    archetypes = [
        {"name": "Laredo (US–MX)", "port_code": "2304", "lam": 420.0, "mu": 540.0, "lanes": 4},
        {"name": "Detroit / Ambassador (US–CA)", "port_code": "3801", "lam": 310.0, "mu": 395.0, "lanes": 3},
        {"name": "Buffalo–Niagara (US–CA)", "port_code": "0901", "lam": 170.0, "mu": 225.0, "lanes": 2},
        {"name": "Blaine (US–CA)", "port_code": "3004", "lam": 85.0, "mu": 120.0, "lanes": 2},
    ]
    spillback = []
    for arc in archetypes:
        curve = [
            border_closure_spillback(h, arc["lam"], arc["mu"], lanes=arc["lanes"])
            for h in [2, 6, 12, 24, 48, 72, 144]
        ]
        spillback.append({**arc, "curve": curve})

    return {
        "truth_tier": "ESTIMATED",
        "borders": borders_out,
        "detroit_anomalies": {
            "feb_2022_trucks": int(det_feb22),
            "feb_peer_mean_trucks": round(float(det_feb_base), 1) if np.isfinite(det_feb_base) else None,
            "feb_2022_pct_vs_peer": round(float((det_feb22 - det_feb_base) / det_feb_base * 100.0), 2) if np.isfinite(det_feb_base) and det_feb_base > 0 else None,
            "apr_2020_trucks": int(det_apr20),
            "apr_peer_mean_trucks": round(float(det_apr_base), 1) if np.isfinite(det_apr_base) else None,
            "apr_2020_pct_vs_peer": round(float((det_apr20 - det_apr_base) / det_apr_base * 100.0), 2) if np.isfinite(det_apr_base) and det_apr_base > 0 else None,
        },
        "spillback_archetypes": spillback,
    }


def exp5_fragility_taxonomy(exp1: dict[str, Any], exp2: dict[str, Any], exp3: dict[str, Any]) -> dict[str, Any]:
    """
    Transparent, reproducible 2-axis taxonomy across all 28 maritime chokepoints:
      - X-axis: Physical Throughput Scale (log-normalized annual capacity Mt/yr, 0..100)
      - Y-axis: Composite Empirical Fragility / Detour Penalty (0..100):
          40% detour / no-bypass penalty (0 = open ocean, 100 = no maritime bypass)
          35% observed shock drawdown / volatility (recent vs pre drawdown + daily CV)
          25% single-class or hydro-climate exposure (max vessel-class share or climate sensitivity)
    """
    cps = exp1["chokepoints_ranked"]
    max_log_cap = max(math.log10(max(c["ann_capacity_mt"], 1.0)) for c in cps)
    min_log_cap = min(math.log10(max(c["ann_capacity_mt"], 1.0)) for c in cps)

    items = []
    for c in cps:
        pid = c["portid"]
        spec = CORRIDOR_DETOUR_SPECS.get(pid, {"detour_nm": 1000, "has_sea_bypass": True, "bypass_label": "Unknown", "region": "Global"})
        scale_score = 100.0 * (math.log10(max(c["ann_capacity_mt"], 1.0)) - min_log_cap) / max(max_log_cap - min_log_cap, 1e-6)

        if not spec["has_sea_bypass"]:
            detour_score = 95.0
        elif spec["detour_nm"] == 0:
            detour_score = 10.0
        else:
            detour_score = min(90.0, 15.0 + 75.0 * (spec["detour_nm"] / 4500.0))

        drawdown_abs = max(0.0, -c["pct_change_cap_vs_pre"])
        shock_score = min(100.0, drawdown_abs * 1.15 + c["daily_cv_transits"] * 35.0)
        max_class_share = max(c["vessel_mix_pct"].values())
        climate_bonus = 28.0 if pid == "chokepoint2" else (25.0 if pid == "chokepoint26" else 0.0)
        conc_clim_score = min(100.0, max_class_share * 0.75 + climate_bonus)

        fragility = 0.40 * detour_score + 0.35 * shock_score + 0.25 * conc_clim_score

        if fragility >= 58.0 and scale_score >= 55.0:
            quadrant = "single_point_failure"
        elif fragility >= 52.0:
            quadrant = "critical_shock" if drawdown_abs >= 20.0 else "climate_sensitive"
        elif c["pct_change_cap_vs_pre"] >= 20.0:
            quadrant = "detour_beneficiary"
        else:
            quadrant = "resilient_or_reroutable"

        items.append({
            "portid": pid,
            "name": c["name"],
            "region": spec["region"],
            "ann_capacity_mt": c["ann_capacity_mt"],
            "pct_change_cap_vs_pre": c["pct_change_cap_vs_pre"],
            "detour_nm": spec["detour_nm"] if spec["has_sea_bypass"] else None,
            "has_sea_bypass": spec["has_sea_bypass"],
            "bypass_label": spec["bypass_label"],
            "scale_score": round(scale_score, 1),
            "fragility_score": round(fragility, 1),
            "components": {
                "detour_score": round(detour_score, 1),
                "shock_score": round(shock_score, 1),
                "conc_clim_score": round(conc_clim_score, 1),
            },
            "quadrant": quadrant,
        })

    items.sort(key=lambda d: -d["fragility_score"])
    return {
        "truth_tier": "ESTIMATED",
        "weights": {"detour_no_bypass": 0.40, "observed_shock_volatility": 0.35, "concentration_climate": 0.25},
        "taxonomy": items,
    }


def exp6_macro_passthrough(daily: pd.DataFrame, fred: pd.DataFrame) -> dict[str, Any]:
    """
    Experiment 6 — Macro Freight Price & Modal Pass-Through (FRED 2019–2026 vs. PortWatch).
    Pairs US Deep Sea Freight Transportation PPI (PCU483111483111) & modal volume indices
    with PortWatch Red Sea / Cape diversion share and Panama Canal monthly transits.
    """
    f = fred.copy()
    f["date"] = f["obs_month"].astype(str) + "-01"
    f["dt"] = pd.to_datetime(f["date"])
    piv = f.pivot_table(index="date", columns="series_id", values="value", aggfunc="first").reset_index()
    piv["dt"] = pd.to_datetime(piv["date"])

    # Monthly PortWatch Cape diversion share = Cape / (Cape + Suez)
    d = daily.copy()
    d["date"] = pd.to_datetime(d["date"]).dt.strftime("%Y-%m-01")
    suez_m = d[d["portid"] == "chokepoint1"].groupby("date", as_index=False)["n_total"].mean().rename(columns={"n_total": "suez_daily"})
    cape_m = d[d["portid"] == "chokepoint7"].groupby("date", as_index=False)["n_total"].mean().rename(columns={"n_total": "cape_daily"})
    pan_m = d[d["portid"] == "chokepoint2"].groupby("date", as_index=False)["n_total"].mean().rename(columns={"n_total": "panama_daily"})

    merged = piv.merge(suez_m, on="date", how="inner").merge(cape_m, on="date", how="inner").merge(pan_m, on="date", how="inner")
    merged = merged.sort_values("date").reset_index(drop=True)
    merged["cape_diversion_share_pct"] = 100.0 * merged["cape_daily"] / np.maximum(merged["cape_daily"] + merged["suez_daily"], 1e-6)
    merged["dt"] = pd.to_datetime(merged["date"])

    # Regime summary for Deep Sea PPI (PCU483111483111)
    ppi_col = "PCU483111483111"
    def reg_mean(col: str, start: str, end: str) -> float | None:
        s = merged[(merged["dt"] >= start) & (merged["dt"] <= end)][col].dropna()
        return round(float(s.mean()), 2) if len(s) else None

    ppi_2019 = reg_mean(ppi_col, "2019-01-01", "2019-12-31")
    ppi_covid = reg_mean(ppi_col, "2021-01-01", "2022-09-30")
    ppi_2023 = reg_mean(ppi_col, "2023-01-01", "2023-10-31")
    ppi_redsea = reg_mean(ppi_col, "2024-01-01", "2026-12-31")
    peak_idx = merged[ppi_col].idxmax()
    peak_row = merged.loc[peak_idx]

    # Post-COVID sub-period (2022-10 onward) isolating Red Sea + Panama shocks from pandemic boom
    post = merged[(merged["dt"] >= "2022-10-01")].dropna(subset=[ppi_col, "cape_diversion_share_pct", "panama_daily"]).copy()
    reg_cape = ols_newey_west(post["cape_diversion_share_pct"].values, post[ppi_col].values, max_lag=6)
    reg_pan = ols_newey_west(post["panama_daily"].values, post[ppi_col].values, max_lag=6)
    reg_joint = ols_newey_west_multi(
        np.column_stack([np.ones(len(post)), post["cape_diversion_share_pct"].values, post["panama_daily"].values]),
        post[ppi_col].values,
        ["intercept", "cape_share_pct", "panama_daily"],
        max_lag=6,
    )

    # Full-period modal comparison (2024-2026 vs 2019 baseline %)
    modal_deltas = {}
    for sid, label in [
        ("PCU483111483111", "Deep Sea Freight PPI"),
        ("TSIFRGHT", "BTS Freight TSI"),
        ("TRUCKD11", "US Truck Tonnage Index"),
        ("RAILFRTINTERMODAL", "US Rail Intermodal"),
    ]:
        if sid not in merged.columns:
            continue
        b19 = reg_mean(sid, "2019-01-01", "2019-12-31")
        b23 = reg_mean(sid, "2023-01-01", "2023-10-31")
        r24 = reg_mean(sid, "2024-01-01", "2026-12-31")
        modal_deltas[sid] = {
            "label": label,
            "mean_2019": b19,
            "mean_2023_pre_crisis": b23,
            "mean_2024_2026": r24,
            "pct_vs_2019": round((r24 - b19) / b19 * 100.0, 2) if (b19 and r24) else None,
            "pct_vs_2023": round((r24 - b23) / b23 * 100.0, 2) if (b23 and r24) else None,
        }

    monthly_series = [
        {
            "date": str(r["date"]),
            "ppi_deep_sea": round(float(r[ppi_col]), 2) if pd.notna(r.get(ppi_col)) else None,
            "cape_share_pct": round(float(r["cape_diversion_share_pct"]), 2),
            "panama_daily": round(float(r["panama_daily"]), 2),
            "tsi_freight": round(float(r["TSIFRGHT"]), 2) if pd.notna(r.get("TSIFRGHT")) else None,
            "truck_idx": round(float(r["TRUCKD11"]), 2) if pd.notna(r.get("TRUCKD11")) else None,
        }
        for _, r in merged.iterrows()
    ]

    return {
        "truth_tier": "ESTIMATED",
        "window": f"{merged['date'].min()} to {merged['date'].max()}",
        "post_covid_window": f"{post['date'].min()} to {post['date'].max()}",
        "ppi_2019": ppi_2019,
        "ppi_covid_2021_2022": ppi_covid,
        "ppi_2023_pre_redsea": ppi_2023,
        "ppi_2024_2026_redsea": ppi_redsea,
        "ppi_redsea_vs_2023_pct": round((ppi_redsea - ppi_2023) / ppi_2023 * 100.0, 2) if (ppi_redsea and ppi_2023) else None,
        "ppi_redsea_vs_2019_pct": round((ppi_redsea - ppi_2019) / ppi_2019 * 100.0, 2) if (ppi_redsea and ppi_2019) else None,
        "ppi_peak_month": str(peak_row["date"])[:7],
        "ppi_peak_value": round(float(peak_row[ppi_col]), 2),
        "post_covid_reg_cape": reg_cape,
        "post_covid_reg_panama": reg_pan,
        "post_covid_reg_joint": reg_joint,
        "modal_deltas": modal_deltas,
        "monthly_series": monthly_series,
    }


def main() -> None:
    print("[study] loading locked raw datasets...")
    meta = pd.DataFrame(json.loads((RAW / "portwatch_chokepoints.json").read_text(encoding="utf-8")))
    daily = pd.read_parquet(RAW / "portwatch_daily_chokepoints.parquet")
    ports = pd.read_parquet(RAW / "portwatch_ports.parquet")
    bts = pd.read_parquet(RAW / "bts_border_freight_2019_2026.parquet")
    climate = pd.read_parquet(RAW / "open_meteo_chokepoints_daily.parquet")
    pegel = json.loads((RAW / "pegelonline_rhine_kaub.json").read_text(encoding="utf-8"))
    fred = pd.read_parquet(RAW / "fred_freight_indices.parquet")

    print("[study] running Exp 1: global concentration...")
    e1 = exp1_global_concentration(meta, daily, ports, bts)
    print("[study] running Exp 2: Red Sea natural experiment...")
    e2 = exp2_red_sea_experiment(daily)
    print("[study] running Exp 3: hydro-climate elasticity, confounding decomposition & inland waterways...")
    e3 = exp3_climate_elasticity(daily, climate, pegel)
    print("[study] running Exp 4: land borders & closure spillback...")
    e4 = exp4_land_borders(bts)
    print("[study] running Exp 5: substitutability vs fragility taxonomy...")
    e5 = exp5_fragility_taxonomy(e1, e2, e3)
    print("[study] running Exp 6: FRED macro freight pass-through...")
    e6 = exp6_macro_passthrough(daily, fred)

    payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "seed": SEED,
        "title": "ChokepointAtlas — Empirical Audit of Global Physical Supply-Chain Chokepoints, Climate Stress & Cascade Physics",
        "exp1_concentration": e1,
        "exp2_red_sea": e2,
        "exp3_climate": e3,
        "exp4_borders": e4,
        "exp5_taxonomy": e5,
        "exp6_macro_passthrough": e6,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    WEB_PAPER.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2, allow_nan=False), encoding="utf-8")
    (WEB_PAPER / "study_results.json").write_text(json.dumps(payload, indent=2, allow_nan=False), encoding="utf-8")

    # Quick headline printout
    print("=== KEY EMPIRICAL HEADLINES ===")
    print(f"Daily PortWatch rows: {e1['daily_rows']:,} ({e1['date_min']} to {e1['date_max']})")
    print(f"28 Chokepoints HHI: {e1['chokepoint_concentration']['hhi']:.1f}, Top-3 share: {e1['chokepoint_concentration']['top3_share']*100:.1f}%, Top-5: {e1['chokepoint_concentration']['top5_share']*100:.1f}%")
    print(f"2,071 Ports across {e1['n_countries']} countries: {e1['countries_top1_ge70_pct']} (>=70% Top-1 import port); multi-port(>=3): {e1['multi_port_ge50_pct']}/{e1['multi_port_countries_n']} >=50%")
    print(f"Bab el-Mandeb total transits Δ: {e2['corridors']['bab_el_mandeb']['n_total']['pct_change']:.1f}% | container Δ: {e2['corridors']['bab_el_mandeb']['n_container']['pct_change']:.1f}% | tanker Δ: {e2['corridors']['bab_el_mandeb']['n_tanker']['pct_change']:.1f}%")
    print(f"Suez total transits Δ: {e2['corridors']['suez']['n_total']['pct_change']:.1f}% | Cape total transits Δ: {e2['corridors']['cape_good_hope']['n_total']['pct_change']:.1f}%")
    print(f"Absorption BEM->Cape (total transits): {e2['absorption_bab_el_mandeb_to_cape']['n_total']['absorption_pct']}% | (containers): {e2['absorption_bab_el_mandeb_to_cape']['n_container']['absorption_pct']}%")
    print(f"Panama best rainfall lag: {e3['panama_best_lag']} (r={e3['panama_rolling_lags'][e3['panama_best_lag']]['pearson_r']}, p_NW={e3['panama_rolling_lags'][e3['panama_best_lag']]['slope_p_nw']:.3g})")
    print(f"Panama drought 2023-24 transits Δ: {e3['panama_drought_2023_2024_transits']['pct_change']:.1f}% | cap Δ: {e3['panama_drought_2023_2024_capacity_mt']['pct_change']:.1f}%")
    print(f"Neg controls (180d precip): Malacca r={e3['negative_control_malacca_180d']['pearson_r']} (p_NW={e3['negative_control_malacca_180d']['slope_p_nw']:.3g}), Gibraltar r={e3['negative_control_gibraltar_180d']['pearson_r']} (p_NW={e3['negative_control_gibraltar_180d']['slope_p_nw']:.3g})")
    print(f"Bering thaw multiplier: {e3['bering_thaw_multiplier']}x (temp r={e3['bering_temp_regression']['pearson_r']})")
    print(f"Rhine Kaub live gauge: {e3['rhine_kaub_latest_cm']} cm -> {e3['rhine_kaub_latest_load']['load_factor_pct']:.1f}% load")
    print(f"US-MX Top-1 (Laredo): {e4['borders']['US-Mexico Border']['top_ports'][0]['share_pct']:.1f}% | US-CA Top-3 HHI: {e4['borders']['US-Canada Border']['concentration']['hhi']:.1f}")
    print(f"Detroit Feb 2022 Δ vs peer Feb: {e4['detroit_anomalies']['feb_2022_pct_vs_peer']}%")
    print(f"SAVED -> {OUT_JSON}")


if __name__ == "__main__":
    main()
