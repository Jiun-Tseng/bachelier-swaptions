# Bachelier Swaptions

## What the Project Does

1. **Yield curve construction**  
   Retrieves daily U.S. Treasury constant-maturity yields from FRED (3-month to 30-year) and constructs a discount curve. All subsequent valuations are performed relative to this curve.

2. **Swap valuation and DV01**  
   Prices a 5-year, $100 million interest-rate swap and computes its DV01—the dollar sensitivity to a 1 basis-point parallel shift in the curve. DV01 is the fundamental unit of risk on a rates desk.

3. **Bachelier pricing of rate protection**  
   Prices a cap and a European swaption under the Bachelier model and reports the principal Greeks in dollar terms:

   | Greek | Meaning | Desk application |
   |-------|---------|------------------|
   | Delta | Sensitivity of price to a small move in rates | Size of the immediate swap hedge |
   | Gamma | Rate of change of delta | Frequency of hedge adjustments |
   | Vega  | Sensitivity of price to a change in volatility | Hedged with other options |
   | Theta | Daily time decay | The carry earned by the option seller |

4. **Greeks through time**  
   Illustrates the evolution of delta, gamma, and vega as expiry approaches. Gamma exhibits a pronounced spike near the strike immediately prior to expiry, while vega declines—underscoring why expiry and reset dates constitute material risk events.

5. **Principal-component analysis of the curve**  
   Applies principal component analysis to approximately twelve years of daily yield changes (2015–present). Three dominant factors emerge:
   - **Level**: parallel shifts across the curve
   - **Slope**: steepening or flattening
   - **Curvature**: relative movement of intermediate maturities  

   In the observed data, the curvature factor is driven primarily by the 3- and 6-month bills moving relative to the 2- to 5-year sector, rather than the conventional symmetric “middle versus both ends” profile. The three factors collectively explain the large majority of daily variation. The analysis then quantifies the P&L impact of a one-standard-deviation move in each factor on both the swap and the swaption.

6. **Hedging simulation**  
   Replicates a simplified dealer transaction across 20,000 paths. The bank sells a 1-year, $100 million cap at 110 bp of normal volatility against a fair-value volatility of 100 bp, thereby capturing an approximate $40,000 margin, and subsequently delta-hedges daily. Outcomes are examined across a range of realized-volatility regimes as well as the unhedged case.  

   Hedging does not generate the profit; it preserves it. When realized volatility remains close to the volatility at which the option was sold, the desk largely retains its margin. When realized volatility is materially higher, the cost of continuous re-hedging erodes that margin. In the absence of hedging, average P&L is comparable, but the left tail exceeds $1 million.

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
