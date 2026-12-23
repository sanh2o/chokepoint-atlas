/* ChokepointAtlas — 8-Tab Mineral Editorial Observatory Controller (CSP-strict) */
(function () {
  "use strict";

  const C = window.ChokepointCharts;
  const P = window.ChokepointPhysics;
  const B = window.ChokepointBib;

  let STATE = {
    atlas: null,
    worldLand: null,
    bib: null,
    scarcity: null,
    tab: "overview",
    regionFilter: "All",
    selectedCp: "chokepoint4",
    cpMetric: "n_total",
    borderKey: "US-Mexico Border",
  };

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function badge(tier) {
    const t = String(tier || "MEASURED").toUpperCase();
    const cls = t.includes("MEAS") ? "badge-measured"
      : t.includes("EST") ? "badge-estimated"
      : t.includes("ASSUM") ? "badge-assumed"
      : t.includes("MISS") ? "badge-missing"
      : "badge-neutral";
    return el("span", `badge ${cls}`, t);
  }

  function fmtNum(v, dec) {
    if (v === null || v === undefined || !Number.isFinite(Number(v))) return "—";
    return Number(v).toLocaleString("en-US", { minimumFractionDigits: dec || 0, maximumFractionDigits: dec || 0 });
  }

  function setActiveTab(tab) {
    STATE.tab = tab;
    document.querySelectorAll("#main-tabs a").forEach((a) => {
      a.classList.toggle("active", a.dataset.tab === tab);
    });
    renderTab(tab);
    window.scrollTo({ top: 0, behavior: "auto" });
  }

  function renderOverview(root) {
    const A = STATE.atlas;
    const e1 = A.exp1;
    const e2 = A.exp2_red_sea;
    const e3 = A.exp3_climate;

    // 1-minute Short-Equivalent Executive Hero
    const hero = el("section", "hero-brief");
    hero.append(
      el("p", "kicker", `Short-Equivalent Brief · ${A.meta.daily_rows.toLocaleString("en-US")} Daily Observations (${A.meta.date_min} to ${A.meta.date_max})`),
      el("h1", "", "Global trade funnels through a handful of physical bottlenecks — and when one snaps, ships don't stop; they burn far more fuel and time."),
      el("p", "lead", `Across ${A.meta.n_chokepoints} IMF PortWatch maritime chokepoints and ${A.meta.n_global_ports.toLocaleString("en-US")} global ports, the top five passages dominate world capacity while single-port import reliance hits ≥70% in ${e1.countries_top1_ge70_pct} economies. Real natural experiments show sharp divergence: Red Sea attacks cut Bab el-Mandeb transits by ${Math.abs(e2.corridors.bab_el_mandeb.n_total.pct_change).toFixed(1)}% as containers detoured around Africa, while Panama's 2023–24 El Niño drought cut daily transits by ${Math.abs(e3.panama_drought_2023_2024_transits.pct_change).toFixed(1)}% — yet open-ocean controls like Malacca show near-zero drought sensitivity.`)
    );
    const kpis = el("div", "kpi-grid");
    const bemDelta = e2.corridors.bab_el_mandeb.n_total.pct_change;
    const bemContDelta = e2.corridors.bab_el_mandeb.n_container.pct_change;
    const panBest = e3.panama_rolling_lags[e3.panama_best_lag];
    const items = [
      ["Bab el-Mandeb Transits", `${bemDelta.toFixed(1)}%`, `Containers ${bemContDelta.toFixed(1)}% (2024+ vs 2022–23)`, "crimson"],
      ["Cape Absorption Ratio", `${e2.absorption_bab_el_mandeb_to_cape.n_total.absorption_pct ?? "—"}%`, "Δ Cape ÷ |Δ Bab el-Mandeb| total vessels", "amber"],
      ["Panama Best Rain Lag", `${e3.panama_best_lag}`, `r = +${panBest.pearson_r.toFixed(3)} · Malacca null: ${e3.negative_control_malacca_180d.pearson_r.toFixed(3)} · Gibraltar ctrl: +${e3.negative_control_gibraltar_180d.pearson_r.toFixed(3)}`, "teal"],
      ["Single-Port Reliance", `${e1.countries_top1_ge70_pct} / ${A.meta.n_countries}`, "Economies with ≥70% imports at 1 port", ""],
    ];
    for (const [l, v, s, cls] of items) {
      const k = el("div", "kpi");
      k.append(el("div", "label", l), el("div", `val ${cls}`, v), el("div", "sub", s));
      kpis.appendChild(k);
    }
    hero.appendChild(kpis);
    const jumpRow = el("div", "controls-row");
    jumpRow.style.marginTop = "12px";
    for (const [label, href, cls] of [
      ["Explore Red Sea Natural Experiment →", "#corridors", "btn"],
      ["Open Detour & CO₂ Lab", "#simulator", "btn secondary"],
      ["Read PDF Monograph", "#paper", "btn secondary"],
    ]) {
      const a = el("a", cls, label);
      a.href = href;
      jumpRow.appendChild(a);
    }
    hero.appendChild(jumpRow);
    root.appendChild(hero);

    // Interactive World Map Card
    const mapCard = el("section", "card");
    const hdr = el("div", "card-header");
    const ht = el("div");
    ht.append(el("p", "kicker", "Layer 0 + Layer 1 Spine · Natural Earth Offline Projection"), el("h2", "", "Global Chokepoint Map (28 Maritime + 4 Land Borders + Rhine Kaub)"));
    hdr.append(ht, badge("MEASURED"));
    mapCard.appendChild(hdr);

    const filterRow = el("div", "controls-row");
    const filters = ["All", "Maritime", "Land Borders", "Inland Waterways", "EMEA", "Asia-Pacific", "Americas", "Arctic"];
    const mapBox = el("div", "map-box chart-wrap");
    const drawFilteredMap = () => {
      const f = STATE.regionFilter;
      const ms = A.map_markers.filter((m) => {
        if (f === "All") return true;
        if (f === "Maritime") return m.mode === "maritime";
        if (f === "Land Borders") return m.mode === "land_border";
        if (f === "Inland Waterways") return m.mode === "inland_waterway";
        return m.region === f;
      });
      C.drawWorldMap(mapBox, STATE.worldLand, ms, (d) => {
        if (d.mode === "maritime") {
          STATE.selectedCp = d.id;
          window.location.hash = "#corridors";
        } else if (d.mode === "land_border") {
          window.location.hash = "#borders";
        } else {
          window.location.hash = "#climate";
        }
      });
    };
    for (const f of filters) {
      const btn = el("button", `chip ${STATE.regionFilter === f ? "active" : ""}`, f);
      btn.type = "button";
      btn.addEventListener("click", () => {
        STATE.regionFilter = f;
        filterRow.querySelectorAll(".chip").forEach((c) => c.classList.toggle("active", c.textContent === f));
        drawFilteredMap();
      });
      filterRow.appendChild(btn);
    }
    mapCard.append(filterRow, mapBox);

    const leg = el("div", "legend-row");
    for (const [col, txt] of [
      [C.PALETTE.crimson, "Single-point failure / severe shock"],
      [C.PALETTE.amber, "Detour surge beneficiary"],
      [C.PALETTE.indigo, "Climate / bypass-constrained"],
      [C.PALETTE.teal, "Resilient / reroutable passage"],
    ]) {
      const span = el("span", "");
      const dot = el("span", "legend-dot");
      dot.style.background = col;
      span.append(dot, document.createTextNode(txt));
      leg.appendChild(span);
    }
    mapCard.append(leg, el("p", "note", "Circle area scales with annualized cargo capacity (Mt/yr) for maritime passages. Click any node to inspect its empirical evidence tab."));
    root.appendChild(mapCard);
    drawFilteredMap();

    // Epistemic Triad + Fragility Matrix preview
    const matCard = el("section", "card");
    const mh = el("div", "card-header");
    mh.append(el("h2", "", "Substitutability vs. Fragility Matrix (All 28 Maritime Chokepoints)"), badge("ESTIMATED"));
    matCard.appendChild(mh);
    const scWrap = el("div", "chart-wrap");
    matCard.appendChild(scWrap);
    matCard.appendChild(el("p", "note", "Weights: 40% detour / no-bypass penalty + 35% observed shock drawdown & volatility + 25% vessel-class concentration / climate exposure. Transparency over black-box indices."));
    root.appendChild(matCard);

    const labelOffsets = {
      "Kerch Strait": [9, 3],
      "Strait of Hormuz": [14, 3],
      "Bering Strait": [8, 3],
      "Bab el-Mandeb Strait": [12, -3],
      "Bosporus Strait": [-54, -8],
      "Suez Canal": [12, 6],
      "Panama Canal": [-46, 18],
      "Gibraltar Strait": [12, 4],
      "Malacca Strait": [8, -14],
      "Cape of Good Hope": [-48, -22],
      "Taiwan Strait": [14, 14],
      "Dover Strait": [-38, 22],
    };
    const scItems = A.exp5_taxonomy.taxonomy.map((t) => {
      const off = labelOffsets[t.name];
      return {
        x: t.scale_score,
        y: t.fragility_score,
        size: t.ann_capacity_mt,
        color: C.colorForRegime(t.quadrant),
        label: t.name,
        shortLabel: t.name.replace(" Strait", "").replace(" Canal", ""),
        showLabel: Boolean(off),
        dx: off ? off[0] : undefined,
        dy: off ? off[1] : undefined,
        tipLines: [
          `Scale: ${t.scale_score}/100 (${fmtNum(t.ann_capacity_mt, 0)} Mt/yr)`,
          `Fragility: ${t.fragility_score}/100`,
          `Detour: ${t.has_sea_bypass ? (t.detour_nm === 0 ? "Open ocean" : `+${fmtNum(t.detour_nm)} nm`) : "No sea bypass"}`,
          `Bypass: ${t.bypass_label}`,
        ],
      };
    });
    C.drawScatter(scWrap, scItems, { xLabel: "Throughput Scale Score (log annual Mt, 0–100)", yLabel: "Empirical Fragility / Detour Penalty (0–100)", xDomain: [0, 114], yDomain: [0, 96] });
  }

  function renderCorridors(root) {
    const A = STATE.atlas;
    const e2 = A.exp2_red_sea;

    const top = el("section", "card");
    const th = el("div", "card-header");
    th.append(el("div"));
    th.firstChild.append(el("p", "kicker", "IMF PortWatch Daily Series · 2019–2026 Monthly Aggregates"), el("h1", "", "28 Global Chokepoints & Red Sea Natural Experiment"));
    th.append(badge("MEASURED"));
    top.appendChild(th);

    // Paired Red Sea comparator
    const subH = el("h2", "", "Paired Audit: Suez & Bab el-Mandeb vs. Cape of Good Hope");
    top.appendChild(subH);
    const rsWrap = el("div", "chart-wrap");
    top.appendChild(rsWrap);
    top.appendChild(el("p", "note", `Baseline: ${e2.baseline_window} · Crisis: ${e2.crisis_window}. Ever Given blockage (23–29 Mar 2021) Suez dipped to ${e2.ever_given_2021.min_day_transits} transits/day (mean ${e2.ever_given_2021.blockage_mean_transits} vs pre ${e2.ever_given_2021.pre_mean_transits}).`));

    const tw = el("div", "table-wrap");
    tw.style.marginTop = "12px";
    const tbl = el("table");
    const thead = el("thead");
    thead.innerHTML = "<tr><th>Vessel Class</th><th class='num'>Bab el-Mandeb Δ%</th><th class='num'>Suez Δ%</th><th class='num'>Cape Δ%</th><th class='num'>BEM→Cape Absorption</th></tr>";
    tbl.appendChild(thead);
    const tbody = el("tbody");
    for (const [k, label] of [
      ["n_total", "All Vessels"],
      ["n_container", "Containers"],
      ["n_tanker", "Tankers"],
      ["n_dry_bulk", "Dry Bulk"],
      ["n_roro", "RoRo (Vehicles)"],
      ["capacity", "Cargo Capacity (DWT)"],
    ]) {
      const tr = el("tr");
      const bem = e2.corridors.bab_el_mandeb[k].pct_change;
      const su = e2.corridors.suez[k].pct_change;
      const cp = e2.corridors.cape_good_hope[k].pct_change;
      const ab = e2.absorption_bab_el_mandeb_to_cape[k].absorption_pct;
      tr.append(
        el("td", "", label),
        el("td", "num", `${bem >= 0 ? "+" : ""}${bem.toFixed(1)}%`),
        el("td", "num", `${su >= 0 ? "+" : ""}${su.toFixed(1)}%`),
        el("td", "num", `${cp >= 0 ? "+" : ""}${cp.toFixed(1)}%`),
        el("td", "num", ab !== null && ab !== undefined ? `${ab.toFixed(1)}%` : "—")
      );
      tbody.appendChild(tr);
    }
    tbl.appendChild(tbody);
    tw.appendChild(tbl);
    top.appendChild(tw);
    root.appendChild(top);

    C.drawTimeSeries(rsWrap, [
      { label: "Suez Canal", color: C.PALETTE.crimson, points: e2.monthly_series.suez.map((r) => ({ date: r.date, value: r.n_total })) },
      { label: "Bab el-Mandeb", color: C.PALETTE.indigo, dash: "5,3", points: e2.monthly_series.bab_el_mandeb.map((r) => ({ date: r.date, value: r.n_total })) },
      { label: "Cape of Good Hope", color: C.PALETTE.amber, points: e2.monthly_series.cape_good_hope.map((r) => ({ date: r.date, value: r.n_total })) },
    ], {
      yLabel: "Mean daily transits",
      bands: [{ start: "2023-11-15", end: e2.monthly_series.suez[e2.monthly_series.suez.length - 1].date, label: "Red Sea crisis", color: "#fee2e2", opacity: 0.45 }],
    });

    // Macro Freight Price Pass-Through Card (FRED PCU483111483111 vs PortWatch Cape Share)
    const e6 = A.exp6_macro_passthrough;
    if (e6 && e6.monthly_series) {
      const mCard = el("section", "card");
      const mh = el("div", "card-header");
      const md = el("div");
      md.append(el("p", "kicker", `FRED PCU483111483111 + PortWatch (${e6.window})`), el("h2", "", "Macro Freight Price Pass-Through: Deep Sea PPI vs. Red Sea Diversion"));
      mh.append(md, badge("MEASURED"));
      mCard.appendChild(mh);

      const mk = el("div", "kpi-grid");
      for (const [l, v, s, cls] of [
        ["COVID Peak PPI", `${e6.ppi_peak_value.toFixed(1)}`, `Month: ${e6.ppi_peak_month}`, ""],
        ["2023 Pre-Crisis", `${e6.ppi_2023_pre_redsea.toFixed(1)}`, `vs 2019 baseline (${e6.ppi_2019.toFixed(1)})`, "teal"],
        ["2024–26 Red Sea PPI", `${e6.ppi_2024_2026_redsea.toFixed(1)}`, `${e6.ppi_redsea_vs_2023_pct >= 0 ? "+" : ""}${e6.ppi_redsea_vs_2023_pct.toFixed(1)}% vs 2023 · ${e6.ppi_redsea_vs_2019_pct >= 0 ? "+" : ""}${e6.ppi_redsea_vs_2019_pct.toFixed(1)}% vs 2019`, "crimson"],
        ["Post-COVID β (Cape%)", `${e6.post_covid_reg_cape.slope >= 0 ? "+" : ""}${e6.post_covid_reg_cape.slope.toFixed(2)}`, `p_NW=${e6.post_covid_reg_cape.slope_p_nw.toExponential(2)} · R²=${e6.post_covid_reg_cape.r2.toFixed(3)}`, "amber"],
      ]) {
        const k = el("div", "kpi");
        k.append(el("div", "label", l), el("div", `val ${cls}`, v), el("div", "sub", s));
        mk.appendChild(k);
      }
      mCard.appendChild(mk);
      const mChart = el("div", "chart-wrap");
      mCard.appendChild(mChart);
      const ppiBase = e6.ppi_2019 || 1;
      C.drawTimeSeries(mChart, [
        { label: "Deep Sea PPI (2019=100)", color: C.PALETTE.ink, points: e6.monthly_series.filter((r) => r.ppi_deep_sea !== null).map((r) => ({ date: r.date, value: (r.ppi_deep_sea / ppiBase) * 100 })) },
        { label: "Cape Diversion Share (%)", color: C.PALETTE.amber, dash: "5,3", points: e6.monthly_series.map((r) => ({ date: r.date, value: r.cape_share_pct })) },
      ], {
        yLabel: "Index (2019=100) / Share %",
        bands: [{ start: "2023-11-15", end: e6.monthly_series[e6.monthly_series.length - 1].date, label: "Red Sea crisis", color: "#fee2e2", opacity: 0.4 }],
      });
      mCard.appendChild(el("p", "note", `Solid ink: US Deep Sea Freight PPI indexed to 2019=100. Dashed amber: Cape/(Cape+Suez) transit share (%). Post-COVID HAC regression window: ${e6.post_covid_window}.`));
      root.appendChild(mCard);
    }

    // Individual chokepoint explorer
    const expCard = el("section", "card");
    expCard.append(el("h2", "", "Inspect Any of the 28 Maritime Chokepoints"));
    const ctrl = el("div", "controls-row");
    const cpSel = el("select");
    for (const c of A.chokepoints) {
      const opt = el("option", "", `${c.name} (${fmtNum(c.ann_capacity_mt, 0)} Mt/yr)`);
      opt.value = c.portid;
      if (c.portid === STATE.selectedCp) opt.selected = true;
      cpSel.appendChild(opt);
    }
    const metSel = el("select");
    for (const [k, l] of [["n_total", "All Transits/day"], ["n_container", "Containers/day"], ["n_tanker", "Tankers/day"], ["n_dry_bulk", "Dry Bulk/day"], ["n_roro", "RoRo/day"], ["cap_mt", "Cargo Capacity (Mt/day)"]]) {
      const opt = el("option", "", l);
      opt.value = k;
      if (k === STATE.cpMetric) opt.selected = true;
      metSel.appendChild(opt);
    }
    ctrl.append(cpSel, metSel);
    expCard.appendChild(ctrl);

    const cpMeta = el("div", "controls-row");
    const cpChart = el("div", "chart-wrap");
    expCard.append(cpMeta, cpChart);
    root.appendChild(expCard);

    const drawSelected = () => {
      STATE.selectedCp = cpSel.value;
      STATE.cpMetric = metSel.value;
      const obj = A.chokepoints.find((c) => c.portid === STATE.selectedCp) || A.chokepoints[0];
      const series = A.chokepoint_monthly[obj.portid] || [];
      cpMeta.innerHTML = "";
      cpMeta.append(
        badge("MEASURED"),
        el("span", "badge badge-neutral", `${obj.region}`),
        el("span", "badge badge-assumed", obj.has_sea_bypass ? `Bypass: ${obj.bypass_label}` : "No sea bypass"),
        el("span", "badge badge-estimated", `Fragility ${obj.fragility_score}/100`),
        el("span", "badge badge-neutral", `Top industry: ${obj.industry_top1 || "—"}`)
      );
      C.drawTimeSeries(cpChart, [
        { label: obj.name, color: C.PALETTE.teal, points: series.map((r) => ({ date: r.date, value: r[STATE.cpMetric] })) },
      ], {
        yLabel: STATE.cpMetric === "cap_mt" ? "Capacity (Mt/day)" : "Vessels / day",
      });
    };
    cpSel.addEventListener("change", drawSelected);
    metSel.addEventListener("change", drawSelected);
    drawSelected();
  }

  function renderPorts(root) {
    const A = STATE.atlas;
    const e1 = A.exp1;

    const head = el("section", "card");
    const hh = el("div", "card-header");
    const hd = el("div");
    hd.append(el("p", "kicker", `IMF PortWatch Ports DB · ${A.meta.n_global_ports.toLocaleString("en-US")} Global Seaports`), el("h1", "", "National Port Import Concentration & Top Hubs"));
    hh.append(hd, badge("MEASURED"));
    head.appendChild(hh);

    const kpis = el("div", "kpi-grid");
    for (const [l, v, s] of [
      ["Global Ports", fmtNum(A.meta.n_global_ports), `Across ${A.meta.n_countries} economies`],
      ["Global Port HHI", fmtNum(e1.global_port_vessel_concentration.hhi, 1), `Effective ports: ${fmtNum(e1.global_port_vessel_concentration.effective_n, 0)}`],
      ["≥70% Top-1 Import", `${e1.countries_top1_ge70_pct} nations`, `Multi-port (≥3): ${e1.multi_port_ge70_pct}/${e1.multi_port_countries_n}`],
      ["Median Top-1 Share", `${e1.median_country_top1_share_pct.toFixed(1)}%`, "Maritime import volume at #1 port"],
    ]) {
      const k = el("div", "kpi");
      k.append(el("div", "label", l), el("div", "val", v), el("div", "sub", s));
      kpis.appendChild(k);
    }
    head.appendChild(kpis);
    root.appendChild(head);

    const two = el("div", "two-col");
    const leftC = el("section", "card");
    leftC.append(el("h2", "", "Multi-Port Economies Most Reliant on 1 Port"));
    const barWrap = el("div", "chart-wrap");
    leftC.appendChild(barWrap);
    two.appendChild(leftC);

    const rightC = el("section", "card");
    rightC.append(el("h2", "", "World Bank Container Port Traffic (Top 12, M TEU)"));
    const wbWrap = el("div", "chart-wrap");
    rightC.appendChild(wbWrap);
    two.appendChild(rightC);
    root.appendChild(two);

    const multiTop = e1.countries_concentration.filter((c) => c.n_ports >= 3).slice(0, 14);
    C.drawHorizBars(barWrap, multiTop.map((c) => ({
      label: `${c.country} (${c.n_ports})`,
      value: c.top1_import_share_pct,
      color: c.top1_import_share_pct >= 75 ? C.PALETTE.crimson : C.PALETTE.amber,
      tipLines: [`Top Port: ${c.top_port_name}`, `Share: ${c.top1_import_share_pct.toFixed(1)}%`, `HHI: ${c.hhi.toFixed(0)} · Eff. ports: ${c.effective_ports}`],
    })), { left: 165, valLabel: (d) => `${d.value.toFixed(1)}%`, xFormat: (v) => `${v}%` });

    C.drawHorizBars(wbWrap, A.world_bank.top_teu.map((c) => ({
      label: `${c.country} (${c.year})`,
      value: c.teu_m,
      color: C.PALETTE.teal,
      tipLines: [`${c.teu_m.toFixed(2)} million TEU (${c.year})`, "World Bank WDI IS.SHP.GOOD.TU"],
    })), { left: 165, valLabel: (d) => `${d.value.toFixed(1)}M` });

    // Searchable top 120 ports table
    const tCard = el("section", "card");
    tCard.append(el("h2", "", "Search Top 120 Global Ports by Vessel Calls"));
    const srch = el("input");
    srch.type = "search";
    srch.placeholder = "Filter port, country, or industry…";
    srch.style.marginBottom = "10px";
    tCard.appendChild(srch);
    const tw = el("div", "table-wrap");
    const tbl = el("table");
    tbl.innerHTML = "<thead><tr><th>Port</th><th>Country</th><th class='num'>Vessel Calls</th><th class='num'>Import Share %</th><th class='num'>Export Share %</th><th>Top Industry</th></tr></thead>";
    const tb = el("tbody");
    tbl.appendChild(tb);
    tw.appendChild(tbl);
    tCard.appendChild(tw);
    root.appendChild(tCard);

    const drawTbl = () => {
      const q = srch.value.trim().toLowerCase();
      tb.innerHTML = "";
      A.top_ports.filter((p) => !q || `${p.name} ${p.country} ${p.industry_top1}`.toLowerCase().includes(q)).slice(0, 60).forEach((p) => {
        const tr = el("tr");
        tr.append(
          el("td", "", p.name),
          el("td", "", p.country),
          el("td", "num", fmtNum(p.vessel_total)),
          el("td", "num", `${p.share_imp_pct?.toFixed(1) ?? "—"}%`),
          el("td", "num", `${p.share_exp_pct?.toFixed(1) ?? "—"}%`),
          el("td", "", p.industry_top1 || "—")
        );
        tb.appendChild(tr);
      });
    };
    srch.addEventListener("input", drawTbl);
    drawTbl();
  }

  function renderClimate(root) {
    const A = STATE.atlas;
    const e3 = A.exp3_climate;

    const panCard = el("section", "card");
    const ph = el("div", "card-header");
    const pd = el("div");
    pd.append(el("p", "kicker", "Open-Meteo ERA5 (2019–2026) + PortWatch Daily + Negative Controls"), el("h1", "", "Hydro-Climate Chokepoint Stress & Negative Controls"));
    ph.append(pd, badge("ESTIMATED"));
    panCard.appendChild(ph);

    const kpis = el("div", "kpi-grid");
    const best = e3.panama_rolling_lags[e3.panama_best_lag];
    for (const [l, v, s, cls] of [
      ["Panama Best Lag", e3.panama_best_lag, `r = ${best.pearson_r >= 0 ? "+" : ""}${best.pearson_r.toFixed(3)} · p_NW = ${best.slope_p_nw.toExponential(2)}`, "teal"],
      ["2023–24 Drought Drop", `${e3.panama_drought_2023_2024_transits.pct_change.toFixed(1)}%`, `Cargo cap: ${e3.panama_drought_2023_2024_capacity_mt.pct_change.toFixed(1)}%`, "crimson"],
      ["Malacca [CTRL]", `r = ${e3.negative_control_malacca_180d.pearson_r.toFixed(3)}`, `Open-ocean null (p_NW=${e3.negative_control_malacca_180d.slope_p_nw.toFixed(3)})`, ""],
      ["Bering Thaw Window", `${e3.bering_thaw_multiplier}×`, "Transits when T≥0°C vs T<0°C", "amber"],
    ]) {
      const k = el("div", "kpi");
      k.append(el("div", "label", l), el("div", `val ${cls}`, v), el("div", "sub", s));
      kpis.appendChild(k);
    }
    panCard.appendChild(kpis);

    const two = el("div", "two-col");
    const panBox = el("div", "chart-wrap");
    const ctrlBox = el("div", "chart-wrap");
    const c1 = el("div");
    c1.append(el("h3", "", "Panama Canal Monthly Daily Transits (El Niño Shaded)"), panBox);
    const c2 = el("div");
    c2.append(el("h3", "", "Hydro-Climate Correlations vs. Open-Ocean Controls"), ctrlBox);
    two.append(c1, c2);
    panCard.appendChild(two);
    root.appendChild(panCard);

    C.drawTimeSeries(panBox, [
      { label: "Panama Transits/day", color: C.PALETTE.ink, points: e3.panama_monthly.map((r) => ({ date: r.date, value: r.n_total })) },
    ], {
      yLabel: "Vessels / day",
      bands: [{ start: "2023-11-01", end: "2024-05-31", label: "El Niño slot cuts", color: "#fef3c7", opacity: 0.7, labelColor: "#92400e" }],
    });

    C.drawHorizBars(ctrlBox, [
      { label: "Bering Strait (temp °C)", value: e3.bering_temp_regression.pearson_r, color: C.PALETTE.indigo },
      { label: "Panama (365d rain z)", value: e3.panama_rolling_lags["365d"].pearson_r, color: C.PALETTE.teal },
      { label: "Panama (180d rain z)", value: e3.panama_rolling_lags["180d"].pearson_r, color: C.PALETTE.teal },
      { label: "Panama (90d rain z)", value: e3.panama_rolling_lags["90d"].pearson_r, color: C.PALETTE.teal },
      { label: "Panama (30d rain z)", value: e3.panama_rolling_lags["30d"].pearson_r, color: C.PALETTE.teal },
      { label: "Malacca [CTRL] (180d)", value: e3.negative_control_malacca_180d.pearson_r, color: C.PALETTE.slate },
      { label: "Gibraltar [CTRL] (180d)", value: e3.negative_control_gibraltar_180d.pearson_r, color: C.PALETTE.slate },
    ], { left: 165, minVal: -0.2, xFormat: (v) => v.toFixed(2), valLabel: (d) => `${d.value >= 0 ? "+" : ""}${d.value.toFixed(3)}` });

    // Rhine Kaub interactive draft-load cliff card
    const rhineCard = el("section", "card");
    const rh = el("div", "card-header");
    rh.append(el("div"), badge("MEASURED"));
    rh.firstChild.append(el("p", "kicker", `Live WSV Germany PEGELONLINE Gauge · Kaub (km 546.23)`), el("h2", "", "Rhine Low-Water Barge Draft Cliff Calculator"));
    rhineCard.appendChild(rh);

    const sliderBox = el("div", "slider-item");
    sliderBox.style.marginBottom = "12px";
    const sTop = el("div", "slider-top");
    const sLbl = el("span", "", "Kaub Water-Level Gauge (cm) ");
    sLbl.appendChild(badge("ASSUMED"));
    const sVal = el("span", "slider-val", `${Math.round(e3.rhine_kaub_latest_cm)} cm`);
    sTop.append(sLbl, sVal);
    const rng = document.createElement("input");
    rng.type = "range";
    rng.min = "20";
    rng.max = "300";
    rng.step = "1";
    rng.value = String(Math.round(e3.rhine_kaub_latest_cm));
    sliderBox.append(sTop, rng);
    rhineCard.appendChild(sliderBox);

    const rkKpis = el("div", "kpi-grid");
    const rkCurve = el("div", "chart-wrap");
    rhineCard.append(rkKpis, rkCurve);
    rhineCard.appendChild(el("p", "note", `Live observed PEGELONLINE reading at fetch: ${e3.rhine_kaub_latest_cm.toFixed(0)} cm (30-day range: ${e3.rhine_kaub_p30d_min_cm ?? "—"}–${e3.rhine_kaub_p30d_max_cm ?? "—"} cm). Cape of Good Hope experiences ${e3.cape_gale_days_per_yr_ge60kmh} gale days/yr (gusts ≥60 km/h) vs. ${e3.bab_el_mandeb_gale_days_per_yr_ge60kmh} at Bab el-Mandeb.`));
    root.appendChild(rhineCard);

    const curvePts = [];
    for (let g = 20; g <= 300; g += 5) {
      curvePts.push({ x: g, y: P.rhineKaubLoadFactor(g).load_factor_pct });
    }
    const updateRhine = () => {
      const g = Number(rng.value);
      sVal.textContent = `${g} cm`;
      const r = P.rhineKaubLoadFactor(g);
      rkKpis.innerHTML = "";
      for (const [l, v, s, cls] of [
        ["Est. Payload Load", `${r.load_factor_pct.toFixed(1)}%`, `Regime: ${r.regime.replace(/_/g, " ")}`, r.load_factor_pct < 50 ? "crimson" : "teal"],
        ["Effective Draft", `${r.effective_draft_cm.toFixed(0)} cm`, `Channel depth: ${r.water_depth_cm.toFixed(0)} cm`, ""],
        ["Barges Needed", r.barges_per_reference_cargo ? `${r.barges_per_reference_cargo.toFixed(2)}×` : "Unnavigable", "Multiplier vs. full draft", "amber"],
        ["Live Fetch Reading", `${e3.rhine_kaub_latest_cm.toFixed(0)} cm`, "WSV PEGELONLINE", ""],
      ]) {
        const k = el("div", "kpi");
        k.append(el("div", "label", l), el("div", `val ${cls}`, v), el("div", "sub", s));
        rkKpis.appendChild(k);
      }
      C.drawLineCurve(rkCurve, curvePts, {
        xLabel: "Kaub Gauge Level (cm)",
        yLabel: "Est. Barge Payload (%)",
        yDomain: [0, 108],
        refX: g,
        refLabel: `${g} cm`,
        dot: { x: g, y: r.load_factor_pct },
        color: C.PALETTE.indigo,
      });
    };
    rng.addEventListener("input", updateRhine);
    updateRhine();

    // Nested Confounding Decomposition (Gibraltar vs Panama vs Malacca)
    const cd = e3.confounding_decomposition;
    if (cd) {
      const cdCard = el("section", "card");
      const cdh = el("div", "card-header");
      cdh.append(el("h2", "", "Nested Confounding Decomposition (Why Negative Controls Matter)"), badge("ESTIMATED"));
      cdCard.appendChild(cdh);
      const ctw = el("div", "table-wrap");
      const tbl = el("table");
      tbl.innerHTML = "<thead><tr><th>Chokepoint / Lag</th><th class='num'>M1 Raw β (p_NW)</th><th class='num'>M2 +Month FE β (p_NW)</th><th class='num'>M3 +Red Sea β (p_NW)</th><th class='num'>M3 R²</th></tr></thead>";
      const tb = el("tbody");
      for (const [k, label] of [
        ["panama_180d", "Panama (180d rain z)"],
        ["panama_365d", "Panama (365d rain z)"],
        ["malacca_180d", "Malacca [CTRL] (180d)"],
        ["gibraltar_180d", "Gibraltar [CTRL] (180d)"],
      ]) {
        if (!cd[k]) continue;
        const m1 = cd[k].M1_raw, m2 = cd[k].M2_month_fe, m3 = cd[k].M3_month_fe_redsea;
        const tr = el("tr");
        const fp = (p) => (p < 0.0001 ? "<1e-4" : p.toFixed(4));
        tr.append(
          el("td", "", label),
          el("td", "num", `${m1.beta >= 0 ? "+" : ""}${m1.beta.toFixed(2)} (${fp(m1.p_nw)})`),
          el("td", "num", `${m2.beta >= 0 ? "+" : ""}${m2.beta.toFixed(2)} (${fp(m2.p_nw)})`),
          el("td", "num", `${m3.beta >= 0 ? "+" : ""}${m3.beta.toFixed(2)} (${fp(m3.p_nw)})`),
          el("td", "num", m3.r2.toFixed(3))
        );
        tb.appendChild(tr);
      }
      tbl.appendChild(tb); ctw.appendChild(tbl); cdCard.appendChild(ctw);
      cdCard.appendChild(el("p", "note", "Adding 11 calendar-month fixed effects (M2) and a post-Nov-2023 Red Sea indicator (M3) directly tests whether Gibraltar's raw positive slope is seasonal/regime confounding while checking whether Panama's drought elasticity survives."));
      root.appendChild(cdCard);
    }

    // USGS Mississippi & St. Lawrence Seaway Card
    const ms = e3.mississippi_waterway;
    const stl = e3.st_lawrence_freeze;
    if (ms && ms.monthly) {
      const mCard = el("section", "card");
      const mh = el("div", "card-header");
      const md = el("div");
      md.append(el("p", "kicker", ms.sites), el("h2", "", "North American Inland Waterways: Mississippi Drought & St. Lawrence Freeze"));
      mh.append(md, badge("MEASURED"));
      mCard.appendChild(mh);

      const mk = el("div", "kpi-grid");
      for (const [l, v, s, cls] of [
        ["Thebes Latest Stage", `${ms.thebes_latest_ft.toFixed(2)} ft`, `Min: ${ms.thebes_record_min_ft.toFixed(2)} ft (${ms.thebes_record_min_date})`, "teal"],
        ["Thebes Days < 5 ft", `${ms.thebes_days_lt_5ft}`, `Days < 2 ft: ${ms.thebes_days_lt_2ft}`, ms.thebes_days_lt_5ft > 0 ? "amber" : ""],
        ["Memphis Low Flow", `${ms.memphis_record_min_kcfs.toFixed(1)}k cfs`, `Latest: ${ms.memphis_latest_kcfs.toFixed(1)}k cfs (${ms.memphis_record_min_date})`, "crimson"],
        ["St. Lawrence Freeze", stl ? `${stl.mean_days_lt_0c_per_yr} d/yr` : "—", stl ? `Mean FDD: ${stl.mean_fdd_c_days} °C·d` : "", "indigo"],
      ]) {
        const k = el("div", "kpi");
        k.append(el("div", "label", l), el("div", `val ${cls}`, v), el("div", "sub", s));
        mk.appendChild(k);
      }
      mCard.appendChild(mk);
      const msBox = el("div", "chart-wrap");
      mCard.appendChild(msBox);
      C.drawTimeSeries(msBox, [
        { label: "Thebes Monthly Mean (ft)", color: C.PALETTE.teal, points: ms.monthly.filter((r) => r.thebes_mean_ft !== null).map((r) => ({ date: r.date, value: r.thebes_mean_ft })) },
        { label: "Thebes Monthly Min (ft)", color: C.PALETTE.crimson, dash: "4,3", points: ms.monthly.filter((r) => r.thebes_min_ft !== null).map((r) => ({ date: r.date, value: r.thebes_min_ft })) },
      ], { yLabel: "Gage Height (ft)" });
      if (stl) mCard.appendChild(el("p", "note", stl.typical_closure_note));
      root.appendChild(mCard);
    }
  }

  function renderBorders(root) {
    const A = STATE.atlas;
    const e4 = A.exp4_borders;

    const head = el("section", "card");
    const hh = el("div", "card-header");
    const hd = el("div");
    hd.append(el("p", "kicker", "US DOT Bureau of Transportation Statistics (2019–2026)"), el("h1", "", "North American Land Borders & Closure Spillback Lab"));
    hh.append(hd, badge("MEASURED"));
    head.appendChild(hh);

    const kpis = el("div", "kpi-grid");
    const mx = e4.borders["US-Mexico Border"];
    const ca = e4.borders["US-Canada Border"];
    for (const [l, v, s, cls] of [
      ["Laredo (US–MX) Share", `${mx.top_ports[0].share_pct.toFixed(1)}%`, `${fmtNum(mx.top_ports[0].avg_trucks_per_day)} trucks/day`, "crimson"],
      ["US–Mexico HHI", fmtNum(mx.concentration.hhi, 0), `Eff. ports: ${mx.concentration.effective_n.toFixed(1)}`, "amber"],
      ["US–Canada HHI", fmtNum(ca.concentration.hhi, 0), `Top-1: ${ca.top_ports[0].port_name} (${ca.top_ports[0].share_pct.toFixed(1)}%)`, "teal"],
      ["Detroit Feb 2022 Δ", e4.detroit_anomalies.feb_2022_pct_vs_peer !== null ? `${e4.detroit_anomalies.feb_2022_pct_vs_peer.toFixed(1)}%` : "—", "vs. peer Feb months (Ambassador Bridge)", ""],
    ]) {
      const k = el("div", "kpi");
      k.append(el("div", "label", l), el("div", `val ${cls}`, v), el("div", "sub", s));
      kpis.appendChild(k);
    }
    head.appendChild(kpis);

    const ctrl = el("div", "controls-row");
    for (const bk of ["US-Mexico Border", "US-Canada Border"]) {
      const b = el("button", `chip ${STATE.borderKey === bk ? "active" : ""}`, bk);
      b.type = "button";
      b.addEventListener("click", () => {
        STATE.borderKey = bk;
        ctrl.querySelectorAll(".chip").forEach((c) => c.classList.toggle("active", c.textContent === bk));
        drawBorder();
      });
      ctrl.appendChild(b);
    }
    head.appendChild(ctrl);

    const two = el("div", "two-col");
    const tsBox = el("div", "chart-wrap");
    const barBox = el("div", "chart-wrap");
    two.append(tsBox, barBox);
    head.appendChild(two);
    root.appendChild(head);

    const drawBorder = () => {
      const b = e4.borders[STATE.borderKey];
      C.drawTimeSeries(tsBox, [
        { label: `${STATE.borderKey} Trucks/mo`, color: C.PALETTE.teal, points: b.monthly_trucks },
      ], {
        yLabel: "Trucks / month",
        yFormat: (v) => `${(v / 1000).toFixed(0)}k`,
        bands: [{ start: "2020-03-01", end: "2020-06-01", label: "COVID", color: "#fee2e2", opacity: 0.6 }],
      });
      C.drawHorizBars(barBox, b.top_ports.slice(0, 8).map((p) => ({
        label: p.port_name,
        value: p.share_pct,
        color: p.share_pct >= 20 ? C.PALETTE.crimson : C.PALETTE.indigo,
        tipLines: [`${fmtNum(p.avg_trucks_per_day)} trucks/day`, `${p.state} · ${p.share_pct.toFixed(1)}% of border`],
      })), { left: 160, valLabel: (d) => `${d.value.toFixed(1)}%`, xFormat: (v) => `${v}%` });
    };
    drawBorder();

    // Interactive Spillback Lab
    const sim = el("section", "card");
    const sh = el("div", "card-header");
    sh.append(el("h2", "", "Interactive Border Closure Fluid-Queue Spillback Lab"), badge("ASSUMED"));
    sim.appendChild(sh);

    const sGrid = el("div", "slider-grid");
    const makeSlider = (lbl, min, max, step, val, unit) => {
      const box = el("div", "slider-item");
      const top = el("div", "slider-top");
      const sp = el("span", "slider-val", `${val} ${unit}`);
      top.append(el("span", "", lbl), sp);
      const inp = document.createElement("input");
      inp.type = "range"; inp.min = min; inp.max = max; inp.step = step; inp.value = val;
      box.append(top, inp);
      sGrid.appendChild(box);
      return { inp, sp, unit };
    };
    const sClose = makeSlider("Full closure duration", 1, 96, 1, 12, "hrs");
    const sLam = makeSlider("Arrival rate (trucks/hr)", 50, 600, 10, 310, "t/h");
    const sMu = makeSlider("Reopening clearance rate", 100, 800, 10, 395, "t/h");
    const sLanes = makeSlider("Approach truck lanes", 1, 6, 1, 3, "lanes");
    sim.appendChild(sGrid);

    const outKpi = el("div", "kpi-grid");
    const curveBox = el("div", "chart-wrap");
    sim.append(outKpi, curveBox);
    root.appendChild(sim);

    const updateSim = () => {
      const h = +sClose.inp.value, lam = +sLam.inp.value, mu = +sMu.inp.value, lanes = +sLanes.inp.value;
      sClose.sp.textContent = `${h} hrs`;
      sLam.sp.textContent = `${lam} t/h`;
      sMu.sp.textContent = `${mu} t/h`;
      sLanes.sp.textContent = `${lanes} lanes`;
      const r = P.borderClosureSpillback({ closure_hours: h, arrival_rate_trucks_per_hr: lam, reopening_service_rate_trucks_per_hr: mu, lanes });
      outKpi.innerHTML = "";
      for (const [l, v, s, cls] of [
        ["Peak Queued Trucks", fmtNum(r.peak_queued_trucks), `Utilization ρ = ${r.utilization_rho.toFixed(2)}`, ""],
        ["Peak Queue Length", `${r.peak_queue_km.toFixed(1)} km`, `Across ${lanes} approach lanes`, r.peak_queue_km > 15 ? "crimson" : "amber"],
        ["Recovery After Reopen", r.stable_after_reopen ? `${r.recovery_hours.toFixed(1)} hrs` : "Unstable (∞)", r.stable_after_reopen ? `Total event: ${r.total_duration_hours.toFixed(1)} hrs` : "μ ≤ λ: queue never clears", r.stable_after_reopen ? "teal" : "crimson"],
        ["Delayed Cargo Value", `$${fmtNum(r.delayed_cargo_value_musd, 1)}M`, "@ $125k avg/truck (ASSUMED)", ""],
      ]) {
        const k = el("div", "kpi");
        k.append(el("div", "label", l), el("div", `val ${cls}`, v), el("div", "sub", s));
        outKpi.appendChild(k);
      }
      const pts = [];
      for (let hh2 = 0; hh2 <= 96; hh2 += 4) {
        pts.push({ x: hh2, y: P.borderClosureSpillback({ closure_hours: hh2, arrival_rate_trucks_per_hr: lam, reopening_service_rate_trucks_per_hr: mu, lanes }).peak_queue_km });
      }
      C.drawLineCurve(curveBox, pts, { xLabel: "Closure Duration (hours)", yLabel: "Peak Queue Length (km)", refX: h, refLabel: `${h} h`, dot: { x: h, y: r.peak_queue_km }, color: C.PALETTE.crimson });
    };
    [sClose, sLam, sMu, sLanes].forEach((x) => x.inp.addEventListener("input", updateSim));
    updateSim();
  }

  function renderSimulator(root) {
    const e2 = STATE.atlas.exp2_red_sea;
    const card = el("section", "card");
    const ch = el("div", "card-header");
    const cd = el("div");
    cd.append(el("p", "kicker", "Deterministic Admiralty Cube Law (P ∝ v³) · Verified Client/Server Parity"), el("h1", "", "Corridor Detour, Fleet Absorption & CO₂ Cascade Lab"));
    ch.append(cd, badge("ESTIMATED"));
    card.appendChild(ch);

    const presets = {
      suez_cape: { label: "Asia–Europe (Suez → Cape of Good Hope)", base: 10050, detour: 3450, rt: 65, voyages: Math.round(e2.measured_diverted_container_voyages_per_yr), feu: 6500 },
      panama_horn: { label: "US East–East Asia (Panama → Cape Horn)", base: 11400, detour: 4500, rt: 72, voyages: 1800, feu: 5500 },
      panama_suez: { label: "US East–SE Asia (Panama → Suez)", base: 10200, detour: 2100, rt: 68, voyages: 1200, feu: 6000 },
      malacca_lombok: { label: "East Asia–Europe (Malacca → Lombok)", base: 9800, detour: 1200, rt: 65, voyages: 3500, feu: 7500 },
    };

    const pRow = el("div", "controls-row");
    const pSel = el("select");
    for (const [k, v] of Object.entries(presets)) {
      const opt = el("option", "", v.label);
      opt.value = k;
      pSel.appendChild(opt);
    }
    pRow.append(el("strong", "", "Corridor Preset: "), pSel, badge("ASSUMED"));
    card.appendChild(pRow);

    const sGrid = el("div", "slider-grid");
    const mk = (lbl, min, max, step, val, unit, tier) => {
      const box = el("div", "slider-item");
      const top = el("div", "slider-top");
      const left = el("span", "", lbl + " ");
      left.appendChild(badge(tier));
      const sp = el("span", "slider-val", `${val} ${unit}`);
      top.append(left, sp);
      const inp = document.createElement("input");
      inp.type = "range"; inp.min = min; inp.max = max; inp.step = step; inp.value = val;
      box.append(top, inp);
      sGrid.appendChild(box);
      return { inp, sp, unit };
    };
    const sSpeed = mk("Cruising speed", 12, 24, 0.5, 18, "kn", "ASSUMED");
    const sShare = mk("Share diverted", 0, 100, 5, 100, "%", "MEASURED");
    const sFuel = mk("VLSFO bunker price", 350, 1100, 25, 600, "$/t", "ASSUMED");
    const sDetour = mk("Detour distance", 0, 6000, 100, 3450, "nm", "ESTIMATED");
    card.appendChild(sGrid);

    const kpis = el("div", "kpi-grid");
    const charts = el("div", "two-col");
    const c1 = el("div", "chart-wrap");
    const c2 = el("div", "chart-wrap");
    charts.append(c1, c2);
    card.append(kpis, charts);
    card.appendChild(el("p", "note", "Voyage fuel scales as d · v²; trying to recover the lost schedule by speeding up multiplies fuel by (1 + Δd/d)³. Factor: 3.114 t CO₂ per tonne VLSFO."));
    root.appendChild(card);

    const update = () => {
      const pre = presets[pSel.value];
      const spd = +sSpeed.inp.value;
      const share = +sShare.inp.value / 100.0;
      const price = +sFuel.inp.value;
      const det = +sDetour.inp.value;
      sSpeed.sp.textContent = `${spd.toFixed(1)} kn`;
      sShare.sp.textContent = `${Math.round(share * 100)}%`;
      sFuel.sp.textContent = `$${price}/t`;
      sDetour.sp.textContent = `+${fmtNum(det)} nm`;

      const r = P.admiraltyDetourMetrics({
        base_distance_nm: pre.base, detour_distance_nm: det, speed_knots: spd,
        base_roundtrip_days: pre.rt, annual_voyages: pre.voyages,
        disruption_share: share, fuel_price_usd_per_t: price, feu_per_voyage: pre.feu,
      });
      kpis.innerHTML = "";
      for (const [l, v, s, cls] of [
        ["Extra Roundtrip Days", `+${r.extra_days_roundtrip.toFixed(1)} d`, `+${r.extra_days_one_way.toFixed(1)} d one-way`, "amber"],
        ["Fleet Capacity Absorbed", `${r.fleet_absorption_pct.toFixed(1)}%`, `Hold schedule speed: ${r.schedule_hold_speed_kn.toFixed(1)} kn (${r.schedule_hold_fuel_multiplier.toFixed(2)}× fuel)`, "crimson"],
        ["Annual Extra CO₂", `${r.annual_extra_co2_mt.toFixed(2)} Mt`, `${fmtNum(r.extra_co2_one_way_t, 0)} t / one-way voyage`, ""],
        ["Fuel Cost Δ / FEU", `+$${r.extra_fuel_cost_per_feu_usd.toFixed(0)}`, `+$${fmtNum(r.extra_fuel_cost_per_voyage_usd, 0)} / voyage`, "teal"],
      ]) {
        const k = el("div", "kpi");
        k.append(el("div", "label", l), el("div", `val ${cls}`, v), el("div", "sub", s));
        kpis.appendChild(k);
      }
      const spPts1 = [], spPts2 = [];
      for (let v = 12; v <= 24; v += 0.5) {
        const x = P.admiraltyDetourMetrics({
          base_distance_nm: pre.base, detour_distance_nm: det, speed_knots: v,
          base_roundtrip_days: pre.rt, annual_voyages: pre.voyages,
          disruption_share: share, fuel_price_usd_per_t: price, feu_per_voyage: pre.feu,
        });
        spPts1.push({ x: v, y: x.annual_extra_co2_mt });
        spPts2.push({ x: v, y: x.fleet_absorption_pct });
      }
      C.drawLineCurve(c1, spPts1, { xLabel: "Cruising Speed (knots)", yLabel: "Annual Extra CO₂ (Mt/yr)", refX: spd, refLabel: `${spd} kn`, dot: { x: spd, y: r.annual_extra_co2_mt }, color: C.PALETTE.crimson });
      C.drawLineCurve(c2, spPts2, { xLabel: "Cruising Speed (knots)", yLabel: "Loop Fleet Absorbed (%)", refX: spd, refLabel: `${spd} kn`, dot: { x: spd, y: r.fleet_absorption_pct }, color: C.PALETTE.teal });
    };
    pSel.addEventListener("change", () => {
      sDetour.inp.value = String(presets[pSel.value].detour);
      update();
    });
    [sSpeed, sShare, sFuel, sDetour].forEach((x) => x.inp.addEventListener("input", update));
    update();
  }

  function renderPaper(root) {
    const A = STATE.atlas;
    const top = el("section", "card");
    top.append(
      el("p", "kicker", "Reproducible Monograph · Compiled via Tectonic LaTeX"),
      el("h1", "", "Empirical Audit of Global Physical Supply-Chain Chokepoints"),
      el("p", "lead", "Five reproducible experiments (seed 20261223), four publication-grade figures, full Data-Scarcity Ledger, and SHA-256 provenance lockfile. Research and methodological observatory only.")
    );
    const dl = el("div", "controls-row");
    const aPdf = el("a", "btn", "Open Monograph PDF");
    aPdf.href = "paper/chokepoint_atlas_study.pdf";
    aPdf.target = "_blank";
    const aJson = el("a", "btn secondary", "Download study_results.json");
    aJson.href = "paper/study_results.json";
    aJson.download = "study_results.json";
    dl.append(aPdf, aJson);
    top.appendChild(dl);
    root.appendChild(top);

    // Figures
    const fg = el("section", "card");
    fg.append(el("h2", "", "Publication Figures"));
    const grid = el("div", "fig-grid");
    for (const [fn, cap] of [
      ["fig1_global_chokepoint_concentration.png", "Fig. 1 — Top 14 maritime chokepoints by vessel mix & country Top-1 port import share."],
      ["fig2_red_sea_cape_rerouting.png", "Fig. 2 — Red Sea collapse vs. Cape of Good Hope surge & Admiralty cube-law tradeoff."],
      ["fig3_climate_panama_and_controls.png", "Fig. 3 — Panama Gatun rainfall anomaly vs. daily transits & open-ocean negative controls."],
      ["fig4_land_borders_and_fragility_matrix.png", "Fig. 4 — North American border spillback & 28-chokepoint fragility matrix."],
      ["fig5_macro_passthrough_and_mississippi.png", "Fig. 5 — US Deep Sea Freight PPI vs. Cape diversion share & USGS Mississippi Thebes stage (2019–2026)."],
    ]) {
      const fc = el("div", "fig-card");
      const img = document.createElement("img");
      img.src = `paper/${fn}`;
      img.alt = cap;
      img.loading = "lazy";
      fc.append(img, el("p", "note", cap));
      grid.appendChild(fc);
    }
    fg.appendChild(grid);
    root.appendChild(fg);

    // Inline PDF viewer
    const pdfCard = el("section", "card");
    pdfCard.append(el("h2", "", "Inline PDF Viewer"));
    const iframe = document.createElement("iframe");
    iframe.className = "pdf-frame";
    iframe.src = "paper/chokepoint_atlas_study.pdf";
    iframe.title = "ChokepointAtlas Monograph PDF";
    pdfCard.appendChild(iframe);
    root.appendChild(pdfCard);

    // Data-Scarcity Ledger
    if (STATE.scarcity && STATE.scarcity.modes) {
      const scCard = el("section", "card");
      scCard.append(el("h2", "", "8-Dimension Data-Scarcity Ledger (Epistemic Transparency)"));
      const tw = el("div", "table-wrap");
      const tbl = el("table");
      const dims = STATE.scarcity.dimensions || [];
      const hRow = document.createElement("tr");
      hRow.appendChild(el("th", "", "Mode"));
      for (const d of dims) hRow.appendChild(el("th", "", d.replace(/_/g, " ")));
      const th = el("thead"); th.appendChild(hRow); tbl.appendChild(th);
      const tb = el("tbody");
      for (const m of Object.values(STATE.scarcity.modes)) {
        const tr = el("tr");
        tr.appendChild(el("td", "", m.label));
        for (const d of dims) {
          const td = el("td");
          const cell = m.scores[d] || {};
          td.append(badge(cell.tag || "MISSING"), el("div", "note", cell.status || ""));
          tr.appendChild(td);
        }
        tb.appendChild(tr);
      }
      tbl.appendChild(tb); tw.appendChild(tbl); scCard.appendChild(tw);
      root.appendChild(scCard);
    }

    // SHA-256 Provenance table
    const pCard = el("section", "card");
    pCard.append(el("h2", "", "SHA-256 Input Provenance (SOURCES.lock.yaml)"));
    const ptw = el("div", "table-wrap");
    const pt = el("table");
    pt.innerHTML = "<thead><tr><th>Source ID</th><th>Truth</th><th class='num'>Rows</th><th>Date Span</th><th>License</th><th>SHA-256</th></tr></thead>";
    const ptb = el("tbody");
    for (const s of A.provenance) {
      const tr = el("tr");
      const ttd = el("td"); ttd.appendChild(badge(s.truth_tag));
      const shaTd = el("td", "num");
      shaTd.style.fontFamily = "var(--font-mono)";
      shaTd.style.fontSize = "11px";
      shaTd.textContent = s.sha256_short;
      tr.append(
        el("td", "", s.id),
        ttd,
        el("td", "num", s.rows ? fmtNum(s.rows) : "—"),
        el("td", "", s.date_min && s.date_max ? `${s.date_min} → ${s.date_max}` : "Snapshot"),
        el("td", "", s.license),
        shaTd
      );
      ptb.appendChild(tr);
    }
    pt.appendChild(ptb); ptw.appendChild(pt); pCard.appendChild(ptw);
    root.appendChild(pCard);
  }

  function renderTab(tab) {
    const app = document.getElementById("app");
    if (!app || !STATE.atlas) return;
    app.innerHTML = "";
    if (tab === "overview") renderOverview(app);
    else if (tab === "corridors") renderCorridors(app);
    else if (tab === "ports") renderPorts(app);
    else if (tab === "climate") renderClimate(app);
    else if (tab === "borders") renderBorders(app);
    else if (tab === "simulator") renderSimulator(app);
    else if (tab === "bibliography") B.renderBibliography(app, STATE.bib);
    else if (tab === "paper") renderPaper(app);
    else renderOverview(app);
  }

  async function boot() {
    try {
      const [atlas, worldLand, bib, scarcity] = await Promise.all([
        fetch("data/atlas_data.json").then((r) => r.json()),
        fetch("data/world_land.json").then((r) => r.json()),
        fetch("data/bibliography.json").then((r) => r.json()),
        fetch("data/scarcity_ledger.json").then((r) => (r.ok ? r.json() : null)).catch(() => null),
      ]);
      STATE.atlas = atlas;
      STATE.worldLand = worldLand;
      STATE.bib = bib;
      STATE.scarcity = scarcity;

      const onHash = () => {
        const raw = (window.location.hash || "#overview").replace(/^#/, "");
        const valid = ["overview", "corridors", "ports", "climate", "borders", "simulator", "bibliography", "paper"];
        setActiveTab(valid.includes(raw) ? raw : "overview");
      };
      window.addEventListener("hashchange", onHash);
      onHash();
    } catch (err) {
      const app = document.getElementById("app");
      if (app) {
        app.innerHTML = "";
        const c = el("section", "card");
        c.append(el("h1", "", "Failed to load ChokepointAtlas data"), el("p", "lead", String(err)));
        app.appendChild(c);
      }
    }
  }

  document.addEventListener("DOMContentLoaded", boot);
})();
