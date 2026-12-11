# Research Review Report: Stock-Strategy Research, Results, and Limitations

**Prepared for:** Review meeting  
**Prepared:** 9 December 2026  
**Project:** Point-in-time financial data, DBN replication, and strategy evaluation  
**Evidence package:** `work/opencode_research/` in the shared project folder

## Executive finding

This project examined whether the instructor-provided dynamic Bayesian network (DBN) trading rule could be reproduced with point-in-time earnings data, and whether other mathematical or news-informed strategies could consistently outperform a fair buy-and-hold comparison.

**No strategy has yet demonstrated consistent, independently validated net outperformance over its matched buy-and-hold benchmark.** Two retrospective tests did show positive return differences against a chosen comparator: quarterly quality plus value exceeded same-stock buy-and-hold by 4.10 percentage points in one recent window, and a 60% SPY / 40% IEF allocation exceeded an equal-weight 16-ETF basket by 9.33 points over another window. Both periods have already been examined; the ETF rule was selected after comparing four rules, its paired confidence interval includes zero, and it lost substantially to SPY alone. These are exploratory observations, not validated strategy wins.

The strongest completed contribution is methodological: the supplied DBN pipeline contains serious reproducibility and information-timing defects; a repaired point-in-time reconstruction on the nine names with usable quarterly SEC EPS did not outperform matched buy-and-hold; and a separate 119-company audit measured recurring defects in SEC XBRL earnings data. The result is specific to the artifacts, sample, and assumptions tested. It does not establish misconduct or prove that all DBN or earnings strategies fail.

## The only relative return improvements to discuss

These are the cases in which a strategy's point estimate was higher than a selected comparator. Both require prominent limitations.

| Exploratory case | Strategy versus comparator | What looks better | Why it is not a confirmed win |
|---|---|---|---|
| Quarterly quality + value, 2 Jan 2024–12 Oct 2026, nine stocks, 10 bp/side | +56.06% versus +51.96% for matched equal-weight buy-and-hold; **+4.10 pp** | Small cumulative return advantage; remains +2.22 pp under the 50 bp sensitivity | Window already examined; long 2011–2026 result was 26.97% annualized versus 32.50% for buy-and-hold; recent Sharpe was lower (0.840 vs 0.973) and drawdown deeper (−27.64% vs −20.00%). The selected nine stocks and some market-cap share proxies limit inference. |
| R2, 60% SPY / 40% IEF, 2 Jan 2019–16 Oct 2026, ETF study | +125.04% versus +115.72% for equal-weight buy-and-hold of the same 16 ETFs; **+9.33 pp** | Point estimate stays positive at 25 and 50 bp costs (+9.20 and +8.98 pp); it beat the matched basket in five of eight calendar years | Study window was already examined and R2 was one of four rules; paired block-bootstrap 90% CI for daily excess return was [−0.78, +1.20] bp and includes zero. R2 returned 126.87 pp less than SPY buy-and-hold. Much of its edge versus the equal-weight basket came from holding 60% in SPY while the basket held 6.25%. |

A third result can sound positive but does **not** beat the principal benchmark: in the targeted 12-name FNSPID event-news pilot, news plus market features returned about 46.1%, roughly 8 points above monthly equal-weighting, but approximately matched same-name buy-and-hold at 46.1%. It used 11 monthly holding periods, a selected sample including ETFs, and did not generalize to a disjoint ticker sample, where it returned −8.9%. Present it only as a fragile diagnostic that motivated a broader test, not as a news-strategy win.

The DBN long-term rule also reduced drawdown in the primary nine-month reconstruction (mean max drawdown −8.01% versus −33.74% for buy-and-hold), but its return was lower (+20.94% versus +35.32%) and its walk-forward risk-adjusted result was weaker. This is a possible risk-management observation, not return outperformance.

## Research objective and comparison standard

The objective was refined during the project. The new strategy does not need to exceed the instructor paper's headline returns. It must instead beat a **matched buy-and-hold** portfolio after costs, on chronological data not used to select the strategy, and show consistency across predeclared periods. A model may forecast returns imperfectly and still help portfolio decisions, so prediction accuracy alone is not a pass/fail test. The portfolio result must nevertheless be compared fairly.

