# FROZEN PROTOCOL v3.0 — Prospective (Forward) Test

**Status: FROZEN. Written 2026-10-19. No observation after 2026-10-16 exists in this
project, and none is used to choose anything below.**

Supersedes nothing. Complements:
- `PROTOCOL_v1.0_FROZEN.md` — the retrospective ETF study (holdout **consumed**)
- `PROTOCOL_v2.0_DBN_PIT_FROZEN.md` — the nine-name point-in-time study

**Why this exists.** Every window this project has examined is now used up. The
retrospective ETF holdout gave one rule (R2) a **+9.33 pp** net advantage over matched
equal-weight buy-and-hold, but the 90% bootstrap CI for the daily difference straddled
zero (**[−0.78, +1.20] bp/day**). A point estimate inside the noise is not a finding.
The only way to resolve it is data that does not exist yet. This protocol starts
collecting exactly that, and commits to the rule *before* the data arrives.

---

## 1. Hypothesis under test

> **H1.** Over the prospective window, the strategic 60/40 portfolio (**R2**: 60% SPY /
> 40% IEF, rebalanced monthly) achieves a **higher net cumulative return** than a
> **matched equal-weight buy-and-hold** of the same 16-ETF universe.
>
> **H0.** It does not.

R2 is nominated because it is the **only** rule in `PROTOCOL_v1.0_FROZEN.md` with a
positive point estimate against matched equal-weight buy-and-hold over the consumed
holdout. Nominating it now — after seeing that estimate, but before any prospective
data exists — is disclosed and is the reason this protocol is written down.

**Pre-declared prior, recorded before data exists:** the retrospective edge lay inside
the confidence interval. The honest expectation is **H0**. A prospective win would be
evidence; a prospective loss would be the clean confirmation that the retrospective
+9.33 pp was noise.

## 2. This is a test, not a search

No rule, threshold, weight, window, cost or universe may change after this file is
written. **R2 is the only candidate.** R0, R1, R1b, R3 and R4 are recorded as controls
and are **not** eligible for a success claim. There is no "best rule" claim. If R2
fails, the direction closes and no substitute is proposed in this study.

## 3. Universe and eligibility

The same 16 ETFs: SPY QQQ IWM EFA EEM VGK | TLT IEF LQD HYG VNQ | GLD DBC GSG | SHY BIL.

Eligibility is inherited verbatim from `PROTOCOL_v1.0_FROZEN.md` §3 (≥252 prior daily
observations). All 16 are already eligible, so eligibility is not binding prospectively;
it is retained so the rule is identical to the frozen one.

## 4. Start point

**INCEPTION = the first trading day strictly after 2026-10-16.**

2026-10-16 is the last date in the frozen dataset, so every observation at or after
inception is genuinely new. The portfolio is entered at the inception open with the
signal from the last month-end at or before inception, exactly as the frozen engine
does for the start of any segment.

## 5. Rules recorded (identical definitions to PROTOCOL_v1.0 §6)

| ID | Rule | Status |
|---|---|---|
| **R2** | 60% SPY / 40% IEF, rebalanced monthly | **CANDIDATE — the only rule eligible for a success claim** |
| **R1b** | **Equal-weight buy-and-hold of all 16, entered once at inception, never rebalanced** | **PRIMARY BENCHMARK** (the "matched equal-weight buy-and-hold" of the success criterion) |
| R1 | Equal weight, rebalanced monthly | control — isolates the cost of rebalancing vs R1b |
| R0 | SPY buy-and-hold | control |
| R3 | Inverse volatility, cash proxies excluded, 252d | control |
| R4 | Minimum variance, 10% shrinkage, box 2%–25%, 126d | control |

**R1b is new in this protocol** and is added specifically because the stated success
criterion is "matched equal-weight **buy-and-hold**", and monthly rebalancing (R1) is a
different object. R1b and R1 are both reported so the distinction is visible.

## 6. Execution, costs, accounting

Inherited verbatim from `PROTOCOL_v1.0_FROZEN.md` §5 and executed by the **same engine**
(`src/03_run_study.py`, functions imported, not reimplemented): decision at month-end
close, fill at the next session's adjusted open, open-to-open valuation, turnover =
Σ|w_target − w_drifted|, **10 bp per side primary** with 0/25/50 bp sensitivity, fully
invested, long-only, no leverage, no shorting, zero cash interest, price-only via
`Adj Close`.

## 7. Horizon and decision rule

| Milestone | Date | What may be said |
|---|---|---|
| 12 months | ~2027-10-16 | **Progress report only.** No claim of success or failure. |
| **24 months** | **~2028-10-16** | **First permitted decision.** |
| 36 months | ~2029-10-16 | Final decision for this protocol. |

**Minimum sample: 24 monthly decisions.** Below that, one is not permitted by this
protocol even if the numbers look extreme.

**SUCCESS** requires **all** of:

- **P1** R2 net cumulative return > R1b net cumulative return, at 10 bp.
- **P2** R2 beats R1b in **≥ 60%** of complete prospective calendar years.
- **P3** Stationary block bootstrap (block = 6 months, 10,000 draws) on paired daily
  returns: 90% CI for (R2 − R1b) annualized return **excludes zero**.
- **P4** R2's maximum drawdown is not more than **25% deeper** than R1b's (a return win
  obtained by taking materially more risk is not a success).

Otherwise: **FAILURE**, reported plainly, and the direction closes.

**Pre-declared power warning.** At 24 months there are only 24 monthly decisions. P3 is
likely to fail even if a real edge exists. That outcome is reported as
*"consistent with, but not established"* — **not** as success.

## 8. Record keeping

`data/prospective/ledger_daily.csv` is **append-only**. The ledger script:

1. re-derives the entire path from inception each run,
2. **verifies every previously written row reproduces to 1e-9**, and raises if not,
3. appends only new dates.

Any run that cannot reproduce an existing row is a defect and stops. Rows are never
edited, reordered, or back-filled. Each run also writes a run stamp with the price
source, the row count, and hashes of the inputs.

## 9. Declared limitations

1. **ETF survivorship bias** — all 16 funds still trade; closed funds are absent.
2. Single price vendor (Yahoo). Not cross-checked against a second vendor.
3. Linear basis-point costs: no measured spread, impact, or tax.
4. Monthly rebalancing only.
5. 16–36 monthly decisions is a small sample; **no cross-market generality** claim.
6. If the data file is ever found to be wrong, prior rows are *not* rewritten. A
   correction is recorded as a new, dated row and the discrepancy is logged.
7. R2 is nominated after observing a retrospective point estimate on a consumed window.
   Disclosed above; this is precisely why the prospective window is the test.

## 10. Kill criterion

If R2 fails P1 at the 24- or 36-month mark, the honest conclusion is:

> The 60/40 premium over matched equal-weight buy-and-hold on this universe was
> specific to 2019–2026 and does not persist. The retrospective +9.33 pp is attributed
> to noise, consistent with its confidence interval.

No substitute rule is added. The direction closes.
