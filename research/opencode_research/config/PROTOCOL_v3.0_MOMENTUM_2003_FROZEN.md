# PROTOCOL v3.0 — Cross-sectional momentum on the 2003–2007 window

**Frozen 2026-10-30, before this rule was run on the window.**

## Why this test exists

Every other window in the project is consumed, survivorship-selected, or both. The ETF panel's
`2003-01-02 → 2007-06-29` slice is the **only** remaining untouched price history. This protocol
uses it for **one** test of **one** rule, chosen on a priori grounds.

It is a supplement to the submission, **not a replacement for its findings**. If it wins, it does
not overturn §5 of `FINAL_SUBMISSION.md`, which is about the DBN rule.

## The rule, stated completely

At each month-end decision date `t`:

1. **Risky universe.** All ETFs in the panel except the cash proxies `SHY` and `BIL`. In this
   window the risky set is `SPY QQQ IWM EFA TLT IEF LQD` (7 assets).
2. **Signal.** For each risky asset, total return over the **252 trading days ending 21 trading
   days before `t`** — i.e. 12-month momentum, skipping the most recent month. The one-month skip
   is standard and is fixed here, not fitted.
3. **Absolute filter.** The asset must also have a **positive** total return over the full 252
   trading days ending at `t`. Assets below their own 12-month trend are excluded regardless of
   rank. This is the crash-control leg, and it is the reason the rule is not pure cross-sectional
   momentum.
4. **Selection.** Rank the survivors by signal, descending. Hold the **top 4**, equal weight
   (25% each).
5. **Fallback.** If no asset survives the filter, hold **100% `SHY`**.
6. **Execution.** Decision at month-end close, trade at the next session's open. No same-bar
   fills, no shorting, no leverage, weights sum to 100%.

Nothing above is a free parameter selected on the window. `4`, `252` and `21` are the standard
values; they are not optimised.

## Window

- **Signal warm-up:** the panel begins 2003-01-02, so a 252-day signal first exists in
  **January 2004**. The first live decision is the first month-end on or after 2004-01-02.
- **Evaluated:** **2004-02-02 → 2007-06-29** (3.49 years).

> *Pre-run amendment, 2026-10-30, before any execution:* the evaluation start is set to
> **2004-02-02** rather than 2004-01-02, to guarantee that every asset in the universe has at
> least 252 observations at the first decision date (the 2003-12-31 month-end is a few sessions
> short). This is a warm-up correction, not a result-driven change; no return had been computed.

## Benchmark — and why the universe is fixed

The matched benchmark is **equal-weight buy-and-hold on the 8 assets trading on 2003-01-02**
(`SPY QQQ IWM EFA TLT IEF LQD SHY`), initial equal weights, **no rebalancing**, weights drift.
Charged 10 bp once at inception.

The universe is **fixed at those 8** for both the rule and the benchmark, rather than letting
`EEM`, `VNQ`, `GLD`, `VGK`, `DBC`, `GSG`, `HYG` enter as they list. Reason: a benchmark that
rebalances when a new asset lists is not buy-and-hold, and letting the strategy's universe grow
while the benchmark's does not would make the comparison meaningless in either direction. The
cost is that the strategy cannot hold emerging markets, gold or commodities in this window — a
real handicap, disclosed rather than hidden.

**Secondary reference (not the benchmark):** equal-weight **monthly rebalanced** on the same 8,
which is what the earlier ETF study called `EW`.

## Costs

**10 bp per side primary**; 25 and 50 bp reported as sensitivity. Costs are charged on realised
turnover at each rebalance.

## Metrics

Net cumulative return, CAGR, annualised volatility, Sharpe (zero risk-free), maximum drawdown,
mean turnover, rebalances, per-calendar-year net returns, and a **stationary block bootstrap 90%
CI on the paired daily mean return difference** versus the matched benchmark (mean block 126
days, 20,000 draws, seed 20261019).

## Success criterion

**Success = net cumulative return greater than matched equal-weight buy-and-hold over
2004-01-02 → 2007-06-29.** Anything less is a failure and will be reported as one.

A win is **not** by itself evidence of a good strategy, for the reasons in §"What a win would and
would not mean".

## What a win would and would not mean

This window is a **single pre-crisis equity bull market**. The benchmark holds 3 of 8 in cash and
bonds, so any rule that tilts toward equities will beat it in a rising market **without any
skill**. Therefore:

- A **raw** win is reported as **a beta tilt in an equity bull market**, not alpha.
- The rule earns a stronger description only if it also wins on **risk-adjusted** terms
  (Sharpe, max drawdown) and keeps up in a year when equities fall. **This window contains no
  such year**, so that evidence cannot be produced here at all.
- The rule's defensive claim is **untested by this window** and can only be examined in the
  prospective test.

## Declared limitations, before the result

1. **3.49 years, one regime, no crisis.** Power is very low. A confidence interval on a 3.5-year
   return difference will be wide, and a point estimate will not settle anything.
2. **Benchmark contamination.** While checking data availability on 2026-10-30, before this
   protocol was frozen, SPY's total return over the window (+78.8%) was printed. No strategy
   return was computed. This is disclosed because it is exactly the kind of partial look that the
   project criticises elsewhere; it does not reveal how the rule performs relative to the
   benchmark, but it is not nothing.
3. **The rule was not selected by search.** No alternative lookbacks, ranks, universes or filters
   were evaluated before freezing. If the result is a failure, no variant will be tried and
   reported as the headline.
4. **Universe fixed at 8**, excluding assets that listed later (see Benchmark).
5. **Cash proxy is `SHY`**, a 1–3 year Treasury ETF, not a money-market rate.
6. **No shorting, no leverage, no taxes, no borrow, no market impact.** Linear basis-point costs
   only.
7. **Single vendor** (Yahoo), not cross-checked against a second source.
8. **ETF survivorship** — all 16 funds still trade.

## Go / no-go

Run once. Report the result whatever it is. **No re-runs with modified parameters.** If the rule
fails, that is recorded and the direction is closed, exactly as `PROTOCOL_v1.0` §10 required for
the allocation study.
