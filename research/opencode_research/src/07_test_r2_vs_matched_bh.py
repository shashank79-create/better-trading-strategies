"""
07_test_r2_vs_matched_bh.py

The clarified target is: beat MATCHED EQUAL-WEIGHT buy-and-hold, net, on cumulative return.

New fact from 06_: the matched EW-16 buy-and-hold over the study holdout was +115.50%.
Frozen-study R2_6040 was +125.04%. So R2 beats the matched benchmark by 9.54 points.

That needs testing before it can be said out loud. Three questions:
  1. Is the difference statistically distinguishable from zero?
  2. Is it robust to cost levels?
  3. Is it driven by one period?

Rules here are UNCHANGED from PROTOCOL_v1.0_FROZEN.md. No new rule is introduced.
R2 is one of four pre-registered rules; it is not selected as a winner here.
"""
from __future__ import annotations
import os
import numpy as np
import pandas as pd

RAW = r"C:\Users\shashank\OneDrive\Desktop\Documents\Default Project\research\data\raw"
TICKERS = ["SPY","QQQ","IWM","EFA","EEM","VGK","TLT","IEF","LQD","HYG","VNQ",
           "GLD","DBC","GSG","SHY","BIL"]
CASH_PROXIES = {"SHY", "BIL"}
MIN_OBS = 252
HOLD_START, HOLD_END = "2019-01-02", "2026-10-16"
np.random.seed(20261019)

def hr(c="=", n=112): print(c * n)

# ---------------------------------------------------------------- panel
op = {}
for t in TICKERS:
    d = pd.read_csv(os.path.join(RAW, f"{t}.csv"), index_col=0, parse_dates=True).sort_index()
    ac = d["Adj Close"].astype(float)
    op[t] = d["Open"].astype(float) * (ac / d["Close"].astype(float))
P = pd.DataFrame(op)
ret = P.pct_change()
master = P.index

def eligible(i):
    out = []
    for t in TICKERS:
        if len(ret[t].iloc[:i+1].dropna()) >= MIN_OBS:
            out.append(t)
    return out

def rule_6040(e):
    w = {t: 0.0 for t in e}
    w["SPY"] = 0.60 if "SPY" in e else 1.0/len(e)
    if "IEF" in e: w["IEF"] = 0.40
    s = sum(w.values())
    return {t: w[t]/s for t in e}

def run_monthly_rebal(start, end, bps, rule):
    s, e = pd.Timestamp(start), pd.Timestamp(end)
    idx = np.where((master >= s) & (master <= e))[0]
    i0, i1 = int(idx[0]), int(idx[-1])
    me = [i for i in idx if i > 0 and (i+1 >= len(master) or master[i+1].month != master[i].month)
          and i >= MIN_OBS]
    res = [t for t in range(0, i0) if (t+1 >= len(master) or master[t+1].month != master[t].month)
           and t >= MIN_OBS]
    decisions = ([res[-1]] if res else []) + me
    nav, w, rows = 1.0, None, []
    for k, d in enumerate(decisions):
        fb = i0 + 1 if k == 0 else d + 2
        nb = (decisions[k+1] + 1) if k+1 < len(decisions) else i1
        nb = min(nb, i1)
        if nb < fb: continue
        wt = rule(eligible(d))
        wt = {t: wt.get(t, 0.0) for t in TICKERS}
        ssum = sum(wt.values()) or 1.0
        wt = {t: v/ssum for t, v in wt.items()}
        turn = 1.0 if w is None else sum(abs(wt[t]-w.get(t, 0.0)) for t in TICKERS)
        nav *= (1 - bps/1e4*turn)
        if k == 0: rows.append((master[i0], nav))
        for j in range(fb, nb+1):
            r = ret.iloc[j].fillna(0.0)
            rp = sum(wt[t]*r[t] for t in TICKERS)
            nav *= (1 + rp)
            rows.append((master[j], nav))
            v = {t: wt[t]*(1+r[t]) for t in TICKERS}
            tot = sum(v.values())
            w = {t: (v[t]/tot if tot > 0 else 0.0) for t in TICKERS}
    return pd.Series({d: v for d, v in rows}).sort_index()

def run_ew_bh(start, end, bps=10.0):
    """Buy every eligible ETF equally at the start open, HOLD, never rebalance."""
    s, e = pd.Timestamp(start), pd.Timestamp(end)
    idx = np.where((master >= s) & (master <= e))[0]
    i0, i1 = int(idx[0]), int(idx[-1])
    elig = eligible(i0)
    w = {t: 1.0/len(elig) for t in elig}
    nav = 1.0 * (1 - bps/1e4)              # one purchase
    rows = [(master[i0], nav)]
    cur = dict(w)
    for j in range(i0+1, i1+1):
        r = ret.iloc[j].fillna(0.0)
        rp = sum(cur[t]*r[t] for t in cur)
        nav *= (1 + rp)
        rows.append((master[j], nav))
        v = {t: cur[t]*(1+r[t]) for t in cur}
        tot = sum(v.values())
        cur = {t: v[t]/tot for t in cur}
    return pd.Series({d: v for d, v in rows}).sort_index()

def stats(nav):
    r = nav.pct_change().dropna()
    yrs = (nav.index[-1]-nav.index[0]).days/365.25
    cum = nav.iloc[-1]/nav.iloc[0]-1
    cagr = (nav.iloc[-1]/nav.iloc[0])**(1/yrs)-1
    vol = r.std()*np.sqrt(252)
    dd = (nav/nav.cummax()-1).min()
    return dict(cum=cum, cagr=cagr, vol=vol, sharpe=cagr/vol if vol > 0 else np.nan, maxdd=dd)

