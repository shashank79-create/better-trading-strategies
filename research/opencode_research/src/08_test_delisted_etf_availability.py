"""
08_test_delisted_etf_availability.py

The one remaining route to a survivorship-aware panel without buying CRSP/Sharadar:
extend the ETF universe to include funds that have CLOSED. If a free source still
serves prices for closed funds, we can build a panel with genuine delisting coverage.

This tests that directly. It is a data-availability probe, not a strategy test.
"""
import warnings
warnings.filterwarnings("ignore")

# Real, closed US-listed funds/ETNs. Termination dates are matters of public record.
CLOSED = {
    "UWTI": "VelocityShares 3x Long Crude ETN - liquidated 2016",
    "DWTI": "VelocityShares 3x Inverse Crude ETN - liquidated 2016",
    "TVIX": "VelocityShares Daily 2x VIX ETN - liquidated 2020",
    "GASL": "Direxion Daily Natural Gas 3x - closed",
    "GAZ":  "iPath Dow Jones Natural Gas ETN - delisted",
    "VIIX": "VelocityShares VIX Short-Term ETN - closed",
    "LD":   "iPath Bloombar Lead ETN - delisted",
    "ONG":  "iPath Pure Beta Energy ETN - delisted",
    "DGAZ": "VelocityShares 3x Inverse Natural Gas - delisted",
    "RJN":  "Elements Rogers Energy - delisted",
}

try:
    import yfinance as yf
except ImportError:
    print("yfinance not installed in this interpreter.")
    raise SystemExit(0)

print("=" * 100)
print("PROBE: does the free price source still serve CLOSED funds?")
print("=" * 100)
print(f"{'ticker':8s} {'rows':>7s} {'first':>12s} {'last':>12s}  note")
print("-" * 100)

alive, dead = [], []
for tk, note in CLOSED.items():
    try:
        d = yf.download(tk, start="2003-01-01", end="2026-10-17",
                        auto_adjust=False, progress=False, threads=False)
        if d is None or len(d) == 0:
            print(f"{tk:8s} {0:7d} {'-':>12s} {'-':>12s}  NO DATA RETURNED")
            dead.append(tk)
            continue
        if hasattr(d.columns, "nlevels") and d.columns.nlevels > 1:
            d.columns = d.columns.get_level_values(0)
        i0, i1 = d.index.min(), d.index.max()
        print(f"{tk:8s} {len(d):7d} {str(i0.date()):>12s} {str(i1.date()):>12s}  {note}")
        alive.append(tk)
    except Exception as e:
        print(f"{tk:8s} {'ERR':>7s} {'-':>12s} {'-':>12s}  {type(e).__name__}: {str(e)[:40]}")
        dead.append(tk)

print()
print("-" * 100)
print(f"closed funds with retrievable price history : {len(alive)} / {len(CLOSED)}")
print(f"closed funds with NO retrievable history    : {len(dead)} / {len(CLOSED)}")
print()
if len(alive) >= 5:
    print("VERDICT: the source DOES retain some closed funds. A survivorship-aware multi-asset")
    print("         panel is potentially constructible for free. Requires a fuller candidate")
    print("         list and verification of each fund's true termination date.")
else:
    print("VERDICT: the free source largely does NOT retain closed funds. Building a")
    print("         survivorship-aware panel from it is not credible, and the data blocker")
    print("         stands: a license (CRSP) or a paid vendor (Sharadar/Norgate) is required.")