A fair matched comparison uses the same assets, dates, initial weights or capital, execution timing, dividend and split treatment, and cost assumptions. A positive return that trails the matched benchmark is not a win. A lower drawdown with lower return is a risk-control result. A result from a period repeatedly examined during strategy development is exploratory, even if the code later calls it a holdout.

## Work completed and results

### 1. Review of the instructor paper and source pipeline

The paper reports 2020 returns of 20.83% for buy-and-hold, 27.78% for the long-term (LT) rule, and 36.23% for the medium-term (MT) rule. The source-artifact audit reports that the supplied notebook does not establish those figures: the EM implementation had a severe synthetic-data likelihood failure; the transition-posterior calculation omitted a transition term; a variance was used as a standard deviation; the earnings series was repeated before public availability; a purported pipeline returned hardcoded values; a conclusion was printed as a literal string; and the notebook stored no successful model output. The paper's stock selection also appears to use test-period performance (reported at paper p. 850).

These findings support saying that the **provided artifacts do not substantiate the reported performance**. They do not establish why the artifacts were produced that way. Do not infer intent.

### 2. Corrected DBN and point-in-time earnings reconstruction

An earlier corrected fixed-fundamental-PE DBN reconstruction used the 12 project names in Jan–Sep 2020 with a modelled 60-day EPS lag and assumed 10 bp/side costs. It returned 20.75% buy-and-hold, 2.40% LT, and −4.79% MT. A 90-day-lag sensitivity returned 20.75%, 5.33%, and −1.60%, respectively. It was not an exact replication: EPS dates were not verified announcement dates, the available history differed, and implementation and threshold selection differed from the paper.

A later point-in-time study reconstructed quarterly earnings from SEC CompanyFacts and actual filing dates for nine names: AAPL, ADBE, BLK, COST, HD, MA, MCD, NVDA, and UNH. ITUB, NTES, and SAN were excluded because they are foreign private issuers without quarterly EPS coverage in the source. The primary test covered Jan–Sep 2020; the walk-forward covered 2014–2020, with yearly retraining and threshold selection.

At 10 bp/side, the nine-name primary result was +20.94% LT and +1.51% MT versus +35.32% matched buy-and-hold. The reported walk-forward yearly means were +3.78% LT and +6.93% MT versus +29.01% buy-and-hold, with buy-and-hold ahead in all seven reported years. The primary-window LT interval was wide and included zero; the walk-forward intervals for LT and MT differences were reported below zero. This supports a narrow negative conclusion about this implementation on these names and dates, not a universal conclusion about DBNs.

**Important report reconciliation before presenting:** the frozen protocol states first-filed EPS values and a 2012–2020 walk-forward. The implementation uses later restated values while assigning the first filing date, and the executed walk-forward starts in 2014. The report discloses restatement look-ahead, but code, protocol, and description need reconciliation. Present the results as a point-in-time-informed reconstruction with disclosed limitations, not as perfectly clean point-in-time evidence.

The study also found measured reporting lags around 24–39 days by name, so a blanket 60-day lag over-corrects in many cases. Its two disclosed EM implementation changes were tested: backward scaling was reported inert against finite original cases; three of 108 fits showed a recorded EM degeneracy with `converged=False` rather than being hidden.

### 3. SEC XBRL data-quality audit

A systematic sample was drawn from SEC registrants: every 40th CIK in a frozen ticker list gave 201 candidates, with 119 meeting the stated USD-per-share coverage rule. The audit found that standalone EPS tags are often missing because XBRL facts are cumulative; later filings repeat old quarters and distort naive reporting-lag calculations; `(end, filed)` is an unsafe de-duplication key; direct and differenced EPS can disagree; split adjustments require careful vintage handling; and six sampled companies had per-share facts far outside their own typical range. The defect-scale report states that this analysis used no prices and computed no returns.

This supports a data-engineering finding: point-in-time fundamentals require period, filing-vintage, unit, and split-basis checks. It also means SEC CompanyFacts should not be treated as a ready-made clean quarterly EPS panel.

### 4. LSTM and market-plus-news experiments

The LSTM tests used the 12 supplied stocks, a small one-layer model, prior daily returns, and top-three allocations. In the annual historical checks it underperformed equal-weight buy-and-hold in 2018, 2019, and 2020. A frozen later test from Oct 2020 to Jun 2021 returned 24.51% versus 30.25% buy-and-hold at 10 bp/side, with a larger drawdown. The study did not show that LSTM was superior.

