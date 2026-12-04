"""Forward paper test of portfolio P1 (runs/profit/PREREG_P1.md): S1 intraday momentum on ES / NQ / YM plus S2 trend on
24 ETFs at equal risk. PAPER ONLY: fills are simulated on the bars, no order is ever sent, there is no broker code here.

    python3 runs/paper_p1/paper_p1.py              # fetch new bars, add every finished day not yet in the ledger, write the report
    python3 runs/paper_p1/paper_p1.py --no-fetch   # the same from the stored bars

The rules are imported, not copied, so they cannot drift:
  S1 = `runs/profit/s1_noise.day_matrix` + `simulate` on the front contract's 1-minute bars (free Yahoo bars, the feed of
       runs/paper_h0080). `trace` repeats one day's decisions only to LOG the bands and the VWAP; each day it is checked
       against `simulate` (same fills, same gross return) and the run stops if they differ.
  S2 = `runs/profit/s2_tsmom.tsmom` on a fresh download of the 24 ETFs (the paper keeps its own copy of the daily files).
  P  = each sleeve divided by the standard deviation of its own previous 126 scored days (at least 60), half of each on
       the days both exist (`portfolio.scaled` / `combine`). The forward series has no 60 days of its own at the start, so
       the window is seeded: S2 with its own 126 days before START (computed in memory from the closes as a sizing
       input, the rule's own number; never printed, saved or scored), S1 with its last 126 scored days of 2022 from
       runs/profit/results/p1_daily.csv (there are no 1-minute bars for mid-2026 to do the same; its swing is steady
       by construction, 2% a day a market). The seed is the one thing added here, fixed before the first counted day.
  $  = P x $1,000 / 0.7307, the standard deviation of P over the registered run ("one day's risk = $1k").
  S4 = month-end Treasuries (`runs/profit/s4_s6.month_end`, PREREG_P2.md: long IEF over the last 3 trading days of each
       month), logged APART from P in STORE/s4_daily.csv. The rule reads the month's trading calendar, which the live
       month does not have yet, so the dates still to come are taken from the NYSE holiday rules (`nyse_days`).

Two things follow the independent review of P1 (runs/profit/review_p1/REVIEW.md, findings 1 and 3):
  * a day is tradable for S1 with 370 of its 390 minutes, not 380, so a 15-minute circuit-breaker halt day is TRADED
    (nobody knows at 10:00 that the day will lose minutes); the day's bar count is logged so the registered 380 test can
    be re-applied to the ledger. Scheduled half days stay out.
  * beside the registered $5 a side, every S1 day is also booked at micro-contract costs: $13.50 a side in ES terms
    (fees plus half a tick on MES / MNQ / MYM; the review's $12 to $15).

Three things follow the audit of 2026-12-04 (runs/profit/audit_2026-12-04/AUDIT.md; coordinator's ruling, before the
first counted row): the HEADLINE is what a small account pays, not the registered costs.
  * S1 at micro-contract costs is the headline S1.
  * S2 is also booked as a small margin account could hold it (`s2_real`): the same weights scaled down, when needed,
    to 2 times gross (the registered book runs about 4), with margin interest on top of the registered costs:
    bills + 1.5% a year on borrowed money (longs above 1 times equity), nothing earned on short proceeds.
  * P "real" = S1 at micro costs and that S2, each divided by its own previous 126 days, half each. The registered P
    stays beside it, unchanged.

Schwab's costs (Mase, 2026-12-04 01:07 UTC: "e-mini should be $4.5 round trip. we're on charles schwab"; audit addendum
a5_schwab.py), before the first counted row: every S1 day is also booked at what Schwab charges, all in: commission
$2.25 a contract a side (E-mini and micro alike), exchange and regulatory fees ($1.40 E-mini, $0.37 micro) and half the
usual spread (ES $6.25, NQ and YM $2.50). In E-mini terms a side: E-minis ES $9.90, NQ / YM $6.15; micros (ten of
them) ES $32.45, NQ / YM $28.70. The two Schwab columns lead the report; the $13.50 column stays as "a broker that
prices micros by size".

The ETF form (coordinator, 2026-12-04 02:04 UTC; round 3 map, cost fixes A and B; audit addendum a6_etf.py), before the
first counted row: every S1 day is also booked as if the same trades were made in SPY / QQQ / DIA at Schwab
(`s1_schwab_etf`): no commission, half the quoted spread a side (one cent wide on SPY and QQQ, two on DIA, on a share
price of the futures price / 10, / 41, / 100) and 0.22 bp a round trip for the fees on the sale (the SEC's $20.60 per
million since 2026-04-04, FINRA's activity fee). Each market's leverage is capped at 3.33 (a 30% intraday margin
requirement; the rule's own cap is 4), and nothing is financed because every position ends at 16:00. It is the
futures' signal and fills priced at ETF costs: the ETFs' own bars are not read. Beside it S2 is booked UNLEVERED
(`s2_unlev`): the registered weights scaled to at most 1 times gross, nothing borrowed, nothing earned on short
proceeds. `usd_schwab_etf` = those two at equal risk: the book a small Schwab account can hold without futures
and without Schwab's margin loan (11.825% a year under $25,000).

The ledger (STORE/daily.csv) only grows: a day is added once, when its ETF closes and its 16:00 futures bars are stored,
and is never rewritten. Nothing dated before START is printed, saved or scored (2023 on is sealed for the search; the
days from START are new days that did not exist when the rule was fixed, so they are not one of the five looks).
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
for p in (HERE.parent / "profit", HERE.parent / "loop", HERE.parent / "paper_h0080"):
    sys.path.insert(0, str(p))
import daily_data as DD  # noqa: E402
import feed  # noqa: E402
import fut_hist as FH  # noqa: E402
import s1_noise as S1  # noqa: E402
import s2_tsmom as S2  # noqa: E402
import s4_s6 as S46  # noqa: E402
from pandas.tseries.holiday import (AbstractHolidayCalendar, GoodFriday, Holiday, USLaborDay,  # noqa: E402
                                    USMartinLutherKingJr, USMemorialDay, USPresidentsDay, USThanksgivingDay,
                                    nearest_workday, sunday_to_monday)

STORE = Path("/mnt/project-files/mentorship/paper_p1")
SEED_RAW = Path("/mnt/project-files/mentorship/paper_h0080/raw")     # read once to seed the warm-up; never written
START = pd.Timestamp("2026-12-04")                                   # first counted day (fixed 2026-12-03, before it)
SYMS = ("ES", "NQ", "YM")
NY = "America/New_York"
WIN, WIN_MIN = 126, 60
HIST = HERE.parent / "profit" / "results" / "p1_daily.csv"
P_STD = 0.7307                                                       # std of P over the registered run (p1_daily.csv)
RISK_USD = 1000.0
# what the backtests say a day should look like at $1k risk a day
EXPECT = {"sealed 2014-18 (Sharpe 0.69)": 0.69, "choosing years (Sharpe 1.24)": 1.24}
# the audit's figures for P on micros with margin interest (its S2 was not capped at 2 times gross)
EXPECT_REAL = {"2014-18 at real costs (Sharpe 0.15)": 0.15, "choosing years at real costs (Sharpe 0.77)": 0.77}
# a6_etf.py: P with S1 at ETF costs (each market capped at 3.33) and S2 unlevered, on the years already seen
EXPECT_ETF = {"2014-18, ETF form (Sharpe 0.70)": 0.70, "choosing years, ETF form (Sharpe 1.13)": 1.13}
S2_GROSS_CAP = 2.0                                                   # audit: a Reg T account allows 2 times gross
MARGIN_SPREAD_YR = 0.015                                             # audit: bills + 1.5% a year on borrowed money
BACKTEST_FILLS = 1.76                                                # S1 fills a market-day, registered run
BASE = ["date", "s1", "s2", "s1_micro", "s1_schwab_emini", "s1_schwab_micro", "s1_schwab_etf", "s1_markets", "s1_fills", "s1_lev", "s1_short_days", "s2_etfs", "s2_lev",
        "s2_real", "s2_real_lev", "s2_fin", "s2_unlev", "s2_unlev_lev", "added"]
PAPER_MIN_BARS = 370                                                 # review finding 1: a halt day is traded
MICRO_SIDE_USD = 13.5                                                # review finding 3: a side, in ES terms, on micros
SCHWAB_COMM = 2.25                                                   # a contract a side, E-mini and micro alike (Schwab's futures page)
EXCH_FEES = {"emini": 1.40, "micro": 0.37}                           # exchange + NFA a side (the audit's figures, from memory)
HALF_SPREAD = {"ES": 6.25, "NQ": 2.50, "YM": 2.50}                   # half the usual spread, in E-mini dollars


# S1 in the ETF of the same index at Schwab (no commission): fixed 2026-12-04 before any return at these costs was read
ETF_OF = {"ES": "SPY", "NQ": "QQQ", "YM": "DIA"}
ETF_SHARES = {"ES": 10.0, "NQ": 41.0, "YM": 100.0}                   # futures price / this = the ETF's share price
ETF_SPREAD_CENTS = {"ES": 1.0, "NQ": 1.0, "YM": 2.0}                 # quoted spread; half of it is paid a side
ETF_SALE_FEE_BP = 0.22                                               # a round trip: SEC fee on the sale ($20.60 per million) + FINRA's
ETF_MAX_LEV = 3.33                                                   # a market: a 30% intraday margin requirement
S2_UNLEV_CAP = 1.0                                                   # S2 with nothing borrowed


def etf_round_trip_bp(sym: str, traded_price, cents: float | None = None, fee_bp: float = ETF_SALE_FEE_BP) -> np.ndarray:
    """Round-trip cost in bp of trading the ETF of `sym`'s index: the quoted spread (twice half of it) on the share
    price (futures price / ETF_SHARES) plus the fees on the one sale."""
    cents = ETF_SPREAD_CENTS[sym] if cents is None else cents
    return cents / 100.0 / (np.asarray(traded_price, dtype=float) / ETF_SHARES[sym]) * 1e4 + fee_bp


def schwab_side(sym: str, micro: bool) -> float:
    """Schwab's all-in cost a side in E-mini terms: commission + fees (ten micros make one E-mini) + half the spread."""
    return (10 if micro else 1) * (SCHWAB_COMM + EXCH_FEES["micro" if micro else "emini"]) + HALF_SPREAD[sym]


