# Project overview

## Main research questions

1. Can the instructor-provided DBN trading rule be reproduced from the supplied code and earnings data?
2. Does its apparent performance survive correct earnings-information timing and matched buy-and-hold comparisons?
3. Do tested alternatives (LSTM, market plus news, accounting factors, volatility rules, ETF allocation, and momentum) show robust incremental value?

## Findings at a glance

- The supplied DBN artifacts contain major reproducibility issues documented in OpenCode's final submission.
- The repaired nine-name DBN reconstruction did not beat matched equal-weight buy-and-hold on the reported windows. Its point-in-time classification remains qualified by EPS restatement and protocol/date mismatches.
- Two retrospective tests have positive point estimates versus selected comparators, but both periods were already examined and neither establishes robust outperformance.
- Broad stock data had survivorship and identity/corporate-action gaps; news studies had timing, coverage, and generalization limitations.
- The present evidence supports further data validation or prospective tracking, not a claim that a winning strategy has been found.

## How to present the work

Describe the DBN result as a reconstruction/falsification on the nine names with usable quarterly EPS, not as proof of the instructor's intent or a universal verdict on DBNs. Separate method defects from the model's performance. Label all reused periods exploratory. Mention both positive point estimates only with their matched benchmark, tested window, and limitations beside them.