A corrected four-stock market-versus-news ridge pilot tested ADBE, COST, NTES, and NVDA from Jan 2022 to Nov 2023. At 10 bp/side, market-only returned 38.21%, market-plus-news 26.96%, and matched equal-weight buy-and-hold 21.58%. Forecasts had negative out-of-sample R²; news did not improve on the market-only model. The first version was superseded after an NTES adjusted-price discontinuity distorted training targets.

A separate FNSPID event-news test on 12 sampled names over 11 monthly holds showed 46.1% for event/news versus 38.1% monthly equal weighting and about 46.1% same-name buy-and-hold. A disjoint fixed-seed ticker sample did not generalize: event/news returned −8.9% versus −0.8% market-only and +19.9% SPY. These samples were small, selected, and already inspected. They do not establish that news is useless; they fail to show robust incremental value with these data and rules.

### 5. Fundamental and risk-management screens

Several literature-inspired adaptations were tested on the current selected stock list. They generally reduced risk in some historical windows but did not produce consistent net return outperformance:

| Test | Main comparison | Interpretation |
|---|---|---|
| Profitability + conservative investment | 15.24% cumulative recent vs 51.96% matched buy-and-hold; 23.75% annualized long vs 32.50% | Failed return objective; some drawdown reduction historically. |
| Low accruals / cash-flow profitability | Recent annualized −0.72% / 15.64% vs 16.27% matched buy-and-hold | Neither beat buy-and-hold; long histories also lagged. |
| Gross profitability + value | 31.10% recent vs 84.26% matched buy-and-hold; 27.39% annualized long vs 36.88% | Failed in all three reported windows; five-name comparable subset. |
| 12-stock volatility switch | 21.18% annualized 2011–2026 vs 30.48% buy-and-hold | Lower drawdown, materially lower return. |
| Volatility-managed / inverse-volatility / minimum-variance | Recent and long tests generally lagged matched or SPY buy-and-hold on return | Some risk reduction, no consistent return edge. |
| Broad 25% volatility regime switch | 12.71% annualized 2000–2021 vs 6.62% QQQ, but lagged QQQ in 2016–2021 | Retrospective full-window advantage heavily tied to the dot-com crash/recovery; data failed survivorship checks and the full period was screened. |

The broad daily archive contained roughly 7,786 symbols through June 2021, but its last-observation distribution showed almost no early-ending names, suggesting severe survivor selection; it also contained non-common instruments and corporate-action anomalies. It is not suitable for a clean historical stock-universe claim.

### 6. ETF allocation and the remaining near-miss

A frozen cross-asset ETF study compared SPY buy-and-hold, equal weighting, 60/40, inverse-volatility, and minimum-variance rules on a 16-ETF panel. On the examined 2019–2026 window, R2 60/40 had a higher cumulative return than equal-weighting the same 16 ETFs, but lower return than SPY alone and no statistically clear advantage over matched equal weighting. Other rules did not establish robust outperformance. The study found that risk controls could lower drawdowns, while also sacrificing return in the equity-led period.

The study is limited by ETF survivorship, one price source, simple transaction-cost haircuts, a modest number of holdout observations, and an already-inspected period. It is not evidence of a newly discovered strategy.

### 7. A final standard momentum test

A single 12–1 momentum rule with trend filter was frozen and tested on the unused 2004–2007 slice of the project ETF history. It returned 27.73%, below matched equal-weight buy-and-hold at 31.06%, and below monthly equal weighting of the same risky assets at 33.80%. Its 90% paired interval included zero; the test was short and contained no major crisis. This is a failed test of that specific rule, not a proof that momentum never works. PEAD and momentum remain directions the student had earlier asked to set aside; this one test was performed as a predeclared check on a previously unused slice and should not be extended by tuning variants.

## What went wrong and what improved

The project began with repeated attempts to find a high-return strategy. That creates selection bias: after many tried models, the best historical result can be luck. Several comparisons also used mismatched periods, stock sets, gross/net accounting, or portfolio concentration. Those practices were corrected by using matched benchmarks and labeling already-viewed windows as exploratory.

