"""AE203 Group 8 - J79-GE-17 afterburning turbojet: every table and figure for the report.

    python scripts/run_analysis.py        (run from j79_afterburner/)

Outputs: results/tables (CSV + Markdown), results/figures (PNG).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from j79 import (J79, TT7_RANGE, ALTITUDES_KM, FLIGHT_MACH, real_cycle, ideal_cycle,  # noqa: E402
                 calibrate_Tt7, isa)
from j79 import plotstyle as ps  # noqa: E402

FIG, TAB = ROOT / "results" / "figures", ROOT / "results" / "tables"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)
ps.apply()

M_DES, H_DES = FLIGHT_MACH, 0.0      # sea level, M0 = 0.9: the worked example in the report
TT7S = np.linspace(*TT7_RANGE, 91)
QUANTS = [
    ("specific_thrust", "Specific thrust  F/ṁₐ  [N·s/kg]", 1.0),
    ("TSFC", "TSFC  [mg/(N·s)]", 1e6),
    ("eta_thermal", "Thermal efficiency  η_th", 1.0),
    ("eta_propulsive", "Propulsive efficiency  η_p", 1.0),
    ("eta_overall", "Overall efficiency  η_o", 1.0),
]


def md(df, path, fmt=".4g"):
    path.write_text(df.to_markdown(index=False, floatfmt=fmt))


# ---------------------------------------------------------------------------
# 1. Validation against published J79-GE-17 sea-level static data
# ---------------------------------------------------------------------------
def validation():
    T7 = calibrate_Tt7()
    dry = real_cycle(0.0, 0.0, afterburner=False)
    wet = real_cycle(0.0, 0.0, Tt7=T7)
    rows = [
        ("Dry (military) thrust", "kN", J79.thrust_dry_N / 1e3, dry.thrust / 1e3),
        ("Dry TSFC", "lb/(lbf h)", 0.85, dry.TSFC_imp),
        ("Max afterburner thrust", "kN", J79.thrust_ab_N / 1e3, wet.thrust / 1e3),
        ("Afterburner TSFC", "lb/(lbf h)", 1.965, wet.TSFC_imp),
        ("Thrust augmentation ratio", "-", J79.thrust_ab_N / J79.thrust_dry_N, wet.thrust / dry.thrust),
        ("Calibrated afterburner exit temperature Tt7", "K", float("nan"), T7),
    ]
    df = pd.DataFrame(rows, columns=["Quantity", "Unit", "Published J79-GE-17", "This code"])
    df["Error [%]"] = (df["This code"] / df["Published J79-GE-17"] - 1) * 100
    df.to_csv(TAB / "01_validation_published_SLS.csv", index=False)
    md(df, TAB / "01_validation_published_SLS.md", ".3f")

    fig, axs = plt.subplots(1, 2, figsize=(10, 3.8))
    x = np.arange(2)
    w = 0.36
    for ax, (pub, ours, lab) in zip(axs, [([J79.thrust_dry_N / 1e3, J79.thrust_ab_N / 1e3], [dry.thrust / 1e3, wet.thrust / 1e3], "Thrust [kN]"),
                                          ([0.85, 1.965], [dry.TSFC_imp, wet.TSFC_imp], "TSFC [lb/(lbf·h)]")]):
        ax.bar(x - w / 2, pub, w, color=ps.IDEAL, label="Published (GE / Mattingly)")
        ax.bar(x + w / 2, ours, w, color=ps.REAL, label="This code (real cycle)")
        for xx, v in zip(x - w / 2, pub):
            ax.text(xx, v, f"{v:.3g}", ha="center", va="bottom", fontsize=8)
        for xx, v in zip(x + w / 2, ours):
            ax.text(xx, v, f"{v:.3g}", ha="center", va="bottom", fontsize=8)
        ax.set_xticks(x)
        ax.set_xticklabels(["Dry (military)", "Max afterburner"])
        ax.set_ylabel(lab)
        ax.grid(axis="x", visible=False)
    axs[0].legend(fontsize=8, loc="upper left")
    fig.suptitle(f"Sea-level static validation (afterburner Tt7 calibrated to {T7:.0f} K)", fontweight="bold")
    fig.tight_layout()
    ps.save(fig, FIG / "01_validation_published.png")
    return T7


# ---------------------------------------------------------------------------
# 2. Design point: ideal vs real, station by station  (report c)
# ---------------------------------------------------------------------------
def design_point():
    out = {}
    for ab in (False, True):
        i, r = ideal_cycle(M_DES, H_DES, afterburner=ab), real_cycle(M_DES, H_DES, afterburner=ab)
        out[ab] = (i, r)
    rows = []
    labels = [("T0", "K", lambda x: x.T0), ("P0", "kPa", lambda x: x.P0 / 1e3), ("V0", "m/s", lambda x: x.V0),
              ("Tt2", "K", lambda x: x.st["Tt2"]), ("Pt2", "kPa", lambda x: x.st["Pt2"] / 1e3),
              ("Tt3", "K", lambda x: x.st["Tt3"]), ("Pt3", "kPa", lambda x: x.st["Pt3"] / 1e3),
              ("Tt4", "K", lambda x: x.st["Tt4"]), ("Pt4", "kPa", lambda x: x.st["Pt4"] / 1e3),
              ("Tt5", "K", lambda x: x.st["Tt5"]), ("Pt5", "kPa", lambda x: x.st["Pt5"] / 1e3),
              ("Tt7", "K", lambda x: x.st["Tt7"]), ("Pt7", "kPa", lambda x: x.st["Pt7"] / 1e3),
              ("T9", "K", lambda x: x.T9), ("V9", "m/s", lambda x: x.V9), ("M9", "-", lambda x: x.M9),
              ("f_b (main burner)", "-", lambda x: x.f_b), ("f_ab (afterburner)", "-", lambda x: x.f_ab),
              ("f total", "-", lambda x: x.f),
              ("Specific thrust", "N s/kg", lambda x: x.specific_thrust), ("TSFC", "mg/(N s)", lambda x: x.TSFC_mg),
              ("TSFC", "lb/(lbf h)", lambda x: x.TSFC_imp),
              ("Thermal efficiency", "-", lambda x: x.eta_thermal), ("Propulsive efficiency", "-", lambda x: x.eta_propulsive),
              ("Overall efficiency", "-", lambda x: x.eta_overall),
              ("Air mass flow", "kg/s", lambda x: x.mdot_air), ("Thrust", "kN", lambda x: x.thrust / 1e3)]
    for name, unit, fn in labels:
        rows.append([name, unit, fn(out[False][0]), fn(out[False][1]), fn(out[True][0]), fn(out[True][1])])
    df = pd.DataFrame(rows, columns=["Quantity", "Unit", "Ideal dry", "Real dry", "Ideal AB", "Real AB"])
    df.to_csv(TAB / "02_design_point_ideal_vs_real.csv", index=False)
    md(df, TAB / "02_design_point_ideal_vs_real.md")
    return out


# ---------------------------------------------------------------------------
# 3. T-s diagram (report c)
# ---------------------------------------------------------------------------
def ts_diagram(out):
    e = J79
    gas = {"a": (e.cp_a, (e.gamma_a - 1) / e.gamma_a * e.cp_a),
           "g": (e.cp_g, (e.gamma_g - 1) / e.gamma_g * e.cp_g),
           "ab": (e.cp_ab, (e.gamma_ab - 1) / e.gamma_ab * e.cp_ab)}

    def s_of(T, P, r, cp_R):
        cp, R = cp_R
        return cp * math.log(T / r.T0) - R * math.log(P / r.P0)

    def blend(w, g1, g2):
        return ((1 - w) * gas[g1][0] + w * gas[g2][0], (1 - w) * gas[g1][1] + w * gas[g2][1])

    def path(r, real):
        st = r.st
        a = gas["a"]
        g = gas["g"] if real else a
        ab = gas["ab"] if real else a
        pts = [(0.0, r.T0, "0"), (s_of(st["Tt2"], st["Pt2"], r, a), st["Tt2"], "2"),
               (s_of(st["Tt3"], st["Pt3"], r, a), st["Tt3"], "3")]
        for k in range(1, 31):     # main burner 3 -> 4
            w = k / 30
            T = st["Tt3"] + w * (st["Tt4"] - st["Tt3"])
            P = st["Pt3"] + w * (st["Pt4"] - st["Pt3"])
            pts.append((s_of(T, P, r, blend(w, "a", "g") if real else a), T, "4" if k == 30 else ""))
        pts.append((s_of(st["Tt5"], st["Pt5"], r, g), st["Tt5"], "5"))
        for k in range(1, 31):     # afterburner 5 -> 7
            w = k / 30
            T = st["Tt5"] + w * (st["Tt7"] - st["Tt5"])
            P = st["Pt5"] + w * (st["Pt7"] - st["Pt5"])
            pts.append((s_of(T, P, r, blend(w, "g", "ab") if real else a), T, "7" if k == 30 else ""))
        pts.append((s_of(r.T9, r.P0, r, ab), r.T9, "9"))
        for T in np.linspace(r.T9, r.T0, 30)[1:]:
            pts.append((s_of(T, r.P0, r, ab), T, ""))
        return pts

    i, r = out[True]
    fig, ax = plt.subplots(figsize=(6.8, 5.0))
    for res, col, lab, real in ((i, ps.IDEAL, "Ideal", False), (r, ps.REAL, "Real", True)):
        pts = path(res, real)
        s = [p[0] for p in pts]
        T = [p[1] for p in pts]
        ax.plot(s[:-29], T[:-29], color=col, label=lab)
        ax.plot(s[-30:], T[-30:], color=col, ls=":", lw=1.4)
        for sx, Tx, name in pts:
            if name:
                ax.plot(sx, Tx, "o", ms=6, color=col, mec=ps.SURFACE, mew=1.5)
                ax.annotate(name, (sx, Tx), textcoords="offset points", xytext=(6, -4), fontsize=9, color=ps.TEXT2)
    ax.set_xlabel("Entropy rise  s − s₀  [J/(kg·K)]")
    ax.set_ylabel("Temperature  [K]")
    ax.set_title(f"T–s diagram with afterburner, M₀ = {M_DES}, h = {H_DES/1000:.0f} km, Tt7 = {J79.Tt7:.0f} K")
    ax.legend(loc="upper left")
    ax.text(0.99, 0.02, "2–7 total states; 0, 9 static; dotted = exhaust cooling at P₀\n"
            "real cycle uses larger cp for combustion gas, which also widens its curve",
            transform=ax.transAxes, ha="right", fontsize=8, color=ps.TEXT2)
    ps.save(fig, FIG / "02_Ts_diagram_ideal_vs_real.png")


# ---------------------------------------------------------------------------
# 4. Loss cascade at the design point (report c / e)
# ---------------------------------------------------------------------------
def loss_cascade():
    ones = dict(eta_d=1, mil_spec_shock=False, eta_c=1, eta_b=1, pi_b=1, eta_m=1, eta_t=1,
                eta_ab=1, pi_ab=1, eta_n=1)
    steps = [("Ideal cycle", None)]
    cur = dict(ones)
    steps.append(("+ real gas cp, γ\n+ fuel mass", dict(cur)))
    for key, lab in [("eta_d", "+ intake ηd"), ("eta_c", "+ compressor ηc"), ("pi_b", "+ burner Δp πb"),
                     ("eta_b", "+ burner ηb"), ("eta_t", "+ turbine ηt"), ("eta_m", "+ shaft ηm"),
                     ("pi_ab", "+ afterburner Δp πab"), ("eta_ab", "+ afterburner ηab"),
                     ("eta_n", "+ nozzle ηn\n(= real cycle)")]:
        cur.pop(key)
        steps.append((lab, dict(cur)))
    rows = []
    for name, ov in steps:
        r = ideal_cycle(M_DES, H_DES) if ov is None else real_cycle(M_DES, H_DES, **ov)
        rows.append(dict(step=name.replace("\n", " "), label=name, specific_thrust=r.specific_thrust,
                         TSFC_mg_per_Ns=r.TSFC_mg, f=r.f, eta_thermal=r.eta_thermal, eta_overall=r.eta_overall))
    df = pd.DataFrame(rows)
    df.drop(columns="label").to_csv(TAB / "03_loss_cascade.csv", index=False)
    md(df.drop(columns="label"), TAB / "03_loss_cascade.md")
    fig, axs = plt.subplots(1, 3, figsize=(12.5, 4.8), sharey=True)
    y = np.arange(len(df))[::-1]
    for ax, col, lab in zip(axs, ["specific_thrust", "TSFC_mg_per_Ns", "eta_overall"],
                            ["F/ṁₐ [N·s/kg]", "TSFC [mg/(N·s)]", "η_o"]):
        ax.barh(y, df[col], color=[ps.IDEAL] + [ps.REAL] * (len(df) - 1), height=0.62)
        for yy, v in zip(y, df[col]):
            ax.text(v, yy, f" {v:.0f}" if v >= 100 else f" {v:.3g}", va="center", fontsize=8)
        ax.set_title(lab)
        ax.set_xlim(0, df[col].max() * 1.2)
        ax.grid(axis="y", visible=False)
    axs[0].set_yticks(y)
    axs[0].set_yticklabels(df["label"], fontsize=8)
    fig.suptitle(f"Adding losses one at a time — afterburner on, M₀ = {M_DES}, h = {H_DES/1000:.0f} km",
                 fontweight="bold")
    fig.tight_layout()
    ps.save(fig, FIG / "03_loss_cascade.png")


# ---------------------------------------------------------------------------
# 5. Parametric study: Tt7 x altitude  (report d)
# ---------------------------------------------------------------------------
def sweep(cycle, M0=M_DES, alts=ALTITUDES_KM, tt7s=TT7S):
    fn = real_cycle if cycle == "real" else ideal_cycle
    rows = []
    for h in alts:
        for T7 in tt7s:
            d = fn(M0, h * 1000.0, Tt7=float(T7)).row()
            d.update(altitude_km=h, Tt7_set=float(T7))
            rows.append(d)
    return pd.DataFrame(rows)


def parametric():
    keep = ["altitude_km", "Tt7_set", "M0", "f_b", "f_ab", "f", "specific_thrust", "TSFC_mg_per_Ns",
            "TSFC_lb_per_lbf_h", "eta_thermal", "eta_propulsive", "eta_overall", "V9", "mdot_air", "thrust", "valid"]
    cols = ps.alt_colors(len(ALTITUDES_KM))
    dfs = {}
    for cyc in ("real", "ideal"):
        df = sweep(cyc)
        dfs[cyc] = df
        df[keep].to_csv(TAB / f"04_parametric_{cyc}.csv", index=False)
        fn = real_cycle if cyc == "real" else ideal_cycle
        fig, axs = plt.subplots(2, 3, figsize=(13, 7.6))
        axs = axs.ravel()
        for ax, (q, lab, sc) in zip(axs, QUANTS):
            for c, h in zip(cols, ALTITUDES_KM):
                d = df[df.altitude_km == h]
                ax.plot(d.Tt7_set, d[q] * sc, color=c, label=f"{h} km")
                dry = fn(M_DES, h * 1000.0, afterburner=False)
                ax.plot(dry.st["Tt7"], getattr(dry, q) * sc, "o", color=c, mec="white", ms=6)
            ax.set_xlabel("Afterburner exit temperature Tt7 [K]")
            ax.set_ylabel(lab)
        for c, h in zip(cols, ALTITUDES_KM):
            d = df[df.altitude_km == h]
            axs[5].plot(d.Tt7_set, d.thrust / 1e3, color=c, label=f"{h} km")
            dry = fn(M_DES, h * 1000.0, afterburner=False)
            axs[5].plot(dry.st["Tt7"], dry.thrust / 1e3, "o", color=c, mec="white", ms=6)
        axs[5].set_xlabel("Afterburner exit temperature Tt7 [K]")
        axs[5].set_ylabel("Thrust [kN]")
        axs[5].legend(title="Altitude", fontsize=8, title_fontsize=8, ncol=2)
        fig.suptitle(f"{cyc.capitalize()} cycle — effect of Tt7 and altitude at M₀ = {M_DES} "
                     f"(dots = afterburner off, Tt7 = Tt5)", fontweight="bold")
        fig.tight_layout()
        ps.save(fig, FIG / f"04_parametric_{cyc}.png")

    # ideal vs real at 0 and 11 km
    fig, axs = plt.subplots(2, 3, figsize=(13, 7.6))
    axs = axs.ravel()
    for ax, (q, lab, sc) in zip(axs, QUANTS):
        for h, ls in ((0, "--"), (11, "-")):
            for cyc, col in (("ideal", ps.IDEAL), ("real", ps.REAL)):
                d = dfs[cyc][dfs[cyc].altitude_km == h]
                ax.plot(d.Tt7_set, d[q] * sc, color=col, ls=ls, label=f"{cyc}, {h} km")
        ax.set_xlabel("Tt7 [K]")
        ax.set_ylabel(lab)
    axs[0].legend(fontsize=8)
    d = dfs["real"][dfs["real"].altitude_km == 11]
    di = dfs["ideal"][dfs["ideal"].altitude_km == 11]
    axs[5].plot(d.Tt7_set, d.specific_thrust.values / di.specific_thrust.values, color=ps.REAL, label="F/ṁ real ÷ ideal")
    axs[5].plot(d.Tt7_set, di.TSFC.values / d.TSFC.values, color=ps.ACCENT, label="TSFC ideal ÷ real")
    axs[5].set_xlabel("Tt7 [K]")
    axs[5].set_ylabel("Real-to-ideal ratio (11 km)")
    axs[5].legend(fontsize=8)
    fig.suptitle(f"Ideal vs real cycle, M₀ = {M_DES}", fontweight="bold")
    fig.tight_layout()
    ps.save(fig, FIG / "05_ideal_vs_real_vs_Tt7.png")
    return dfs


# ---------------------------------------------------------------------------
# 6. Thrust augmentation and fuel penalty  (report d / e)
# ---------------------------------------------------------------------------
def augmentation():
    rows = []
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
    cols = ps.alt_colors(len(ALTITUDES_KM))
    for c, h in zip(cols, ALTITUDES_KM):
        dry = real_cycle(M_DES, h * 1000.0, afterburner=False)
        aug, pen = [], []
        for T7 in TT7S:
            r = real_cycle(M_DES, h * 1000.0, Tt7=float(T7))
            aug.append(r.thrust / dry.thrust)
            pen.append(r.TSFC / dry.TSFC)
            rows.append(dict(altitude_km=h, Tt7=T7, thrust_ratio=aug[-1], TSFC_ratio=pen[-1]))
        axs[0].plot(TT7S, aug, color=c, label=f"{h} km")
        axs[1].plot(TT7S, pen, color=c, label=f"{h} km")
    axs[0].set_ylabel("Thrust with AB ÷ dry thrust")
    axs[1].set_ylabel("TSFC with AB ÷ dry TSFC")
    for ax in axs:
        ax.set_xlabel("Afterburner exit temperature Tt7 [K]")
    axs[0].legend(title="Altitude", fontsize=8, title_fontsize=8, ncol=2)
    fig.suptitle(f"What the afterburner buys and costs, M₀ = {M_DES}", fontweight="bold")
    fig.tight_layout()
    ps.save(fig, FIG / "06_augmentation_ratios.png")
    pd.DataFrame(rows).to_csv(TAB / "05_augmentation_ratios.csv", index=False)


# ---------------------------------------------------------------------------
# 7. Contour maps over Tt7 x altitude  (report d)
# ---------------------------------------------------------------------------
def contours():
    T7 = np.linspace(*TT7_RANGE, 60)
    H = np.linspace(0, 18_000, 55)
    Z = {k: np.full((len(H), len(T7)), np.nan) for k in ("specific_thrust", "TSFC", "eta_overall", "thrust")}
    for a, h in enumerate(H):
        for b, t in enumerate(T7):
            r = real_cycle(M_DES, h, Tt7=t)
            if r.valid:
                Z["specific_thrust"][a, b] = r.specific_thrust
                Z["TSFC"][a, b] = r.TSFC_mg
                Z["eta_overall"][a, b] = r.eta_overall
                Z["thrust"][a, b] = r.thrust / 1e3
    fig, axs = plt.subplots(2, 2, figsize=(12, 8.4))
    for ax, (k, lab, cmap) in zip(axs.ravel(), [("specific_thrust", "Specific thrust [N·s/kg]", "Blues"),
                                                ("TSFC", "TSFC [mg/(N·s)]", "Blues_r"),
                                                ("eta_overall", "Overall efficiency η_o", "Blues"),
                                                ("thrust", "Thrust [kN]", "Blues")]):
        cs = ax.contourf(T7, H / 1000, Z[k], levels=12, cmap=cmap)
        ax.contour(cs, colors="white", linewidths=0.4)
        fig.colorbar(cs, ax=ax, label=lab)
        ax.plot(J79.Tt7, H_DES / 1000, "*", ms=13, color=ps.IDEAL, mec="white")
        ax.set_xlabel("Afterburner exit temperature Tt7 [K]")
        ax.set_ylabel("Altitude [km]")
        ax.set_title(lab)
        ax.grid(False)
    fig.suptitle(f"Real J79 cycle with afterburner, M₀ = {M_DES} (★ = design point)", fontweight="bold")
    fig.tight_layout()
    ps.save(fig, FIG / "07_contours_Tt7_altitude.png")


# ---------------------------------------------------------------------------
# 8. Sensitivity (tornado) at the design point  (report d)
# ---------------------------------------------------------------------------
def sensitivity():
    base = real_cycle(M_DES, H_DES)
    params = [("Intake ηd  0.90–1.00", "eta_d", 0.90, 1.00),
              ("Compressor ηc  0.80–0.90", "eta_c", 0.80, 0.90),
              ("Burner ηb  0.95–1.00", "eta_b", 0.95, 1.00),
              ("Burner πb  0.92–0.98", "pi_b", 0.92, 0.98),
              ("Shaft ηm  0.97–1.00", "eta_m", 0.97, 1.00),
              ("Turbine ηt  0.85–0.95", "eta_t", 0.85, 0.95),
              ("Afterburner ηab  0.90–1.00", "eta_ab", 0.90, 1.00),
              ("Afterburner πab  0.92–0.98", "pi_ab", 0.92, 0.98),
              ("Nozzle ηn  0.90–1.00", "eta_n", 0.90, 1.00),
              ("Turbine inlet Tt4  1150–1270 K", "Tt4", 1150.0, 1270.0),
              ("Pressure ratio πc  12–15", "pi_c", 12.0, 15.0)]
    rows = []
    for name, key, lo, hi in params:
        rl, rh = real_cycle(M_DES, H_DES, **{key: lo}), real_cycle(M_DES, H_DES, **{key: hi})
        rows.append(dict(parameter=name, Fm_low=rl.specific_thrust, Fm_high=rh.specific_thrust,
                         TSFC_low=rl.TSFC_mg, TSFC_high=rh.TSFC_mg, etaO_low=rl.eta_overall, etaO_high=rh.eta_overall))
    df = pd.DataFrame(rows)
    df.to_csv(TAB / "06_sensitivity_design_point.csv", index=False)
    md(df, TAB / "06_sensitivity_design_point.md")
    fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.8), sharey=True)
    for ax, (lo, hi, b, lab) in zip(axs, [("Fm_low", "Fm_high", base.specific_thrust, "Specific thrust change [%]"),
                                          ("TSFC_low", "TSFC_high", base.TSFC_mg, "TSFC change [%]")]):
        d = df.copy()
        d["lo"], d["hi"] = (d[lo] / b - 1) * 100, (d[hi] / b - 1) * 100
        d = d.reindex((d.hi - d.lo).abs().sort_values().index) if ax is axs[0] else d.loc[order]
        if ax is axs[0]:
            order = d.index
        y = np.arange(len(d))
        ax.barh(y, d.lo, color=ps.IDEAL, height=0.6, label="low value")
        ax.barh(y, d.hi, color=ps.REAL, height=0.6, label="high value")
        ax.axvline(0, color=ps.TEXT, lw=0.8)
        ax.set_yticks(y)
        ax.set_yticklabels(d.parameter, fontsize=8)
        ax.set_xlabel(lab)
        ax.grid(axis="y", visible=False)
    axs[0].legend(fontsize=8, loc="lower right")
    fig.suptitle(f"Sensitivity with afterburner on, M₀ = {M_DES}, h = {H_DES/1000:.0f} km, Tt7 = {J79.Tt7:.0f} K "
                 f"(base {base.specific_thrust:.0f} N·s/kg, {base.TSFC_mg:.1f} mg/N·s)", fontweight="bold", fontsize=10)
    fig.tight_layout()
    ps.save(fig, FIG / "08_sensitivity_tornado.png")


# ---------------------------------------------------------------------------
# 9. Effect of flight Mach number on the afterburner payoff  (report e)
# ---------------------------------------------------------------------------
def mach_effect():
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
    machs = [0.0, 0.9, 1.5, 2.0]
    cols = ps.alt_colors(len(machs))
    rows = []
    for c, M in zip(cols, machs):
        tsfc, eo = [], []
        for T7 in TT7S:
            r = real_cycle(M, 11_000.0, Tt7=float(T7))
            tsfc.append(r.TSFC_mg)
            eo.append(r.eta_overall)
            rows.append(dict(M0=M, Tt7=T7, TSFC_mg_per_Ns=r.TSFC_mg, eta_overall=r.eta_overall,
                             specific_thrust=r.specific_thrust))
        axs[0].plot(TT7S, tsfc, color=c, label=f"M₀ = {M}")
        axs[1].plot(TT7S, eo, color=c, label=f"M₀ = {M}")
    axs[0].set_ylabel("TSFC [mg/(N·s)]")
    axs[1].set_ylabel("Overall efficiency η_o")
    for ax in axs:
        ax.set_xlabel("Afterburner exit temperature Tt7 [K]")
    axs[1].legend(fontsize=8, loc="center right")
    fig.suptitle("Afterburner at different flight speeds, h = 11 km", fontweight="bold")
    fig.tight_layout()
    ps.save(fig, FIG / "09_mach_effect.png")
    pd.DataFrame(rows).to_csv(TAB / "07_mach_effect.csv", index=False)


def main():
    T7 = validation(); print(f"[1] validation (calibrated Tt7 = {T7:.1f} K)")
    out = design_point(); print("[2] design point")
    ts_diagram(out); print("[3] T-s diagram")
    loss_cascade(); print("[4] loss cascade")
    parametric(); print("[5] parametric Tt7 x altitude")
    augmentation(); print("[6] augmentation ratios")
    contours(); print("[7] contours")
    sensitivity(); print("[8] sensitivity")
    mach_effect(); print("[9] Mach effect")
    i, r = out[True]
    print(f"\nDesign point (AB on, real): F/m = {r.specific_thrust:.1f} N s/kg, TSFC = {r.TSFC_mg:.2f} mg/N s "
          f"({r.TSFC_imp:.3f} lb/lbf h), eta_th/p/o = {r.eta_thermal:.3f}/{r.eta_propulsive:.3f}/{r.eta_overall:.3f}")
    print(f"All outputs in {ROOT / 'results'}")


if __name__ == "__main__":
    main()
