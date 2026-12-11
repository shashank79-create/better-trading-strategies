"""
AUDIT of work/broad_stock_parquet/*.parquet and work/broad_monthly/*.parquet

The decisive question for this project: does this dataset contain delisted / dead
securities, or only names still listed today?  If every ticker's history runs to the
panel end date, the panel is survivorship-selected and cannot support a performance claim.

Read-only.
"""
from __future__ import annotations
import os, glob, json
import pandas as pd
import numpy as np

ROOT = r"C:\Users\shashank\Documents\Codex\2026-10-09\files-mentioned-by-the-user-finalized\work"
DAILY = os.path.join(ROOT, "broad_stock_parquet")
MONTH = os.path.join(ROOT, "broad_monthly")

def hr(c="-", n=118):
    print(c * n)

# ---------------------------------------------------------------- schema
hr("=")
print("SCHEMA DISCOVERY - broad_stock_parquet")
hr("=")
f0 = sorted(glob.glob(os.path.join(DAILY, "*.parquet")))[0]
d0 = pd.read_parquet(f0)
print("file opened :", os.path.basename(f0))
print("shape       :", d0.shape)
print("columns     :", list(d0.columns))
print("dtypes      :")
print(d0.dtypes.to_string())
print("\nhead:")
print(d0.head(3).to_string())
print("\nindex name / type:", d0.index.name, type(d0.index).__name__)
if not isinstance(d0.index, pd.RangeIndex):
    print("index sample:", list(d0.index[:3]))
print("\nIf there is an identifying column, show its nunique:")
for c in d0.columns:
    if d0[c].dtype == object or str(d0[c].dtype).startswith("str"):
        print(f"   {c}: nunique={d0[c].nunique()}  e.g. {list(pd.unique(d0[c])[:5])}")

# ---------------------------------------------------------------- per-shard summary
print()
hr("=")
print("PER-SHARD SUMMARY")
hr("=")
print(f"{'shard':8s} {'rows':>10s} {'tickers':>9s} {'first':>12s} {'last':>12s} {'cols':>5s}")
hr("-")
rows = []
all_first, all_last = [], []
for p in sorted(glob.glob(os.path.join(DAILY, "*.parquet"))):
    try:
        d = pd.read_parquet(p)
    except Exception as e:
        print(f"{os.path.basename(p):8s}  ERROR {e}")
        continue
    n_rows, n_cols = d.shape
    # identify a ticker column
    tkcol = None
    for c in d.columns:
        if str(c).lower() in ("ticker", "symbol", "tkr", "secid"):
            tkcol = c; break
    if tkcol is None and d.index.name in ("ticker", "symbol"):
        tk = d.index
    elif tkcol is not None:
        tk = d[tkcol]
    else:
        tk = None
    n_tk = tk.nunique() if tk is not None else np.nan
    # date index
    di = None
    if isinstance(d.index, pd.DatetimeIndex):
        di = d.index
    else:
        for c in d.columns:
            if str(c).lower() in ("date", "dt", "datetime"):
                di = pd.to_datetime(d[c]); break
    if di is not None:
        all_first.append(di.min()); all_last.append(di.max())
        print(f"{os.path.basename(p):8s} {n_rows:10d} {str(n_tk):>9s} {str(di.min().date()):>12s} {str(di.max().date()):>12s} {n_cols:5d}")
    else:
        print(f"{os.path.basename(p):8s} {n_rows:10d} {str(n_tk):>9s} {'?':>12s} {'?':>12s} {n_cols:5d}")
    rows.append((os.path.basename(p), n_rows, n_tk, d))

if all_first:
    print()
    print("OVERALL DATE RANGE:", min(all_first).date(), "->", max(all_last).date())

# ---------------------------------------------------------------- delisting test
print()
hr("=")
print("DELISTING / SURVIVORSHIP TEST  --  the decisive question")
hr("=")
print("A ticker that stops trading well before the panel end is a DELISTED security.")
print("If (almost) no ticker stops early, the panel is survivorship-selected.")
print()
last_dates = {}
tkcount = 0
for name, n_rows, n_tk, d in rows:
    tkcol = None
    for c in d.columns:
        if str(c).lower() in ("ticker", "symbol", "tkr"):
            tkcol = c; break
    di = d.index if isinstance(d.index, pd.DatetimeIndex) else None
    if di is None:
        for c in d.columns:
            if str(c).lower() in ("date", "dt", "datetime"):
                di = pd.to_datetime(d[c]); break
    if tkcol is None or di is None:
        continue
    tmp = pd.DataFrame({"tk": d[tkcol].values, "dt": di.values})
    g = tmp.groupby("tk")["dt"].max()
    for k, v in g.items():
        last_dates[k] = v
        tkcount += 1

if last_dates:
    s = pd.Series(last_dates).sort_values()
    panel_end = s.max()
    print(f"total unique tickers          : {len(s)}")
    print(f"panel end date (max last obs) : {panel_end.date()}")
    print()
    # how many stop within 30 days of the end?
    near = (panel_end - s).dt.days <= 30
    print(f"tickers whose last obs is within 30 days of panel end : {int(near.sum())} "
          f"({100*near.mean():.1f}%)")
    print(f"tickers that STOP EARLY (>30d before end)             : {int((~near).sum())} "
          f"({100*(~near).mean():.1f}%)")
    print()
    print("Distribution of last-observation YEAR (a healthy survivorship-free panel")
    print("shows tickers ending in every year, especially 2000-2008):")
    yc = s.dt.year.value_counts().sort_index()
    for y, c in yc.items():
        bar = "#" * min(60, int(c / max(1, yc.max()) * 60))
        print(f"   {y}  {c:6d}  {bar}")
    print()
    print("Earliest-ending 25 tickers:")
    for k, v in s.head(25).items():
        print(f"   {k:12s} last observation {v.date()}")
    print()
    print("Latest-ending 10 tickers:")
    for k, v in s.tail(10).items():
        print(f"   {k:12s} last observation {v.date()}")

# ---------------------------------------------------------------- monthly
print()
hr("=")
print("broad_monthly/ SUMMARY")
hr("=")
for p in sorted(glob.glob(os.path.join(MONTH, "*.csv")))[:6]:
    try:
        d = pd.read_csv(p, nrows=3)
        print(f"{os.path.basename(p):34s} cols={list(d.columns)}")
    except Exception as e:
        print(f"{os.path.basename(p):34s} ERR {e}")
for p in sorted(glob.glob(os.path.join(MONTH, "*.parquet")))[:2]:
    try:
        d = pd.read_parquet(p)
        print(f"{os.path.basename(p):34s} shape={d.shape} cols={list(d.columns)[:12]}")
        print("   head:"); print(d.head(2).to_string())
    except Exception as e:
        print(f"{os.path.basename(p):34s} ERR {e}")
