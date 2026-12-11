"""One predeclared test of a cross-sectional momentum rule on the last untouched window.

Protocol: config/PROTOCOL_v3.0_MOMENTUM_2003_FROZEN.md (frozen before execution).
Window: 2004-02-02 -> 2007-06-29. Single shot. No variants.

The rule is 12-1 momentum with an absolute trend filter, top 4, equal weight, cash fallback.
The benchmark is matched equal-weight buy-and-hold on the SAME 8 assets, weights drifting.
Both use a fixed universe, so neither can exploit assets that listed later.

Run:  python -W ignore src/14_momentum_2003.py
"""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
OUT = RESEARCH / "outputs"

START, END = "2004-02-02", "2007-06-29"

# The fixed universe: the 8 ETFs trading on 2003-01-02. Both rule and benchmark use these only.
FIXED = ["SPY", "QQQ", "IWM", "EFA", "TLT", "IEF", "LQD", "SHY"]
RISKY = ["SPY", "QQQ", "IWM", "EFA", "TLT", "IEF", "LQD"]
CASH = "SHY"

LOOKBACK, SKIP, TOP_N = 252, 21, 4


def load_engine():
    spec = importlib.util.spec_from_file_location("etf_study", HERE / "03_run_study.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _cum(s: pd.Series):
    """Compounded return of a slice, or None if the slice is incomplete."""
    if len(s) == 0 or s.isna().any():
        return None
    return float((1.0 + s).prod() - 1.0)


def make_rule():
    def rule_mom(elig, ret, i):
        # Only the fixed universe may be held, whatever else has listed by now.
        pool = [t for t in elig if t in RISKY]
        if i < LOOKBACK + SKIP or not pool:
            return {CASH: 1.0} if CASH in elig else {}

        sig, trend = {}, {}
        for t in pool:
            s = ret[t]
            sig[t] = _cum(s.iloc[i - LOOKBACK:i - SKIP + 1])
            trend[t] = _cum(s.iloc[i - LOOKBACK:i + 1])

        keep = {t: sig[t] for t in pool
                if sig[t] is not None and trend[t] is not None and trend[t] > 0.0}
        if not keep:
            return {CASH: 1.0} if CASH in elig else {}

        top = sorted(keep, key=keep.get, reverse=True)[:TOP_N]
        return {t: 1.0 / len(top) for t in top}

    return rule_mom


def bh_nav(opadj: pd.DataFrame, start: str, end: str, bps: float) -> pd.Series:
    """Matched equal-weight BUY-AND-HOLD: equal dollars at inception, weights drift, no rebalancing."""
    idx = opadj.index[(opadj.index >= start) & (opadj.index <= end)]
    px = opadj.loc[idx, FIXED]
    if px.isna().any().any():
        raise ValueError("benchmark universe has missing prices inside the window")
    nav = px.div(px.iloc[0]).mean(axis=1)
    return nav * (1.0 - bps / 1e4)      # one entry trade, turnover 1.0


def block_bootstrap_mean_diff(ra: pd.Series, rb: pd.Series, n=20000, mean_block=126,
                              seed=20261019):
    """Stationary block bootstrap (Politis-Romano) 90% CI for mean(ra - rb)."""
    j = ra.index.intersection(rb.index)
    d = (ra.loc[j] - rb.loc[j]).to_numpy(float)
    d = d[np.isfinite(d)]
    N = len(d)
    rng = np.random.default_rng(seed)
    p = 1.0 / mean_block
    out = np.empty(n)
    for b in range(n):
        pick_start = rng.random(N) < p
        idx = np.empty(N, dtype=int)
        idx[0] = rng.integers(N)
        for k in range(1, N):
            idx[k] = rng.integers(N) if pick_start[k] else (idx[k - 1] + 1) % N
        out[b] = d[idx].mean()
    return float(np.percentile(out, 5)), float(np.percentile(out, 95))


def yearly(nav: pd.Series) -> pd.Series:
    g = nav.groupby(nav.index.year)
    return g.apply(lambda s: 100.0 * (s.iloc[-1] / s.iloc[0] - 1.0) if len(s) > 1 else np.nan)


def main() -> int:
    E = load_engine()
    opadj, ret, master = E.load_panel()
    rule = make_rule()

    lines: list[str] = []

    def say(s=""):
        print(s)
        lines.append(s)

    say("=" * 92)
    say("PREDECLARED SINGLE TEST — 12-1 momentum, top 4, trend filter")
    say(f"window {START} -> {END}   costs 10 bp/side primary")
    say("protocol: config/PROTOCOL_v3.0_MOMENTUM_2003_FROZEN.md (frozen before execution)")
    say("=" * 92)

    idx = opadj.index[(opadj.index >= START) & (opadj.index <= END)]
    say(f"sessions: {len(idx)}   ({len(idx) / 252:.2f} years)")

    rows = []
    navs = {}
    for bps in (10, 25, 50):
        res = E.run(opadj, ret, master, {"MOM": rule}, START, END, bps)
        if not res:
            say("!! engine returned no result")
            return 1
        nav = res["MOM"]["nav"]
        navs[bps] = nav
        m = E.metrics(nav)
        rows.append(dict(name="MOM_top4_trend", bps=bps, cum=m["cum"], cagr=m["cagr"],
                         vol=m["vol"], sharpe=m["sharpe"], maxdd=m["maxdd"],
                         turnover=float(np.mean(res["MOM"]["turnover"])),
                         rebalances=res["MOM"]["rebalances"]))

    bh = bh_nav(opadj, START, END, 10)
    navs["BH"] = bh
    m = E.metrics(bh)
    rows.append(dict(name="matched_BH_EW8", bps=10, cum=m["cum"], cagr=m["cagr"], vol=m["vol"],
                     sharpe=m["sharpe"], maxdd=m["maxdd"], turnover=0.0,
                     rebalances=1))

    def rule_ew_fixed(elig, ret, i):
        pool = [t for t in elig if t in FIXED]
        return {t: 1.0 / len(pool) for t in pool}

    ew = E.run(opadj, ret, master, {"EW": rule_ew_fixed}, START, END, 10)["EW"]["nav"]
    navs["EW"] = ew
    m = E.metrics(ew)
    rows.append(dict(name="EW8_monthly_rebal", bps=10, cum=m["cum"], cagr=m["cagr"],
                     vol=m["vol"], sharpe=m["sharpe"], maxdd=m["maxdd"],
                     turnover=1.0, rebalances=np.nan))

    t = pd.DataFrame(rows)
    say("")
    say(f"{'strategy':<22}{'bp':>4}{'cum':>10}{'CAGR':>9}{'vol':>8}{'Sharpe':>8}"
        f"{'maxDD':>9}{'turnover':>10}")
    for _, r in t.iterrows():
        say(f"{r['name']:<22}{int(r.bps):>4}{100 * r.cum:>9.2f}%{100 * r.cagr:>8.2f}%"
            f"{100 * r.vol:>7.2f}%{r.sharpe:>8.3f}{100 * r.maxdd:>8.2f}%{r.turnover:>10.2f}")

    say("")
    say("--- per calendar year, net % ---")
    y = pd.DataFrame({k: yearly(v) for k, v in navs.items()})
    say(y.round(2).to_string())

    say("")
    say("--- cost sensitivity (strategy only) ---")
    say(f"  cum: 10bp {100 * t.loc[0, 'cum']:.2f}%  |  25bp {100 * t.loc[1, 'cum']:.2f}%"
        f"  |  50bp {100 * t.loc[2, 'cum']:.2f}%")

    ra = navs[10].pct_change().dropna()
    rb = bh.pct_change().dropna()
    j = ra.index.intersection(rb.index)
    mean_bp = 1e4 * float((ra.loc[j] - rb.loc[j]).mean())
    lo, hi = block_bootstrap_mean_diff(ra, rb)
    say("")
    say("--- uncertainty: paired daily mean difference, stationary block bootstrap ---")
    say(f"  mean daily diff {mean_bp:+.2f} bp/day")
    say(f"  90% CI [{1e4 * lo:+.2f}, {1e4 * hi:+.2f}] bp/day  (20,000 draws, block 126)")

    strat_cum = float(t.loc[0, "cum"])
    bh_cum = float(t.loc[3, "cum"])
    gap = 100 * (strat_cum - bh_cum)
    say("")
    say("=" * 92)
    say(f"MATCHED BENCHMARK: {100 * bh_cum:+.2f}%   STRATEGY: {100 * strat_cum:+.2f}%"
        f"   GAP: {gap:+.2f} pp")
    say("VERDICT: " + ("BEATS matched buy-and-hold on net cumulative return"
                       if strat_cum > bh_cum else "FAILS to beat matched buy-and-hold"))
    say("=" * 92)

    (OUT / "momentum_2003_results.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    t.to_csv(OUT / "momentum_2003_summary.csv", index=False)
    y.to_csv(OUT / "momentum_2003_yearly.csv")
    print("\n[written] outputs/momentum_2003_results.txt, momentum_2003_summary.csv, "
          "momentum_2003_yearly.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
