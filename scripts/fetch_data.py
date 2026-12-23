#!/usr/bin/env python3
"""
ChokepointAtlas — Primary Empirical Data Ingestion (SHA-256 Locked)
Strictly read-only access to local BTS/FRED freight slice/.
Fetches official open maritime, port, hydro-climate, river-gauge, trade, and coastline feeds.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data_raw"
WEB_DATA = ROOT / "web" / "data"
LOCK_FILE = ROOT / "SOURCES.lock.yaml"
MANIFEST_FILE = RAW / "raw_manifest.json"
MARGA_FREIGHT = Path(os.environ.get("MARGA_FREIGHT_DIR", "./data_local/freight"))

UA = {"User-Agent": "ChokepointAtlas/1.0 (research-observatory; mailto:research@sanh2o.org)"}
PORTWATCH_BASE = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services"

CLIMATE_NODES = [
    {"id": "panama_gatun", "label": "Panama Canal / Gatun Lake", "lat": 9.12, "lon": -79.92, "chokepoint_id": "chokepoint2", "role": "hydro_drought"},
    {"id": "rhine_kaub", "label": "Rhine River / Kaub (km 546)", "lat": 50.09, "lon": 7.76, "chokepoint_id": "inland_rhine_kaub", "role": "hydro_drought"},
    {"id": "rhine_basel", "label": "Rhine Upper Basin / Basel", "lat": 47.56, "lon": 7.59, "chokepoint_id": "inland_rhine_kaub", "role": "hydro_drought_upstream"},
    {"id": "cape_good_hope", "label": "Cape of Good Hope", "lat": -34.93, "lon": 20.88, "chokepoint_id": "chokepoint7", "role": "wind_gale_hazard"},
    {"id": "bab_el_mandeb", "label": "Bab el-Mandeb / Red Sea", "lat": 12.79, "lon": 43.35, "chokepoint_id": "chokepoint4", "role": "heat_wind_baseline"},
    {"id": "malacca_strait", "label": "Malacca Strait / Singapore", "lat": 1.52, "lon": 102.67, "chokepoint_id": "chokepoint5", "role": "negative_control"},
    {"id": "gibraltar_strait", "label": "Gibraltar Strait", "lat": 35.94, "lon": -5.75, "chokepoint_id": "chokepoint8", "role": "negative_control"},
    {"id": "bering_strait", "label": "Bering Strait", "lat": 65.97, "lon": -165.55, "chokepoint_id": "chokepoint26", "role": "freeze_thaw"},
    {"id": "mumbai_jnpt", "label": "Mumbai / JNPT Port", "lat": 18.95, "lon": 72.95, "chokepoint_id": "port_jnpt", "role": "monsoon_stress"},
    {"id": "detroit_ambassador", "label": "Detroit / Ambassador Bridge", "lat": 42.31, "lon": -83.07, "chokepoint_id": "border_3801", "role": "land_winter_control"},
    {"id": "st_lawrence_cornwall", "label": "St. Lawrence Seaway / Cornwall", "lat": 45.02, "lon": -74.73, "chokepoint_id": "inland_st_lawrence", "role": "freeze_thaw_inland"},
]


def check_disk_floor(min_gb: float = 115.0) -> None:
    st = os.statvfs("/")
    free_gb = (st.f_bavail * st.f_frsize) / (1024 ** 3)
    print(f"[disk] / free: {free_gb:.1f} GB (floor: {min_gb:.1f} GB)")
    if free_gb < min_gb:
        raise RuntimeError(f"Disk floor abort: {free_gb:.1f} GB < {min_gb:.1f} GB")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def get_json(url: str, params: dict[str, Any] | None = None, retries: int = 4, timeout: int = 30) -> Any:
    last_err = None
    for attempt in range(retries):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=timeout)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(1.5 * (2 ** attempt))
                last_err = RuntimeError(f"HTTP {r.status_code} for {url}")
                continue
            r.raise_for_status()
            return r.json()
        except Exception as exc:
            last_err = exc
            time.sleep(1.0 * (2 ** attempt))
    raise RuntimeError(f"Failed fetching {url}: {last_err}")


def parse_arcgis_date(val: Any) -> str | None:
    if val is None:
        return None
    if isinstance(val, str):
        return val[:10]
    if isinstance(val, (int, float)):
        return dt.datetime.fromtimestamp(val / 1000.0, tz=dt.timezone.utc).strftime("%Y-%m-%d")
    return str(val)[:10]


def fetch_portwatch_chokepoints(force: bool = False) -> dict[str, Any]:
    out = RAW / "portwatch_chokepoints.json"
    url = f"{PORTWATCH_BASE}/PortWatch_chokepoints_database/FeatureServer/0/query"
    if out.exists() and not force:
        rows = json.loads(out.read_text(encoding="utf-8"))
        print(f"[portwatch] chokepoints cached: {len(rows)} rows")
    else:
        data = get_json(url, {"where": "1=1", "outFields": "*", "f": "json", "resultRecordCount": 100})
        rows = [f["attributes"] for f in data.get("features", [])]
        out.write_text(json.dumps(rows, indent=2), encoding="utf-8")
        print(f"[portwatch] chokepoints: {len(rows)} rows -> {out.name}")
    return {
        "id": "portwatch_chokepoints",
        "file": f"data_raw/{out.name}",
        "url": url,
        "license": "IMF PortWatch Open Data (CC BY 4.0 / IMF Terms)",
        "rows": len(rows),
        "truth_tag": "MEASURED",
        "sha256": sha256_file(out),
        "bytes": out.stat().st_size,
    }


def fetch_portwatch_daily() -> dict[str, Any]:
    out = RAW / "portwatch_daily_chokepoints.parquet"
    url = f"{PORTWATCH_BASE}/Daily_Chokepoints_Data/FeatureServer/0/query"
    total_reported = get_json(url, {"where": "1=1", "returnCountOnly": "true", "f": "json"})["count"]
    print(f"[portwatch] daily expected total rows: {total_reported}")

    if out.exists():
        existing = pd.read_parquet(out)
        if len(existing) == total_reported:
            print(f"[portwatch] daily already cached & complete: {len(existing)} rows")
            return {
                "id": "portwatch_daily_chokepoints",
                "file": f"data_raw/{out.name}",
                "url": url,
                "license": "IMF PortWatch Open Data (AIS-derived estimates)",
                "rows": len(existing),
                "expected_rows": total_reported,
                "date_min": str(existing["date"].min()),
                "date_max": str(existing["date"].max()),
                "truth_tag": "MEASURED",
                "sha256": sha256_file(out),
                "bytes": out.stat().st_size,
            }

    all_rows: list[dict[str, Any]] = []
    offset = 0
    page_size = 2000
    while True:
        chunk = get_json(url, {
            "where": "1=1",
            "outFields": "*",
            "orderByFields": "ObjectId ASC",
            "resultOffset": offset,
            "resultRecordCount": page_size,
            "f": "json",
        }, timeout=45)
        feats = chunk.get("features", [])
        if not feats:
            break
        for f in feats:
            a = f["attributes"]
            a["date"] = parse_arcgis_date(a.get("date"))
            all_rows.append(a)
        offset += len(feats)
        if offset % 10000 == 0 or not chunk.get("exceededTransferLimit"):
            print(f"  fetched {offset}/{total_reported} daily rows...")
        if not chunk.get("exceededTransferLimit") and offset >= total_reported:
            break
        time.sleep(0.08)

    df = pd.DataFrame(all_rows)
    # Deduplicate safely on (portid, date)
    df = df.drop_duplicates(subset=["portid", "date"]).sort_values(["portid", "date"]).reset_index(drop=True)
    num_cols = [c for c in df.columns if c.startswith("n_") or c.startswith("capacity")]
    for c in num_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)
    df.to_parquet(out, index=False, compression="zstd")
    print(f"[portwatch] daily saved: {len(df)} unique rows ({df['date'].min()} to {df['date'].max()})")
    return {
        "id": "portwatch_daily_chokepoints",
        "file": f"data_raw/{out.name}",
        "url": url,
        "license": "IMF PortWatch Open Data (AIS-derived)",
        "rows": len(df),
        "expected_rows": total_reported,
        "date_min": str(df["date"].min()),
        "date_max": str(df["date"].max()),
        "truth_tag": "MEASURED",
        "sha256": sha256_file(out),
        "bytes": out.stat().st_size,
    }


def fetch_portwatch_ports() -> dict[str, Any]:
    out = RAW / "portwatch_ports.parquet"
    url = f"{PORTWATCH_BASE}/PortWatch_ports_database/FeatureServer/0/query"
    total_reported = get_json(url, {"where": "1=1", "returnCountOnly": "true", "f": "json"})["count"]
    print(f"[portwatch] ports expected total: {total_reported}")
    if out.exists():
        ex = pd.read_parquet(out)
        if len(ex) == total_reported:
            print(f"[portwatch] ports already cached: {len(ex)} rows")
            return {
                "id": "portwatch_ports",
                "file": f"data_raw/{out.name}",
                "url": url,
                "license": "IMF PortWatch Open Data",
                "rows": len(ex),
                "expected_rows": total_reported,
                "truth_tag": "MEASURED",
                "sha256": sha256_file(out),
                "bytes": out.stat().st_size,
            }

    all_rows = []
    offset = 0
    while True:
        chunk = get_json(url, {
            "where": "1=1",
            "outFields": "*",
            "orderByFields": "ObjectId ASC",
            "resultOffset": offset,
            "resultRecordCount": 1000,
            "f": "json",
        }, timeout=45)
        feats = chunk.get("features", [])
        if not feats:
            break
        for f in feats:
            all_rows.append(f["attributes"])
        offset += len(feats)
        if not chunk.get("exceededTransferLimit") and offset >= total_reported:
            break
        time.sleep(0.08)

    df = pd.DataFrame(all_rows).drop_duplicates(subset=["portid"]).reset_index(drop=True)
    df.to_parquet(out, index=False, compression="zstd")
    print(f"[portwatch] ports saved: {len(df)} unique ports across {df['ISO3'].nunique()} ISO3 codes")
    return {
        "id": "portwatch_ports",
        "file": f"data_raw/{out.name}",
        "url": url,
        "license": "IMF PortWatch Open Data",
        "rows": len(df),
        "expected_rows": total_reported,
        "truth_tag": "MEASURED",
        "sha256": sha256_file(out),
        "bytes": out.stat().st_size,
    }


def ingest_bts_borders() -> dict[str, Any]:
    out = RAW / "bts_border_freight_2019_2026.parquet"
    src = MARGA_FREIGHT / "us_bts_border_freight.parquet"
    df_local = pd.read_parquet(src)
    df_local["date"] = pd.to_datetime(df_local["date_str"]).dt.strftime("%Y-%m-%d")
    df_local["value"] = pd.to_numeric(df_local["value"], errors="coerce").fillna(0)
    df_local = df_local[df_local["date"] >= "2019-01-01"].copy()
    df_local = df_local.drop_duplicates(subset=["port_code", "date", "measure"]).sort_values(["border", "port_code", "date", "measure"]).reset_index(drop=True)
    df_local.to_parquet(out, index=False, compression="zstd")
    print(f"[bts] read-only local slice saved: {len(df_local)} rows ({df_local['date'].min()} to {df_local['date'].max()}), {df_local['port_code'].nunique()} ports")
    return {
        "id": "bts_border_freight",
        "file": f"data_raw/{out.name}",
        "url": "https://data.transportation.gov/resource/keg4-3bc2.json (via read-only local BTS/FRED freight slice/us_bts_border_freight.parquet)",
        "license": "US DOT Bureau of Transportation Statistics (Public Domain)",
        "rows": len(df_local),
        "date_min": str(df_local["date"].min()),
        "date_max": str(df_local["date"].max()),
        "truth_tag": "MEASURED",
        "sha256": sha256_file(out),
        "bytes": out.stat().st_size,
    }


def fetch_pegelonline_kaub(refresh: bool = False) -> dict[str, Any]:
    out = RAW / "pegelonline_rhine_kaub.json"
    meta_url = "https://www.pegelonline.wsv.de/webservices/rest-api/v2/stations/KAUB.json?includeTimeseries=true&includeCurrentMeasurement=true"
    hist_url = "https://www.pegelonline.wsv.de/webservices/rest-api/v2/stations/KAUB/W/measurements.json?start=P30D"
    if out.exists() and not refresh:
        payload = json.loads(out.read_text(encoding="utf-8"))
        hist = payload.get("measurements_p30d", [])
        print(f"[pegelonline] Kaub cached: {len(hist)} measurements")
    else:
        meta = get_json(meta_url)
        hist = get_json(hist_url)
        payload = {
            "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "station": meta,
            "measurements_p30d": hist,
        }
        out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        cur = None
        for ts in meta.get("timeseries", []):
            if ts.get("shortname") == "W":
                cur = ts.get("currentMeasurement")
        print(f"[pegelonline] Kaub fetched: {len(hist)} measurements (latest={cur})")
    return {
        "id": "pegelonline_rhine_kaub",
        "file": f"data_raw/{out.name}",
        "url": meta_url,
        "license": "WSV Germany PEGELONLINE (dl-de/by-2-0)",
        "rows": len(hist),
        "truth_tag": "MEASURED",
        "sha256": sha256_file(out),
        "bytes": out.stat().st_size,
    }


def fetch_open_meteo_climate(force: bool = False) -> dict[str, Any]:
    out = RAW / "open_meteo_chokepoints_daily.parquet"
    end_date = "2026-12-15"
    start_date = "2019-01-01"
    url = "https://archive-api.open-meteo.com/v1/archive"
    existing_df = pd.read_parquet(out) if (out.exists() and not force) else pd.DataFrame()
    existing_nodes = set(existing_df["node_id"].unique()) if not existing_df.empty else set()
    frames = [existing_df] if not existing_df.empty else []
    fetched_new = 0
    for node in CLIMATE_NODES:
        if node["id"] in existing_nodes:
            continue
        params = {
            "latitude": node["lat"],
            "longitude": node["lon"],
            "start_date": start_date,
            "end_date": end_date,
            "daily": "precipitation_sum,temperature_2m_mean,wind_speed_10m_max,wind_gusts_10m_max",
            "timezone": "UTC",
        }
        res = get_json(url, params=params, timeout=40)
        daily = res.get("daily", {})
        df = pd.DataFrame({
            "node_id": node["id"],
            "label": node["label"],
            "chokepoint_id": node["chokepoint_id"],
            "role": node["role"],
            "date": daily["time"],
            "precip_mm": daily.get("precipitation_sum"),
            "temp_c": daily.get("temperature_2m_mean"),
            "wind_max_kmh": daily.get("wind_speed_10m_max"),
            "gust_max_kmh": daily.get("wind_gusts_10m_max"),
        })
        frames.append(df)
        fetched_new += 1
        print(f"  [climate] {node['id']}: {len(df)} days (fetched)")
        time.sleep(0.25)
    full = pd.concat(frames, ignore_index=True).drop_duplicates(subset=["node_id", "date"]).sort_values(["node_id", "date"]).reset_index(drop=True)
    if fetched_new > 0 or not out.exists():
        full.to_parquet(out, index=False, compression="zstd")
    print(f"[climate] total {len(full)} rows across {full['node_id'].nunique()} nodes (new={fetched_new})")
    return {
        "id": "open_meteo_climate",
        "file": f"data_raw/{out.name}",
        "url": url,
        "license": "Open-Meteo / Copernicus ERA5 (CC BY 4.0)",
        "rows": len(full),
        "date_min": str(full["date"].min()),
        "date_max": str(full["date"].max()),
        "truth_tag": "MEASURED",
        "sha256": sha256_file(out),
        "bytes": out.stat().st_size,
    }


def fetch_usgs_mississippi_memphis(refresh: bool = False) -> dict[str, Any]:
    out = RAW / "usgs_mississippi_memphis.parquet"
    end_date = dt.date.today().isoformat()
    if out.exists() and not refresh:
        df = pd.read_parquet(out)
        print(f"[usgs] Mississippi cached: {len(df)} rows ({df['date'].min()} to {df['date'].max()})")
    else:
        # 07032000 Memphis, TN: daily streamflow cfs (00060); 07022000 Thebes, IL: daily gage height ft (00065)
        rows_by_date: dict[str, dict[str, Any]] = {}
        specs = [
            ("07032000", "00060", "memphis_cfs"),
            ("07022000", "00065", "thebes_gage_ft"),
        ]
        for site, pcode, col in specs:
            url = f"https://waterservices.usgs.gov/nwis/dv/?format=json&sites={site}&startDT=2019-01-01&endDT={end_date}&parameterCd={pcode}&siteStatus=all"
            data = get_json(url, timeout=45)
            ts_list = data.get("value", {}).get("timeSeries", [])
            for ts in ts_list:
                for val_block in ts.get("values", []):
                    for obs in val_block.get("value", []):
                        d_str = str(obs.get("dateTime", ""))[:10]
                        try:
                            v = float(obs.get("value"))
                        except Exception:
                            continue
                        if not d_str or v <= -90000:
                            continue
                        rows_by_date.setdefault(d_str, {"date": d_str})[col] = v
        df = pd.DataFrame(list(rows_by_date.values())).sort_values("date").reset_index(drop=True)
        df.to_parquet(out, index=False, compression="zstd")
        print(
            f"[usgs] Mississippi saved: {len(df)} rows ({df['date'].min()} to {df['date'].max()}, "
            f"thebes_min={df['thebes_gage_ft'].min():.2f} ft, memphis_min_cfs={df['memphis_cfs'].min():,.0f})"
        )
    return {
        "id": "usgs_mississippi_memphis",
        "file": f"data_raw/{out.name}",
        "url": "https://waterservices.usgs.gov/nwis/dv/?sites=07032000,07022000&parameterCd=00060,00065",
        "license": "US Geological Survey NWIS (Public Domain)",
        "rows": len(df),
        "date_min": str(df["date"].min()),
        "date_max": str(df["date"].max()),
        "truth_tag": "MEASURED",
        "sha256": sha256_file(out),
        "bytes": out.stat().st_size,
    }


def ingest_fred_freight_indices() -> dict[str, Any]:
    out = RAW / "fred_freight_indices.parquet"
    src = MARGA_FREIGHT / "us_bts_fred_freight_indices.parquet"
    df = pd.read_parquet(src)
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["value"])
    df = df[df["obs_month"] >= "2018-01"].copy()
    df = df.drop_duplicates(subset=["series_id", "obs_month"]).sort_values(["series_id", "obs_month"]).reset_index(drop=True)
    df.to_parquet(out, index=False, compression="zstd")
    print(f"[fred] read-only local slice saved: {len(df)} rows ({df['obs_month'].min()} to {df['obs_month'].max()}, {df['series_id'].nunique()} series)")
    return {
        "id": "fred_freight_indices",
        "file": f"data_raw/{out.name}",
        "url": "https://fred.stlouisfed.org/series/PCU483111483111 (via read-only local BTS/FRED freight slice/us_bts_fred_freight_indices.parquet)",
        "license": "US BTS / BLS / FRED Public Data",
        "rows": len(df),
        "date_min": str(df["obs_month"].min()),
        "date_max": str(df["obs_month"].max()),
        "truth_tag": "MEASURED",
        "sha256": sha256_file(out),
        "bytes": out.stat().st_size,
    }


def fetch_world_bank_indicators(force: bool = False) -> dict[str, Any]:
    out = RAW / "world_bank_maritime_trade.parquet"
    if out.exists() and not force:
        df = pd.read_parquet(out)
        print(f"[wb] cached: {len(df)} rows across {df['indicator_id'].nunique()} indicators")
        return {
            "id": "world_bank_maritime_trade",
            "file": f"data_raw/{out.name}",
            "url": "https://api.worldbank.org/v2/country/all/indicator/...",
            "license": "World Bank Open Data (CC BY 4.0)",
            "rows": len(df),
            "truth_tag": "MEASURED",
            "sha256": sha256_file(out),
            "bytes": out.stat().st_size,
        }
    indicators = {
        "IS.SHP.GOOD.TU": "container_port_teu",
        "IS.SHP.GCNW.XQ": "lsci_connectivity",
        "LP.LPI.OVRL.XQ": "lpi_overall",
        "TG.VAL.TOTL.GD.ZS": "merchandise_trade_pct_gdp",
    }
    rows = []
    for ind, short in indicators.items():
        url = f"https://api.worldbank.org/v2/country/all/indicator/{ind}"
        page = 1
        while True:
            res = get_json(url, {"format": "json", "per_page": 1000, "date": "2015:2025", "page": page}, timeout=30)
            if not isinstance(res, list) or len(res) < 2 or not res[1]:
                break
            meta, items = res[0], res[1]
            for it in items:
                if it.get("value") is None:
                    continue
                rows.append({
                    "indicator_id": ind,
                    "metric": short,
                    "iso3": it.get("countryiso3code"),
                    "country": it.get("country", {}).get("value"),
                    "year": int(it["date"]),
                    "value": float(it["value"]),
                })
            if page >= int(meta.get("pages", 1)):
                break
            page += 1
            time.sleep(0.1)
        print(f"  [wb] {ind} done (accum {len(rows)} rows)")

    # Supplement with local read-only air/rail freight summary reference
    df = pd.DataFrame(rows)
    df = df[df["iso3"].astype(str).str.len() == 3].reset_index(drop=True)
    df.to_parquet(out, index=False, compression="zstd")
    print(f"[wb] saved {len(df)} rows across {df['indicator_id'].nunique()} indicators")
    return {
        "id": "world_bank_maritime_trade",
        "file": f"data_raw/{out.name}",
        "url": "https://api.worldbank.org/v2/country/all/indicator/...",
        "license": "World Bank Open Data (CC BY 4.0)",
        "rows": len(df),
        "truth_tag": "MEASURED",
        "sha256": sha256_file(out),
        "bytes": out.stat().st_size,
    }


def _round_coords(obj: Any, prec: int = 1) -> Any:
    if isinstance(obj, list):
        if obj and isinstance(obj[0], (int, float)):
            return [round(float(x), prec) for x in obj[:2]]
        return [_round_coords(x, prec) for x in obj]
    return obj


def _thin_ring(ring: list[list[float]], step_min: float = 0.25) -> list[list[float]]:
    if len(ring) <= 12:
        return ring
    kept = [ring[0]]
    for pt in ring[1:-1]:
        prev = kept[-1]
        if abs(pt[0] - prev[0]) + abs(pt[1] - prev[1]) >= step_min:
            kept.append(pt)
    kept.append(ring[-1])
    if len(kept) < 4:
        return ring[:4]
    return kept


def _simplify_geom(geom: dict[str, Any]) -> dict[str, Any]:
    t = geom["type"]
    if t == "Polygon":
        return {"type": t, "coordinates": [_thin_ring(_round_coords(r, 1)) for r in geom["coordinates"]]}
    if t == "MultiPolygon":
        polys = []
        for poly in geom["coordinates"]:
            ext = _thin_ring(_round_coords(poly[0], 1))
            if len(ext) >= 4:
                polys.append([ext])
        return {"type": t, "coordinates": polys}
    return geom


def fetch_world_land(force: bool = False) -> dict[str, Any]:
    raw_out = RAW / "ne_110m_land.geojson"
    web_out = WEB_DATA / "world_land.json"
    url = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_land.geojson"
    if raw_out.exists() and web_out.exists() and not force:
        simplified = json.loads(web_out.read_text(encoding="utf-8"))
        print(f"[map] world_land.json cached: {web_out.stat().st_size / 1024:.1f} KB")
    else:
        r = requests.get(url, headers=UA, timeout=30)
        r.raise_for_status()
        raw_out.write_bytes(r.content)
        geo = json.loads(r.content.decode("utf-8"))
        simplified = {
            "type": "FeatureCollection",
            "features": [{"type": "Feature", "properties": {}, "geometry": _simplify_geom(f["geometry"])} for f in geo.get("features", [])],
        }
        web_out.write_text(json.dumps(simplified, separators=(",", ":")), encoding="utf-8")
        print(f"[map] world_land.json saved: {web_out.stat().st_size / 1024:.1f} KB")
    return {
        "id": "natural_earth_110m_land",
        "file": f"data_raw/{raw_out.name}",
        "web_file": f"web/data/{web_out.name}",
        "url": url,
        "license": "Natural Earth (Public Domain)",
        "rows": len(simplified["features"]),
        "truth_tag": "MEASURED",
        "sha256": sha256_file(raw_out),
        "bytes": raw_out.stat().st_size,
    }


def write_lockfile(entries: list[dict[str, Any]]) -> None:
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    MANIFEST_FILE.write_text(json.dumps({"fetched_at": now, "sources": entries}, indent=2), encoding="utf-8")
    lines = [
        "# ChokepointAtlas SOURCES.lock.yaml — SHA-256 provenance lockfile",
        f'generated_at: "{now}"',
        "sources:",
    ]
    for e in entries:
        lines.append(f'  - id: "{e["id"]}"')
        for k in ["file", "url", "license", "truth_tag", "sha256"]:
            val = str(e.get(k, "")).replace('"', '\\"')
            lines.append(f'    {k}: "{val}"')
        for k in ["rows", "expected_rows", "bytes"]:
            if k in e:
                lines.append(f"    {k}: {e[k]}")
        for k in ["date_min", "date_max"]:
            if k in e:
                lines.append(f'    {k}: "{e[k]}"')
    LOCK_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[lock] wrote {MANIFEST_FILE.name} & {LOCK_FILE.name} ({len(entries)} locked sources)")


def main() -> None:
    force = "--force" in sys.argv
    refresh_live = "--refresh-live" in sys.argv or force
    check_disk_floor(115.0)
    RAW.mkdir(parents=True, exist_ok=True)
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    entries = [
        fetch_portwatch_chokepoints(force=force),
        fetch_portwatch_daily(),
        fetch_portwatch_ports(),
        ingest_bts_borders(),
        fetch_pegelonline_kaub(refresh=refresh_live),
        fetch_usgs_mississippi_memphis(refresh=refresh_live),
        ingest_fred_freight_indices(),
        fetch_open_meteo_climate(force=force),
        fetch_world_bank_indicators(force=force),
        fetch_world_land(force=force),
    ]
    write_lockfile(entries)
    check_disk_floor(115.0)
    print("ALL PRIMARY INGESTION COMPLETE.")


if __name__ == "__main__":
    main()
