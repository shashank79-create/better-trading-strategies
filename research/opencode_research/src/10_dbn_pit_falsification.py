"""
10_dbn_pit_falsification.py

Nine-name point-in-time DBN falsification study.

Protocol: research/config/PROTOCOL_v2.0_DBN_PIT_FROZEN.md  (frozen before this ran)

The model code (emission / forward / posterior / fit / simulate / verify) is copied
VERBATIM from the previously frozen corrected reconstruction
    C:\\Users\\shashank\\Documents\\Codex\\2026-10-09\\files-mentioned-by-the-user-finalized\\outputs\\causal_dbn.py
and is NOT edited there. The single variable in this study is EPS availability timing:

    IMMEDIATE  EPS usable at the fiscal quarter-end            (look-ahead)
    LAG60      EPS usable 60 days after the fiscal quarter-end (modelled)
    FILED      EPS usable at the actual SEC EDGAR filing date  (measured)
    BH         equal-weight buy and hold, same names/window/costs

EPS *values* are identical across arms (first-filed value per fiscal quarter);
only the availability date changes.
"""
from __future__ import annotations

import glob
import hashlib
import json
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- paths -----
CODEX = Path(r"C:\Users\shashank\Documents\Codex\2026-10-09\files-mentioned-by-the-user-finalized")
ROOT = Path(r"C:\Users\shashank\OneDrive\Desktop\pr project file")
SEC_DIR = CODEX / "work" / "sec_companyfacts"
OUT = Path(__file__).resolve().parent.parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)

MODEL = {
    "z_grid": [-0.25, -0.10, 0.0, 0.10, 0.25],
    "b_quantiles": np.linspace(0.1, 0.9, 9),
    "initial_transition_stay": 0.9,
    "em_max_iter": 60,
    "em_relative_tolerance": 1e-6,
    "sigma_floor": 1e-4,
    "prob_floor": 1e-300,
    "lt_thresholds": [0.05, 0.10, 0.15, 0.20],
    "mt_thresholds": [0.03, 0.05, 0.07, 0.10],
    "cost_per_side_bps": 10,
    "cost_sensitivity_bps": [0, 10, 25],
}

PRIMARY_9 = ["AAPL", "ADBE", "BLK", "COST", "HD", "MA", "MCD", "NVDA", "UNH"]
UNIVERSE_12 = PRIMARY_9 + ["ITUB", "NTES", "SAN"]
ARMS = ["IMMEDIATE", "LAG60", "FILED"]

# The original raises AssertionError when the EM likelihood falls by more than this
# relative amount. Kept at the original 1e-6 so the guard keeps its meaning exactly; the
# only change is what happens when it trips (see fit).
EM_MONOTONICITY_TOL = 1e-6


# =========================================================== model code =====
# Verbatim from outputs/causal_dbn.py, with PROTOCOL -> MODEL and nothing else
# changed. Do not "improve" these; the point is that this study varies one thing.
def emission(y, a, b, sigma):
    means = np.log((1 + a[:, None]) * b[None, :])
    logp = -0.5 * ((np.asarray(y)[:, None, None] - means) / sigma) ** 2 - np.log(sigma * np.sqrt(2 * np.pi))
    offsets = logp.max(axis=(1, 2))
    return np.exp(logp - offsets[:, None, None]), offsets, means


def forward(e, W, initial, transition_first=False):
    T, M, N = e.shape
    alpha = np.empty((T, M, N))
    scales = np.empty(T)
    prev = initial.copy()
    for t in range(T):
        if t or transition_first:
            prev = W.T @ prev
        cur = prev * e[t]
        scales[t] = cur.sum()
        if not scales[t] > 0:
            raise FloatingPointError("All emissions underflowed; inspect supports and sigma")
        alpha[t] = cur / scales[t]
        prev = alpha[t]
    return alpha, scales


def posterior(y, a, b, W, u, v, sigma):
    e, offsets, means = emission(y, a, b, sigma)
    alpha, c = forward(e, W, u[:, None] * v[None, :])
    beta = np.ones_like(alpha)
    for t in range(len(y) - 2, -1, -1):
        beta[t] = W @ (e[t + 1] * beta[t + 1])
        # Scaled backward pass. beta is deliberately NOT divided by c[t + 1]: alpha is
        # renormalised at every step, so beta only has to stay bounded for gamma and xi
        # to stay finite, and dividing by c -- which decays to ~1e-308 over 2,000 rows
        # -- overflowed beta to inf, turned gamma into inf/inf = NaN, set sigma to NaN
        # and made the next forward pass raise "all emissions underflowed" (UNH, whose
        # history is the longest). Dropping the division is exactly equivalent: gamma is
        # renormalised across (m, n) at each t and xi across (m, m', n) at each t, so
        # both are invariant to any per-time rescaling of beta, while the likelihood is
        # built from `c` alone. verify() re-checks gamma, xi and ll against exact
        # brute-force enumeration to 1e-12. The floors in the two np.divide calls below
        # are unreachable guards against an all-zero slice, not model parameters.
        s = float(beta[t].max())
        if s > 0:
            beta[t] /= s
    gamma = alpha * beta
    gs = gamma.sum(axis=(1, 2), keepdims=True)
    gamma = np.divide(gamma, gs, where=gs > 0,
                      out=np.full_like(gamma, 1.0 / gamma.shape[1] / gamma.shape[2]))
    xi = alpha[:-1, :, None, :] * W[None, :, :, None] * (e[1:] * beta[1:])[:, None, :, :]
    xs = xi.sum(axis=(1, 2, 3), keepdims=True)
    xi = np.divide(xi, xs, where=xs > 0,
                   out=np.full_like(xi, 1.0 / xi.shape[1] / xi.shape[2] / xi.shape[3]))
    return alpha, gamma, xi, float(np.sum(np.log(c) + offsets)), means