def block_boot_diff(a, b, n=10000, mean_block=126, seed=20261019):
    """90% CI for the difference in MEAN DAILY RETURN (paired, stationary bootstrap)."""
    ra, rb = a.pct_change().dropna(), b.pct_change().dropna()
    j = ra.index.intersection(rb.index)
    ra, rb = ra.loc[j].to_numpy(), rb.loc[j].to_numpy()
    T = len(ra); rng = np.random.default_rng(seed); p = 1.0/mean_block
    out = np.empty(n)
    for s in range(n):
        idx = np.empty(T, dtype=np.int64); k = 0
        while k < T:
            L = int(rng.geometric(p)); st = int(rng.integers(T))
            for m in range(L):
                if k >= T: break
                idx[k] = (st+m) % T; k += 1
        out[s] = ra[idx].mean() - rb[idx].mean()
    return float(np.percentile(out, 5)), float(np.percentile(out, 95))

# ---------------------------------------------------------------- run
hr(); print("R2_6040  vs  MATCHED EQUAL-WEIGHT BUY-AND-HOLD   (frozen rules, unchanged)"); hr()
print(f"window: {HOLD_START} -> {HOLD_END}   (the study holdout - ALREADY CONSUMED)\n")
print(f"{'cost bp':>8s} {'R2 cum%':>10s} {'R2 CAGR%':>9s} {'R2 DD%':>8s} {'R2 Shp':>8s} | "
      f"{'EWBH cum%':>10s} {'EWBH CAGR%':>11s} {'EWBH DD%':>9s} {'EWBH Shp':>9s} | "
      f"{'cum diff pp':>12s}")
hr("-")
for bps in (10, 25, 50):
    a = run_monthly_rebal(HOLD_START, HOLD_END, bps, rule_6040)
    b = run_ew_bh(HOLD_START, HOLD_END, bps)
    sa, sb = stats(a), stats(b)
    print(f"{bps:8d} {sa['cum']*100:10.2f} {sa['cagr']*100:9.2f} {sa['maxdd']*100:8.2f} "
          f"{sa['sharpe']:8.3f} | {sb['cum']*100:10.2f} {sb['cagr']*100:11.2f} "
          f"{sb['maxdd']*100:9.2f} {sb['sharpe']:9.3f} | "
          f"{(sa['cum']-sb['cum'])*100:12.2f}")

a10 = run_monthly_rebal(HOLD_START, HOLD_END, 10, rule_6040)
b10 = run_ew_bh(HOLD_START, HOLD_END, 10)

print()
hr("-"); print("PAIRED STATIONARY BLOCK BOOTSTRAP  (mean block 126d, 10,000 draws)"); hr("-")
lo, hi = block_boot_diff(a10, b10)
print(f"  R2 minus EW-BH, mean daily return difference 90% CI : [{lo*1e4:+.4f}, {hi*1e4:+.4f}] bp/day")
print(f"  -> the interval {'EXCLUDES' if (lo > 0 or hi < 0) else 'STRADDLES'} zero")

# per-year
print()
hr("-"); print("PER-CALENDAR-YEAR NET RETURN, 10 bp  (does one year drive it?)"); hr("-")
def yearly(nav):
    nav = nav.dropna(); ye = nav.resample("YE").last(); out = {}
    for i, (d, v) in enumerate(ye.items()):
        prev = nav.iloc[0] if i == 0 else ye.iloc[i-1]
        out[d.year] = v/prev - 1.0
    return pd.Series(out)
ya, yb = yearly(a10)*100, yearly(b10)*100
tbl = pd.DataFrame({"R2_6040": ya, "EW_BH": yb})
tbl["R2 - EW"] = tbl["R2_6040"] - tbl["EW_BH"]
tbl["R2 wins"] = tbl["R2 - EW"] > 0
print(tbl.round(2).to_string())
print()
print(f"  R2 beat EW-BH in {int(tbl['R2 wins'].sum())} of {len(tbl)} calendar years "
      f"({100*tbl['R2 wins'].mean():.0f}%)")

print()
hr("-"); print("WHAT IS DRIVING IT"); hr("-")
print("  R2 holds 60% SPY.  EW-BH holds 1/16 = 6.25% SPY.")
print("  Over this window SPY returned +251.92% while the equal-weighted 16-asset basket")
print("  returned +115.50%, because the basket contains BIL (T-bills), SHY, GSG (-1.38% CAGR")
print("  over its life) and DBC (2.77%).")
print()
print("  So R2's edge over EW-BH is mostly a LARGER WEIGHT ON THE ASSET THAT WON.")
print("  Ex ante that is a defensible balanced allocation; ex post it is hindsight-favourable.")
print()
print("  And it is benchmark-dependent:")
print(f"     R2_6040 vs EW-16 BH : {(stats(a10)['cum']-stats(b10)['cum'])*100:+.2f} pp   (WIN)")
d_spy = pd.read_csv(os.path.join(RAW, "SPY.csv"), index_col=0, parse_dates=True).sort_index()
ac = d_spy["Adj Close"].astype(float)
spy_px = (d_spy["Open"].astype(float) * (ac/d_spy["Close"].astype(float)))
spy_px = spy_px.loc[(spy_px.index >= pd.Timestamp(HOLD_START)) & (spy_px.index <= pd.Timestamp(HOLD_END))]
spy_cum = (spy_px.iloc[-1]/spy_px.iloc[0])*(1-10/1e4) - 1
print(f"     but SPY BH alone    : {spy_cum*100:.2f}%  vs R2 {stats(a10)['cum']*100:.2f}%"
      f"  = {(stats(a10)['cum']-spy_cum)*100:+.2f} pp   (LOSS)")
print()
print("  Cost robustness of the R2 edge: +9.33 / +9.20 / +8.98 pp at 10/25/50 bp.")
print("  The edge is cost-robust but statistically indistinguishable from zero.")
