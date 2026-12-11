"""Scale the XBRL defect measurement from nine names to a systematic SEC sample.

Protocol: config/DEFECT_SCALE_v1.0_FROZEN.md (frozen before any download).

The point of this script is NOT to test a strategy. It measures five structural defects
in SEC's XBRL company-facts feed and asks whether the magnitudes seen in the nine-name
point-in-time study are typical of the source or an artifact of nine mega-caps.

Everything below reuses the extraction and reconstruction functions from
10_dbn_pit_falsification.py verbatim, so the measured object is identical. Only the
selection of companies is new.

Run:  python -W ignore src/12_scale_defect_measurement.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
OUT = RESEARCH / "outputs"
DATA = RESEARCH / "data" / "sec_scale"
TMP = DATA / "tmp"

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
UA = {
    "User-Agent": "Independent academic replication; contact research@example.org",
    "Accept-Encoding": "identity",
}

STEP = 40                 # every 40th entry by CIK, fixed in the protocol
MIN_PERIODS = 8           # inclusion rule from the protocol
SLEEP = 0.13              # stay well under SEC's 10 requests/second

RAW_JSONL = OUT / "defect_scale_raw.jsonl"
BY_COMPANY = OUT / "defect_scale_by_company.csv"
VERIFY = OUT / "defect_scale_verification.json"
LOG = OUT / "defect_scale_console.txt"


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def load_study():
    """Import the nine-name study without running its main()."""
    path = HERE / "10_dbn_pit_falsification.py"
    spec = importlib.util.spec_from_file_location("dbn_study", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def get_bytes(url: str, timeout: int = 90) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def ticker_universe() -> tuple[pd.DataFrame, str]:
    """Download (or reuse) SEC's ticker map and take the frozen systematic sample."""
    DATA.mkdir(parents=True, exist_ok=True)
    cache = DATA / "company_tickers.json"
    if cache.exists():
        blob = cache.read_bytes()
        log(f"ticker map reused from cache ({len(blob):,} bytes)")
    else:
        blob = get_bytes(TICKERS_URL)
        cache.write_bytes(blob)
        log(f"ticker map downloaded ({len(blob):,} bytes)")
    sha = hashlib.sha256(blob).hexdigest()

    rows = list(json.loads(blob.decode("utf-8")).values())
    df = pd.DataFrame(rows).rename(columns={"cik_str": "cik", "ticker": "ticker", "title": "title"})
    df["cik"] = df["cik"].astype(int)
    df = df.sort_values("cik").drop_duplicates("cik").reset_index(drop=True)
    sample = df.iloc[::STEP].reset_index(drop=True)          # positions 0, 40, 80, ...
    return sample, sha


def company_facts(cik: int) -> Path | None:
    """Fetch one CompanyFacts document to a temp file and return its path (None on 404).

    Written to disk only because sec_quarterly_eps takes paths; it is deleted by the
    caller right after extraction, so peak disk use is a single company.
    """
    try:
        blob = get_bytes(FACTS_URL.format(cik=cik))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    path = TMP / f"CIK{cik:010d}.json"
    path.write_bytes(blob)
    return path


