# Data Access Brief — what is blocking, and how to unblock it

**Written 2026-10-19.** Answers one question: *what exactly is needed to run a defensible
broad return-seeking test, and how do we get it?*

---

## 1. The single blocking requirement

Every return-seeking test on a broad universe in this project is blocked by **one** missing
thing:

> **A survivorship-free, point-in-time security master with delisting coverage.**

Not compute, not modelling, not time. One dataset. Everything else is ready.

**Measured evidence for why this is the blocker** (from `AUDIT_CLARIFIED_TARGET.md` Q2):

| Test | Result |
|---|---|
| `broad_stock_parquet` symbols ending 1998–2014 | **0** |
| Symbols ending 2016–2017 | **0** |
| Symbols ending 2015 | 1 (`TAP.A`) |
| Symbols still alive at 2021-06-14 | 6,143 of 7,786 (**78.9%**) |
| Contamination also present | 256 warrants (`W`), 163 units (`U`), 37 rights (`R`), plus ETFs (QQQ, TLT, IEF, BND, EMB, IBB, MBB, PFF, SMH) mixed into a "stock" panel |

A panel in which **almost nothing ever dies** cannot be used to test a stock-selection rule.
The dead are precisely the observations that decide whether a screen is real. This is not a
judgement call; it is arithmetic.

The free route to fix it was **tested and closed** (`08_test_delisted_etf_availability.py`):
**9 of 10** publicly-documented closed US funds return **no price history** from the free
source. The tenth (`ONG`) returned 96 rows from 2026-06-02 — a **ticker reuse**, i.e. a
different, live security, not the delisted iPath ETN. Do not re-propose the free route.

---

## 2. What to check for — this takes about ten minutes

Do these **in order** and stop at the first yes.

### Step 1 — does the university subscribe to WRDS?
- Search the library site for **"WRDS"** or **"Wharton Research Data Services"**.
- It is usually listed under *Databases* → *Business/Economics*, or under a business school
  A–Z list. Many universities subscribe institution-wide; access is by an account tied to a
  university email, sometimes requiring a faculty sponsor.
- Look specifically for **CRSP** and **Compustat** as separate entries — WRDS is a platform
  and the subscriptions underneath it differ.

### Step 2 — if a name appears but you cannot get an account
Ask the business school / economics department *directly*, not the general library. Course
instructors frequently already have WRDS accounts and can add a student.

### Step 3 — if WRDS is absent
Check for **Bloomberg** (terminal or BESS), **Refinitiv Datastream / Eikon**, **Capital IQ**,
or **FactSet**. Any one of them supplies a delisting-aware security master. They are harder to
automate than WRDS but can still answer the specific question below.

### Step 4 — if nothing is available
Go to §5 (fallbacks) rather than spending more time. And say so explicitly — an honest
"no access" is a result, not a failure.

---

## 3. The exact tables, if WRDS is available

Quote these to whoever grants access; they are the minimum viable set.

| Need | Table | Field(s) | Why |
|---|---|---|---|
| Prices, survivorship-free | `crsp.dsf` (daily) or `crsp.msf` (monthly) | `permno, date, prc, ret, shrout` | `ret` **includes delisting returns**. This is the whole point. |
| Who died and why | `crsp.dsedelist` | `permno, dlstdt, dlstcd, dlret` | `dlret` is the delisting return; `dlstcd` the reason |
| Ticker ↔ permno, point-in-time | `crsp.dsenames` | `permno, ticker, namedt, nameendt` | tickers get reused; `permno` does not |
| Survivorship-free universe construction | `crsp.dseall` / `crsp.dsp500list` | — | builds the universe with no hindsight |
| Fundamentals, **point-in-time** | `comp.fundq` | `rdq` = **earnings report date** | `rdq` is the *actual* report date, which is exactly the field our SEC reconstruction had to build by hand |
| Universe membership by date | `comp.company`, `comp.security` | `gvkey, linkdt, linkenddt` | avoids using today's index members for 2005 |
| Link CRSP ↔ Compustat | `crsp.ccm` (CCM link table) | `permno, gvkey, linkdt, linkenddt` | without it, price and fundamentals cannot be joined PIT |
| Optional: analyst revisions | `ibes.statsum_epsus` | `fpedats, statpers` | only if a revisions question is added later |

