# RESULTS — Cross-Asset Risk-Adjusted Dominance Study

Protocol: `research/config/PROTOCOL_v1.0_FROZEN.md` (frozen 2026-10-17, before any strategy return)
Code: `research/src/03_run_study.py` · Data: `research/data/raw/*.csv` (16 ETFs, Yahoo, downloaded 2026-10-16)
Logs: `research/outputs/study_run_log.txt`, `study_summary.csv`, `study_go_nogo.json`

## Headline

**The pre-registered success criterion was NOT met. All four allocation rules FAIL.**

This is reported as a failure. It is not reframed, and no rule was added after the fact.

## Accounting verification (run before any result was read)

```
ENGINE CROSS-CHECK  R0_SPY_BH final NAV = 3.51915152   direct = 3.51915152   rel diff = 2.271e-15
```
The engine reproduces a direct, independent adjusted open-to-open computation of SPY over the
holdout to machine precision. Costs, drift, rebalancing and the no-look-ahead timing are therefore
correct before any conclusion is drawn.

## HOLDOUT — 2019-01-02 → 2026-10-16 (91 monthly rebalances), 10 bp/side, net

| Rule | Net cum. | Net CAGR | Vol | **Sharpe** | **Max DD** | Calmar | Turnover |
|---|---:|---:|---:|---:|---:|---:|---:|
| **R0 SPY buy-and-hold** | **+252.27%** | **17.55%** | 18.28% | 0.960 | **−32.05%** | 0.55 | 1.00 |
| R1 Equal weight (16) | +107.02% | 9.80% | 10.30% | 0.951 | −21.63% | 0.45 | 1.57 |
| **R2 60/40 SPY–IEF** | +125.04% | 10.98% | 11.11% | **0.988** | −22.35% | 0.49 | 1.38 |
| R3 Inverse volatility | +85.01% | 8.22% | 9.53% | 0.862 | −20.93% | 0.39 | 3.84 |
| R4 Min-variance (shrunk) | +49.42% | 5.29% | 7.25% | 0.730 | −19.02% | 0.28 | 8.71 |

Cost sensitivity is mild: at 50 bp/side R2 still returns +124.70% and R4 +44.89%. Nothing here
is cost-fragile; the problem is not costs.

## Go / No-Go (protocol §7) — all four FAIL

| Rule | G1 Sharpe > BH | G2 DD ≤ 75% | G3 Ret ≥ 70% | G4 win ≥ 60% yrs | G5 CI excl. 0 | Verdict |
|---|---|---|---|---|---|---|
| R1 EW | ✗ (0.951) | ✓ | ✗ | ✗ (1/8) | ✗ [−0.243, +0.243] | **FAIL** |
| R2 60/40 | **✓ (0.988)** | ✓ | ✗ | ✗ (1/8) | ✗ [−0.164, +0.190] | **FAIL** |
| R3 IVOL | ✗ (0.862) | ✓ | ✗ | ✗ (1/8) | ✗ [−0.364, +0.192] | **FAIL** |
| R4 MINVAR | ✗ (0.730) | ✓ | ✗ | ✗ (1/8) | ✗ [−0.620, +0.167] | **FAIL** |

