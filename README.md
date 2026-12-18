# Bachelier Swaptions

## Summary

This project prices interest-rate swaps, caps and swaptions on about twelve years of U.S. Treasury data (2015–present) using the Bachelier (normal) model, and measures the risks a rates desk manages.

A 5-year swap on $100M moves about **$44k for every basis point** change in rates (its DV01). Most of a desk's risk is that kind of move, because about **80% of daily curve movement is all rates shifting together** (the level factor in a principal component analysis of the curve). But options add a second risk that swaps can't hedge: volatility. The 1-year × 5-year swaption I priced changes in value by about **$17k for every basis point that volatility rises** (its vega), so a desk that sells it needs to hedge that risk with other options.

Numerical results are written to [`results/summary.md`](results/summary.md). Figures are saved in `figures/`.

## Results

| | |
|---|---|
| ![Yield curve](figures/01_curve.png) | ![Greeks](figures/02_greeks.png) |
| ![PCA loadings](figures/03_pca_loadings.png) | ![Hedging simulation](figures/04_hedge_sim.png) |

## Why the Bachelier Model

The Bachelier model assumes that rates evolve according to arithmetic Brownian motion, producing additive, normally distributed increments of roughly constant absolute magnitude (basis points per year). This formulation remains well-behaved when rates approach zero or become negative, in contrast to the lognormal assumption of the Black model. Consequently, rates desks quote and risk-manage volatility in basis points (“normal vol”).

The price of an option that pays when the forward rate finishes above the strike is given by

$$
\text{Price} = (F - K)\,N(d) + \sigma\sqrt{T}\,\phi(d), \qquad d = \frac{F - K}{\sigma\sqrt{T}}
$$

where $F$ is the forward rate, $K$ the strike, $T$ the time to expiry, $\sigma$ the normal volatility, $N$ the cumulative distribution function of the standard normal, and $\phi$ its density. At the money the price is approximately $0.4\,\sigma\sqrt{T}$.

## Running the Project

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q          # 10 tests covering the formula, Greeks, curve, and simulation
python run_all.py            # downloads data and writes figures/ and results/summary.md
```
