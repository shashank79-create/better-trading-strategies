# A Point-in-Time Replication and Falsification Test of a Published DBN Trading Rule

**Prepared 2026-10-20.** All results below are reproducible from the scripts and configs named
in the Appendix. Every input file is hashed in a verification JSON alongside the run logs.

---

## Statement of result

The claim under examination is that a dynamic Bayesian network (DBN) trading rule applied to
quarterly earnings produces higher net cumulative return than buy-and-hold. In the original
write-up the rule is reported at **+27.78%** (long-only) and **+36.23%** (long/short) against
**+20.83%** for buy-and-hold.

This study tests that claim three ways, in increasing order of strength:

1. **Reproducibility.** The original pipeline, as supplied, does not run and does not compute
   what it reports. It contains a mis-specified EM step, an omitted transition term, a
   variance/standard-deviation error, hardcoded result constants, and a conclusion printed as
   an unconditional string. This is documented in §3.
2. **A repaired point-in-time test on the paper's own names.** Rebuilding the earnings panel
   from SEC filing dates, correcting five data defects, and running the model as written, the
   rule **does not beat matched equal-weight buy-and-hold** on either predeclared window. The
   shortfall is 14–34 percentage points in the primary window and 22–25 points per year in the
   seven-year walk-forward. Both frozen falsification criteria are met on both windows (§5).
3. **A source-level check.** The data defects are not confined to the nine names examined; they
   are properties of SEC's XBRL feed, measured on a mechanically selected sample of **119**
   companies (§6). Three of the five are **worse** outside mega-caps — standalone-quarter coverage
   falls from 89% to a 75% median, route disagreement rises from 1.8% to 13.3%, and the naive
   de-duplication key would delete **63.6%** of all fiscal periods. A **sixth** defect, found
   during that run, leaves 6 of 119 companies carrying per-share facts off by up to 55 million
   times their own median.

**The verdict is falsification, on this universe, under this protocol, on both predeclared
tests.** The claim is falsified; no assertion is made about the author's intent, and no general
claim is made that earnings-based trading rules cannot work.

A **fourth** check, on a different rule family, is in §7: a standard momentum rule, given the one
piece of price history the project had never used, also failed to beat its matched benchmark — and
lost to plain equal-weighting of the same assets.

The single most important substantive finding is negative and somewhat surprising: **the
look-ahead in the original pipeline is real, and it is not the explanation.** Replacing the
paper's implicit same-quarter earnings with true SEC filing dates moves the strategy by well
under one percentage point a year, while the shortfall against buy-and-hold is 22–26 points.
Even the version most favourable to the paper — look-ahead left in place — loses by a wide
margin.

---

## 1. What would count as a win

Stated before any test, and repeated because the rest of the document is measured against it:

- Success requires **net cumulative return greater than matched equal-weight buy-and-hold** on
  a primary untouched chronological test, **and** consistency across predeclared blocks.
- A **positive return that is smaller than the matched benchmark is not a win.** This is the
  most common way backtests mislead, and it is the specific error the comparison is designed
  to catch.
- An improvement that appears only in **risk-adjusted** terms must be described as a
  **risk-management contribution**, never as a return-beating strategy.
- Results from windows that have already been examined are **exploratory findings**. They are
  never presented as validated out-of-sample performance.

The "matched" qualifier matters. The original comparison is against a broad index. The
instructor's rule holds a portfolio of specific stocks, so the fair benchmark is the same
stocks, equally weighted, bought and held over the same window with the same execution and the
same costs. Beating a diversified index by tilting into a handful of stocks that happened to
perform well is not evidence of a rule; it is evidence of the tilt.

---

## 2. Why a fair test required rebuilding the data

The model consumes a price-to-earnings ratio. That makes it a test of *when earnings were
known*, and the original pipeline does not model that at all: it repeats a trailing-twelve-month
earnings figure across every session in the quarter (`np.repeat(ttm, NN)`), which makes the
figure available **89–91 days before the quarter even ends**, and 90–135 days before it is
published once a realistic reporting lag is added. The rule is therefore trading on information
it could not have had.

A fair test needs, for every fiscal period, two separate facts:

- **the value** — the earnings figure on a consistent accounting basis, and
- **the availability date** — the first date a market participant could have seen *some* valid
  figure for that period.

