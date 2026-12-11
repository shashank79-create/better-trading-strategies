"""Quantify a sixth defect found while running the defect-scale measurement.

The scale run's tail was not vintage-mixing error: ICE carries
`EarningsPerShareDiluted` = 120,000,000.0 USD/share, roughly 10^8 times its true EPS of ~$2.
That is a mis-scaled or mis-tagged fact in the filer's own XBRL, and no amount of careful
keying can repair it -- it needs an explicit outlier screen.

This script is a POST-HOC diagnostic. It was not predeclared in
config/DEFECT_SCALE_v1.0_FROZEN.md, and it is labelled as such wherever it is reported.

Screen (fixed before this script's first run):
    a fact is IMPLAUSIBLE if  |val| > 1000 * median(|val| over that company's facts)
                        and  |val| > 100
The second condition stops a company whose median EPS is a fraction of a cent from flagging
everything. Both are stated so the reader can recompute.

Run:  python -W ignore src/13_source_scale_audit.py
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
OUT = RESEARCH / "outputs"
TMP = RESEARCH / "data" / "sec_scale" / "tmp"

UA = {"User-Agent": "Independent academic replication; contact research@example.org",
      "Accept-Encoding": "identity"}
URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
SLEEP = 0.13
RATIO = 1000.0
FLOOR = 100.0


def main() -> int:
    src = pd.read_csv(OUT / "defect_scale_by_company.csv")
    inc = src[src.status == "included"].copy()
    TMP.mkdir(parents=True, exist_ok=True)

    rows = []
    for i, r in inc.iterrows():
        cik, tk = int(r.cik), str(r.ticker)
        try:
            req = urllib.request.Request(URL.format(cik=cik), headers=UA)
            b = json.load(urllib.request.urlopen(req, timeout=90))
        except Exception as e:                                   # noqa: BLE001
            rows.append(dict(cik=cik, ticker=tk, error=f"{type(e).__name__}"))
            continue
        node = b.get("facts", {}).get("us-gaap", {}).get("EarningsPerShareDiluted", {})
        vals = [float(x["val"]) for x in node.get("units", {}).get("USD/shares", [])
                if "val" in x]
        if not vals:
            continue
        a = np.abs(np.array(vals, dtype=float))
        med = float(np.median(a))
        impl = (a > RATIO * med) & (a > FLOOR) if med > 0 else np.zeros(len(a), bool)
        rows.append(dict(
            cik=cik, ticker=tk, n_facts=len(a), median_abs=med, max_abs=float(a.max()),
            n_implausible=int(impl.sum()),
            max_implausible_ratio=float((a[impl] / med).max()) if impl.any() and med > 0 else 0.0,
        ))
        if (i + 1) % 30 == 0:
            print(f"  {i + 1}/{len(inc)}", flush=True)
        time.sleep(SLEEP)

    d = pd.DataFrame(rows)
    d.to_csv(OUT / "defect_scale_source_magnitudes.csv", index=False)
    bad = d[d.get("n_implausible", pd.Series(dtype=int)).fillna(0) > 0]

    print()
    print(f"companies scanned                : {len(d)}")
    print(f"companies with >=1 implausible   : {len(bad)}")
    print(f"implausible facts                : {int(bad.n_implausible.sum())}")
    print(f"largest ratio to own median      : {d.max_implausible_ratio.max():.0f}x")
    if len(bad):
        print("\naffected companies:")
        print(bad.sort_values("max_implausible_ratio", ascending=False)
                 .head(20)[["ticker", "n_facts", "median_abs", "max_abs",
                            "n_implausible", "max_implausible_ratio"]]
                 .to_string(index=False))

    summary = dict(
        note="POST-HOC diagnostic; not predeclared in DEFECT_SCALE_v1.0_FROZEN.md",
        screen=f"|val| > {RATIO:g} * company median |val| AND |val| > {FLOOR:g}",
        n_companies=len(d),
        n_companies_affected=int(len(bad)),
        n_implausible_facts=int(bad.n_implausible.sum()),
        max_ratio=float(d.max_implausible_ratio.max()),
        examples=bad.sort_values("max_implausible_ratio", ascending=False)
                   .head(10)[["ticker", "n_implausible", "max_abs"]]
                   .to_dict("records"),
    )
    (OUT / "defect_scale_source_magnitudes.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")
    print("\nwrote defect_scale_source_magnitudes.csv / .json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