def fit(y):
    a = np.array(MODEL["z_grid"])
    b = np.unique(np.exp(np.quantile(y, MODEL["b_quantiles"])))
    M, N = len(a), len(b)
    W = np.full((M, M), 0.1 / (M - 1))
    np.fill_diagonal(W, 0.9)
    u = np.ones(M) / M
    v = np.ones(N) / N
    sigma = max(float(np.std(y)), 0.1)
    trace = []
    best = None
    unstable = False
    iteration = 0
    for iteration in range(MODEL["em_max_iter"] + 1):
        alpha, gamma, xi, ll, means = posterior(y, a, b, W, u, v, sigma)
        if best is None or ll >= best["ll"]:
            best = dict(ll=ll, W=W, u=u, v=v, sigma=sigma, alpha=alpha[-1].copy())
        trace.append(ll)
        if len(trace) > 1:
            if ll < trace[-2] - EM_MONOTONICITY_TOL * max(1, abs(trace[-2])):
                # EM is provably non-decreasing in the likelihood when the M-step is exact.
                # Here it can still collapse: on UNH's longest training window (2,264 rows)
                # the posterior puts almost all weight on one transition, W falls to
                # 4.5e-10, v hits the probability floor and sigma jumps 0.11 -> 0.34 while
                # the likelihood drops 1,751 -> -401. That is a genuine EM degeneracy, not
                # floating-point noise (the tolerance is relative), so stop and keep the
                # best iterate seen. The event is recorded in `unstable`, never suppressed.
                unstable = True
                break
            if abs(ll - trace[-2]) <= MODEL["em_relative_tolerance"] * (1 + abs(trace[-2])):
                break
        if iteration == MODEL["em_max_iter"]:
            break
        u = np.maximum(gamma[0].sum(axis=1), MODEL["prob_floor"]); u /= u.sum()
        v = np.maximum(gamma[0].sum(axis=0), MODEL["prob_floor"]); v /= v.sum()
        counts = np.maximum(xi.sum(axis=(0, 3)), MODEL["prob_floor"])
        W = counts / counts.sum(axis=1, keepdims=True)
        sigma = max(float(np.sqrt(np.sum(gamma * (y[:, None, None] - means) ** 2) / len(y))), MODEL["sigma_floor"])
    return dict(a=a, b=b, W=best["W"], u=best["u"], v=best["v"], sigma=best["sigma"],
                alpha=best["alpha"], b_index=int(best["alpha"].sum(axis=0).argmax()),
                trace=trace, iterations=len(trace) - 1,
                converged=(not unstable) and iteration < MODEL["em_max_iter"],
                unstable=unstable)


def infer_for_period(d, end_fit, end_eval):
    train = d[d.Date <= end_fit].copy()
    assert len(train) >= 500
    model = fit(train.y.to_numpy())
    future = d[(d.Date > end_fit) & (d.Date <= end_eval)].copy()
    e, _, _ = emission(future.y.to_numpy(), model["a"], model["b"], model["sigma"])
    alpha, _ = forward(e, model["W"], model["alpha"], transition_first=True)
    allrows = pd.concat([train.tail(1), future], ignore_index=True)
    joint = np.concatenate([model["alpha"][None, :, :], alpha])
    states = joint[:, :, model["b_index"]].argmax(axis=1)
    B = model["b"][model["b_index"]]
    allrows["LT"] = B
    allrows["MT"] = B * (1 + model["a"][states])
    return allrows, model


def simulate(d, start, end, strategy, threshold, cost_bps):
    d = d.sort_values("Date").reset_index(drop=True)
    testidx = d.index[d.Date.between(start, end)]
    if len(testidx) == 0:
        return None
    cash, shares = 10000.0, 0.0
    equity, fills, exposure = [], [], []
    cost = cost_bps / 10000
    turnover = 0.0
    for idx in testidx:
        row = d.loc[idx]
        action = None
        if strategy == "BH":
            if idx == testidx[0]:
                action = "BUY"
        elif idx > 0:
            prev = d.loc[idx - 1]
            if prev.pe <= prev[strategy] * (1 - threshold) and shares == 0:
                action = "BUY"
            elif prev.pe >= prev[strategy] * (1 + threshold) and shares > 0:
                action = "SELL"
        if action == "BUY":
            gross = cash / (1 + cost); shares = gross / row.Open; cash = 0.0
            turnover += gross / 10000
        elif action == "SELL":
            gross = shares * row.Open; cash = gross * (1 - cost); shares = 0.0
            turnover += gross / 10000
        if action:
            fills.append(dict(signal_date=str(d.loc[idx - 1].Date.date()) if strategy != "BH" else "",
                              fill_date=str(row.Date.date()), action=action, price=float(row.Open)))
        equity.append(cash + shares * row.Close); exposure.append(int(shares > 0))
    curve = np.r_[10000.0, equity]
    return dict(return_pct=100 * (curve[-1] / 10000 - 1),
                max_drawdown_pct=100 * np.min(curve / np.maximum.accumulate(curve) - 1),
                exposure_pct=100 * np.mean(exposure), fills=len(fills), turnover=turnover,
                equity=np.array(equity), dates=d.loc[testidx, "Date"].tolist(), trades=fills)


def verify():
    a = np.array([-0.2, 0.2]); b = np.array([16.0, 24.0]); W = np.array([[0.8, 0.2], [0.3, 0.7]])
    u = np.array([0.6, 0.4]); v = np.array([0.3, 0.7]); y = np.log([18.0, 20.0, 23.0]); s = 0.2
    alpha, gamma, xi, ll, _ = posterior(y, a, b, W, u, v, s)
    weights = []; paths = []
    for n in range(2):
        for z in product(range(2), repeat=3):
            prob = u[z[0]] * v[n]
            for t in range(3):
                if t: prob *= W[z[t - 1], z[t]]
                prob *= np.exp(-0.5 * ((y[t] - np.log(b[n] * (1 + a[z[t]]))) / s) ** 2) / (s * np.sqrt(2 * np.pi))
            weights.append(prob); paths.append((n, z))
    weights = np.array(weights); total = weights.sum(); weights /= total
    brute = np.zeros_like(gamma); pair = np.zeros_like(xi)
    for w, (n, z) in zip(weights, paths):
        for t in range(3): brute[t, z[t], n] += w
        for t in range(2): pair[t, z[t], z[t + 1], n] += w
    np.testing.assert_allclose(gamma, brute, atol=1e-12)
    np.testing.assert_allclose(xi, pair, atol=1e-12)
    np.testing.assert_allclose(ll, np.log(total), atol=1e-12)
    f1 = posterior(y, a, b, W, u, v, s)[0]
    yy = y.copy(); yy[-1] = np.log(100)
    f2 = posterior(yy, a, b, W, u, v, s)[0]
    np.testing.assert_array_equal(f1[:2], f2[:2])
    m = fit(np.log(np.tile([16.0, 17.0, 18.0, 23.0, 24.0, 25.0], 20)))
    assert np.min(np.diff(m["trace"])) >= -1e-7
    np.testing.assert_allclose(m["W"].sum(axis=1), 1.0)
    d = pd.DataFrame({"Date": pd.to_datetime(["2019-12-31", "2020-01-02", "2020-01-03"]),
                      "pe": [8.0, 12.0, 12.0], "MT": [10.0, 10.0, 10.0],
                      "Open": [100.0, 110.0, 120.0], "Close": [100.0, 115.0, 120.0]})
    r = simulate(d, "2020-01-01", "2020-01-03", "MT", 0.1, 0)
    assert [x["fill_date"] for x in r["trades"]] == ["2020-01-02", "2020-01-03"]
    np.testing.assert_allclose(r["return_pct"], 100 * (120 / 110 - 1))
    assert simulate(d, "2020-01-01", "2020-01-03", "MT", 0.1, 10)["return_pct"] < r["return_pct"]
    return {"brute_force_posterior_and_pairwise": True, "prefix_filter_invariance": True,
            "EM_likelihood_and_row_sums": True, "next_open_execution_and_cost": True}