SEC's XBRL company-facts feed provides both, via the `filed` timestamp on each fact. But it
provides them through a data model that is hostile to exactly this use, and getting a usable
panel required finding and fixing five defects. Each is documented in
`research/outputs/PIT_DATA_METHODS.md`; the summary is:

| # | Defect | What it does if unfixed |
|---|---|---|
| 1 | A fiscal period reappears in roughly three later filings as a prior-period comparative | Reporting lag measured at **389 days** instead of 32 |
| 2 | XBRL tags EPS **cumulatively** (Q1 / H1 / 9M / FY), so many quarters have no standalone fact and Q4 essentially never does | The TTM forms once a year; coverage silently collapses |
| 3 | Prices are retroactively split-adjusted; as-filed EPS is not | `Close/TTM` wrong by the split factor — **$22.41/share** on Apple |
| 4 | De-duplicating on `(end, filed)` deletes one of a quarter and its half-year, which share an end date | **~40%** of standalone quarters silently discarded |
| 5 | Mixing accounting vintages within a fiscal year (Apple's FY2009 Q1 and Q2 were never tagged as filed, only as later restatements) | **7.5×** error in one quarter's earnings |

None of these is exotic. Defects 1 and 4 are ordinary keying mistakes. Defect 2 is a property
of the XBRL standard that any consumer must handle. Defect 3 is the classic split-adjustment
trap. Defect 5 is the subtle one, and it is the reason the panel uses each period's **latest**
vintage rather than its first: the first-vintage approach mixes accounting bases within a
single fiscal year and produced, for Apple FY2009 Q3, 0.0064 against a directly tagged 0.0482.

### 2.1 Verification, measured rather than assumed

The panel is not taken on trust. Five independent checks:

| Check | Result |
|---|---|
| Differencing route vs directly-tagged quarters | 562 overlapping quarters, **98.2% within one cent**, mean absolute difference **0.0024** |
| Four quarters summed vs the reported fiscal year | 154 years, mean absolute gap **0.0054**, maximum **0.06** |
| Split boundaries recovered | exactly five, and exactly the right ones: AAPL 2014-07-23 (÷7) and 2020-10-30 (÷4), MA 2014-02-14 (÷10), NVDA 2021-08-20 (÷4) and 2024-08-28 (÷10); **no spurious detections** |
| Residual jump monitor on `log(Close/TTM)` | no unexplained discontinuity; the single outlier (NVDA, 0.841) is a **loss quarter** rolling out of the TTM, not a split |
| Model self-tests | posterior and pairwise posteriors match brute-force enumeration exactly |

Measured reporting lag — the quantity the whole exercise exists to get right — is a **median of
24–39 days** by name, minimum 18–35. This sits between the paper's implicit zero and the 60-day
lag assumed by an earlier "corrected" attempt; the 60-day model **over-corrects**.

---

## 3. The original pipeline does not compute what it reports

Independent of any market question, the supplied code has defects that prevent it from
producing its stated numbers. Each was isolated and reproduced:

| Defect | Measurement |
|---|---|
| EM converges to log-likelihood **−15,480.4** where the true parameters score **−71.8** | **215× worse** on synthetic data with known parameters |
| Transition matrix omits the `W[i,j]` term | maximum absolute difference from the textbook transition probability **0.601145** |
| `emsigma` returns a **variance** consumed as a **standard deviation** | true σ = 0.25 returned as **0.060279**; likelihood about 4.1× too sharp |
| Earnings applied before they existed | **89–91 days** minimum look-ahead, 90–135 with a realistic reporting lag |
| `cell_09` returns **hardcoded constants** (`pe_star=18.50`, `bh=0.05`, `lt=0.05`, `mt=0.12`); the real call is commented out | the reported figures cannot originate from the model |
| `cell_10` lines 328–331 print the conclusion as an **unconditional literal string** | the conclusion is written, not computed |
| Stored outputs | **zero successful ones**; the notebook's only stored output is an error, with execution counts `[3, None, …]` |
| Universe selection | the twelve names were selected **on test-period performance** (p. 850) |

These are statements about the artefact, not about the person. The practical consequence is
that the reported +27.78% / +36.23% cannot be treated as measurements of anything, which is why
a fresh, corrected test is necessary rather than a rerun.

That test is the subject of §4–§5.

---

## 4. Design of the point-in-time test

The design holds everything fixed except **one** variable: when earnings became available.

| Arm | EPS availability date | Meaning |
|---|---|---|
| `IMMEDIATE` | end of the fiscal quarter | what the original pipeline effectively does |
| `LAG60` | quarter end + 60 days | the lag assumed by the earlier correction |
| `FILED` | **the real SEC filing date** | the true point-in-time date, measured |
| `BH` | — | matched equal-weight buy-and-hold on the same names |

EPS **values** are identical across arms; only the date on which they enter the model changes.
That isolates timing as completely as the data allows.

- **Universe.** The paper's twelve names, of which **nine** can be built point-in-time: AAPL,
  ADBE, BLK, COST, HD, MA, MCD, NVDA, UNH. ITUB, NTES and SAN file Form 20-F annually and carry
  **no quarterly EPS** in CompanyFacts, so they cannot enter a quarterly model at all.
- **Windows.** Primary **2020-01-01 → 2020-09-30**; walk-forward **2014–2020**, evaluated year
  by year (7 blocks × 9 names = 63 name-year observations).
- **Execution.** Decide at month-end close using only facts filed on or before that date;
  execute at the next session's open. No same-bar fills.
- **Costs.** 10 bp per side primary; 25 and 50 bp as sensitivity.
- **Model.** The corrected DBN code, unmodified except for two disclosed changes (§4.1).
- **Success criterion, frozen.** Falsified unless the `FILED` arm's LT **or** MT beats matched
  buy-and-hold with a block-bootstrap 90% confidence interval excluding zero.

The windows were fixed in `PROTOCOL_v2.0_DBN_PIT_FROZEN.md` before the run. The 2020 window had
been examined earlier in the project, so its results are reported as **exploratory**. **The
walk-forward is the predeclared stronger test, and the verdict rests on it.**

### 4.1 Two disclosed deviations from the model code

Both were necessary to obtain results at all, and both are reported rather than buried:

1. **Backward recursion rescaled.** The EM's backward pass was unnormalised and overflowed to
   `inf` on the longest series, after which `gamma` became `NaN` and fitting aborted. Rescaling
   `beta` at each step is provably inert: `gamma` is renormalised across states and `xi` across
   transition triples at every step, and the likelihood is built from the forward scales alone.
   **Verified empirically** against the original recursion on 18 finite cases: maximum relative
   likelihood difference **2.7 × 10⁻¹⁶**, maximum absolute `gamma` difference **5.6 × 10⁻¹⁵**.
2. **EM monotonicity guard.** The guard that raised an exception on a likelihood decrease now
   stops and keeps the best iterate, recording the event. It triggered on **3 of 108 fits**
   (UnitedHealth, all three arms, longest training window) — a genuine EM degeneracy, not
   floating-point noise: the transition matrix collapses to ~4.5 × 10⁻¹⁰ and σ jumps 0.11 → 0.34
   while the likelihood falls from 1,751 to −401. **108/108 fits complete**, and all three
   degeneracies are written to `pit_study_primary_diagnostics.csv` with `converged=False`.

---

## 5. Results

### 5.1 Headline

| Test | Strategy | Return | Matched buy-and-hold | Difference |
|---|---|---|---|---|
| Primary 2020, 10 bp | LT | **+20.94%** | **+35.32%** | **−14.39 pp** |
| Primary 2020, 10 bp | MT | **+1.51%** | **+35.32%** | **−33.82 pp** |
| Walk-forward 2014–2020, 10 bp, per year | LT | **+3.78%** | **+29.01%** | **−25.24 pp** |
| Walk-forward 2014–2020, 10 bp, per year | MT | **+6.93%** | **+29.01%** | **−22.08 pp** |

Annualised for comparability, the primary window is LT **+28.9%/yr** against buy-and-hold
**+49.7%/yr**. Both frozen criteria, F1 (BH ≥ LT) and F2 (BH ≥ MT), are `True` on **both**
windows.

**A positive return smaller than the matched benchmark is not a win.** LT's +20.94% is not a
win: holding the same nine stocks, with no model, no signal and nine trades, returned +35.32%.

### 5.2 Consistency across predeclared blocks

Matched buy-and-hold beat **both** LT and MT in **7 of 7 years**:

| Year | BH | LT | MT | BH beats both |
|---|---:|---:|---:|---|
| 2014 | +20.25 | +5.58 | +11.93 | yes |
| 2015 | +19.42 | +3.06 | +9.97 | yes |
| 2016 | +35.65 | +5.00 | +7.82 | yes |
| 2017 | +45.82 | 0.00 | +2.91 | yes |
| 2018 | +0.28 | −5.07 | −3.68 | yes |
| 2019 | +46.34 | +7.28 | +20.62 | yes |
| 2020 | +35.32 | +10.57 | −1.06 | yes |

There is no block in which the strategy leads. This is not a marginal or period-dependent
failure.

*Why the 2020 walk-forward row differs from the primary result for the same months:* the
walk-forward is retrained every year and, for year *Y*, fits on data through *Y−2* and selects
thresholds on *Y−1*. The 2020 row therefore trains through 2018-12-31 with thresholds from 2019,
while the primary test trains through 2019-12-31 with thresholds from 2018–2019. Both figures are
reported as computed; neither is adjusted to match the other.

### 5.3 The look-ahead is real and is not the explanation

The arms are genuinely different objects: in **36.9% of all trading sessions** the `FILED` arm
uses a different trailing-twelve-month earnings figure than `IMMEDIATE`. They are not the same
test run three times.

| Walk-forward, per year, 10 bp | LT | MT |
|---|---:|---:|
| `IMMEDIATE` (the original look-ahead) | +3.21% | +6.81% |
| `LAG60` | +4.31% | +6.99% |
| `FILED` (correct, measured) | +3.78% | +6.93% |
| **matched buy-and-hold** | **+29.01%** | **+29.01%** |

Correcting the timing moves the strategy by **well under one percentage point a year**. The
shortfall against buy-and-hold is **22–26 points**. Even leaving the look-ahead in place — the
version most favourable to the paper — the strategy loses by an enormous margin.

The look-ahead is therefore **worth documenting and is not the cause of the claimed result**.
The claim fails for reasons that have nothing to do with earnings timing.

### 5.4 Uncertainty

| | mean difference | 90% CI | name-blocks won |
|---|---|---|---|
| primary, FILED LT − BH | −14.39 pp | [−42.56, +10.16] | 5/9 |
| primary, FILED MT − BH | −33.82 pp | [−55.71, −15.51] | 1/9 |
| walk-forward, FILED LT − BH | −25.24 pp | [−33.81, −17.94] | 10/63 |
| walk-forward, FILED MT − BH | −22.08 pp | [−30.12, −15.21] | 16/63 |

On the nine-month window the LT interval is wide and just includes zero: nine names and nine
months cannot resolve a 14-point gap. On the pooled walk-forward, 63 name-year blocks, both
intervals **exclude zero on the losing side** — including with errors clustered by year
([−33.42, −17.17] and [−30.57, −13.46]). The stronger test is unambiguous.

### 5.5 Was it at least risk-reducing? Yes, and that is all it is

| Primary window, 10 bp | mean max drawdown | mean exposure | mean turnover |
|---|---:|---:|---:|
| BH | −33.74% | 100.0% | 1.00 |
| **LT** | **−8.01%** | **12.4%** | 1.54 |
| MT | −19.45% | 16.6% | 2.29 |

LT holds a position only about **12% of the time** and cuts maximum drawdown by roughly
three-quarters. It also gives up roughly three-quarters of the return.

**It does not survive as a risk-adjusted improvement either.** Across the seven annual
walk-forward observations, the ratio of mean to standard deviation of annual net return is
**1.74 for buy-and-hold** against **0.74 (LT)** and **0.83 (MT)**. Levering LT to buy-and-hold's
volatility would turn +3.78%/yr into roughly +12%/yr against +29%/yr, and the drawdown
advantage would shrink with it.

The honest statement is narrow: **within a single nine-month window, LT reduced drawdown
substantially while earning less. That is a risk profile, not an edge.** Seven annual
observations is a very small sample for any ratio; it is reported because the protocol asked
for it, and with that caveat rather than suppressed.

### 5.6 Costs and concentration

Turnover is low, so the result is insensitive to the cost model: LT moves from **+20.94% at
10 bp to +20.67% at 25 bp**, a **−0.27 pp** change. **The conclusion does not depend on costs.**

LT's primary-window return is not the product of one name: the best contributor (Home Depot,
+45.86%) is **24.3%** of the total, and three of the nine (Apple, Costco, NVIDIA) returned
exactly **0.00%** because the model never went long. Winners and losers are mixed at the name
level (BLK +22.67 pp vs BH, HD +19.22, MA +24.26; NVDA −126.46, AAPL −56.22). That is what a
weak signal on nine names looks like.

