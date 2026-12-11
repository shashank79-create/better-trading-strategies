# Methods Note — Reconstructing point-in-time quarterly EPS from SEC XBRL

**2026-10-19.** Written for the nine-name point-in-time DBN study
(`PROTOCOL_v2.0_DBN_PIT_FROZEN.md`). Every claim below was measured on the actual data,
not assumed.

---

## Why this document exists

The nine-name study needed the one thing the instructor's pipeline did not have:
**quarterly EPS stamped with the date it actually became public**. SEC XBRL
CompanyFacts is the only free source that carries a true `filed` date, so the study uses
it. Building it correctly turned out to involve **five** non-obvious defects, each of
which silently produces a plausible-looking but wrong panel. Four of the five were found
only by an independent cross-check disagreeing with the primary route; the fifth was
found by a residual-discontinuity monitor. They are recorded here because anyone
reproducing this work will hit all five.

The order below is the order in which they surfaced, which is also roughly the order of
how much damage each does.

---

## Defect 1 — the same fiscal period appears in ~3 later filings

XBRL facts are not filed once. A quarter-end reappears as a **prior-period comparative**
in subsequent 10-Qs and 10-Ks, each time with a new `filed` date.

Measured on Apple: a fiscal quarter-end appears in 1 to 5 separate filings (mean 3.07).

**How it fails.** Taking `filed − period_end` as the reporting lag gives a **median of
389 days** for Apple instead of 32. The value is not wrong; the *date* is, by an order of
magnitude. A study using that lag would conclude fundamentals become available roughly a
year late and would understate the paper's look-ahead to near zero.

**Fix.** One row per fiscal period = the **earliest** `filed` for that period.

---

## Defect 2 — XBRL tags EPS cumulatively, not per quarter

`EarningsPerShareDiluted` is tagged for **cumulative year-to-date windows**: Q1, H1, 9M,
FY. It is not reliably tagged for each standalone quarter, and a standalone fourth
quarter essentially never exists because the 10-K reports the full year.

**How it fails.** Filtering to a narrow day window and summing rolling groups of four
looks reasonable and is wrong: the remaining quarters are not consecutive, the gap
pattern becomes **91 / 91 / 182** days, a four-quarter TTM window can form only **once
per year**, and panel coverage silently collapses (Costco became unusable entirely).

**Fix.** Difference the cumulative series, and note that this is *also* the correct
availability model — each quarter becomes public exactly when the filing that reveals it
is made:

```
q1 = Q1            available on the Q1 10-Q filing date
q2 = H1 − Q1       available on the Q2 10-Q filing date
q3 = 9M − H1       available on the Q3 10-Q filing date
q4 = FY − 9M       available on the 10-K filing date
```

**A 60–130 day window is required**, not 60–100. Costco and other retailers run a
**12/12/16/12-week** fiscal calendar, so one quarter each year is **112 days** long (and
two others are 83) and a 60–100 filter silently discards them.

---

## Defect 3 — prices are split-adjusted, as-filed EPS is not

Price files from any retail vendor are **retroactively** split-adjusted; as-filed EPS is
not. Measured on Apple, the ratio between the 2013-10-30 filing and the 2014-10-27 filing
for the same fiscal period is exactly **7.00** (FY2013: 39.75 → 5.68); Mastercard's is
**10.0**. Unfixed, `Close / TTM` is wrong by the split factor for every period before a
split — a **22.41 USD/share** discrepancy on Apple, which made the EM's emissions
underflow and abort. The model behaved as a canary for bad data.

**Fix — and this is where the first three attempts were wrong.**

Detecting a split requires a period that two consecutive filings report on different
bases. The correct rule is: **the boundary is the earliest filing that reports
post-split figures.** Five rules are load-bearing:

1. **Group by `(start, end)`, never by `end` alone.** A 90-day quarter, a 180-day half, a
   270-day nine-month and a 365-day year share end dates, and comparing across them
   produces ratios near **1/2** and **2/3** that look exactly like splits. This produced
   two spurious "1/2 splits" for BlackRock.
2. **The ratio must be CENT-EXACT.** A split is the *same number* on a rescaled basis, so
   `|v_B − c·v_A|` can only reflect each value being rounded to the cent, i.e. ≤ 0.011.
   A relative tolerance is not enough: Apple's FY2010 retrospective revenue-recognition
   adoption restated prior periods by ratios of **1.2649** and **1.4889**, which match
   1.25 and 1.5 to within 1.2% and 0.7% but miss cent-exactness by **0.08** and **0.015**.
   Accepting them as splits scaled every pre-2010 Apple EPS by 1.25 and then 1.5.
3. **Do not chain per-filing ratios.** Chaining accumulates rounding across edges and
   spread Apple's 1/7 factor over 0.142704…0.142966, injecting a basis error on top of
   the split. Take the single earliest boundary instead.
