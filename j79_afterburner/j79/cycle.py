"""Ideal and real cycle analysis of a single-spool afterburning turbojet.

Stations:  0 free stream | 2 compressor face | 3 compressor exit | 4 turbine inlet
           5 turbine exit | 7 afterburner exit | 9 nozzle exit

Real cycle = the group's hand-derived equations (docs/equations.pdf), i.e.
component isentropic efficiencies eta_d, eta_c, eta_t, eta_n, combustion
efficiencies eta_b, eta_ab, pressure-loss factors pi_b, pi_ab, mechanical
efficiency eta_m, separate cp/gamma for air, combustion gas and afterburner
gas, fuel mass carried through, fully expanded nozzle.

Ideal cycle = Mattingly sec. 5.6 ideal afterburning turbojet: all efficiencies
and pressure ratios of components = 1, one perfect gas, f << 1.

On-design (parametric) analysis: pi_c, Tt4 (and Tt7) are held fixed at every
flight condition, as in EngineSimU "design" mode.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict, field

from .atmosphere import isa
from .engine_data import EngineData, J79

NaN = float("nan")
P_STD, T_STD = 101_325.0, 288.15


def ram_recovery(M0: float) -> float:
    """MIL-E-5007D shock-loss factor for supersonic intakes."""
    if M0 <= 1.0:
        return 1.0
    if M0 < 5.0:
        return 1.0 - 0.075 * (M0 - 1.0) ** 1.35
    return 800.0 / (M0 ** 4 + 935.0)


@dataclass
class Result:
    cycle: str
    afterburner: bool
    M0: float
    altitude_m: float
    valid: bool = True
    T0: float = NaN
    P0: float = NaN
    V0: float = NaN
    f_b: float = NaN
    f_ab: float = NaN
    f: float = NaN                  # total fuel-air ratio
    V9: float = NaN
    T9: float = NaN
    M9: float = NaN
    specific_thrust: float = NaN    # F / mdot_air  [N s/kg]
    TSFC: float = NaN               # kg/(N s)
    eta_thermal: float = NaN
    eta_propulsive: float = NaN
    eta_overall: float = NaN
    mdot_air: float = NaN           # kg/s (constant corrected flow scaling)
    thrust: float = NaN             # N
    fuel_flow: float = NaN          # kg/s
    st: dict = field(default_factory=dict)   # station totals: {"Tt3": .., "Pt3": ..}

    @property
    def TSFC_mg(self) -> float:
        return self.TSFC * 1e6

    @property
    def TSFC_imp(self) -> float:
        """lb/(lbf h)"""
        return self.TSFC * 3600.0 * 4.448222 / 0.45359237

    def row(self) -> dict:
        d = {k: v for k, v in asdict(self).items() if k != "st"}
        d.update(self.st)
        d["TSFC_mg_per_Ns"] = self.TSFC_mg
        d["TSFC_lb_per_lbf_h"] = self.TSFC_imp
        return d


def _efficiencies(res: Result, Q: float) -> None:
    f, V9, V0 = res.f, res.V9, res.V0
    res.specific_thrust = (1.0 + f) * V9 - V0
    res.TSFC = f / res.specific_thrust
    dKE = (1.0 + f) * V9 ** 2 - V0 ** 2
    res.eta_thermal = dKE / (2.0 * f * Q)
    res.eta_propulsive = 2.0 * res.specific_thrust * V0 / dKE
    res.eta_overall = res.eta_thermal * res.eta_propulsive


def _size(res: Result, eng: EngineData) -> None:
    """Absolute flow from constant corrected mass flow: mdot*sqrt(Tt2/Tstd)/(Pt2/Pstd) = const."""
    res.mdot_air = eng.mdot_air * (res.st["Pt2"] / P_STD) / math.sqrt(res.st["Tt2"] / T_STD)
    res.thrust = res.specific_thrust * res.mdot_air
    res.fuel_flow = res.f * res.mdot_air


def real_cycle(M0: float, altitude_m: float, Tt7: float | None = None, afterburner: bool = True,
               eng: EngineData = J79, **overrides) -> Result:
    if overrides:
        eng = EngineData(**{**asdict(eng), **overrides})
    Tt7 = eng.Tt7 if Tt7 is None else Tt7
    res = Result("real", afterburner, M0, altitude_m)
    ga, cpa, gg, cpg, gab, cpab = eng.gamma_a, eng.cp_a, eng.gamma_g, eng.cp_g, eng.gamma_ab, eng.cp_ab
    Ra = (ga - 1) / ga * cpa
    atm = isa(altitude_m)
    T0, P0 = atm.T, atm.p
    a0 = math.sqrt(ga * Ra * T0)
    V0 = M0 * a0
    res.T0, res.P0, res.V0 = T0, P0, V0

    # 0 -> 2  intake:  eta_d = [(P02/P0)^((g-1)/g) - 1] / [(g-1)/2 M0^2]
    ram = 0.5 * (ga - 1) * M0 ** 2
    Tt2 = T0 * (1 + ram)
    Pt2 = P0 * (1 + eng.eta_d * ram) ** (ga / (ga - 1))
    if eng.mil_spec_shock:
        Pt2 *= ram_recovery(M0)

    # 2 -> 3  compressor:  eta_c = [pi_c^((g-1)/g) - 1] / (T03/T02 - 1)
    Tt3 = Tt2 * (1 + (eng.pi_c ** ((ga - 1) / ga) - 1) / eng.eta_c)
    Pt3 = eng.pi_c * Pt2

    # 3 -> 4  combustor
    if eng.Tt4 <= Tt3:
        res.valid = False
        return res
    f_b = (cpg * eng.Tt4 - cpa * Tt3) / (eng.eta_b * eng.Q_v - cpg * eng.Tt4)
    Pt4 = eng.pi_b * Pt3

    # 4 -> 5  turbine: work balance with eta_m, then eta_t gives the pressure ratio
    Tt5 = eng.Tt4 - cpa * (Tt3 - Tt2) / (eng.eta_m * (1 + f_b) * cpg)
    arg = 1 - (1 - Tt5 / eng.Tt4) / eng.eta_t
    if Tt5 <= 0 or arg <= 0:
        res.valid = False
        return res
    Pt5 = Pt4 * arg ** (gg / (gg - 1))

    # 5 -> 7  afterburner
    if afterburner:
        if Tt7 <= Tt5:
            res.valid = False
            return res
        f_ab = (1 + f_b) * (cpab * Tt7 - cpg * Tt5) / (eng.eta_ab * eng.Q_v - cpab * Tt7)
        Pt7 = eng.pi_ab * Pt5
        gn, cpn = gab, cpab
    else:
        f_ab, Tt7 = 0.0, Tt5
        Pt7 = eng.pi_ab_dry * Pt5
        gn, cpn = gg, cpg

    # 7 -> 9  nozzle, fully expanded:  eta_n = (1 - T9/T07) / [1 - (P0/P07)^((g-1)/g)]
    if Pt7 <= P0:
        res.valid = False
        return res
    T9 = Tt7 * (1 - eng.eta_n * (1 - (P0 / Pt7) ** ((gn - 1) / gn)))
    V9 = math.sqrt(2 * cpn * (Tt7 - T9))
    Rn = (gn - 1) / gn * cpn

    res.f_b, res.f_ab, res.f = f_b, f_ab, f_b + f_ab
    res.V9, res.T9, res.M9 = V9, T9, V9 / math.sqrt(gn * Rn * T9)
    res.st = dict(Tt0=Tt2, Pt0=P0 * (1 + ram) ** (ga / (ga - 1)), Tt2=Tt2, Pt2=Pt2, Tt3=Tt3, Pt3=Pt3,
                  Tt4=eng.Tt4, Pt4=Pt4, Tt5=Tt5, Pt5=Pt5, Tt7=Tt7, Pt7=Pt7, P9=P0)
    _efficiencies(res, eng.Q_v)
    if res.specific_thrust <= 0:
        res.valid = False
        return res
    _size(res, eng)
    return res


def ideal_cycle(M0: float, altitude_m: float, Tt7: float | None = None, afterburner: bool = True,
                eng: EngineData = J79, **overrides) -> Result:
    """Ideal afterburning turbojet (Mattingly sec. 5.6). One gas: gamma_a, cp_a."""
    if overrides:
        eng = EngineData(**{**asdict(eng), **overrides})
    Tt7 = eng.Tt7 if Tt7 is None else Tt7
    res = Result("ideal", afterburner, M0, altitude_m)
    g, cp = eng.gamma_a, eng.cp_a
    R = (g - 1) / g * cp
    e = (g - 1) / g
    atm = isa(altitude_m)
    T0, P0 = atm.T, atm.p
    a0 = math.sqrt(g * R * T0)
    V0 = M0 * a0
    res.T0, res.P0, res.V0 = T0, P0, V0

    tau_r = 1 + 0.5 * (g - 1) * M0 ** 2
    pi_r = tau_r ** (1 / e)
    tau_c = eng.pi_c ** e
    tau_lam = eng.Tt4 / T0
    if tau_lam <= tau_r * tau_c:
        res.valid = False
        return res
    tau_t = 1 - tau_r * (tau_c - 1) / tau_lam
    pi_t = tau_t ** (1 / e)
    Tt2, Tt3, Tt5 = T0 * tau_r, T0 * tau_r * tau_c, eng.Tt4 * tau_t
    Pt2 = P0 * pi_r
    Pt3 = Pt2 * eng.pi_c
    Pt5 = Pt3 * pi_t
    if afterburner:
        if Tt7 <= Tt5:
            res.valid = False
            return res
    else:
        Tt7 = Tt5
    Pt7 = Pt5
    T9 = Tt7 / (Pt7 / P0) ** e
    V9 = math.sqrt(2 * cp * (Tt7 - T9))
    res.f_b = cp * (eng.Tt4 - Tt3) / eng.Q_v
    res.f_ab = cp * (Tt7 - Tt5) / eng.Q_v
    res.f = res.f_b + res.f_ab
    res.V9, res.T9, res.M9 = V9, T9, V9 / math.sqrt(g * R * T9)
    res.st = dict(Tt0=Tt2, Pt0=Pt2, Tt2=Tt2, Pt2=Pt2, Tt3=Tt3, Pt3=Pt3, Tt4=eng.Tt4, Pt4=Pt3,
                  Tt5=Tt5, Pt5=Pt5, Tt7=Tt7, Pt7=Pt7, P9=P0)
    # ideal: f << 1, so the exhaust mass flow equals the air mass flow
    res.specific_thrust = V9 - V0
    res.TSFC = res.f / res.specific_thrust
    res.eta_thermal = (V9 ** 2 - V0 ** 2) / (2 * res.f * eng.Q_v)
    res.eta_propulsive = 2 * V0 / (V9 + V0)
    res.eta_overall = res.eta_thermal * res.eta_propulsive
    _size(res, eng)
    return res


def calibrate_Tt7(eng: EngineData = J79, target_N: float | None = None) -> float:
    """Afterburner exit temperature that reproduces the published SLS max thrust."""
    target = (eng.thrust_ab_N if target_N is None else target_N) / eng.mdot_air
    lo, hi = 1000.0, 2600.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        r = real_cycle(0.0, 0.0, Tt7=mid, eng=eng)
        if not r.valid or r.specific_thrust < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)