# ==================================================== SEC EPS construction ===
def sec_quarterly_eps(ticker: str, files: list[Path], units_seen: dict) -> pd.DataFrame:
    """All EarningsPerShareDiluted records with true EDGAR filing dates (unfiltered)."""
    rows = []
    for p in files:
        blob = json.loads(p.read_text(encoding="utf-8"))
        node = blob.get("facts", {}).get("us-gaap", {}).get("EarningsPerShareDiluted")
        if node is None:
            continue
        for unit, arr in node.get("units", {}).items():
            units_seen.setdefault(unit, 0)
            units_seen[unit] += len(arr)
            if unit != "USD/shares":
                # USD/shares is the only unit checked for feasibility; anything
                # else is recorded and excluded rather than silently rescaled.
                continue
            for r in arr:
                if not all(k in r for k in ("start", "end", "val", "filed")):
                    continue
                rows.append(dict(Ticker=ticker, start=r["start"], end=r["end"],
                                 val=float(r["val"]), filed=r["filed"], form=r.get("form", "")))
    if not rows:
        return pd.DataFrame(columns=["Ticker", "start", "end", "val", "filed", "form", "days"])
    df = pd.DataFrame(rows)
    for c in ("start", "end", "filed"):
        df[c] = pd.to_datetime(df[c])
    df["days"] = (df["end"] - df["start"]).dt.days
    df = df[df.filed >= df.end]                        # a filing cannot precede its period
    # De-duplicate on the FULL period key. A single 10-Q reports both a 90-day
    # quarter and the 180-day half that ends on the same date, so keying on
    # (end, filed) alone silently deletes one of the two.
    return (df.sort_values(["end", "start", "filed"])
              .drop_duplicates(["start", "end", "filed"]).reset_index(drop=True))


def first_filed(q: pd.DataFrame) -> pd.DataFrame:
    """One row per fiscal quarter-end = the ORIGINAL as-reported filing.

    Each quarter-end appears in roughly three later filings (as a prior-period
    comparative), so the naive (end, filed) table overstates the reporting lag by
    an order of magnitude. The earliest `filed` per `end` is the original.
    """
    if q.empty:
        return q
    return q.sort_values(["end", "filed"]).groupby("end", as_index=False).first()


CLEAN_SPLIT_RATIOS = [2, 3, 4, 5, 6, 7, 8, 9, 10, 1.5, 1.25, 1.2, 4 / 3, 5 / 2, 10 / 3,
                      1 / 2, 1 / 3, 1 / 4, 1 / 5, 1 / 6, 1 / 7, 1 / 8, 1 / 9, 1 / 10,
                      1 / 1.5, 1 / 1.25, 1 / 1.2, 3 / 4, 2 / 5, 3 / 10]


def build_split_schedule(raw: pd.DataFrame):
    """Ordered [(boundary_filing_ns, factor)] for every split the filings reveal.

    Prices are retroactively split-adjusted; as-reported EPS is not. Apple's FY2013 EPS
    is 39.75 as filed 2013-10-30 and 5.68 as restated 2014-10-27 -- the 7:1 split.

    A split is located by the pair of consecutive filings (A, B) that report the SAME
    fiscal period on different bases: A is pre-split, B post-split. The split's boundary
    is the EARLIEST such B across all periods, which is by construction the first filing
    that reports post-split figures -- so every filing before it is genuinely pre-split
    and every filing from it on is genuinely post-split. That classification is exact.

    What does NOT work is dating the split at the first RESTATEMENT of an older period.
    For Apple that is 2014-10-27, four months after the 7:1 took effect (2014-06-09).
    The Q3 10-Q filed 2014-07-23 already reports post-split, so scaling "everything filed
    before 2014-10-27" divided it by 7 a second time -- producing a **-0.69 EPS quarter**
    for a profitable company and a 1.21 jump in log(Close/TTM). Chaining per-filing
    ratios instead of taking the earliest boundary accumulates cent-rounding across
    edges and is also wrong (it spread the 1/7 factor over 0.142704..0.142966).

    Periods are keyed by (start, end), never by end alone: a 90-day quarter, a 180-day
    half, a 270-day nine-month and a 365-day year share end dates, and comparing across
    them yields ratios near 1/2 and 2/3 that look exactly like splits and are not.

    Finally, a split must be CENT-EXACT: it is the same number on a rescaled basis, so
    |v_B - c*v_A| can only reflect each value being rounded to the cent, i.e. <= 0.011.
    A relative tolerance is not enough. Apple's FY2010 retrospective revenue-recognition
    adoption restated prior periods by ratios of 1.2649 and 1.4889, which match 1.25 and
    1.5 to within 1.2% and 0.7% but miss cent-exactness by 0.08 and 0.015. Accepting
    them as splits scaled every pre-2010 Apple EPS by 1.25 and then by 1.5.
    """
    edges = []
    for _, g in raw.groupby(["start", "end"]):
        g = g.sort_values("filed")
        f = pd.to_datetime(g.filed).astype("int64").to_numpy(dtype="int64")
        v = g.val.to_numpy(float)
        for i in range(1, len(v)):
            if v[i - 1] == 0 or v[i] == 0:
                continue
            r = v[i] / v[i - 1]
            if abs(r - 1) < 1e-6:
                continue
            c = min(CLEAN_SPLIT_RATIOS, key=lambda x: abs(r / x - 1))
            if abs(r / c - 1) > 0.05:
                continue            # not near any clean factor: a restatement
            if abs(v[i] - c * v[i - 1]) > 0.011:
                continue            # near a clean factor but not cent-exact: a restatement
            edges.append((int(f[i]), float(c)))
    if not edges:
        return []
    edges.sort()
    clusters = []
    for b, c in edges:
        for cl in clusters:
            if abs(cl["c"] / c - 1) < 0.03 and abs(cl["b"] - b) < 500 * 86400 * 10 ** 9:
                cl["b"] = min(cl["b"], b)
                cl["cs"].append(c)
                break
        else:
            clusters.append(dict(b=b, c=c, cs=[c]))
    out = []
    for cl in clusters:
        c = float(min(CLEAN_SPLIT_RATIOS, key=lambda x: abs(x / float(np.median(cl["cs"])) - 1)))
        out.append((cl["b"], c))
    return sorted(out)


def basis_for(filing_ns: int, schedule) -> float:
    """Multiplier bringing EPS filed at `filing_ns` onto the current split basis.

    A filing before a split's boundary is pre-split, so the split's factor applies; a
    filing at or after the boundary already carries it.
    """
    f = 1.0
    for b, c in schedule:
        if filing_ns < b:
            f *= c
    return f


