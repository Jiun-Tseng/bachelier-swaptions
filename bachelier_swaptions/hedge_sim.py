"""Simulate a dealer selling a cap and delta-hedging it every day.

Story: a company buys rate protection from a bank. The bank charges a bit
above fair value (the margin), then hedges with swaps so it doesn't care
which way rates go. The bank's real risk is how MUCH rates move
(realized volatility) versus what it assumed when pricing.

Toy setup: one payment at expiry, no discounting.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import norm

from .bachelier import call


def simulate_short_cap(
    notional=100e6,
    F0=0.04,
    strike=0.04,
    T=1.0,
    model_vol=0.01,       # vol the trader uses to hedge (100 bp)
    sold_vol=0.011,       # vol used to set the client's price (110 bp)
    realized_vol=0.01,    # how much rates actually move
    steps=252,
    paths=20000,
    seed=7,
    hedge=True,
):
    """Return array of bank P&L (dollars) across simulated paths."""
    rng = np.random.default_rng(seed)
    dt = T / steps
    premium = notional * call(F0, strike, T, sold_vol)
    F = np.full(paths, F0)
    pnl = np.full(paths, premium)
    pos = np.full(paths, norm.cdf((F0 - strike) / (model_vol * np.sqrt(T)))) if hedge else np.zeros(paths)
    for i in range(steps):
        dF = realized_vol * np.sqrt(dt) * rng.standard_normal(paths)
        pnl += pos * notional * dF          # hedge gains when rates rise
        F += dF
        t_left = T - (i + 1) * dt
        if hedge and t_left > 1e-12:
            pos = norm.cdf((F - strike) / (model_vol * np.sqrt(t_left)))
    pnl -= notional * np.maximum(F - strike, 0.0)   # bank pays the client at expiry
    return pnl


def summarize(pnl):
    return {
        "mean": float(np.mean(pnl)),
        "worst_5pct": float(np.percentile(pnl, 5)),
        "best_5pct": float(np.percentile(pnl, 95)),
        "prob_loss": float(np.mean(pnl < 0)),
    }
