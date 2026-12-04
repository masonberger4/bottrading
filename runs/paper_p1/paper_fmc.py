"""Forward paper book of the forum rule FM-C "TQQQ For The Long Term" (runs/profit/PREREG_FM1.md, section FM-C; paper
rules in PREREG_PAPER_FMC.md, written before this code). PAPER ONLY: no order is ever sent, there is no broker code
here. A separate book: not part of P.

    python3 runs/paper_p1/paper_fmc.py             # fetch, decide, add the finished days, print the report
    python3 runs/paper_p1/paper_fmc.py --no-fetch

The tree and the scoring are imported, not copied (`fm_rules.ftlt`, `fm_rules.score`):
  signal    at 15:50 New York: each fund's last 1-minute bar that starts 15:30..15:49 stands in for its close of the
            day (12:30..12:49 on a half day); every earlier day is its daily close. Computed at the evening run from
            Yahoo's stored 1-minute bars; the 15:50 prices are logged once (STORE/snap.csv), the first reading stands.
  fill      at the day's official close; the position earns from the next day (`score`: day d earns the fund decided on
            d-1 and pays for the switch made at the close of d-1).
  ledger    STORE/fmc_daily.csv, only grows: the book's net return over bills and TQQQ's on the same day.
  judged    on alpha over holding TQQQ (regression of the book on TQQQ, both over bills), printed from 60 days on.
Nothing dated before START is printed, saved or scored.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "profit"))
sys.path.insert(0, str(HERE))
import daily_data as DD  # noqa: E402
import fm_rules as FR  # noqa: E402
import forum_data as FD  # noqa: E402
import mf_data as MD  # noqa: E402
import paper_p1 as PP  # noqa: E402

STORE = PP.STORE / "fmc"
START = pd.Timestamp("2026-12-04")                 # first decision day (fixed 2026-12-04 00:50 UTC, before it)
NY = PP.NY
FUNDS = FD.FM_C
BENCH = "TQQQ"
SNAP_MAX_GAP = 0.20                                # a 15:50 price this far from the day's close is refused
ALPHA_MIN_DAYS = 60
LOOK = "the lane's look at 2023-01 to 2026-12-03, after costs: Sharpe 1.04, alpha 13.0% a year (t 0.72), beta 0.84, TQQQ held about 90% of days, about 16 switches a year, drawdown 51%"
SNAP_COLS = ["date", "fund", "price", "bar", "read_at"]
DEC_COLS = ["date", "fund", "written_at", "spy", "spy_sma200", "tqqq", "tqqq_sma20", "rsi_tqqq", "rsi_spxl", "rsi_spy",
            "rsi_sqqq", "rsi_tlt"]


# ---------------------------------------------------------------------------------------------------------------------
# data
def minute_bars(t: str) -> pd.Series:
    """Yahoo's 1-minute closes of the last week (regular session), New York time."""
    res = MD._get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?interval=1m&range=7d")["chart"]["result"][0]
    ts = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert(NY)
    return pd.Series(res["indicators"]["quote"][0]["close"], index=ts, dtype=float)


def snap_of_day(bars: pd.Series, half_day: bool) -> tuple[float, str] | None:
    """(price, bar time) known at 15:50 (12:50 on a half day): the last traded 1-minute bar that starts in the 20
    minutes before it. `bars`: one fund's bars of one day."""
    a, z = ("12:30", "12:49") if half_day else ("15:30", "15:49")
    x = bars.between_time(a, z).dropna()
    if not len(x):
        return None
    return float(x.iloc[-1]), x.index[-1].strftime("%H:%M")


def read_snaps(store: Path) -> pd.DataFrame:
    f = store / "snap.csv"
    return pd.read_csv(f, parse_dates=["date"]) if f.exists() else pd.DataFrame(columns=SNAP_COLS)


def update_snaps(store: Path, now: pd.Timestamp, bars: dict | None = None) -> pd.DataFrame:
    """Log each fund's 15:50 price of every day from START whose 15:50 has passed and that is not logged yet."""
    old = read_snaps(store)
    have = set(zip(old["date"], old["fund"]))
    if bars is None:
        bars = {}
        for t in FUNDS:
            try:
                bars[t] = minute_bars(t)
            except Exception:
                pass
            time.sleep(0.3)
    spy = bars.get("SPY")
    rows = []
    if spy is not None:
        for d, g in spy.groupby(spy.index.normalize()):
            day = d.tz_localize(None)
            half = not len(g.between_time("13:30", "15:59").dropna())
            if day < START or now < d + pd.Timedelta(hours=12 if half else 15, minutes=50):
                continue
            for t in FUNDS:
                if (day, t) in have or t not in bars:
                    continue
                s = snap_of_day(bars[t][bars[t].index.normalize() == d], half)
                if s is not None:
                    rows.append(dict(date=day.date(), fund=t, price=s[0], bar=s[1], read_at=now.strftime("%Y-%m-%d %H:%M")))
    PP._append(store / "snap.csv", pd.DataFrame(rows, columns=SNAP_COLS))
    return read_snaps(store)


