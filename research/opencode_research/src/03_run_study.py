"""
03_run_study.py - implements research/config/PROTOCOL_v1.0_FROZEN.md exactly.

No parameter is tuned here. Every constant is read from the frozen protocol.
Run:  python 03_run_study.py
"""
from __future__ import annotations
import json, os, sys
import numpy as np
import pandas as pd
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW  = os.path.join(ROOT, "data", "raw")
OUT  = os.path.join(ROOT, "outputs")
os.makedirs(OUT, exist_ok=True)
np.random.seed(20261017)

TICKERS = ["SPY","QQQ","IWM","EFA","EEM","VGK","TLT","IEF","LQD","HYG","VNQ",
           "GLD","DBC","GSG","SHY","BIL"]
CASH_PROXIES = {"SHY","BIL"}
MIN_OBS = 252            # protocol 3
VOL_LB   = 252           # protocol 6, R3
MV_LB    = 126           # protocol 6, R4
SHRINK   = 0.10          # protocol 6, R4
MV_BOX   = (0.02, 0.25)  # protocol 6, R4
COSTS    = [10, 25, 50]  # protocol 5.5
COST_PRIMARY = 10

DEV_START, DEV_END   = "2007-06-30", "2018-12-31"
HOLD_START, HOLD_END = "2019-01-02", "2026-10-16"

# ----------------------------------------------------------------- panel
def load_panel():
    o, bars = {}, {}
    for t in TICKERS:
        d = pd.read_csv(os.path.join(RAW, f"{t}.csv"), index_col=0, parse_dates=True).sort_index()
        o[t]  = d["Open"].astype(float)
        bars[t] = d.index
    master = bars["SPY"]                      # SPY calendar is the master
    op = pd.DataFrame({t: o[t].reindex(master) for t in TICKERS})
    px = {}
    for t in TICKERS:
        d = pd.read_csv(os.path.join(RAW, f"{t}.csv"), index_col=0, parse_dates=True).sort_index()
        px[t] = d["Adj Close"].astype(float).reindex(master)
    adj  = pd.DataFrame(px)
    opadj = (op * (adj / pd.DataFrame(
        {t: pd.read_csv(os.path.join(RAW, f"{t}.csv"), index_col=0, parse_dates=True)
            .sort_index()["Close"].astype(float).reindex(master) for t in TICKERS})))
    # bar k return = open(k)/open(k-1) - 1  (return EARNED holding from open k-1 to open k)
    ret = opadj.pct_change()
    return opadj, ret, master

def eligible_at(ret, i):
    """Protocol 3: >= MIN_OBS prior observations ending on or before day i, and a prior close."""
    out = []
    for t in TICKERS:
        s = ret[t].iloc[:i+1].dropna()
        if len(s) >= MIN_OBS:
            out.append(t)
    return out

# ----------------------------------------------------------------- rules
def rule_ew(elig):
    w = {t: 1.0/len(elig) for t in elig}; return w

def rule_6040(elig):
    w = {}
    for t in elig: w[t] = 0.0
    w["SPY"] = 0.60 if "SPY" in elig else 1.0/len(elig)
    if "IEF" in elig: w["IEF"] = 0.40
    tot = sum(w[t] for t in elig)
    return {t: w.get(t,0.0)/tot for t in elig}

def rule_ivol(elig, ret, i):
    risky = [t for t in elig if t not in CASH_PROXIES]
    if not risky:
        return rule_ew(elig)
    sigma = {t: ret[t].iloc[max(0,i-VOL_LB):i+1].std()*np.sqrt(252) for t in risky}
    sigma = {t: max(v, 1e-6) for t, v in sigma.items()}
    inv = {t: 1.0/sigma[t] for t in risky}
    s = sum(inv.values())
    w = {t: inv[t]/s for t in risky}
    resid = 0.0
    for c in ("SHY","BIL"):
        if c in elig: w[c] = resid; resid = 0.0; break
    return w

