"""Run the whole project end to end.

    python run_all.py                 # real Treasury data from FRED
    python run_all.py --vol 90        # assume 90 bp normal vol instead of 100
    python run_all.py --synthetic     # offline test run on made-up data

Writes charts to figures/ and a summary table to results/summary.md.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bachelier_swaptions import bachelier as bach
from bachelier_swaptions.curve import YieldCurve
from bachelier_swaptions.data import load_curve_history, synthetic_curve_history
from bachelier_swaptions.hedge_sim import simulate_short_cap, summarize
from bachelier_swaptions.pca import curve_pca, factor_exposure
from bachelier_swaptions.swap import Swap

ROOT = Path(__file__).resolve().parent
FIG = ROOT / "figures"
RES = ROOT / "results"
NOTIONAL = 100e6


def money(x):
    return f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vol", type=float, default=100.0, help="assumed normal vol in bp/yr")
    ap.add_argument("--start", default="2015-01-01", help="start date for history")
    ap.add_argument("--synthetic", action="store_true", help="use made-up data (offline test)")
    args = ap.parse_args()
    FIG.mkdir(exist_ok=True)
    RES.mkdir(exist_ok=True)
    sigma = args.vol / 1e4
    tag = "SYNTHETIC DATA (not real) - " if args.synthetic else ""

    # ---------- 1. the curve ----------
    hist = synthetic_curve_history() if args.synthetic else load_curve_history(args.start)
    asof = hist.index[-1].date()
    curve = YieldCurve(hist.columns, hist.iloc[-1].values / 100.0)
    grid = np.linspace(0.25, 30, 200)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(curve.maturities, curve.par_yields * 100, "o", label="Treasury par yields (input)")
    zero_annual = curve.df(grid) ** (-1.0 / grid) - 1.0  # annual compounding, like the yields
    ax.plot(grid, zero_annual * 100, label="Zero rates (bootstrapped, annual compounding)")
    yrs = np.arange(1, 31)
    fwd = curve.forward_rate(yrs - 1, yrs) * 100  # fwd[i] covers year i to i+1
    ax.step(np.arange(0, 31), np.append(fwd, fwd[-1]), where="post", alpha=0.7,
            label="1-year forward rates")
    ax.set_xlabel("Maturity (years)")
    ax.set_ylabel("Rate (%)")
    ax.set_title(f"{tag}US Treasury curve, {asof}")
    # below the plot: the curve's shape changes daily, so no corner is reliably empty
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3, frameon=False, fontsize=9)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "01_curve.png", dpi=130, bbox_inches="tight")
    plt.close(fig)

    # ---------- 2. a 5-year swap and its DV01 ----------
    par5 = curve.par_swap_rate(0, 5)
    swap = Swap(NOTIONAL, par5, 0, 5, pay_fixed=True)
    swap_dv01 = swap.dv01(curve)

    # ---------- 3. a cap and a swaption (Bachelier) ----------
    cap_px, cap_g = bach.cap_value(curve, NOTIONAL, par5, 5, sigma, detail=True)
    atm_1y5y = curve.par_swap_rate(1, 6)
    swpn_px, swpn_g = bach.swaption_value(curve, NOTIONAL, atm_1y5y, 1, 5, sigma, detail=True)
    shortcut = NOTIONAL * swpn_g["annuity"] * 0.4 * sigma * np.sqrt(1.0)

    # ---------- 4. how the Greeks change (unit option) ----------
    F = np.linspace(-0.02, 0.02, 400)  # forward minus strike
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for T, ls in [(2.0, "-"), (0.5, "--"), (1 / 12, ":")]:
        g = bach.greeks(F, 0.0, T, sigma)
        m = round(T * 12)
        lab = (f"{m} month" + ("s" if m != 1 else "")) if T < 1 else f"{T:.0f} years"
        axes[0].plot(F * 1e4, g["delta"], ls, label=lab)
        axes[1].plot(F * 1e4, g["gamma"] * 1e-4, ls, label=lab)
        axes[2].plot(F * 1e4, g["vega"] * 1e-4 * 1e4, ls, label=lab)
    titles = ["Delta (0 to 1)", "Gamma (delta change per bp)", "Vega (bp of price per bp of vol)"]
    for ax, t in zip(axes, titles):
        ax.set_title(t)
        ax.set_xlabel("Forward minus strike (bp)")
        ax.axvline(0, color="grey", lw=0.8)
        ax.grid(alpha=0.3)
    axes[0].legend(title="Time to expiry")
    fig.suptitle(f"How Bachelier Greeks change ({args.vol:.0f} bp vol)")
    fig.tight_layout()
    fig.savefig(FIG / "02_greeks.png", dpi=130)
    plt.close(fig)

    # ---------- 5. PCA: level, slope, curvature ----------
    pca = curve_pca(hist)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for name in pca["loadings"].columns:
        ax.plot(pca["loadings"].index, pca["loadings"][name], "o-",
                label=f"{name} ({pca['explained'][name]*100:.1f}% of variance)")
    ax.axhline(0, color="grey", lw=0.8)
    ax.set_xscale("log")
    ax.set_xticks(list(pca["loadings"].index))
    ax.set_xticklabels([f"{m:g}" for m in pca["loadings"].index])
    ax.set_xlabel("Maturity (years, log scale)")
    ax.set_ylabel("Loading")
    ax.set_title(f"{tag}PCA of daily Treasury yield changes, {hist.index[0].date()} to {asof}")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "03_pca_loadings.png", dpi=130)
    plt.close(fig)

    swap_exp = factor_exposure(swap.value, curve, pca["loadings"], pca["daily_std_bp"])
    k_swpn = swpn_g["forward_swap_rate"]
    swpn_fn = lambda c: bach.swaption_value(c, NOTIONAL, k_swpn, 1, 5, sigma)
    swpn_exp = factor_exposure(swpn_fn, curve, pca["loadings"], pca["daily_std_bp"])

    # ---------- 6. vol shock on the swaption (dealer is short) ----------
    vol_rows = []
    for v in [60, 80, 90, 100, 110, 120, 140, 160]:
        px = bach.swaption_value(curve, NOTIONAL, k_swpn, 1, 5, v / 1e4)
        vol_rows.append((v, px, swpn_px - px))

    # ---------- 7. hedging simulation (the Acme cap story) ----------
    sim_rows = []
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for rv in [60, 80, 100, 120, 140]:
        pnl = simulate_short_cap(realized_vol=rv / 1e4)
        sim_rows.append((rv, summarize(pnl)))
        if rv in (80, 100, 120):
            ax.hist(pnl / 1e3, bins=80, alpha=0.5, label=f"Rates actually move {rv} bp/yr")
    unhedged = summarize(simulate_short_cap(realized_vol=0.01, hedge=False))
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlabel("Bank profit on the cap ($ thousands)")
    ax.set_ylabel("Number of simulated years")
    ax.set_title("Sold a 1y cap at 110 bp vol, hedged daily at 100 bp vol")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "04_hedge_sim.png", dpi=130)
    plt.close(fig)

    # ---------- write summary ----------
    L = []
    L.append(f"# Results{' (SYNTHETIC DATA - not real)' if args.synthetic else ''}\n")
    L.append(f"Curve date: **{asof}**. Assumed normal vol: **{args.vol:.0f} bp/yr** (an assumption; "
             "real swaption vols come from paid data like Bloomberg). Notional: $100M.\n")
    L.append("## Swap\n")
    L.append("| Item | Value |\n|---|---|")
    L.append(f"| 5y par swap rate | {par5*100:.3f}% |")
    L.append(f"| Value of payer swap at par | {money(swap.value(curve))} |")
    L.append(f"| DV01 (gain per +1 bp) | {money(swap_dv01)} |\n")
    L.append("## Options (Bachelier)\n")
    L.append("| Item | 5y ATM cap | 1y x 5y ATM payer swaption |\n|---|---|---|")
    L.append(f"| Strike | {par5*100:.3f}% | {k_swpn*100:.3f}% |")
    L.append(f"| Price | {money(cap_px)} | {money(swpn_px)} |")
    L.append(f"| Delta ($ per +1 bp) | {money(cap_g['delta_per_bp'])} | {money(swpn_g['delta_per_bp'])} |")
    L.append(f"| Gamma (change in $ delta per +1 bp) | {money(cap_g['gamma_per_bp'])} | {money(swpn_g['gamma_per_bp'])} |")
    L.append(f"| Vega ($ per +1 bp vol) | {money(cap_g['vega_per_bp'])} | {money(swpn_g['vega_per_bp'])} |")
    L.append(f"| Theta ($ per day) | {money(cap_g['theta_per_day'])} | {money(swpn_g['theta_per_day'])} |\n")
    L.append(f"Check: the at-the-money shortcut 0.4 x vol x sqrt(T) x annuity gives {money(shortcut)} "
             f"for the swaption vs {money(swpn_px)} from the full formula.\n")
    L.append("## PCA of daily curve moves\n")
    L.append("| Factor | Share of variance | Factor size, 1 s.d. day | 5y yield move, 1 s.d. day | "
             "5y payer swap P&L | 1y x 5y swaption P&L |\n|---|---|---|---|---|---|")
    for n in pca["loadings"].columns:
        move_5y = pca["loadings"].loc[5.0, n] * pca["daily_std_bp"][n]
        L.append(f"| {n} | {pca['explained'][n]*100:.1f}% | {pca['daily_std_bp'][n]:.1f} bp | "
                 f"{move_5y:+.1f} bp | {money(swap_exp[n])} | {money(swpn_exp[n])} |")
    L.append(f"\nTotal explained by 3 factors: {pca['explained'].sum()*100:.1f}%.\n")
    L.append("\"Factor size\" is the factor's daily standard deviation along its unit-length "
             "loading vector: the square root of the sum of squared moves across all 10 maturities, "
             "so no single yield moves that much. "
             "\"5y yield move\" is what the 5-year yield itself does on a typical "
             "(one standard deviation) day for that factor; the P&L columns use the full move "
             "across the curve.\n")
    L.append("## Vol shock: a dealer that SOLD the swaption\n")
    L.append("| Market vol moves to | Swaption now worth | Dealer P&L (no vega hedge) |\n|---|---|---|")
    for v, px, pl in vol_rows:
        L.append(f"| {v} bp | {money(px)} | {money(pl)} |")
    L.append("\n## Hedging simulation (toy 1y cap, $100M, sold at 110 vol, hedged at 100 vol, 20,000 paths)\n")
    L.append("| Rates actually move | Average profit | Bad year (worst 5%) | Good year (best 5%) | Chance of loss |\n|---|---|---|---|---|")
    for rv, s in sim_rows:
        L.append(f"| {rv} bp/yr | {money(s['mean'])} | {money(s['worst_5pct'])} | {money(s['best_5pct'])} | {s['prob_loss']*100:.1f}% |")
    L.append(f"| 100 bp/yr, **no hedge** | {money(unhedged['mean'])} | {money(unhedged['worst_5pct'])} | "
             f"{money(unhedged['best_5pct'])} | {unhedged['prob_loss']*100:.1f}% |")
    (RES / "summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    print(f"\nCharts saved to {FIG}")


if __name__ == "__main__":
    main()
