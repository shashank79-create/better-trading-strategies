# FROZEN PROTOCOL v1.0 — Cross-Asset Risk-Adjusted Dominance Study

**Status: FROZEN. Written 2026-10-17, BEFORE any strategy return has been computed.**
Any change after this point must be recorded as an amendment with a reason, and the
amendment must not be informed by holdout results.

Data: `research/data/raw/*.csv`, 16 ETFs, downloaded 2026-10-16T19:06:42Z.
Audit: `research/outputs/etf_panel_audit.txt` (0 missing, 0 dup dates, 0 OHLC violations).

---

## 1. Research question

> Can a **rules-based, parameter-light cross-asset allocation policy** over 16 liquid ETFs
> achieve **higher risk-adjusted performance and materially lower maximum drawdown** than
> single-asset buy-and-hold (SPY), at **comparable net return**, evaluated **strictly
> out-of-sample** and **net of transaction costs**?

## 2. What is explicitly OUT OF SCOPE, declared now

**Raw-return outperformance of SPY buy-and-hold is NOT the success criterion and will not
be claimed.**

Justification, recorded before results: SPY returned **11.34% CAGR** over this sample
(audit). Any diversified multi-asset policy will give up return over an equity-led decade.
That is arithmetic, not a hedge. Claiming a return win here would be false by construction.

The claim under test is **risk-adjusted dominance**. That is a real, defensible, and
publishable claim. If it fails, we report failure.

**The instructor paper's LT/MT figures (27.78% / 36.23%) are NOT a target.**
They are 2020 results on a different, 12-stock universe, from a pipeline that uses
fundamental data 90–135 days before availability, trades at non-executable prices, and
charges no costs. No fair head-to-head is possible. See `audit/AUDIT_REPORT_PHASE1_2.md`.

## 3. Universe and point-in-time rule

16 ETFs: SPY QQQ IWM EFA EEM VGK | TLT IEF LQD HYG VNQ | GLD DBC GSG | SHY BIL

An asset is **eligible** at a decision date *d* **iff** it has at least **252 prior daily
observations** ending on or before *d*, and at least one valid prior month-end close.
Never back-filled. Assets enter and leave by this rule alone.

*Acknowledged limitation:* all 16 funds still trade in 2026, so **ETF survivorship bias is
present** — funds that launched and later closed are absent. This is smaller than the stock
survivorship bias in earlier project work but it is not zero.

## 4. Chronological split

| Segment | Window | Use |
|---|---|---|
| **Development** | 2007-06-30 → 2018-12-31 | Implementation checks, diagnostics, verifying accounting. Not used to choose rules — the rules are fixed in §6. |
| **HOLDOUT** | **2019-01-02 → 2026-10-16** | 91 monthly rebalances. Evaluated **once**. No rule, threshold, or cost assumption may change after this. |

*Known contamination, disclosed:* 2019–2026 market behaviour has been observed by this
project on **stocks** (LSTM holdout to 2021-06, news pilots 2022–2023, factor pilots
2024–2026). On **ETFs** no strategy has ever been run. Additionally, during the data audit
I observed each asset's individual buy-and-hold CAGR over the full sample, because the
benchmark definition requires it. **The holdout is therefore weakly contaminated at the
benchmark level.** No strategy return has been computed at the time of freezing.

## 5. Execution and accounting (identical for every strategy and every benchmark)

1. **Decision** at month-end close *T* using data through *T* only.
2. **Trade at the open of the next trading session** after *T*. No same-bar fills.
3. Holdings are valued **open-to-open**. Period return = Σ wᵢ · (open_end/open_start − 1).
4. **Total return** uses `Adj Close`. For execution timing and turnover the **raw** `Open`
   is used, rescaled by the point-in-time adjustment factor
   `adj_factorₜ = AdjCloseₜ / Closeₜ` (documented simulation convention).
   ETFs in this panel have **no splits**, so the factor is dividend-only and piecewise
   constant — verified in the audit.
5. **Costs** = `cost_bps × turnover`, turnover = Σ|w_target − w_drifted|, charged once per
   rebalance. Reported at **10 bp (primary)**, **25 bp**, **50 bp** per side.
6. Initial capital 1.0, fully invested, **long-only, no leverage, no shorting**.
7. Risk-free rate = 0 for Sharpe (stated, not hidden).

## 6. Pre-registered rules — ALL reported, no selection on the holdout

| ID | Rule | Parameters |
|---|---|---|
| **R0** | SPY buy-and-hold (benchmark) | none |
| **R1** | Equal weight across all eligible assets, rebalanced monthly | none |
| **R2** | Strategic 60/40: 60% SPY / 40% IEF, rebalanced monthly | 60/40 |
| **R3** | **Inverse volatility** over eligible assets **excluding cash proxies** (SHY, BIL), weights ∝ 1/σ, monthly | 252-day trailing daily vol |
| **R4** | **Minimum variance** over eligible assets, covariance shrunk 10% toward diagonal, long-only, box 2%–25% | 126-day trailing daily returns |

**R1–R4 are co-primary.** No rule is selected after seeing holdout results. If several pass,
all passing rules are reported. There is no "best rule" claim.

R3 and R4 are the two conventional, published cross-asset allocators chosen because they
need no return forecast — only covariance/volatility — which is why they are the plausible
candidates. R1 and R2 are naive controls that isolate *how much comes from diversification
alone*.

## 7. Falsification criteria (frozen)

**SUCCESS** requires, on the holdout at 10 bp, that **at least one** of R1–R4 satisfies
**all** of:

- **G1** Sharpe ratio > SPY buy-and-hold Sharpe.
- **G2** Maximum-drawdown magnitude ≤ **75%** of SPY's (i.e. at least 25% smaller).
- **G3** Net annualized return ≥ **70%** of SPY's net annualized return.
- **G4** Positive net excess return vs SPY-BH in **≥ 60%** of holdout calendar years.
- **G5** Stationary block bootstrap (block = 6 months, 10,000 draws) 90% CI for
  (strategy Sharpe − SPY Sharpe) **excludes zero**.

Otherwise: **FAILURE**, reported plainly.

**Pre-declared statistical power warning.** 91 monthly observations is low power. A real
Sharpe difference may exist and still fail G5. A failure of G5 alone, with G1–G4 satisfied,
is reported as *"consistent with, but not statistically established"* — **not** as success.

## 8. Metrics reported (every rule, every cost case)

Net cumulative return · net annualized return (CAGR) · annualized volatility · Sharpe ·
Sortino · maximum drawdown and its date · Calmar · total turnover · average holdings ·
per-calendar-year returns · **per-asset contribution to total return** ·
benchmark deltas at 10/25/50 bp.

## 9. Declared limitations (cannot be removed later)

1. ETF survivorship bias (§3).
2. Single price vendor (Yahoo Finance). Not cross-checked against a second vendor.
3. Adjusted-open simulation convention (§5.4).
4. Costs are linear bps: **no measured bid–ask spread, no market impact, no taxes, no
   borrow, no liquidity constraint.**
5. Monthly rebalancing only. Intra-month or weekly rebalancing not tested.
6. 91 holdout observations ⇒ low statistical power (§7).
7. **No hyperparameter search, no lookback tuning, no asset-selection tuning was performed.**
   The only free choices were fixed in §6 before the holdout was touched.

## 10. Kill criteria for the project

If **no** rule in R1–R4 achieves G1+G2+G3 on the holdout, the honest conclusion is:

> Multi-asset diversification did not dominate single-asset buy-and-hold on this sample
> under these constraints. The negative result is reported and the direction is closed.

No further rule is added to this study in response to that outcome.
