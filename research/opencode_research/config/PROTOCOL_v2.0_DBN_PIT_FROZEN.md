# FROZEN PROTOCOL — Nine-Name Point-in-Time DBN Falsification Study

**Status: FROZEN. Written 2026-10-19, BEFORE any result of this study was computed.**

Supersedes nothing. Complements `research/config/PROTOCOL_v1.0_FROZEN.md` (the ETF study).

---

## 1. Question under test

> The instructor's paper reports that its **LT** and **MT** strategies outperform buy-and-hold
> (2020 Jan–Sep: BH 20.83%, LT 27.78%, MT 36.23%). Its implementation gives the strategy
> fundamental data **before it was published**. Does the reported outperformance survive when the
> earnings information is made available at its **true SEC filing date**?

This is a **falsification study**, not a strategy search. It does not attempt to beat any benchmark
with a new rule. It attempts to determine whether a published claim survives correct information
timing.

**Pre-declared framing:** a positive result here would *not* be a return-beating strategy. It would
be a corrected measurement of someone else's rule.

## 2. What is held constant (so that only ONE thing varies)

The DBN model code, grids, EM settings, threshold grid, execution rule, costs and accounting are
taken **verbatim** from `outputs/causal_dbn.py` (the previously frozen corrected reconstruction).
They are not modified. `causal_dbn.py` itself is **not edited** — its historical record stands.

**The single variable is EPS availability timing.**

| Arm | EPS becomes available at | Look-ahead |
|---|---|---|
| **IMMEDIATE** | the fiscal quarter-end date | the full reporting lag (30–60 d) — models the paper's own construction |
| **LAG60** | fiscal quarter-end **+ 60 days** | none, but *modelled*, not measured |
| **FILED** | the **actual EDGAR filing date** | none, and **measured** |
| **BH** | n/a | benchmark |

The EPS **values** are identical across arms — the **first-filed** value for each fiscal quarter.
Only the availability date differs. This isolates timing cleanly. Restatement effects are
second-order for EPS and are disclosed as a limitation.

## 3. Universe

**Primary: 9 names** — AAPL, ADBE, BLK, COST, HD, MA, MCD, NVDA, UNH.

**Excluded:** ITUB, NTES, SAN. They are foreign private issuers filing **20-F annually** and have
**zero** quarterly EPS records in SEC CompanyFacts. They cannot be given point-in-time quarterly
earnings. This is a measured limitation, not a choice.

**Secondary: the full 12 names** for the IMMEDIATE and LAG60 arms only, so the 9-name subset's
behaviour can be compared against the previously reported 12-name result.

## 4. Data

| Input | Source | Hash recorded |
|---|---|---|
| Prices | `pr project file/daily_prices.xls` (tab-separated text) | yes |
| EPS, point-in-time | `work/sec_companyfacts/*.json`, `EarningsPerShareDiluted`, unit `USD/shares`, quarterly = period length 60–100 days | yes |
| BLK | **both** `BLK_old` and `BLK_new` CIK files merged (issuer changed CIK) | yes |

TTM requires **four consecutive** fiscal quarters spanning 300–400 days. No interpolation, no fill.

## 5. Windows

| Segment | Window | Use |
|---|---|---|
| Training (primary) | ≤ 2019-12-31 | fit the DBN |
| Validation (primary) | 2018-01-01 → 2019-12-31 | select LT/MT thresholds (largest mean terminal return) |
| **Primary evaluation** | **2020-01-01 → 2020-09-30** | directly beside the paper's numbers |
| **Secondary evaluation** | **walk-forward 2012 → 2020-09-30** | expanding window, retrain each year on data ≤ Y−2, validate on Y−1, evaluate Y |

The 2020 window has already been examined elsewhere; it is reported because it is the only window
that can be placed beside the paper's figures, and it is labelled as examined.

**The walk-forward segment is the stronger test** and is pre-declared as such.

## 6. Execution, costs, accounting

Identical to `causal_dbn.py`: close signal → **next session's open** fill; fractional shares; 10 bp
per side primary with 0 / 25 bp sensitivity; mark to final close; no leverage, no shorting, zero
cash interest; price-only (dividends excluded) — consistent with the paper's own convention.

**Benchmark:** equal-weight buy-and-hold across the **same names**, same window, same execution,
same cost. Reported as the mean of per-ticker BH returns, matching the paper's averaging convention.

## 7. Falsification criteria (frozen)

The paper's claim is **falsified** if, under the **FILED** arm on the primary window:

- **F1** mean BH return ≥ mean LT return, **and**
- **F2** mean BH return ≥ mean MT return.

**Falsified on the walk-forward segment** if the same holds over the pooled 2012–2020 window.

**Not falsified** if FILED-arm LT or MT beats matched BH with a block-bootstrap 90% CI for the
difference excluding zero. A point estimate alone is insufficient.

**Partial result** if FILED beats BH while IMMEDIATE does not, or vice versa — reported as such
with the direction stated.

## 8. Reported (all arms, all names, no selection)

Mean and median return per arm · max drawdown · exposure · fills · turnover ·
**per-ticker contribution** · **per-year contribution** · block-bootstrap CI on
LT/MT minus BH · coverage table showing, per name, the **measured** availability lag
(`filed − fiscal_end`) so the size of the timing correction is visible.

## 9. Declared limitations

1. 9 of 12 names only — the three 20-F filers are excluded, measured not assumed.
2. EPS restatements ignored; first-filed value used throughout.
3. Prices are the instructor-supplied file; split/dividend conventions unverified beyond prior audit.
4. 2020 window already examined; the walk-forward segment is the stronger test but is on the same
   9 hand-selected names, so **no cross-sectional generality claim is possible**.
5. Single price vendor.
6. Dividends excluded (price-only), matching the paper's convention; this understates BH.
7. Costs are linear basis points; no measured spread or impact.

## 10. Kill criterion

If FILED-arm LT and MT both fail to beat matched BH, the paper's reported outperformance is
attributed to information timing and/or universe selection, and **no substitute rule is proposed
in this study**.
