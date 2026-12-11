# Scaling the XBRL defect measurement from nine names to a systematic sample — Results

**2026-10-20.** Protocol: `research/config/DEFECT_SCALE_v1.0_FROZEN.md`, frozen before any
download. Code: `research/src/12_scale_defect_measurement.py` (measures) and
`research/src/13_source_scale_audit.py` (§7, post-hoc). Raw console:
`research/outputs/defect_scale_console.txt`. Per-company table:
`research/outputs/defect_scale_by_company.csv`. Verification:
`research/outputs/defect_scale_verification.json`.
Ticker-file sha256: `bbffa40adbea620bba590da9a193ea14b21bfc04992f102549a2688d4e7d32df`.

---

## Bottom line, in plain language

The five data defects found in the nine-name study are **not** a peculiarity of nine large
companies. They are properties of SEC's XBRL company-facts feed, and on a mechanically chosen
sample of the whole filer registry **three of the five are worse**, and the other two are
unchanged in magnitude.

| # | Defect | Nine names | Sample | Verdict |
|---|---|---|---|---|
| M1 | No standalone quarter fact | 89.1% covered | **75.0%** median company | **worse** |
| M2 | Comparatives inflate apparent lag | 12.2× | **9.96×** median | comparable |
| M3 | Direct vs differenced disagree >1¢ | 1.8% of quarters | **13.3%** of quarters | **much worse** |
| M4 | Splits recovered | 0.56/name | **0.76/company** | comparable |
| M5 | Naive `(end, filed)` key deletes periods | ~40% of quarters | **63.6%** of all periods | **worse** |

And the scaling run turned up a **sixth defect that the nine names never exposed** (§7): 6 of 119
companies carry per-share facts off by up to **55 million times** their own median — values that
parse cleanly, carry valid filing dates, and are simply wrong.

**This measurement uses no prices and computes no returns.** That is deliberate: it keeps
survivorship out of the result entirely, because none of these quantities needs a price series.

**What it means for the submission:** the falsification study in `FINAL_SUBMISSION.md` §5 was run
on the *cleanest* slice of this source. The data only gets harder outside nine mega-caps, so the
negative verdict is not an artefact of unusually bad data.

---

## 1. Design, as frozen

| Element | Specification |
|---|---|
| Source list | SEC `company_tickers.json`, 10,443 entries |
| Ordering | ascending by CIK |
| Sample | **every 40th entry** (positions 0, 40, 80, …) → **201 candidates** |
| Documents | `data.sec.gov/api/xbrl/companyfacts/CIK##########.json` |
| Inclusion | `EarningsPerShareDiluted` in `USD/shares`, and ≥ 8 distinct `(start, end)` periods |
| Replacement | **none** — excluded companies are not substituted, to avoid discretion |
| Code reuse | extraction and reconstruction imported **verbatim** from `10_dbn_pit_falsification.py` |

CIK order rather than size or index membership is the point: it samples registrants from the
early 1990s through recent IPOs, so the result is not a large-cap study by construction.

### 1.1 Disposition of every candidate

| Status | Count | Reason |
|---|---:|---|
| **Included** | **119** | meets the inclusion rule |
| Excluded | 40 | no `USD/shares` EPS facts |
| Excluded | 22 | no CompanyFacts endpoint |
| Excluded | 20 | fewer than 8 distinct periods |
| Failed download | **0** | — |
| **Candidates** | **201** | |

**Go/no-go:** the protocol required ≥ 60 included companies (119 achieved) and set an abort
threshold of >25% download failures (0 achieved). The study proceeds on a valid sample.

Non-USD units were recorded and excluded rather than rescaled, as in the parent study:
`JPY/shares` 73 facts, `CNY/shares` 73, `HKD` 6, `HKD/shares` 34.

---

## 2. M1 — cumulative-only tagging

XBRL tags EPS year-to-date (Q1, H1, 9M, FY), so a standalone quarterly fact often does not exist.

| Measure | Value |
|---|---|
| Pooled direct-tag share (quarters weighted) | **83.20%** (3,313 / 3,982) |
| Median company | **75.0%** |
| Interquartile range | 71.4% – 88.5% |
| Minimum | 60.0% |
| Companies below 100% | **110 / 119 (92%)** |
| Companies below 50% | 0 |

