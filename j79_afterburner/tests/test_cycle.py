"""Sanity checks for the J79 cycle code.  Run from j79_afterburner/:  python -m pytest -q"""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from j79 import isa, real_cycle, ideal_cycle, calibrate_Tt7, J79  # noqa: E402

LOSSLESS = dict(eta_d=1, mil_spec_shock=False, eta_c=1, eta_b=1, pi_b=1, eta_m=1, eta_t=1,
                eta_ab=1, pi_ab=1, pi_ab_dry=1, eta_n=1,
                gamma_g=1.4, cp_g=1005.0, gamma_ab=1.4, cp_ab=1005.0)


def test_isa():
    assert isa(0).T == pytest.approx(288.15)
    assert isa(0).p == pytest.approx(101325, rel=1e-6)
    assert isa(11_019).T == pytest.approx(216.65, abs=0.01)


def test_ideal_dry_thermal_efficiency_is_brayton():
    M0, h = 0.9, 11_000
    r = ideal_cycle(M0, h, afterburner=False)
    tau_r = 1 + 0.2 * M0 ** 2
    tau_c = J79.pi_c ** (0.4 / 1.4)
    assert r.eta_thermal == pytest.approx(1 - 1 / (tau_r * tau_c), rel=1e-9)


def test_real_tends_to_ideal_without_losses():
    # remaining difference is only the fuel mass (1+f) and eta_b-free f formula
    for ab in (False, True):
        r = real_cycle(0.9, 11_000, afterburner=ab, **LOSSLESS)
        i = ideal_cycle(0.9, 11_000, afterburner=ab)
        assert r.st["Tt5"] == pytest.approx(i.st["Tt5"], rel=0.02)
        assert r.V9 == pytest.approx(i.V9, rel=0.02)
        assert r.specific_thrust == pytest.approx(i.specific_thrust, rel=0.08)


def test_afterburner_energy_balance():
    r = real_cycle(0.9, 11_000)
    e = J79
    lhs = (1 + r.f_b) * e.cp_g * r.st["Tt5"] + r.f_ab * e.eta_ab * e.Q_v
    rhs = (1 + r.f_b + r.f_ab) * e.cp_ab * r.st["Tt7"]
    assert lhs == pytest.approx(rhs, rel=1e-12)


def test_turbine_drives_compressor():
    r = real_cycle(0.9, 11_000)
    e = J79
    Wc = e.cp_a * (r.st["Tt3"] - r.st["Tt2"])
    Wt = (1 + r.f_b) * e.cp_g * (r.st["Tt4"] - r.st["Tt5"])
    assert Wc / Wt == pytest.approx(e.eta_m, rel=1e-12)


def test_afterburner_trades_fuel_for_thrust():
    dry = real_cycle(0.9, 11_000, afterburner=False)
    wet = real_cycle(0.9, 11_000)
    assert wet.specific_thrust > dry.specific_thrust
    assert wet.TSFC > dry.TSFC
    assert wet.eta_thermal < dry.eta_thermal


def test_matches_published_sea_level_static_data():
    dry = real_cycle(0.0, 0.0, afterburner=False)
    assert dry.thrust == pytest.approx(J79.thrust_dry_N, rel=0.05)
    assert dry.TSFC == pytest.approx(J79.sfc_dry, rel=0.10)
    T7 = calibrate_Tt7()
    wet = real_cycle(0.0, 0.0, Tt7=T7)
    assert wet.thrust == pytest.approx(J79.thrust_ab_N, rel=1e-6)
    assert wet.TSFC == pytest.approx(J79.sfc_ab, rel=0.12)
    assert 1600 < T7 < 2100


def test_real_worse_than_ideal():
    for ab in (False, True):
        r, i = real_cycle(0.9, 11_000, afterburner=ab), ideal_cycle(0.9, 11_000, afterburner=ab)
        assert r.specific_thrust < i.specific_thrust
        assert r.TSFC > i.TSFC
        assert r.eta_overall < i.eta_overall
