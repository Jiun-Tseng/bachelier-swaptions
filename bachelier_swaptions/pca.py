"""PCA on daily yield-curve changes: level, slope, curvature.

Same math as ancestry PCA in genetics: find the few directions that
explain most of the variation. On yield curves, three factors usually
explain the vast majority of daily moves.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

NAMES = ["Level", "Slope", "Curvature"]


def curve_pca(history_pct: pd.DataFrame, n_components: int = 3):
    """history_pct: daily par yields in percent (columns = maturities).

    Returns dict with:
      loadings   DataFrame (maturity x factor): shape of each factor, unit length
      explained  share of variance explained by each factor
      daily_std_bp  typical daily size of each factor's move, in bp
    """
    changes_bp = history_pct.diff().dropna() * 100.0
    X = changes_bp.values - changes_bp.values.mean(axis=0)
    cov = np.cov(X, rowvar=False)
    eigvals, eigvecs = np.linalg.eigh(cov)
    order = np.argsort(eigvals)[::-1]
    eigvals, eigvecs = eigvals[order], eigvecs[:, order]

    mats = np.array(history_pct.columns, dtype=float)
    vecs = eigvecs[:, :n_components].copy()
    # make signs readable: level up, slope steeper (long end up), curvature belly up
    if vecs[:, 0].sum() < 0:
        vecs[:, 0] *= -1
    if n_components > 1 and vecs[-1, 1] - vecs[0, 1] < 0:
        vecs[:, 1] *= -1
    if n_components > 2:
        belly = (mats >= 3) & (mats <= 10)
        if vecs[belly, 2].mean() < vecs[~belly, 2].mean():
            vecs[:, 2] *= -1

    names = NAMES[:n_components] + [f"PC{i+1}" for i in range(3, n_components)]
    loadings = pd.DataFrame(vecs, index=mats, columns=names)
    explained = pd.Series(eigvals[:n_components] / eigvals.sum(), index=names)
    daily_std = pd.Series(np.sqrt(eigvals[:n_components]), index=names)
    return {"loadings": loadings, "explained": explained, "daily_std_bp": daily_std}


def factor_exposure(value_fn, curve, loadings: pd.DataFrame, daily_std_bp: pd.Series):
    """Dollar change in a position for a typical (1 standard deviation) daily move of each factor.

    value_fn: function(curve) -> dollars
    """
    base = value_fn(curve)
    out = {}
    for name in loadings.columns:
        shape = loadings[name].reindex(curve.maturities).values
        bumped = curve.bumped(bp=float(daily_std_bp[name]), shape=shape)
        out[name] = value_fn(bumped) - base
    return pd.Series(out)
