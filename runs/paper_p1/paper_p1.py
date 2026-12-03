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
BACKTEST_FILLS = 1.76                                                # S1 fills a market-day, registered run
BASE = ["date", "s1", "s2", "s1_2x", "s2_2x", "s1_markets", "s1_fills", "s1_lev", "s2_etfs", "s2_lev", "added"]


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


def s1_market(df: pd.DataFrame, sym: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(per-day rows, decision log, day quality) of one market from its 1-minute front-contract bars (`feed.front`)."""
    m = S1.day_matrix(df)
    cb = FH.cost_bp(sym, m["open"][:, 0])
    sim = S1.simulate(m, cb)
    sim["net_2x"] = S1.simulate(m, cb, cost_mult=2.0)["net"]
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
    out["net_2x"] = S2.tsmom(close, cash, DD.SIDE_BP, DD.BORROW_YR, cost_mult=2.0)["net"]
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


def portfolio(led: pd.DataFrame, s2_hist: pd.Series) -> pd.DataFrame:
    """Adds s1_sc, s2_sc, P, usd (and the twice-the-costs versions, same divisors) to a ledger of s1 / s2 daily returns.
    `s2_hist`: S2's daily returns before START (sizing input only)."""
    led = led.copy()
    both = led["s1"].notna() & led["s2"].notna()
    for a, hist in (("s1", history()), ("s2", s2_hist.tail(WIN))):
        sd = divisor(hist, led.loc[both, a])
        led[f"{a}_sc"] = led.loc[both, a] / sd
        led[f"{a}_sc_2x"] = led.loc[both, f"{a}_2x"] / sd
    led["P"] = (led["s1_sc"] + led["s2_sc"]) / 2
    led["usd"] = led["P"] * RISK_USD / P_STD
    led["usd_2x"] = (led["s1_sc_2x"] + led["s2_sc_2x"]) / 2 * RISK_USD / P_STD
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
                         s1_2x=mk["net_2x"].mean() if len(mk) else np.nan, s2_2x=s2.at[d, "net_2x"],
                         s1_markets=len(mk), s1_fills=int(mk["fills"].sum()) if len(mk) else 0,
                         s1_lev=mk["lev"].mean() if len(mk) else np.nan,
                         s2_etfs=int(s2.at[d, "n"]), s2_lev=s2.at[d, "lev"], added=now.strftime("%Y-%m-%d %H:%M")))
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
        led = portfolio(led.set_index("date"), s2.loc[s2.index < START, "net"]).reset_index()
        if len(old) and not np.allclose(old["usd"].to_numpy(float), led["usd"].to_numpy(float)[:len(old)], equal_nan=True):
            raise RuntimeError("an earlier ledger row would change: the ledger only grows")
        led.to_csv(led_path, index=False)
    return led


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
    cum, cum2 = x["usd"].sum(), x["usd_2x"].sum()
    eq = x["usd"].cumsum()
    dd = float((eq - eq.cummax().clip(lower=0)).min())
    out += [f"**{n} counted day(s), {x['date'].iloc[0].date()} to {x['date'].iloc[-1].date()}.** "
            f"Dollars at one day's risk = $1,000.", "",
            "| | paper | at twice the costs |", "|---|---|---|",
            f"| total | ${cum:,.0f} | ${cum2:,.0f} |",
            f"| last day | ${x['usd'].iloc[-1]:,.0f} | ${x['usd_2x'].iloc[-1]:,.0f} |",
            f"| worst drawdown | ${dd:,.0f} | |", "",
            "| expectation | expected so far | paper minus expected | in standard errors |", "|---|---|---|---|"]
    for name, sh in EXPECT.items():
        exp = sh / np.sqrt(252) * RISK_USD * n
        out.append(f"| {name} | ${exp:,.0f} | ${cum - exp:,.0f} | {(cum - exp) / (RISK_USD * np.sqrt(n)):+.2f} |")
    sd = x["usd"].std(ddof=1) if n > 1 else np.nan
    out += ["", f"Day-to-day swing so far: ${sd:,.0f} a day against $1,000 planned"
            + (f"; forward Sharpe {x['usd'].mean() / sd * np.sqrt(252):.2f} (means little before a year of days)." if n >= 20 else
               " (too few days to mean anything)."),
            f"Sleeves: intraday momentum ${(x['s1_sc'] / 2 * RISK_USD / P_STD).sum():,.0f}, "
            f"ETF trend ${(x['s2_sc'] / 2 * RISK_USD / P_STD).sum():,.0f}.",
            f"Intraday momentum: {x['s1_fills'].sum() / x['s1_markets'].sum():.2f} fills a market-day "
            f"(backtest {BACKTEST_FILLS}), mean leverage {x['s1_lev'].mean():.2f}, "
            f"{int(3 * n - x['s1_markets'].sum())} market-day(s) skipped for missing bars.",
            f"ETF trend: {int(x['s2_etfs'].iloc[-1])} ETFs held, gross leverage {x['s2_lev'].iloc[-1]:.2f} per ETF on average.", ""]
    if len(led) > n:
        out.append(f"{len(led) - n} logged day(s) had only one sleeve (a half day or missing bars) and are not counted.\n")
    out += ["## Last 10 days", "", "| date | intraday momentum | ETF trend | P $ | P $ at twice the costs | total $ |", "|---|---|---|---|---|---|"]
    t = x.assign(cum=eq).tail(10)
    for _, r in t.iterrows():
        out.append(f"| {r['date'].date()} | {r['s1'] * 100:+.2f}% | {r['s2'] * 100:+.2f}% | {r['usd']:,.0f} | {r['usd_2x']:,.0f} | {r['cum']:,.0f} |")
    out += ["", "A day's $ is noise: at Sharpe 0.69 the expected day is +$43 against a $1,000 swing. The forward days alone "
            "need about 8 years to reach t 2. What this test can show sooner: the code misbehaving, the fills a day "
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
    text = report(led, now)
    (store / "report.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