**Reading.** The nine-name panel's 89.1% sits at the **75th percentile** of this distribution. It
was a favourable outcome, not a typical one. Every company in the sample has at least one quarter
with no standalone tag; the median company is missing one quarter in four.

## 3. M2 — comparatives inflate the apparent reporting lag

Each fiscal period reappears in later filings as a prior-period comparative, so a naive table
records the *last* filing in which the period appeared rather than the first.

| Measure | Value |
|---|---|
| Median naive lag (`filed − end`, all facts) | **395 days** |
| Median first-filed lag (quarters only) | **40 days** |
| Median ratio, per company | **9.96×** |
| Ratio quartiles | 6.11× – 10.91× |
| Ratio 90th percentile | 12.48× |
| Companies above 3× | 107 / 119 |
| Companies above 5× | 100 / 119 |
| First-filed lag: 10th / 50th / 90th percentile | 31 / 40 / 52 days |

**Reading.** This is the cleanest corroboration in the study. The nine-name measurement was
389 days against 32 (12.2×); the sample is 395 against 40 (10.0×). Two independent samples,
same mechanism, same magnitude. A pipeline that does not resolve this overstates the reporting lag
by roughly an order of magnitude — which is enough on its own to invert a signal's timing.

The 40-day median is also a **direct refutation of the 60-day lag** used by the earlier
"corrected" DBN: `LAG60` over-corrects for the median filer, let alone the fast ones.

## 4. M3 — mixed accounting vintages

Where a quarter exists both as a direct tag and as the difference of two cumulative periods, the
two routes should agree to rounding. They frequently do not.

| Measure | All 119 | Excluding 6 with implausible source magnitudes |
|---|---:|---:|
| Quarters where routes differ by > 1¢ | 440 / 3,313 = **13.3%** | 415 / 3,200 = **13.0%** |
| Companies with ≥ 1 such quarter | **88 / 119 (74%)** | — |
| Median of company max \|gap\| | $0.09 | **$0.08** |
| 90th percentile of company max \|gap\| | $5.38 | $3.15 |

**Reading.** On the nine names this figure was **1.8%**. Outside them it is **13.3%** raw — seven
times higher, and present in three-quarters of companies. This is the defect class that produced
Apple's **7.5×** quarterly error, and it is far more common in the broad sample than in nine
mega-caps.

The exclusion column is a **post-hoc** adjustment, required because §7's source-magnitude defect
would otherwise contaminate the measure. It is shown alongside the raw figure rather than instead
of it.

## 5. M4 — splits recovered from the filing record

| Measure | Value |
|---|---|
| Companies with ≥ 1 recovered split | **44 / 119 (37%)** |
| Splits recovered | **90** |
| Mean per company | 0.76 |
| Maximum in one company | 8 |

**Reading.** Consistent with the nine-name result (5 splits in 9 names, 0.56 per name). Split
recovery is the most stable measure across the two studies, which is what one expects from a
mechanical rule: a split is cent-exact on both bases, so the detector either fires or it does not,
regardless of how well the filer tags its quarters.

No spurious detections were found in the nine-name study, where all five boundaries were checked
against the actual split dates. The 90 detections here were not individually verified against
external split records; that is a stated limitation, not an oversight.

## 6. M5 — the `(end, filed)` key destroys the panel

A quarter and its half-year share an end date and are filed on the same day. Keying on
`(end, filed)` therefore keeps one and silently deletes the other.

| Measure | Value |
|---|---|
| Companies with ≥ 1 collision | **114 / 119 (96%)** |
| Periods a naive key would delete | **4,659** |
| Share of all distinct periods | **63.6%** |
| Median deletions per affected company | 30 |

**Reading.** This is the most damaging of the five and the least visible, because the resulting
panel still *looks* complete — it is simply the wrong panel. Nearly **two-thirds** of the fiscal
periods in a typical company's history are at risk. The nine-name study measured "~40% of
standalone quarters"; the sample figure is 63.6% of *all* distinct periods, a broader denominator,
and it affects 96% of companies.

In the nine-name study this defect also **masqueraded as M1**: before it was fixed, coverage
looked like three-fifths; after, 89%. See `PIT_STUDY_RESULTS.md` for the correction.

