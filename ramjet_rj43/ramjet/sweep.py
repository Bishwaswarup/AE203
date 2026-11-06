"""Parametric sweeps and optimum-Mach search."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

from .cycle import ideal_ramjet, real_ramjet
from .engine_data import RJ43, EngineData

FUNCS = {"ideal": ideal_ramjet, "real": real_ramjet}


def sweep(machs, altitudes_m, cycle: str = "real", eng: EngineData = RJ43, **kw) -> pd.DataFrame:
    fn = FUNCS[cycle]
    rows = [fn(float(M), float(h), eng, **kw).as_dict() for h in altitudes_m for M in machs]
    df = pd.DataFrame(rows)
    df["altitude_km"] = df["altitude_m"] / 1000.0
    return df


def optimum_mach(altitude_m: float, objective: str = "specific_thrust", cycle: str = "real",
                 eng: EngineData = RJ43, bounds=(0.5, 7.0), **kw) -> tuple[float, float]:
    """Mach number that maximises `objective` (or minimises it for TSFC).

    Returns (M0_opt, value_at_opt). A coarse grid brackets the peak, then a
    bounded Brent search refines it.
    """
    fn = FUNCS[cycle]
    sign = 1.0 if objective == "TSFC" else -1.0

    def g(M):
        r = fn(M, altitude_m, eng, **kw)
        v = getattr(r, objective)
        return 1e30 if (not r.valid or not np.isfinite(v)) else sign * v

    grid = np.linspace(*bounds, 400)
    vals = np.array([g(M) for M in grid])
    k = int(np.argmin(vals))
    lo, hi = grid[max(k - 1, 0)], grid[min(k + 1, len(grid) - 1)]
    res = minimize_scalar(g, bounds=(lo, hi), method="bounded", options={"xatol": 1e-5})
    return float(res.x), float(sign * res.fun)
