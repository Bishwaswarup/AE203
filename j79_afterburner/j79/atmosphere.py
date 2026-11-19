"""International Standard Atmosphere (ISA / US Standard Atmosphere 1976), 0-86 km.

Geopotential-altitude layer model. Input is geometric altitude in metres.
Returns static temperature [K], static pressure [Pa], density [kg/m^3] and
speed of sound [m/s] (computed with gamma = 1.4, R = 287.05 J/kg/K).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

R_AIR = 287.05287      # J/(kg K)
G0 = 9.80665           # m/s^2
R_EARTH = 6_356_766.0  # m (value used by US Std Atm 1976 for geopotential)

# (base geopotential altitude [m], base temperature [K], lapse rate [K/m])
_LAYERS = [
    (0.0,      288.15, -0.0065),
    (11_000.0, 216.65,  0.0),
    (20_000.0, 216.65,  0.0010),
    (32_000.0, 228.65,  0.0028),
    (47_000.0, 270.65,  0.0),
    (51_000.0, 270.65, -0.0028),
    (71_000.0, 214.65, -0.0020),
    (84_852.0, 186.946, 0.0),
]
P_SL = 101_325.0


def _base_pressures():
    p = [P_SL]
    for i in range(len(_LAYERS) - 1):
        h_b, t_b, lam = _LAYERS[i]
        h_t = _LAYERS[i + 1][0]
        if lam == 0.0:
            p.append(p[-1] * math.exp(-G0 * (h_t - h_b) / (R_AIR * t_b)))
        else:
            t_t = t_b + lam * (h_t - h_b)
            p.append(p[-1] * (t_t / t_b) ** (-G0 / (lam * R_AIR)))
    return p


_P_BASE = _base_pressures()


@dataclass(frozen=True)
class AtmosphereState:
    altitude_m: float
    T: float    # K
    p: float    # Pa
    rho: float  # kg/m^3
    a: float    # m/s


def isa(altitude_m: float, gamma: float = 1.4) -> AtmosphereState:
    """Return ISA conditions at geometric altitude `altitude_m` (0 to 86 km)."""
    if altitude_m < -500 or altitude_m > 86_000:
        raise ValueError("ISA model valid from -0.5 km to 86 km")
    h = R_EARTH * altitude_m / (R_EARTH + altitude_m)  # geopotential altitude
    i = max(k for k, layer in enumerate(_LAYERS) if h >= layer[0] or k == 0)
    h_b, t_b, lam = _LAYERS[i]
    p_b = _P_BASE[i]
    if lam == 0.0:
        T = t_b
        p = p_b * math.exp(-G0 * (h - h_b) / (R_AIR * t_b))
    else:
        T = t_b + lam * (h - h_b)
        p = p_b * (T / t_b) ** (-G0 / (lam * R_AIR))
    rho = p / (R_AIR * T)
    a = math.sqrt(gamma * R_AIR * T)
    return AtmosphereState(altitude_m, T, p, rho, a)
