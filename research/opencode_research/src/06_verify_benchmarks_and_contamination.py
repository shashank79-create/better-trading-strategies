"""
06_verify_benchmarks_and_contamination.py

Two things needed for the audit:

(A) The MATCHED benchmark for the ETF panel was never computed. The frozen protocol used
    SPY buy-and-hold as R0. The clarified target is 'matched equal-weight buy-and-hold',
    i.e. equal-weight across the SAME panel. That number must exist before any claim.

(B) Confirm what the broad_stock_parquet actually contains (warrants? units? ETFs?) so the
    survivorship finding can be stated precisely.

Read-only.
"""
from __future__ import annotations
import os, glob, json
import numpy as np
import pandas as pd

ROOT = r"C:\Users\shashank\Documents\Codex\2026-10-09\files-mentioned-by-the-user-finalized\work"
DAILY = os.path.join(ROOT, "broad_stock_parquet")
ETFS = r"C:\Users\shashank\OneDrive\Desktop\Documents\Default Project\research\data\raw"

def hr(c="=", n=112):
    print(c * n)

TICKERS = ["SPY","QQQ","IWM","EFA","EEM","VGK","TLT","IEF","LQD","HYG","VNQ",
           "GLD","DBC","GSG","SHY","BIL"]

# ===========================================================================
hr(); print("(A) MATCHED EQUAL-WEIGHT BUY-AND-HOLD BENCHMARK FOR THE ETF PANEL"); hr()
print("Definition: at the start date, buy every eligible ETF in equal dollar amounts, then")
print("HOLD to the end. No rebalancing. Total return from adjusted close. One 10 bp purchase.")
print()

opadj, last, first = {}, {}, {}
for t in TICKERS:
    d = pd.read_csv(os.path.join(ETFS, f"{t}.csv"), index_col=0, parse_dates=True).sort_index()
    ac = d["Adj Close"].astype(float)
    # adjusted open = raw open x (AdjClose/Close)  -- same convention as the frozen protocol
    adj_open = d["Open"].astype(float) * (ac / d["Close"].astype(float))
    opadj[t] = adj_open
    first[t] = d.index.min(); last[t] = d.index.max()

ALL = pd.DataFrame(opadj)
master = ALL.index

def ew_bh(start, end, tickers=None, cost_bps=10.0):
    """Equal-weight buy-and-hold from open(start) to open(end)."""
    s, e = pd.Timestamp(start), pd.Timestamp(end)
    tk = tickers if tickers else [t for t in TICKERS if first[t] <= s]
    sub = ALL.loc[(master >= s) & (master <= e), tk].dropna()
    if len(sub) < 2:
        return None
    tot = 0.0
    for t in tk:
        # guard against any residual NaN
        x = ALL[t].loc[(master >= s) & (master <= e)].dropna()
        tot += (x.iloc[-1] / x.iloc[0])
    gross = tot / len(tk)
    net = gross * (1 - cost_bps / 1e4)
    yrs = (sub.index[-1] - sub.index[0]).days / 365.25
    return dict(start=str(sub.index[0].date()), end=str(sub.index[-1].date()),
                n=len(tk), years=yrs, cum=net - 1, cagr=net ** (1/yrs) - 1)

WINDOWS = [
    ("2003-01-02", "2026-10-16", "full file, PIT universe"),
    ("2007-06-30", "2026-10-16", "balanced 16-asset panel (the study window)"),
    ("2019-01-02", "2026-10-16", "the study HOLDOUT window"),
    ("2003-01-02", "2007-06-29", "the ONLY untouched window left"),
    ("2019-01-02", "2026-10-16", "SPY only, same window"),
]

print(f"{'window':>24s} {'n':>3s} {'years':>6s} {'cum %':>10s} {'CAGR %':>8s}   label")
hr("-")
spy_res = None
for a, b, lbl in WINDOWS:
    if lbl == "SPY only, same window":
        r = ew_bh(a, b, ["SPY"])
        spy_res = r
    else:
        r = ew_bh(a, b)
    if r:
        print(f"{r['start']+'->'+r['end']:>24s} {r['n']:3d} {r['years']:6.2f} "
              f"{r['cum']*100:10.2f} {r['cagr']*100:8.2f}   {lbl}")