4. **Do not date the split at the first *restatement* of an older period.** For Apple
   that is 2014-10-27, four months after the 7:1 became effective (2014-06-09). The Q3
   10-Q filed **2014-07-23** already reports post-split, so scaling "everything filed
   before 2014-10-27" divided it by 7 a second time — producing a **−0.69 EPS quarter for
   a profitable company** and a 1.21 jump in `log(Close/TTM)`.
5. **Value = the LAST vintage × that vintage's basis; availability = the FIRST filing.**
   Using the first *vintage* looks safer and is not: see Defect 5.

**Recovered boundaries, final run** — exactly the genuine events, and no others:

| name | boundary | factor | corresponds to |
|---|---|---|---|
| AAPL | 2014-07-23 | 0.142857 | 7:1, effective 2014-06-09 |
| AAPL | 2020-10-30 | 0.25 | 4:1, effective 2020-08-31 |
| MA | 2014-02-14 | 0.1 | 10:1, effective 2014-01 |
| NVDA | 2021-08-20 | 0.25 | 4:1, effective 2021-07-20 |
| NVDA | 2024-08-28 | 0.1 | 10:1, effective 2024-06-10 |

Adobe, BlackRock, Costco, Home Depot, McDonald's and UnitedHealth have none — correct
for that window. Note the boundaries are the **first post-split filing**, not the
effective date; since no filing exists between the two, the classification of every
filing is exact.

---

## Defect 4 — an `(end, filed)` de-duplication key deletes real quarters

A single 10-Q reports **both** a 90-day quarter and the 180-day half that ends on the
same date. De-duplicating on `(end, filed)` therefore silently deletes one of the two.

Measured: the directly-tagged quarter count per name rises from ~40 to ~67 once the key
is corrected to `(start, end, filed)`. Nearly **half** of all standalone quarters were
being discarded, and the discarded half was not random — it was exactly the quarters
whose end date was shared with a cumulative period.

---

## Defect 5 — mixing vintages within one fiscal year

**The most damaging defect, and the one that produced a 7.5× error.**

XBRL coverage for these names effectively begins around 2009–2010, and for the earliest
years **Apple never tagged its as-filed interim figures at all**. FY2009 Q1 and Q2 exist
*only* as restated comparatives in the FY2010 filings (first filed 2010-01-25 and
2010-04-21) on the post-ASU-2009-13 revenue-recognition basis, while Q3 and 9M were
tagged as-filed on 2009-07-22 on the pre-adoption basis.

Differencing the first vintages therefore subtracts two periods on *different accounting
bases*:

```
Q3  = 9M(first vintage) − H1(first vintage) = 4.47/28 − 4.29/28 = 0.0064
Q3  = direct tag                                            = 0.0482
```

A **7.5× error in a single quarter**, which surfaces as a spurious jump in
`log(Close/TTM)`. The panel must be built on one consistent vintage.

**Fix.** Take each period's **latest** vintage. Every quarter of Apple FY2009 then lands
on the restated basis — 2.50 + 1.79 + 2.01 + 2.77 = **9.07** against a restated FY of
**9.08** — and the inconsistency disappears.

**What this costs, stated plainly.** Where a period was genuinely restated — not merely
rescaled by a split — the restated number is dated from the **original availability
date**. That is a mild look-ahead. It is unavoidable if the panel is to be internally
consistent, and it **affects every arm identically** because the protocol holds EPS
values fixed across `IMMEDIATE`, `LAG60` and `FILED`. Its size is measured, not waved at:

| name | periods restated (non-split) | largest | median |
|---|---|---|---|
| AAPL | 2 | 44.4% | 42.6% |
| NVDA | 4 | 90.2% | 5.1% |
| MCD | 1 | 1.6% | 1.6% |
| BLK | 8 | 0.43% | 0.38% |

Fifteen periods in total, concentrated in 2009–2011. A split, by contrast, is *not*
look-ahead in this sense: it rescales price and EPS together, leaving `Price/EPS`
unchanged.

---

## Two properties that look like errors and are not

Both were investigated and both are genuine, so neither is "fixed".

**(a) A fiscal year's four quarterly EPS figures need not sum to its annual EPS.** EPS
divides earnings by *that period's* diluted share count, so a shrinking count makes the
quarters sum to more than the year. BlackRock FY2017: 5.21 + 5.20 + 5.76 + 14.01 =
**30.18** against a reported **30.12**. Measured across **154 full fiscal years**, the
mean absolute gap is **0.0054** USD/share and the maximum is **0.06** (all BlackRock).

**(b) A TTM can jump when a *loss* quarter enters or leaves the window.** NVIDIA's Q2
FY2011 (ending 2010-08-01) was **−0.00625**/share. Its TTM therefore went
`−0.00625 + 0.00375 + 0.00725 + 0.00550 = 0.01025` → `0.00375 + 0.00725 + 0.00550 +
0.00625 = 0.02275` when that quarter rolled out on 2011-08-25 — a 0.841 jump in
`log(Close/TTM)`, the largest of any name. It is a real earnings event, and 0.841 matches
none of log 2, log 4, log 7 or log 10.