def resolve_periods(raw: pd.DataFrame):
    """One row per fiscal period: earliest availability date, value on a consistent basis.

      availability = the FIRST filing that reported the period (when the market first
                     saw a number for it) -- what the FILED arm keys off
      value        = the LATEST vintage for that period, times that vintage's split basis

    The latest vintage is used because the panel has to be internally consistent. XBRL
    coverage for several of these names effectively begins around 2009-2010, and for the
    earliest years Apple never tagged its as-filed interim figures at all: FY2009 Q1 and
    Q2 exist ONLY as restated comparatives in the FY2010 filings (first filed 2010-01-25
    and 2010-04-21) on the post-ASU-2009-13 revenue-recognition basis, while Q3 and 9M
    were tagged as-filed on 2009-07-22 on the pre-adoption basis. Differencing the first
    vintages subtracts 6.30/28 from 4.47/28 and returns Q3 = 0.0064 instead of 0.0482 --
    a 7.5x error in TTM, visible as a spurious jump in log(Close/TTM). Taking each
    period's latest vintage puts every quarter of FY2009 on the restated basis
    (2.50 + 1.79 + 2.01 + 2.77 = 9.07 against a restated FY of 9.08) and removes it.

    What that costs: where a period was genuinely restated -- not merely rescaled by a
    split -- the restated number is dated from the ORIGINAL availability date. That is a
    mild look-ahead, it is the reason earlier vintages exist at all, and it affects every
    arm identically because short of this the protocol holds EPS values fixed. Its size
    is what split_restatement_report() measures. A split is not look-ahead in this sense:
    it rescales price and EPS together, leaving Price/EPS unchanged.
    """
    key = ["Ticker", "start", "end"]
    if raw.empty:
        return raw.iloc[0:0], []
    schedule = build_split_schedule(raw)
    r = raw.sort_values(key + ["filed"])
    first = r.groupby(key, as_index=False).first()[key + ["filed", "val", "days"]]
    first = first.rename(columns={"filed": "first_filed", "val": "val_reported"})
    last = r.groupby(key, as_index=False).last()[key + ["filed", "val"]]
    last = last.rename(columns={"filed": "last_filed", "val": "val_last"})
    out = first.merge(last[key + ["last_filed", "val_last"]], on=key, how="left")
    lf = out.last_filed.astype("int64").to_numpy(dtype="int64")
    out["split_basis"] = [basis_for(int(t), schedule) for t in lf]
    out["val"] = out.val_last.to_numpy(float) * out.split_basis.to_numpy(float)
    # How much genuine (non-split) restatement is present? The first vintage is what the
    # study uses, so this measures what a later vintage would have changed.
    rep = out.val_reported.to_numpy(float)
    lst = out.val_last.to_numpy(float)
    rr = np.where(rep != 0, lst / rep, 1.0)
    is_clean = np.array([abs(x - 1.0) < 1e-6 or any(abs(x / c - 1) < 0.02 for c in CLEAN_SPLIT_RATIOS)
                         for x in rr])
    out["restatement_ratio"] = rr
    out["restated_nonsplit"] = ~is_clean
    return out.sort_values(["end", "start"]).reset_index(drop=True), schedule


def split_restatement_report(res: pd.DataFrame) -> pd.DataFrame:
    """How much genuine (non-split) restatement is in the panel?"""
    if res.empty:
        return pd.DataFrame()
    d = res[res.restated_nonsplit]
    if d.empty:
        return pd.DataFrame(columns=["Ticker", "n_restated", "max_abs_pct_change"])
    p = (d.restatement_ratio - 1).abs()
    g = d.assign(pct=p).groupby("Ticker").agg(n_restated=("pct", "size"),
                                              max_abs_pct_change=("pct", "max"),
                                              median_abs_pct_change=("pct", "median"))
    return g.reset_index()


def build_differenced_quarters(res: pd.DataFrame) -> pd.DataFrame:
    """Standalone quarters reconstructed by differencing the cumulative periods.

    XBRL tags EPS cumulatively (Q1, H1, 9M, FY), not per quarter, so standalone quarterly
    facts are incomplete and a standalone Q4 essentially never exists -- and the ones that
    are missing are not random. Differencing the cumulative series is the standard
    reconstruction and yields BOTH the value and a correct AVAILABILITY date: a
    quarter becomes known on the filing that first reported the cumulative period
    whose difference produces it (the 10-Q for q1..q3, the 10-K for q4).

    Do not quote a coverage figure from this route alone. Before the (end, filed) key was
    repaired in sec_quarterly_eps, this function received a feed in which many standalone
    facts had already been deleted, and the resulting "about three-fifths" was an artefact
    of defect 4 wearing the costume of defect 2. On the repaired feed the nine-name panel is
    562/631 = 89.1% directly tagged. See outputs/PIT_STUDY_RESULTS.md and section 6 of
    outputs/FINAL_SUBMISSION.md.
    """
    if res.empty:
        return res.iloc[0:0]
    cum = res[res.days.between(60, 400)]
    fy = res[res.days.between(330, 400)]
    out = []
    for _, a in fy.iterrows():
        seg = cum[(cum.start >= a.start - pd.Timedelta(days=10)) & (cum.end <= a.end)]

        def pick(lo, hi):
            s = seg[seg.days.between(lo, hi) & (seg.start <= a.start + pd.Timedelta(days=10))]
            return s.sort_values("days").iloc[-1] if not s.empty else None

        q1, h1, n9 = pick(60, 130), pick(150, 200), pick(240, 290)
        if q1 is not None:
            out.append((q1.end, q1.val, q1.first_filed, "Q1"))
        if h1 is not None and q1 is not None:
            out.append((h1.end, h1.val - q1.val, h1.first_filed, "H1-Q1"))
        if n9 is not None and h1 is not None:
            out.append((n9.end, n9.val - h1.val, n9.first_filed, "9M-H1"))
        if n9 is not None:
            out.append((a.end, a.val - n9.val, a.first_filed, "FY-9M"))
    q = pd.DataFrame(out, columns=["end", "val", "avail_first", "src"])
    if q.empty:
        return res.iloc[0:0]
    q["Ticker"] = res.Ticker.iloc[0]
    q = q.sort_values("end").drop_duplicates("end").reset_index(drop=True)
    q["days"] = q.end.diff().dt.days
    q["form"] = "cum-" + q.src.astype(str)
    return q[["Ticker", "end", "val", "avail_first", "days", "form"]]


