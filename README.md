# ChokepointAtlas

**Global maritime, land-border, and hydro-climate supply-chain chokepoint observatory and cascade lab.**

- **Live Web Observatory:** https://sanh2o.github.iohttps://sanh2o.github.io/chokepoint-atlas/
- **Monograph PDF:** `paper/chokepoint_atlas_study.pdf` (9 pages, 5 figures, SHA-256 locked)
- **Short-Equivalent Brief:** `short/BRIEF.md`

## Empirical Backbone (10 SHA-256-Locked Official Sources)
- **IMF PortWatch Chokepoints:** 28/28 maritime chokepoints (`81,508` daily rows, 2019–2026)
- **IMF PortWatch Ports:** 2,071 global ports across 180 ISO3 economies
- **US BTS Border Crossing Freight:** `11,914` monthly rows (2019–2026)
- **WSV PEGELONLINE Rhine (Kaub):** live inland waterway gauge
- **USGS NWIS Mississippi River:** gauges `07022000` (Thebes, ft) & `07032000` (Memphis, cfs), `2,913` rows
- **FRED Freight Indices:** `631` monthly rows (incl. `PCU483111483111` Deep Sea Freight PPI)
- **Open-Meteo ERA5 Reanalysis:** `31,966` daily rows across 11 nodes (incl. St. Lawrence Seaway freeze window)
- **World Bank WDI:** `6,182` macro context rows
- **Natural Earth / World Land:** `74.7 KB` TopoJSON/GeoJSON vector layer
- **Crossref-Verified Bibliography:** `54` unique DOIs

## Reproducibility & Engines
- `engine/` — Admiralty cube-law, fluid-queue spillback, and Newey-West HAC regression engines (`tests/test_engine.py`, `17/17` OK; JS↔Python parity `3/3` PASS)
- `paper/` — 6 reproducible experiments (`seed 20261223`), 5 vector PDF/PNG figures, Tectonic LaTeX monograph, `SHA256SUMS.txt`
- `web/` — 8-tab CSP-strict Mineral Editorial static observatory (zero external CDNs, zero inline scripts)

## Licensing
- Code & original prose: **MIT License** (`LICENSE`)
- Underlying public datasets remain under their respective upstream open licenses (IMF PortWatch, US BTS, USGS, FRED, WSV, Open-Meteo, World Bank).

*Research observatory only — not trade, logistics, legal, or investment advice.*