---

## Final construction

```
value        = the directly-tagged 90-day fact where one exists, else the differenced
               cumulative figure
availability = the EARLIEST date the quarter could be known by EITHER route
```

Preferring the direct tag removes the differencing rounding. Taking the earliest
availability matters more than it looks: **Apple first tagged FY2009 Q4 as a standalone
figure only in the FY2010 10-K filed 2010-10-27, 396 days after the quarter ended** — but
the FY2009 10-K filed 2009-10-27 reported the full year and the 9M, so Q4 was derivable
that day. Keying availability to the direct tag alone would have handed the `FILED` arm a
13-month delay no investor experienced, and would have measured XBRL tagging practice
instead of when earnings reached the market.

Final panel: **631 quarters, 562 of them directly tagged.**

---

## Verification

**(1) The differencing route against direct tags**, 562 overlapping quarters:

| | result |
|---|---|
| Within 1 cent | **98.2%** |
| Mean absolute difference | **0.0024** USD/share |
| Maximum | 0.06 (BlackRock — property (a) above) |

Run against the *differencing* route specifically. Running it against the finished panel
would compare the direct tags with themselves and prove nothing.

**(2) Sum of the four quarters against the fiscal-year figure** — 154 full years,
mean absolute gap **0.0054**, max **0.06**.

**(3) Residual discontinuity monitor.** A *missed* split would remain visible as a
one-day jump in `log(Close/TTM)` of log 2 = 0.693, log 4 = 1.386, log 7 = 1.946 or
log 10 = 2.303, far outside ordinary PE variation. This is the check that caught Apple's
7:1 still being missed after the first two fixes. Final maximum jumps:

| | AAPL | ADBE | BLK | COST | HD | MA | MCD | NVDA | UNH |
|---|---|---|---|---|---|---|---|---|---|
| max \|Δlog(Close/TTM)\| | 0.178 | 0.494 | 0.355 | 0.099 | 0.221 | 0.236 | 0.188 | **0.841** | 0.216 |

Only NVIDIA exceeds 0.69, and it is property (b) above, not a split. **No unexplained
discontinuity remains.**

---

## Measured reporting lag — the number the study turns on

First-filed date minus fiscal quarter end, in days:

| name | min | median | mean | max |
|---|---|---|---|---|
| Apple | 25 | **32** | 31.1 | 37 |
| Adobe | 25 | 26 | 33.4 | 56 |
| BlackRock | 35 | 39 | 43.1 | 69 |
| Costco | 24 | 26 | 46.6 | **775** |
| Home Depot | 23 | 24 | 31.4 | 53 |
| Mastercard | 26 | 31 | 33.9 | 55 |
| McDonald's | 30 | 37 | 40.7 | 60 |
| NVIDIA | 18 | 24 | 27.0 | 47 |
| UnitedHealth | 28 | 37 | 38.3 | 61 |

Median lag is **24–39 days** by name. These are the right magnitudes for US large caps
(10-Q due ~40 days after quarter end; these firms file in 3–6 weeks).

| Claim | Value |
|---|---|
| Previously attributed look-ahead (paper's pipeline) | 90–135 days |
| Look-ahead assumed by the earlier "corrected" DBN (modelled lag) | 60 days |
| **Measured** reporting lag, first-filed | **17–39 days** (median 24–39 by name) |

The `LAG60` arm **over-corrects**: a flat 60-day lag assumes fundamentals arrive later
than they do, which handicaps the strategy for the wrong reason. It is retained only as a
control.

**The Costco 775-day outlier is a source-coverage fact, not a defect.** Costco's XBRL
begins with its FY2010 filings; its FY2009 annual EPS (2.47) first appears as a
comparative in the FY2011 10-K filed **2011-10-14**. The value genuinely was not in this
source earlier. It affects 2 of 69 Costco TTM events, both at the very start of its
panel, and it means the honest statement is that Costco's panel begins 2011-10-14 rather
than 2009. It is recorded rather than patched.

---

## Standing limitations

1. **Restatement look-ahead (Defect 5).** Quantified above: 15 periods, concentrated in
   2009–2011, affecting all arms equally.
2. **XBRL coverage is not disclosure.** For the earliest years of several names the
   as-filed figures were never tagged. Where that is severe (Costco, Apple FY2009 Q1/Q2)
   it is recorded above; where a later vintage substituted, the value is right and the
   date is the original one.
3. **Filing timestamps are not trading timestamps.** SEC `filed` says when a document
   reached the SEC, not when the market traded on it. The study assumes a filing dated
   *t* is usable from the close of *t*, which is the standard convention. Intraday release
   timing is not modelled.
4. **Nine hand-picked names.** No cross-sectional generality claim is possible, and the
   study does not make one.

Each limitation is stated rather than hidden; the first three are second order next to
Defects 1–5, each of which is worth tens of percentage points of spurious performance.
