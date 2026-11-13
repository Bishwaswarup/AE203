"""Compare our real-cycle code with NASA EngineSimU (ramjet mode).

Step 1  python scripts/enginesim_compare.py make
        -> validation/enginesim_cases.csv : the inputs to type into EngineSim
           (imperial units, as EngineSim shows them) plus OUR predictions,
           with empty columns for EngineSim's answers.
Step 2  Open EngineSimU, choose "Ramjet", Design mode. For every row set:
           Altitude [ft], Airspeed [mph], Inlet pressure recovery (= pi_d),
           Burner max temp Tt4 [deg R], Burner efficiency, Burner pressure ratio,
           Nozzle efficiency (we use pi_n; set the closest EngineSim value),
           Frontal area [ft^2].
        Read off Net thrust [lb], Fuel flow [lb/hr], Airflow [lb/s], TSFC
        [lb/hr/lb] and fill the `es_*` columns.
Step 3  python scripts/enginesim_compare.py plot
        -> results/figures/10_enginesim_comparison.png and an error table.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ramjet import RJ43, real_ramjet, isa, ram_recovery  # noqa: E402
from ramjet import plotstyle as ps  # noqa: E402

CSV = ROOT / "validation" / "enginesim_cases.csv"
FT, LBF, LBM, MPH = 0.3048, 4.448222, 0.45359237, 0.44704
TSFC_SI_TO_IMP = 3600.0 * LBF / LBM / 1.0      # kg/(N s) -> lbm/(lbf h)  (x 35304)

CASES = [(60_000, M) for M in (1.5, 2.0, 2.5, 2.8, 3.2, 3.6, 4.0)] + \
        [(h, 2.8) for h in (0, 20_000, 40_000, 80_000)]


def make():
    A_ft2 = RJ43.inlet_capture_area_m2 / FT ** 2
    rows = []
    for k, (h_ft, M) in enumerate(CASES, 1):
        h = h_ft * FT
        a = isa(h).a
        r = real_ramjet(M, h, capture_area=RJ43.inlet_capture_area_m2)
        rows.append({
            "case": k, "altitude_ft": h_ft, "mach": M,
            "airspeed_mph": round(M * a / MPH, 1),
            "inlet_recovery": round(RJ43.pi_d_max * ram_recovery(M), 4),
            "Tt4_degR": round(RJ43.Tt4 * 1.8, 1),
            "burner_eff": RJ43.eta_b, "burner_pr": RJ43.pi_b, "nozzle_eff": RJ43.pi_n,
            "area_ft2": round(A_ft2, 3),
            "our_thrust_lbf": round(r.thrust / LBF, 1),
            "our_airflow_lbps": round(r.mdot0 / LBM, 2),
            "our_fuelflow_lbph": round(r.fuel_flow / LBM * 3600, 1),
            "our_TSFC_lbphplb": round(r.TSFC * TSFC_SI_TO_IMP, 4),
            "our_Fspec_lbf_s_per_lbm": round(r.specific_thrust / 9.80665, 2),
            "es_thrust_lbf": "", "es_airflow_lbps": "", "es_fuelflow_lbph": "", "es_TSFC_lbphplb": "",
        })
    CSV.parent.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(CSV, index=False)
    print(f"wrote {CSV}  ({len(rows)} cases) - fill the es_* columns from EngineSim")


def plot():
    df = pd.read_csv(CSV)
    df = df.dropna(subset=["es_thrust_lbf", "es_TSFC_lbphplb"])
    if df.empty:
        print("No EngineSim values yet - fill the es_* columns in", CSV)
        return
    df["es_Fspec"] = df.es_thrust_lbf / df.es_airflow_lbps
    for q in ("thrust_lbf", "TSFC_lbphplb"):
        df[f"err_{q}_%"] = (df[f"our_{q}"] / df[f"es_{q}"] - 1) * 100
    out = ROOT / "results" / "tables" / "08_enginesim_comparison.csv"
    df.to_csv(out, index=False)

    fig, axs = plt.subplots(2, 2, figsize=(11, 7.5))
    for row, (sel, x, xl) in enumerate([(df.altitude_ft == 60_000, "mach", "Flight Mach number M₀"),
                                         (df.mach == 2.8, "altitude_ft", "Altitude [ft]")]):
        d = df[sel].sort_values(x)
        for ax, (o, e, yl) in zip(axs[row], [("our_Fspec_lbf_s_per_lbm", "es_Fspec", "Specific thrust [lbf·s/lbm]"),
                                             ("our_TSFC_lbphplb", "es_TSFC_lbphplb", "TSFC [lbm/(lbf·h)]")]):
            ax.plot(d[x], d[o], color=ps.REAL, marker="o", label="Our code (real cycle)")
            ax.plot(d[x], d[e], color=ps.IDEAL, marker="s", ls="--", label="NASA EngineSimU")
            ax.set_xlabel(xl)
            ax.set_ylabel(yl)
    axs[0, 0].legend(fontsize=8)
    fig.suptitle("Code validation against NASA EngineSimU (ramjet)", fontweight="bold")
    fig.tight_layout()
    ps.apply()
    ps.save(fig, ROOT / "results" / "figures" / "10_enginesim_comparison.png")
    print(df[["case", "altitude_ft", "mach", "err_thrust_lbf_%", "err_TSFC_lbphplb_%"]].to_string(index=False))


if __name__ == "__main__":
    {"make": make, "plot": plot}.get(sys.argv[1] if len(sys.argv) > 1 else "make", make)()
