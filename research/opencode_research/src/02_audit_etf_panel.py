"""
AUDIT of research/data/raw/*.csv  -  the 16-ETF panel downloaded 2026-10-16.
Read-only. Establishes whether it can support a valid point-in-time test.
"""
import os, json, hashlib
import pandas as pd, numpy as np

ROOT = r"C:\Users\shashank\OneDrive\Desktop\Documents\Default Project\research"
RAW  = os.path.join(ROOT, "data", "raw")
lines = []
def P(*a):
    s = " ".join(str(x) for x in a); lines.append(str(s)); print(s)

mf = json.load(open(os.path.join(RAW, "_manifest.json")))
P("="*112)
P("ETF PANEL AUDIT   downloaded_utc =", mf["downloaded_utc"], "  requested", mf["start"], "->", mf["end"])
P("="*112)

frames = {}
P("")
P(f"{'tkr':5s} {'rows':>6s} {'first':>11s} {'last':>11s} {'cols':>4s} {'dups':>5s} {'nan%':>6s} "
  f"{'<=$0 open':>10s} {'OHLCviol':>8s} {'maxAbsAdjJump':>13s} {'div_days':>8s} {'div_amt':>8s}")
P("-"*112)
for a in mf["assets"]:
    tk = a["ticker"]
    df = pd.read_csv(os.path.join(RAW, a["file"]), index_col=0, parse_dates=True)
    frames[tk] = df
    cols = list(df.columns)
    o,h,l,c,ac = df["Open"].astype(float), df["High"].astype(float), df["Low"].astype(float), df["Close"].astype(float), df["Adj Close"].astype(float)
    dups  = int(df.index.duplicated().sum())
    nanpc = float(df.isna().mean().mean()*100)
    nonpos= int((o<=0).sum())
    viol  = int(((h < pd.concat([o,c],axis=1).max(axis=1)-1e-9) | (l > pd.concat([o,c],axis=1).min(axis=1)+1e-9)).sum())
    ratio = ac/c
    jump  = float(ratio.pct_change().abs().max())
    dv = df["Dividends"].astype(float) if "Dividends" in cols else pd.Series(0.0,index=df.index)
    P(f"{tk:5s} {len(df):6d} {str(df.index.min().date()):>11s} {str(df.index.max().date()):>11s} {len(cols):4d} "
      f"{dups:5d} {nanpc:6.3f} {nonpos:10d} {viol:8d} {jump:13.6f} {int((dv!=0).sum()):8d} {dv.sum():8.2f}")

P("")
P("Columns present in every file:", sorted(set.intersection(*[set(df.columns) for df in frames.values()])))
P("Union of all columns:", sorted(set.union(*[set(df.columns) for df in frames.values()])))

# ---- coverage / point-in-time universe feasibility -------------------------
P("")
P("="*112); P("POINT-IN-TIME UNIVERSE FEASIBILITY (the rule: an ETF enters only once it has history)"); P("="*112)
firsts = {k: v.index.min() for k,v in frames.items()}
for k,v in sorted(firsts.items(), key=lambda x:x[1]):
    P(f"  {k:5s} first observation {v.date()}")
P("")
P("  Balanced panel start (all 16 present):", max(firsts.values()).date())
P("  If the rule is 'asset must have >= 252 prior obs', the usable start for the LAST entrant")
last = max(firsts, key=lambda k: firsts[k])
idx = frames[last].index
P(f"    {last} ({firsts[last].date()}) becomes tradable from ~{(idx[252].date() if len(idx)>252 else 'n/a')}")

# ---- corporate action integrity -------------------------------------------
P("")
P("="*112); P("CORPORATE ACTION INTEGRITY  (does AdjClose/Close step only at dividend events?)"); P("="*112)
P("ETFs do not split in the equity sense, but Yahoo's Adj Close factors can still be wrong.")
for tk, df in frames.items():
    ratio = df["Adj Close"].astype(float)/df["Close"].astype(float)
    steps = (ratio.pct_change().abs() > 1e-9)
    dv = df["Dividends"].astype(float) if "Dividends" in df.columns else pd.Series(0.0,index=df.index)
    div_days = set(df.index[dv!=0])
    step_days = set(df.index[steps])
    unmatched = len(step_days - div_days)
    if unmatched:
        ex = sorted(step_days - div_days)[:5]
        P(f"  {tk:5s} ratio steps={len(step_days):4d}  dividend days={len(div_days):4d}  "
          f"steps WITHOUT a dividend that day={unmatched:3d}  e.g. {[str(d.date()) for d in ex]}")
P("  (blank above = every adjustment step coincides with an ex-dividend date: clean)")

# ---- return sanity --------------------------------------------------------
P("")
P("="*112); P("RETURN SANITY  (extreme daily moves = the NTES-style anomaly that broke a previous pilot)"); P("="*112)
P(f"{'tkr':5s} {'minRet%':>9s} {'maxRet%':>9s} {'|r|>10%':>8s} {'|r|>20%':>8s} {'worst date':>12s} "
  f"{'CAGR total%':>12s} {'annvol%':>8s}")
P("-"*112)
ann = {}
for tk, df in sorted(frames.items()):
    r = df["Adj Close"].astype(float).pct_change().dropna()
    yrs = (df.index[-1]-df.index[0]).days/365.25
    cagr = ((1+r).prod()**(1/yrs)-1)*100
    ann[tk] = cagr
    w = r.idxmin()
    P(f"{tk:5s} {r.min()*100:9.2f} {r.max()*100:9.2f} {int((r.abs()>0.10).sum()):8d} "
      f"{int((r.abs()>0.20).sum()):8d} {str(w.date()):>12s} {cagr:12.2f} {r.std()*np.sqrt(252)*100:8.2f}")

# ---- what the benchmark problem actually is -------------------------------
P("")
P("="*112); P("THE BENCHMARK PROBLEM - what 'buy and hold' can mean on this panel"); P("="*112)
P(f"{'tkr':5s} {'CAGR %':>9s}")
for tk,c in sorted(ann.items(), key=lambda x:-x[1]):
    P(f"{tk:5s} {c:9.2f}")
eq = ["SPY","QQQ","IWM","EFA","EEM","VGK"]
P("")
P(f"  SPY alone (the usual benchmark)          CAGR = {ann['SPY']:.2f}%")
P(f"  equal-weight ALL 16 ETFs, held from 2007  CAGR = {np.mean([ann[k] for k in ann if firsts[k]<=pd.Timestamp('2007-12-31')]):.2f}%")
P(f"  equal-weight ALL 16 ETFs (unfair, different start dates) = {np.mean(list(ann.values())):.2f}%")

with open(os.path.join(ROOT, "outputs", "etf_panel_audit.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\n[written] research/outputs/etf_panel_audit.txt")