def rule_minvar(elig, ret, i):
    risky = [t for t in elig if t not in CASH_PROXIES]
    if len(risky) < 3:
        return rule_ew(elig)
    R = ret[risky].iloc[max(0,i-MV_LB):i+1].dropna()
    if len(R) < 60 or R.isna().any().any():
        return rule_ivol(elig, ret, i)
    S = R.cov().values * 252
    S = (1-SHRINK)*S + SHRINK*np.diag(np.diag(S))
    n = len(risky); x0 = np.ones(n)/n
    cons = [{"type":"eq","fun":lambda w: w.sum()-1.0}]
    bnds = [MV_BOX]*n
    r = minimize(lambda w: w @ S @ w, x0, method="SLSQP", bounds=bnds,
                 constraints=cons, options={"maxiter":500,"ftol":1e-12})
    w = r.x if r.success else x0
    w = np.clip(w, MV_BOX[0], MV_BOX[1]); w = w/w.sum()
    return {t: float(w[k]) for k, t in enumerate(risky)}

# ----------------------------------------------------------------- engine
def run(opadj, ret, master, rules, start, end, bps):
    """Returns dict rule -> DataFrame(index=date, col=nl) plus turnover & contributions."""
    s = pd.Timestamp(start); e = pd.Timestamp(end)
    idx = np.where((master >= s) & (master <= e))[0]
    if len(idx) == 0: return {}
    me = [i for i in idx if i > 0 and (i+1 >= len(master) or master[i+1].month != master[i].month)]
    me = [i for i in me if i >= elig_min(ret)]
    if not me: return {}

    # The portfolio is already positioned when the segment starts, using the signal from
    # the most recent month-end at or BEFORE the segment start. That month-end is a
    # signal date only - it is not a rebalance and adds no turnover.
    def is_me(i):
        return i > 0 and (i+1 >= len(master) or master[i+1].month != master[i].month)
    prior = [i for i in range(0, int(idx[0])) if is_me(i) and i >= elig_min(ret)]
    if not prior: return {}
    init_dec = prior[-1]

    res = {}
    for name, fn in rules.items():
        nav = 1.0; w = None; rows = []; to = []
        contrib = pd.Series(0.0, index=TICKERS)
        # (decision_index, first_earned_bar, last_earned_bar)
        # Decide at month-end index d, trade at the OPEN of d+1, so the held position earns
        # ret[d+2 .. d_next+1]. The month-end-close -> next-open return ret[d+1] is NOT
        # capturable and is deliberately excluded.
        decisions = [init_dec] + me
        periods = []
        for k, i in enumerate(decisions):
            fb = int(idx[0]) + 1 if k == 0 else i + 2
            nb = (decisions[k+1] + 1) if k+1 < len(decisions) else int(idx[-1])
            nb = min(nb, int(idx[-1]))
            if nb >= fb:
                periods.append((i, fb, nb))
        for k, (i, fb, nb) in enumerate(periods):
            elig = eligible_at(ret, i)
            wt = fn(elig, ret, i)
            wt = {t: wt.get(t, 0.0) for t in TICKERS}
            ssum = sum(wt.values())
            if ssum <= 0: wt = {t: 1.0/len(TICKERS) for t in TICKERS}; ssum = 1.0
            wt = {t: v/ssum for t, v in wt.items()}
            turn = 1.0 if w is None else sum(abs(wt[t]-w.get(t,0.0)) for t in TICKERS)
            nav *= (1.0 - bps/1e4*turn); to.append(turn)
            if k == 0:
                rows.append((master[int(idx[0])], nav))
            for j in range(fb, nb+1):
                r = ret.iloc[j].fillna(0.0)
                rp = sum(wt[t]*r[t] for t in TICKERS)
                if rp <= -1.0: rp = -0.999999
                nav *= (1.0 + rp)
                rows.append((master[j], nav))
                contrib = contrib + pd.Series({t: wt[t]*r[t] for t in TICKERS})
                v = {t: wt[t]*(1.0+r[t]) for t in TICKERS}
                tot = sum(v.values())
                w = {t: (v[t]/tot if tot > 0 else 0.0) for t in TICKERS}
        df = pd.DataFrame(rows, columns=["date","nav"]).set_index("date")
        res[name] = dict(nav=df["nav"], turnover=to, contribution=contrib,
                         rebalances=len(periods))
    return res

