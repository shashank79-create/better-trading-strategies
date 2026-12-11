# Nine-Name Point-in-Time DBN Falsification Study — Results

**2026-10-19.** Protocol: `research/config/PROTOCOL_v2.0_DBN_PIT_FROZEN.md`, frozen before
this run. Code: `research/src/10_dbn_pit_falsification.py`. Raw console:
`research/outputs/pit_study_console.txt`. Data tables: `research/outputs/pit_study_*.csv`.
Every input hashed in `research/outputs/pit_study_verification.json`.

---

## Bottom line, in plain language

The paper's trading rule, run on a point-in-time earnings panel built from real SEC filing
dates and corrected for every data defect we could find, **does not beat buy-and-hold. It
is not close.**

| Test | Strategy | Return | Matched buy-and-hold | Difference |
|---|---|---|---|---|
| Primary 2020-01-01 → 2020-09-30, 10 bp | LT | **+20.94%** | **+35.32%** | **−14.39 pp** |
| Primary 2020-01-01 → 2020-09-30, 10 bp | MT | **+1.51%** | **+35.32%** | **−33.82 pp** |
| Walk-forward 2014–2020, 10 bp, per year | LT | **+3.78%** | **+29.01%** | **−25.24 pp** |
| Walk-forward 2014–2020, 10 bp, per year | MT | **+6.93%** | **+29.01%** | **−22.08 pp** |

**A positive return that is smaller than the matched benchmark is not a win.** LT's
+20.94% in the primary window is not a win: simply holding the same nine stocks returned
+35.32% with no model, no signal and nine trades.

Annualised for comparability, the primary window is LT **+28.9%/yr** against buy-and-hold
**+49.7%/yr**.

**Both frozen falsification criteria were met on both windows.** F1 (matched buy-and-hold
≥ LT) and F2 (≥ MT) are both `True` under the `FILED` arm on the primary window and on the
pooled walk-forward. The paper's outperformance claim is **falsified on this universe,
under this protocol, on both predeclared tests.**

---

## The finding that matters most: this is not a timing problem

The study's entire purpose was to isolate **one** variable — when share-price-relevant
earnings figures actually became public — while holding the model, grids, thresholds,
execution and costs fixed. Three arms:

| Arm | EPS availability date | Meaning |
|---|---|---|
| `IMMEDIATE` | end of the fiscal quarter | what the instructor's pipeline effectively does |
| `LAG60` | quarter end + 60 days | the modelled lag the earlier "corrected" DBN assumed |
| `FILED` | **the real SEC filing date** | the true point-in-time date, measured |

The arms are genuinely different objects. **In 36.9% of all trading sessions the `FILED`
arm uses a different trailing-twelve-month earnings figure than the `IMMEDIATE` arm**, so
they are not the same test run three times.

And yet:

| Walk-forward, per year, 10 bp | LT | MT |
|---|---|---|
| `IMMEDIATE` (paper's look-ahead) | +3.21% | +6.81% |
| `LAG60` | +4.31% | +6.99% |
| `FILED` (correct, measured) | +3.78% | +6.93% |
| **matched buy-and-hold** | **+29.01%** | **+29.01%** |

Fixing the look-ahead moves the strategy by **well under one percentage point per year**,
while the shortfall against buy-and-hold is **22 to 26 percentage points**. Even leaving
the look-ahead in place — the version most favourable to the paper — the strategy still
loses by an enormous margin.

So the look-ahead in the original pipeline is **real and worth documenting**, and it is
**not the explanation** for the claimed performance. The claim fails for reasons that
have nothing to do with timing.

---

## Consistency across predeclared blocks

The requirement was a win that holds up consistently across predeclared blocks, not one
good year. Under the `FILED` arm, matched buy-and-hold beat **both** LT and MT in
**7 of 7 years**:

| year | BH | LT | MT | BH beats both |
|---|---|---|---|---|
| 2014 | +20.25 | +5.58 | +11.93 | yes |
| 2015 | +19.42 | +3.06 | +9.97 | yes |
| 2016 | +35.65 | +5.00 | +7.82 | yes |
| 2017 | +45.82 | 0.00 | +2.91 | yes |
| 2018 | +0.28 | −5.07 | −3.68 | yes |
| 2019 | +46.34 | +7.28 | +20.62 | yes |
| 2020 | +35.32 | +10.57 | −1.06 | yes |

There is no block in which the strategy leads. This is not a marginal or
period-dependent failure.

---

## Was it at least risk-reducing? Yes — and that is all it is

This is the one place the strategy looks better, and it must be labelled correctly: **a
risk-management contribution, not a return-beating strategy.**

| Primary window, 10 bp | mean max drawdown | mean exposure | mean turnover | fills |
|---|---|---|---|---|
| BH | −33.74% | 100.0% | 1.00 | 1.0 |
| **LT** | **−8.01%** | **12.4%** | 1.54 | 1.3 |
| MT | −19.45% | 16.6% | 2.29 | 2.4 |

LT holds a position only about **12% of the time** and cuts maximum drawdown by roughly
three-quarters. On the return side it also gives up roughly three-quarters of the return.

**It does not survive as a risk-adjusted improvement either.** On the seven annual
walk-forward observations, the ratio of mean to standard deviation of annual net return is:

| Walk-forward, 10 bp | mean/yr | sd/yr | mean/sd |
|---|---|---|---|
| BH | +29.01% | 16.64 | **1.74** |
| `FILED` LT | +3.78% | 5.10 | 0.74 |
| `FILED` MT | +6.93% | 8.32 | 0.83 |

Buy-and-hold wins on annual volatility-adjusted return as well as on raw return. Levering
LT up to buy-and-hold's volatility does not close the gap — it would turn +3.78%/yr into
roughly +12%/yr against +29%/yr, and the drawdown advantage would shrink with it.

The honest statement is therefore narrow: **within a single nine-month window, LT reduced
drawdown substantially while earning less. That is a risk profile, not an edge.**

*(Caveat on power: seven annual observations is a very small sample for any ratio. It is
reported because the protocol asked for risk-adjusted metrics, and it is reported with
that caveat rather than suppressed.)*

---

## Costs, uncertainty and concentration

**Costs.** Turnover is low (LT ≈ 1.5 round-trip units per name over nine months), so the
result is insensitive to the cost assumption: LT moves from +20.94% at 10 bp to +20.67% at
25 bp, a **−0.27 pp** change for a 15 bp increase. **The conclusion does not depend on the
cost model.**

**Uncertainty.** Block-bootstrap 90% confidence intervals:

| | mean difference | 90% CI | names won |
|---|---|---|---|
| primary, FILED LT − BH | −14.39 pp | [−42.56, +10.16] | 5/9 |
| primary, FILED MT − BH | −33.82 pp | [−55.71, −15.51] | 1/9 |
| walk-forward, FILED LT − BH | −25.24 pp | [−33.81, −17.94] | 10/63 |
| walk-forward, FILED MT − BH | −22.08 pp | [−30.12, −15.21] | 16/63 |

On the nine-month window the LT interval is wide and just includes zero — nine names and
nine months cannot resolve a 14 pp gap. On the pooled walk-forward, 63 name-year blocks,
both intervals **exclude zero on the losing side**, including with errors clustered by
year ([−33.42, −17.17] and [−30.57, −13.46]). The stronger test is unambiguous.

**Concentration.** LT's primary-window return is not driven by one name: the best
contributor (Home Depot, +45.86%) is **24.3%** of the total across names, and three of the
nine (Apple, Costco, NVIDIA) returned exactly 0.00% because the model never went long.
Winners and losers are mixed at the name level (BLK +22.67 pp vs BH, HD +19.22, MA +24.26;
NVDA −126.46, AAPL −56.22), which is what a weak signal on nine names looks like.

---

## Data quality — five defects, and the check that catches them

The strategy cannot be fairly tested on a corrupt earnings panel, and the panel required
real work. Full detail in `research/outputs/PIT_DATA_METHODS.md`; the short version:

| # | Defect | Effect if unfixed |
|---|---|---|
| 1 | A fiscal period reappears in ~3 later filings (Apple mean 3.07) | Apparent reporting lag **389 days** instead of 32 |
| 2 | XBRL tags EPS cumulatively (Q1/H1/9M/FY), so standalone quarterly facts are incomplete and a standalone Q4 essentially never exists | TTM forms **once per year**; coverage silently collapses |
| 3 | Prices are retroactively split-adjusted, as-filed EPS is not | `Close/TTM` wrong by the split factor (**$22.41/share** on Apple) |
| 4 | De-duplicating on `(end, filed)` deletes one of a quarter and its half-year, which share an end date | **~40%** of standalone quarters silently discarded |
| 5 | Mixing accounting vintages within a fiscal year (Apple's FY2009 Q1/Q2 were never tagged as filed) | **7.5×** error in a single quarter's earnings |

**Verification, all measured rather than assumed:**

*One clarification, because two of these interact.* Before defect 4 was fixed, standalone-quarter
coverage looked like **roughly three-fifths**, and that figure was carried in earlier drafts. It
was an artefact: de-duplicating on `(end, filed)` was deleting many of the standalone facts whose
end date they shared with a half-year. With the key repaired, the final panel is **631 quarters,
562 of them directly tagged — 89.1%, not 60%.** Defect 4 was masquerading as defect 2. The
corrected figure is the one used everywhere below, and the broader sample in §6 confirms that
~89% is a *good* outcome, not a typical one.

- **Differencing route vs directly-tagged quarters:** 562 overlapping quarters, **98.2%
  within one cent**, mean absolute difference **0.0024 USD/share**. The one 0.06 gap
  (BlackRock) is explained: quarterly EPS need not sum to annual EPS because EPS divides
  by that period's diluted share count.
- **Sum of four quarters vs the fiscal-year figure:** 154 full years, mean absolute gap
  **0.0054**, maximum **0.06**.
- **Split boundaries recovered:** exactly five, and exactly the right ones — AAPL
  2014-07-23 (÷7) and 2020-10-30 (÷4), MA 2014-02-14 (÷10), NVDA 2021-08-20 (÷4) and
  2024-08-28 (÷10). No spurious detections.
- **Residual discontinuity monitor** — the check that caught Apple's missing 7:1 after
  two earlier fixes had failed. Final maximum one-day move in `log(Close/TTM)`: 0.099 to
  0.494 everywhere except NVIDIA at 0.841, which is **explained and is not a split** — its
  Q2 FY2011 was a **loss** of $0.00625/share, and the TTM more than doubled when that
  quarter rolled out of the window. No unexplained discontinuity remains.
- **Model self-tests pass**, including exact comparison of the posterior and pairwise
  posteriors against brute-force enumeration.
- **Measured reporting lag** (the quantity the study exists to get right): median **24–39
  days** by name, minimum 18–35. This replaces both the 90–135 day figure attributed to
  the paper and the 60-day lag assumed by the earlier correction. `LAG60` **over-corrects**.

**Two deviations from the frozen model code, both disclosed:**

1. The EM's backward recursion was unnormalised and **overflowed to `inf`** on the longest
   series, after which `gamma` became `inf/inf = NaN` and the model aborted. The fix
   rescales `beta` at each step. This is provably inert: `gamma` is renormalised across
   states at each time step and `xi` across transition triples, so both are invariant to
   any per-time rescaling, and the likelihood is built from the forward scales alone.
   **Verified empirically**: against the original recursion on 18 finite cases, the maximum
   relative likelihood difference was **2.7 × 10⁻¹⁶** and the maximum absolute `gamma`
   difference **5.6 × 10⁻¹⁵**.
2. The EM's "likelihood must not decrease" guard previously *raised and killed the run*.
   It now stops and keeps the best iterate, recording the event. **This triggered on 3 of
   108 fits — UnitedHealth, all three arms, at the longest training window** — a genuine
   EM degeneracy (the transition matrix collapses to ~4.5 × 10⁻¹⁰ and σ jumps 0.11 → 0.34
   while the likelihood drops from 1,751 to −401), not floating-point noise. **108/108
   fits complete**, and every degeneracy is written to
   `pit_study_primary_diagnostics.csv` with `converged=False`. Nothing is hidden.

---

## What this study does *not* prove

Stated plainly, because the opposite framing would be overclaiming:

1. **The 2020 window had been examined before.** Its results are reported as
   **exploratory findings on an already-examined window**, exactly as the corrected target
   document requires. They are not fresh out-of-sample evidence. The predeclared stronger
   test is the walk-forward, and that is why the verdict rests on it.
2. **Nine hand-picked names.** The paper chose them, and only nine of its twelve could be
   built point-in-time (ITUB, NTES and SAN file 20-F annually and carry no quarterly EPS).
   **No cross-sectional generality claim is possible and none is made.** This is a
   replication failure on the paper's own names, not a statement that the DBN approach is
   worthless everywhere.
3. **Residual restatement look-ahead.** Where a period was genuinely restated, the
   restated figure is dated from its original availability date. Fifteen periods, largest
   90.2% (NVIDIA), concentrated in 2009–2011, affecting **all arms identically** because
   the protocol holds EPS values fixed. Quantified in `PIT_DATA_METHODS.md` rather than
   waved at.
4. **Filing dates are not trading timestamps.** SEC `filed` says when a document reached
   the SEC, not when the market traded on it.
5. **A high backtest return is not proof of profitability, and neither is a low one.**
   What this study establishes is narrow and negative: on these nine names, on these two
   predeclared windows, with this model as written, the rule does not beat the matched
   benchmark. It does not establish that no PEAD-style rule could.

---

## Verdict against the frozen criteria

Not falsified only if the `FILED` arm's LT **or** MT beat matched buy-and-hold with a
block-bootstrap 90% CI excluding zero. Neither did, on either window.

| | primary 2020 | walk-forward |
|---|---|---|
| matched buy-and-hold | +35.32% | +29.01% |
| LT | +20.94% | +3.78% |
| MT | +1.51% | +6.93% |
| F1 (BH ≥ LT) | **True** | **True** |
| F2 (BH ≥ MT) | **True** | **True** |
| **falsified** | **yes** | **yes** |

**This is a falsification result.** The instructor's pipeline was already shown to be
broken in ways that would have prevented it from running at all; this study goes further
and shows that even a repaired, point-in-time, cost-aware version of the rule does not
beat simply holding the stocks. Combined with the earlier ETF work — where the same family
of rules failed against SPY in the holdout, and where the matched-benchmark comparison
reduced an apparent +9.33 pp edge to a confidence interval straddling zero — the
consistent conclusion is that the reported outperformance is an artefact of how it was
measured, not a property of the market.

---

## Artifacts

| File | Contents |
|---|---|
| `pit_study_console.txt` | full run log (36 KB) |
| `pit_study_verification.json` | verdict, self-test results, sha256 of every input |
| `pit_study_primary.csv` | every arm × name × strategy × cost × threshold cell |
| `pit_study_walkforward.csv` | 7 years × 9 names × 3 arms × 3 strategies × 3 cost levels |
| `pit_study_primary_diagnostics.csv` | training rows, fitted σ, EM iterations, convergence, log-likelihood |
| `pit_study_coverage.csv` | measured reporting lag per name, including the Costco source-coverage outlier |
| `pit_study_quarter_crosscheck.csv` | differencing route vs direct tags, per name |
| `pit_study_arm_differences.csv` | share of sessions where the arms use different earnings |
| `pit_study_pe_discontinuities.csv` | residual jump monitor with the NVIDIA loss-quarter explanation |
| `PIT_DATA_METHODS.md` | the five defects, their fixes, and the standing limitations |

Reproduce with `python -W ignore 10_dbn_pit_falsification.py` from `research/src`.