S4_STD = 0.0015861                                                   # std of S4's daily return, registered run (p2_daily.csv)
S4_SHARPE = 0.92                                                     # S4 on the choosing years (PR0011); its sealed years are unread


# ---------------------------------------------------------------------------------------------------------------------
# bars
def update_1m(store: Path, now: pd.Timestamp) -> dict:
    """Append Yahoo's new 1-minute bars of the current and the next contract to STORE/raw (the bar still forming is
    never stored). Reaches back to two days before the last stored bar, at most 29.5 days (Yahoo keeps about 30)."""
    raw = store / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    got = {}
    for sym in SYMS:
        for code, _, _ in feed.contracts(now - pd.Timedelta(days=45), now + pd.Timedelta(days=30)):
            tk = feed.ticker(sym, code)
            path = raw / f"{tk}_1m.parquet"
            old = pd.read_parquet(path) if path.exists() else None
            t = now - pd.Timedelta(days=29, hours=12)
            if old is not None and len(old):
                t = max(t, old.index[-1] - pd.Timedelta(days=2))
            parts = []
            while t < now:
                t2 = min(now, t + pd.Timedelta(days=7))
                parts.append(feed.fetch(tk, "1m", int(t.timestamp()), int(t2.timestamp())))
                t = t2
            parts = [f for f in parts if len(f)]
            if not parts:
                continue
            new = pd.concat(parts)
            new = new[new.index + pd.Timedelta(minutes=1) <= now]
            if old is not None:
                new = pd.concat([old[~old.index.isin(new.index)], new])
            new = new[~new.index.duplicated(keep="last")].sort_index()
            new.to_parquet(path)
            got[tk] = (len(new), str(new.index[-1]))
    return got


