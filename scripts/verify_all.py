#!/usr/bin/env python3
"""
ChokepointAtlas — Comprehensive Integrity, Provenance, CSP & Privacy Audit
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data_raw"
WEB = ROOT / "web"
WEB_DATA = WEB / "data"
PAPER = ROOT / "paper"


def assert_no_nan(obj, path="root"):
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise AssertionError(f"Non-finite float at {path}: {obj}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            assert_no_nan(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            assert_no_nan(v, f"{path}[{i}]")


def check_data_and_lock() -> None:
    manifest = json.loads((RAW / "raw_manifest.json").read_text(encoding="utf-8"))
    sources = {s["id"]: s for s in manifest["sources"]}
    required = [
        "portwatch_chokepoints", "portwatch_daily_chokepoints", "portwatch_ports",
        "bts_border_freight", "pegelonline_rhine_kaub", "usgs_mississippi_memphis",
        "fred_freight_indices", "open_meteo_climate",
        "world_bank_maritime_trade", "natural_earth_110m_land",
    ]
    for rid in required:
        assert rid in sources, f"Missing source in manifest: {rid}"
        f = ROOT / sources[rid]["file"]
        assert f.exists() and f.stat().st_size > 0, f"Missing/empty file: {f}"
    pw_d = sources["portwatch_daily_chokepoints"]
    assert pw_d["rows"] == pw_d["expected_rows"], f"Truncated PortWatch daily: {pw_d['rows']} vs {pw_d['expected_rows']}"
    assert sources["portwatch_chokepoints"]["rows"] == 28, "Expected 28 PortWatch chokepoints"
    assert sources["portwatch_ports"]["rows"] >= 2000, "Expected >= 2000 global ports"
    assert (ROOT / "SOURCES.lock.yaml").exists(), "SOURCES.lock.yaml missing"
    print(f"[PASS] Locked raw sources: {len(sources)} sources, daily={pw_d['rows']:,}, ports={sources['portwatch_ports']['rows']:,}")


def check_json_hygiene() -> None:
    for p in [
        PAPER / "results" / "study_results.json",
        WEB_DATA / "atlas_data.json",
        WEB_DATA / "world_land.json",
        WEB_DATA / "bibliography.json",
        WEB_DATA / "scarcity_ledger.json",
    ]:
        assert p.exists(), f"Missing JSON: {p}"
        txt = p.read_text(encoding="utf-8")
        assert "/home/dev" not in txt, f"Absolute /home/dev path leak in {p.name}"
        assert "100.127.119" not in txt, f"Tailnet IP leak in {p.name}"
        data = json.loads(txt)
        assert_no_nan(data, p.name)
    bib = json.loads((WEB_DATA / "bibliography.json").read_text(encoding="utf-8"))
    dois = [e["doi"] for e in bib["entries"]]
    assert len(dois) == len(set(dois)), "Duplicate DOIs in bibliography!"
    assert all(e.get("verified") for e in bib["entries"]), "Unverified bibliography entry found!"
    assert len(dois) >= 40, f"Expected >=40 verified DOIs, got {len(dois)}"
    print(f"[PASS] JSON hygiene (no NaN/Infinity/leaks) + {len(dois)} unique Crossref-verified DOIs")


def check_csp_and_web() -> None:
    html = (WEB / "index.html").read_text(encoding="utf-8")
    # Zero inline scripts (every <script must have src=)
    for m in re.finditer(r"<script\b([^>]*)>", html, re.I):
        assert "src=" in m.group(1).lower(), f"Inline <script> forbidden: {m.group(0)}"
    assert not re.search(r"\son[a-z]+\s*=", html, re.I), "Inline event handler forbidden in index.html"
    assert not re.search(r"https?://", html), "External HTTP asset forbidden in index.html"
    for jsp in (WEB / "js").glob("*.js"):
        js = jsp.read_text(encoding="utf-8")
        assert "eval(" not in js, f"eval() forbidden in {jsp.name}"
        assert "/home/dev" not in js, f"Path leak in {jsp.name}"
    total_web_mb = sum(p.stat().st_size for p in WEB_DATA.glob("*.json")) / (1024 * 1024)
    assert total_web_mb < 6.0, f"web/data too large: {total_web_mb:.2f} MB"
    pdf = WEB / "paper" / "chokepoint_atlas_study.pdf"
    assert pdf.exists() and pdf.stat().st_size > 100_000, f"Web PDF missing/tiny: {pdf}"
    print(f"[PASS] Strict CSP audit + web/data={total_web_mb:.2f} MB + PDF={pdf.stat().st_size/1024:.1f} KB")


def check_short_deliverables() -> None:
    brief = ROOT / "short" / "BRIEF.md"
    script = ROOT / "short" / "SCRIPT.md"
    assert brief.exists() and script.exists(), "Missing short/{BRIEF,SCRIPT}.md"
    assert brief.stat().st_size > 200 and script.stat().st_size > 200
    print("[PASS] Short-equivalent deliverables present")


def main() -> None:
    check_data_and_lock()
    check_json_hygiene()
    check_csp_and_web()
    check_short_deliverables()
    print("VERIFY_ALL: PASS")


if __name__ == "__main__":
    main()
