# Financial Machine-Learning Research Project

A student research project auditing a published DBN stock-trading study and testing whether alternative market, accounting, risk, and news-based methods add value over matched buy-and-hold benchmarks.

## Current conclusion

No strategy in the available tests has established consistent, independently validated net outperformance over its matched buy-and-hold benchmark. Two retrospective point estimates were positive against selected comparators: quarterly quality plus value exceeded same-stock equal-weight buy-and-hold by 4.10 percentage points in one already-examined window; a 60% SPY / 40% IEF allocation exceeded an equal-weight 16-ETF basket by 9.33 points in another already-examined window. Neither is a validated strategy win. The ETF result's paired confidence interval includes zero and it substantially lagged SPY alone. See the reports for periods, costs, and limitations.

The strongest completed contribution is a point-in-time reconstruction and data-quality audit. On the nine paper names with usable quarterly EPS data, the tested DBN LT/MT rules did not beat the matched equal-weight buy-and-hold portfolio. This finding is limited to the tested implementation, assets, dates, and assumptions; it does not prove all DBNs or earnings strategies fail, and it does not establish the instructor's intent.

## Repository map

```text
README.md
.gitignore
inputs/
  README.md                         Original user-supplied inputs and provenance notes
research/
  opencode_research/                 OpenCode's complete published package
    README.md                        Package guide and reproduction map
    config/                          Frozen protocols
    data/                            ETF price inputs and SEC sampling list
    outputs/                         Reports, logs, verification, and result tables
    src/                             Research and audit scripts
  codex/                             Codex review deliverables and audit copy
  claude/                            Status note; no Claude artifacts were available here
docs/
  PROJECT_OVERVIEW.md               Short research summary
tools/
  build_research_review_report.py    Script used to create the Codex review report
```

The main OpenCode report is `research/opencode_research/outputs/FINAL_SUBMISSION.md` (editable DOCX and HTML versions are beside it). The detailed studies include `PIT_STUDY_RESULTS.md`, `PIT_DATA_METHODS.md`, `DEFECT_SCALE_RESULTS.md`, `MOMENTUM_2003_RESULTS.md`, `RESULTS.md`, and `AUDIT_CLARIFIED_TARGET.md`.

Codex's review package is under `research/codex/`: `RESEARCH_REVIEW_REPORT.md`, `.docx`, `.pdf`, `.html`, and `AUDIT_CLARIFIED_TARGET.md`.

## Reproduction and review

1. Read `research/opencode_research/README.md` for the package contents, protocol list, and reproduction commands.
2. Read the relevant frozen protocol under `research/opencode_research/config/` before interpreting its run.
3. Check the source script and machine-readable outputs under `research/opencode_research/src/` and `research/opencode_research/outputs/`.
4. Treat windows already examined during project development as exploratory, not untouched holdouts. Do not tune a rule on those same periods and call the result independent validation.
5. Before describing the DBN study as strictly point-in-time or fully predeclared, disclose or reconcile the code/report differences documented in `PIT_STUDY_RESULTS.md`: latest restated EPS values are assigned first-filing dates, and the run covers 2014–2020 while the frozen protocol specifies 2012–2020.

Some scripts retrieve data over the network and may depend on local packages or paths. Confirm dependencies and inputs before rerunning. No live trading or profitability claim is made by this repository.

## Data and redistribution

The package includes 16 ETF price CSVs retrieved from Yahoo Finance and a public SEC ticker map. The project records provenance and hashes, but this repository does not assert that third-party data may be redistributed publicly. Check the source terms and your institution's rules before publishing the Git repository. The original instructor PDFs, EPS workbook, broad stock archive, and user-supplied CSV archive are not copied into this repository; see `inputs/README.md` for the source filenames and supplied locations. Those paths are machine-specific and should be replaced with appropriate relative paths or omitted before a public release.

No CRSP/WRDS or Sharadar licensed data are included. No API keys or credentials are required by the deliverables as currently packaged. Do not add credentials, private account information, or restricted datasets to Git.

## Contributors and provenance

- **OpenCode:** full package under `research/opencode_research/`, with its own README, protocols, source scripts, outputs, and SHA-256 publication manifest.
- **Codex:** review report and audit copy under `research/codex/`; report-generation script under `tools/`.
- **Claude:** no separate Claude-produced files were found in the shared project workspace when this repository was assembled. `research/claude/README.md` records that status; add an exported artifact there only after verifying its source and provenance.

This is a local Git-ready folder. No remote has been configured and nothing has been pushed.
