# AUDIT against the CLARIFIED TARGET

**Clarified target:** beat **matched equal-weight buy-and-hold** on net cumulative return in a
**primary untouched chronological test**, with consistency across predeclared blocks, after costs.

**Date:** 2026-10-19 · **Prepared by:** OpenCode · **Status:** audit complete, go/no-go below

Evidence scripts: `research/src/02_audit_etf_panel.py`, `04_check_pit_eps_feasibility.py`,
`05_audit_broad_universe.py`, `06_verify_benchmarks_and_contamination.py`,
`07_test_r2_vs_matched_bh.py`, `08_test_delisted_etf_availability.py`
Prior project evidence: `C:\Users\shashank\Documents\Codex\2026-10-09\files-mentioned-by-the-user-finalized\outputs\`

---

## Q1 — Which results are superseded, invalid, or current?

> **Wording correction applied 2026-10-19 (per external review).** Results from examined windows are
> still **reportable as exploratory findings**. What they cannot be presented as is **validated
> out-of-sample performance**. Categories are therefore three-way:
> **A. method-invalid** — does not measure what it claims; not reportable as a finding at all;
> **B. exploratory** — a real computation on an examined, biased, or non-independent window;
> reportable as exploratory, never as validated OOS; **C. current**.

### A. METHOD-INVALID — the computation does not measure what it claims

| Result | Why it is invalid | Evidence |
|---|---|---|
| Instructor paper: BH 20.83%, LT 27.78%, MT 36.23% | Not reproducible as performance; five independent defects | below |
| Notebook DBN, all runs | EM converges to loglik **−15,480.4** where true parameters score **−71.8** (**215× worse**) on synthetic data with known parameters | `em_defect_isolation.txt` |
| " | Transition matrix omits `W[i,j]`; max abs diff vs textbook ξ = **0.601145** | `em_defect_verification.txt` |
| " | `emsigma` returns **variance** consumed as **standard deviation** (true σ=0.25 → 0.060279); likelihood ~4.1× too sharp | same |
| " | Fundamental data applied **before it existed** — `np.repeat(ttm, NN)` gives **89–91 days** minimum look-ahead, 90–135 with reporting lag | `data_audit_part3_log.txt` |
| " | `cell_09` "pipeline" returns **hardcoded constants** (pe_star=18.50, bh=0.05, lt=0.05, mt=0.12); call commented out | `cell_09.py` L22–35 |
| " | `cell_10` L328–331 prints the conclusion as an **unconditional literal string** | `cell_10.py` |
| " | **Zero successful stored outputs**; the notebook's only stored output is an `error`; exec counts `[3, None, …]` | notebook |
| " | Universe selected **on test-period performance** | paper p. 850 |
| QLD regime switch, **raw** run (false 463% in 2014) | Unverified ~4× price discontinuity; ProShares documents its splits on different dates, so the raw series is not a price history | `BROAD_UNIVERSE_STRATEGY_SCREEN.md` |

### B. EXPLORATORY — reportable as exploratory findings, NOT as validated out-of-sample performance

| Result | Numbers | Why it is only exploratory |
|---|---|---|
| Corrected DBN (modelled 60-day EPS lag) | BH 20.75%, LT 2.40%, MT −4.79% | Not an exact reproduction; lag modelled, not actual; 2020 window examined |
| LSTM frozen holdout 2020-10 → 2021-06 | 24.51% vs matched BH 30.25% | Did not beat BH; window consumed |
| Quality + value | recent **+4.10 pp**; long **−5.53 pp/yr** | Window consumed; the reversal is the signature of noise |
| Gross profitability + value | lost in **every** window | Rejected on its own evidence |
| FNSPID 4-stock first run (M0 22.46% / M2 3.92%) | — | **Superseded** — NTES ~80.6% one-session anomaly drove the targets |
| FNSPID 12-stock 2022–23 (news 46.1%) | vs matched BH 46.1% | **Failed to generalize** on a disjoint fixed-seed sample (event/news −8.9%); 11 months; selected names incl. ETFs |
| QLD regime, corrected sensitivity | 27.20% ann. 2012–23 | Diagnostic price corrections, not verified source truth; later segment underperformed |
| 2020 top-3 momentum | 66.72% vs BH 20.75% | Concentration + period selection; max weight 0.967, HHI 0.935, effective N 1.069 |
| Broad screens (low-vol, earnings-yield, 25% vol-switch) | switch 12.71% ann. 2000–2021 vs QQQ 6.62% | Built on a **survivorship-selected** source (see Q2); all periods consumed |

### C. CURRENT — this project

| Result | Numbers | Status |
|---|---|---|
| ETF risk study (frozen protocol) | all 4 rules failed vs SPY; matched EW-16 BH **+115.72%** | Holdout consumed |

---

## Q2 — Is any dataset available that supports an honestly untouched, broad, point-in-time OOS test?

# NO.

### 2.1 `broad_stock_parquet` — the broadest file, and it fails the survivorship test

**Coverage:** 7,786 symbols · 1998-01-02 → 2021-06-14 · 24.4M rows · 7 fields
(`symbol, date, open, close, close_adjusted, volume, split_coefficient`)

**Last-observation-year distribution — the decisive evidence:**

| Last observation year | Tickers |
|---|---:|
| 1998 – 2014 | **0** |
| 2015 | 1 (only `TAP.A`) |
| 2016 – 2017 | **0** |
| 2018 | 386 |
| 2019 | 604 |
| 2020 | 652 |
| 2021 (still present at panel end) | **6,143 — 78.9%** |

A survivorship-free US panel shows **thousands** of names ending in 1999, 2000, 2001 … 2017 from
bankruptcies, buyouts and delistings. This panel shows **none before 2015**. Every company that
died before 2018 is absent, so any 1998–2017 result is computed on a universe of companies that
**all survived to 2018**. That is precisely the bias that inflates backtested returns.

**Additional contamination:** the panel is not restricted to common shares.
- **256** symbols ending in `W` (warrants), **163** in `U` (units), **37** in `R` (rights) —
  e.g. `AACQU`, `AACQW`, `ABEOW`, `ACAMU`, `ACAMW`
- Contains **ETFs**: `QQQ`, `TLT`, `IEF`, `BND`, `EMB`, `IBB`, `MBB`, `PFF`, `SMH`

**And it is already consumed** — three strategy screens (low-volatility, earnings-yield, 25%
volatility switch) were run across 2000–June 2021.

### 2.2 Everything else

| Dataset | Coverage | Survivorship | Status |
|---|---|---|---|
| `daily_prices.xls` | 2011-01-03 → 2020-09-30 | **Survivors only** — perfectly balanced 2,453 × 12 | Fully consumed |
| `quarterly_eps(2).xlsx` | 2011-01-18 → 2025-12-31 | **Mixed announcement + period-end dates**; `EPS` is `object` dtype | Unusable as point-in-time |
| ETF panel (16) | 2003-01-02 → 2026-10-16 | ETF survivorship, mild | **Consumed except 4.49 years** |
| `sec_companyfacts` | 2008 → 2026 | n/a | **12 companies only** |
| `oap_data` | published returns | n/a | Already screened |

### 2.3 The free route is now tested and closed

The one path to a survivorship-aware panel without buying CRSP/Sharadar: extend the ETF universe to
funds that have **closed**. Probed 10 real, publicly-documented closed US funds/ETNs:

```
closed funds with retrievable price history : 1 / 10
closed funds with NO retrievable history    : 9 / 10
```

The single "success", `ONG`, returned **96 rows starting 2026-06-02** — a *different* instrument
reusing the ticker, not the delisted iPath ETN. That is the ticker-reuse hazard in the wild.

**Conclusion: a survivorship-aware panel cannot be built from the free source.** The requirement is
a license (CRSP via WRDS) or a paid vendor (Sharadar / Norgate). The project's own prior research
already identified these: CRSP advertises 36,000+ active and inactive US securities; Sharadar
advertises 21,000+ active and delisted tickers back to 1998.

---

## Q3 — What would be a fair comparison to the instructor's paper?

Measured, not assumed. **The paper's exact 12-name universe cannot be reproduced point-in-time.**

| Element | Specification |
|---|---|
| **Universe** | Paper's 12 → **9 usable**: AAPL, ADBE, BLK, COST, HD, MA, MCD, NVDA, UNH |
| **Excluded** | ITUB, NTES, SAN — 20-F **annual** filers with **zero** quarterly EPS in CompanyFacts |
| **EPS source** | SEC CompanyFacts `EarningsPerShareDiluted [USD/shares]`, quarterly periods (60–100 d), **true EDGAR `filed` dates**; restatements resolved by latest filing before the decision date |
| **Coverage achieved** | 112–144 usable quarters per name |
| **Primary window** | 2020-01-02 → 2020-09-30 (sits beside the paper's numbers) |
| **Secondary window** | 2011-01-03 → 2020-09-30 |
| **Decision timing** | Month-end close, using only facts **filed on or before** that date |
| **Execution** | **Next session's open** — no same-bar fills |
| **Costs** | 10 bp/side primary; 25 / 50 bp sensitivity |
| **Benchmark** | **Equal-weight buy-and-hold on the same 9 names, same window, same execution, same costs** |
| **Arms** | **A** as-implemented (with look-ahead) · **B** point-in-time corrected · **C** matched BH |
| **Report** | cum, CAGR, vol, Sharpe, max DD, turnover, per-name and per-year contribution, block-bootstrap CI |

**Already on record:** the corrected DBN with a *modelled* 60-day lag returned BH 20.75%,
**LT 2.40%, MT −4.79%**. Arm B with *actual* EDGAR filing dates is strictly stronger evidence.

---

## Q4 — What is the smallest defensible next study?

### (a) FEASIBLE — 9-name point-in-time falsification study

Uses **existing** data. Genuinely point-in-time via SEC `filed` dates. Answers: *does the paper's
method survive correct information timing?* If Arm A reproduces ≈36% and Arm B collapses, the
look-ahead is isolated as the source.

**It is not a return-beating strategy.** It does not meet the clarified target. It is a
falsification study, and it should be labelled as such.

### (b) BLOCKED — any return-seeking strategy test on a broad universe

Blocked by exactly one requirement: **a survivorship-free, point-in-time security master with
delisting coverage.** No free route exists (Q2.3, tested). Requires CRSP (WRDS institutional
license) or Sharadar/Norgate. **Action: check whether the university library provides WRDS.**

### (c) INSUFFICIENT ALONE — frozen rules on the ETF panel's untouched window

`2003-01-02 → 2007-06-29` — 4.49 years, 8 assets growing to 16, untouched. The frozen rules could
be applied unchanged and reported. But it is **one block, one regime, no crisis**, and the target
requires consistency *across* blocks. A result there could not establish the claim on its own.

---

## Q5 — Go/no-go

# NO-GO on a further return-seeking backtest.

**Reasons:**

1. **No dataset supports an untouched, broad, point-in-time test.** The broad panel is
   survivorship-selected (`0` names ending before 2015) and consumed; the 12-stock panel is
   survivors-only and consumed; the ETF panel retains only 4.49 insufficient years.
2. **The free route is tested and closed** — 9/10 closed funds return nothing.
3. **~25 documented prior attempts** have not produced a robust result.
4. **The single near-miss is not a win** — see below.

### The near-miss, stated precisely (this is the honest crux)

The frozen study's **R2 (60% SPY / 40% IEF)** has now been tested against the **matched** benchmark
the clarified target requires:

| Cost | R2_6040 cum | EW-16 buy-and-hold cum | Difference |
|---|---:|---:|---:|
| 10 bp | +125.04% | **+115.72%** | **+9.33 pp** |
| 25 bp | +124.91% | +115.72% | +9.20 pp |
| 50 bp | +124.70% | +115.72% | +8.98 pp |

**It beats the matched benchmark, and the edge is cost-robust.** But it is **not** a valid claim:

| Test | Result | Verdict |
|---|---|---|
| Paired stationary block bootstrap, mean block 126 d, 10,000 draws | 90% CI **[−0.78, +1.20] bp/day** | **straddles zero** |
| Consistency | 5 of 8 calendar years (62%) | modest |
| Window | 2019-01-02 → 2026-10-16 | **already consumed** |
| Rule selection | 1 of 4 pre-registered rules | post-hoc selection |
| vs SPY buy-and-hold | **−126.87 pp** | benchmark-dependent |

**Mechanism:** R2 holds 60% SPY; EW-16 holds 6.25% SPY. Over this window SPY returned **+251.92%**
while the equal-weighted basket returned **+115.72%**, because the basket contains BIL (T-bills),
SHY, GSG (−1.38% CAGR over its life) and DBC (+2.77%). **R2's edge is mostly a larger weight on
the asset that won.** Ex ante that is a defensible balanced allocation; ex post it is
hindsight-favourable, and it still lost to simply holding SPY.

**A +9.33 pp point estimate on a consumed window, one of four rules, with a confidence interval
straddling zero, does not meet the stated standard of consistent net outperformance on genuinely
unseen data.**

---

## Recommended actions

| Priority | Action | Why |
|---|---|---|
| **1** | **GO** — run the 9-name point-in-time falsification study (Q4a) | Feasible now; produces a real, defensible finding; labels itself honestly as falsification, not a return strategy |
| **2** | **GO** — check university library for **WRDS / CRSP** access | The single blocking requirement. If available, a genuine broad test becomes possible |
| **3** | **GO** — prospective paper trading: freeze one rule **now**, record decisions forward | The only genuinely untouched sample by construction; costs nothing but time |
| **4** | **HOLD** — re-test R2_6040 only on a **newly acquired** survivorship-free panel | Do not re-test on consumed data and call it validation |
| **5** | **STOP** — no further screens on existing files | Every existing file is consumed, biased, or both |

**The evidence does not support claiming a strategy that consistently beats matched equal-weight
buy-and-hold. That is the finding, and it is backed by measurement rather than by preference.**