The largest technical difficulties were data-related: earnings timestamps did not always represent public availability; quarterly EPS was cumulative or restated; XBRL tags and units varied; split-adjusted prices did not always align with as-filed EPS; ticker identity could be reused; and historical files lacked reliable inactive securities and delisting proceeds. One first news run was superseded after an extreme NTES price move contaminated labels. Raw and corrected versions should remain clearly labeled.

The process improved by freezing protocols before some later runs, retaining all arms and cost sensitivities, saving source hashes, using next-session execution, checking data invariants, and reporting negative results. Remaining issue: the protocol and code mismatches in the DBN study must be resolved before the review presentation.

## Current conclusion and next research step

The honest conclusion is not that a market-beating strategy has been found. It is that the current project data and tested rules have not established one. The DBN study provides a replication and data-audit contribution; the two relative-return advantages are exploratory and statistically or methodologically inconclusive.

Before further return-seeking tests, check university access to WRDS/CRSP and Compustat or another survivorship-aware dataset with permanent security identifiers, inactive securities, delisting returns, and verified corporate actions. If access is unavailable, freeze one prespecified rule and begin prospective paper tracking. Do not tune on the windows already examined. The next pass criterion is net cumulative outperformance over matched buy-and-hold on a genuinely new chronological test, consistency across predeclared blocks, robustness to costs, and no dependence on one stock or year.

## Suggested meeting summary

> “I audited and reconstructed the assigned DBN trading rule using filing-date-aware earnings data for the nine names with usable quarterly coverage. In the reported tests it did not beat a matched equal-weight buy-and-hold benchmark. I also tested LSTM, market-plus-news, fundamental-factor, volatility, ETF-allocation, and momentum alternatives. Two historical comparisons showed small positive point estimates against selected comparators, but both periods were already examined and neither provides independent evidence of a persistent edge. The strongest contribution so far is the reproducible audit of the supplied pipeline and the measurement of point-in-time earnings-data problems. A broader performance claim requires survivorship-aware data or prospective evaluation.”

Avoid saying “I proved the professor lied” or “we found a winning strategy.” The evidence is about the supplied artifacts, tested implementations, and available datasets; it cannot establish intent or future profitability.

## Evidence files and reproduction map

All paths below are relative to `work/opencode_research/` unless stated otherwise.

| Topic | Main report | Supporting artifacts |
|---|---|---|
| Project map | `README.md` | Package layout, run order, reproducibility instructions. |
| Main project submission | `outputs/FINAL_SUBMISSION.md`, `.docx`, `.html` | Consolidated audit and study results. |
| Point-in-time DBN study | `outputs/PIT_STUDY_RESULTS.md` | `outputs/pit_study_primary.csv`, `pit_study_walkforward.csv`, `pit_study_verification.json`, `pit_study_run_log.txt`; protocol `config/PROTOCOL_v2.0_DBN_PIT_FROZEN.md`; code `src/10_dbn_pit_falsification.py`. |
| EPS reconstruction | `outputs/PIT_DATA_METHODS.md` | Quarter cross-checks, reporting-lag coverage, split and discontinuity diagnostics. |
| XBRL scale audit | `outputs/DEFECT_SCALE_RESULTS.md` | Per-company measurements and verification JSON; `src/12_scale_defect_measurement.py`. |
| ETF risk study | `outputs/RESULTS.md`, `outputs/REASONING.md` | `outputs/study_summary.csv`, `study_go_nogo.json`, `matched_benchmark_test.txt`; protocols v1. |
| Momentum test | `outputs/MOMENTUM_2003_RESULTS.md` | Summary and yearly CSVs; frozen protocol v3; `src/14_momentum_2003.py`. |
| Broad universe / ticker reuse / data access | `outputs/AUDIT_CLARIFIED_TARGET.md`, `outputs/DATA_ACCESS_BRIEF.md` | `src/05_audit_broad_universe.py`, `src/08_test_delisted_etf_availability.py`. |
| LSTM / news / factor screens | Earlier project reports under the shared `outputs/` folder, where available | See original experiment notebooks, protocols, and result JSONs; note the current OpenCode publication refreshes its own package. |

**Presentation caveat:** The latest DBN study output reports 2014–2020 walk-forward performance while its frozen protocol says 2012–2020; its code also uses latest restated EPS values assigned first-filing dates. Resolve or explicitly disclose these deviations before describing the analysis as strictly point-in-time or fully predeclared.
