"""
01_download.py — Acquire the raw market data. POINT-IN-TIME SAFE BY CONSTRUCTION.

Downloads daily OHLCV + dividends + splits for a universe of highly liquid ETFs.
Every asset is chosen because it is a *fund vehicle*, not an operating company:
an ETF that still trades today has a continuous, unbroken price history and a
continuous dividend stream, so it carries far less survivorship contamination
than a panel of individual stocks (which silently drops the dead ones).

RAW FILES ARE NEVER EDITED. All cleaning happens in 02_build_panel.py.

Usage:  python 01_download.py
"""
from __future__ import annotations
import sys, time, json, hashlib
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

START = "2003-01-01"
END = "2026-10-17"

# ---------------------------------------------------------------------------
# UNIVERSE. Three blocks.
#   EQUITY  - broad participation in the equity risk premium
#   DEFENCE - assets that historically rally *during* equity drawdowns
#   DIVERSIFY - real assets with distinct return drivers
# Late-inception ETFs (HYG 2007, BIL 2007, ...) are handled by the point-in-time
# universe rule in 02_build_panel.py, never by back-filling.
# ---------------------------------------------------------------------------
UNIVERSE = {
    # ---- equity ----------------------------------------------------------
    "SPY":  "US large-cap equity",
    "QQQ":  "US large-cap growth equity",
    "IWM":  "US small-cap equity",
    "EFA":  "Developed ex-US equity",
    "EEM":  "Emerging-market equity",
    "VGK":  "Developed-Europe equity",
    # ---- defence ---------------------------------------------------------
    "TLT":  "US long Treasuries",
    "IEF":  "US intermediate Treasuries",
    "LQD":  "US investment-grade credit",
    "HYG":  "US high-yield credit",
    "VNQ":  "US REITs",
    # ---- diversify -------------------------------------------------------
    "GLD":  "Gold",
    "DBC":  "Broad commodity basket",
    "GSG":  "S&P GSCI commodity index",
    # ---- cash -----------------------------------------------------------
    "SHY":  "US 1-3yr Treasuries (cash proxy)",
    "BIL":  "US 1-3m T-bills (cash proxy)",
}
BENCHMARK = {"SPY": "US large-cap equity buy & hold"}

def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def main() -> int:
    import yfinance as yf

    manifest = []
    for tk, desc in UNIVERSE.items():
        out = RAW / f"{tk}.csv"
        if out.exists():
            print(f"[skip] {tk:5s} already downloaded ({out.stat().st_size:,d}B)")
            manifest.append(dict(ticker=tk, description=desc, file=out.name,
                                 bytes=out.stat().st_size, sha256=sha256(out),
                                 rows=len(pd.read_csv(out))))
            continue

        print(f"[get ] {tk:5s} {desc}", flush=True)
        try:
            # auto_adjust=False gives BOTH raw OHLC and 'Adj Close'.
            # We need raw OHLC because that is what was actually tradable;
            # Adj Close is a derived, non-executable series.
            df = yf.Ticker(tk).history(start=START, end=END,
                                       auto_adjust=False, actions=True,
                                       raise_errors=False)
            if df is None or len(df) == 0:
                print(f"       !! empty response for {tk}")
                continue
            df = df.copy()
            df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
            df.index.name = "Date"
            keep = [c for c in ["Open","High","Low","Close","Adj Close",
                                "Volume","Dividends","Stock Splits"] if c in df.columns]
            df = df[keep]
            df = df[~df.index.duplicated(keep="last")].sort_index()
            df.to_csv(out)
            print(f"       ok rows={len(df):5d}  {df.index.min().date()} -> {df.index.max().date()}")
            manifest.append(dict(ticker=tk, description=desc, file=out.name,
                                 bytes=out.stat().st_size, sha256=sha256(out), rows=len(df)))
        except Exception as e:
            print(f"       !! {type(e).__name__}: {e}")
        time.sleep(0.6)   # be polite to the endpoint

    mf = RAW / "_manifest.json"
    mf.write_text(json.dumps(dict(start=START, end=END, assets=manifest,
                                  downloaded_utc=pd.Timestamp.utcnow().isoformat()),
                             indent=2))
    print(f"\n[done] {len(manifest)}/{len(UNIVERSE)} assets -> {RAW}")
    for m in manifest:
        print(f"   {m['ticker']:5s} rows={m.get('rows','?'):>5} {m['bytes']:>9,d}B  {m['description']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())