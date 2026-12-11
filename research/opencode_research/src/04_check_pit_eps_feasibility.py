"""Feasibility check: can the instructor's DBN method be run point-in-time on its own 12 names?

The method consumes PE* (a price-to-earnings state) and TTM EPS. That requires an EPS series
whose availability date is known. SEC CompanyFacts carries a true EDGAR `filed` date per fact,
so it is the only point-in-time source in this project.
"""
import json, os, glob
import pandas as pd

W = r"C:\Users\shashank\Documents\Codex\2026-10-09\files-mentioned-by-the-user-finalized\work\sec_companyfacts"
UNIVERSE = ["AAPL", "ADBE", "BLK", "COST", "HD", "ITUB", "MA", "MCD", "NTES", "NVDA", "SAN", "UNH"]

print("=" * 118)
print("POINT-IN-TIME EPS COVERAGE FROM SEC COMPANYFACTS   (each value carries a true EDGAR filed date)")
print("=" * 118)
hdr = ("{:10s} {:10s} {:6s} {:>12s} {:>12s} {:>10s} {:>10s} {:>10s}"
       .format("ticker", "tag", "unit", "first qtr", "last qtr", "nQ 10-21", "nQ 11-20", "nQ 11-20 ok"))
print(hdr)
print("-" * 118)

rows = []
for p in sorted(glob.glob(os.path.join(W, "*.json"))):
    b = os.path.basename(p)
    if b == "manifest.json":
        continue
    tk = b.split("_")[0]
    d = json.load(open(p, encoding="utf-8"))
    g = d.get("facts", {}).get("us-gaap", {})
    for tag in ["EarningsPerShareDiluted", "EarningsPerShareBasic"]:
        if tag not in g:
            continue
        for unit, arr in g[tag]["units"].items():
            df = pd.DataFrame(arr)
            if not {"start", "end", "val", "filed"}.issubset(df.columns):
                continue
            df = df.dropna(subset=["start", "end", "val", "filed"])
            df["start"] = pd.to_datetime(df["start"])
            df["end"] = pd.to_datetime(df["end"])
            df["days"] = (df["end"] - df["start"]).dt.days
            q = df[(df["days"] >= 60) & (df["days"] <= 100)].copy()   # quarterly periods only
            q["filed"] = pd.to_datetime(q["filed"])
            if not len(q):
                continue
            q = q.sort_values("filed")
            # point-in-time count: distinct quarter-ends with a filing on/before 2020-12-31
            pit = q[q["filed"] <= "2020-12-31"]
            m1 = pit[pit["end"] >= "2010-01-01"]
            m2 = pit[pit["end"] >= "2011-01-01"]
            rows.append((tk, tag, unit, len(q), q["end"].min().date(), q["end"].max().date(),
                         len(m1), len(m2)))

for r in sorted(rows):
    print("{:10s} {:10s} {:6s} {:>12s} {:>12s} {:>10d} {:>10d}".format(
        r[0], r[1].replace("EarningsPerShare", "EPS."), r[2][:6],
        str(r[4]), str(r[5]), r[6], r[7]))

print()
present = set()
for p in glob.glob(os.path.join(W, "*.json")):
    b = os.path.basename(p)
    if b != "manifest.json":
        present.add(b.split("_")[0])
missing = [t for t in UNIVERSE if t not in present]
print("PAPER UNIVERSE:", UNIVERSE)
print("HAVE SEC FILING DATA :", sorted(present))
print("NO SEC DATA AT ALL   :", missing)
print()
print("=" * 118)
print("READING")
print("=" * 118)
