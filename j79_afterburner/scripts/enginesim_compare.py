"""Compare our real cycle with NASA EngineSimU (turbojet with afterburner).

1)  python scripts/enginesim_compare.py make
    -> validation/enginesim_cases.csv : inputs to type into EngineSim (imperial
       units) + OUR predictions + empty es_* columns.
2)  EngineSimU: Engine = "Afterburner" (turbojet + afterburner), Design mode.
    For each row set altitude [ft], airspeed [mph], compressor pressure ratio
    and efficiency, burner Tmax (Tt4) [deg R], burner efficiency and pressure
    ratio, turbine efficiency, afterburner Tmax (Tt7) [deg R], afterburner
    efficiency, nozzle efficiency, engine frontal area [ft^2].
    Copy net thrust [lb], airflow [lb/s], fuel flow [lb/hr], TSFC [lb/hr/lb],
    Fn/air, fuel/air and V-exit. EngineSim sizes its own (smaller) engine, so
    compare specific thrust and TSFC rather than thrust.
3)  python scripts/enginesim_compare.py plot
    -> results/figures/10_enginesim_comparison.png + results/tables/08_enginesim_comparison.csv
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from j79 import J79, real_cycle, isa, ram_recovery  # noqa: E402
from j79 import plotstyle as ps  # noqa: E402

CSV = ROOT / "validation" / "enginesim_cases.csv"
FT, LBF, LBM, MPH = 0.3048, 4.448222, 0.45359237, 0.44704
CASES = [(0, 0.0, T) for T in (1400, 1600, 1800, 1950, 2200)] + \
        [(36_089, 0.9, T) for T in (1400, 1600, 1800, 1950, 2200)] + \
        [(h, 0.9, 1950) for h in (0, 10_000, 20_000, 50_000)]


def make():
    rows = []
    for k, (h_ft, M, T7) in enumerate(CASES, 1):
        h = h_ft * FT
        r = real_cycle(M, h, Tt7=T7)
        rows.append({
            "case": k, "altitude_ft": h_ft, "mach": M, "airspeed_mph": round(M * isa(h).a / MPH, 1),
            "pi_c": J79.pi_c, "eta_c": J79.eta_c, "Tt4_degR": round(J79.Tt4 * 1.8, 1),
            "eta_b": J79.eta_b, "pi_b": J79.pi_b, "eta_t": J79.eta_t, "Tt7_degR": round(T7 * 1.8, 1),
            "eta_ab": J79.eta_ab, "eta_n": J79.eta_n,
            "inlet_recovery": round(ram_recovery(M) * (1 + J79.eta_d * 0.2 * M * M) ** 3.5 / (1 + 0.2 * M * M) ** 3.5, 4),
            "frontal_area_ft2": round(math.pi * J79.diameter_m ** 2 / 4 / FT ** 2, 2),
            "our_thrust_lbf": round(r.thrust / LBF, 0), "our_airflow_lbps": round(r.mdot_air / LBM, 1),
            "our_fuelflow_lbph": round(r.fuel_flow / LBM * 3600, 0), "our_TSFC_lbphplb": round(r.TSFC_imp, 3),
            "our_Fspec_lbf_s_per_lbm": round(r.specific_thrust / 9.80665, 2),
            "es_thrust_lbf": "", "es_airflow_lbps": "", "es_fuelflow_lbph": "", "es_TSFC_lbphplb": "",
        })
    CSV.parent.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(CSV, index=False)
    print(f"wrote {CSV} ({len(rows)} cases)")


def plot():
    df = pd.read_csv(CSV)
    if "es_TSFC_lbphplb" not in df or df.es_TSFC_lbphplb.isna().all():
        print("No EngineSim values yet - fill the es_* columns in", CSV)
        return
    df = df.dropna(subset=["es_thrust_lbf", "es_TSFC_lbphplb"])
    if df.empty:
        print("No EngineSim values yet - fill the es_* columns in", CSV)
        return
    df["es_Fspec"] = df.es_thrust_lbf / df.es_airflow_lbps
    df["err_Fspec_%"] = (df.our_Fspec_lbf_s_per_lbm / df.es_Fspec - 1) * 100
    df["err_TSFC_%"] = (df.our_TSFC_lbphplb / df.es_TSFC_lbphplb - 1) * 100
    df.to_csv(ROOT / "results" / "tables" / "08_enginesim_comparison.csv", index=False)
    ps.apply()
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
    for (h, M), mk in (((0, 0.0), "o"), ((36_089, 0.9), "s")):
        d = df[(df.altitude_ft == h) & (df.mach == M) & df.Tt7_degR.ne(0)].sort_values("Tt7_degR")
        if d.empty:
            continue
        T7 = d.Tt7_degR / 1.8
        axs[0].plot(T7, d.our_Fspec_lbf_s_per_lbm, color=ps.REAL, marker=mk, label=f"code, {h} ft M{M}")
        axs[0].plot(T7, d.es_Fspec, color=ps.IDEAL, marker=mk, ls="--", label=f"EngineSim, {h} ft M{M}")
        axs[1].plot(T7, d.our_TSFC_lbphplb, color=ps.REAL, marker=mk)
        axs[1].plot(T7, d.es_TSFC_lbphplb, color=ps.IDEAL, marker=mk, ls="--")
    axs[0].set_ylabel("Specific thrust [lbf·s/lbm]")
    axs[1].set_ylabel("TSFC [lb/(lbf·h)]")
    for ax in axs:
        ax.set_xlabel("Tt7 [K]")
    axs[0].legend(fontsize=7)
    fig.suptitle("Code vs NASA EngineSimU (turbojet + afterburner)", fontweight="bold")
    fig.tight_layout()
    ps.save(fig, ROOT / "results" / "figures" / "10_enginesim_comparison.png")
    print(df[["case", "altitude_ft", "mach", "Tt7_degR", "our_Fspec_lbf_s_per_lbm", "es_Fspec",
              "err_Fspec_%", "our_TSFC_lbphplb", "es_TSFC_lbphplb", "err_TSFC_%"]].to_string(index=False))


if __name__ == "__main__":
    {"make": make, "plot": plot}.get(sys.argv[1] if len(sys.argv) > 1 else "make", make)()