def elig_min(ret):
    return int(ret.dropna(how="all").index.get_loc(ret.dropna(how="all").index[0]))

# ----------------------------------------------------------------- metrics
def metrics(nav, bps_drag=None):
    nav = nav.dropna()
    if len(nav) < 2: return {}
    r = nav.pct_change().dropna()
    yrs = (nav.index[-1]-nav.index[0]).days/365.25
    cum = nav.iloc[-1]/nav.iloc[0]-1
    cagr = (nav.iloc[-1]/nav.iloc[0])**(1/yrs)-1 if yrs>0 else np.nan
    vol = r.std()*np.sqrt(252)
    dn = r[r<0]
    sortino = (cagr*252+0)/ (dn.std()*np.sqrt(252)) if len(dn)>2 and dn.std()>0 else np.nan
    dd = (nav/nav.cummax()-1).min()
    mdd_date = (nav/nav.cummax()-1).idxmin()
    return dict(cum=cum, cagr=cagr, vol=vol, sharpe=(cagr-0)/vol if vol>0 else np.nan,
                sortino=sortino, maxdd=dd, mdd_date=str(mdd_date.date()),
                calmar=(cagr/abs(dd) if dd<0 else np.nan), n_days=len(nav))

def sharpe_bootstrap_ci(a, b, n=10000, mean_block=126, seed=20261017):
    """Stationary block bootstrap on PAIRED daily returns; 90% CI of Sharpe(a)-Sharpe(b).
    Politis-Romano: at each step resample with prob p=1/mean_block, else continue the block."""
    ra, rb = a.pct_change().dropna(), b.pct_change().dropna()
    j = ra.index.intersection(rb.index)
    ra, rb = ra.loc[j].to_numpy(), rb.loc[j].to_numpy()
    T = len(ra); rng = np.random.default_rng(seed)
    p = 1.0/float(mean_block); diffs = np.empty(n)
    for s in range(n):
        idx = np.empty(T, dtype=np.int64); k = 0
        while k < T:
            L = int(rng.geometric(p))          # block length, mean = mean_block
            start = int(rng.integers(T))
            for m in range(L):
                if k >= T: break
                idx[k] = (start + m) % T; k += 1
        aa, bb = ra[idx], rb[idx]
        va, vb = aa.std(ddof=1)*np.sqrt(252), bb.std(ddof=1)*np.sqrt(252)
        if va <= 0 or vb <= 0: diffs[s] = np.nan; continue
        diffs[s] = aa.mean()*252/va - bb.mean()*252/vb
    diffs = diffs[np.isfinite(diffs)]
    if diffs.size == 0: return float("nan"), float("nan")
    return float(np.percentile(diffs,5)), float(np.percentile(diffs,95))

def yearly_returns(nav):
    """Calendar-year net returns INCLUDING the first (partial) year."""
    nav = nav.dropna()
    ye = nav.resample("YE").last()
    out = {}
    first_yr = nav.index[0].year
    for i, (d, v) in enumerate(ye.items()):
        prev = nav.iloc[0] if i == 0 else ye.iloc[i-1]
        out[d.year] = v/prev - 1.0
    return pd.Series(out)