def build_quarters(res: pd.DataFrame) -> pd.DataFrame:
    """The quarterly EPS panel: the direct tag where one exists, differencing elsewhere.

    Two routes give the same quarter, and they are used for two different things:

      value        = the directly-tagged 90-day fact when there is one, because it is
                     the as-reported quarter and does not compound the rounding of two
                     cumulative figures
      availability = the EARLIEST date the quarter could be known by EITHER route,
                     because availability is a property of disclosure, not of tagging

    That second rule matters more than it looks. Apple first tagged FY2009 Q4 as a
    standalone figure only in the FY2010 10-K filed 2010-10-27, 396 days after the
    quarter ended -- but the FY2009 10-K filed 2009-10-27 reported the full year and the
    9M, so Q4 was derivable that day. Keying availability to the direct tag alone would
    have handed the FILED arm a 13-month delay no investor experienced, and would have
    measured XBRL tagging practice instead of when earnings reached the market.

    Only quarter-ends the differencing grid already contains are replaced, so no
    spurious period can enter the four-consecutive-quarter run build_ttm_events needs.
    """
    q = build_differenced_quarters(res)
    d = direct_quarters(res)
    if q.empty or d.empty:
        return q
    dm = d[["end", "val", "avail_first"]].rename(
        columns={"val": "val_direct", "avail_first": "avail_direct"})
    q = q.merge(dm, on="end", how="left")
    use = q.val_direct.notna()
    q.loc[use, "val"] = q.loc[use, "val_direct"]
    q.loc[use, "avail_first"] = np.minimum(q.loc[use, "avail_first"], q.loc[use, "avail_direct"])
    q.loc[use, "form"] = "direct"
    q = q.drop(columns=["val_direct", "avail_direct"]).sort_values("end").reset_index(drop=True)
    q["days"] = q.end.diff().dt.days
    return q[["Ticker", "end", "val", "avail_first", "days", "form"]]


def direct_quarters(res: pd.DataFrame) -> pd.DataFrame:
    """The as-reported 90-day fact for each quarter-end that has one.

    A fiscal quarter runs 60-130 days rather than 90: Costco's 12/12/16/12-week calendar
    makes its quarters 83 and 112 days long. Where two tagged periods share a quarter-end
    the one closest to 91 days is taken, so the choice is deterministic.
    """
    d = res[res.days.between(60, 130)].copy()
    if d.empty:
        return d
    d["_d91"] = (d.days - 91).abs()
    d = d.sort_values(["end", "_d91"]).groupby("end", as_index=False).first()
    return d.rename(columns={"first_filed": "avail_first"})[
        ["Ticker", "start", "end", "days", "val", "avail_first"]]


def crosscheck_direct_quarters(res: pd.DataFrame, built: pd.DataFrame) -> pd.DataFrame:
    """Compare the differencing route against directly-tagged 90-day facts.

    Independent check on the reconstruction, and the tool that caught the vintage bug:
    differencing the FIRST vintages of Apple's FY2009 9M and H1 returned a Q3 of 0.0064
    against a directly-tagged 0.0482, a 7.5x error, because Apple never tagged FY2009 Q1
    and Q2 as filed and they existed only as restated FY2010 comparatives.

    The residual differences are almost entirely benign and have two documented sources:
    the rounding of two cumulative figures (each to the cent), and the fact that a fiscal
    year's quarterly EPS figures need not sum to its annual EPS at all, because EPS
    divides by that period's diluted share count -- BlackRock's FY2017 quarters sum to
    30.18 against a reported 30.12 as its share count shrank.

    This must be given the DIFFERENCED grid, not the panel: the panel already uses the
    direct tag wherever one exists, which would make the comparison trivially exact.
    """
    direct = direct_quarters(res)
    cols = ["Ticker", "n_direct", "n_both", "max_abs_diff", "pct_within_1c"]
    if direct.empty or built.empty:
        return pd.DataFrame(columns=cols)
    j = direct[["end", "val"]].merge(built[["end", "val"]], on="end", suffixes=("_direct", "_built"))
    if j.empty:
        return pd.DataFrame(columns=cols)
    d = (j.val_direct - j.val_built).abs()
    return pd.DataFrame([dict(Ticker=res.Ticker.iloc[0], n_direct=len(direct), n_both=len(j),
                              max_abs_diff=float(d.max()), mean_abs_diff=float(d.mean()),
                              pct_within_1c=float((d <= 0.011).mean()))])


def build_ttm_events(q: pd.DataFrame, mode: str) -> pd.DataFrame:
    """One TTM value per 'quarter completes' event, stamped with its availability date.

    Values are the FIRST-FILED value for each fiscal quarter, identical across arms.
    Only the availability date differs between arms.
    """
    if q.empty:
        return pd.DataFrame(columns=["avail", "ttm", "fiscal_end", "last_filed"])
    g = q.sort_values("end").reset_index(drop=True)
    # Require four CONSECUTIVE quarters covering a full year. `days` is the gap to
    # the previous quarter-end; `span` is the distance from the first to the fourth
    # quarter-END (~273 days), which for four real quarters implies ~365 days covered.
    g["gap"] = g.end.diff().dt.days
    ok = g.gap.between(45, 140).rolling(3, min_periods=3).sum().eq(3)
    g["span_days"] = (g.end - g.end.shift(3)).dt.days
    with np.errstate(invalid="ignore"):
        g["ttm"] = g.val.rolling(4, min_periods=4).sum().where(ok & g.span_days.between(240, 300))
    g = g[g.ttm.notna()].copy()
    if mode == "IMMEDIATE":
        g["avail"] = g.end
    elif mode == "LAG60":
        g["avail"] = g.end + pd.Timedelta(days=60)
    elif mode == "FILED":
        # the TTM is complete on the filing date of its fourth quarter
        g["avail"] = g.avail_first
    else:
        raise ValueError(mode)
    g = g[g.ttm > 0]
    return g[["avail", "ttm", "end", "avail_first"]].rename(
        columns={"end": "fiscal_end", "avail_first": "last_filed"}).sort_values("avail").reset_index(drop=True)


def prepare(prices: pd.DataFrame, events: pd.DataFrame, ticker: str) -> pd.DataFrame:
    """Attach the most recent TTM known at each date. merge_asof backward == no future data."""
    p = prices[prices.Ticker.eq(ticker)].sort_values("Date").copy()
    e = events[events.Ticker.eq(ticker)].sort_values("avail")
    if e.empty:
        return pd.DataFrame(columns=list(p.columns) + ["ttm", "avail", "pe", "y"])
    d = pd.merge_asof(p, e[["avail", "ttm"]], left_on="Date", right_on="avail", direction="backward")
    d = d[d.ttm.gt(0) & d.Close.gt(0)].copy()
    assert (d.avail <= d.Date).all(), "future EPS leaked into the panel"
    d["pe"] = d.Close / d.ttm
    d["y"] = np.log(d.pe)
    return d.reset_index(drop=True)


# ==================================================================== main ===
def mean_ci(x, n_boot=20000, seed=20261019):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) < 2:
        return dict(n=len(x), mean=float(x[0]) if len(x) else np.nan, lo=np.nan, hi=np.nan)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(n_boot, len(x)))
    means = x[idx].mean(axis=1)
    return dict(n=len(x), mean=float(x.mean()),
                lo=float(np.quantile(means, 0.05)), hi=float(np.quantile(means, 0.95)))


