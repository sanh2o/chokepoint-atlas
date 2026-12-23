# ChokepointAtlas Constitution

These 10 articles are non-negotiable engineering, scientific, and operational laws for **ChokepointAtlas** and any future downstream study built on its spine.

## Article 1 — One Spine, Many Lenses
Every maritime strait, canal, port, inland waterway gauge, and land border crossing attaches to one canonical identifier schema (`chokepoint_id`, `port_id`, `border_port_code`, `climate_node_id`, `iso3`) inside a strict 4-layer one-way DAG. Never fork ad-hoc coordinate lists per chart or experiment.

## Article 2 — Mandatory Epistemic Triad (`MEASURED / ESTIMATED / ASSUMED / MISSING_IDEAL`)
Every dataset, formula output, table cell, and UI slider declares its epistemic tier:
- **`MEASURED`:** Direct observation from an official public feed (IMF PortWatch AIS transits & port DB, US BTS border crossings, PEGELONLINE Rhine Kaub gauge, Open-Meteo ERA5 reanalysis, World Bank WDI), SHA-256 locked in `SOURCES.lock.yaml`.
- **`ESTIMATED`:** Derived statistical fit, baseline comparison, rolling anomaly, rerouting absorption ratio, or regression elasticity computed deterministically with reported uncertainty (95% bootstrap CI or Newey–West HAC SE).
- **`ASSUMED`:** Explicit scenario or physical-model parameter (e.g., design ship speed, baseline roundtrip days, bunker fuel price, spare border lane capacity), visually badged in every report and interactive slider.
- **`MISSING_IDEAL`:** Material real-world signal absent from open public data (vessel-level HS-6 manifests, private contract freight rates, shipper inventory days, war-risk insurance premiums, bilateral pipeline/rail substitution telemetry), explicitly logged in `data_audit/scarcity_ledger.yaml`.

## Article 3 — Negative Controls & Mass-Conservation Checks
Any claim of climate sensitivity, disruption shock, or rerouting MUST be tested against:
1. Paired mass/vessel-count balance (`Δ_detour / |Δ_primary|` by vessel class) rather than anecdotes, and
2. At least one open-ocean or non-sensitive negative control (e.g., Malacca/Gibraltar rainfall vs. daily transits) to guard against spurious trend correlation.

## Article 4 — Data-Scarcity Ledger First
Before modeling any mode or corridor, `main/data_audit/scarcity_ledger.yaml` scores 8 visibility dimensions across maritime straits, global ports, inland waterways, and land borders. Where public data goes blind, report the blind spot explicitly rather than interpolating fake certainty.

## Article 5 — Deterministic Zero-LLM Core
Zero LLM API calls inside data ingestion, physics solvers, econometric tests, or web rendering. Every statistic in the monograph, web UI, and short-equivalent script traces directly to `main/paper/results/study_results.json` and SHA-256-locked raw inputs.

## Article 6 — Client/Server Physics Parity
Any physical calculation exposed interactively in the browser (`main/web/js/physics_client.js`) MUST mirror the canonical Python engine (`main/engine/maritime_physics.py`) and pass automated parity tests (`main/tests/test_web_physics.mjs`) within `< 1e-6` relative tolerance.

## Article 7 — Strict API-Verified Literature
Every scholarly citation in `main/data/bibliography.{json,bib,csv}` and the PDF monograph MUST be live-verified via the Crossref API (DOI, title, authors, journal, year). Zero hallucinated or unverified DOIs.

## Article 8 — Compute, Disk & Non-Interference Hygiene
- Confirm `/` free space `>= 115 GB` before bulk fetches; keep project footprint `< 250 MB`.
- Respect polite API rate limits and identify requests with a clear `User-Agent`.
- Treat sibling project silos (`sibling freight data silo`, `PowerLawAtlas/`) strictly **read-only**.

## Article 9 — Strict CSP & Privacy Safety
- Zero inline `<script>`, zero inline `on*=` attributes, zero external CDN requests in `main/web/`.
- All data is strictly aggregate, public, non-PII infrastructure/trade telemetry.
- Zero local filesystem path leaks (absolute local paths) or tailnet-only URLs inside distributable static data payloads.

## Article 10 — Owner-Only Gate & Research-Only Disclaimer
- Keep `ChokepointAtlas` strictly **owner-only** on Tailnet FrontDoor (`https://sanh2o.github.io/chokepoint-atlas/`) with explicit `FORBIDDEN` guards in public FrontDoor builds until the owner approves a public release gate in chat.
- Every view, export, and paper carries a clear disclaimer: research and methodological observatory only; not operational routing, maritime safety, navigation, or commercial advice.