def daily(store: Path, fetch: bool) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """(closes, total returns, daily bill rate) from the book's own copy of the daily files."""
    FD.RAW = store / "daily"
    if fetch:
        FD.download(FUNDS)
    if (PP.STORE / "daily" / "_IRX.csv").exists():
        DD.RAW = PP.STORE / "daily"
    return FD.closes(FUNDS), FD.total_returns(FUNDS), FD.cash_all()


# ---------------------------------------------------------------------------------------------------------------------
# decisions
def read_decisions(store: Path) -> pd.DataFrame:
    f = store / "decisions.csv"
    return pd.read_csv(f, parse_dates=["date"]) if f.exists() else pd.DataFrame(columns=DEC_COLS)


def frame_at_1550(close: pd.DataFrame, day: pd.Timestamp, snap: pd.Series) -> pd.DataFrame:
    """The daily closes before `day` with the 15:50 prices as the row of `day`."""
    c = close[close.index < day].copy()
    c.loc[day] = snap.reindex(c.columns).to_numpy(float)
    return c


def decide_day(close: pd.DataFrame, day: pd.Timestamp, snap: pd.Series) -> dict | None:
    """The fund `ftlt` holds after `day` when the day's closes are the 15:50 prices; None if a price is missing or
    refused (more than 20% from the day's daily close, where that close is already stored)."""
    if snap.reindex(FUNDS).isna().any():
        return None
    if day in close.index:
        gap = (snap.reindex(FUNDS) / close.loc[day, list(FUNDS)] - 1).abs()
        if (gap > SNAP_MAX_GAP).any():
            return None
    c = frame_at_1550(close, day, snap)
    choice = FR.ftlt(c)
    if day not in choice.index:
        return None
    r = {t: FR.rsi(c[t].dropna(), 10).iloc[-1] for t in ("TQQQ", "SPXL", "SPY", "SQQQ", "TLT")}
    return dict(date=day.date(), fund=choice.loc[day], spy=c["SPY"].iloc[-1], spy_sma200=c["SPY"].rolling(200).mean().iloc[-1],
                tqqq=c["TQQQ"].iloc[-1], tqqq_sma20=c["TQQQ"].rolling(20).mean().iloc[-1], rsi_tqqq=r["TQQQ"],
                rsi_spxl=r["SPXL"], rsi_spy=r["SPY"], rsi_sqqq=r["SQQQ"], rsi_tlt=r["TLT"])


def write_decisions(store: Path, close: pd.DataFrame, snaps: pd.DataFrame, now: pd.Timestamp) -> pd.DataFrame:
    """One decision a day, in date order, written once; a day with a missing price gets none, and none is written
    for a day once a later day is decided or already in the ledger (the fund held stood, and stays so)."""
    old = read_decisions(store)
    done = set(old["date"])
    led = store / "fmc_daily.csv"
    floor = pd.read_csv(led, parse_dates=["date"])["date"].max() if led.exists() else START
    rows = []
    for day, g in snaps.groupby("date"):
        if day in done or day < START or day < floor or (len(old) and day < old["date"].max()):
            continue
        d = decide_day(close, day, g.drop_duplicates("fund").set_index("fund")["price"])
        if d is not None:
            rows.append({**d, "written_at": now.strftime("%Y-%m-%d %H:%M")})
    PP._append(store / "decisions.csv", pd.DataFrame(rows, columns=DEC_COLS))
    return read_decisions(store)


# ---------------------------------------------------------------------------------------------------------------------
# ledger
def book(dec: pd.DataFrame, ret: pd.DataFrame, cash: pd.Series) -> pd.DataFrame:
    """`fm_rules.score` of the decision log on the trading days from the first decision: a day without a decision
    keeps the fund held. Columns net, gross, cost, held (the fund that earned the day), bench (TQQQ over bills)."""
    cal = ret.index[ret.index >= dec["date"].min()]
    choice = dec.set_index("date")["fund"].reindex(cal).ffill()
    w = FR.weights_from_choice(choice).reindex(columns=list(FUNDS), fill_value=0.0)
    sc = FR.score(w, ret, cash, FD.SIDE_BP)
    sc["held"] = choice.shift(1).reindex(sc.index)
    sc["bench"] = ret[BENCH].reindex(sc.index) - cash.reindex(sc.index).ffill().fillna(0.0)
    return sc.dropna(subset=["held"])


def add_days(store: Path, dec: pd.DataFrame, ret: pd.DataFrame, cash: pd.Series, now: pd.Timestamp) -> pd.DataFrame:
    path = store / "fmc_daily.csv"
    old = pd.read_csv(path, parse_dates=["date"]) if path.exists() else pd.DataFrame(columns=["date"])
    if not len(dec):
        return old
    today = now.tz_localize(None).normalize()
    closed = lambda d: d < today or now >= d.tz_localize(NY) + pd.Timedelta(hours=16, minutes=10)   # noqa: E731
    bk = book(dec, ret, cash)
    bk = bk[[closed(d) and ret.loc[d, list(FUNDS)].notna().all() for d in bk.index]]
    new = bk[~bk.index.isin(set(old["date"]))]
    if len(old) and len(new) and new.index.min() <= old["date"].max():
        raise RuntimeError("a day before the last FM-C ledger day would be added: the ledger only grows")
    rows = [dict(date=d.date(), held=r["held"], net=r["net"], gross=r["gross"], cost=r["cost"], bench=r["bench"],
                 added=now.strftime("%Y-%m-%d %H:%M")) for d, r in new.iterrows()]
    PP._append(path, pd.DataFrame(rows))
    return pd.read_csv(path, parse_dates=["date"]) if path.exists() else old


