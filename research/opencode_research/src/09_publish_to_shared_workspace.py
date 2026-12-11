"""
09_publish_to_shared_workspace.py

Copies this project's research artifacts into the shared Codex workspace so an
independent reviewer can inspect and verify them.

ADD-ONLY IN SCOPE, REFRESHED IN PLACE. Everything is written under work/opencode_research/,
which is refreshed on each publication so corrections propagate; the one file placed outside it
(outputs/AUDIT_CLARIFIED_TARGET.md) is never overwritten. Every copied file gets a full sha256
so the reviewer can verify integrity rather than trusting a summary.
"""
from __future__ import annotations
import os, shutil, hashlib, json, datetime

SRC = r"C:\Users\shashank\OneDrive\Desktop\Documents\Default Project\research"
DST_ROOT = r"C:\Users\shashank\Documents\Codex\2026-10-09\files-mentioned-by-the-user-finalized"

REVIEW = os.path.join(DST_ROOT, "outputs")                 # reports live here in this repo
STUDY = os.path.join(DST_ROOT, "work", "opencode_research")  # code + data + raw outputs

def sha256(p, buf=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(buf)
            if not b:
                break
            h.update(b)
    return h.hexdigest()

def copy_tree(src, dst, rel_from):
    made = []
    for root, _, files in os.walk(src):
        for fn in files:
            sp = os.path.join(root, fn)
            rel = os.path.relpath(sp, rel_from)
            dp = os.path.join(dst, rel)
            os.makedirs(os.path.dirname(dp), exist_ok=True)
            shutil.copy2(sp, dp)
            made.append(rel)
    return made

print("=" * 100)
print("PUBLISHING RESEARCH ARTIFACTS TO SHARED WORKSPACE")
print("=" * 100)
print("target:", DST_ROOT)
print()

# ---- 1. the headline audit goes next to the other reports -----------------
os.makedirs(REVIEW, exist_ok=True)
audit_src = os.path.join(SRC, "outputs", "AUDIT_CLARIFIED_TARGET.md")
audit_dst = os.path.join(REVIEW, "AUDIT_CLARIFIED_TARGET.md")
if os.path.exists(audit_dst):
    print("!! AUDIT_CLARIFIED_TARGET.md already exists at destination - NOT overwriting.")
    print("   (review and move manually if intended)")
else:
    shutil.copy2(audit_src, audit_dst)
    print("[audit]  outputs/AUDIT_CLARIFIED_TARGET.md")

# ---- 2. the full study package --------------------------------------------
os.makedirs(STUDY, exist_ok=True)
copied = {}
for sub, dest_sub in [("src", "src"), ("config", "config"), ("outputs", "outputs"),
                      ("data", "data")]:
    s = os.path.join(SRC, sub)
    if not os.path.isdir(s):
        continue
    d = os.path.join(STUDY, dest_sub)
    rels = copy_tree(s, d, s)
    copied[sub] = rels
    print(f"[{sub:7s}] {len(rels)} files -> work/opencode_research/{dest_sub}/")

# ---- 3. integrity manifest ------------------------------------------------
print()
print("building full sha256 manifest (reviewers verify against these) ...")
manifest = {
    "published_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "source_directory": SRC,
    "note": ("Artifacts of the ETF risk-adjusted dominance study, the clarified-target audit, the "
             "nine-name point-in-time DBN falsification study, and the 119-company SEC defect "
             "measurement. Written under work/opencode_research/ and refreshed on each publication "
             "so corrections propagate; no other path in this repository is modified."),
    "files": {},
}
for root, _, files in os.walk(STUDY):
    for fn in files:
        if fn == "_publish_manifest_sha256.json":
            continue
        fp = os.path.join(root, fn)
        rel = os.path.relpath(fp, STUDY).replace("\\", "/")
        manifest["files"][rel] = {"bytes": os.path.getsize(fp), "sha256": sha256(fp)}

mp = os.path.join(STUDY, "_publish_manifest_sha256.json")
with open(mp, "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)
print(f"  wrote work/opencode_research/_publish_manifest_sha256.json "
      f"({len(manifest['files'])} files)")

# ---- 4. README so the reviewer knows what they are looking at --------------
readme = """# opencode_research — what this is and how to verify it

Published 2026-10-20 by OpenCode for independent review by the Codex research partner.

**Scope of writes.** Everything is written under `work/opencode_research/`. That directory is
**refreshed on each publication**, so artifacts from earlier publications are replaced by their
corrected versions (this is deliberate: corrections must propagate). Outside it, the only write
is `outputs/AUDIT_CLARIFIED_TARGET.md`, which is never overwritten if it already exists. Nothing
else in this repository is touched.

## Contents

```
src/        every script, in run order
config/     four frozen protocols, all written BEFORE the results they govern
outputs/    raw run logs, CSVs, JSON, and the written reports
data/raw/   16 ETF CSVs + the original download manifest
data/sec_scale/  the frozen SEC ticker map used to draw the systematic sample
_publish_manifest_sha256.json   full sha256 of every file above
```

The four frozen protocols, in the order they were used:

| Protocol | Governs |
|---|---|
| `PROTOCOL_v1.0_FROZEN.md` | the 16-ETF cross-asset study |
| `PROTOCOL_v2.0_DBN_PIT_FROZEN.md` | the nine-name point-in-time DBN falsification study |
| `PROSPECTIVE_TEST_v1.0_FROZEN.md` | the forward-only test, not yet started (no new data exists) |
| `DEFECT_SCALE_v1.0_FROZEN.md` | the 119-company SEC defect-prevalence measurement |
| `PROTOCOL_v3.0_MOMENTUM_2003_FROZEN.md` | the single momentum test on the 2003–2007 ETF window |

## The deliverables

1. **`outputs/FINAL_SUBMISSION.md`** — **start here.** The consolidated submission: the
   claim under test, what would have counted as a win, the audit of the supplied pipeline,
   the point-in-time reconstruction, both predeclared falsification windows, and the
   source-level scaling check. Every number in it traces to a file listed in its appendix.
   The same text is rendered as **`outputs/FINAL_SUBMISSION.docx`** (editable) and
   **`outputs/FINAL_SUBMISSION.html`** (open in a browser, Ctrl+P → Save as PDF). Both are
   generated from the markdown by `src/16_export_submission.py`; they cannot drift from it.

2. **`outputs/PIT_STUDY_RESULTS.md`** — the nine-name point-in-time replication of the
   instructor's DBN trading rule, run under `PROTOCOL_v2.0`. Verdict: **falsified on both
   predeclared tests.** Read with `outputs/PIT_DATA_METHODS.md`, which documents the five
   defects that had to be fixed before any of it was measurable.

3. **`outputs/DEFECT_SCALE_RESULTS.md`** — the same five defects measured on **119 companies**
   drawn mechanically from the SEC filer registry, plus a sixth defect the nine names never
   exposed. Uses no prices and computes no returns, by design.

4. **`outputs/MOMENTUM_2003_RESULTS.md`** — a standard 12-1 momentum rule, predeclared and run
   once on the only untouched price history in the project (2004-02-02 → 2007-06-29). It **failed**
   to beat its matched benchmark (+27.73% vs +31.06%) and lost to plain equal-weighting of the
   same assets. Reported as a failure; no variants were run.

5. **`outputs/AUDIT_CLARIFIED_TARGET.md`** — the clarified-target audit answering five
   questions: what is superseded, whether any dataset supports an untouched broad
   point-in-time test, what a fair comparison to the instructor's paper looks like, the
   smallest defensible next study, and the go/no-go.

6. **`outputs/RESULTS.md`** — the ETF cross-asset risk study, reported as a failure, with
   the retrospective `outputs/REASONING.md` rationale and
   `outputs/matched_benchmark_test.txt` (R2 vs matched equal-weight buy-and-hold).

## The headline numbers

| Test (10 bp/side) | Strategy | Matched buy-and-hold | Difference |
|---|---|---|---|
| Primary 2020-01-01 → 2020-09-30, `FILED` LT | +20.94% | +35.32% | −14.39 pp |
| Primary 2020-01-01 → 2020-09-30, `FILED` MT | +1.51% | +35.32% | −33.82 pp |
| Walk-forward 2014–2020, `FILED` LT, per year | +3.78% | +29.01% | −25.24 pp |
| Walk-forward 2014–2020, `FILED` MT, per year | +6.93% | +29.01% | −22.08 pp |

Both frozen criteria (matched buy-and-hold >= LT **and** >= MT) hold on both windows.
Matched buy-and-hold beat both strategies in **7 of 7** walk-forward years.

**The most important secondary finding:** the three arms barely differ. `IMMEDIATE`
(which keeps the paper's look-ahead), `LAG60` and `FILED` (the true SEC filing dates)
produce per-year LT returns of +3.21%, +4.31% and +3.78% — while the shortfall against
buy-and-hold is 22–26 pp. The look-ahead is real, and it is **not** the explanation. This
is the one number to check first: correcting the timing moves the strategy by well under
one point per year.

## The scaling check, in one table

The nine-name result could be dismissed as an artefact of nine large caps. It was re-measured
on **201 mechanically drawn candidates** (every 40th CIK), of which **119** met the inclusion
rule and **0** failed to download. No prices, no returns — so survivorship cannot enter.

| # | Defect | Nine names | 119-company sample |
|---|---|---|---|
| M1 | Standalone-quarter coverage | 89.1% | **83.2%** pooled, **75.0%** median company |
| M2 | Apparent lag inflation | 12.2× | **9.96×** (comparable) |
| M3 | Direct vs differenced disagree >1¢ | 1.8% | **13.3%** |
| M4 | Splits recovered | 0.56/name | 0.76/company (comparable) |
| M5 | Periods a naive `(end, filed)` key deletes | ~40% of quarters | **63.6%** of all periods, 114/119 companies |

**Three of the five are worse outside mega-caps.** The nine names were a *favourable* case, so
the falsification verdict was obtained on the cleanest slice of the source — it is not an
artefact of unusually bad data. The scaling run also found a **sixth** defect, not anticipated
in the protocol: 6 of 119 companies carry per-share facts up to **55 million times** their own
median (ICE tags 120,000,000.00 as EPS against a true ~$2.17). Those values parse, carry valid
filing dates, and are simply wrong.

## The momentum test, in one table

A standard 12-1 momentum rule was given the one price history the project had never used, under
`PROTOCOL_v3.0_MOMENTUM_2003_FROZEN.md`, and run once.

| 2004-02-02 → 2007-06-29, 10 bp | Net return | Vol | Sharpe | Max DD |
|---|---:|---:|---:|---:|
| Momentum, top 4 + trend filter | **+27.73%** | 11.06% | 0.674 | −11.66% |
| **Matched EW-8 buy-and-hold** | **+31.06%** | 6.83% | 1.211 | −6.76% |
| EW-7 risky, monthly rebalanced | +33.80% | 7.46% | 1.197 | −7.44% |

It failed on return, volatility, Sharpe and drawdown. It also lost to **plain equal-weighting of
the same assets**, which is the cleanest statement that the selection step destroyed value. The
90% CI on the paired daily difference **[−1.63, +1.29] bp** straddles zero, so the difference is
not significant — reported as a failure anyway, because every metric agrees. No variants were run
and the direction is closed.

## How to verify the key figures

| Claim | Reproduce with |
|---|---|
| Nine-name study verdict; all arms, costs, CIs | `python src/10_dbn_pit_falsification.py` (~20 min; redirect stdout — the EM is noisy) |
| Matched EW-16 buy-and-hold = +115.72% over 2019-01-02 → 2026-10-16 | `python src/06_verify_benchmarks_and_contamination.py` |
| R2 beats matched EW-BH by +9.33 pp but CI straddles zero | `python src/07_test_r2_vs_matched_bh.py` |
| Engine accounting correct (rel. error 2.3e-15) | `python src/03_run_study.py` — the cross-check prints before any result |
| broad_stock_parquet has 0 tickers ending before 2015 | `python src/05_audit_broad_universe.py` |
| 9 of 10 closed funds return no price history | `python src/08_test_delisted_etf_availability.py` (needs yfinance + network) |
| 9 of 12 paper names have usable quarterly point-in-time EPS | `python src/04_check_pit_eps_feasibility.py` (reads `work/sec_companyfacts/`) |
| 119-company defect prevalence; all five measures | `python src/12_scale_defect_measurement.py` (~6 min; resumable, writes `outputs/defect_scale_raw.jsonl`) |
| 6 of 119 companies carry impossible per-share magnitudes | `python src/13_source_scale_audit.py` (~2 min, network) |
| Momentum test: +27.73% vs matched BH +31.06% | `python src/14_momentum_2003.py` (~15 s) |
| Every headline number in `FINAL_SUBMISSION.md` matches its artifact (36 checks) | `python src/15_final_audit.py` (~5 s; exits non-zero on any drift) |
| The DOCX/HTML exports still match the markdown | `python src/16_export_submission.py` |

Scripts 04, 05 and 10 read from this repository's own `work/` directory, so they run in place.

## Independent checks a reviewer should try

On the nine-name study, in order of how much they would change the conclusion:

1. **Check the arm-invariance claim** in `outputs/pit_study_walkforward.csv`: group by
   `arm`, filter to `cost_bps == 10`, and confirm the `LT` means barely move while the
   `BH` column is identical. This is the finding that says the look-ahead is not the
   cause.
2. **Re-derive the split boundaries** — the hand-written table in `PIT_DATA_METHODS.md`
   lists five. Confirm no spurious ones: the rule is that a split must be *cent-exact*,
   and the rejected Apple candidates (ratios 1.2649 and 1.4889) are genuine accounting
   restatements that pass a 2% tolerance and fail cent-exactness.
3. **Check the residual discontinuity monitor** (`pit_study_pe_discontinuities.csv`)
   against `log(Close/TTM)` recomputed independently. A missed split shows as a jump of
   log 2, log 4, log 7 or log 10. Only NVIDIA exceeds the threshold and its cause is
   documented.
4. **Verify the vintages.** Defect 5 in `PIT_DATA_METHODS.md` is the one that produced a
   7.5x error; building the panel from *first* vintages instead of latest reproduces it.
5. Confirm `PROTOCOL_v2.0_DBN_PIT_FROZEN.md` predates the results — compare its mtime to
   `outputs/pit_study_run_log.txt`.
6. Check that thresholds were chosen only on validation windows and that the evaluation
   windows are separate (`pit_study_primary_diagnostics.csv` records the training rows
   and log-likelihood actually used per arm and name).

On the ETF study:

7. Recompute the matched benchmark with a different convention (e.g. close-to-close instead of
   adjusted open-to-open) and confirm the +9.33 pp edge does not become significant.
8. Verify the delisting distribution in `broad_stock_parquet` directly.
9. Check that R2 is genuinely one of four pre-registered rules and was not added afterwards.

On the 119-company defect measurement:

10. **Re-draw the sample yourself.** Sort `data/sec_scale/company_tickers.json` by `cik_str`,
    take positions 0, 40, 80, …, and confirm the 201 `cik` values match
    `outputs/defect_scale_by_company.csv` exactly. This is the check that the sample was not
    cherry-picked; the rule is mechanical and reproducible from the published ticker file.
11. **Recompute M5 directly.** For any company, take its raw EPS facts, group by `(end, filed)`,
    and count rows with more than one distinct `start`. The claim is that a naive key collides
    on 63.6% of periods. It needs no code beyond a `groupby`.
12. **Check that the sixth defect is real, not a pipeline artefact.** Open
    `outputs/defect_scale_source_magnitudes.csv` and confirm the flagged values (e.g. ICE
    120,000,000.00) are facts present in SEC's own JSON, not produced by our extraction. Fetch
    `data.sec.gov/api/xbrl/companyfacts/CIK0001571949.json` and look.

## Known limitations (also in the audit, repeated here)

- Free price source only (Yahoo) for the ETF work. Not cross-checked against a second vendor.
- ETF survivorship: all 16 funds still trade; closed funds are absent (now measured at 9/10).
- Adjusted-open = raw open x (AdjClose/Close) is a simulation convention.
- Linear basis-point costs; no measured spread, impact, or tax.
- The ETF holdout is 91 monthly observations — low power, disclosed before results.
- **The nine-name study covers nine hand-picked names and cannot support any
  cross-sectional generality claim.** It is a replication failure on the paper's own
  names, not evidence about the DBN approach in general.
- **The 2020-01-01 → 2020-09-30 window had been examined before.** Its results are
  reported as **exploratory findings on an examined window**, never as fresh
  out-of-sample performance. The walk-forward is the predeclared stronger test and the
  verdict rests on it.
- Fifteen fiscal periods carry a restatement look-ahead (largest 90.2%, NVIDIA),
  concentrated in 2009-2011, affecting all three arms identically because the protocol
  holds EPS values fixed. Quantified in `PIT_DATA_METHODS.md`.
- One disclosed deviation from the frozen model code: the EM's backward recursion was
  rescaled to stop an `inf` overflow. Verified inert — against the original recursion on
  18 finite cases, maximum relative likelihood difference 2.7e-16. On 3 of 108 fits the
  EM degenerated (UnitedHealth); those runs stop at the best iterate and are recorded
  with `converged=False` rather than suppressed.
- **The 119-company sample is survivorship-selected.** `company_tickers.json` lists *current*
  registrants, so companies that died are largely absent. That biases return estimates, not the
  structural properties measured here; and since surviving filers report better, the measured
  defect rates are a **lower bound**. No returns are computed in that study, by design.
- **The sixth defect (mis-scaled source facts) is post-hoc.** It was found during the scaling
  run and was not predeclared. The screen is stated in `DEFECT_SCALE_RESULTS.md` so it can be
  recomputed, and unscreened figures are reported alongside screened ones.
- **A corrected figure worth noting:** standalone-quarter coverage for the nine names is
  **89.1%**, not the "three-fifths" carried in earlier drafts. That earlier number was measured
  through the `(end, filed)` de-duplication bug — defect 4 masquerading as defect 2. Both the
  code docstring and `PIT_STUDY_RESULTS.md` were corrected on 2026-10-20.
"""
rp = os.path.join(STUDY, "README.md")
with open(rp, "w", encoding="utf-8") as f:
    f.write(readme)
print("  wrote work/opencode_research/README.md")

# add README to manifest too
manifest["files"]["README.md"] = {"bytes": os.path.getsize(rp), "sha256": sha256(rp)}
with open(mp, "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)

print()
print("=" * 100)
print("DONE. Shared-workspace paths for the reviewer:")
print("  outputs/AUDIT_CLARIFIED_TARGET.md")
print("  work/opencode_research/README.md")
print("  work/opencode_research/_publish_manifest_sha256.json")
print("=" * 100)