def seed(store: Path) -> None:
    """First run only: copy the stored 1-minute files of the stopped H0080 paper test as warm-up history."""
    raw = store / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    if any(raw.glob("*_1m.parquet")) or not SEED_RAW.exists():
        return
    for f in SEED_RAW.glob("*_1m.parquet"):
        shutil.copy(f, raw / f.name)


# ---------------------------------------------------------------------------------------------------------------------
# S1
def trace(m: dict, i: int, j_ok_hist: np.ndarray) -> tuple[list[dict], float, int]:
    """One day's decisions with the bands and the VWAP (PREREG_P1.md S1, steps 2 to 5), for the log.
    Returns (rows, gross return before leverage, fills). Checked against `simulate` by the caller."""
    o, h, l, c, v = m["open"], m["high"], m["low"], m["close"], m["vol"]
    op = o[:, 0]
    sig = np.abs(c[j_ok_hist] / op[j_ok_hist, None] - 1.0).mean(axis=0)
    ub = max(op[i], m["prev"][i]) * (1 + sig)
    lb = min(op[i], m["prev"][i]) * (1 - sig)
    tp = (h[i] + l[i] + c[i]) / 3.0
    cv = np.cumsum(v[i])
    vwap = np.where(cv > 0, np.cumsum(tp * v[i]) / np.where(cv > 0, cv, 1), c[i])
    rows, pos, entry, gross, fills = [], 0, np.nan, 0.0, 0
    for k in S1.CHECKS:
        p = c[i, k]
        up, dn = max(ub[k], vwap[k]), min(lb[k], vwap[k])
        want = pos
        if pos == 0:
            want = 1 if p > up else (-1 if p < dn else 0)
        elif pos == 1 and p < up:
            want = -1 if p < dn else 0
        elif pos == -1 and p > dn:
            want = 1 if p > up else 0
        px = np.nan
        if want != pos:
            px = o[i, k + 1]
            if pos != 0:
                gross += pos * (px / entry - 1.0)
                fills += 1
            if want != 0:
                entry = px
                fills += 1
        rows.append(dict(time=f"{(570 + k + 1) // 60:02d}:{(570 + k + 1) % 60:02d}", price=p, ub=ub[k], lb=lb[k],
                         vwap=vwap[k], pos_before=pos, pos_after=want, fill=px))
        pos = want
    if pos != 0:
        gross += pos * (c[i, S1.N_MIN - 1] / entry - 1.0)
        fills += 1
        rows.append(dict(time="16:00", price=c[i, S1.N_MIN - 1], ub=np.nan, lb=np.nan, vwap=vwap[S1.N_MIN - 1],
                         pos_before=pos, pos_after=0, fill=c[i, S1.N_MIN - 1]))
    return rows, gross, fills


