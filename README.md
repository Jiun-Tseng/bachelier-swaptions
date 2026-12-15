# Bachelier Swaptions

**A mini version of what an exotic rates desk does every day, built in Python on real US interest-rate data.**

The project follows one simple story. A company has a floating-rate loan and
wants protection in case rates rise. A bank sells it that protection (a cap or
a swaption), charges a small margin, and then has to manage the risk it just
took on. Each part of the project answers one question the bank's trader would
ask, using the **normal (Bachelier) model** that rates desks use to price options.

## The six parts

### 1. Where are interest rates right now? (the yield curve)
Downloads daily US Treasury yields from FRED (free, no key needed), from
3 months to 30 years, and builds a discount curve from them. Everything else
is priced off this curve.
*Output:* `figures/01_curve.png`, today's rates by maturity.

### 2. How much does a plain swap move when rates move? (swap and DV01)
Prices a 5-year, $100M interest-rate swap and measures its **DV01**: how many
dollars it gains or loses when rates move by 0.01% (1 basis point). DV01 is
the basic unit of risk on any rates desk.
*Output:* the swap table in `results/summary.md`.

### 3. What's the insurance worth? (Bachelier pricing)
Prices two kinds of rate protection with the Bachelier model:
- a **cap**, which pays when rates rise above a set level, and
- a **swaption**, the right (not the obligation) to enter a swap later
  at a rate agreed today.

For each, it calculates the **Greeks** in dollars:

| Greek | Plain meaning | How a desk uses it |
|---|---|---|
| Delta | How much the price moves when rates move a little | How much swap hedge to hold right now |
| Gamma | How fast delta changes | How often the hedge needs adjusting |
| Vega | How much the price moves when volatility changes | Hedged by buying or selling other options |
| Theta | How much value is lost each day as time passes | The daily "rent" an option seller collects |

*Output:* the options table in `results/summary.md`.

### 4. How does the risk change over time? (Greeks chart)
Shows how delta, gamma and vega change as expiry gets closer. The key
picture: **gamma spikes at the strike right before expiry, and vega fades
away.** That's why expiry and reset dates are risk events for a desk.
*Output:* `figures/02_greeks.png`.

### 5. How does the whole curve tend to move? (PCA)
Runs principal component analysis on about 12 years of daily rate changes (2015 to today)
(the same technique used for ancestry maps in genetics). Three typical
movements come out:
- **Level**: all rates move up or down together
- **Slope**: the curve gets steeper or flatter
- **Curvature**: the middle of the curve bends relative to the ends

In this data the curvature factor is mostly the 3- and 6-month bill rates
moving against the 2- to 5-year yields, rather than the textbook symmetric
"middle versus both ends" shape.

Together they explain almost all daily moves. The project then measures how
much the swap and the swaption gain or lose in a typical move of each.
*Output:* `figures/03_pca_loadings.png` and the PCA table.

### 6. Does the bank actually make money? (hedging simulation)
Replays a simple deal 20,000 times. The bank sells a 1-year, $100M cap at
110 bp of volatility while the fair value uses 100 bp, so it charges about
a $40,000 margin. It then hedges every day. The simulation shows the bank's
profit when rates turn out calm, normal or wild, and what happens with no
hedging at all.

The lesson: **hedging doesn't create the profit, it protects it.** If rates
move about as much as expected, the bank keeps roughly its margin. If they
move more, the cost of constant re-hedging eats the margin. Without hedging,
the average profit is about the same, but bad years lose over $1 million.
*Output:* `figures/04_hedge_sim.png` and the simulation table.

## Results

The latest numbers are in [`results/summary.md`](results/summary.md).

| | |
|---|---|
| ![curve](figures/01_curve.png) | ![greeks](figures/02_greeks.png) |
| ![pca](figures/03_pca_loadings.png) | ![hedge](figures/04_hedge_sim.png) |

## Why the Bachelier model

The Bachelier model assumes rates move by random amounts of a fixed typical
size (in basis points per year), no matter how high or low the rate is.
Black-Scholes instead assumes moves proportional to the level of the rate,
which breaks down when rates are near zero or negative. That's why rates
desks quote volatility in basis points ("normal vol").

The price of an option that pays when the rate ends above a strike is

`Price = (F - K) N(d) + sigma sqrt(T) phi(d)`, with `d = (F - K) / (sigma sqrt(T))`

where F is the forward rate, K the strike, T the time to expiry and sigma the
volatility. The first part is the value from where rates are today; the second
is the value from uncertainty. At the money, the price is about
`0.4 x sigma x sqrt(T)`.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q          # checks the math (10 tests)
python run_all.py            # downloads data, writes figures/ and results/summary.md
```

Options: `--vol 90` to assume a different volatility (bp per year),
`--start 2010-01-01` for a longer history, `--synthetic` for an offline test
run on made-up data (all outputs are clearly labeled as synthetic).

The tests check the pricing formula against put-call parity, the Greeks
against finite differences, the curve against the input yields, and the
simulation against the expected margin.

## Simplifications (on purpose)

- Treasury yields stand in for swap rates, with annual payments. Yields
  between the quoted maturities are filled in with a smooth curve that never
  overshoots the quotes (PCHIP). The 1-year forward rates still rise to about
  6.5% between 10 and 20 years. That hump is real: the 20-year Treasury
  yields more than both the 10-year and the 30-year, and forwards have to run
  well above the yields to produce that rise.
- One volatility number for every option. Real swaption volatility quotes
  come from paid data (such as Bloomberg), so 100 bp is an assumption, and
  there is no volatility smile.
- The hedging simulation is a one-payment toy with no discounting or
  trading costs.

## Next steps

- Calibrate to real swaption volatilities and add a smile (SABR model).
- Hedge vega with a second option and measure the leftover risk.
- Price a real exotic, such as a range accrual or a Bermudan swaption, by
  Monte Carlo simulation.

## Project layout

```
bachelier_swaptions/
  data.py       downloads and caches Treasury data; synthetic test data
  curve.py      builds the discount curve
  swap.py       swap value and DV01
  bachelier.py  Bachelier pricing, Greeks, caps and swaptions
  pca.py        level, slope and curvature
  hedge_sim.py  the dealer hedging simulation
run_all.py      runs everything and writes figures/ and results/
tests/          checks on the math
```

*By Jiun Tseng.*