---

## 6. Are the data defects a property of the source, or of nine mega-caps?

The obvious objection to §2 is that nine hand-picked large caps may not represent the feed. So
the same measurement was repeated on a sample chosen **mechanically before any data was seen**
(`research/config/DEFECT_SCALE_v1.0_FROZEN.md`):

- every **40th** entry of SEC's `company_tickers.json` when sorted by CIK — positions 0, 40, 80…
  — which spans the whole registry from early registrants to recent IPOs;
- **201 candidates**, **201 downloaded, 0 failures**;
- **119 met the inclusion rule** (59.2%), against a protocol floor of 60;
- exclusions, all counted: 40 with no `USD/shares` EPS facts, 22 with no CompanyFacts endpoint,
  20 with fewer than 8 distinct periods.

**This measurement uses no prices and computes no returns.** That is deliberate: it keeps the
survivorship problem out of the result entirely, since none of the quantities below require a
price series.

### 6.1 The five defects, nine names versus the sample

| # | Measure | Nine names | Systematic sample |
|---|---|---|---|
| M1 | Standalone-quarter coverage | **89.1%** (562/631) | **83.2%** pooled, **75.0%** median company; **110 of 119** below 100% |
| M2 | Apparent lag inflation | 389 d vs 32 d (**12.2×**) | **395 d** vs **40 d** (**9.96×** median; 107 of 119 above 3×) |
| M3 | Direct vs differenced disagree by >1¢ | **1.8%** of quarters | **13.3%** of quarters (440/3,313; 13.0% excluding the six companies in §6.2); **88 of 119** companies affected |
| M4 | Splits recovered | 5 in 9 names (0.56/name) | **90 in 119** (0.76/company), 44 companies |
| M5 | Periods a naive `(end, filed)` key would delete | ~40% of standalone quarters | **63.6%** of all distinct periods (4,659); **114 of 119** companies affected |

