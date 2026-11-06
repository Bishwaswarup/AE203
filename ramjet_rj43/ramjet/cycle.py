"""Ideal and real (non-ideal) ramjet cycle analysis.

Station numbering (Mattingly / SAE ARP 755):
    0  free stream          2  diffuser exit / burner entry
    4  burner exit          9  nozzle exit

Ideal cycle   : isentropic diffuser and nozzle, no burner pressure loss,
                complete combustion, constant gamma & cp, P9 = P0, f << 1.
Real cycle    : diffuser loss  pi_d = pi_d_max * eta_R(M0)   (MIL-E-5007D),
                burner loss pi_b and efficiency eta_b, nozzle loss pi_n,
                different gamma/cp for cold and hot sections, fuel mass
                added to the exhaust, arbitrary P0/P9.

Reference: J. D. Mattingly, "Elements of Propulsion: Gas Turbines and
Rockets", AIAA, sections 5.3 (ideal ramjet) and 7.3 (real ramjet).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict

from .atmosphere import isa
from .engine_data import EngineData, RJ43

NaN = float("nan")


@dataclass
class CycleResult:
    cycle: str
    M0: float
    altitude_m: float
    T0: float
    P0: float
    V0: float
    f: float                  # fuel-air ratio
    specific_thrust: float    # F / mdot0   [N s/kg]
    TSFC: float               # S = f / (F/mdot0) [kg/s/N]
    eta_thermal: float
    eta_propulsive: float
    eta_overall: float
    V9: float
    M9: float
    T9: float
    Tt0: float
    Pt0: float
    Tt2: float
    Pt2: float
    Tt4: float
    Pt4: float
    Pt9: float
    P9: float
    pi_d: float
    mdot0: float = NaN        # kg/s  (only if a capture area is given)
    thrust: float = NaN       # N
    fuel_flow: float = NaN    # kg/s
    valid: bool = True

    @property
    def TSFC_mg_per_Ns(self) -> float:
        return self.TSFC * 1e6

    @property
    def TSFC_per_hr(self) -> float:
        """TSFC in (kg/h)/N  == (lbm/h)/lbf * 0.10197 ... handy for EngineSim."""
        return self.TSFC * 3600.0

    def as_dict(self) -> dict:
        d = asdict(self)
        d["TSFC_mg_per_Ns"] = self.TSFC_mg_per_Ns
        return d


def ram_recovery(M0: float) -> float:
    """MIL-E-5007D inlet ram-recovery (shock loss) factor eta_R."""
    if M0 <= 1.0:
        return 1.0
    if M0 < 5.0:
        return 1.0 - 0.075 * (M0 - 1.0) ** 1.35
    return 800.0 / (M0 ** 4 + 935.0)


def _invalid(cycle, M0, alt, T0, P0, V0) -> CycleResult:
    return CycleResult(cycle, M0, alt, T0, P0, V0, *([NaN] * 18), valid=False)


def ideal_ramjet(M0: float, altitude_m: float, eng: EngineData = RJ43,
                 Tt4: float | None = None, capture_area: float | None = None) -> CycleResult:
    """Ideal ramjet (Mattingly sec. 5.3). Uses cold-section gamma/cp throughout."""
    Tt4 = eng.Tt4 if Tt4 is None else Tt4
    g, cp = eng.gamma_c, eng.cp_c
    R = (g - 1.0) / g * cp
    atm = isa(altitude_m)
    T0, P0 = atm.T, atm.p
    a0 = math.sqrt(g * R * T0)
    V0 = a0 * M0

    tau_r = 1.0 + 0.5 * (g - 1.0) * M0 ** 2
    pi_r = tau_r ** (g / (g - 1.0))
    tau_lam = Tt4 / T0
    if tau_lam <= tau_r or M0 <= 0:
        return _invalid("ideal", M0, altitude_m, T0, P0, V0)

    f = cp * T0 * (tau_lam - tau_r) / eng.h_PR
    V9_V0 = math.sqrt(tau_lam / tau_r)          # = sqrt(T9/T0) since M9 = M0
    Fm = a0 * M0 * (V9_V0 - 1.0)
    S = f / Fm
    eta_T = 1.0 - 1.0 / tau_r
    eta_P = 2.0 / (V9_V0 + 1.0)
    eta_O = eta_T * eta_P

    Tt0 = T0 * tau_r
    Pt0 = P0 * pi_r
    T9 = T0 * tau_lam / tau_r
    res = CycleResult("ideal", M0, altitude_m, T0, P0, V0, f, Fm, S, eta_T, eta_P, eta_O,
                      V9=V0 * V9_V0, M9=M0, T9=T9,
                      Tt0=Tt0, Pt0=Pt0, Tt2=Tt0, Pt2=Pt0, Tt4=Tt4, Pt4=Pt0, Pt9=Pt0, P9=P0,
                      pi_d=1.0)
    _add_size(res, atm.rho, capture_area)
    return res


def real_ramjet(M0: float, altitude_m: float, eng: EngineData = RJ43,
                Tt4: float | None = None, capture_area: float | None = None,
                **overrides) -> CycleResult:
    """Non-ideal ramjet (Mattingly sec. 7.3).

    Any EngineData field (pi_d_max, pi_b, eta_b, pi_n, P0_over_P9, ...) can be
    overridden by keyword, which is how the sensitivity study works.
    """
    if overrides:
        eng = EngineData(**{**asdict(eng), **overrides})
    Tt4 = eng.Tt4 if Tt4 is None else Tt4
    gc, cpc, gt, cpt = eng.gamma_c, eng.cp_c, eng.gamma_t, eng.cp_t
    Rc = (gc - 1.0) / gc * cpc
    Rt = (gt - 1.0) / gt * cpt
    atm = isa(altitude_m)
    T0, P0 = atm.T, atm.p
    a0 = math.sqrt(gc * Rc * T0)
    V0 = a0 * M0

    # --- free stream / diffuser ---------------------------------------------
    tau_r = 1.0 + 0.5 * (gc - 1.0) * M0 ** 2
    pi_r = tau_r ** (gc / (gc - 1.0))
    eta_R = ram_recovery(M0) if eng.mil_spec_recovery else 1.0
    pi_d = eng.pi_d_max * eta_R

    # --- burner ---------------------------------------------------------------
    tau_lam = cpt * Tt4 / (cpc * T0)
    if tau_lam <= tau_r or M0 <= 0:
        return _invalid("real", M0, altitude_m, T0, P0, V0)
    f = (tau_lam - tau_r) / (eng.eta_b * eng.h_PR / (cpc * T0) - tau_lam)

    # --- nozzle -----------------------------------------------------------------
    Pt9_P9 = eng.P0_over_P9 * pi_r * pi_d * eng.pi_b * eng.pi_n   # (Pt9/P0)(P0/P9)
    x = Pt9_P9 ** ((gt - 1.0) / gt)
    if x <= 1.0:
        return _invalid("real", M0, altitude_m, T0, P0, V0)
    M9 = math.sqrt(2.0 / (gt - 1.0) * (x - 1.0))
    T9_T0 = (Tt4 / T0) / x
    V9_a0 = M9 * math.sqrt(gt * Rt * T9_T0 / (gc * Rc))

    # --- performance -----------------------------------------------------------
    Fm = a0 * ((1.0 + f) * V9_a0 - M0
               + (1.0 + f) * (Rt / Rc) * (T9_T0 / V9_a0) * (1.0 - eng.P0_over_P9) / gc)
    if Fm <= 0:
        return _invalid("real", M0, altitude_m, T0, P0, V0)
    S = f / Fm
    # Efficiencies per kg of air.  Thrust power = Fm*V0; power wasted in the
    # wake = 0.5*(1+f)*(V9-V0)^2.  Their sum is the useful cycle output.
    #   eta_O = Fm*V0 / (f*h_PR)                (standard definition)
    #   eta_P = Fm*V0 / (Fm*V0 + wake loss)     (always <= 1)
    #   eta_T = eta_O / eta_P
    # For f -> 0 and P9 = P0 these reduce exactly to Mattingly's expressions;
    # the textbook form 2*Fm*V0/[(1+f)V9^2 - V0^2] exceeds 1 near zero thrust
    # because it counts the fuel's own kinetic energy as zero.
    V9 = V9_a0 * a0
    P_thrust = Fm * V0
    P_wake = 0.5 * (1.0 + f) * (V9 - V0) ** 2
    eta_O = P_thrust / (f * eng.h_PR)
    eta_P = P_thrust / (P_thrust + P_wake)
    eta_T = eta_O / eta_P

    Tt0 = T0 * tau_r
    Pt0 = P0 * pi_r
    Pt2 = Pt0 * pi_d
    Pt4 = Pt2 * eng.pi_b
    Pt9 = Pt4 * eng.pi_n
    res = CycleResult("real", M0, altitude_m, T0, P0, V0, f, Fm, S, eta_T, eta_P, eta_O,
                      V9=V9_a0 * a0, M9=M9, T9=T9_T0 * T0,
                      Tt0=Tt0, Pt0=Pt0, Tt2=Tt0, Pt2=Pt2, Tt4=Tt4, Pt4=Pt4, Pt9=Pt9,
                      P9=P0 / eng.P0_over_P9, pi_d=pi_d)
    _add_size(res, atm.rho, capture_area)
    return res


def _add_size(res: CycleResult, rho0: float, capture_area: float | None) -> None:
    if capture_area:
        res.mdot0 = rho0 * res.V0 * capture_area
        res.thrust = res.specific_thrust * res.mdot0
        res.fuel_flow = res.f * res.mdot0


def ideal_optimum_mach(T0: float, Tt4: float, gamma: float = 1.4) -> float:
    """Closed form: specific thrust of the ideal ramjet peaks at tau_r = tau_lambda^(1/3)."""
    tau_lam = Tt4 / T0
    return math.sqrt(2.0 / (gamma - 1.0) * (tau_lam ** (1.0 / 3.0) - 1.0))