G3 threshold was 12.29% CAGR (70% of SPY's 17.55%). Best achieved: R2 at 10.98%.
G5 is a stationary block bootstrap (mean block 126 days, 10,000 draws, seed 20261017).

## What *was* achieved

1. **Drawdown reduction is real and robust.** All four rules cut maximum drawdown by
   **33–41%** versus SPY (−19.0% to −22.4% vs −32.1%), at every cost level, with G2 passing
   for every rule.
2. **R2 60/40 posted a higher Sharpe ratio than SPY** (0.988 vs 0.960) — the only G1 pass.
   **This is NOT statistically established.** The 90% bootstrap CI is [−0.164, +0.190], which
   straddles zero. Per the protocol this is reported as *consistent with, but not established*,
   and it is **not** counted as success.
3. The result is stable across 10/25/50 bp, so it is not an artefact of cost assumptions.

## Why it failed — and the honest mechanism

**SPY returned 17.55% annualised over the holdout.** That is a historically extraordinary equity
decade. Every diversified policy gave up most of it: R2 gave up 6.6 points of CAGR, R4 gave up
12.3. Diversification buys you a smoother ride; it does not buy you a better decade.

**The drawdown advantage is concentrated in 2008, which is in the DEVELOPMENT window.**

| Segment | SPY max DD | R4 MINVAR max DD | R4 Sharpe | SPY Sharpe |
|---|---:|---:|---:|---:|
| Development 2007–2018 | −55.42% | −17.87% | **0.832** | 0.339 |
| **Holdout 2019–2026** | −32.05% | −19.02% | 0.730 | **0.960** |

In the development window — which contains the global financial crisis — min-variance more than
doubled its Sharpe advantage. In the holdout, which contains no comparable equity crash, that
advantage **reversed**. The risk-management benefit is real but it is *conditional on a crisis
occurring*, and a holdout that contains no crisis cannot demonstrate it.

## Per-asset contribution (percentage points of total return, holdout, 10 bp)

| | R1 EW | R3 IVOL | R4 MINVAR |
|---|---:|---:|---:|
| **SPY** | **8.69** | **7.70** | **2.81** |
| QQQ | 11.41 | 8.23 | 3.65 |
| GLD | 7.90 | 8.93 | **12.57** |
| HYG | 2.50 | 3.61 | 6.46 |
| IWM | 6.67 | 4.78 | 2.14 |
| DBC | 7.16 | 6.34 | 3.48 |
| GSG | 7.57 | 5.51 | 3.38 |
| EFA / EEM / VGK / VNQ | 5.9 / 5.3 / 6.3 / 4.2 | 5.3 / 4.5 / 5.3 / 2.8 | 1.7 / 1.7 / 2.0 / 1.1 |
| TLT | −0.65 | −0.87 | −0.92 |
| LQD / IEF / SHY / BIL | 1.4 / 0.4 / 1.0 / 1.3 | 2.9 / 0.5 / 0 / 0 | 1.3 / 1.6 / 0 / 0 |

SPY remains the largest single contributor even to the min-variance portfolio. Gold is the
largest non-equity contributor. There is no hidden engine and no single-asset dependence beyond
SPY itself.

## Consistency with the rest of the project and with published work

This reproduces, on a completely different and cleaner dataset, the pattern already recorded in
~25 prior experiments: **risk management delivers lower drawdown and comparable Sharpe, but lower
return than buy-and-hold in an equity-led market.**

| | Strategy | Buy-and-hold | Max DD (strat / BH) |
|---|---|---|---|
| This study, holdout, R4 min-var | 5.29% | 17.55% | −19.0% / −32.1% |
| Project: min-var, 12 stocks 2011–2026 | 20.13% | 30.40% | −31.3% / −42.4% |
| Project: 12-stock vol switch 2011–2026 | 21.18% | 30.48% | reduced |

And it matches the published replication literature on volatility management:

- **Cederburg et al. (2020)**, *On the performance of volatility-managed portfolios* —
  gains "not achievable out-of-sample"; estimation error is the cause.
- **Barroso & Detzel (2021)** — the gains "do not survive transaction costs."
- **DeMiguel, Martín-Utrera & Uppal (2024)**, *Journal of Finance* — out-of-sample Sharpe of
  volatility-managed factors is **lower** than in-sample for all nine factors examined; net of
  estimation error and costs, five of nine have **negative** Sharpe.

Our independent backtest and the peer-reviewed replications agree. That convergence is a
**defensible research finding**, not an absence of one.

## Declared limitations (protocol §9, all still binding)

1. **ETF survivorship** — all 16 funds trade in 2026; funds that launched and closed are absent.
2. **Single vendor** (Yahoo Finance), not cross-checked against a second vendor.
3. **Adjusted-open simulation convention** — raw `Open` rescaled by `AdjClose/Close`. ETFs in
   this panel have no splits (verified), so the factor is dividend-only.
4. **Linear bps costs only** — no measured spread, market impact, taxes, borrow or liquidity limit.
5. **Monthly rebalancing only.**
6. **91 holdout observations ⇒ low power.** G5 failing is consistent with either no effect *or*
   an effect too small to detect. This is why no positive claim is made.
7. **Holdout is weakly contaminated at the benchmark level** — individual buy-and-hold CAGRs
   were seen during the data audit because benchmark definition requires them. No strategy
   return existed at freeze time.
8. The holdout contains **no crisis comparable to 2008**, which structurally disadvantages any
   rule whose benefit is crisis-conditional.

## Bottom line

**Diversification and risk management did not dominate single-asset buy-and-hold on this sample
under these constraints.** Drawdown control worked and was robust. Return did not, and the one
Sharpe improvement (R2) is not statistically distinguishable from zero.

Per protocol §10, this direction is **closed**. No further allocation rule is added in response
to this outcome.
