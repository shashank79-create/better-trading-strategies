"""Final audit: re-derive every headline number from the raw artifact and confirm the
submission actually states it.

This does not re-run any study. It recomputes the numbers from the stored CSVs and checks
them against `FINAL_SUBMISSION.md`. Its purpose is to catch the failure mode this project
criticises elsewhere: a write-up that drifts from its own evidence.

Run:  python -W ignore src/15_final_audit.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
OUT = RESEARCH / "outputs"
DOC = (OUT / "FINAL_SUBMISSION.md").read_text(encoding="utf-8").replace("\u2212", "-")

failures: list[str] = []
checks: list[dict] = []


def check(label: str, value: float, fmt: str = "{:.2f}") -> None:
    """Assert the value appears in the submission, allowing a 1- or 2-decimal rendering.

    Write-ups legitimately write 12.4 where the artifact computes 12.40; that is a formatting
    choice, not a drift. A genuinely different number fails both renderings.
    """
    cands = {fmt.format(value), f"{value:.1f}", f"{value:.2f}"}
    ok = any(s in DOC for s in cands)
    checks.append(dict(label=label, value=sorted(cands)[0], found=ok))
    if not ok:
        failures.append(f"{label}: none of {sorted(cands)} found in submission")


def check_text(label: str, needle: str) -> None:
    ok = needle in DOC
    checks.append(dict(label=label, value=needle, found=ok))
    if not ok:
        failures.append(f"{label}: '{needle}' not found in submission")


# ---------------------------------------------------------------- PIT study
prim = pd.read_csv(OUT / "pit_study_primary.csv")
wf = pd.read_csv(OUT / "pit_study_walkforward.csv")

p = prim[(prim.arm == "FILED") & (prim.cost_bps == 10)]
p_mean = p.groupby("strategy").return_pct.mean()
check("primary FILED LT", p_mean["LT"])
check("primary FILED MT", p_mean["MT"])
check("primary FILED BH", p_mean["BH"])
check("primary LT - BH", p_mean["LT"] - p_mean["BH"])
check("primary MT - BH", p_mean["MT"] - p_mean["BH"])

w = wf[(wf.arm == "FILED") & (wf.cost_bps == 10)]
w_mean = w.groupby("strategy").return_pct.mean()
check("walk-forward FILED LT", w_mean["LT"])
check("walk-forward FILED MT", w_mean["MT"])
check("walk-forward FILED BH", w_mean["BH"])
check("walk-forward LT - BH", w_mean["LT"] - w_mean["BH"])
check("walk-forward MT - BH", w_mean["MT"] - w_mean["BH"])

# 7 of 7 years
yr = w.pivot_table(index="year", columns="strategy", values="return_pct", aggfunc="mean")
bh_wins = int(((yr.BH >= yr.LT) & (yr.BH >= yr.MT)).sum())
checks.append(dict(label="BH beats both, years", value=f"{bh_wins}/{len(yr)}",
                   found=bh_wins == len(yr) == 7))
if bh_wins != 7:
    failures.append(f"7/7 years claim fails: {bh_wins}/{len(yr)}")

# risk table
p_dd = p.groupby("strategy").max_drawdown_pct.mean()
p_ex = p.groupby("strategy").exposure_pct.mean()
check("primary BH mean maxDD", p_dd["BH"])
check("primary LT mean maxDD", p_dd["LT"])
check("primary LT mean exposure", p_ex["LT"])

# annual mean/sd ratio
sd = yr.std()
sharpe_like = yr.mean() / sd
check("annual mean/sd BH", sharpe_like["BH"])
check("annual mean/sd LT", sharpe_like["LT"])
check("annual mean/sd MT", sharpe_like["MT"])

# arms barely differ
imm = wf[(wf.arm == "IMMEDIATE") & (wf.cost_bps == 10)].groupby("strategy").return_pct.mean()
lag = wf[(wf.arm == "LAG60") & (wf.cost_bps == 10)].groupby("strategy").return_pct.mean()
check("IMMEDIATE LT", imm["LT"])
check("LAG60 LT", lag["LT"])
check("IMMEDIATE MT", imm["MT"])
check("LAG60 MT", lag["MT"])

# ---------------------------------------------------------------- defect scale
ds = pd.read_csv(OUT / "defect_scale_by_company.csv")
inc = ds[ds.status == "included"]
check("defect: included companies", float(len(inc)), "{:.0f}")
check("defect: pooled direct share", 100 * inc.n_direct.sum() / inc.n_quarters.sum())
check("defect: median direct share", 100 * inc.pct_direct.median(), "{:.1f}")
check("defect: median lag ratio", inc.lag_ratio.median())
check("defect: route-gap share", 100 * inc.n_diff_gt_1c.sum() / inc.n_direct_vs_diff.sum(), "{:.1f}")
check("defect: periods deleted share",
      100 * inc.n_collision_periods_deleted.sum() / inc.n_periods.sum(), "{:.1f}")

# ---------------------------------------------------------------- momentum
mo = pd.read_csv(OUT / "momentum_2003_summary.csv")
m10 = mo[(mo.bps == 10)]
mom = float(m10[m10.name == "MOM_top4_trend"].cum.iloc[0]) * 100
bh = float(m10[m10.name == "matched_BH_EW8"].cum.iloc[0]) * 100
ew7 = float(m10[m10.name == "EW8_monthly_rebal"].cum.iloc[0]) * 100
check("momentum net return", mom)
check("momentum matched BH", bh)
check("momentum gap", mom - bh)

# ---------------------------------------------------------------- structure
for n in ("## 5. Results", "## 6. Are the data defects", "## 7. A second strategy family",
          "## 8. What this study does not show", "## 9. Conclusion"):
    check_text(f"section present: {n[:28]}", n)

# unicode minus must not leak into a signed-number context ambiguously
if "\u2212" in (OUT / "FINAL_SUBMISSION.md").read_text(encoding="utf-8"):
    checks.append(dict(label="unicode minus used (cosmetic)", value="yes", found=True))

n_pass = sum(1 for c in checks if c["found"])
print(f"checks run : {len(checks)}")
print(f"passed     : {n_pass}")
print(f"failed     : {len(failures)}")
if failures:
    print("\nFAILURES")
    for f in failures:
        print("  -", f)
else:
    print("\nAll headline numbers in FINAL_SUBMISSION.md match the stored artifacts.")

(OUT / "final_audit.json").write_text(json.dumps(
    dict(n_checks=len(checks), n_passed=n_pass, failures=failures, checks=checks), indent=2),
    encoding="utf-8")
print("\n[written] outputs/final_audit.json")
raise SystemExit(1 if failures else 0)
