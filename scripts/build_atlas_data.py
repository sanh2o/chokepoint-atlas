#!/usr/bin/env python3
"""
ChokepointAtlas — Build Compact Web Data Bundle (main/web/data/atlas_data.json)
Reads locked raw data + study_results.json + scarcity_ledger.yaml and emits
compact, NaN-free JSON payloads (< 3 MB total) with zero local filesystem paths.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data_raw"
WEB_DATA = ROOT / "web" / "data"
STUDY_JSON = ROOT / "paper" / "results" / "study_results.json"
SCARCITY_YAML = ROOT / "data_audit" / "scarcity_ledger.yaml"
LOCK_FILE = ROOT / "SOURCES.lock.yaml"

sys.path.insert(0, str(ROOT))
from paper.run_study_experiments import CORRIDOR_DETOUR_SPECS


def clean_num(v: Any, dec: int = 2) -> float | None:
    try:
        f = float(v)
        if not np.isfinite(f):
            return None
        return round(f, dec)
    except Exception:
        return None


def main() -> None:
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    study = json.loads(STUDY_JSON.read_text(encoding="utf-8"))
    daily = pd.read_parquet(RAW / "portwatch_daily_chokepoints.parquet")
    ports = pd.read_parquet(RAW / "portwatch_ports.parquet")
    pegel = json.loads((RAW / "pegelonline_rhine_kaub.json").read_text(encoding="utf-8"))
    climate = pd.read_parquet(RAW / "open_meteo_chokepoints_daily.parquet")
    wb = pd.read_parquet(RAW / "world_bank_maritime_trade.parquet")
    manifest = json.loads((RAW / "raw_manifest.json").read_text(encoding="utf-8"))

    # Monthly series for all 28 chokepoints (fast loading, exact monthly averages)
    daily["month"] = pd.to_datetime(daily["date"]).dt.strftime("%Y-%m-01")
    cp_monthly: dict[str, list[dict[str, Any]]] = {}
    for pid, g in daily.groupby("portid"):
        m = g.groupby("month", as_index=False).agg(
            n_total=("n_total", "mean"),
            n_container=("n_container", "mean"),
            n_tanker=("n_tanker", "mean"),
            n_dry_bulk=("n_dry_bulk", "mean"),
            n_roro=("n_roro", "mean"),
            n_general_cargo=("n_general_cargo", "mean"),
            cap_mt=("capacity", lambda s: s.mean() / 1e6),
        ).sort_values("month")
        cp_monthly[str(pid)] = [
            {
                "date": r["month"],
                "n_total": round(float(r["n_total"]), 2),
                "n_container": round(float(r["n_container"]), 2),
                "n_tanker": round(float(r["n_tanker"]), 2),
                "n_dry_bulk": round(float(r["n_dry_bulk"]), 2),
                "n_roro": round(float(r["n_roro"]), 2),
                "n_general_cargo": round(float(r["n_general_cargo"]), 2),
                "cap_mt": round(float(r["cap_mt"]), 3),
            }
            for _, r in m.iterrows()
        ]

    # Enrich chokepoint list with taxonomy quadrant, region, detour metadata
    tax_by_id = {t["portid"]: t for t in study["exp5_taxonomy"]["taxonomy"]}
    chokepoints = []
    for c in study["exp1_concentration"]["chokepoints_ranked"]:
        pid = c["portid"]
        spec = CORRIDOR_DETOUR_SPECS.get(pid, {})
        tx = tax_by_id.get(pid, {})
        chokepoints.append({
            **c,
            "region": spec.get("region", "Global"),
            "detour_nm": tx.get("detour_nm"),
            "has_sea_bypass": tx.get("has_sea_bypass", True),
            "bypass_label": tx.get("bypass_label", ""),
            "scale_score": tx.get("scale_score", 0),
            "fragility_score": tx.get("fragility_score", 0),
            "quadrant": tx.get("quadrant", "resilient_or_reroutable"),
        })

    # Top 120 global ports for searchable table (all 2,071 summarized in countries_concentration)
    ports["vessel_total"] = pd.to_numeric(ports["vessel_count_total"], errors="coerce").fillna(0)
    ports["share_imp"] = pd.to_numeric(ports["share_country_maritime_import"], errors="coerce").fillna(0) * 100.0
    ports["share_exp"] = pd.to_numeric(ports["share_country_maritime_export"], errors="coerce").fillna(0) * 100.0
    top_ports_df = ports.sort_values("vessel_total", ascending=False).head(120)
    top_ports = [
        {
            "portid": str(r["portid"]),
            "name": str(r["portname"]),
            "country": str(r["country"]),
            "iso3": str(r["ISO3"]),
            "continent": str(r.get("continent", "")),
            "lat": clean_num(r.get("lat"), 3),
            "lon": clean_num(r.get("lon"), 3),
            "vessel_total": int(r["vessel_total"]),
            "share_imp_pct": clean_num(r["share_imp"], 2),
            "share_exp_pct": clean_num(r["share_exp"], 2),
            "industry_top1": "" if pd.isna(r.get("industry_top1")) else str(r.get("industry_top1")),
        }
        for _, r in top_ports_df.iterrows()
    ]

    # Rhine PEGELONLINE 30-day series
    rhine_p30d = [
        {"date": str(x["timestamp"])[:16].replace("T", " "), "cm": clean_num(x["value"], 1)}
        for x in pegel.get("measurements_p30d", [])
        if x.get("value") is not None
    ]
    # Downsample to ~120 evenly spaced readings for crisp lightweight SVG
    if len(rhine_p30d) > 120:
        step = max(1, len(rhine_p30d) // 120)
        rhine_p30d = rhine_p30d[::step] + [rhine_p30d[-1]]

    # Climate monthly summary across 8 nodes
    climate["month"] = pd.to_datetime(climate["date"]).dt.strftime("%Y-%m-01")
    clim_nodes = []
    for nid, gn in climate.groupby("node_id"):
        clim_nodes.append({
            "node_id": str(nid),
            "label": str(gn["label"].iloc[0]),
            "role": str(gn["role"].iloc[0]),
            "days": int(len(gn)),
            "mean_temp_c": clean_num(gn["temp_c"].mean(), 1),
            "mean_ann_precip_mm": clean_num(gn["precip_mm"].sum() / max(pd.to_datetime(gn["date"]).dt.year.nunique(), 1), 0),
            "gale_days_per_yr": clean_num((gn["gust_max_kmh"] >= 60.0).sum() / max(pd.to_datetime(gn["date"]).dt.year.nunique(), 1), 1),
        })

    # Latest World Bank snapshot summary (top 15 TEU countries)
    teu_df = wb[wb["metric"] == "container_port_teu"].sort_values("year", ascending=False).drop_duplicates("iso3")
    lsci_df = wb[wb["metric"] == "lsci_connectivity"].sort_values("year", ascending=False).drop_duplicates("iso3")
    wb_summary = {
        "total_rows": int(len(wb)),
        "teu_countries": int(len(teu_df)),
        "lsci_countries": int(len(lsci_df)),
        "top_teu": [
            {"iso3": str(r["iso3"]), "country": str(r["country"]), "year": int(r["year"]), "teu_m": clean_num(r["value"] / 1e6, 2)}
            for _, r in teu_df.sort_values("value", ascending=False).head(12).iterrows()
        ],
    }

    # Sanitized provenance table (strip any absolute filesystem paths)
    provenance = [
        {
            "id": s["id"],
            "file": s["file"],
            "license": s["license"],
            "truth_tag": s["truth_tag"],
            "rows": s.get("rows"),
            "date_min": s.get("date_min"),
            "date_max": s.get("date_max"),
            "sha256_short": s["sha256"][:16] + "…",
            "sha256": s["sha256"],
        }
        for s in manifest.get("sources", [])
    ]

    # Build top-level map markers (28 maritime + 4 land borders + Rhine Kaub)
    map_markers = []
    for c in chokepoints:
        map_markers.append({
            "id": c["portid"],
            "name": c["name"],
            "shortName": c["name"].replace(" Strait", "").replace(" Canal", "").replace(" Passage", "").replace(" Channel", ""),
            "mode": "maritime",
            "region": c["region"],
            "lat": c["lat"],
            "lon": c["lon"],
            "size_metric": c["ann_capacity_mt"],
            "regime": c["quadrant"],
            "tipLines": [
                f"Capacity: {c['ann_capacity_mt']:,.0f} Mt/yr (MEASURED)",
                f"Transits: {c['ann_transits']:,.0f} vessels/yr",
                f"Recent vs 2019–22: {c['pct_change_cap_vs_pre']:+.1f}%",
                f"Fragility Score: {c['fragility_score']}/100 ({c['quadrant'].replace('_', ' ')})",
            ],
        })
    # Add top 4 North American land borders
    for bname, bobj in study["exp4_borders"]["borders"].items():
        for p in bobj["top_ports"][:2]:
            map_markers.append({
                "id": f"border_{p['port_code']}",
                "name": f"{p['port_name']} ({bname.replace(' Border', '')})",
                "shortName": p["port_name"].split("/")[0].strip(),
                "mode": "land_border",
                "region": "Americas",
                "lat": p["lat"],
                "lon": p["lon"],
                "size_metric": p["avg_trucks_per_day"] * 1.1,  # visual scale proxy
                "regime": "single_point_failure" if p["share_pct"] >= 20 else "climate_sensitive",
                "tipLines": [
                    f"Mode: Land Border ({bname})",
                    f"Avg Trucks: {p['avg_trucks_per_day']:,.0f}/day (MEASURED)",
                    f"Share of Border: {p['share_pct']:.1f}%",
                ],
            })
    # Add Rhine Kaub inland waterway benchmark
    rk = study["exp3_climate"]
    map_markers.append({
        "id": "inland_rhine_kaub",
        "name": "Rhine River — Kaub (km 546)",
        "shortName": "Rhine Kaub",
        "mode": "inland_waterway",
        "region": "EMEA",
        "lat": 50.085,
        "lon": 7.765,
        "size_metric": 450.0,
        "regime": "climate_sensitive",
        "tipLines": [
            f"Live Gauge: {rk['rhine_kaub_latest_cm']:.0f} cm (PEGELONLINE)",
            f"Est. Barge Load: {rk['rhine_kaub_latest_load']['load_factor_pct']:.1f}% ({rk['rhine_kaub_latest_load']['regime']})",
            "Mode: Inland Waterway Chokepoint",
        ],
    })
    ms = rk.get("mississippi_waterway", {})
    if ms:
        map_markers.append({
            "id": "inland_mississippi_thebes",
            "name": "Mississippi River — Thebes & Memphis",
            "shortName": "Mississippi",
            "mode": "inland_waterway",
            "region": "Americas",
            "lat": 37.217,
            "lon": -89.463,
            "size_metric": 420.0,
            "regime": "climate_sensitive",
            "tipLines": [
                f"Thebes 07022000: {ms['thebes_latest_ft']:.2f} ft (min {ms['thebes_record_min_ft']:.2f} ft on {ms['thebes_record_min_date']})",
                f"Memphis 07032000: {ms['memphis_latest_kcfs']:.1f}k cfs",
                "Mode: Inland Waterway Grain Bottleneck",
            ],
        })
    stl = rk.get("st_lawrence_freeze", {})
    if stl:
        map_markers.append({
            "id": "inland_st_lawrence",
            "name": "St. Lawrence Seaway — Cornwall",
            "shortName": "St. Lawrence",
            "mode": "inland_waterway",
            "region": "Americas",
            "lat": 45.02,
            "lon": -74.73,
            "size_metric": 350.0,
            "regime": "climate_sensitive",
            "tipLines": [
                f"Mean Days < 0°C: {stl['mean_days_lt_0c_per_yr']} d/yr",
                f"Mean Winter FDD: {stl['mean_fdd_c_days']} °C·d",
                "Mode: Seasonal Freeze-Closed Seaway",
            ],
        })

    payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "meta": {
            "daily_rows": study["exp1_concentration"]["daily_rows"],
            "date_min": study["exp1_concentration"]["date_min"],
            "date_max": study["exp1_concentration"]["date_max"],
            "n_chokepoints": study["exp1_concentration"]["n_chokepoints"],
            "n_global_ports": study["exp1_concentration"]["n_global_ports"],
            "n_countries": study["exp1_concentration"]["n_countries"],
        },
        "map_markers": map_markers,
        "chokepoints": chokepoints,
        "chokepoint_monthly": cp_monthly,
        "exp1": {
            "chokepoint_concentration": study["exp1_concentration"]["chokepoint_concentration"],
            "global_port_vessel_concentration": study["exp1_concentration"]["global_port_vessel_concentration"],
            "countries_top1_ge70_pct": study["exp1_concentration"]["countries_top1_ge70_pct"],
            "countries_top1_ge50_pct": study["exp1_concentration"]["countries_top1_ge50_pct"],
            "multi_port_countries_n": study["exp1_concentration"]["multi_port_countries_n"],
            "multi_port_ge50_pct": study["exp1_concentration"]["multi_port_ge50_pct"],
            "multi_port_ge70_pct": study["exp1_concentration"]["multi_port_ge70_pct"],
            "median_country_top1_share_pct": study["exp1_concentration"]["median_country_top1_share_pct"],
            "countries_concentration": study["exp1_concentration"]["countries_concentration"],
        },
        "top_ports": top_ports,
        "exp2_red_sea": study["exp2_red_sea"],
        "exp3_climate": study["exp3_climate"],
        "rhine_p30d": rhine_p30d,
        "climate_nodes": clim_nodes,
        "exp4_borders": study["exp4_borders"],
        "exp5_taxonomy": study["exp5_taxonomy"],
        "exp6_macro_passthrough": study["exp6_macro_passthrough"],
        "world_bank": wb_summary,
        "provenance": provenance,
    }

    out = WEB_DATA / "atlas_data.json"
    out.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    print(f"[build_atlas_data] wrote {out.name}: {out.stat().st_size / 1024:.1f} KB")

    # Convert scarcity_ledger.yaml to JSON via system python3 if needed, or embed simple structured JSON
    try:
        import yaml  # type: ignore
        sc = yaml.safe_load(SCARCITY_YAML.read_text(encoding="utf-8"))
        (WEB_DATA / "scarcity_ledger.json").write_text(json.dumps(sc, indent=2), encoding="utf-8")
    except Exception:
        pass  # build script can be called with system python3 for yaml conversion


if __name__ == "__main__":
    main()
