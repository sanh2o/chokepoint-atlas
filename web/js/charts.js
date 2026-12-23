/* ChokepointAtlas — Reusable D3 v7 Mineral Editorial Chart Library (CSP-strict) */
(function (root) {
  "use strict";

  const PALETTE = {
    ink: "#0f172a",
    muted: "#475569",
    faint: "#64748b",
    grid: "#e2ddd1",
    teal: "#0f766e",
    amber: "#b45309",
    crimson: "#be123c",
    indigo: "#3730a3",
    slate: "#334155",
    land: "#ded9cd",
    ocean: "#e8eef0",
  };

  const tooltip = () => document.getElementById("tooltip");

  function showTip(evt, title, lines) {
    const tt = tooltip();
    if (!tt) return;
    tt.innerHTML = "";
    const t = document.createElement("div");
    t.className = "tt-title";
    t.textContent = title;
    tt.appendChild(t);
    for (const ln of lines) {
      const d = document.createElement("div");
      d.className = "tt-mono";
      d.textContent = ln;
      tt.appendChild(d);
    }
    tt.hidden = false;
    const x = Math.min(window.innerWidth - 315, Math.max(8, evt.clientX + 14));
    const y = Math.min(window.innerHeight - 130, Math.max(8, evt.clientY + 14));
    tt.style.left = `${x}px`;
    tt.style.top = `${y}px`;
  }

  function hideTip() {
    const tt = tooltip();
    if (tt) tt.hidden = true;
  }

  function colorForRegime(regime) {
    if (regime === "critical_shock" || regime === "single_point_failure") return PALETTE.crimson;
    if (regime === "detour_beneficiary" || regime === "reroutable_surge") return PALETTE.amber;
    if (regime === "climate_sensitive") return PALETTE.indigo;
    return PALETTE.teal;
  }

  function drawWorldMap(container, worldLand, markers, onSelect) {
    container.innerHTML = "";
    const w = 960, h = 470;
    const svg = d3.select(container).append("svg")
      .attr("viewBox", `0 0 ${w} ${h}`)
      .attr("role", "img")
      .attr("aria-label", "Global chokepoints map");

    svg.append("rect").attr("width", w).attr("height", h).attr("fill", PALETTE.ocean);

    const proj = d3.geoNaturalEarth1().fitExtent([[12, 16], [w - 12, h - 16]], { type: "Sphere" });
    const path = d3.geoPath(proj);

    svg.append("path")
      .datum(d3.geoGraticule10())
      .attr("d", path)
      .attr("fill", "none")
      .attr("stroke", "#d4dde0")
      .attr("stroke-width", 0.6);

    if (worldLand && worldLand.features) {
      svg.selectAll("path.land")
        .data(worldLand.features)
        .join("path")
        .attr("class", "land")
        .attr("d", path)
        .attr("fill", PALETTE.land)
        .attr("stroke", "#c2bcb0")
        .attr("stroke-width", 0.45);
    }

    const maxCap = d3.max(markers, (d) => d.size_metric || 1) || 1;
    const rScale = d3.scaleSqrt().domain([0, maxCap]).range([4.2, 16.5]);

    const g = svg.append("g");
    g.selectAll("circle.node")
      .data(markers.filter((m) => Number.isFinite(m.lat) && Number.isFinite(m.lon)))
      .join("circle")
      .attr("class", "node")
      .attr("cx", (d) => (proj([d.lon, d.lat]) || [0, 0])[0])
      .attr("cy", (d) => (proj([d.lon, d.lat]) || [0, 0])[1])
      .attr("r", (d) => rScale(d.size_metric || 0))
      .attr("fill", (d) => colorForRegime(d.regime))
      .attr("fill-opacity", 0.78)
      .attr("stroke", "#fffdf8")
      .attr("stroke-width", 1.2)
      .style("cursor", "pointer")
      .on("mouseenter", function (evt, d) {
        d3.select(this).attr("stroke", PALETTE.ink).attr("stroke-width", 2.0);
        showTip(evt, d.name, d.tipLines || []);
      })
      .on("mousemove", function (evt, d) {
        showTip(evt, d.name, d.tipLines || []);
      })
      .on("mouseleave", function () {
        d3.select(this).attr("stroke", "#fffdf8").attr("stroke-width", 1.2);
        hideTip();
      })
      .on("click", (_, d) => { if (onSelect) onSelect(d); });

    // Key landmark labels (sparse so zero overlap)
    const labelIds = new Set([
      "chokepoint1", "chokepoint2", "chokepoint4", "chokepoint5",
      "chokepoint6", "chokepoint7", "chokepoint9", "chokepoint11",
      "chokepoint21", "chokepoint26", "border_3801", "border_2304", "inland_rhine_kaub",
    ]);
    const offsets = {
      chokepoint1: [9, -9],
      chokepoint2: [-8, 13],
      chokepoint4: [10, 11],
      chokepoint5: [-12, 16],
      chokepoint6: [10, -8],
      chokepoint7: [10, 5],
      chokepoint9: [-24, -12],
      chokepoint11: [12, 4],
      chokepoint21: [8, 4],
      chokepoint26: [8, 4],
      border_3801: [8, -8],
      border_2304: [-10, 14],
      inland_rhine_kaub: [8, 6],
    };
    g.selectAll("text.lbl")
      .data(markers.filter((m) => labelIds.has(m.id)))
      .join("text")
      .attr("class", "lbl")
      .attr("x", (d) => (proj([d.lon, d.lat]) || [0, 0])[0] + (offsets[d.id] ? offsets[d.id][0] : 8))
      .attr("y", (d) => (proj([d.lon, d.lat]) || [0, 0])[1] + (offsets[d.id] ? offsets[d.id][1] : 4))
      .attr("font-family", "Inter, sans-serif")
      .attr("font-size", 9.5)
      .attr("font-weight", 600)
      .attr("fill", PALETTE.ink)
      .attr("paint-order", "stroke")
      .attr("stroke", "#f6f4ee")
      .attr("stroke-width", 2.8)
      .style("pointer-events", "none")
      .text((d) => d.shortName || d.name);
  }

  function drawTimeSeries(container, seriesList, opts) {
    container.innerHTML = "";
    const o = opts || {};
    const w = 860, h = o.height || 310;
    const m = { top: 20, right: 20, bottom: 38, left: 60 };
    const iw = w - m.left - m.right, ih = h - m.top - m.bottom;

    const svg = d3.select(container).append("svg")
      .attr("viewBox", `0 0 ${w} ${h}`);
    const g = svg.append("g").attr("transform", `translate(${m.left},${m.top})`);

    const allPts = seriesList.flatMap((s) => s.points || []);
    if (!allPts.length) return;
    const parseD = d3.timeParse("%Y-%m-%d");
    const parsedSeries = seriesList.map((s) => ({
      ...s,
      data: (s.points || []).map((p) => ({ d: parseD(p.date), raw: p.date, v: +p.value })).filter((p) => p.d && Number.isFinite(p.v)),
    }));
    const allDates = parsedSeries.flatMap((s) => s.data.map((p) => p.d));
    const allVals = parsedSeries.flatMap((s) => s.data.map((p) => p.v));

    const x = d3.scaleTime().domain(d3.extent(allDates)).range([0, iw]);
    const yMin = o.zeroBase !== false ? Math.min(0, d3.min(allVals) || 0) : (d3.min(allVals) || 0);
    const yMax = (d3.max(allVals) || 1) * 1.12;
    const y = d3.scaleLinear().domain([yMin, yMax]).nice().range([ih, 0]);

    // Optional shaded crisis bands
    for (const band of (o.bands || [])) {
      const x1 = x(parseD(band.start)), x2 = x(parseD(band.end));
      if (Number.isFinite(x1) && Number.isFinite(x2) && x2 > x1) {
        g.append("rect")
          .attr("x", x1).attr("y", 0).attr("width", x2 - x1).attr("height", ih)
          .attr("fill", band.color || "#fee2e2").attr("opacity", band.opacity || 0.45);
        g.append("text")
          .attr("x", x1 + 4).attr("y", 11)
          .attr("font-family", "JetBrains Mono, monospace").attr("font-size", 8.5)
          .attr("fill", band.labelColor || "#9f1239").text(band.label || "");
      }
    }

    // Grid
    g.append("g")
      .call(d3.axisLeft(y).ticks(5).tickSize(-iw).tickFormat(""))
      .call((gg) => gg.select(".domain").remove())
      .call((gg) => gg.selectAll("line").attr("stroke", PALETTE.grid).attr("stroke-dasharray", "2,2"));

    g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(7))
      .call((gg) => gg.select(".domain").attr("stroke", PALETTE.faint));
    g.append("g").call(d3.axisLeft(y).ticks(5).tickFormat(o.yFormat || d3.format(",.1f")))
      .call((gg) => gg.select(".domain").remove());

    if (o.yLabel) {
      g.append("text")
        .attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -45)
        .attr("text-anchor", "middle").attr("font-size", 11).attr("fill", PALETTE.muted)
        .text(o.yLabel);
    }

    const line = d3.line().x((p) => x(p.d)).y((p) => y(p.v)).curve(d3.curveMonotoneX);
    for (const s of parsedSeries) {
      g.append("path")
        .datum(s.data)
        .attr("fill", "none")
        .attr("stroke", s.color || PALETTE.teal)
        .attr("stroke-width", s.width || 2.1)
        .attr("stroke-dasharray", s.dash || null)
        .attr("d", line);
    }

    // Interactive hover vertical cursor
    const bisect = d3.bisector((d) => d.d).left;
    const focusLine = g.append("line").attr("y1", 0).attr("y2", ih).attr("stroke", PALETTE.ink).attr("stroke-dasharray", "3,3").attr("opacity", 0);
    g.append("rect").attr("width", iw).attr("height", ih).attr("fill", "transparent")
      .on("mousemove", (evt) => {
        const [mx] = d3.pointer(evt);
        const dtVal = x.invert(mx);
        const first = parsedSeries[0].data;
        const i = Math.min(first.length - 1, Math.max(0, bisect(first, dtVal)));
        const pt = first[i];
        if (!pt) return;
        focusLine.attr("x1", x(pt.d)).attr("x2", x(pt.d)).attr("opacity", 0.55);
        const lines = parsedSeries.map((s) => {
          const j = Math.min(s.data.length - 1, Math.max(0, bisect(s.data, dtVal)));
          const sp = s.data[j];
          return sp ? `${s.label}: ${o.yFormat ? o.yFormat(sp.v) : sp.v.toFixed(1)}` : "";
        }).filter(Boolean);
        showTip(evt, pt.raw, lines);
      })
      .on("mouseleave", () => {
        focusLine.attr("opacity", 0);
        hideTip();
      });
  }

  function drawHorizBars(container, items, opts) {
    container.innerHTML = "";
    const o = opts || {};
    const rowH = o.rowH || 24;
    const h = Math.max(180, items.length * rowH + 54);
    const w = 780;
    const m = { top: 14, right: 64, bottom: 30, left: o.left || 195 };
    const iw = w - m.left - m.right, ih = h - m.top - m.bottom;

    const svg = d3.select(container).append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    const g = svg.append("g").attr("transform", `translate(${m.left},${m.top})`);

    const maxV = d3.max(items, (d) => Math.abs(d.value)) || 1;
    const x = d3.scaleLinear().domain([o.minVal !== undefined ? o.minVal : 0, maxV * 1.12]).nice().range([0, iw]);
    const y = d3.scaleBand().domain(items.map((d) => d.label)).range([0, ih]).padding(0.24);

    g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(5).tickFormat(o.xFormat || d3.format(",.0f")))
      .call((gg) => gg.select(".domain").attr("stroke", PALETTE.faint));
    g.append("g").call(d3.axisLeft(y).tickSize(0))
      .call((gg) => gg.select(".domain").remove())
      .selectAll("text").attr("font-size", 11).attr("fill", PALETTE.ink);

    g.selectAll("rect.bar")
      .data(items)
      .join("rect")
      .attr("class", "bar")
      .attr("x", (d) => (d.value >= 0 ? x(0) : x(d.value)))
      .attr("y", (d) => y(d.label))
      .attr("width", (d) => Math.max(1, Math.abs(x(d.value) - x(0))))
      .attr("height", y.bandwidth())
      .attr("rx", 2.5)
      .attr("fill", (d) => d.color || PALETTE.teal)
      .on("mouseenter", (evt, d) => showTip(evt, d.label, d.tipLines || [o.xFormat ? o.xFormat(d.value) : String(d.value)]))
      .on("mousemove", (evt, d) => showTip(evt, d.label, d.tipLines || [o.xFormat ? o.xFormat(d.value) : String(d.value)]))
      .on("mouseleave", hideTip);

    g.selectAll("text.val")
      .data(items)
      .join("text")
      .attr("class", "val")
      .attr("x", (d) => x(Math.max(0, d.value)) + 5)
      .attr("y", (d) => y(d.label) + y.bandwidth() / 2 + 3.5)
      .attr("font-family", "JetBrains Mono, monospace")
      .attr("font-size", 10)
      .attr("fill", PALETTE.muted)
      .text((d) => (o.valLabel ? o.valLabel(d) : String(d.value)));
  }

  function drawLineCurve(container, points, opts) {
    container.innerHTML = "";
    const o = opts || {};
    const w = 680, h = o.height || 260;
    const m = { top: 20, right: 20, bottom: 40, left: 56 };
    const iw = w - m.left - m.right, ih = h - m.top - m.bottom;

    const svg = d3.select(container).append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    const g = svg.append("g").attr("transform", `translate(${m.left},${m.top})`);

    const x = d3.scaleLinear().domain(o.xDomain || d3.extent(points, (p) => p.x)).range([0, iw]);
    const y = d3.scaleLinear().domain(o.yDomain || [0, (d3.max(points, (p) => p.y) || 1) * 1.12]).nice().range([ih, 0]);

    g.append("g").call(d3.axisLeft(y).ticks(5).tickSize(-iw).tickFormat(""))
      .call((gg) => gg.select(".domain").remove())
      .call((gg) => gg.selectAll("line").attr("stroke", PALETTE.grid).attr("stroke-dasharray", "2,2"));

    g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(6))
      .call((gg) => gg.select(".domain").attr("stroke", PALETTE.faint));
    g.append("g").call(d3.axisLeft(y).ticks(5))
      .call((gg) => gg.select(".domain").remove());

    if (o.xLabel) {
      g.append("text").attr("x", iw / 2).attr("y", ih + 33).attr("text-anchor", "middle").attr("font-size", 11).attr("fill", PALETTE.muted).text(o.xLabel);
    }
    if (o.yLabel) {
      g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -42).attr("text-anchor", "middle").attr("font-size", 11).attr("fill", PALETTE.muted).text(o.yLabel);
    }

    const line = d3.line().x((p) => x(p.x)).y((p) => y(p.y)).curve(d3.curveMonotoneX);
    g.append("path").datum(points).attr("fill", "none").attr("stroke", o.color || PALETTE.teal).attr("stroke-width", 2.4).attr("d", line);

    if (o.refX !== undefined && Number.isFinite(o.refX)) {
      g.append("line").attr("x1", x(o.refX)).attr("x2", x(o.refX)).attr("y1", 0).attr("y2", ih)
        .attr("stroke", PALETTE.crimson).attr("stroke-width", 1.8).attr("stroke-dasharray", "4,3");
      if (o.refLabel) {
        g.append("text").attr("x", Math.min(iw - 8, x(o.refX) + 5)).attr("y", 14)
          .attr("font-family", "JetBrains Mono, monospace").attr("font-size", 9.5).attr("fill", PALETTE.crimson)
          .attr("text-anchor", x(o.refX) > iw * 0.72 ? "end" : "start")
          .text(o.refLabel);
      }
    }
    if (o.dot) {
      g.append("circle").attr("cx", x(o.dot.x)).attr("cy", y(o.dot.y)).attr("r", 5.5)
        .attr("fill", PALETTE.crimson).attr("stroke", "#fff").attr("stroke-width", 1.6);
    }
  }

  function drawScatter(container, items, opts) {
    container.innerHTML = "";
    const o = opts || {};
    const w = 780, h = o.height || 360;
    const m = { top: 24, right: 24, bottom: 44, left: 60 };
    const iw = w - m.left - m.right, ih = h - m.top - m.bottom;

    const svg = d3.select(container).append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    const g = svg.append("g").attr("transform", `translate(${m.left},${m.top})`);

    const x = d3.scaleLinear().domain(o.xDomain || [0, 100]).nice().range([0, iw]);
    const y = d3.scaleLinear().domain(o.yDomain || [0, 100]).nice().range([ih, 0]);
    const maxS = d3.max(items, (d) => d.size || 1) || 1;
    const r = d3.scaleSqrt().domain([0, maxS]).range([4, 17]);

    g.append("g").call(d3.axisLeft(y).ticks(5).tickSize(-iw).tickFormat(""))
      .call((gg) => gg.select(".domain").remove())
      .call((gg) => gg.selectAll("line").attr("stroke", PALETTE.grid).attr("stroke-dasharray", "2,2"));

    g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(6))
      .call((gg) => gg.select(".domain").attr("stroke", PALETTE.faint));
    g.append("g").call(d3.axisLeft(y).ticks(5)).call((gg) => gg.select(".domain").remove());

    g.append("text").attr("x", iw / 2).attr("y", ih + 36).attr("text-anchor", "middle").attr("font-size", 11).attr("fill", PALETTE.muted).text(o.xLabel || "");
    g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -44).attr("text-anchor", "middle").attr("font-size", 11).attr("fill", PALETTE.muted).text(o.yLabel || "");

    g.selectAll("circle.pt")
      .data(items)
      .join("circle")
      .attr("class", "pt")
      .attr("cx", (d) => x(d.x))
      .attr("cy", (d) => y(d.y))
      .attr("r", (d) => r(d.size || 1))
      .attr("fill", (d) => d.color || PALETTE.teal)
      .attr("fill-opacity", 0.78)
      .attr("stroke", "#fff")
      .attr("stroke-width", 1.2)
      .on("mouseenter", (evt, d) => showTip(evt, d.label, d.tipLines || []))
      .on("mousemove", (evt, d) => showTip(evt, d.label, d.tipLines || []))
      .on("mouseleave", hideTip);

    g.selectAll("text.plbl")
      .data(items.filter((d) => d.showLabel))
      .join("text")
      .attr("class", "plbl")
      .attr("x", (d) => x(d.x) + (d.dx !== undefined ? d.dx : r(d.size || 1) + 4))
      .attr("y", (d) => y(d.y) + (d.dy !== undefined ? d.dy : 3))
      .attr("font-family", "Inter, sans-serif")
      .attr("font-size", 9.5)
      .attr("font-weight", 600)
      .attr("fill", PALETTE.ink)
      .attr("paint-order", "stroke")
      .attr("stroke", "#fffdf8")
      .attr("stroke-width", 2.6)
      .text((d) => d.shortLabel || d.label);
  }

  root.ChokepointCharts = {
    PALETTE,
    colorForRegime,
    drawWorldMap,
    drawTimeSeries,
    drawHorizBars,
    drawLineCurve,
    drawScatter,
  };
})(window);