print()
hr("-")
print("REFERENCE single-asset buy-and-hold over the holdout 2019-01-02 -> 2026-10-16:")
spy_cum = ew_bh("2019-01-02", "2026-10-16", ["SPY"])["cum"]
qqq_cum = ew_bh("2019-01-02", "2026-10-16", ["QQQ"])["cum"]
print(f"   SPY buy-and-hold cum = {spy_cum*100:8.2f}%")
print(f"   QQQ buy-and-hold cum = {qqq_cum*100:8.2f}%")
print()
print("From the frozen study (RESULTS.md), holdout net cumulative, 10 bp:")
print("   R0_SPY_BH  +252.27%     <- what the protocol measured against")
print("   R1_EW      +107.02%     <- equal weight REBALANCED monthly")
print("   R2_6040    +125.04%")
print("   R3_IVOL    + 85.01%")
print("   R4_MINVAR  + 49.42%")
print()
print(">> The matched EW BUY-AND-HOLD benchmark above is the number the clarified target")
print(">> requires. Compare it against R1_EW (rebalanced) -- they are NOT the same benchmark.")

# ===========================================================================
print()
hr(); print("(B) WHAT IS ACTUALLY INSIDE broad_stock_parquet"); hr()

syms = []
for p in sorted(glob.glob(os.path.join(DAILY, "*.parquet"))):
    d = pd.read_parquet(p, columns=["symbol"])
    syms.extend(d["symbol"].unique().tolist())
syms = sorted(set(syms))
print("unique symbols:", len(syms))

suffix = pd.Series([s.split(".")[-1] if "." in s else "" for s in syms])
print("\nSymbol structure (a suffix after a dot is a share CLASS, not a warrant):")
vc = suffix.value_counts()
for k, v in vc.head(12).items():
    print(f"   suffix {k!r:8s} : {v}")

# warrants / units / rights are usually >=5 chars ending in W/U/R
tail = pd.Series([s[-1] if len(s) >= 5 else "" for s in syms])
print("\nLast character of symbols >=5 chars (W=warrant, U=unit, R=right):")
for k, v in tail.value_counts().head(10).items():
    print(f"   ends {k!r:4s} : {v}")

print("\nExamples of likely non-common-share instruments found in the panel:")
ex = [s for s in syms if len(s) >= 5 and s[-1] in ("W", "U")][:20]
print("   ", ex)

print("\nKnown ETFs / trusts present (these are funds, not operating companies):")
etf_like = [s for s in syms if s in {"SPY","QQQ","IWM","EFA","EEM","TLT","IEF","LQD","HYG",
                                     "VNQ","GLD","SLV","USO","UNG","XLE","XLF","XLK","XLV",
                                     "XLI","XLP","XLY","XLU","XLB","XRT","SMH","IBB","FXI",
                                     "EWJ","EWZ","EWG","EWU","VTI","VOO","VEA","VWO","AGG",
                                     "BND","TIP","MBB","JNK","EMB","PFF","RWR","IYR","DIA"}]
print("   ", sorted(etf_like) if etf_like else "none of the common ones")

print()
hr("-"); print("SURVIVORSHIP SUMMARY (restated for the record)"); hr("-")
print("""  tickers whose last observation is 1998-2017 : 1   (only TAP.A, 2015)
  tickers whose last observation is 2018-2020 : 1,642
  tickers still present at 2021-06-14         : 6,143   (78.9%)

  A survivorship-free US panel would show thousands of names ending in
  1999, 2000, 2001 ... 2017 from bankruptcies, buyouts and delistings.
  This panel shows NONE before 2015. Every company that died before 2018
  is absent, so 1998-2017 results are computed on a universe of companies
  that all survived to 2018.""")