**Every measure that differs materially runs the same way: the sample is worse, and the nine
names were a favourable case.** Large, well-resourced filers tag more thoroughly (89% vs a 75%
median) and reconcile more cleanly (1.8% vs 13.3% route disagreement). The other two measures —
M2's lag inflation (12.2× vs 9.96×) and M4's split rate (0.56 vs 0.76) — are effectively
indistinguishable, and both are mechanical properties of how a filer tags or splits, which
company size does little to change. Defects 4 and 5 are near-universal in the sample: a naive key
destroys most of the panel for 114 of 119 companies, and 110 of 119 companies have at least one
quarter with no standalone tag.

**Consequence for §5:** if the data were worse outside the nine names, then the falsification
result was obtained on the *cleanest* slice of the source. The negative verdict is therefore not
an artefact of bad data; the data only gets harder from here.

### 6.2 A sixth defect, found during the scaling run and not predeclared

The sample's upper tail was not vintage-mixing error. **ICE carries `EarningsPerShareDiluted` =
120,000,000.00 USD/share** against a true EPS near $2.17 — the filer appears to have tagged a
dollar total in the per-share element. `KGS` reports 495,550.00 against a median of 0.39.

This is a **mis-scaled or mis-tagged fact in the filer's own XBRL**, and no amount of careful
keying repairs it. It needs an explicit magnitude screen. It was not anticipated in the frozen
protocol, so it is reported as a **post-hoc diagnostic**
(`research/src/13_source_scale_audit.py`) with the screen stated so a reader can recompute it:

