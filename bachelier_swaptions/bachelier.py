"""The normal (Bachelier) model for interest-rate options.

Assumption: the forward rate F moves like  dF = sigma * dW
i.e. random moves of a fixed typical size sigma (in rate units per sqrt(year)),
regardless of how high or low the rate is. That's why rates desks quote
'normal vol' in basis points, and why the model still works near zero rates.

Prices below are in RATE units (e.g. 0.004 = 40 bp). Multiply by
notional x annuity (or notional x accrual x discount factor) to get dollars.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import norm

from .curve import YieldCurve


def _d(F, K, T, sigma):
    return (F - K) / (sigma * np.sqrt(T))


def call(F, K, T, sigma):
    """Pays max(F_T - K, 0): protection against rates RISING (cap / payer swaption)."""
    sd = sigma * np.sqrt(T)
    d = (F - K) / sd
    return (F - K) * norm.cdf(d) + sd * norm.pdf(d)


def put(F, K, T, sigma):
    """Pays max(K - F_T, 0): protection against rates FALLING (floor / receiver swaption)."""
    sd = sigma * np.sqrt(T)
    d = (F - K) / sd
    return (K - F) * norm.cdf(-d) + sd * norm.pdf(d)


def greeks(F, K, T, sigma, kind="call"):
    """Greeks in rate units.

    delta: change in price per unit change in F       (0..1 for a call)
    gamma: change in delta per unit change in F
    vega : change in price per unit change in sigma
    theta: change in price per year of time passing (negative = loses value)
    """
    sd = sigma * np.sqrt(T)
    d = (F - K) / sd
    pdf = norm.pdf(d)
    delta = norm.cdf(d) if kind == "call" else norm.cdf(d) - 1.0
    return {
        "delta": delta,
        "gamma": pdf / sd,
        "vega": np.sqrt(T) * pdf,
        "theta": -sigma * pdf / (2.0 * np.sqrt(T)),
    }


# ---------- products priced off a curve ----------

def cap_value(curve: YieldCurve, notional, strike, maturity, sigma, freq=1, detail=False):
    """Cap = a strip of caplets, each paying accrual * max(L - K, 0) at period end.

    The first period's rate is already known today, so it is skipped (market convention).
    Returns dollars, plus dollar Greeks per bp if detail=True.
    """
    tau = 1.0 / freq
    starts = np.arange(tau, maturity, tau)
    total = 0.0
    dollars = {"delta_per_bp": 0.0, "gamma_per_bp": 0.0, "vega_per_bp": 0.0, "theta_per_day": 0.0}
    for s in starts:
        e = s + tau
        F = float(curve.forward_rate(s, e))
        scale = notional * tau * float(curve.df(e))
        total += scale * call(F, strike, s, sigma)
        g = greeks(F, strike, s, sigma)
        dollars["delta_per_bp"] += scale * g["delta"] * 1e-4
        dollars["gamma_per_bp"] += scale * g["gamma"] * 1e-8      # change in $delta-per-bp per bp
        dollars["vega_per_bp"] += scale * g["vega"] * 1e-4
        dollars["theta_per_day"] += scale * g["theta"] / 252.0
    return (total, dollars) if detail else total


def swaption_value(curve: YieldCurve, notional, strike, expiry, tenor, sigma, payer=True, detail=False):
    """Right to enter a swap at `strike`, starting at `expiry`, lasting `tenor` years."""
    A = curve.annuity(expiry, expiry + tenor)
    S = curve.par_swap_rate(expiry, expiry + tenor)
    kind = "call" if payer else "put"
    price = (call if payer else put)(S, strike, expiry, sigma)
    total = notional * A * price
    if not detail:
        return total
    g = greeks(S, strike, expiry, sigma, kind)
    scale = notional * A
    return total, {
        "forward_swap_rate": S,
        "annuity": A,
        "delta_per_bp": scale * g["delta"] * 1e-4,
        "gamma_per_bp": scale * g["gamma"] * 1e-8,
        "vega_per_bp": scale * g["vega"] * 1e-4,
        "theta_per_day": scale * g["theta"] / 252.0,
    }
