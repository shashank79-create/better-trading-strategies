# A second strategy family, on the only untouched window — Results

**2026-10-30.** Protocol: `research/config/PROTOCOL_v3.0_MOMENTUM_2003_FROZEN.md`, frozen before
execution. Code: `research/src/14_momentum_2003.py`. Raw console:
`research/outputs/momentum_2003_results.txt`. Tables: `momentum_2003_summary.csv`,
`momentum_2003_yearly.csv`.

---

## Bottom line

A standard, well-documented momentum rule was given the last unused price history in the project
and **failed to beat matched equal-weight buy-and-hold**:

| 2004-02-02 → 2007-06-29, 10 bp/side | Net return | CAGR | Vol | Sharpe | Max DD |
|---|---:|---:|---:|---:|---:|
| **Momentum, 12-1, top 4, trend filter** | **+27.73%** | 7.46% | 11.06% | **0.674** | **−11.66%** |
| **Matched EW-8 buy-and-hold** | **+31.06%** | 8.27% | 6.83% | **1.211** | **−6.76%** |
| EW-7 risky, monthly rebalanced (reference) | +33.80% | 8.93% | 7.46% | 1.197 | −7.44% |

**Gap to the matched benchmark: −3.33 pp.** It also lost on volatility, Sharpe and drawdown — the
rule was worse on *every* stated dimension, not merely on return.

The sharper comparison is the third row: **simply equal-weighting the seven risky assets and
rebalancing monthly returned +33.80% with lower volatility and a shallower drawdown.** The
selection step — the entire point of the rule — destroyed about **6 points** of return and added
roughly **50% more volatility** relative to doing nothing with the same universe.

## The rule, as frozen

At each month-end: among `SPY QQQ IWM EFA TLT IEF LQD` (cash proxies `SHY`, `BIL` excluded), rank
by total return over the 252 trading days ending 21 days earlier (12-1 momentum, one-month skip);
keep only those with a positive return over the full trailing 252 days (absolute trend filter);
hold the **top 4** equal weight; hold `SHY` if none qualify. Decision at month-end close, trade at
the next open. No shorting, no leverage.

Parameters (`4`, `252`, `21`) are literature-standard and were **not** optimised on the window.
**No variants were run.** Per protocol, this is a single shot.

## Costs

| Cost | Net return |
|---|---:|
| 10 bp/side | **+27.73%** |
| 25 bp/side | +24.68% |
| 50 bp/side | **+19.75%** |

Mean turnover was 0.42 per rebalance (41 rebalances). Unlike the DBN study, this rule **is**
cost-sensitive: 40 bp of extra cost removes 8 points, because it trades every month. The matched
benchmark trades once. That asymmetry is part of the result, not a nuisance.

## Per calendar year, net %

| | Momentum | Matched BH | EW-7 |
|---|---:|---:|---:|
| 2004 | +6.89 | +7.90 | — |
| 2005 | **−0.77** | +4.95 | — |
| 2006 | **+14.01** | +10.05 | — |
| 2007 (to 06-29) | +4.89 | +4.38 | — |

The rule beat the benchmark in 2 of 4 years. Its failure is concentrated in **2005**, a
low-volatility, mean-reverting year in which momentum whipsawed: −0.77% against +4.95%. This is
the classic failure mode of trend rules in choppy markets.

## Uncertainty

Paired daily mean difference: **−0.15 bp/day**, stationary block bootstrap 90% CI
**[−1.63, +1.29] bp** (20,000 draws, mean block 126 days, seed 20261019).

**The confidence interval straddles zero.** By the standard this project applies everywhere else,
that means the difference is **not statistically distinguishable** — even though every risk
metric points the same way. This is stated rather than hidden: **a rule that loses on the point
estimate, on volatility, on Sharpe and on drawdown, but whose difference is not significant, is
reported as a failure, not as "inconclusive".**

## What the rule actually did

Across 41 monthly decisions it was **fully invested in all 41 months** — the cash fallback never
fired, because 2004–2007 contained no sustained downtrend. Holdings frequency:

| Asset | Months held (of 41) |
|---|---:|
| EFA | 41 |
| SPY | 38 |
| IWM | 35 |
| QQQ | 22 |
| TLT | 13 |
| LQD | 10 |
| IEF | 4 |

The portfolio was therefore roughly **75% equity, 25% bonds**, against a benchmark that is
**50% equity, 50% cash and bonds**. It took materially more equity risk and still earned less.

## Verification

The engine output was reconciled against an independent manual replication of the same period
boundaries, with costs switched off: **manual +29.48% vs engine +29.80%** gross. The small residual
is the within-month weight drift handled slightly differently. The reported net figure of +27.73%
is therefore not an artefact of the engine.

Asset returns over the window (adjusted open to adjusted open): EFA +85.2%, IWM +50.4%,
SPY +41.4%, QQQ +30.7%, TLT +14.5%, LQD +9.6%, IEF +8.6%, SHY +8.1%.
Equal-weighting the eight gives **+31.06%**, which matches the benchmark exactly — an independent
check that the benchmark is computed correctly.

## What this does and does not show

**Does show**

1. A standard, predeclared momentum rule does not beat matched equal-weight buy-and-hold on this
   window, and is worse on return, volatility, Sharpe and drawdown simultaneously.
2. The selection step was **value-destroying relative to naive diversification** on the same
   universe (−6 pp) — the cleanest available statement that the rule's signal did not work here.
3. The result is **not statistically significant**, and is reported as a failure anyway.

**Does not show**

1. **That momentum does not work.** 3.41 years, one pre-crisis bull market, 7 assets, one
   specification. This is a single low-power test, not a verdict on the anomaly, which has
   decades of evidence elsewhere.
2. **That the rule's defensive claim is wrong.** The trend filter never fired. This window
   contains no crisis, so the only mechanism that might justify the rule was never exercised.
3. **That the benchmark is easy to beat.** The opposite: a 50/50 equity-bond basket with six
   rebalances a year was hard to beat, and an active rule with 41 rebalances was not.

## Declared limitations

Recorded in the protocol before the run, and repeated here:

1. **3.41 years, one regime, no crisis.** Very low power; the confidence interval is wide.
2. **Mild benchmark contamination.** SPY's total return over the window (+78.8%) was printed on
   2026-10-30 while checking data availability, before the protocol was frozen. No strategy
   return had been computed.
3. **Fixed 8-asset universe.** `EEM`, `GLD`, `VGK`, `VNQ`, `DBC`, `GSG`, `HYG` listed during or
   near the window and were excluded, so the rule could not hold emerging markets, gold or
   commodities — a real handicap, disclosed rather than hidden.
4. **Cash proxy is `SHY`**, not a money-market rate.
5. **No shorting, leverage, taxes, borrow or market impact.** Linear bps costs only.
6. **Single vendor** (Yahoo), not cross-checked.
7. **ETF survivorship** — all 16 funds still trade.

## Status

**Direction closed.** Per the protocol's go/no-go clause, there are no re-runs with modified
parameters and no variant will be reported as the headline. A failure is a result.