def s1_market(df: pd.DataFrame, sym: str, min_bars: int = PAPER_MIN_BARS) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(per-day rows, decision log, day quality) of one market from its 1-minute front-contract bars (`feed.front`).
    `min_bars` = 380 is the registered tradable-day test; the paper uses 370 (see the module docstring)."""
    keep = S1.MIN_BARS
    S1.MIN_BARS = min_bars
    try:
        m = S1.day_matrix(df)
    finally:
        S1.MIN_BARS = keep
    cb = FH.cost_bp(sym, m["open"][:, 0])
    sim = S1.simulate(m, cb)
    sim["net_micro"] = S1.simulate(m, cb, cost_mult=MICRO_SIDE_USD / FH.SIDE_USD)["net"]
    sim["net_schwab_emini"] = S1.simulate(m, cb, cost_mult=schwab_side(sym, False) / FH.SIDE_USD)["net"]
    sim["net_schwab_micro"] = S1.simulate(m, cb, cost_mult=schwab_side(sym, True) / FH.SIDE_USD)["net"]
    etf = S1.simulate(m, etf_round_trip_bp(sym, m["open"][:, 0]))
    sim["net_schwab_etf"] = etf["net"] * np.minimum(etf["lev"], ETF_MAX_LEV) / etf["lev"]
    mod = np.asarray(df.index.hour * 60 + df.index.minute) - 570
    reg = df.index[(mod >= 0) & (mod < S1.N_MIN)]
    sim["bars"] = pd.Series(reg.tz_localize(None).normalize()).value_counts().reindex(sim.index).to_numpy()
    days = pd.DatetimeIndex(m["days"])
    idx_ok = np.flatnonzero(m["ok"])
    log = []
    for d in sim.index:
        i = int(np.flatnonzero(days == d)[0])
        j = int(np.flatnonzero(idx_ok == i)[0])
        rows, gross, fills = trace(m, i, idx_ok[j - S1.LOOK:j])
        lev = sim.at[d, "lev"]
        if fills != sim.at[d, "fills"] or abs(lev * gross - sim.at[d, "gross"]) > 1e-12:
            raise RuntimeError(f"decision log and the registered rule differ on {sym} {d.date()}")
        log += [dict(date=d, sym=sym, **r) for r in rows]
    qual = pd.DataFrame({"ok": m["ok"]}, index=days)
    return sim, pd.DataFrame(log), qual


def s1_all(store: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Per-market rows (long: date, sym, ...), the decision log, and the time of the last stored bar per market."""
    per, logs, last = [], [], {}
    for sym in SYMS:
        df = feed.front(sym, "1m", store)
        last[sym] = df.index[-1]
        sim, log, _ = s1_market(df, sym)
        sim = sim.reset_index()
        sim.insert(1, "sym", sym)
        per.append(sim)
        logs.append(log)
    return pd.concat(per, ignore_index=True), pd.concat(logs, ignore_index=True), last


# ---------------------------------------------------------------------------------------------------------------------
# S2
def s2_all(store: Path, refresh: bool) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(tsmom rows of every date, the weights held, the excess returns, the closes) from the paper's own daily files.
    Rows dated before START are in memory only: sizing input, never printed, saved or scored."""
    DD.RAW = store / "daily"
    if refresh:
        DD.download()
    close = DD.closes(DD.UNIVERSE)
    cash = (DD.closes((DD.CASH,))[DD.CASH] / 100.0 / 252.0).shift(1)
    out = S2.tsmom(close, cash, DD.SIDE_BP, DD.BORROW_YR)
    w, e = s2_weights(close, cash)
    return out, w, e, close


def s2_weights(close: pd.DataFrame, cash: pd.Series) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(weight held on each date, excess return) for the paper book: the same lines as `tsmom`, and `add_days` checks
    them against it every day."""
    r = close.pct_change(fill_method=None)
    e = r.sub(cash.reindex(r.index).ffill().fillna(0.0), axis=0).where(close.notna())
    mom = e.rolling(S2.LOOKBACK, min_periods=S2.LOOKBACK).sum()
    vol = e.ewm(com=S2.COM, min_periods=S2.COM).std() * np.sqrt(252)
    return S2._held((np.sign(mom) * S2.VOL_TARGET / vol).where(mom.notna() & vol.notna())), e


def s2_real(w: pd.DataFrame, e: pd.DataFrame, cash: pd.Series, cap: float = S2_GROSS_CAP,
            spread_yr: float = MARGIN_SPREAD_YR) -> pd.DataFrame:
    """S2 as a small margin account could hold it: the registered weights scaled by k = min(1, cap / gross), the
    registered trading and borrow costs on the scaled weights, and margin interest: `spread_yr` over bills on the
    longs above 1 times equity, and the bill rate lost on the shorts (short proceeds earn nothing). `e` is already
    over bills, so only these two lines are added. With no cap and no interest it is `tsmom`'s net (tested)."""
    live = w.notna()
    n = live.sum(axis=1)
    n = n.where(n > 0)
    wf = w.fillna(0.0)
    long_, short = wf.clip(lower=0).sum(axis=1) / n, (-wf.clip(upper=0)).sum(axis=1) / n
    k = (cap / (long_ + short)).clip(upper=1.0).fillna(1.0)
    wk = wf.mul(k, axis=0)
    gross = (wk * e).where(live).sum(axis=1) / n
    bp = pd.Series(DD.SIDE_BP).reindex(w.columns).to_numpy()
    trade = (wk.diff().abs() * bp / 1e4).sum(axis=1) / n
    borrow = (-wk.clip(upper=0)).sum(axis=1) * DD.BORROW_YR / 252 / n
    c = cash.reindex(w.index).ffill().fillna(0.0)
    fin = (k * long_ - 1).clip(lower=0) * spread_yr / 252 + k * short * c
    out = pd.DataFrame({"net": gross - trade - borrow - fin, "lev": k * (long_ + short), "fin": fin, "k": k})
    return out[n.notna()]