def measure(raw: pd.DataFrame, M) -> dict:
    """The five protocol measures for one company."""
    res, sched = M.resolve_periods(raw)
    built = M.build_quarters(res)
    diffed = M.build_differenced_quarters(res)
    direct = M.direct_quarters(res)

    out: dict = {}
    out["n_periods"] = int(res[["start", "end"]].drop_duplicates().shape[0])
    out["n_quarters"] = int(len(built))

    # M1 -- cumulative-only tagging: was there a standalone 60-130 day fact?
    out["n_direct"] = int((built["form"] == "direct").sum()) if len(built) else 0
    out["pct_direct"] = float(out["n_direct"] / out["n_quarters"]) if out["n_quarters"] else np.nan

    # M2 -- comparative re-filing inflates the apparent lag
    naive = (raw["filed"] - raw["end"]).dt.days
    qres = res[res["days"].between(60, 130)]
    first = (qres["first_filed"] - qres["end"]).dt.days
    out["lag_naive_median"] = float(naive.median()) if len(naive) else np.nan
    out["lag_first_median"] = float(first.median()) if len(first) else np.nan
    out["lag_ratio"] = (out["lag_naive_median"] / out["lag_first_median"]
                        if out["lag_first_median"] and out["lag_first_median"] > 0 else np.nan)

    # M3 -- mixed vintages inside a fiscal year
    out["n_restated_nonsplit"] = int(res["restated_nonsplit"].sum())
    dev = (res.loc[res["restated_nonsplit"], "restatement_ratio"] - 1).abs()
    out["max_restate_dev"] = float(dev.max()) if len(dev) else 0.0

    j = direct[["end", "val"]].merge(diffed[["end", "val"]], on="end", suffixes=("_d", "_b"))
    if len(j):
        gap = (j["val_d"] - j["val_b"]).abs()
        big = j["val_d"].abs() >= 0.01          # ignore sub-cent denominators
        rel = (gap[big] / j.loc[big, "val_d"].abs())
        out["n_direct_vs_diff"] = int(len(j))
        out["n_diff_gt_1c"] = int((gap > 0.011).sum())
        out["max_abs_gap_usd"] = float(gap.max())
        out["max_rel_gap"] = float(rel.max()) if len(rel) else 0.0
    else:
        out["n_direct_vs_diff"] = 0
        out["n_diff_gt_1c"] = 0
        out["max_abs_gap_usd"] = 0.0
        out["max_rel_gap"] = 0.0

    # M4 -- splits recovered from the filing record
    out["n_splits"] = int(len(sched))
    out["split_factors"] = ";".join(f"{c:g}" for _, c in sched)
    out["n_split_boundaries"] = int(len({b for b, _ in sched}))

    # M5 -- (end, filed) collisions that a naive de-duplication would have deleted
    coll = raw.groupby(["end", "filed"])["start"].nunique()
    out["n_collisions"] = int((coll > 1).sum())
    out["n_collision_periods_deleted"] = int((coll[coll > 1] - 1).sum())

    out["first_end"] = str(res["end"].min().date()) if len(res) else ""
    out["last_end"] = str(res["end"].max().date()) if len(res) else ""
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    LOG.write_text("", encoding="utf-8")

    M = load_study()
    log("loaded 10_dbn_pit_falsification.py (extraction reused verbatim)")

    sample, ticker_sha = ticker_universe()
    log(f"systematic sample: every {STEP}th CIK -> {len(sample)} candidates")

    done: set[int] = set()
    if RAW_JSONL.exists():
        for line in RAW_JSONL.read_text(encoding="utf-8").splitlines():
            if line.strip():
                done.add(int(json.loads(line)["cik"]))
        log(f"resuming: {len(done)} candidates already measured")

    units_seen: dict[str, int] = {}
    with RAW_JSONL.open("a", encoding="utf-8") as fh:
        for i, row in sample.iterrows():
            cik, ticker, title = int(row.cik), str(row.ticker), str(row.title)
            if cik in done:
                continue
            rec: dict = dict(cik=cik, ticker=ticker, title=title)
            try:
                path = company_facts(cik)
                if path is None:
                    rec.update(status="excluded", reason="no companyfacts endpoint")
                else:
                    try:
                        raw = M.sec_quarterly_eps(ticker, [path], units_seen)
                    finally:
                        path.unlink(missing_ok=True)

                    if raw.empty:
                        rec.update(status="excluded", reason="no USD/shares EPS facts")
                    elif raw[["start", "end"]].drop_duplicates().shape[0] < MIN_PERIODS:
                        rec.update(status="excluded",
                                   reason=f"fewer than {MIN_PERIODS} distinct periods")
                        rec["n_periods_raw"] = int(raw[["start", "end"]].drop_duplicates().shape[0])
                    else:
                        rec.update(status="included", reason="")
                        rec.update(measure(raw, M))
            except urllib.error.HTTPError as e:
                rec.update(status="failed", reason=f"HTTP {e.code}")
            except Exception as e:                                   # noqa: BLE001
                rec.update(status="failed", reason=f"{type(e).__name__}: {e}")

            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            if (i + 1) % 10 == 0:
                log(f"  {i + 1}/{len(sample)}  {ticker:<7} {rec['status']}")
            time.sleep(SLEEP)

    return compile_outputs(ticker_sha, len(sample), units_seen)


def compile_outputs(ticker_sha: str, n_candidates: int, units_seen: dict) -> int:
    recs = [json.loads(l) for l in RAW_JSONL.read_text(encoding="utf-8").splitlines() if l.strip()]
    df = pd.DataFrame(recs)
    df.to_csv(BY_COMPANY, index=False)

    inc = df[df.status == "included"].copy()
    n_failed = int((df.status == "failed").sum())
    if n_candidates and n_failed / n_candidates > 0.25:
        log(f"ABORT: {n_failed}/{n_candidates} downloads failed (>25%): source issue, not a finding")
        return 2
    if len(inc) < 60:
        log(f"INCONCLUSIVE: only {len(inc)} companies met the inclusion rule (protocol needs >=60)")
        return 3

    summary = dict(
        n_candidates=int(n_candidates),
        n_downloaded=int((df.status != "failed").sum()),
        n_failed=n_failed,
        n_excluded=int((df.status == "excluded").sum()),
        n_included=int(len(inc)),
        exclusion_reasons=df[df.status == "excluded"]["reason"].value_counts().to_dict(),
        failure_reasons=df[df.status == "failed"]["reason"].value_counts().to_dict(),
        ticker_file_sha256=ticker_sha,
        units_seen=units_seen,
    )
    VERIFY.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    log("")
    log(f"included {len(inc)} of {n_candidates} candidates "
        f"({len(inc) / n_candidates:.1%}); failed {n_failed}")
    log(f"pooled direct-tag share: {inc.n_direct.sum()}/{inc.n_quarters.sum()} "
        f"= {inc.n_direct.sum() / inc.n_quarters.sum():.2%}")
    log(f"median company direct-tag share: {inc.pct_direct.median():.2%}")
    log(f"companies with <100% direct tags: {(inc.pct_direct < 1).sum()}/{len(inc)}")
    log(f"median lag ratio (naive/first): {inc.lag_ratio.median():.2f}")
    log(f"companies with >=1 non-split restatement: {(inc.n_restated_nonsplit > 0).sum()}")
    log(f"companies with >=1 recovered split: {(inc.n_splits > 0).sum()}; "
        f"total splits {int(inc.n_splits.sum())}")
    log(f"companies with (end,filed) collisions: {(inc.n_collisions > 0).sum()}; "
        f"total periods a naive de-dup would delete: {int(inc.n_collision_periods_deleted.sum())}")
    log("wrote defect_scale_by_company.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
