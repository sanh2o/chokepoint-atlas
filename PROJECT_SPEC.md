# ChokepointAtlas — Project Specification

## 1. Mission
Answer one foundational supply-chain question rigorously from open public data:
> **How much of global physical trade passes through how few physical funnels, how do real shocks and hydro-climate limits propagate through those funnels, and which chokepoints are genuinely irreplaceable single-points-of-failure versus reroutable-at-a-cost corridors?**

## 2. Four-Layer One-Way DAG Architecture

```
Layer 3: Observatory, Monograph & Short-Equivalent
         ├── 8-tab Mineral Editorial Web App (main/web/, owner-only https://sanh2o.github.io/chokepoint-atlas/)
         ├── 10–12 page LaTeX PDF Monograph (main/paper/chokepoint_atlas_study.pdf)
         └── Short-Equivalent Brief & 45–55 s Script (main/short/{BRIEF,SCRIPT}.md)
                      ▲
Layer 2: Deterministic Physics, Queueing & Econometric Solvers (main/engine/)
         ├── chokepoint_stats.py (regime shifts, bootstrap CIs, HHI/Shannon, Newey–West HAC lag elasticity, paired absorption)
         ├── maritime_physics.py (Admiralty cube law P∝v³, fleet absorption, CO₂, Rhine draft cliff, fluid-queue border spillback)
         └── run_study_experiments.py (seed 20261223 -> single-source results/study_results.json)
                      ▲
Layer 1: Empirical Reality & Hydro-Climate Ledger (main/data_raw/ + SOURCES.lock.yaml)
         ├── IMF PortWatch Daily Chokepoint Transits & Capacity (2019–2026, ~81.5k rows, vessel class)
         ├── US BTS Monthly Border Crossings (US–Canada & US–Mexico, Trucks & Trains, 2019–2026)
         ├── PEGELONLINE Official Rhine Kaub Water-Level Gauge (live metadata + 30-day series)
         ├── Open-Meteo ERA5 Daily Hydro-Climate Archive (8 chokepoint nodes, 2019–2026)
         └── World Bank WDI Maritime & Trade Indicators (TEU, LSCI, LPI, Merchandise Trade % GDP)
                      ▲
Layer 0: Physical Chokepoint & Port Spine
         ├── 28 Global Maritime Chokepoints (IMF PortWatch database, lat/lon, vessel mix, top industries)
         ├── 2,071 Global Ports (IMF PortWatch ports DB, ISO3, import/export country shares)
         ├── North American Land Ports of Entry (US BTS lat/lon, border, port codes)
         └── Natural Earth 110m Simplified World Land GeoJSON (< 150 KB offline map)
```

## 3. Five Core Empirical Experiments (Seed `20261223`)
1. **Exp 1 — Global Concentration & Multi-Modal Asymmetry:** 28 chokepoints, 2,071 global ports, national single-port import reliance, and North American land-border concentration (HHI, Lorenz/Gini, effective count `exp(H')`).
2. **Exp 2 — Red Sea Natural Experiment (Nov 2023–2026):** Suez & Bab el-Mandeb drawdown vs. Cape of Good Hope absorption by vessel class (`container`, `tanker`, `dry_bulk`, `RoRo`, `general_cargo`), bootstrap CIs, and cube-law fleet-capacity / bunker / CO₂ penalty across speeds 14–21 kn.
3. **Exp 3 — Hydro-Climate Chokepoint Elasticity & Negative Controls:** Panama Canal Gatun Lake rolling rainfall anomaly (30/90/180/365d) vs. daily transits with Newey–West HAC SEs and OOS split; Bering Strait thaw window; Rhine Kaub nonlinear draft cliff; Malacca & Gibraltar open-ocean negative controls.
4. **Exp 4 — Land-Border Chokepoints & Closure Spillback:** US–Canada & US–Mexico BTS truck/rail freight concentration, COVID-2020 & Feb-2022 Ambassador Bridge anomalies, and deterministic fluid-queue spillback curves (`queue_km`, `recovery_hours`) for Detroit–Windsor, Laredo, Buffalo–Niagara, and Blaine.
5. **Exp 5 — Substitutability vs. Fragility Taxonomy:** Reproducible 2-axis scoring of all 28 maritime + top land chokepoints separating irreplaceable single-points-of-failure from reroutable-at-a-cost and high-throughput resilient corridors.

## 4. Gate Cadence
- **Gate G0:** Scaffold, Constitution, Spec, Data-Scarcity Ledger (in progress).
- **Gate G1:** Full SHA-256-locked data ingestion + Crossref-verified bibliography.
- **Gate G2:** Deterministic engines + unit tests + 5 reproducible experiments + 4 figures + compiled PDF monograph.
- **Gate G3:** 8-tab CSP-strict web observatory + JS/Python parity test + short-equivalent brief/script + owner-only Tailnet FrontDoor wiring + full Playwright audit.
- **Gate G4 (Owner decision, deferred):** Public GitHub repository / Pages release (strictly gated on explicit owner approval in chat).