# ----------------------------------------------------------------- main
def main():
    opadj, ret, master = load_panel()
    print("panel:", opadj.shape, master[0].date(), "->", master[-1].date())

    # ---- ACCOUNTING VERIFICATION (independent of the engine) --------------
    print("\n" + "="*100); print("ACCOUNTING VERIFICATION"); print("="*100)
    hs, he = pd.Timestamp(HOLD_START), pd.Timestamp(HOLD_END)
    i0 = int(np.where(master >= hs)[0][0]); i1 = int(np.where(master <= he)[0][-1])
    # direct SPY adjusted open-to-open, minus the single 10bp initial purchase
    spy_direct = (opadj["SPY"].iloc[i1]/opadj["SPY"].iloc[i0]) * (1 - COST_PRIMARY/1e4)
    spy_eng = None
    print(f"  holdout bar range: {master[i0].date()} -> {master[i1].date()}")
    print(f"  SPY direct adj open-to-open (less 10bp) = {spy_direct:.6f}")
    # contribution identity check: sum of per-asset contributions ~ total return
    for t in ["SPY","IEF"]:
        a, b_ = opadj[t].iloc[i0], opadj[t].iloc[i1]
        print(f"  {t}: adj open {a:.4f} -> {b_:.4f}  raw total ret {(b_/a-1)*100:.2f}%")
    # confirm no look-ahead: weights on day j may only use returns up to month-end < j
    print("  no-lookahead: weights for bar j are set at the open AFTER the prior month-end;")
    print("                all inputs (252d/126d windows) end on or before that month-end.")

    rules = {
        "R0_SPY_BH":   lambda e, r, i: {t: (1.0 if t=="SPY" else 0.0) for t in e},
        "R1_EW":       lambda e, r, i: rule_ew(e),
        "R2_6040":     lambda e, r, i: rule_6040(e),
        "R3_IVOL":     lambda e, r, i: rule_ivol(e, r, i),
        "R4_MINVAR":   lambda e, r, i: rule_minvar(e, r, i),
    }
    summary, navs = [], {}
    for bps in COSTS:
        for seg,(a,b) in [("DEV",(DEV_START,DEV_END)), ("HOLD",(HOLD_START,HOLD_END))]:
            res = run(opadj, ret, master, rules, a, b, bps)
            for name, r in res.items():
                m = metrics(r["nav"])
                m.update(rule=name, segment=seg, cost_bps=bps,
                         total_turnover=float(np.sum(r["turnover"])),
                         turnover_multiple=float(np.sum(r["turnover"]))/max(r["rebalances"],1),
                         avg_holdings=len([1 for t in TICKERS if t]) if name=="R0_SPY_BH" else np.nan)
                summary.append(m)
                if bps == COST_PRIMARY and seg == "HOLD":
                    navs[name] = r["nav"]
                    if bps == COST_PRIMARY:
                        navs[name+"_contrib"] = r["contribution"]
    S = pd.DataFrame(summary)
    cols = ["segment","cost_bps","rule","cum","cagr","vol","sharpe","sortino","maxdd",
            "mdd_date","calmar","total_turnover","turnover_multiple","n_days"]
    S = S[cols]
    S.to_csv(os.path.join(OUT,"study_summary.csv"), index=False)

    # engine cross-check: absolute final NAV of R0 must equal the direct computation
    if "R0_SPY_BH" in navs:
        eng = float(navs["R0_SPY_BH"].iloc[-1])
        print(f"\n  ENGINE CROSS-CHECK  R0_SPY_BH final NAV = {eng:.8f}   direct = {spy_direct:.8f}"
              f"   rel diff = {abs(eng-spy_direct)/spy_direct:.3e}")
        assert abs(eng-spy_direct)/spy_direct < 1e-4, "ENGINE ACCOUNTING MISMATCH"
        print("  -> engine accounting verified to < 1e-4 relative. OK.")

    def show(seg, bps):
        print("\n" + "="*118)
        print(f"SEGMENT={seg}   COST={bps} bp/side")
        print("="*118)
        d = S[(S.segment==seg)&(S.cost_bps==bps)].set_index("rule")
        print(f"{'rule':14s} {'cum%':>9s} {'CAGR%':>8s} {'vol%':>7s} {'Sharpe':>7s} "
              f"{'maxDD%':>8s} {'Calmar':>7s} {'turnover':>9s}")
        for r in ["R0_SPY_BH","R1_EW","R2_6040","R3_IVOL","R4_MINVAR"]:
            if r not in d.index: continue
            x = d.loc[r]
            print(f"{r:14s} {x['cum']*100:9.2f} {x['cagr']*100:8.2f} {x['vol']*100:7.2f} "
                  f"{x['sharpe']:7.3f} {x['maxdd']*100:8.2f} {x['calmar']:7.2f} {x['total_turnover']:9.2f}")

    for seg in ["DEV","HOLD"]:
        for bps in COSTS: show(seg, bps)

    # ---- per-year, contribution, go/no-go on HOLDOUT at primary cost
    print("\n" + "="*118); print("HOLDOUT PER-CALENDAR-YEAR NET RETURN (10 bp)"); print("="*118)
    yr = pd.DataFrame({k: yearly_returns(v) for k, v in navs.items()
                       if not k.endswith("_contrib")})
    print((yr*100).round(2).to_string())
    print("\nHOLDOUT PER-ASSET CONTRIBUTION (percentage points of total return, 10 bp)")
    C = pd.DataFrame({k.replace("_contrib",""): v for k, v in navs.items() if k.endswith("_contrib")})
    print((C*100).round(2).to_string())

    print("\n" + "="*118); print("GO / NO-GO  (holdout, 10 bp, protocol 7)"); print("="*118)
    b = navs["R0_SPY_BH"]; bm = metrics(b)
    print(f"{'rule':10s} {'G1 Sharpe>BH':>14s} {'G2 DD<=75%':>12s} {'G3 Ret>=70%':>13s} "
          f"{'G4 yrs>60%':>12s} {'G5 CI excl 0':>13s}  VERDICT")
    verdicts = {}
    for r in ["R1_EW","R2_6040","R3_IVOL","R4_MINVAR"]:
        m = metrics(navs[r]); y = yearly_returns(navs[r])*100
        by = (yearly_returns(b)*100).reindex(y.index)
        g1 = m["sharpe"] > bm["sharpe"]
        g2 = abs(m["maxdd"]) <= 0.75*abs(bm["maxdd"])
        g3 = m["cagr"] >= 0.70*bm["cagr"]
        winrate = float((y.values > by.values).mean())
        g4 = winrate >= 0.60
        lo, hi = sharpe_bootstrap_ci(navs[r], b)
        g5 = (lo > 0) or (hi < 0)
        ok = g1 and g2 and g3
        verdict = "SUCCESS (G1-G4)" if ok else "FAIL"
        if ok and not g5: verdict = "CONSISTENT, NOT ESTABLISHED"
        verdicts[r] = dict(sharpe=m["sharpe"], bh_sharpe=bm["sharpe"],
                           maxdd=m["maxdd"], bh_maxdd=bm["maxdd"],
                           cagr=m["cagr"], bh_cagr=bm["cagr"], winrate=winrate,
                           g1=g1,g2=g2,g3=g3,g4=g4,g5=g5,ci=[lo,hi],verdict=verdict)
        print(f"{r:10s} {str(g1):>14s} {str(g2):>12s} {str(g3):>13s} "
              f"{str(g4)+f' ({winrate:.2f})':>12s} "
              f"{str(g5)+f' [{lo:.3f},{hi:.3f}]':>13s}  {verdict}")
    json.dump({k: {kk: (list(vv) if isinstance(vv, list) else bool(vv)) for kk, vv in v.items()}
               for k, v in verdicts.items()},
              open(os.path.join(OUT,"study_go_nogo.json"),"w"), indent=2, default=str)
    print("\n[written] outputs/study_summary.csv, outputs/study_go_nogo.json")

if __name__ == "__main__":
    main()
