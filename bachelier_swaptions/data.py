"""Load US Treasury par yields from FRED (free, no API key needed).

Each FRED series is one point on the curve, e.g. DGS10 = 10-year yield, in percent.
Downloads are cached in data/ so repeated runs don't hit the network.
A synthetic history is also available for offline testing (clearly labeled).
"""
from __future__ import annotations

import io
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

# maturity in years -> FRED series id
SERIES = {
    0.25: "DGS3MO",
    0.5: "DGS6MO",
    1.0: "DGS1",
    2.0: "DGS2",
    3.0: "DGS3",
    5.0: "DGS5",
    7.0: "DGS7",
    10.0: "DGS10",
    20.0: "DGS20",
    30.0: "DGS30",
}

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def fetch_fred(series_id: str, start: str = "2015-01-01", refresh: bool = False) -> pd.Series:
    """Download one FRED series as a pandas Series (percent), indexed by date."""
    DATA_DIR.mkdir(exist_ok=True)
    cache = DATA_DIR / f"{series_id}.csv"
    if cache.exists() and not refresh:
        text = cache.read_text()
    else:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={start}"
        with urllib.request.urlopen(url, timeout=30) as resp:
            text = resp.read().decode("utf-8")
        cache.write_text(text)
    df = pd.read_csv(io.StringIO(text), na_values=".")
    df.columns = ["date", series_id]  # FRED uses DATE or observation_date
    df["date"] = pd.to_datetime(df["date"])
    s = df.set_index("date")[series_id].astype(float)
    return s[s.index >= pd.Timestamp(start)]


def load_curve_history(start: str = "2015-01-01", refresh: bool = False) -> pd.DataFrame:
    """Daily Treasury par yields in PERCENT. Columns = maturity in years."""
    cols = {mat: fetch_fred(sid, start, refresh) for mat, sid in SERIES.items()}
    hist = pd.DataFrame(cols).dropna()
    hist.columns = list(SERIES.keys())
    return hist


def synthetic_curve_history(n_days: int = 2500, seed: int = 0) -> pd.DataFrame:
    """Made-up yield history for offline testing ONLY (not real market data).

    Built from three hidden factors (level, slope, curvature) plus noise,
    so PCA should recover them.
    """
    rng = np.random.default_rng(seed)
    mats = np.array(list(SERIES.keys()))
    level = np.ones_like(mats)
    slope = (mats - mats.mean()) / mats.std()
    curv = -((np.log(mats) - np.log(5.0)) ** 2)
    curv = (curv - curv.mean()) / curv.std()
    base = 3.0 + 1.2 * (1 - np.exp(-mats / 4))  # upward-sloping start, in %
    shocks = (
        np.outer(rng.normal(0, 0.06, n_days), level)
        + np.outer(rng.normal(0, 0.025, n_days), slope)
        + np.outer(rng.normal(0, 0.01, n_days), curv)
        + rng.normal(0, 0.004, (n_days, len(mats)))
    )
    # mean-reverting walk so rates stay in a realistic range
    path = np.empty_like(shocks)
    x = base.copy()
    for i in range(n_days):
        x = x + 0.003 * (base - x) + shocks[i]
        path[i] = x
    idx = pd.bdate_range("2016-01-04", periods=n_days)
    return pd.DataFrame(path, index=idx, columns=list(mats))
