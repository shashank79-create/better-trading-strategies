# ECONOMIC REASONING — Design Rationale for Every Choice

**Provenance warning, stated first and honestly:**

This document was written **after** the holdout results were read. That creates a
post-hoc-rationalisation risk and I will not pretend otherwise. To control it, every item
below is tagged:

- **[D]** = design decision whose logic I reasoned about **before** running the holdout.
  These are genuine ex-ante justifications.
- **[R]** = economic mechanism reconstructed now to explain a rule. **Not ex-ante.** These
  must not be used to explain the results after the fact.

Adding this file does **not** amend `PROTOCOL_v1.0_FROZEN.md`. No rule, threshold, weight,
lookback, cost or criterion changed. Only the *stated reasoning* is being documented.

---

## A. Why these four rules, and what each one predicts

### R1 — Equal weight across all 16 eligible assets  **[D for the choice, R for the mechanism]**

**Mechanism.** Diversification reduces portfolio variance without requiring any expected-return
forecast. Equal weighting is the unique allocation requiring zero estimation, so it is the
*null model*: whatever it achieves is attributable to diversification alone, not to skill.

**Prediction.** Lower volatility and lower maximum drawdown than SPY. Return below SPY whenever
equities lead. Sharpe roughly equal to or slightly below SPY.

**Falsifier.** If Sharpe exceeds SPY by a wide margin with high statistical confidence, either
the diversification was badly underpriced or SPY is a poor single-asset benchmark.

**Result: as predicted.** Sharpe 0.951 vs 0.960 — a dead heat. Drawdown 33% smaller. Return
halved.

---

### R2 — 60% SPY / 40% IEF  **[D for the choice, R for the mechanism]**

**Mechanism.** The canonical institutional benchmark portfolio. Equities carry the highest
expected return; intermediate Treasuries historically have low and sometimes negative equity
correlation, acting as ballast in equity drawdowns.

**Prediction.** *Sharpe equal to or above SPY*, with materially lower drawdown. This is the only
rule where theory predicts a Sharpe **improvement**, because it is the only one that takes a
deliberate risk-reduction decision rather than an allocation-neutral one.

**Falsifier.** If Sharpe falls below SPY, the ballast did not work in this sample.

**Result: Sharpe 0.988 vs 0.960 — directionally as predicted, but the CI [−0.164, +0.190]
straddles zero.** So: directionally right, statistically unestablished. I am not claiming it.

---

### R3 — Inverse volatility, cash proxies excluded  **[D]**

**Mechanism.** Weights ∝ 1/σ so that each asset contributes roughly equal *risk* rather than
equal *capital*. Requires a volatility estimate but **no expected-return estimate**, which is
why it is more robust than a mean-variance rule.

**Why cash proxies were excluded [D].** BIL's annualised volatility is 0.49%. Unconstrained
inverse-volatility would assign BIL roughly 97% of the risk budget and the portfolio would
become a T-bill fund. That is a numerical degeneracy, not an economic position. The residual is
parked in SHY.

**Prediction.** Lower volatility, lower drawdown, lower return than SPY; Sharpe at or below SPY.

**Falsifier.** Sharpe materially above SPY.

**Result: as predicted.** Sharpe 0.862. Return 8.22% vs SPY's 17.55%.

---

### R4 — Minimum variance with 10% diagonal shrinkage, box 2–25%  **[D]**

**Mechanism.** Find the minimum-variance portfolio on the efficient frontier. Shrinkage exists
because a 126-day sample covariance of 13-16 assets is badly conditioned; shrinking toward the
diagonal trades a little bias for a large variance reduction in the *weights*.

**Why a weight box [D].** Unconstrained min-variance is notoriously corner-seeking: it piles
into whichever asset happens to show the lowest recent variance, which is usually a momentum
bet wearing a disguise. Capping at 2–25% forces genuine diversification and caps single-name
risk.

**Prediction.** Lowest volatility and lowest drawdown of the four. Return well below SPY.
Sharpe at or below SPY.

**Falsifier.** Sharpe materially above SPY.

**Result: as predicted.** Sharpe 0.730. Volatility 7.25% — less than 40% of SPY's 18.28% —
at the cost of giving up 12.3 points of CAGR.

---

## B. Structural design decisions  [all D — reasoned before the holdout]

**Why ETFs, not the stock universe [D].** The 12-stock and broad-stock panels in this project
are built from names that exist today, so their long histories are survivorship-contaminated. An
ETF is a fund vehicle: one that still trades has an unbroken price *and* distribution record.
This raises data validity, which was the binding constraint.

**Why "beat SPY on return" was declared out of scope [D].** SPY returned 11.34% CAGR over the
full sample and 17.55% over the holdout. Over a decade that equity-led, a diversified policy
*must* give up return. Declaring the claim out of scope in advance was a deliberate honesty
choice: it is better to state an unreachable target than to quietly redefine the target after
seeing results. **I should be explicit that this made the study very likely to fail, and I
chose it anyway.**

**Why these four and not others [D].** They span the space without tuning: EW = zero parameters,
60/40 = zero estimation, IVOL = volatility-only estimation, min-var = full optimisation. A rule
set that spans from "no parameters" to "full optimisation" tests whether *any* degree of
allocation sophistication helps. Adding a fifth rule after seeing results would have broken the
protocol.

**Why monthly rebalancing [D].** Low turnover, lower cost drag, and it matches the
rebalancing-premium literature. Weekly would add cost without theoretical justification.

**Why a point-in-time universe rule [D].** An ETF enters only after 252 prior observations.
Without it, BIL and HYG would appear in 2003 with fabricated history.

**Why a stationary block bootstrap, not iid [D].** Monthly/daily ETF returns are serially
dependent and overlapping. An iid bootstrap would understate the confidence interval and
manufacture significance. Mean block length 126 trading days ≈ 6 months.

**Why the holdout is 8 years, not 2 [D].** 91 monthly observations is the difference between
"we cannot detect this" and "we can." Short holdouts are why the project's news pilots could
not conclude anything.

---

## C. What the reasoning predicts about the result — and whether it held

Stated as a pre-test falsifiable claim set:

| Rule | Predicted | Observed | Held? |
|---|---|---|---|
| R1 | Sharpe ≈ SPY, DD much lower | 0.951 vs 0.960; DD −21.6% vs −32.1% | ✅ |
| R2 | Sharpe ≥ SPY, DD lower | 0.988 vs 0.960; DD −22.4% | ✅ directionally, ❌ statistically |
| R3 | Sharpe < SPY, DD lower | 0.862; DD −20.9% | ✅ |
| R4 | Sharpe < SPY, lowest DD | 0.730; DD −19.0% | ✅ |
| All | Return << SPY | 5.3–11.0% vs 17.55% | ✅ |

**Every directional prediction held.** The model was not surprised by the outcome.

That is the actual point of having a mechanism. A strategy whose result I cannot predict in
advance is a curve fit wearing a costume — and that is precisely how the previous ~25
experiments in this project produced numbers that did not survive the next window.

---

## D. The honest weakness in this design

The four rules are **all risk-management rules.** None has a mechanism for *earning excess
return*. So the study was designed so that the only achievable outcome was a smoother ride, and
criterion G3 (retain ≥70% of SPY's return) was close to unreachable by construction.

I made that choice knowingly and disclosed it in the protocol before running. But the student
should understand the trade: **this study could mostly only ever have told us "less risk, less
return."** A study aimed at excess return would need an alpha mechanism — an economic reason to
expect one asset class or security to outperform — and none of R1–R4 contains one. That is a
real limitation of the design, not a limitation of the execution.
