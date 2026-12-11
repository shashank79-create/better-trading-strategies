"""
11_prospective_ledger.py - append-only ledger for PROSPECTIVE_TEST_v1.0_FROZEN.md

Records, from the first trading day strictly after 2026-10-16, the daily net asset
value of every rule in the frozen protocol plus the primary benchmark R1b
(equal-weight buy-and-hold, the "matched EW buy-and-hold" of the success criterion).

Design commitments:
  * The R0-R4 path is produced by the SAME engine as the frozen retrospective study
    (functions imported from 03_run_study.py, not reimplemented), after an
    equivalence check on the frozen window that must pass before anything is written.
  * The ledger is APPEND-ONLY. Every previously written row is re-derived and must
    reproduce to 1e-9, or the run aborts. Rows are never edited or reordered.
  * If no new trading day exists yet, the script says so and writes nothing.

Usage:
    python 11_prospective_ledger.py            # record what exists
    python 11_prospective_ledger.py --refresh  # first try to download new prices
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, "data", "raw")
PROS = os.path.join(ROOT, "data", "prospective")
OUT = os.path.join(ROOT, "outputs")
os.makedirs(PROS, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

LEDGER = os.path.join(PROS, "ledger_daily.csv")
EXTRA = os.path.join(PROS, "prices_ext.csv")
STAMPS = os.path.join(PROS, "run_stamps.jsonl")

FROZEN_END = pd.Timestamp("2026-10-16")   # last date in the frozen dataset
COST_PRIMARY = 10
RULES = ["R0_SPY_BH", "R1_EW", "R1b_EW_BH", "R2_6040", "R3_IVOL", "R4_MINVAR"]
TOL = 1e-9


def load_engine():
    spec = importlib.util.spec_from_file_location("frozen_engine", os.path.join(HERE, "03_run_study.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read_frozen(ticker: str) -> pd.DataFrame:
    return pd.read_csv(os.path.join(RAW, f"{ticker}.csv"), index_col=0, parse_dates=True).sort_index()


def read_extra() -> dict:
    """Optional refreshed bars, stored long-form so a partial download is fine."""
    if not os.path.exists(EXTRA):
        return {}
    d = pd.read_csv(EXTRA, parse_dates=["Date"])
    return {t: g.set_index("Date").sort_index() for t, g in d.groupby("Ticker")}


def maybe_refresh(tickers) -> str:
    """Try to download bars after the frozen end. Failure is reported, never fatal."""
    try:
        import yfinance as yf
    except Exception as exc:                                  # pragma: no cover
        return f"yfinance unavailable ({exc}) - using local data only"
    start = (FROZEN_END - pd.Timedelta(days=10)).strftime("%Y-%m-%d")
    try:
        dl = yf.download(tickers, start=start, progress=False, auto_adjust=False, group_by="ticker")
    except Exception as exc:
        return f"download failed ({exc}) - using local data only"
    if dl is None or len(dl) == 0:
        return "download returned no rows - using local data only"
    frames = []
    for t in tickers:
        if t not in dl.columns.get_level_values(0):
            continue
        d = dl[t].dropna(how="all").reset_index()
        d = d.rename(columns={"Date": "Date"})
        if "Adj Close" not in d.columns:
            continue
        frames.append(d[["Date", "Open", "High", "Low", "Close", "Adj Close", "Volume"]].assign(Ticker=t))
    if not frames:
        return "download produced no usable columns - using local data only"
    new = pd.concat(frames, ignore_index=True)
    new = new[new.Date > FROZEN_END]
    if new.empty:
        return "download contained no rows after 2026-10-16 - using local data only"
    new = new[new.Open.notna() & new.Close.notna() & new["Adj Close"].notna()]
    if os.path.exists(EXTRA):
        old = pd.read_csv(EXTRA, parse_dates=["Date"])
        new = pd.concat([old, new], ignore_index=True)
    new = new.drop_duplicates(["Ticker", "Date"], keep="last").sort_values(["Ticker", "Date"])
    new.to_csv(EXTRA, index=False)
    return f"refreshed: {len(new)} stored rows through {new.Date.max().date()}"


def build_panel(engine):
    """Same construction as the frozen engine, with the optional extension merged in."""
    extra = read_extra()
    op, cl, ad = {}, {}, {}
    for t in engine.TICKERS:
        d = read_frozen(t)
        if t in extra:
            e = extra[t]
            d = pd.concat([d, e[~e.index.isin(d.index)]]).sort_index()
        op[t] = d["Open"].astype(float)
        cl[t] = d["Close"].astype(float)
        ad[t] = d["Adj Close"].astype(float)
    master = op["SPY"].dropna().index
    op = pd.DataFrame({t: op[t].reindex(master) for t in engine.TICKERS})
    cl = pd.DataFrame({t: cl[t].reindex(master) for t in engine.TICKERS})
    ad = pd.DataFrame({t: ad[t].reindex(master) for t in engine.TICKERS})
    opadj = op * (ad / cl)
    ret = opadj.pct_change()
    return opadj, ret, master


def ew_buy_and_hold(opadj, master, start, cost_bps):
    """PRIMARY BENCHMARK: equal weight bought once at the first open >= start, never
    rebalanced. Computed directly rather than through the engine, because the engine
    rebalances at every month-end and that is a different object (it is R1).

        nav_t = (1 - cost) * mean_i ( opadj[t,i] / opadj[entry,i] )
    """
    idx = np.where(master >= start)[0]
    if len(idx) == 0:
        return None
    i0 = int(idx[0])
    base = opadj.iloc[i0].to_numpy(float)
    if not np.isfinite(base).all():
        return None
    nav = (opadj.iloc[i0:].to_numpy(float) / base).mean(axis=1) * (1 - cost_bps / 1e4)
    return pd.Series(nav, index=master[i0:])


def main():
    refresh_msg = ""
    if "--refresh" in sys.argv:
        eng0 = load_engine()
        refresh_msg = maybe_refresh(eng0.TICKERS)
        print("[refresh]", refresh_msg, flush=True)

    engine = load_engine()
    opadj, ret, master = build_panel(engine)
    print(f"panel: {opadj.shape[0]} rows, {master[0].date()} -> {master[-1].date()}", flush=True)

    rules = {
        "R0_SPY_BH": lambda e, r, i: {t: (1.0 if t == "SPY" else 0.0) for t in e},
        "R1_EW": lambda e, r, i: engine.rule_ew(e),
        "R2_6040": lambda e, r, i: engine.rule_6040(e),
        "R3_IVOL": lambda e, r, i: engine.rule_ivol(e, r, i),
        "R4_MINVAR": lambda e, r, i: engine.rule_minvar(e, r, i),
    }

    # ---- equivalence check: this loader must reproduce the frozen engine's own ----
    # If the extended panel differs from what 03_run_study.py builds, everything
    # below is not the frozen protocol and must not be written.
    op_f, ret_f, master_f = engine.load_panel()
    common = sorted(set(master_f) & set(master))
    last = min(common[-1], FROZEN_END)
    a = engine.run(op_f, ret_f, master_f, rules, "2019-01-02", str(last.date()), COST_PRIMARY)
    b = engine.run(opadj, ret, master, rules, "2019-01-02", str(last.date()), COST_PRIMARY)
    for k in a:
        fa = float(a[k]["nav"].iloc[-1])
        fb = float(b[k]["nav"].iloc[-1])
        if not np.isclose(fa, fb, rtol=0, atol=TOL):
            raise SystemExit(
                f"LOADER EQUIVALENCE FAILED for {k}: frozen engine {fa:.12f} vs this loader "
                f"{fb:.12f}. Refusing to write a ledger that is not the frozen protocol.")
    print(f"loader equivalence on {common[0].date()} -> {last.date()}: OK "
          f"({len(a)} rules, final NAVs identical to <{TOL:g})", flush=True)

    # ---- inception ----
    after = np.where(master > FROZEN_END)[0]
    if len(after) == 0:
        print("\nNo trading day after 2026-10-16 exists in the data yet.", flush=True)
        print("The prospective test has not started. Nothing written.", flush=True)
        print("Run with --refresh to attempt a price download.", flush=True)
        return
    inception = master[int(after[0])]
    print(f"INCEPTION = {inception.date()}  (first trading day after {FROZEN_END.date()})", flush=True)

    res = engine.run(opadj, ret, master, rules, str(inception.date()), str(master[-1].date()), COST_PRIMARY)
    if not res:
        print("engine returned no path for the prospective window (insufficient history).", flush=True)
        return
    bh = ew_buy_and_hold(opadj, master, inception, COST_PRIMARY)
    if bh is None:
        print("R1b benchmark could not be built (incomplete opening prices).", flush=True)
        return

    dates = sorted(set(master[int(after[0]):].tolist()) & set(bh.index.tolist()))
    new = pd.DataFrame({"date": [d.date().isoformat() for d in dates]})
    for k in RULES:
        if k == "R1b_EW_BH":
            new[k] = bh.reindex(dates).to_numpy(float)
        else:
            new[k] = res[k]["nav"].reindex(dates).to_numpy(float)

    # ---- append-only: verify everything already written, then add new rows ----
    if os.path.exists(LEDGER):
        old = pd.read_csv(LEDGER)
        overlap = old[old.date.isin(new.date)]
        if len(overlap):
            merged = new.set_index("date").reindex(overlap.date).reset_index()
            for k in RULES:
                d = np.abs(merged[k].to_numpy(float) - overlap[k].to_numpy(float))
                if np.nanmax(d) > TOL:
                    raise SystemExit(
                        f"LEDGER MISMATCH in {k}: max abs diff {np.nanmax(d):.3e} on "
                        f"already-written rows. Refusing to write. Investigate before continuing.")
            print(f"append-only check: {len(overlap)} existing rows reproduce to < {TOL:g}: OK", flush=True)
        add = new[~new.date.isin(old.date)]
        if len(add):
            pd.concat([old, add], ignore_index=True).to_csv(LEDGER, index=False)
            print(f"appended {len(add)} new rows -> {LEDGER}", flush=True)
        else:
            print("no new rows to append.", flush=True)
    else:
        new.to_csv(LEDGER, index=False)
        print(f"created ledger with {len(new)} rows -> {LEDGER}", flush=True)

    # ---- run stamp ----
    stamp = dict(utc=datetime.now(timezone.utc).isoformat(), inception=str(inception.date()),
                 last_date=new.date.iloc[-1], rows=len(new), refresh=refresh_msg,
                 sha256_ledger=hashlib.sha256(open(LEDGER, "rb").read()).hexdigest(),
                 sha256_prices_ext=(hashlib.sha256(open(EXTRA, "rb").read()).hexdigest()
                                    if os.path.exists(EXTRA) else None))
    with open(STAMPS, "a", encoding="utf-8") as f:
        f.write(json.dumps(stamp) + "\n")
    print(f"[stamp] ledger sha256 {stamp['sha256_ledger'][:16]}...", flush=True)

    # ---- standing vs the primary benchmark ----
    print("\n" + "=" * 96)
    print("PROSPECTIVE STANDING  (protocol v3.0; no claim permitted before 24 months)")
    print("=" * 96)
    print(f"{'rule':11s} {'cumulative %':>13s} {'vs R1b (pp)':>12s} {'maxDD %':>9s}  note")
    basev = new["R1b_EW_BH"].iloc[-1] / new["R1b_EW_BH"].iloc[0] - 1
    for k in RULES:
        r = new[k].iloc[-1] / new[k].iloc[0] - 1
        dd = (new[k] / new[k].cummax() - 1).min() * 100
        note = "candidate" if k == "R2_6040" else ("BENCHMARK" if k == "R1b_EW_BH" else "control")
        print(f"{k:11s} {100*r:12.2f} {100*(r-basev):11.2f} {dd:9.2f}  {note}")
    n_months = len(pd.Series(pd.to_datetime(new.date)).dt.to_period("M").unique())
    print(f"\nprospective observations: {len(new)} trading days, ~{n_months} months")
    print(f"permitted decision at 24 months; currently {n_months}/24.")
    print("A single-digit-month record is a progress report, NOT evidence.")


if __name__ == "__main__":
    main()