# ---------------------------------------------------------------------------------------------------------------------
# P and the ledger
def history() -> pd.Series:
    """S1's seed of the scaling window: its last 126 scored days of 2022 (choosing years only)."""
    h = pd.read_csv(HIST, index_col=0, parse_dates=True)["S1"].dropna()
    return FH.guard(h.to_frame())["S1"].tail(WIN)


def divisor(hist: pd.Series, fwd: pd.Series) -> pd.Series:
    """Standard deviation of the previous 126 scored days (at least 60, yesterday and earlier): the seed, then forward."""
    x = pd.Series(np.r_[hist.to_numpy(float), fwd.to_numpy(float)])
    sd = x.shift(1).rolling(WIN, min_periods=WIN_MIN).std()
    return pd.Series(sd.to_numpy()[len(hist):], index=fwd.index)


def portfolio(led: pd.DataFrame, s2_hist: pd.Series, s2_real_hist: pd.Series | None = None,
              s2_unlev_hist: pd.Series | None = None) -> pd.DataFrame:
    """Adds s1_sc, s2_sc, P, usd to a ledger of s1 / s2 daily returns, usd_micro: the same with S1 at micro-contract
    costs (same divisors; the ETF costs do not change), and usd_real: S1 at micro costs with `s2_real`, which has its
    own divisor. usd_schwab_etf: S1 at ETF costs with `s2_unlev`, which has its own divisor too.
    `s2_hist`, `s2_real_hist`, `s2_unlev_hist`: the daily returns before START (sizing input only)."""
    led = led.copy()
    both = led["s1"].notna() & led["s2"].notna()
    sd = {a: divisor(hist, led.loc[both, a]) for a, hist in (("s1", history()), ("s2", s2_hist.tail(WIN)))}
    led["s1_sc"], led["s2_sc"] = led.loc[both, "s1"] / sd["s1"], led.loc[both, "s2"] / sd["s2"]
    led["P"] = (led["s1_sc"] + led["s2_sc"]) / 2
    led["usd"] = led["P"] * RISK_USD / P_STD
    led["usd_micro"] = (led.loc[both, "s1_micro"] / sd["s1"] + led["s2_sc"]) / 2 * RISK_USD / P_STD
    if s2_real_hist is not None and "s2_real" in led:
        sdr = divisor(s2_real_hist.tail(WIN), led.loc[both, "s2_real"])
        led["usd_real"] = (led.loc[both, "s1_micro"] / sd["s1"] + led.loc[both, "s2_real"] / sdr) / 2 * RISK_USD / P_STD
        for k in ("schwab_emini", "schwab_micro"):
            if f"s1_{k}" in led:
                led[f"usd_{k}"] = (led.loc[both, f"s1_{k}"] / sd["s1"] + led.loc[both, "s2_real"] / sdr) / 2 * RISK_USD / P_STD
    if s2_unlev_hist is not None and "s2_unlev" in led and "s1_schwab_etf" in led:
        sdu = divisor(s2_unlev_hist.tail(WIN), led.loc[both, "s2_unlev"])
        led["usd_schwab_etf"] = (led.loc[both, "s1_schwab_etf"] / sd["s1"] + led.loc[both, "s2_unlev"] / sdu) / 2 * RISK_USD / P_STD
    return led


def ready_days(s2: pd.DataFrame, close: pd.DataFrame, last_bar: dict, now: pd.Timestamp, done: set) -> list:
    """Days from START that can be added: every ETF has its close, the day is over, and each market's stored 1-minute
    bars reach past 16:00 of it."""
    out = []
    for d in s2.index[s2.index >= START]:
        if d in done or close.loc[d, list(DD.UNIVERSE)].isna().any():
            continue
        end = d.tz_localize(NY) + pd.Timedelta(hours=16)
        if now < end + pd.Timedelta(minutes=30) or any(t < end for t in last_bar.values()):
            continue
        out.append(d)
    return out


def _append(path: Path, df: pd.DataFrame) -> None:
    if len(df):
        df.to_csv(path, mode="a", header=not path.exists(), index=False)