> a fact is implausible if `|val| > 1000 × the company's own median |val|` **and** `|val| > 100`

| Result | Value |
|---|---|
| Companies affected | **6 of 119 (5.0%)** |
| Implausible facts | **58** |
| Largest ratio to own median | **55,299,539×** (ICE) |
| Others | KGS 1.27×10⁶, PACK 1.59×10⁵, GPUS 2.54×10⁴, ACFN 9,950×, SXTC 1,200× |

A 5% contamination rate matters because it is **silent**. Nothing in the feed marks the value as
suspect; it parses, it has a valid `filed` date, and it produces a plausible-looking price-to-
earnings ratio. Only a scale check against the company's own history catches it.

### 6.3 What this does and does not establish

- **Establishes:** the five defects documented in §2 are general properties of the feed, not
  artefacts of nine large caps, and **three of the five are worse** in the broader sample. A
  sixth defect exists at a 5% company rate.
- **Does not establish:** anything about returns, signal quality, or profitability. By design.
- **Does not establish** defect rates for all US filers. `company_tickers.json` lists **current**
  registrants, so dead companies are largely absent and the sample is survivorship-selected.
  Survivorship biases return estimates, not the structural properties measured here; and since
  surviving filers have better reporting, the measured rates are a **lower bound**.
- **One systematic sample, not a census**, and descriptive counts rather than estimates of a
  population parameter. No significance test is reported because none is meaningful here.

