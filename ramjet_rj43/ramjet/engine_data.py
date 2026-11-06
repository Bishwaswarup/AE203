"""Chosen engine: Marquardt RJ43 ramjet (sustainer engine of the Boeing CIM-10 Bomarc).

Everything the cycle code needs lives here, so the group can change one file
to re-run all results.

Published data (sources listed in README.md):
  * Two RJ43s were the sustainer engines of the CIM-10 Bomarc SAM; also used
    on the Lockheed AQM-60 Kingfisher target and the D-21 drone (RJ43-MA-20S4).
  * RJ43-MA-3 ~ 51 kN (11,500 lbf);  RJ43-MA-7 / MA-11 ~ 53 kN (12,000 lbf).
  * RJ43-MA-20S4 (D-21): ~ 7.3 kN (1,500 lbf) at 95,000 ft.
  * Thrust-to-weight ratio ~ 40.
  * Bomarc A: speed up to Mach 2.8, ceiling ~ 60,000-65,000 ft.
  * Bomarc B: ceiling up to ~100,000 ft, range 440 mi.

Values marked ASSUMED are typical textbook (Mattingly, "Elements of
Propulsion", ch. 7) component figures of merit, because Marquardt never
published them. Values marked VERIFY are commonly quoted but should be
checked against a primary source before they go in the report.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class EngineData:
    name: str = "Marquardt RJ43-MA-11 ramjet"
    application: str = "Boeing CIM-10B Bomarc (2 x sustainer), AQM-60, D-21 (MA-20S4)"

    # ---- published performance -------------------------------------------------
    rated_thrust_N: float = 53_000.0        # 12,000 lbf (MA-7 / MA-11)
    thrust_to_weight: float = 40.0
    design_mach: float = 2.8                 # Bomarc max cruise speed
    design_altitude_m: float = 18_300.0      # ~60,000 ft Bomarc A ceiling

    # ---- geometry (VERIFY) -----------------------------------------------------
    outer_diameter_m: float = 0.711          # 28 in   (VERIFY)
    length_m: float = 4.3                    # ~14 ft  (VERIFY)
    inlet_capture_area_m2: float = 0.25      # ASSUMED (spike-inlet capture ~ 63% of frontal area)

    # ---- fuel ------------------------------------------------------------------
    fuel: str = "hydrocarbon (Bomarc used 80-octane gasoline / JP-type fuel) (VERIFY)"
    h_PR: float = 42_800e3                   # J/kg, lower heating value

    # ---- burner exit temperature -------------------------------------------------
    Tt4: float = 2000.0                      # K, ASSUMED (typical hydrocarbon ramjet)

    # ---- gas properties ----------------------------------------------------------
    gamma_c: float = 1.40                    # cold section (inlet / diffuser)
    cp_c: float = 1004.0                     # J/kg/K
    gamma_t: float = 1.30                    # hot section (burner / nozzle)
    cp_t: float = 1239.0                     # J/kg/K

    # ---- component figures of merit (ASSUMED, Mattingly ch. 7 typical) ----------
    pi_d_max: float = 0.95                   # diffuser total-pressure ratio (no shock losses)
    pi_b: float = 0.95                       # burner total-pressure ratio
    eta_b: float = 0.96                      # burner (combustion) efficiency
    pi_n: float = 0.96                       # nozzle total-pressure ratio
    P0_over_P9: float = 1.0                  # 1.0 = nozzle fully expanded
    mil_spec_recovery: bool = True           # apply MIL-E-5007D shock-loss factor eta_R(M0)


RJ43 = EngineData()

# Cases the parametric study sweeps over (task 8: M0 and altitude)
MACH_RANGE = (0.5, 6.0)                    # free-stream Mach number
ALTITUDES_KM = [0, 5, 10, 15, 20, 25, 30]  # km
