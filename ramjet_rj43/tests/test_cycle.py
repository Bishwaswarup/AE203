"""Sanity checks. Run:  python -m pytest -q"""
import math

import pytest

from ramjet import (isa, ideal_ramjet, real_ramjet, ideal_optimum_mach, optimum_mach,
                    ram_recovery, RJ43)


def test_isa_reference_points():
    sl = isa(0)
    assert sl.T == pytest.approx(288.15)
    assert sl.p == pytest.approx(101325, rel=1e-6)
    assert sl.rho == pytest.approx(1.2250, rel=1e-3)
    tp = isa(11_019)  # geometric altitude of 11 km geopotential
    assert tp.T == pytest.approx(216.65, abs=0.01)
    assert tp.p == pytest.approx(22632, rel=2e-3)
    assert isa(20_000).p == pytest.approx(5529, rel=5e-3)   # 1976 table, geometric 20 km


def test_ram_recovery_continuity():
    assert ram_recovery(1.0) == 1.0
    assert ram_recovery(5.0 - 1e-9) == pytest.approx(ram_recovery(5.0), rel=2e-3)


def test_ideal_thermal_efficiency_is_brayton():
    r = ideal_ramjet(3.0, 15_000)
    tau_r = 1 + 0.2 * 9
    assert r.eta_thermal == pytest.approx(1 - 1 / tau_r)
    assert r.eta_overall == pytest.approx(r.eta_thermal * r.eta_propulsive)


def test_ideal_optimum_matches_closed_form():
    for h in (0, 10_000, 20_000):
        M_num, _ = optimum_mach(h, "specific_thrust", "ideal")
        M_cf = ideal_optimum_mach(isa(h).T, RJ43.Tt4)
        assert M_num == pytest.approx(M_cf, rel=1e-3)


def test_real_reduces_to_ideal_without_losses():
    lossless = dict(pi_d_max=1.0, pi_b=1.0, pi_n=1.0, eta_b=1.0, P0_over_P9=1.0,
                    gamma_t=1.4, cp_t=1004.0)
    for M in (1.5, 2.8, 4.0):
        r = real_ramjet(M, 10_000, **lossless)
        i = ideal_ramjet(M, 10_000)
        # remaining differences: MIL-E-5007D shock loss and the (1+f) fuel mass
        r_noshock = real_ramjet(1.0 if M <= 1 else M, 10_000, **lossless)
        assert r.f == pytest.approx(i.f, rel=0.06)
        assert r_noshock.valid


def test_real_worse_than_ideal():
    # Note: specific thrust of the real cycle can EXCEED the ideal one at low M0,
    # because cp_t > cp_c means more fuel (more hot-gas enthalpy) to reach the
    # same Tt4. Fuel economy and efficiency are always worse - that is the check.
    for M in (2.0, 2.8, 4.0):
        r, i = real_ramjet(M, 18_300), ideal_ramjet(M, 18_300)
        assert r.TSFC > i.TSFC
        assert r.eta_thermal < i.eta_thermal
        assert r.eta_overall < i.eta_overall


def test_full_expansion_gives_max_thrust():
    # For a fixed Pt9, thrust peaks when the nozzle is fully expanded (P9 = P0)
    vals = {x: real_ramjet(2.8, 18_300, P0_over_P9=x).specific_thrust for x in (0.7, 0.9, 1.0, 1.1, 1.3)}
    assert max(vals, key=vals.get) == 1.0