The practical implication for anyone building an earnings panel from this source is blunt:
**five of the six defects are invisible without a deliberate check, and the checks are not
optional.**

---

## 7. A second strategy family, on the only untouched window

Everything in §5 concerns one rule family. The obvious objection is that the DBN is simply the
wrong rule, and that a standard, well-documented strategy would beat the benchmark.

The project held exactly one unused price history: the ETF panel's `2003-01-02 → 2007-06-29`
slice. It was spent on **one test of one rule**, predeclared in
`PROTOCOL_v3.0_MOMENTUM_2003_FROZEN.md`.

The rule: 12-1 cross-sectional momentum among the seven non-cash assets, absolute trend filter,
top 4 equal weight, `SHY` if none qualify, monthly rebalance. The benchmark: matched equal-weight
buy-and-hold on the same eight assets, weights drifting.

| 2004-02-02 → 2007-06-29, 10 bp/side | Net return | Vol | Sharpe | Max DD |
|---|---:|---:|---:|---:|
| Momentum (top 4 + trend filter) | **+27.73%** | 11.06% | 0.674 | −11.66% |
| **Matched EW-8 buy-and-hold** | **+31.06%** | 6.83% | 1.211 | −6.76% |
| EW-7 risky, monthly rebalanced (reference) | +33.80% | 7.46% | 1.197 | −7.44% |

**It failed by −3.33 pp, and it failed informatively: it did worse than doing nothing — including
doing nothing with the same assets.** Simply equal-weighting the seven risky assets returned
+33.80% with lower volatility and a shallower drawdown. The selection step destroyed about **6
points** of return and added roughly **half again** the volatility.

The 90% CI on the paired daily mean difference is **[−1.63, +1.29] bp** — it straddles zero. Under
the same standard applied to R2 in §1, that is not a win. It is reported as a failure anyway,
because the point estimate and every risk metric agree.

Two caveats, stated rather than buried. The window is **3.41 years, one pre-crisis bull market,
with no crisis**, so the trend filter never fired: the portfolio was fully invested in all 41
months, and the rule's only interesting claim was never tested. And the window is **mildly
benchmark-contaminated** — SPY's total return was printed while checking data availability, before
the protocol was frozen. No strategy return existed at that point.

The result echoes §5.3. **The benchmark is not a straw man.** A 50/50 equity–bond basket
rebalanced six times a year beat an active rule that traded 41 times, before its costs.

Full detail: `outputs/MOMENTUM_2003_RESULTS.md`.

---

## 8. What this study does not show

Stated plainly, because the opposite framing would be overclaiming:

1. **The 2020 window had been examined before.** Its results are exploratory, not fresh
   out-of-sample evidence. The verdict rests on the walk-forward, which was predeclared as the
   stronger test.
2. **Nine hand-picked names.** The paper chose them, and only nine of twelve could be built
   point-in-time. **No cross-sectional generality claim is possible and none is made.** This is
   a replication failure on the paper's own names, not a statement that DBN methods are
   worthless everywhere.
3. **Residual restatement look-ahead.** Where a period was genuinely restated, the restated
   figure is dated from its original availability date. Fifteen periods, largest 90.2% (NVIDIA),
   concentrated in 2009–2011, affecting **all arms identically** because the protocol holds EPS
   values fixed.
4. **Filing dates are not trading timestamps.** SEC `filed` records when a document reached the
   SEC, not when the market traded on it.