def alpha(y: pd.Series, x: pd.Series) -> dict:
    """Ordinary regression of y on x: alpha a year, its t, beta."""
    X = np.c_[np.ones(len(x)), x.to_numpy(float)]
    b, *_ = np.linalg.lstsq(X, y.to_numpy(float), rcond=None)
    res = y.to_numpy(float) - X @ b
    cov = res.var(ddof=2) * np.linalg.inv(X.T @ X)
    return dict(alpha_yr=b[0] * 252, t=b[0] / np.sqrt(cov[0, 0]), beta=b[1])


def report(store: Path, led: pd.DataFrame, dec: pd.DataFrame, close: pd.DataFrame, snaps: pd.DataFrame, now: pd.Timestamp,
           ret: pd.DataFrame | None = None, cash: pd.Series | None = None) -> str:
    out = ["", "## TQQQ For The Long Term (forum rule FM-C), a separate book, not part of P", ""]
    if not len(dec):
        return "\n".join(out + [f"No decision yet (the first is at 15:50 New York on {START.date()}; 15:50 prices logged for "
                                f"{snaps['date'].nunique()} day(s))."]) + "\n"
    last = dec.iloc[-1]
    days = close.index[(close.index >= dec["date"].min()) & (close.index <= dec["date"].max())]
    hind = FR.ftlt(close).reindex(dec["date"])
    differ = int(((hind.to_numpy() != dec["fund"].to_numpy()) & hind.notna().to_numpy()).sum())
    switches = int((dec["fund"] != dec["fund"].shift(1)).iloc[1:].sum())
    out.append(f"Last decision: {last['fund']} at 15:50 on {last['date'].date()} (written {last['written_at']} New York), held from "
               f"that day's close. Decisions: {len(dec)} on {len(days)} trading day(s), {len(days) - len(dec)} day(s) without one; "
               f"{switches} switch(es); the 15:50 decision differs from the one the actual close gives on {differ} day(s).")
    n = len(led)
    if not n:
        out.append("Ledger: no day yet (a decision earns from the next trading day).")
    else:
        tot, bench = (1 + led["net"]).prod() - 1, (1 + led["bench"]).prod() - 1
        share = led["held"].value_counts(normalize=True)
        out.append(f"Ledger: {n} day(s) to {led['date'].iloc[-1].date()}. The book {tot * 100:+.2f}% over bills after costs, holding "
                   f"TQQQ {bench * 100:+.2f}% over the same days (difference {100 * (tot - bench):+.2f} points). Days by fund: "
                   + ", ".join(f"{k} {v * 100:.0f}%" for k, v in share.items()) + ".")
        moved = 0
        if ret is not None:
            re = book(dec, ret, cash)["net"].reindex(led["date"])
            moved = int((np.abs(re.to_numpy(float) - led["net"].to_numpy(float)) > 5e-4).sum())
        if moved:
            out.append(f"{moved} ledger day(s) would now score more than 5 bp differently (Yahoo revised a price or a "
                       f"payout); the ledger keeps what was written.")
        if n >= ALPHA_MIN_DAYS:
            a = alpha(led["net"], led["bench"])
            out.append(f"JUDGED ON ALPHA OVER HOLDING TQQQ: {a['alpha_yr'] * 100:+.1f}% a year, t {a['t']:.2f}, beta {a['beta']:.2f}.")
        else:
            out.append(f"Alpha over holding TQQQ (what this book is judged on) is printed from {ALPHA_MIN_DAYS} days on.")
    out.append(f"Compare with {LOOK}. At that alpha t reaches 1 only after about eight years: this book checks the running of "
               f"the rule and whether the overlay loses to TQQQ, not the alpha. It is a 3x Nasdaq position: expect swings of 4% a day.")
    return "\n".join(out) + "\n"


def run_all(store: Path, now: pd.Timestamp, fetch: bool = True) -> str:
    store.mkdir(parents=True, exist_ok=True)
    close, ret, cash = daily(store, fetch)
    snaps = update_snaps(store, now) if fetch else read_snaps(store)
    dec = write_decisions(store, close, snaps, now)
    led = add_days(store, dec, ret, cash, now)
    text = report(store, led, dec, close, snaps, now, ret, cash)
    (store / "report_fmc.md").write_text(text)
    return text


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--store", default=str(STORE))
    a = ap.parse_args()
    print(run_all(Path(a.store), pd.Timestamp.now(tz=NY), fetch=not a.no_fetch))


if __name__ == "__main__":
    main()
