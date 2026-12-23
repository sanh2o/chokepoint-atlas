#!/usr/bin/env python3
"""
ChokepointAtlas — Generate 4 Publication-Grade Vector PDF + 300 dpi PNG Figures
Mineral Editorial palette (#0f172a ink, #0f766e teal, #b45309 amber, #be123c crimson, #3730a3 indigo).
Reads strictly from main/paper/results/study_results.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS_JSON = ROOT / "paper" / "results" / "study_results.json"
FIG_DIR = ROOT / "paper" / "figures"
WEB_PAPER = ROOT / "web" / "paper"

INK = "#0f172a"
MUTED = "#475569"
GRID = "#e2ddd1"
TEAL = "#0f766e"
AMBER = "#b45309"
CRIMSON = "#be123c"
INDIGO = "#3730a3"
SLATE = "#64748b"

plt.rcParams.update({
    "font.family": "DejaVu Serif",
    "font.size": 8.5,
    "axes.edgecolor": "#cbd5e1",
    "axes.linewidth": 0.7,
    "axes.titlesize": 9.8,
    "axes.titleweight": "bold",
    "axes.labelcolor": INK,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "figure.facecolor": "white",
    "axes.facecolor": "#fcfbf8",
    "grid.color": GRID,
    "grid.linewidth": 0.6,
})


def save_both(fig: plt.Figure, stem: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    WEB_PAPER.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{stem}.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / f"{stem}.png", dpi=300, bbox_inches="tight")
    fig.savefig(WEB_PAPER / f"{stem}.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"[fig] saved {stem}.pdf/.png + web png")


def fig1_concentration(res: dict) -> None:
    e1 = res["exp1_concentration"]
    top14 = e1["chokepoints_ranked"][:14][::-1]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.4), gridspec_kw={"width_ratios": [1.25, 1.0]})

    names = [d["name"].replace(" Strait", "").replace(" Canal", "") for d in top14]
    y = np.arange(len(top14))
    caps = np.array([d["ann_capacity_mt"] for d in top14])
    cont = caps * np.array([d["vessel_mix_pct"]["container"] / 100.0 for d in top14])
    tank = caps * np.array([d["vessel_mix_pct"]["tanker"] / 100.0 for d in top14])
    bulk = caps * np.array([d["vessel_mix_pct"]["dry_bulk"] / 100.0 for d in top14])
    other = np.maximum(0, caps - cont - tank - bulk)

    ax1.barh(y, cont, color=TEAL, label="Container")
    ax1.barh(y, tank, left=cont, color=CRIMSON, label="Tanker")
    ax1.barh(y, bulk, left=cont + tank, color=AMBER, label="Dry Bulk")
    ax1.barh(y, other, left=cont + tank + bulk, color=SLATE, label="RoRo / Gen. Cargo")
    ax1.set_yticks(y)
    ax1.set_yticklabels(names, fontsize=7.8)
    ax1.set_xlabel("Annualized AIS Cargo Capacity (Mt/yr)")
    ax1.set_title("A. Top 14 Maritime Chokepoints by Vessel Mix")
    ax1.grid(axis="x", linestyle="--", alpha=0.8)
    ax1.set_axisbelow(True)
    ax1.legend(loc="lower right", fontsize=7.0, frameon=True, facecolor="white", edgecolor="#ddd")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: Country Top-1 Port Import Share histogram (multi-port >=3 highlighted)
    multi = [c["top1_import_share_pct"] for c in e1["countries_concentration"] if c["n_ports"] >= 3]
    all_c = [c["top1_import_share_pct"] for c in e1["countries_concentration"]]
    bins = np.linspace(0, 100, 11)
    ax2.hist(all_c, bins=bins, color="#cbd5e1", edgecolor="white", label=f"All economies (n={len(all_c)})")
    ax2.hist(multi, bins=bins, color=INDIGO, alpha=0.82, edgecolor="white", label=f"≥3 ports (n={len(multi)})")
    ax2.axvline(50, color=AMBER, linestyle="--", linewidth=1.2)
    ax2.text(51.5, ax2.get_ylim()[1] * 0.88, f"≥50% Top-1:\n{e1['multi_port_ge50_pct']}/{e1['multi_port_countries_n']}\nmulti-port", fontsize=7.0, color=AMBER, va="top")
    ax2.set_xlabel("Top-1 Port Share of National Maritime Imports (%)")
    ax2.set_ylabel("Number of Economies")
    ax2.set_title(f"B. Single-Port Import Concentration ({e1['n_global_ports']:,} Ports)")
    ax2.grid(axis="y", linestyle="--", alpha=0.8)
    ax2.set_axisbelow(True)
    ax2.legend(loc="upper left", fontsize=7.0, frameon=True, facecolor="white", edgecolor="#ddd")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout(w_pad=2.2)
    save_both(fig, "fig1_global_chokepoint_concentration")


def fig2_red_sea(res: dict) -> None:
    e2 = res["exp2_red_sea"]
    ms = e2["monthly_series"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2), gridspec_kw={"width_ratios": [1.3, 1.0]})

    for key, label, col, ls in [
        ("suez", "Suez Canal", CRIMSON, "-"),
        ("bab_el_mandeb", "Bab el-Mandeb", INDIGO, "--"),
        ("cape_good_hope", "Cape of Good Hope", AMBER, "-"),
    ]:
        df = pd.DataFrame(ms[key])
        ax1.plot(pd.to_datetime(df["date"]), df["n_total"], label=label, color=col, linestyle=ls, linewidth=1.7)

    ax1.axvspan(pd.Timestamp("2023-11-15"), pd.Timestamp(ms["suez"][-1]["date"]), color="#fee2e2", alpha=0.45, label="Red Sea crisis")
    ax1.axvline(pd.Timestamp("2021-03-23"), color=SLATE, linestyle=":", linewidth=1.0)
    ax1.text(pd.Timestamp("2021-03-23"), ax1.get_ylim()[1] * 0.96, " Ever Given", fontsize=6.8, color=SLATE, va="top")
    ax1.set_ylabel("Mean Daily Vessel Transits")
    ax1.set_title("A. Red Sea Collapse vs. Cape of Good Hope Surge")
    ax1.xaxis.set_major_locator(mdates.YearLocator())
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax1.grid(True, linestyle="--", alpha=0.7)
    ax1.legend(loc="upper left", fontsize=6.9, frameon=True, facecolor="white", edgecolor="#ddd", ncol=2)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: Cube-law speed sweep (extra CO2 & fleet capacity absorbed)
    sw = pd.DataFrame(e2["cube_law_speed_sweep"])
    ax2.plot(sw["speed_kn"], sw["annual_extra_co2_mt"], marker="o", color=CRIMSON, linewidth=1.9, markersize=4.5, label="Extra CO₂ (Mt/yr)")
    ax2.set_xlabel("Cruising Speed (knots)")
    ax2.set_ylabel("Annual Extra CO₂ on Diverted Containers (Mt/yr)", color=CRIMSON)
    ax2.tick_params(axis="y", labelcolor=CRIMSON)
    ax2.grid(True, linestyle="--", alpha=0.7)

    ax2b = ax2.twinx()
    ax2b.plot(sw["speed_kn"], sw["fleet_absorption_pct"], marker="s", color=TEAL, linewidth=1.9, markersize=4.2, linestyle="--", label="Fleet absorbed (%)")
    ax2b.set_ylabel("Effective Loop Fleet Capacity Absorbed (%)", color=TEAL)
    ax2b.tick_params(axis="y", labelcolor=TEAL)
    ax2b.spines["top"].set_visible(False)
    ax2.spines["top"].set_visible(False)
    ax2.set_title("B. Admiralty Cube-Law Tradeoff (Speed vs. Fleet)")

    lines1, labels1 = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2b.get_legend_handles_labels()
    ax2.legend(lines1 + lines2, labels1 + labels2, loc="upper center", fontsize=7.0, frameon=True, facecolor="white", edgecolor="#ddd")

    fig.tight_layout(w_pad=2.2)
    save_both(fig, "fig2_red_sea_cape_rerouting")


def fig3_climate(res: dict) -> None:
    e3 = res["exp3_climate"]
    pm = pd.DataFrame(e3["panama_monthly"])
    pm["dt"] = pd.to_datetime(pm["date"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2), gridspec_kw={"width_ratios": [1.3, 1.0]})

    ax1.plot(pm["dt"], pm["n_total"], color=INK, linewidth=1.7, label="Panama daily transits")
    ax1.axvspan(pd.Timestamp("2023-11-01"), pd.Timestamp("2024-05-31"), color="#fef3c7", alpha=0.65, label="El Niño slot cuts")
    ax1.set_ylabel("Mean Daily Transits (vessels/day)", color=INK)
    ax1.set_ylim(bottom=14)
    ax1.xaxis.set_major_locator(mdates.YearLocator())
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax1.grid(True, linestyle="--", alpha=0.7)

    ax1b = ax1.twinx()
    sub_z = pm.dropna(subset=["precip_z_180d"])
    ax1b.fill_between(sub_z["dt"], 0, sub_z["precip_z_180d"], where=sub_z["precip_z_180d"] < 0, color=CRIMSON, alpha=0.22, label="180d rain deficit (z<0)")
    ax1b.fill_between(sub_z["dt"], 0, sub_z["precip_z_180d"], where=sub_z["precip_z_180d"] >= 0, color=TEAL, alpha=0.20, label="180d rain surplus (z≥0)")
    ax1b.set_ylabel("Gatun 180-Day Rainfall Anomaly (z-score)", color=TEAL)
    ax1b.tick_params(axis="y", labelcolor=TEAL)
    ax1.spines["top"].set_visible(False)
    ax1b.spines["top"].set_visible(False)
    ax1.set_title("A. Panama Canal Transits vs. Gatun Rainfall Deficit")
    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax1b.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="lower left", fontsize=6.6, frameon=True, facecolor="white", edgecolor="#ddd")

    # Panel B: Correlation comparison (Panama lags vs Bering temp vs Negative Controls)
    labels = [
        "Bering Strait\n(temp, °C)",
        f"Panama\n(365d rain z)",
        f"Panama\n(180d rain z)",
        f"Panama\n(90d rain z)",
        f"Panama\n(30d rain z)",
        "Malacca [CTRL]\n(180d rain z)",
        "Gibraltar [CTRL]\n(180d rain z)",
    ]
    vals = [
        e3["bering_temp_regression"]["pearson_r"],
        e3["panama_rolling_lags"]["365d"]["pearson_r"],
        e3["panama_rolling_lags"]["180d"]["pearson_r"],
        e3["panama_rolling_lags"]["90d"]["pearson_r"],
        e3["panama_rolling_lags"]["30d"]["pearson_r"],
        e3["negative_control_malacca_180d"]["pearson_r"],
        e3["negative_control_gibraltar_180d"]["pearson_r"],
    ]
    colors = [INDIGO, TEAL, TEAL, TEAL, TEAL, SLATE, SLATE]
    yy = np.arange(len(labels))[::-1]
    ax2.barh(yy, vals, color=colors, height=0.62)
    ax2.axvline(0, color=INK, linewidth=0.9)
    for yi, v in zip(yy, vals):
        off = 0.015 if v >= 0 else -0.015
        ha = "left" if v >= 0 else "right"
        ax2.text(v + off, yi, f"{v:+.3f}", va="center", ha=ha, fontsize=7.2, color=INK)
    ax2.set_yticks(yy)
    ax2.set_yticklabels(labels, fontsize=7.3)
    ax2.set_xlim(-0.22, 0.72)
    ax2.set_xlabel("Pearson Correlation (r) with Daily Transits")
    ax2.set_title("B. Hydro-Climate Sensitivity vs. Negative Controls")
    ax2.grid(axis="x", linestyle="--", alpha=0.8)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout(w_pad=2.2)
    save_both(fig, "fig3_climate_panama_and_controls")


def fig4_borders_and_matrix(res: dict) -> None:
    e4 = res["exp4_borders"]
    e5 = res["exp5_taxonomy"]["taxonomy"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.4), gridspec_kw={"width_ratios": [1.0, 1.25]})

    # Panel A: Land border closure spillback curves (peak queue km vs closure hours)
    cols = [CRIMSON, INDIGO, AMBER, TEAL]
    for arc, col in zip(e4["spillback_archetypes"], cols):
        hs = [pt["closure_hours"] for pt in arc["curve"]]
        kms = [pt["peak_queue_km"] for pt in arc["curve"]]
        ax1.plot(hs, kms, marker="o", markersize=4, linewidth=1.8, color=col, label=arc["name"])
    ax1.set_xlabel("Complete Closure Duration (hours)")
    ax1.set_ylabel("Peak Physical Truck Queue (km, per approach)")
    ax1.set_title("A. North American Border Closure Spillback")
    ax1.grid(True, linestyle="--", alpha=0.75)
    ax1.legend(loc="upper left", fontsize=7.0, frameon=True, facecolor="white", edgecolor="#ddd")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: 2-axis Global Chokepoint Taxonomy
    q_colors = {
        "single_point_failure": CRIMSON,
        "critical_shock": CRIMSON,
        "climate_sensitive": INDIGO,
        "detour_beneficiary": AMBER,
        "resilient_or_reroutable": TEAL,
    }
    q_labels = {
        "single_point_failure": "Single-point failure",
        "climate_sensitive": "Climate / bypass-constrained",
        "detour_beneficiary": "Detour surge",
        "resilient_or_reroutable": "Resilient / reroutable",
    }
    shown = set()
    for it in e5:
        q = it["quadrant"]
        ql = "single_point_failure" if q in ("single_point_failure", "critical_shock") else q
        lbl = q_labels.get(ql) if ql not in shown else None
        shown.add(ql)
        size = 24 + 260 * (it["ann_capacity_mt"] / max(x["ann_capacity_mt"] for x in e5))
        ax2.scatter(it["scale_score"], it["fragility_score"], s=size, color=q_colors.get(q, TEAL), alpha=0.78, edgecolors="white", linewidth=0.8, label=lbl)

    label_set = {"Suez Canal", "Panama Canal", "Bab el-Mandeb Strait", "Malacca Strait", "Strait of Hormuz", "Cape of Good Hope", "Dover Strait", "Bosporus Strait", "Bering Strait", "Taiwan Strait", "Gibraltar Strait", "Kerch Strait"}
    for it in e5:
        if it["name"] in label_set:
            short = it["name"].replace(" Strait", "").replace(" Canal", "")
            dx, dy = 4, 2
            if short == "Suez": dx, dy = -26, 6
            elif short == "Bab el-Mandeb": dx, dy = -56, -8
            elif short == "Bosporus": dx, dy = -42, 6
            elif short == "Hormuz": dx, dy = -22, -11
            elif short == "Cape of Good Hope": dx, dy = -38, -11
            elif short == "Malacca": dx, dy = -34, 6
            ax2.annotate(short, (it["scale_score"], it["fragility_score"]), xytext=(dx, dy), textcoords="offset points", fontsize=6.6, color=INK, fontweight="bold")

    ax2.axhline(58, color=CRIMSON, linestyle=":", linewidth=0.9, alpha=0.7)
    ax2.axvline(55, color=SLATE, linestyle=":", linewidth=0.9, alpha=0.7)
    ax2.set_xlabel("Throughput Scale Score (log annual Mt, 0–100)")
    ax2.set_ylabel("Empirical Fragility / Detour Penalty (0–100)")
    ax2.set_title("B. Substitutability vs. Fragility Matrix (28 Chokepoints)")
    ax2.grid(True, linestyle="--", alpha=0.65)
    ax2.legend(loc="lower left", fontsize=6.6, frameon=True, facecolor="white", edgecolor="#ddd")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout(w_pad=2.2)
    save_both(fig, "fig4_land_borders_and_fragility_matrix")


def fig5_macro_and_mississippi(res: dict) -> None:
    e6 = res["exp6_macro_passthrough"]
    ms = res["exp3_climate"]["mississippi_waterway"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2), gridspec_kw={"width_ratios": [1.15, 1.05]})

    # Panel A: Deep Sea Freight PPI vs. Cape diversion share
    df6 = pd.DataFrame(e6["monthly_series"])
    df6["dt"] = pd.to_datetime(df6["date"])
    sub_ppi = df6.dropna(subset=["ppi_deep_sea"])
    ax1.plot(sub_ppi["dt"], sub_ppi["ppi_deep_sea"], color=INK, linewidth=1.8, label="Deep Sea Freight PPI")
    ax1.axvspan(pd.Timestamp("2021-01-01"), pd.Timestamp("2022-09-30"), color="#e0e7ff", alpha=0.55, label="COVID boom")
    ax1.axvspan(pd.Timestamp("2023-11-15"), sub_ppi["dt"].max(), color="#fee2e2", alpha=0.45, label="Red Sea crisis")
    ax1.set_ylabel("US Deep Sea Freight PPI (PCU483111483111)", color=INK)
    ax1.xaxis.set_major_locator(mdates.YearLocator())
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax1.grid(True, linestyle="--", alpha=0.7)

    ax1b = ax1.twinx()
    ax1b.plot(df6["dt"], df6["cape_share_pct"], color=AMBER, linestyle="--", linewidth=1.6, label="Cape/(Cape+Suez) %")
    ax1b.set_ylabel("Cape Diversion Share (%)", color=AMBER)
    ax1b.tick_params(axis="y", labelcolor=AMBER)
    ax1.spines["top"].set_visible(False)
    ax1b.spines["top"].set_visible(False)
    ax1.set_title("A. Deep Sea Freight PPI vs. Cape Diversion Share")
    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax1b.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper left", fontsize=6.6, frameon=True, facecolor="white", edgecolor="#ddd", ncol=2)

    # Panel B: USGS Mississippi Thebes (07022000) monthly min/mean gage height (ft)
    dfm = pd.DataFrame(ms["monthly"])
    dfm["dt"] = pd.to_datetime(dfm["date"])
    ax2.plot(dfm["dt"], dfm["thebes_mean_ft"], color=TEAL, linewidth=1.5, label="Monthly mean (ft)")
    ax2.plot(dfm["dt"], dfm["thebes_min_ft"], color=CRIMSON, linewidth=1.1, alpha=0.85, label="Monthly min (ft)")
    ax2.axhline(6.0, color=AMBER, linestyle="--", linewidth=1.0, label="Low-water watch (6 ft)")
    ax2.axhline(5.0, color=CRIMSON, linestyle=":", linewidth=1.1, label="Severe low-water (5 ft)")
    ax2.set_ylabel("Gage Height (ft, USGS 07022000)")
    ax2.set_title("B. Mississippi River at Thebes, IL (2019–2026)")
    ax2.xaxis.set_major_locator(mdates.YearLocator())
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax2.grid(True, linestyle="--", alpha=0.7)
    ax2.legend(loc="upper right", fontsize=6.6, frameon=True, facecolor="white", edgecolor="#ddd")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout(w_pad=2.2)
    save_both(fig, "fig5_macro_passthrough_and_mississippi")


def main() -> None:
    res = json.loads(RESULTS_JSON.read_text(encoding="utf-8"))
    fig1_concentration(res)
    fig2_red_sea(res)
    fig3_climate(res)
    fig4_borders_and_matrix(res)
    fig5_macro_and_mississippi(res)
    print("ALL 5 FIGURES GENERATED.")


if __name__ == "__main__":
    main()