---

## 7. A sixth defect — mis-scaled facts in the source

**Post-hoc. Not predeclared. Labelled as such.**

The sample's upper tail was not vintage-mixing error. `ICE` carries
`EarningsPerShareDiluted = 120,000,000.00 USD/share` against a true EPS near $2.17 — a dollar
total tagged in a per-share element. `KGS` reports 495,550.00 against a median of 0.39.

Screen, fixed before the diagnostic was first run:

> a fact is implausible if `|val| > 1000 × the company's own median |val|` **and** `|val| > 100`

| Result | Value |
|---|---|
| Companies affected | **6 / 119 (5.0%)** |
| Implausible facts | **58** |
| Largest ratio to own median | **55,299,539×** (ICE) |

| Company | Facts | Median \|EPS\| | Maximum \|EPS\| | Implausible | Max ratio |
|---|---:|---:|---:|---:|---:|
| ICE | 223 | 2.170 | 120,000,000.00 | 30 | 5.53 × 10⁷ |
| KGS | 44 | 0.390 | 495,550.00 | 1 | 1.27 × 10⁶ |
| PACK | 108 | 0.175 | 27,801.44 | 19 | 1.59 × 10⁵ |
| GPUS | 135 | 0.090 | 2,289.15 | 5 | 2.54 × 10⁴ |
| ACFN | 64 | 0.200 | 1,990.00 | 2 | 9,950 |
| SXTC | 27 | 3.572 | 4,285.66 | 1 | 1,200 |

**Why it matters.** These values are **silent**. They parse, they carry a valid `filed` date, they
fall inside a plausible period, and they produce a price-to-earnings ratio that looks like a
number. Nothing in the feed flags them. Only a scale check against the company's own history
catches them, and a 5% company-level contamination rate is high enough to distort any
cross-sectional result built without one.

**Honest status.** This defect was found *after* the protocol was frozen, on a sample already
drawn. The screen is stated so that a reader can recompute it, and the raw figures are reported
alongside the screened ones. It is a genuine finding, but it is not a predeclared test.

---

## 8. What this does and does not establish

**Establishes**

1. The five defects are general properties of SEC's XBRL feed, not artefacts of nine large caps.
2. Three of the five are **worse** in the broader sample; the nine-name panel was a favourable case.
3. A sixth defect exists at a ~5% company rate and is invisible without a magnitude screen.
4. The 60-day lag assumed by the earlier correction is too long: the median first-filed lag is
   **40 days**, and the 10th percentile is 31.

**Does not establish**

1. **Nothing about returns, signal quality, or profitability.** No prices were used. By design.
2. **Not a defect rate for all US filers.** `company_tickers.json` lists *current* registrants, so
   dead companies are largely absent and the sample is survivorship-selected. Survivorship biases
   return estimates, not these structural properties; and since surviving filers report better,
   the measured rates are a **lower bound**.
3. **Not a census.** One systematic sample of 201 candidates, 119 included. Descriptive counts,
   not estimates of a population parameter. No significance test is reported because none is
   meaningful for a deterministic property of a file format.
4. **Not verified split boundaries.** The 90 detected splits were not individually checked against
   external corporate-action records, unlike the five in the nine-name study.
5. **Not company-by-company causes.** M3's 13% mixes genuine restatements with tagging
   inconsistency; the measurement does not separate them.

---

## 9. Artifacts

| File | Contents |
|---|---|
| `defect_scale_by_company.csv` | every candidate, included or excluded, with reason and all measures |
| `defect_scale_raw.jsonl` | append-only per-company record; the run is resumable from it |
| `defect_scale_console.txt` | full run log |
| `defect_scale_verification.json` | disposition counts, exclusion reasons, units seen, ticker-file sha256 |
| `defect_scale_source_magnitudes.csv` | §7 per-company magnitude statistics |
| `defect_scale_source_magnitudes.json` | §7 summary and screen definition |

Note on a field name: `max_abs_gap_usd` is in **dollars per share**. It was briefly mislabelled
`_cents`; the values were always dollars, and both the raw record and the CSV were renamed rather
than left mislabelled.

Reproduce with:

```
python -W ignore 12_scale_defect_measurement.py
python -W ignore 13_source_scale_audit.py
```