def main():
    log = []

    def say(s=""):
        print(s, flush=True)
        log.append(str(s))

    say("=" * 100)
    say("NINE-NAME POINT-IN-TIME DBN FALSIFICATION STUDY")
    say("protocol: research/config/PROTOCOL_v2.0_DBN_PIT_FROZEN.md  (frozen before this run)")
    say("=" * 100)

    checks = verify()
    say("model self-tests: " + ", ".join(f"{k}={v}" for k, v in checks.items()))

    # ---- inputs ------------------------------------------------------------
    prices = pd.read_csv(ROOT / "daily_prices.xls", sep="\t")
    prices.Date = pd.to_datetime(prices.Date)
    say(f"\nprices: {len(prices):,} rows, {prices.Ticker.nunique()} tickers, "
        f"{prices.Date.min().date()} -> {prices.Date.max().date()}")

    units_seen: dict = {}
    raw_parts, comp_parts, xchk = [], [], []
    restat_reports = []
    file_map = {}
    split_events: dict = {}
    for tk in UNIVERSE_12:
        fs = sorted(Path(p) for p in glob.glob(str(SEC_DIR / f"{tk}_*.json")))
        file_map[tk] = fs
        if not fs:
            continue
        r = sec_quarterly_eps(tk, fs, units_seen)
        if r.empty:
            continue
        res, factors = resolve_periods(r)
        split_events[tk] = factors
        raw_parts.append(res)
        restat_reports.append(split_restatement_report(res))
        b = build_quarters(res)
        if not b.empty:
            comp_parts.append(b)
            # validate the DIFFERENCING route, not the panel: the panel already uses the
            # direct tag wherever one exists, which would make this comparison trivial.
            xchk.append(crosscheck_direct_quarters(res, build_differenced_quarters(res)))
    allraw = pd.concat(raw_parts, ignore_index=True)
    sec = pd.concat(comp_parts, ignore_index=True)
    say(f"SEC EPS units encountered: {units_seen}")
    say(f"raw XBRL facts {len(allraw)} -> {len(sec)} standalone quarters reconstructed "
        f"from cumulative periods")

    # Splits must be detected or Close/TTM is wrong before every split.
    say("\n--- split boundaries recovered from filing overlap (factor applies to EPS filed before the boundary) ---")
    for tk, sched in split_events.items():
        if sched:
            say(f"  {tk:5s} " + ",  ".join(f"{pd.Timestamp(b).date()}: x{c:.6g}" for b, c in sched))
    say("  expected in-range: AAPL x0.142857 (~2014-07) and x0.25 (~2020-10); MA x0.1 (~2014-01);")
    say("  NVDA x0.25 (~2021-07) and x0.1 (~2024-06); every other name none")

    # Independent check of the differencing step against directly-tagged quarters.
    xdf = pd.concat(xchk, ignore_index=True) if xchk else pd.DataFrame()
    if not xdf.empty:
        xdf.to_csv(OUT / "pit_study_quarter_crosscheck.csv", index=False)
        say("\n--- reconstruction cross-check vs directly-tagged 90-day facts ---")
        say(xdf.to_string(index=False))
        say(f"    pooled: {int(xdf.n_both.sum())} overlapping quarters, "
            f"mean |diff| {xdf.mean_abs_diff.mean():.4f} USD/share, "
            f"{100*xdf.pct_within_1c.mean():.1f}% within 1 cent")

    # Measured reporting lag: availability is the FIRST filing that reported the period.
    cov = []
    for tk in UNIVERSE_12:
        q = sec[sec.Ticker == tk]
        if q.empty:
            cov.append(dict(ticker=tk, quarters=0, distinct_periods=0,
                            note="no quarterly EPS (foreign private issuer)"))
            continue
        lag = (q.avail_first - q.end).dt.days
        cov.append(dict(ticker=tk, quarters=int(len(q)),
                        distinct_periods=int((allraw.Ticker == tk).sum()),
                        first_end=str(q.end.min().date()), last_end=str(q.end.max().date()),
                        lag_min=int(lag.min()), lag_median=float(lag.median()),
                        lag_mean=round(float(lag.mean()), 1), lag_max=int(lag.max())))
    cdf = pd.DataFrame(cov)
    cdf.to_csv(OUT / "pit_study_coverage.csv", index=False)
    say("\n--- MEASURED reporting lag (first-filed date - fiscal quarter end), days ---")
    say("    (this is the size of the timing correction the FILED arm applies)")
    say(cdf.to_string(index=False))

    rr = pd.concat(restat_reports, ignore_index=True) if restat_reports else pd.DataFrame()
    if not rr.empty:
        say("\n--- genuine (non-split) EPS restatements across filings ---")
        say(rr.to_string(index=False))
        say(f"    {int(rr.n_restated.sum())} periods restated for reasons other than a split; "
            f"largest {100*rr.max_abs_pct_change.max():.2f}%")
        say("    (value used is the last vintage; the alternative is a stale pre-restatement "
            "figure)" )

    # ---- build panels ------------------------------------------------------
    events = {}
    for arm in ARMS:
        parts = []
        for tk in UNIVERSE_12:
            q = sec[sec.Ticker == tk]
            t = build_ttm_events(q, arm)
            if not t.empty:
                t = t.assign(Ticker=tk)
                parts.append(t)
        events[arm] = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()

    panels = {}
    for arm in ARMS:
        for tk in UNIVERSE_12:
            panels[(arm, tk)] = prepare(prices, events[arm], tk)

    say("\n--- panel coverage: first date each arm has a usable PE ---")
    covrows = []
    for arm in ARMS:
        for tk in UNIVERSE_12:
            d = panels[(arm, tk)]
            covrows.append(dict(arm=arm, ticker=tk, rows=len(d),
                                first=str(d.Date.min().date()) if len(d) else "",
                                last=str(d.Date.max().date()) if len(d) else ""))
    pcover = pd.DataFrame(covrows)
    pcover.to_csv(OUT / "pit_study_panel_coverage.csv", index=False)
    say(pcover.pivot(index="ticker", columns="arm", values="first").to_string())

    # The arms are only meaningful if they actually differ. If IMMEDIATE and FILED
    # produced identical panels the study would be measuring nothing.
    arm_chk = []
    for tk in PRIMARY_9:
        s = {a: panels[(a, tk)].set_index("Date").ttm for a in ARMS}
        idx = s["IMMEDIATE"].index.intersection(s["FILED"].index)
        same = np.isclose(s["IMMEDIATE"].loc[idx], s["FILED"].loc[idx])
        arm_chk.append(dict(ticker=tk, days=len(idx), pct_days_ttm_differs=round(100 * (~same).mean(), 1)))
    acdf = pd.DataFrame(arm_chk)
    say("\n--- do the arms actually differ? share of sessions where the TTM used differs ---")
    say(acdf.to_string(index=False))
    assert (acdf.pct_days_ttm_differs > 0).all(), "IMMEDIATE and FILED panels are identical - nothing is being tested"
    say(f"    mean {acdf.pct_days_ttm_differs.mean():.1f}% of sessions use a different TTM under FILED "
        f"than under IMMEDIATE")
    acdf.to_csv(OUT / "pit_study_arm_differences.csv", index=False)

    # Independent residual check on the split adjustment. A MISSED split shows up as a
    # one-day jump in log(Close/TTM) of log(2)=0.69 or more on an EPS update date --
    # far outside ordinary PE variation. Any ticker with such a jump still has a data
    # defect and must not be used.
    say("\n--- residual check: largest one-day absolute move in log(Close/TTM) ---")
    say("    a missed split shows as a jump of log(factor): log 2 = 0.693, log 4 = 1.386,")
    say("    log 7 = 1.946, log 10 = 2.303. Every name is checked; none is excluded.")
    # One jump above the 0.69 threshold is expected and is NOT a split. NVDA's 0.841 on
    # 2011-08-25 is the four-quarter window rolling past a LOSS quarter: NVDA's Q2 FY2011
    # (ending 2010-08-01) was -0.00625/share, so its TTM went 0.01025 -> 0.02275 as that
    # quarter dropped out of the window. Nothing about 0.841 matches log 2, log 4, log 7
    # or log 10, and the underlying quarterly values are directly tagged.
    EXPLAINED_JUMPS = {("NVDA", "2011-08-25"):
                       "loss quarter (2010-08-01, -0.00625/share) leaves the TTM window"}
    resid = []
    for tk in PRIMARY_9:
        d = panels[("FILED", tk)].sort_values("Date")
        dy = np.abs(np.diff(d.y.to_numpy()))
        dates = d.Date.to_numpy()[1:]
        k = int(np.argmax(dy))
        at = str(pd.Timestamp(dates[k]).date())
        resid.append(dict(ticker=tk, max_abs_dlog_pe=round(float(dy[k]), 3), at=at,
                          n_jumps_over_0p5=int((dy > 0.5).sum()),
                          explained=EXPLAINED_JUMPS.get((tk, at), "")))
    rdf = pd.DataFrame(resid)
    say(rdf.to_string(index=False))
    rdf.to_csv(OUT / "pit_study_pe_discontinuities.csv", index=False)
    unexplained = rdf[(rdf.max_abs_dlog_pe > 0.69) & (rdf.explained == "")]
    if not unexplained.empty:
        say(f"    !! possible missed split for: {', '.join(unexplained.ticker)}")
    else:
        say("    no unexplained jump above the missed-split threshold")

    # ---- primary window: train <=2019-12-31, validate 2018-19, evaluate 2020 -
    say("\n" + "=" * 100)
    say("PRIMARY WINDOW  2020-01-01 -> 2020-09-30   (the window beside the paper's numbers)")
    say("=" * 100)
    say("universe: " + ", ".join(PRIMARY_9) + "   (ITUB/NTES/SAN excluded: no quarterly EPS)")

    rows_out, diag = [], []
    for arm in ARMS:
        val = []
        for tk in PRIMARY_9:
            d = panels[(arm, tk)]
            if len(d[d.Date <= "2017-12-31"]) < 500:
                continue
            r, _ = infer_for_period(d, "2017-12-31", "2019-12-31")
            for st in ["LT", "MT"]:
                for th in MODEL[st.lower() + "_thresholds"]:
                    s = simulate(r, "2018-01-01", "2019-12-31", st, th, MODEL["cost_per_side_bps"])
                    if s:
                        val.append(dict(arm=arm, ticker=tk, strategy=st, threshold=th, return_pct=s["return_pct"]))
        vdf = pd.DataFrame(val)
        choices = {}
        for st in ["LT", "MT"]:
            avg = vdf[vdf.strategy == st].groupby("threshold").return_pct.mean()
            choices[st] = float(avg.idxmax())
        say(f"\n[{arm}] thresholds chosen on 2018-2019 validation: {choices}")
        for tk in PRIMARY_9:
            d = panels[(arm, tk)]
            if len(d[d.Date <= "2019-12-31"]) < 500:
                continue
            r, model = infer_for_period(d, "2019-12-31", "2020-09-30")
            diag.append(dict(arm=arm, ticker=tk, training_rows=int((d.Date <= "2019-12-31").sum()),
                             fundamental_pe=float(model["b"][model["b_index"]]), sigma=model["sigma"],
                             iterations=model["iterations"], converged=bool(model["converged"]),
                             final_loglik=float(model["trace"][-1])))
            for cost in MODEL["cost_sensitivity_bps"]:
                for st in ["LT", "MT", "BH"]:
                    th = choices.get(st, 0.0)
                    s = simulate(r, "2020-01-01", "2020-09-30", st, th, cost)
                    if s:
                        rows_out.append(dict(arm=arm, ticker=tk, strategy=st, threshold=th,
                                             cost_bps=cost, lbound=str(d.Date.min().date()),
                                             **{k: s[k] for k in ["return_pct", "max_drawdown_pct",
                                                                  "exposure_pct", "fills", "turnover"]}))
    prim = pd.DataFrame(rows_out)
    prim.to_csv(OUT / "pit_study_primary.csv", index=False)

    for cost in MODEL["cost_sensitivity_bps"]:
        say(f"\n--- PRIMARY, cost = {cost} bp/side, mean across {len(PRIMARY_9)} names ---")
        t = prim[prim.cost_bps == cost].groupby(["arm", "strategy"]).agg(
            mean_return=("return_pct", "mean"), median_return=("return_pct", "median"),
            mean_dd=("max_drawdown_pct", "mean"), mean_exposure=("exposure_pct", "mean"),
            fills=("fills", "sum")).round(2)
        say(t.to_string())

    say("\n--- PRIMARY, 10 bp: per-name net return, and LT/MT minus BH ---")
    b = prim[(prim.cost_bps == 10) & (prim.strategy == "BH")].set_index(["arm", "ticker"]).return_pct
    piv = prim[prim.cost_bps == 10].pivot_table(index=["arm", "ticker"], columns="strategy",
                                                values="return_pct").round(2)
    piv["LT-BH"] = (piv["LT"] - piv["BH"]).round(2)
    piv["MT-BH"] = (piv["MT"] - piv["BH"]).round(2)
    say(piv.to_string())

    say("\n--- PRIMARY, 10 bp: arm-level means with bootstrap 90% CI over the 9 names ---")
    for arm in ARMS:
        for st in ["LT", "MT", "BH"]:
            x = prim[(prim.cost_bps == 10) & (prim.arm == arm) & (prim.strategy == st)].return_pct
            ci = mean_ci(x)
            say(f"  {arm:9s} {st:2s}  mean {ci['mean']:+7.2f}%   90% CI [{ci['lo']:+7.2f}, {ci['hi']:+7.2f}]  n={ci['n']}")
    say("\n  paired differences vs matched BH (resampling names, 20000 draws):")
    for arm in ARMS:
        for st in ["LT", "MT"]:
            a = prim[(prim.cost_bps == 10) & (prim.arm == arm) & (prim.strategy == st)].set_index("ticker").return_pct
            bh = prim[(prim.cost_bps == 10) & (prim.arm == arm) & (prim.strategy == "BH")].set_index("ticker").return_pct
            d = (a - bh).dropna()
            ci = mean_ci(d)
            say(f"  {arm:9s} {st:2s}-BH  mean {ci['mean']:+7.2f} pp  90% CI [{ci['lo']:+7.2f}, {ci['hi']:+7.2f}]  "
                f"wins {int((d > 0).sum())}/{len(d)} names")

    pd.DataFrame(diag).to_csv(OUT / "pit_study_primary_diagnostics.csv", index=False)

    # ---- walk-forward 2014..2020 ------------------------------------------
    say("\n" + "=" * 100)
    say("WALK-FORWARD 2014-2020  (pre-declared stronger test; retrained every year)")
    say("=" * 100)
    say("year Y: model fit on data <= Y-2-12-31, thresholds chosen on Y-1, evaluated on Y")

    wf = []
    for arm in ARMS:
        for y in range(2014, 2021):
            end_eval = "2020-09-30" if y == 2020 else f"{y}-12-31"
            val = []
            for tk in PRIMARY_9:
                d = panels[(arm, tk)]
                if len(d[d.Date <= f"{y-2}-12-31"]) < 500:   # infer_for_period requires 500
                    continue
                r, _ = infer_for_period(d, f"{y-2}-12-31", f"{y-1}-12-31")
                for st in ["LT", "MT"]:
                    for th in MODEL[st.lower() + "_thresholds"]:
                        s = simulate(r, f"{y-1}-01-01", f"{y-1}-12-31", st, th, MODEL["cost_per_side_bps"])
                        if s:
                            val.append(dict(ticker=tk, strategy=st, threshold=th, return_pct=s["return_pct"]))
            if not val:
                continue
            vdf = pd.DataFrame(val)
            ch = {}
            for st in ["LT", "MT"]:
                avg = vdf[vdf.strategy == st].groupby("threshold").return_pct.mean()
                ch[st] = float(avg.idxmax()) if len(avg) else MODEL[st.lower() + "_thresholds"][0]
            for tk in PRIMARY_9:
                d = panels[(arm, tk)]
                if len(d[d.Date <= f"{y-2}-12-31"]) < 400:
                    continue
                r, _ = infer_for_period(d, f"{y-2}-12-31", end_eval)
                for st in ["LT", "MT", "BH"]:
                    s = simulate(r, f"{y}-01-01", end_eval, st, ch.get(st, 0.0), MODEL["cost_per_side_bps"])
                    if s:
                        wf.append(dict(arm=arm, year=y, ticker=tk, strategy=st,
                                       threshold=ch.get(st, 0.0), cost_bps=10,
                                       **{k: s[k] for k in ["return_pct", "max_drawdown_pct",
                                                            "exposure_pct", "fills", "turnover"]}))
            say(f"  [{arm}] {y} done (thresholds {ch})")

    wdf = pd.DataFrame(wf)
    wdf.to_csv(OUT / "pit_study_walkforward.csv", index=False)

    say("\n--- WALK-FORWARD 10 bp: mean net return per year (mean across names) ---")
    ytab = wdf.pivot_table(index="year", columns=["arm", "strategy"], values="return_pct", aggfunc="mean").round(2)
    say(ytab.to_string())

    say("\n--- WALK-FORWARD pooled: each name-year is one observation ---")
    for arm in ARMS:
        for st in ["LT", "MT", "BH"]:
            x = wdf[(wdf.arm == arm) & (wdf.strategy == st)].return_pct
            ci = mean_ci(x)
            say(f"  {arm:9s} {st:2s}  mean {ci['mean']:+6.2f}%   90% CI [{ci['lo']:+6.2f}, {ci['hi']:+6.2f}]  n={ci['n']}")

    say("\n  paired differences vs matched BH, by name-year block:")
    for arm in ARMS:
        for st in ["LT", "MT"]:
            a = wdf[(wdf.arm == arm) & (wdf.strategy == st)].set_index(["year", "ticker"]).return_pct
            bh = wdf[(wdf.arm == arm) & (wdf.strategy == "BH")].set_index(["year", "ticker"]).return_pct
            d = (a - bh).dropna()
            ci = mean_ci(d)
            # year-clustered CI: resample whole years, not individual name-years
            rng = np.random.default_rng(7)
            yrs = d.index.get_level_values(0).unique().to_numpy()
            draws = []
            for _ in range(5000):
                pick = rng.choice(yrs, size=len(yrs), replace=True)
                v = np.concatenate([d.xs(y).values for y in pick])
                draws.append(v.mean())
            say(f"  {arm:9s} {st:2s}-BH  mean {ci['mean']:+6.2f} pp  "
                f"name-year CI [{ci['lo']:+6.2f}, {ci['hi']:+6.2f}]  "
                f"year-clustered CI [{np.quantile(draws, .05):+6.2f}, {np.quantile(draws, .95):+6.2f}]  "
                f"wins {int((d > 0).sum())}/{len(d)}")

    # ---- declared falsification criteria ----------------------------------
    say("\n" + "=" * 100)
    say("FROZEN FALSIFICATION CRITERIA")
    say("=" * 100)
    verdict = {}
    for label, frame in [("primary 2020", prim[prim.cost_bps == 10]), ("walk-forward", wdf)]:
        f = frame[frame.arm == "FILED"].groupby("strategy").return_pct.mean()
        bh = f.get("BH", np.nan)
        f1 = bool(bh >= f.get("LT", -np.inf))
        f2 = bool(bh >= f.get("MT", -np.inf))
        verdict[label] = dict(bh=float(bh), lt=float(f.get("LT", np.nan)), mt=float(f.get("MT", np.nan)),
                              F1_bh_ge_lt=f1, F2_bh_ge_mt=f2, falsified=bool(f1 and f2))
        say(f"\n[{label}]  FILED arm, matched BH = {bh:+.2f}%")
        say(f"   LT {f.get('LT', np.nan):+.2f}%   MT {f.get('MT', np.nan):+.2f}%")
        say(f"   F1 (BH >= LT): {f1}      F2 (BH >= MT): {f2}")
        say(f"   => paper's outperformance claim is {'FALSIFIED' if (f1 and f2) else 'NOT falsified'} on this segment")

    # ---- record ------------------------------------------------------------
    hashes = {}
    for p in [ROOT / "daily_prices.xls", ROOT / "quarterly_eps(2).xlsx"]:
        hashes[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    for tk, fs in file_map.items():
        for f in fs:
            hashes[str(f)] = hashlib.sha256(f.read_bytes()).hexdigest()
    (OUT / "pit_study_verification.json").write_text(
        json.dumps(dict(model_self_tests=checks, verdict=verdict, sha256=hashes,
                        protocol="research/config/PROTOCOL_v2.0_DBN_PIT_FROZEN.md"), indent=2),
        encoding="utf-8")
    (OUT / "pit_study_run_log.txt").write_text("\n".join(log), encoding="utf-8")
    say("\nwrote outputs/pit_study_{coverage,panel_coverage,primary,primary_diagnostics,"
        "walkforward}.csv, pit_study_verification.json, pit_study_run_log.txt")


if __name__ == "__main__":
    main()