def add_days(store: Path, now: pd.Timestamp, refresh: bool = True) -> pd.DataFrame:
    seed(store)
    if refresh:
        update_1m(store, now)
    per, log, last_bar = s1_all(store)
    s2, w, e, close = s2_all(store, refresh)
    cash = (DD.closes((DD.CASH,))[DD.CASH] / 100.0 / 252.0).shift(1)
    real = s2_real(w, e, cash)
    unlev = s2_real(w, e, cash, cap=S2_UNLEV_CAP, spread_yr=0.0)
    led_path = store / "daily.csv"
    old = pd.read_csv(led_path, parse_dates=["date"]) if led_path.exists() else pd.DataFrame(columns=["date"])
    new_days = ready_days(s2, close, last_bar, now, set(pd.DatetimeIndex(old["date"])))
    rows = []
    for d in new_days:
        mk = per[per["date"] == d]
        live = w.loc[d].notna()
        if abs((w.loc[d] * e.loc[d])[live].sum() / live.sum() - s2.at[d, "gross"]) > 1e-12:
            raise RuntimeError(f"S2 book and the registered rule differ on {d.date()}")
        rows.append(dict(date=d, s1=mk["net"].mean() if len(mk) else np.nan, s2=s2.at[d, "net"],
                         s1_micro=mk["net_micro"].mean() if len(mk) else np.nan,
                         s1_schwab_emini=mk["net_schwab_emini"].mean() if len(mk) else np.nan,
                         s1_schwab_micro=mk["net_schwab_micro"].mean() if len(mk) else np.nan,
                         s1_schwab_etf=mk["net_schwab_etf"].mean() if len(mk) else np.nan,
                         s1_markets=len(mk), s1_fills=int(mk["fills"].sum()) if len(mk) else 0,
                         s1_lev=mk["lev"].mean() if len(mk) else np.nan,
                         s1_short_days=int((mk["bars"] < S1.MIN_BARS).sum()) if len(mk) else 0,
                         s2_etfs=int(s2.at[d, "n"]), s2_lev=s2.at[d, "lev"], s2_real=real.at[d, "net"],
                         s2_real_lev=real.at[d, "lev"], s2_fin=real.at[d, "fin"], s2_unlev=unlev.at[d, "net"],
                         s2_unlev_lev=unlev.at[d, "lev"], added=now.strftime("%Y-%m-%d %H:%M")))
        _append(store / "s1_days.csv", mk)
        _append(store / "s1_decisions.csv", log[log["date"] == d])
        book_path = store / "s2_book.csv"
        seen = set(pd.read_csv(book_path)["month"]) if book_path.exists() else set()
        if str(d.to_period("M")) not in seen and live.any():
            book = w.loc[d][live].rename("weight").reset_index().rename(columns={"index": "etf"})
            book.insert(0, "first_logged_day", d.date())
            book.insert(0, "month", str(d.to_period("M")))
            _append(book_path, book)
    led = pd.DataFrame(rows) if not len(old) else (pd.concat([old[BASE], pd.DataFrame(rows)], ignore_index=True) if rows else old)
    if len(led):
        led = portfolio(led.set_index("date"), s2.loc[s2.index < START, "net"], real.loc[real.index < START, "net"],
                        unlev.loc[unlev.index < START, "net"]).reset_index()
        if len(old) and not np.allclose(old["usd"].to_numpy(float), led["usd"].to_numpy(float)[:len(old)], equal_nan=True):
            raise RuntimeError("an earlier ledger row would change: the ledger only grows")
        led.to_csv(led_path, index=False)
    return led


# ---------------------------------------------------------------------------------------------------------------------
# S4, month-end Treasuries (its own ledger, apart from P)
class NYSE(AbstractHolidayCalendar):
    """Scheduled NYSE closures (a Saturday New Year is not observed; Juneteenth from 2022)."""
    rules = [Holiday("New Year", month=1, day=1, observance=sunday_to_monday), USMartinLutherKingJr, USPresidentsDay,
             GoodFriday, USMemorialDay, Holiday("Juneteenth", month=6, day=19, start_date="2022-06-19", observance=nearest_workday),
             Holiday("Independence Day", month=7, day=4, observance=nearest_workday), USLaborDay, USThanksgivingDay,
             Holiday("Christmas", month=12, day=25, observance=nearest_workday)]


def nyse_days(start: pd.Timestamp, end: pd.Timestamp) -> pd.DatetimeIndex:
    """Scheduled NYSE trading days from start to end, both included."""
    return pd.bdate_range(start, end, freq="C", holidays=NYSE().holidays(start - pd.Timedelta(days=7), end + pd.Timedelta(days=7)))


def s4_all(close: pd.Series, cash: pd.Series) -> pd.DataFrame:
    """`month_end` rows of every date of `close`, with the rest of the last month's trading days added from the
    calendar so "the last 3 trading days" is right for the month still running. Past months are not affected."""
    last = close.index[-1]
    ahead = nyse_days(last + pd.Timedelta(days=1), last + pd.offsets.MonthEnd(0))
    return S46.month_end(close.reindex(close.index.append(ahead)), cash)


