# PROTOCOL — Scaling the XBRL defect measurement from 9 names to a systematic sample

**Frozen 2026-10-20, before any download or computation under this protocol.**

## Question

The nine-name point-in-time study (`PIT_DATA_METHODS.md`) documents five XBRL defects that
silently corrupt an earnings panel. Are those properties of the **source in general**, or
of nine hand-picked mega-caps?

This protocol measures **the defects only**. It is not a strategy test and produces no
return number.

## What is explicitly NOT measured

- **No returns, no prices, no profitability, no signal quality.** Deliberately: the
  project has no survivorship-free, delisting-aware price data, and none of the quantities
  below require prices. This keeps the survivorship problem out of the result entirely.
- **No claim about the defect rate for all US filers.** Only about the sampled set (see
  Limitations).

## Universe — mechanical, fixed before any data is seen

1. Take SEC's `company_tickers.json` (`https://www.sec.gov/files/company_tickers.json`).
2. Sort all entries **ascending by CIK**, so the sample spans the whole registry from
   early registrants to recent IPOs.
3. Take **every 40th entry** (positions 0, 40, 80, …). No discretion, no substitutions,
   no re-rolling.
4. Download the CompanyFacts JSON for each at
   `https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json`.

## Inclusion rule

A company enters the sample if, after extraction, it has:

- `EarningsPerShareDiluted` facts in the **`USD/shares`** unit (the only unit the parent
  study accepts; anything else is recorded and excluded, never rescaled), and
- **at least 8 distinct `(start, end)` fiscal periods.**

Companies failing either test are **excluded and counted**, with the reason recorded.
Excluded companies are not replaced — replacing them would reintroduce discretion.

## Measures

Computed with the **unmodified functions from `src/10_dbn_pit_falsification.py`**
(`sec_quarterly_eps`, `resolve_periods`, `build_quarters`, `build_differenced_quarters`,
`direct_quarters`, `build_split_schedule`). The extraction code is reused verbatim so the
measurement is of the same object the nine-name study measured.

| # | Defect | Measure |
|---|---|---|
| M1 | Cumulative-only tagging: no standalone quarter fact exists | share of built quarters whose `form == "direct"`; and the share of companies where that is < 100% |
| M2 | A period reappears in later filings as a comparative | median naive lag (`filed − end`, all facts) vs median first-filed lag; ratio per company |
| M3 | Mixed accounting vintages within a fiscal year | count of `restated_nonsplit` periods; and `max |direct − differenced|` expressed as a share of the direct value, over quarters where both routes exist |
| M4 | Prices split-adjusted, as-reported EPS not | count of cent-exact split boundaries recovered per company; list the factors |
| M5 | `(end, filed)` de-duplication deletes a real period | count of `(end, filed)` pairs carrying more than one distinct `start` |

M3's magnitude is the one that produced the **7.5× error** on Apple, so it is reported as a
distribution (median, 90th percentile, maximum) over companies, not just a count.

## Reporting

- Every company in the sample appears in `outputs/defect_scale_by_company.csv`, included
  or excluded, with its reason. No company is dropped silently.
- Pooled summary in `outputs/DEFECT_SCALE_RESULTS.md`.
- The nine-name values are restated alongside the sample values so the reader can see
  whether the earlier figures were representative.
- Run log and sha256 of the ticker file and of every download request list in
  `outputs/defect_scale_verification.json`.

## Limitations, stated before results

1. **`company_tickers.json` lists current registrants.** Dead companies are largely absent,
   so the sample is survivorship-selected. This biases a *return* study; it does not create
   the *structural* defects measured here. If anything it **understates** them: surviving,
   larger filers have better XBRL tooling, so measured defect rates are a lower bound.
2. **CompanyFacts coverage begins around 2009.** This measures filers with XBRL history,
   not all filers at all times.
3. **One systematic sample, not a census.** The acceptance rate and exclusion counts are
   reported so the reader can judge how representative it is.
4. **No significance testing.** These are descriptive counts of a source's properties, not
   estimates of a population parameter from a random sample.

## Go / no-go

- **Go** if at least 60 companies meet the inclusion rule. Below that the sample is too
  thin to say anything the nine names do not already say, and the result is reported as
  inconclusive rather than stretched.
- Abort and report if the download fails for more than 25% of candidates (source
  unavailable, not a finding about the data).
