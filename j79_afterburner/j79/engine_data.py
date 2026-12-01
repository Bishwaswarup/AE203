"""Reference engine: General Electric J79-GE-17 afterburning turbojet (F-4E Phantom II).

Edit this one file to change every result.

Published data (sources in README.md):
  * Single-spool turbojet, 17-stage axial compressor with variable stator vanes
    (first 6 rows variable), 10 cannular combustion liners, 3-stage turbine,
    afterburner with variable-area convergent-divergent exhaust nozzle.
  * Overall pressure ratio 13.5, air mass flow 170 lb/s (77.1 kg/s).
  * Turbine inlet temperature ~1210 K (1710 F).
  * Sea-level static thrust: 11,905 lbf (52.9 kN) dry (military),
    17,820-17,900 lbf (79.3-79.6 kN) with afterburner.
  * SFC: 0.85 lb/(lbf h) dry, 1.965 lb/(lbf h) with afterburner.
  * Length 208.7 in (5.30 m), diameter 39.1 in (0.99 m), dry weight 3,850 lb (1,750 kg).

Values marked ASSUMED are component figures of merit chosen by the group
(typical of a 1950s-60s turbojet, Mattingly "Elements of Propulsion" table 6.2),
because GE does not publish them. They match the hand calculation in the report.
"""
from dataclasses import dataclass

LBF = 4.448222          # N
LBM = 0.45359237        # kg
SFC_IMP_TO_SI = LBM / (3600.0 * LBF)   # lb/(lbf h) -> kg/(N s)


@dataclass(frozen=True)
class EngineData:
    name: str = "General Electric J79-GE-17"

    # ---- published -----------------------------------------------------------
    pi_c: float = 13.5                     # compressor pressure ratio
    mdot_air: float = 170 * LBM            # kg/s, sea-level static
    Tt4: float = 1210.0                    # K, turbine inlet temperature
    thrust_dry_N: float = 11_905 * LBF     # SLS, military (no afterburner)
    thrust_ab_N: float = 17_820 * LBF      # SLS, maximum afterburner
    sfc_dry: float = 0.85 * SFC_IMP_TO_SI  # kg/(N s)
    sfc_ab: float = 1.965 * SFC_IMP_TO_SI  # kg/(N s)
    length_m: float = 5.30
    diameter_m: float = 0.99
    dry_mass_kg: float = 1750.0

    # ---- fuel (JP-4 / JP-5) ---------------------------------------------------
    Q_v: float = 43_100e3                  # J/kg, lower heating value

    # ---- afterburner exit temperature (design value, task variable) ----------
    Tt7: float = 1950.0                    # K, design value (group's choice); calibration in run_analysis.py

    # ---- gas properties --------------------------------------------------------
    gamma_a: float = 1.40                  # air: intake, compressor
    cp_a: float = 1005.0                   # J/(kg K)
    gamma_g: float = 1.33                   # combustion gas: turbine, dry nozzle
    cp_g: float = 1148.0
    gamma_ab: float = 1.30                 # afterburner gas
    cp_ab: float = 1244.0

    # ---- component efficiencies (ASSUMED) -------------------------------------
    eta_d: float = 0.95                    # intake isentropic efficiency (subsonic part)
    mil_spec_shock: bool = True            # add MIL-E-5007D shock loss above M0 = 1
    eta_c: float = 0.85                    # compressor isentropic efficiency
    eta_b: float = 0.98                    # main combustor efficiency
    pi_b: float = 0.96                     # main combustor total-pressure ratio
    eta_m: float = 0.99                    # mechanical (shaft) efficiency
    eta_t: float = 0.89                    # turbine isentropic efficiency
    eta_ab: float = 0.96                   # afterburner combustion efficiency
    pi_ab: float = 0.94                    # afterburner total-pressure ratio (lit)
    pi_ab_dry: float = 1.00                # unlit afterburner duct: loss neglected
    eta_n: float = 0.97                    # nozzle isentropic efficiency
    # nozzle assumed fully expanded (P9 = P0): J79 has a variable C-D nozzle


J79 = EngineData()

# Task 3 sweep: afterburner exit temperature and altitude
TT7_RANGE = (1300.0, 2200.0)               # K
ALTITUDES_KM = [0, 3, 6, 9, 11, 14, 17]    # km (J79/F-4 service ceiling ~18 km)
FLIGHT_MACH = 0.9                          # flight Mach number for the parametric study