**`comp.fundq.rdq` is the single most valuable field here.** The nine-name study had to
reconstruct availability from raw EDGAR because no report-date field existed. `rdq` removes
that entire class of work and makes it available for thousands of companies.

---

## 4. What access would actually unlock

Directly and specifically:

1. **The broad point-in-time re-run.** The three broad screens in
   `outputs/BROAD_UNIVERSE_STRATEGY_SCREEN.md` (low-volatility, earnings-yield, 25%
   vol-switch, 12.71% annualized 2000–2021 vs QQQ 6.62%) were computed on a
   survivorship-selected panel. With CRSP they can be **re-run honestly**, and the
   interesting question is not whether they still win — it is **how much of the apparent
   edge was survivorship**. That is a publishable, defensible contribution either way.

2. **A real matched-benchmark test.** "Beat equal-weight buy-and-hold on the same universe"
   requires the universe to be the one that *was* investable at the time, including the
   names that later died. Without delisting returns the benchmark is understated and the
   comparison is meaningless in the strategy's favour.

3. **Out-of-sample work that is actually out-of-sample.** Every window in this project is
   consumed. CRSP's coverage (from 1925) creates untouched windows on a *corrected* panel,
   which is a legitimate new test rather than a re-slice of old data.

4. **`rdq`-based point-in-time for the paper's method at scale.** The nine-name study is
   limited to 9 names precisely because earnings report dates had to be reconstructed by
   hand. `rdq` makes the same correction available for the full Compustat universe.

**What it would NOT unlock, stated plainly:** it would not make any existing rule beat
buy-and-hold. Every rule tested so far failed fair tests. Better data makes failures more
believable; it does not manufacture a winner.

---

## 5. Fallbacks if there is no institutional access

| Option | Covers delisting? | Realistic cost | Verdict |
|---|---|---|---|
| **CRSP via WRDS** | **Yes** | usually $0 through a university | **Best. Pursue first.** |
| Sharadar SF1 + SEP (Nasdaq Data Link) | Yes — SEP includes delisted tickers | ~$50–100/month | Cheapest credible paid route |
| Norgate Data (US Stocks) | Yes — explicitly survivorship-free | ~$70/month | Purpose-built for this |
| EODHD "All World" incl. delisted | Partial | ~$20–100/month | Cheap, verify delisted coverage before paying |
| Bloomberg / Refinitiv / FactSet | Yes | institution only | Fine if already available |
| SEC Financial Statement Data Sets (free) | **No prices** | $0 | Gives true `filed` dates for **all** filers — solves the *fundamentals* half only |
| Yahoo / Stooq / Alpha Vantage (free) | **No** | $0 | **Already tested and closed.** Not re-proposable. |

**The honest half-measure if nothing is affordable.** SEC Financial Statement Data Sets are
free, machine-readable, and carry real filing dates for every US filer. Combined with a
hand-curated delisting list they would let a *narrow* study be honest — but any broad screen
would still have a survivorship-shaped hole, and the result would have to be labelled
accordingly. This is worth doing only if the paid/institutional route is confirmed closed.

---

## 6. What to do with the answer

- **Access granted** → freeze a protocol for the broad point-in-time re-run *before* touching
  the data, exactly as `PROTOCOL_v1.0_FROZEN.md` was frozen. The first deliverable is not a
  return number; it is the **measured survivorship inflation** of the existing screens.
- **Access denied / unavailable** → record it here as a dated result, and the project's honest
  contribution stays what it already is: a point-in-time replication failure, a measured
  data-integrity audit, and a documented null result. **That is a legitimate outcome** and it
  should be stated as such rather than papered over with a survivorship-inflated backtest.

**Do not** respond to "no access" by running another screen on the biased panel.
