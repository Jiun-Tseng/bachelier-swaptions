import numpy as np
import pytest

from bachelier_swaptions import bachelier as b
from bachelier_swaptions.curve import YieldCurve
from bachelier_swaptions.data import synthetic_curve_history
from bachelier_swaptions.hedge_sim import simulate_short_cap
from bachelier_swaptions.pca import curve_pca
from bachelier_swaptions.swap import Swap

MATS = [0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30]


def flat(rate=0.04):
    return YieldCurve(MATS, [rate] * len(MATS))


def test_put_call_parity():
    for F, K in [(0.04, 0.04), (0.05, 0.03), (0.01, 0.02)]:
        assert b.call(F, K, 2, 0.01) - b.put(F, K, 2, 0.01) == pytest.approx(F - K, abs=1e-12)


def test_atm_shortcut():
    # ATM price = sigma*sqrt(T)/sqrt(2*pi) ~= 0.4 * sigma * sqrt(T)
    assert b.call(0.04, 0.04, 1, 0.01) == pytest.approx(0.01 / np.sqrt(2 * np.pi), rel=1e-12)


@pytest.mark.parametrize("F", [0.03, 0.04, 0.052])
def test_greeks_match_finite_differences(F):
    K, T, s, h = 0.04, 1.5, 0.009, 1e-6
    g = b.greeks(F, K, T, s)
    assert g["delta"] == pytest.approx((b.call(F + h, K, T, s) - b.call(F - h, K, T, s)) / (2 * h), rel=1e-5)
    assert g["gamma"] == pytest.approx((b.call(F + h, K, T, s) - 2 * b.call(F, K, T, s) + b.call(F - h, K, T, s)) / h**2, rel=1e-3)
    assert g["vega"] == pytest.approx((b.call(F, K, T, s + h) - b.call(F, K, T, s - h)) / (2 * h), rel=1e-5)
    assert g["theta"] == pytest.approx(-(b.call(F, K, T + h, s) - b.call(F, K, T - h, s)) / (2 * h), rel=1e-4)


def test_curve_reprices_par_yields():
    c = YieldCurve(MATS, [0.043, 0.042, 0.040, 0.038, 0.037, 0.038, 0.039, 0.041, 0.045, 0.046])
    for n, y in [(2, 0.038), (5, 0.038), (10, 0.041), (30, 0.046)]:
        assert c.par_swap_rate(0, n) == pytest.approx(y, abs=1e-10)


def test_par_swap_is_worth_zero_and_payer_gains_when_rates_rise():
    c = flat()
    s = Swap(100e6, c.par_swap_rate(0, 5), 0, 5)
    assert abs(s.value(c)) < 1e-4
    dv01 = s.dv01(c)
    assert dv01 > 0
    # DV01 of a par swap ~ notional x annuity x 1bp
    assert dv01 == pytest.approx(100e6 * c.annuity(0, 5) * 1e-4, rel=0.05)


def test_swaption_delta_matches_bump():
    c = flat()
    K = c.par_swap_rate(1, 6)
    px, g = b.swaption_value(c, 100e6, K, 1, 5, 0.01, detail=True)
    up = b.swaption_value(c.bumped(0.5), 100e6, K, 1, 5, 0.01)
    dn = b.swaption_value(c.bumped(-0.5), 100e6, K, 1, 5, 0.01)
    # The formula's delta holds the annuity fixed; bumping the curve also moves the
    # annuity slightly, so the two differ by a few percent. That gap is real and expected.
    assert (up - dn) == pytest.approx(g["delta_per_bp"], rel=0.05)


def test_pca_recovers_level_first():
    pca = curve_pca(synthetic_curve_history(2000))
    assert pca["explained"].iloc[0] > 0.6
    assert (pca["loadings"]["Level"] > 0).all()


def test_hedged_dealer_keeps_margin_when_vol_is_as_expected():
    pnl = simulate_short_cap(realized_vol=0.01, paths=8000)
    margin = 100e6 * (b.call(0.04, 0.04, 1, 0.011) - b.call(0.04, 0.04, 1, 0.01))
    assert np.mean(pnl) == pytest.approx(margin, rel=0.1)
