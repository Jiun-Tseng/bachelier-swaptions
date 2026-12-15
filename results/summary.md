# Results

Curve date: **2026-12-11**. Assumed normal vol: **100 bp/yr** (an assumption; real swaption vols come from paid data like Bloomberg). Notional: $100M.

## Swap

| Item | Value |
|---|---|
| 5y par swap rate | 4.730% |
| Value of payer swap at par | $0 |
| DV01 (gain per +1 bp) | $43,626 |

## Options (Bachelier)

| Item | 5y ATM cap | 1y x 5y ATM payer swaption |
|---|---|---|
| Strike | 4.730% | 4.776% |
| Price | $2,082,930 | $1,661,100 |
| Delta ($ per +1 bp) | $17,189 | $20,819 |
| Gamma (change in $ delta per +1 bp) | $96 | $166 |
| Vega ($ per +1 bp vol) | $20,616 | $16,611 |
| Theta ($ per day) | -$1,901 | -$3,296 |

Check: the at-the-money shortcut 0.4 x vol x sqrt(T) x annuity gives $1,665,505 for the swaption vs $1,661,100 from the full formula.

## PCA of daily curve moves

| Factor | Share of variance | Factor size, 1 s.d. day | 5y yield move, 1 s.d. day | 5y payer swap P&L | 1y x 5y swaption P&L |
|---|---|---|---|---|---|
| Level | 80.2% | 13.6 bp | +5.4 bp | $236,549 | $127,007 |
| Slope | 11.3% | 5.1 bp | -0.3 bp | -$14,239 | $16,040 |
| Curvature | 4.3% | 3.2 bp | +0.6 bp | $27,631 | $14,399 |

Total explained by 3 factors: 95.8%.

"Factor size" is the factor's daily standard deviation along its unit-length loading vector: the square root of the sum of squared moves across all 10 maturities, so no single yield moves that much. "5y yield move" is what the 5-year yield itself does on a typical (one standard deviation) day for that factor; the P&L columns use the full move across the curve.

## Vol shock: a dealer that SOLD the swaption

| Market vol moves to | Swaption now worth | Dealer P&L (no vega hedge) |
|---|---|---|
| 60 bp | $996,660 | $664,440 |
| 80 bp | $1,328,880 | $332,220 |
| 90 bp | $1,494,990 | $166,110 |
| 100 bp | $1,661,100 | $0 |
| 110 bp | $1,827,211 | -$166,110 |
| 120 bp | $1,993,321 | -$332,220 |
| 140 bp | $2,325,541 | -$664,440 |
| 160 bp | $2,657,761 | -$996,660 |

## Hedging simulation (toy 1y cap, $100M, sold at 110 vol, hedged at 100 vol, 20,000 paths)

| Rates actually move | Average profit | Bad year (worst 5%) | Good year (best 5%) | Chance of loss |
|---|---|---|---|---|
| 60 bp/yr | $199,727 | $123,079 | $273,512 | 0.0% |
| 80 bp/yr | $119,808 | $72,225 | $175,617 | 0.0% |
| 100 bp/yr | $39,818 | $4,373 | $75,123 | 3.7% |
| 120 bp/yr | -$40,241 | -$118,930 | $16,732 | 82.7% |
| 140 bp/yr | -$120,363 | -$258,583 | -$10,803 | 97.7% |
| 100 bp/yr, **no hedge** | $42,113 | -$1,206,809 | $438,837 | 32.8% |