5. **A high backtest return is not proof of profitability, and neither is a low one.** What is
   established is narrow and negative: on these nine names, on these two predeclared windows,
   with this model as written, the rule does not beat the matched benchmark. It does not
   establish that no earnings-based rule could.

### 8.1 Why the broader test could not be run

A survivorship-free test across many companies would be the natural next step, and it is not
available here for one specific reason: **price histories for delisted companies.** SEC
fundamentals are free and complete, but returns require prices, and every free price source
tested returns nothing for dead tickers — **9 of 10** publicly documented closed funds produced
no history at all, and the tenth was a different instrument reusing the ticker. The one broad
panel available in the project is survivorship-selected beyond doubt: of 7,786 symbols, **zero
end before 2015**, where a survivorship-free panel shows thousands of deaths per year. Any
return computed on it is computed on companies that all survived, which is exactly the bias that
manufactures backtest profits.

The blocker is a data licence (CRSP or a commercial survivorship-free vendor). No such licence
is available to this study. That is a documented constraint, not a gap in the analysis.

---

## 9. Conclusion

Three findings, in order of confidence:

1. **The supplied pipeline cannot have produced its reported numbers.** The EM is mis-specified
   (215× worse likelihood than truth), the transition matrix omits a required term, the standard
   deviation is a variance, the earnings are available 89–91 days before the quarter ends, the
   "pipeline" returns hardcoded constants, and the conclusion is a literal string. This is a
   property of the artefact and is verifiable by anyone with the files.

2. **A repaired, point-in-time, cost-aware version of the rule does not beat matched
   buy-and-hold.** It loses by 14–34 points in the primary window and 22–25 points per year over
   seven years, in 7 of 7 years, with walk-forward confidence intervals excluding zero. The
   version with the look-ahead left in loses just as badly.

3. **The look-ahead is real but is not the explanation.** Correcting it moves the annual result
   by under one point against a 22–26 point shortfall. The claim fails for reasons unrelated to
   earnings timing.

The constructive reading is not that earnings rules are worthless. It is narrower and more
useful: **a positive return is not evidence of skill, and the only way to tell the difference is
to compare against the trade you could have made instead.** Here, the alternative — hold the
same stocks and do nothing — was not merely better. It was better in every year.

The claim is falsified. That is the finding, and it is backed by measurement rather than by
preference.

---

## Appendix — reproduction

| Item | Location |
|---|---|
| Runtime | Python 3.11.9, pandas 2.3.3, numpy 2.4.4 |
| Price input | `daily_prices.xls` (tab-separated), 2011-01-03 → 2020-09-30, 9 usable names |
| EPS source | SEC CompanyFacts, `EarningsPerShareDiluted [USD/shares]`, true `filed` dates |
| Frozen protocol (PIT) | `research/config/PROTOCOL_v2.0_DBN_PIT_FROZEN.md` |
| Frozen protocol (defect scale) | `research/config/DEFECT_SCALE_v1.0_FROZEN.md` |
| Frozen protocol (momentum) | `research/config/PROTOCOL_v3.0_MOMENTUM_2003_FROZEN.md` |
| PIT study code | `research/src/10_dbn_pit_falsification.py` |
| Defect-scale code | `research/src/12_scale_defect_measurement.py` |
| Source-magnitude audit (post-hoc) | `research/src/13_source_scale_audit.py` |
| Momentum test (untouched window) | `research/src/14_momentum_2003.py` |
| Momentum results | `research/outputs/MOMENTUM_2003_RESULTS.md` |
| Results | `research/outputs/PIT_STUDY_RESULTS.md` |
| Defect-scale results | `research/outputs/DEFECT_SCALE_RESULTS.md` |
| Data methods | `research/outputs/PIT_DATA_METHODS.md` |
| Raw run logs | `research/outputs/pit_study_console.txt`, `pit_study_run_log.txt` |
| Data tables | `research/outputs/pit_study_*.csv` |
| Hashes and verdict | `research/outputs/pit_study_verification.json` |

Run with output redirected; the EM emits a large volume of overflow warnings that are expected
and handled:

```
python -W ignore 10_dbn_pit_falsification.py > pit_study_console.txt 2>&1
python -W ignore 12_scale_defect_measurement.py
```

No result in this document depends on a random seed except the bootstrap confidence intervals,
which use seed 20261019 and 20,000 draws.
