"""AE203 Group 8 - generate every result table and figure for the report.

    python scripts/run_analysis.py

Outputs go to results/tables (CSV + Markdown) and results/figures (PNG).
Each numbered section maps to a report section, so the work can be split.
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

from ramjet import (RJ43, ALTITUDES_KM, MACH_RANGE, ideal_ramjet, real_ramjet,  # noqa: E402
                    sweep, optimum_mach, ideal_optimum_mach, isa, ram_recovery)
from ramjet import plotstyle as ps  # noqa: E402

FIG = ROOT / "results" / "figures"
TAB = ROOT / "results" / "tables"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)
ps.apply()

M_DES, H_DES = RJ43.design_mach, RJ43.design_altitude_m
A0 = RJ43.inlet_capture_area_m2
MACHS = np.linspace(*MACH_RANGE, 221)
ALTS_M = [1000.0 * h for h in ALTITUDES_KM]

QUANTS = [  # column, axis label, scale
    ("specific_thrust", "Specific thrust  F/ṁ₀  [N·s/kg]", 1.0),
    ("TSFC", "TSFC  [mg/(N·s)]", 1e6),
    ("eta_thermal", "Thermal efficiency  η_T", 1.0),
    ("eta_propulsive", "Propulsive efficiency  η_P", 1.0),
    ("eta_overall", "Overall efficiency  η_O", 1.0),
]


def md_table(df: pd.DataFrame, path: Path, floatfmt=".4g"):
    path.write_text(df.to_markdown(index=False, floatfmt=floatfmt))


# ---------------------------------------------------------------------------
# 1. Design point: ideal vs real, station by station   (report section c)
# ---------------------------------------------------------------------------
def design_point():
    i = ideal_ramjet(M_DES, H_DES, capture_area=A0)
    r = real_ramjet(M_DES, H_DES, capture_area=A0)
    rows = [
        ("Free-stream static temperature T0", "K", i.T0, r.T0),
        ("Free-stream static pressure P0", "kPa", i.P0 / 1e3, r.P0 / 1e3),
        ("Flight speed V0", "m/s", i.V0, r.V0),
        ("Total temperature Tt0 = Tt2", "K", i.Tt0, r.Tt0),
        ("Total pressure Pt0", "kPa", i.Pt0 / 1e3, r.Pt0 / 1e3),
        ("Diffuser pressure ratio pi_d", "-", i.pi_d, r.pi_d),
        ("Burner-entry total pressure Pt2", "kPa", i.Pt2 / 1e3, r.Pt2 / 1e3),
        ("Burner-exit total temperature Tt4", "K", i.Tt4, r.Tt4),
        ("Burner-exit total pressure Pt4", "kPa", i.Pt4 / 1e3, r.Pt4 / 1e3),
        ("Nozzle-exit total pressure Pt9", "kPa", i.Pt9 / 1e3, r.Pt9 / 1e3),
        ("Nozzle-exit static temperature T9", "K", i.T9, r.T9),
        ("Exit Mach number M9", "-", i.M9, r.M9),
        ("Exit velocity V9", "m/s", i.V9, r.V9),
        ("Fuel-air ratio f", "-", i.f, r.f),
        ("Specific thrust F/mdot0", "N s/kg", i.specific_thrust, r.specific_thrust),
        ("TSFC", "mg/(N s)", i.TSFC_mg_per_Ns, r.TSFC_mg_per_Ns),
        ("Thermal efficiency", "-", i.eta_thermal, r.eta_thermal),
        ("Propulsive efficiency", "-", i.eta_propulsive, r.eta_propulsive),
        ("Overall efficiency", "-", i.eta_overall, r.eta_overall),
        (f"Air mass flow (A0 = {A0} m^2)", "kg/s", i.mdot0, r.mdot0),
        ("Thrust (one engine)", "kN", i.thrust / 1e3, r.thrust / 1e3),
        ("Fuel flow", "kg/s", i.fuel_flow, r.fuel_flow),
    ]
    df = pd.DataFrame(rows, columns=["Quantity", "Unit", "Ideal", "Real"])
    df["Real/Ideal"] = df["Real"] / df["Ideal"]
    df.to_csv(TAB / "01_design_point_ideal_vs_real.csv", index=False)
    md_table(df, TAB / "01_design_point_ideal_vs_real.md")
    return i, r


# ---------------------------------------------------------------------------
# 2. T-s diagram of both cycles at the design point     (report section c)
# ---------------------------------------------------------------------------
def ts_diagram(i, r):
    eng = RJ43
    Rc = (eng.gamma_c - 1) / eng.gamma_c * eng.cp_c
    Rt = (eng.gamma_t - 1) / eng.gamma_t * eng.cp_t

    def path(res, hot_cp, hot_R):
        # Entropy of each state relative to state 0:  s = cp ln(T/T0) - R ln(P/P0).
        # Cold-gas properties for 0 and 2, hot-gas for 4, 9 and the exhaust;
        # inside the burner the properties are blended linearly so the curve
        # is continuous and the open cycle closes back on state 0.
        def s_of(T, P, w):
            cp = (1 - w) * eng.cp_c + w * hot_cp
            R = (1 - w) * Rc + w * hot_R
            return cp * math.log(T / res.T0) - R * math.log(P / res.P0)

        pts = [(0.0, res.T0, "0"), (s_of(res.Tt2, res.Pt2, 0.0), res.Tt2, "2")]
        Ts = np.linspace(res.Tt2, res.Tt4, 40)
        Ps = np.linspace(res.Pt2, res.Pt4, 40)
        for k in range(1, 40):
            pts.append((s_of(Ts[k], Ps[k], k / 39), Ts[k], "4" if k == 39 else ""))
        pts.append((s_of(res.T9, res.P9, 1.0), res.T9, "9"))
        for T in np.linspace(res.T9, res.T0, 40)[1:]:     # heat rejection at P0
            pts.append((s_of(T, res.P0, 1.0), T, ""))
        return pts

    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    for res, col, lab, cp, R in ((i, ps.IDEAL, "Ideal", eng.cp_c, Rc),
                                 (r, ps.REAL, "Real", eng.cp_t, Rt)):
        pts = path(res, cp, R)
        s = [p[0] for p in pts]
        T = [p[1] for p in pts]
        ax.plot(s[:-39], T[:-39], color=col, label=lab)
        ax.plot(s[-40:], T[-40:], color=col, ls=":", lw=1.4)
        for sx, Tx, name in pts:
            if name:
                ax.plot(sx, Tx, "o", ms=6, color=col, mec=ps.SURFACE, mew=1.5)
                ax.annotate(name, (sx, Tx), textcoords="offset points", xytext=(6, -4),
                            color=ps.TEXT2, fontsize=9)
    ax.set_xlabel("Entropy rise  s − s₀  [J/(kg·K)]")
    ax.set_ylabel("Temperature  [K]")
    ax.set_title(f"T–s diagram, M₀ = {M_DES}, h = {H_DES/1000:.1f} km, Tt4 = {RJ43.Tt4:.0f} K")
    ax.legend(loc="upper left")
    ax.text(0.99, 0.02, "2, 4 = total states; 0, 9 = static; dotted = exhaust cooling at P₀ (open cycle)",
            transform=ax.transAxes, ha="right", fontsize=8, color=ps.TEXT2)
    ps.save(fig, FIG / "02_Ts_diagram_ideal_vs_real.png")


# ---------------------------------------------------------------------------
# 3. Loss cascade: how each non-ideality moves the design point (section c/e)
# ---------------------------------------------------------------------------
def loss_cascade():
    steps = [
        ("Ideal cycle", None),
        ("+ real gas (γt, cpt)\n+ fuel mass", dict(pi_d_max=1, mil_spec_recovery=False, pi_b=1, eta_b=1, pi_n=1)),
        ("+ inlet shock loss\n(MIL-E-5007D)", dict(pi_d_max=1, pi_b=1, eta_b=1, pi_n=1)),
        ("+ diffuser friction\nπd,max", dict(pi_b=1, eta_b=1, pi_n=1)),
        ("+ burner Δp  πb", dict(eta_b=1, pi_n=1)),
        ("+ combustion\nefficiency ηb", dict(pi_n=1)),
        ("+ nozzle loss πn\n(= real cycle)", dict()),
    ]
    rows = []
    for name, ov in steps:
        res = ideal_ramjet(M_DES, H_DES) if ov is None else real_ramjet(M_DES, H_DES, **ov)
        rows.append(dict(step=name.replace("\n", " "), specific_thrust=res.specific_thrust,
                         TSFC_mg_per_Ns=res.TSFC_mg_per_Ns, f=res.f, eta_thermal=res.eta_thermal,
                         eta_propulsive=res.eta_propulsive, eta_overall=res.eta_overall, label=name))
    df = pd.DataFrame(rows)
    df.drop(columns="label").to_csv(TAB / "03_loss_cascade.csv", index=False)
    md_table(df.drop(columns="label"), TAB / "03_loss_cascade.md")

    fig, axs = plt.subplots(1, 3, figsize=(12, 4.2), sharey=True)
    y = np.arange(len(df))[::-1]
    for ax, col, lab in zip(axs, ["specific_thrust", "TSFC_mg_per_Ns", "eta_overall"],
                            ["F/ṁ₀ [N·s/kg]", "TSFC [mg/(N·s)]", "η_O"]):
        colors = [ps.IDEAL] + [ps.REAL] * (len(df) - 1)
        ax.barh(y, df[col], color=colors, height=0.6)
        for yy, v in zip(y, df[col]):
            ax.text(v, yy, f" {v:.3g}", va="center", fontsize=8, color=ps.TEXT)
        ax.set_title(lab)
        ax.grid(axis="y", visible=False)
        ax.set_xlim(0, df[col].max() * 1.18)
    axs[0].set_yticks(y)
    axs[0].set_yticklabels(df["label"], fontsize=8)
    fig.suptitle(f"Adding losses one at a time — design point M₀ = {M_DES}, h = {H_DES/1000:.1f} km",
                 fontweight="bold")
    fig.tight_layout()
    ps.save(fig, FIG / "03_loss_cascade.png")


# ---------------------------------------------------------------------------
# 4. Parametric study: M0 x altitude, real cycle (+ ideal)   (section d)
# ---------------------------------------------------------------------------
def parametric():
    real = sweep(MACHS, ALTS_M, "real")
    ideal = sweep(MACHS, ALTS_M, "ideal")
    keep = ["altitude_km", "M0", "f", "specific_thrust", "TSFC_mg_per_Ns", "eta_thermal",
            "eta_propulsive", "eta_overall", "M9", "V9", "pi_d", "valid"]
    real[keep].to_csv(TAB / "04_parametric_real.csv", index=False)
    ideal[keep].to_csv(TAB / "04_parametric_ideal.csv", index=False)

    cols = ps.alt_colors(len(ALTS_M))
    for cyc, df in (("real", real), ("ideal", ideal)):
        fig, axs = plt.subplots(2, 3, figsize=(13, 7.6))
        axs = axs.ravel()
        for ax, (q, lab, sc) in zip(axs, QUANTS):
            for c, h in zip(cols, ALTITUDES_KM):
                d = df[df.altitude_km == h]
                ax.plot(d.M0, d[q] * sc, color=c, label=f"{h} km")
            ax.set_xlabel("Flight Mach number M₀")
            ax.set_ylabel(lab)
        # sixth panel: fuel-air ratio
        for c, h in zip(cols, ALTITUDES_KM):
            d = df[df.altitude_km == h]
            axs[5].plot(d.M0, d.f, color=c, label=f"{h} km")
        axs[5].set_xlabel("Flight Mach number M₀")
        axs[5].set_ylabel("Fuel–air ratio f")
        axs[2].legend(title="Altitude", fontsize=8, title_fontsize=8, loc="lower right")
        axs[1].set_ylim(0, df.TSFC_mg_per_Ns.quantile(0.95) * 1.3)
        fig.suptitle(f"{cyc.capitalize()} ramjet — effect of M₀ and altitude "
                     f"(Tt4 = {RJ43.Tt4:.0f} K)", fontweight="bold")
        fig.tight_layout()
        ps.save(fig, FIG / f"04_parametric_{cyc}.png")

    # ideal vs real at the design altitude and at sea level
    fig, axs = plt.subplots(2, 3, figsize=(13, 7.6))
    axs = axs.ravel()
    for ax, (q, lab, sc) in zip(axs, QUANTS):
        for h, ls in ((0, "--"), (H_DES / 1000, "-")):
            for cyc, col in (("ideal", ps.IDEAL), ("real", ps.REAL)):
                d = sweep(MACHS, [h * 1000], cyc)
                ax.plot(d.M0, d[q] * sc, color=col, ls=ls, label=f"{cyc}, {h:g} km")
        ax.set_xlabel("Flight Mach number M₀")
        ax.set_ylabel(lab)
    axs[1].set_ylim(0, 120)
    axs[0].legend(fontsize=8)
    eta_r = [RJ43.pi_d_max * ram_recovery(M) for M in MACHS]
    axs[5].plot(MACHS, eta_r, color=ps.REAL)
    axs[5].set_xlabel("Flight Mach number M₀")
    axs[5].set_ylabel("Diffuser total-pressure ratio π_d")
    axs[5].set_title("Real-cycle inlet recovery used", fontsize=9)
    fig.suptitle("Ideal vs real cycle", fontweight="bold")
    fig.tight_layout()
    ps.save(fig, FIG / "05_ideal_vs_real_vs_mach.png")
    return real, ideal


# ---------------------------------------------------------------------------
# 5. Optimum M0 vs altitude                                  (section d)
# ---------------------------------------------------------------------------
def optimum_table():
    alts_km = np.arange(0, 31, 1.0)
    rows = []
    for h in alts_km:
        hm = h * 1000
        row = {"altitude_km": h, "T0_K": isa(hm).T,
               "ideal_M_opt_Fm_closed_form": ideal_optimum_mach(isa(hm).T, RJ43.Tt4)}
        for cyc in ("ideal", "real"):
            for obj in ("specific_thrust", "TSFC", "eta_overall"):
                M, v = optimum_mach(hm, obj, cyc, bounds=(0.5, 8.0))
                row[f"{cyc}_M_opt_{obj}"] = M
                row[f"{cyc}_{obj}_at_opt"] = v * (1e6 if obj == "TSFC" else 1)
        rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(TAB / "05_optimum_mach_vs_altitude.csv", index=False)
    md_table(df[df.altitude_km % 5 == 0], TAB / "05_optimum_mach_vs_altitude.md", ".3f")

    fig, ax = plt.subplots(figsize=(6.8, 4.6))
    ax.plot(df.real_M_opt_specific_thrust, df.altitude_km, color=ps.REAL, label="Real: max F/ṁ₀")
    ax.plot(df.ideal_M_opt_specific_thrust, df.altitude_km, color=ps.IDEAL, label="Ideal: max F/ṁ₀")
    ax.plot(df.real_M_opt_TSFC, df.altitude_km, color=ps.REAL, ls="--", label="Real: min TSFC")
    ax.plot(df.ideal_M_opt_TSFC, df.altitude_km, color=ps.IDEAL, ls="--", label="Ideal: min TSFC")
    ax.axvline(M_DES, color=ps.TEXT2, lw=1, ls=":")
    ax.text(M_DES, 30.3, f" RJ43 cruise M₀ = {M_DES}", fontsize=8, color=ps.TEXT2)
    ax.set_xlabel("Optimum flight Mach number")
    ax.set_ylabel("Altitude [km]")
    ax.set_title(f"Optimum M₀ vs altitude (Tt4 = {RJ43.Tt4:.0f} K)")
    ax.legend(fontsize=8, loc="center right")
    ps.save(fig, FIG / "06_optimum_mach_vs_altitude.png")
    return df


# ---------------------------------------------------------------------------
# 6. Carpet / contour maps over the flight envelope            (section d)
# ---------------------------------------------------------------------------
def contours():
    M = np.linspace(1.0, 5.5, 120)
    H = np.linspace(0, 30_000, 61)
    Z = {k: np.full((len(H), len(M)), np.nan) for k in ("specific_thrust", "TSFC", "eta_overall", "thrust")}
    for a, h in enumerate(H):
        for b, m in enumerate(M):
            r = real_ramjet(m, h, capture_area=A0)
            if r.valid:
                Z["specific_thrust"][a, b] = r.specific_thrust
                Z["TSFC"][a, b] = r.TSFC_mg_per_Ns
                Z["eta_overall"][a, b] = r.eta_overall
                Z["thrust"][a, b] = r.thrust / 1e3
    fig, axs = plt.subplots(2, 2, figsize=(12, 8.4))
    specs = [("specific_thrust", "Specific thrust [N·s/kg]", "Blues"),
             ("TSFC", "TSFC [mg/(N·s)]", "Blues_r"),
             ("eta_overall", "Overall efficiency η_O", "Blues"),
             ("thrust", f"Thrust per engine [kN]  (A₀ = {A0} m²)", "Blues")]
    for ax, (k, lab, cmap) in zip(axs.ravel(), specs):
        z = Z[k]
        if k == "thrust":
            levels = [5, 10, 20, 30, 53, 75, 100, 150, 200, 300]
            cs = ax.contourf(M, H / 1000, z, levels=levels, cmap=cmap, extend="both")
            cl = ax.contour(M, H / 1000, z, levels=[53], colors=[ps.IDEAL], linewidths=2)
            ax.clabel(cl, fmt="rated 53 kN", fontsize=8)
        elif k == "TSFC":
            cs = ax.contourf(M, H / 1000, z, levels=np.linspace(50, 110, 13), cmap=cmap, extend="both")
        else:
            cs = ax.contourf(M, H / 1000, z, levels=12, cmap=cmap)
        ax.contour(cs, colors="white", linewidths=0.4)
        fig.colorbar(cs, ax=ax, label=lab)
        ax.plot(M_DES, H_DES / 1000, "*", ms=13, color=ps.IDEAL, mec="white")
        ax.set_xlabel("Flight Mach number M₀")
        ax.set_ylabel("Altitude [km]")
        ax.set_title(lab)
        ax.grid(False)
    fig.suptitle("Real RJ43 cycle over the flight envelope (★ = Bomarc cruise point)", fontweight="bold")
    fig.tight_layout()
    ps.save(fig, FIG / "07_envelope_contours.png")


# ---------------------------------------------------------------------------
# 7. Sensitivity (tornado) of the real cycle at the design point (section d/e)
# ---------------------------------------------------------------------------
def sensitivity():
    base = real_ramjet(M_DES, H_DES)
    params = [  # name, field, low, high
        ("Diffuser πd,max  0.90 – 1.00", "pi_d_max", 0.90, 1.00),
        ("Burner πb  0.90 – 1.00", "pi_b", 0.90, 1.00),
        ("Combustion ηb  0.90 – 1.00", "eta_b", 0.90, 1.00),
        ("Nozzle πn  0.92 – 1.00", "pi_n", 0.92, 1.00),
        ("Tt4  1800 – 2200 K", "Tt4", 1800.0, 2200.0),
        ("γ_t  1.28 – 1.33", "gamma_t", 1.28, 1.33),
        ("Nozzle P0/P9  0.8 – 1.2", "P0_over_P9", 0.8, 1.2),
    ]
    rows = []
    for name, field, lo, hi in params:
        vals = {}
        for tag, v in (("low", lo), ("high", hi)):
            if field == "Tt4":
                r = real_ramjet(M_DES, H_DES, Tt4=v)
            elif field == "gamma_t":
                Rt = (RJ43.gamma_t - 1) / RJ43.gamma_t * RJ43.cp_t
                r = real_ramjet(M_DES, H_DES, gamma_t=v, cp_t=v * Rt / (v - 1))
            else:
                r = real_ramjet(M_DES, H_DES, **{field: v})
            vals[tag] = r
        rows.append(dict(parameter=name,
                         Fm_low=vals["low"].specific_thrust, Fm_high=vals["high"].specific_thrust,
                         TSFC_low=vals["low"].TSFC_mg_per_Ns, TSFC_high=vals["high"].TSFC_mg_per_Ns,
                         etaO_low=vals["low"].eta_overall, etaO_high=vals["high"].eta_overall))
    df = pd.DataFrame(rows)
    df.to_csv(TAB / "06_sensitivity_design_point.csv", index=False)
    md_table(df, TAB / "06_sensitivity_design_point.md")

    fig, axs = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, (lo, hi, b, lab) in zip(axs, [("Fm_low", "Fm_high", base.specific_thrust, "Specific thrust change [%]"),
                                          ("TSFC_low", "TSFC_high", base.TSFC_mg_per_Ns, "TSFC change [%]")]):
        d = df.copy()
        d["lo"] = (d[lo] / b - 1) * 100
        d["hi"] = (d[hi] / b - 1) * 100
        d["span"] = (d.hi - d.lo).abs()
        d = d.sort_values("span")
        y = np.arange(len(d))
        ax.barh(y, d.lo, color=ps.IDEAL, height=0.6, label="low value")
        ax.barh(y, d.hi, color=ps.REAL, height=0.6, label="high value")
        ax.axvline(0, color=ps.TEXT, lw=0.8)
        ax.set_yticks(y)
        ax.set_yticklabels(d.parameter, fontsize=8)
        ax.set_xlabel(lab)
        ax.grid(axis="y", visible=False)
    axs[0].legend(fontsize=8, loc="lower right")
    fig.suptitle(f"Sensitivity of the real cycle at M₀ = {M_DES}, h = {H_DES/1000:.1f} km "
                 f"(base F/ṁ₀ = {base.specific_thrust:.0f} N·s/kg, TSFC = {base.TSFC_mg_per_Ns:.1f} mg/N·s)",
                 fontweight="bold", fontsize=10)
    fig.tight_layout()
    ps.save(fig, FIG / "08_sensitivity_tornado.png")


# ---------------------------------------------------------------------------
# 8. Engine-level thrust check against the published rating   (section a/e)
# ---------------------------------------------------------------------------
def thrust_check():
    H = np.linspace(0, 30_000, 301)
    F = np.array([real_ramjet(M_DES, h, capture_area=A0).thrust for h in H]) / 1e3
    h53 = float(np.interp(-RJ43.rated_thrust_N / 1e3, -F, H))
    A_needed = RJ43.rated_thrust_N / (real_ramjet(M_DES, H_DES).specific_thrust
                                      * isa(H_DES).rho * M_DES * isa(H_DES).a)
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    ax.plot(F, H / 1000, color=ps.REAL, label=f"Real cycle, M₀ = {M_DES}, A₀ = {A0} m²")
    ax.axvline(RJ43.rated_thrust_N / 1e3, color=ps.IDEAL, ls="--", lw=1.4, label="Published rating 53 kN")
    ax.plot(RJ43.rated_thrust_N / 1e3, h53 / 1000, "o", color=ps.IDEAL, mec="white", ms=8)
    ax.annotate(f"{h53/1000:.1f} km", (RJ43.rated_thrust_N / 1e3, h53 / 1000),
                xytext=(8, 4), textcoords="offset points", fontsize=9)
    ax.set_xscale("log")
    ax.set_xlabel("Thrust per engine [kN]")
    ax.set_ylabel("Altitude [km]")
    ax.set_title("Thrust lapse with altitude")
    ax.legend(fontsize=8)
    ps.save(fig, FIG / "09_thrust_vs_altitude.png")
    pd.DataFrame([dict(capture_area_assumed_m2=A0, altitude_where_53kN_km=h53 / 1000,
                       capture_area_for_53kN_at_design_alt_m2=A_needed,
                       frontal_area_m2=math.pi * RJ43.outer_diameter_m ** 2 / 4)]
                 ).to_csv(TAB / "07_thrust_check.csv", index=False)


def main():
    i, r = design_point()
    print("[1] design point table")
    ts_diagram(i, r); print("[2] T-s diagram")
    loss_cascade(); print("[3] loss cascade")
    parametric(); print("[4] parametric sweeps")
    opt = optimum_table(); print("[5] optimum Mach")
    contours(); print("[6] envelope contours")
    sensitivity(); print("[7] sensitivity tornado")
    thrust_check(); print("[8] thrust check")
    print("\nDesign point (real): F/m = %.1f N s/kg, TSFC = %.2f mg/N s, eta_O = %.3f"
          % (r.specific_thrust, r.TSFC_mg_per_Ns, r.eta_overall))
    print(opt[opt.altitude_km % 5 == 0][["altitude_km", "real_M_opt_specific_thrust",
                                          "real_M_opt_TSFC", "real_M_opt_eta_overall"]].to_string(index=False))
    print(f"\nAll outputs in {ROOT / 'results'}")


if __name__ == "__main__":
    main()