def add_s4(store: Path, now: pd.Timestamp) -> pd.DataFrame:
    """Append each finished day from START to STORE/s4_daily.csv (only grows). Reads the daily files `add_days` refreshed."""
    DD.RAW = store / "daily"
    close = DD.closes(("IEF",))["IEF"].dropna()
    cash = (DD.closes((DD.CASH,))[DD.CASH] / 100.0 / 252.0).shift(1)
    out = s4_all(close, cash)
    path = store / "s4_daily.csv"
    old = pd.read_csv(path, parse_dates=["date"]) if path.exists() else pd.DataFrame(columns=["date"])
    done = set(pd.DatetimeIndex(old["date"]))
    rows = [dict(date=d, s4=out.at[d, "net"], held=int(out.at[d, "w"]), ief_excess=out.at[d, "e"],
                 usd=out.at[d, "net"] * RISK_USD / S4_STD, added=now.strftime("%Y-%m-%d %H:%M"))
            for d in out.index[out.index >= START]
            if d not in done and now >= d.tz_localize(NY) + pd.Timedelta(hours=16, minutes=30)]
    _append(path, pd.DataFrame(rows))
    return pd.read_csv(path, parse_dates=["date"]) if path.exists() else old


def report_s4(led: pd.DataFrame) -> str:
    out = ["", "## Month-end Treasuries (long IEF over the last 3 trading days of each month), logged apart from P", ""]
    n = len(led)
    if n == 0:
        return "\n".join(out + ["No counted day yet."]) + "\n"
    cum, exp = led["usd"].sum(), S4_SHARPE / np.sqrt(252) * RISK_USD * n
    eq = led["usd"].cumsum()
    out += [f"{n} counted day(s), {int(led['held'].sum())} of them held. Total ${cum:,.0f} at one day's risk = $1,000; "
            f"expected at the choosing-years Sharpe {S4_SHARPE}: ${exp:,.0f}; paper minus expected "
            f"{(cum - exp) / (RISK_USD * np.sqrt(n)):+.2f} standard errors; worst drawdown "
            f"${float((eq - eq.cummax().clip(lower=0)).min()):,.0f}.",
            "It only earns on the held days (about 3 a month), so most days are $0. This rule was not confirmed in its "
            "basket and its sealed years are unread: a lead, not a result."]
    held = led[led["held"] == 1].tail(6)
    if len(held):
        out += ["", "| held day | IEF return over bills | $ |", "|---|---|---|"]
        out += [f"| {r['date'].date()} | {r['ief_excess'] * 100:+.2f}% | {r['usd']:,.0f} |" for _, r in held.iterrows()]
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------------------------------------------------
# report
def report(led: pd.DataFrame, now: pd.Timestamp) -> str:
    out = ["# Paper test of portfolio P1 (intraday momentum + ETF trend), forward from " + str(START.date()), "",
           f"Updated {now.strftime('%Y-%m-%d %H:%M')} New York. Paper only, simulated fills, no orders.", ""]
    x = led.dropna(subset=["usd"]) if len(led) else led
    n = len(x)
    if n == 0:
        out.append(f"No counted day yet ({len(led)} day(s) logged without both sleeves).")
        return "\n".join(out) + "\n"
    cum, cum3 = x["usd"].sum(), x["usd_real"].sum()
    cols = [("usd_schwab_etf", "SCHWAB, ETFs (any account, nothing borrowed)"), ("usd_schwab_micro", "SCHWAB, MICROS (a small account)"), ("usd_schwab_emini", "SCHWAB, E-MINIS (needs whole contracts)"),
            ("usd_real", "micros at a broker that prices them by size"), ("usd", "registered ($5 a side, no margin interest)")]
    eqs = {c: x[c].cumsum() for c, _ in cols}
    dds = {c: float((q - q.cummax().clip(lower=0)).min()) for c, q in eqs.items()}
    eq, eq3 = eqs["usd"], eqs["usd_schwab_micro"]
    out += [f"**{n} counted day(s), {x['date'].iloc[0].date()} to {x['date'].iloc[-1].date()}.** "
            f"Dollars at one day's risk = $1,000. Every one of these days is after April 2024, the end of the sample of "
            f"the paper the intraday rule comes from.", "",
            "**Headline: what Mase's broker charges.** Schwab, all in, a side in E-mini terms: E-minis ES $9.90, NQ and YM "
            "$6.15 ($2.25 commission + $1.40 fees + half the spread, $6.25 on ES and $2.50 on NQ / YM); micros ES $32.45, NQ "
            "and YM $28.70 (ten micros: $22.50 commission + $3.70 fees + the same half spread). At $1k of daily risk the "
            "rule wants about half an E-mini, so a small account can only use micros, and whole E-minis need roughly "
            "$250k or more. The micro and E-mini columns hold the ETF trend sleeve at most 2 times gross with margin "
            "interest (bills + 1.5% on borrowed money, nothing earned on short proceeds).", "",
            "**The ETF column** books the same intraday trades as if made in SPY, QQQ and DIA at Schwab: no commission, half "
            "the quoted spread a side (one cent wide on SPY and QQQ, two on DIA) and 0.22 bp a round trip for the fees on "
            f"the sale, each market at most {ETF_MAX_LEV} times, nothing held overnight. Its ETF trend sleeve is unlevered "
            "(at most 1 times gross, nothing borrowed; Schwab's loan costs 11.825% a year under $25,000). It is the "
            "futures' signal priced at ETF costs; the ETFs' own bars are not read.", "",
            "| | " + " | ".join(name for _, name in cols) + " |", "|---|" + "---|" * len(cols),
            "| total | " + " | ".join(f"${x[c].sum():,.0f}" for c, _ in cols) + " |",
            "| last day | " + " | ".join(f"${x[c].iloc[-1]:,.0f}" for c, _ in cols) + " |",
            "| worst drawdown | " + " | ".join(f"${dds[c]:,.0f}" for c, _ in cols) + " |", "",
            "The audit's backtest of the intraday sleeve alone at Schwab's costs, 12 years: Sharpe 0.41 on E-minis (0.94 in "
            "2019-22) and -1.68 on micros (-0.07 in 2019-22), against 0.64 registered. Expect the micro column to lose. "
            "At ETF costs: 0.67 (1.02 in 2019-22, -0.01 in 2010-13 when a cent was a larger share of the price), about 0.17 at twice the cost.", "",
            "| expectation | expected so far | paper minus expected | in standard errors |", "|---|---|---|---|"]
    for exp_set, tot in ((EXPECT_ETF, x["usd_schwab_etf"].sum()), (EXPECT_REAL, cum3), (EXPECT, cum)):
        for name, sh in exp_set.items():
            exp = sh / np.sqrt(252) * RISK_USD * n
            out.append(f"| {name} | ${exp:,.0f} | ${tot - exp:,.0f} | {(tot - exp) / (RISK_USD * np.sqrt(n)):+.2f} |")
    out += ["", "The ETF-form rows measure the first column against its own backtest on the years already seen (audit part 6). "
            "The real-cost rows measure the fourth column (micros priced by size) against the audit's figures (ETF sleeve not capped); "
            "the last two rows are the registered P against the registered backtests."]
    sd = x["usd_schwab_emini"].std(ddof=1) if n > 1 else np.nan
    out += ["", f"Day-to-day swing so far (Schwab, E-minis): ${sd:,.0f} a day against $1,000 planned"
            + (f"; forward Sharpe {x['usd_schwab_emini'].mean() / sd * np.sqrt(252):.2f} (means little before a year of days)." if n >= 20 else
               " (too few days to mean anything)."),
            f"Sleeves at registered costs: intraday momentum ${(x['s1_sc'] / 2 * RISK_USD / P_STD).sum():,.0f}, "
            f"ETF trend ${(x['s2_sc'] / 2 * RISK_USD / P_STD).sum():,.0f}.",
            f"Intraday momentum: {x['s1_fills'].sum() / x['s1_markets'].sum():.2f} fills a market-day "
            f"(backtest {BACKTEST_FILLS}), mean leverage {x['s1_lev'].mean():.2f}, "
            f"{int(3 * n - x['s1_markets'].sum())} market-day(s) skipped for missing bars, "
            f"{int(x['s1_short_days'].sum())} traded with 370 to 379 minutes (a halt or a small hole; outside the registered test).",
            f"ETF trend: {int(x['s2_etfs'].iloc[-1])} ETFs held, gross leverage {x['s2_lev'].iloc[-1]:.2f} as registered and "
            f"{x['s2_real_lev'].iloc[-1]:.2f} in the real-cost book; margin interest so far {x['s2_fin'].sum() * 1e4:.1f} bp of the book; "
            f"{x['s2_unlev_lev'].iloc[-1]:.2f} in the unlevered book.", ""]
    if len(led) > n:
        out.append(f"{len(led) - n} logged day(s) had only one sleeve (a half day or missing bars) and are not counted.\n")
    out += ["## Last 10 days", "", "| date | intraday, ETFs | intraday, Schwab micros | intraday, Schwab E-minis | ETF trend (unlevered) | ETF trend (real) | P $ ETFs | P $ Schwab micros | P $ Schwab E-minis | P $ registered | total $ ETFs | total $ Schwab micros |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    t = x.assign(cum=eq3, cum_etf=eqs["usd_schwab_etf"]).tail(10)
    for _, r in t.iterrows():
        out.append(f"| {r['date'].date()} | {r['s1_schwab_etf'] * 100:+.2f}% | {r['s1_schwab_micro'] * 100:+.2f}% | {r['s1_schwab_emini'] * 100:+.2f}% | "
                   f"{r['s2_unlev'] * 100:+.3f}% | {r['s2_real'] * 100:+.2f}% | {r['usd_schwab_etf']:,.0f} | "
                   f"{r['usd_schwab_micro']:,.0f} | {r['usd_schwab_emini']:,.0f} | {r['usd']:,.0f} | {r['cum_etf']:,.0f} | {r['cum']:,.0f} |")
    out += ["", "A day's $ is noise: at the registered Sharpe 0.69 the expected day is +$43 against a $1,000 swing, and at the "
            "audit's real-cost Sharpe 0.15 it is +$9. The forward days alone need about 8 years to reach t 2 even at 0.69. What this test can show sooner: the code misbehaving, the fills a day "
            "drifting from the backtest, or the pair failing badly (more than 2 standard errors below expected)."]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--store", default=str(STORE))
    a = ap.parse_args()
    store = Path(a.store)
    store.mkdir(parents=True, exist_ok=True)
    now = pd.Timestamp.now(tz=NY)
    led = add_days(store, now, refresh=not a.no_fetch)
    text = report(led, now) + report_s4(add_s4(store, now))
    (store / "report.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
