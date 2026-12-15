"""Build a discount curve from par yields.

Simplifications (deliberate, to keep the code readable):
- Treasury par yields are treated as annual-pay par swap rates.
- Par rates are interpolated to every whole year with a smooth, shape-preserving
  cubic (PCHIP: no overshoot between quotes, no kinks), then bootstrapped.
  Straight-line interpolation made the long-end forwards jump at each quote.
- Between nodes, log discount factors are interpolated linearly
  (equivalent to flat forward rates between nodes).
"""
from __future__ import annotations

import numpy as np
from scipy.interpolate import PchipInterpolator


class YieldCurve:
    def __init__(self, maturities, par_yields):
        """maturities in years; par_yields as DECIMALS (0.04 = 4%)."""
        mats = np.asarray(maturities, dtype=float)
        pars = np.asarray(par_yields, dtype=float)
        order = np.argsort(mats)
        self.maturities = mats[order]
        self.par_yields = pars[order]
        self._build()

    def _build(self):
        times, dfs = [0.0], [1.0]
        # short end (< 1y): simple money-market discounting
        for t, y in zip(self.maturities, self.par_yields):
            if t < 1.0:
                times.append(t)
                dfs.append(1.0 / (1.0 + y * t))
        # annual bootstrap: DF_n = (1 - c_n * sum_{i<n} DF_i) / (1 + c_n)
        last = int(np.ceil(self.maturities.max()))
        par_at = PchipInterpolator(self.maturities, self.par_yields, extrapolate=False)
        running_sum = 0.0
        for n in range(1, last + 1):
            # held flat outside the quoted range, as np.interp did before
            c = float(par_at(np.clip(n, self.maturities.min(), self.maturities.max())))
            df_n = (1.0 - c * running_sum) / (1.0 + c)
            times.append(float(n))
            dfs.append(df_n)
            running_sum += df_n
        self._t = np.array(times)
        self._logdf = np.log(np.array(dfs))

    def df(self, t):
        """Discount factor: today's value of $1 paid at time t."""
        t = np.asarray(t, dtype=float)
        return np.exp(np.interp(t, self._t, self._logdf))

    def zero_rate(self, t):
        """Continuously compounded zero rate."""
        t = np.maximum(np.asarray(t, dtype=float), 1e-8)
        return -np.log(self.df(t)) / t

    def forward_rate(self, t1, t2):
        """Simple forward rate between t1 and t2 (what the market 'expects')."""
        return (self.df(t1) / self.df(t2) - 1.0) / (t2 - t1)

    def annuity(self, start, end, freq=1):
        """Sum of discount factors x accrual for fixed payments between start and end."""
        n = int(round((end - start) * freq))
        pay_times = start + np.arange(1, n + 1) / freq
        return float(np.sum(self.df(pay_times)) / freq)

    def par_swap_rate(self, start, end, freq=1):
        """Fixed rate that makes a swap from start to end worth zero."""
        return float((self.df(start) - self.df(end)) / self.annuity(start, end, freq))

    def bumped(self, bp=1.0, shape=None):
        """New curve with par yields shifted by `bp` basis points.

        shape: optional array (same length as maturities) to scale the bump
        per maturity, e.g. a PCA loading.
        """
        shift = np.ones_like(self.par_yields) if shape is None else np.asarray(shape, dtype=float)
        return YieldCurve(self.maturities, self.par_yields + shift * bp * 1e-4)
