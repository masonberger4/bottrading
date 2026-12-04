"""Forward paper record of intraday momentum on the ETFs' OWN bars, "S1E" (paper rules in PREREG_PAPER_S1E.md, written
before this code and before any ETF minute bar was fetched). PAPER ONLY: no order is ever sent, there is no broker code
here. A separate book: not part of P, not a counted try, no pass rule.

    python3 runs/paper_p1/paper_s1e.py             # fetch, add the finished days, print the report
    python3 runs/paper_p1/paper_s1e.py --no-fetch

The rule is PREREG_P1.md section S1, imported, not copied (`s1_noise.day_matrix`, `simulate`; the decision log by
`paper_p1.trace`, checked against `simulate` every day), on Yahoo's 1-minute bars of SPY, QQQ and DIA:
  bars      STORE/raw/<ETF>_1m.parquet, regular session only, appended to: a stored bar keeps its first reading.
  dividends STORE/divs.csv, read from Yahoo each evening, logged once. Every bar before an ex-date is lowered by the
            dividend (the back-adjustment the futures get at a roll), so the previous close and the 14 daily returns
            do not see the ex-dividend drop as a move.
  costs     no commission; half the quoted spread a side (one cent wide on SPY and QQQ, two on DIA) on the day's
            09:30 open; 0.22 bp a round trip for the fees on the sale. Each ETF at most 3.33 times.
  ledger    STORE/s1e_daily.csv, only grows: the mean over the ETFs tradable that day, and dollars in a $136,363
            account (the account whose day swings $1,000 in audit addendum 2's ETF form on 2019-22).
  beside it the futures book's `s1_schwab_etf` of the same day (the futures' signal at ETF costs) and the market-days
            on which the two made different trades.
Nothing dated before START is written to a ledger, printed or scored; the bars before START are the rule's warm-up.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paper_p1 as PP  # noqa: E402
from paper_p1 import S1, feed  # noqa: E402

STORE = PP.STORE / "etf"
START = pd.Timestamp("2026-12-04")                 # first counted day (PREREG_PAPER_S1E.md, "Day one")
NY = PP.NY
ETFS = ("SPY", "QQQ", "DIA")
SYM_OF = {"SPY": "ES", "QQQ": "NQ", "DIA": "YM"}   # the futures market of the same index, for the comparison
ACCOUNT_USD = 136363.0                             # a6_result.json: the account whose S1 day swings $1,000 (ETF form, 2019-22)
EXPECT = {"12 seen years, futures' signal at ETF costs (Sharpe 0.67)": 0.67, "2019-22 (Sharpe 1.02)": 1.02}
DIV_COLS = ["etf", "ex_date", "amount", "read_at", "late"]


# ---------------------------------------------------------------------------------------------------------------------
# data
def _yahoo(t: str, q: dict) -> dict:
    for k in range(4):
        try:
            r = requests.get(feed.URL.format(t=t), params=q, headers=feed.UA, timeout=30)
            if r.status_code == 200:
                return (r.json()["chart"]["result"] or [{}])[0]
        except requests.RequestException:
            pass
        time.sleep(2 ** k)
    raise RuntimeError(f"Yahoo fetch failed for {t}")


def fetch_bars(t: str, p1: int, p2: int) -> pd.DataFrame:
    """Yahoo's 1-minute bars of the REGULAR session only (no pre- or post-market bar: on a half day the afternoon's
    post-market bars would otherwise pass for session minutes)."""
    res = _yahoo(t, {"interval": "1m", "includePrePost": "false", "period1": p1, "period2": p2})
    if "timestamp" not in res:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    q0 = res["indicators"]["quote"][0]
    df = pd.DataFrame({k: q0[k] for k in ("open", "high", "low", "close", "volume")},
                      index=pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert(NY))
    df = df.dropna(subset=["open", "high", "low", "close"])
    df = df[df.index.second == 0]                                    # the last row can be a live quote, not a bar
    return df[~df.index.duplicated(keep="last")].sort_index()


def fetch_events(t: str) -> tuple[list[tuple[pd.Timestamp, float]], list[pd.Timestamp]]:
    """Yahoo's dividends (ex-date, amount a share) and split dates of the last three months."""
    ev = _yahoo(t, {"interval": "1d", "range": "3mo", "events": "div,splits"}).get("events", {})
    day = lambda s: pd.Timestamp(int(s), unit="s", tz="UTC").tz_convert(NY).tz_localize(None).normalize()  # noqa: E731
    divs = [(day(v["date"]), float(v["amount"])) for v in ev.get("dividends", {}).values()]
    return sorted(divs), sorted(day(v["date"]) for v in ev.get("splits", {}).values())


def regular(df: pd.DataFrame) -> pd.DataFrame:
    mod = np.asarray(df.index.hour * 60 + df.index.minute) - 570
    return df[(mod >= 0) & (mod < S1.N_MIN)]


def update_bars(store: Path, now: pd.Timestamp) -> dict:
    """Append Yahoo's new regular-session 1-minute bars (never the bar still forming). A bar already stored keeps its
    first reading. Reaches back to two days before the last stored bar, at most 29.5 days (Yahoo keeps about 30)."""
    raw = store / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    got = {}
    for t in ETFS:
        path = raw / f"{t}_1m.parquet"
        old = pd.read_parquet(path) if path.exists() else None
        a = now - pd.Timedelta(days=29, hours=12)
        if old is not None and len(old):
            a = max(a, old.index[-1] - pd.Timedelta(days=2))
        parts = []
        while a < now:
            b = min(now, a + pd.Timedelta(days=7))
            parts.append(fetch_bars(t, int(a.timestamp()), int(b.timestamp())))
            a = b
        parts = [f for f in parts if len(f)]
        if not parts:
            continue
        new = regular(pd.concat(parts))
        new = new[new.index + pd.Timedelta(minutes=1) <= now]
        new = new[~new.index.duplicated(keep="first")]
        if old is not None:
            new = pd.concat([old, new[~new.index.isin(old.index)]])
        new = new.sort_index()
        new.to_parquet(path)
        got[t] = (len(new), str(new.index[-1]))
    return got


def read_divs(store: Path) -> pd.DataFrame:
    p = store / "divs.csv"
    return pd.read_csv(p, parse_dates=["ex_date"]) if p.exists() else pd.DataFrame(columns=DIV_COLS)


def update_divs(store: Path, now: pd.Timestamp, done: set) -> pd.DataFrame:
    """Log each new dividend once. `late` = its ex-date's row was already in the ledger (that row is not rewritten).
    A split inside the stored bars stops the run."""
    old = read_divs(store)
    seen = {(r["etf"], r["ex_date"]) for _, r in old.iterrows()}
    rows = []
    for t in ETFS:
        divs, splits = fetch_events(t)
        path = store / "raw" / f"{t}_1m.parquet"
        first = pd.read_parquet(path).index[0].tz_localize(None).normalize() if path.exists() else START
        bad = [s for s in splits if s >= first]
        if bad:
            raise RuntimeError(f"{t} split on {bad[0].date()} inside the stored bars: not handled, the record stops")
        rows += [dict(etf=t, ex_date=d, amount=a, read_at=now.strftime("%Y-%m-%d %H:%M"), late=int(d in done))
                 for d, a in divs if (t, d) not in seen and d >= first]
    if rows:
        PP._append(store / "divs.csv", pd.DataFrame(rows)[DIV_COLS])
    return read_divs(store)


def bars_adj(store: Path, t: str, divs: pd.DataFrame) -> pd.DataFrame:
    """The stored bars of `t`, every bar before an ex-date lowered by the dividend. `adj` = adjusted minus traded
    price, as `s1_noise.day_matrix` reads it."""
    df = pd.read_parquet(store / "raw" / f"{t}_1m.parquet")
    day = df.index.tz_localize(None).normalize()
    adj = np.zeros(len(df))
    for _, r in divs[divs["etf"] == t].iterrows():
        adj -= np.where(day < r["ex_date"], float(r["amount"]), 0.0)
    out = df[["open", "high", "low", "close"]].add(adj, axis=0)
    out["volume"], out["adj"] = df["volume"].fillna(0.0), adj
    return out


# ---------------------------------------------------------------------------------------------------------------------
# the rule on one ETF
def market(df: pd.DataFrame, t: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(one row a scored day, the decision log) of one ETF from its adjusted 1-minute bars."""
    keep = S1.MIN_BARS
    S1.MIN_BARS = PP.PAPER_MIN_BARS
    try:
        m = S1.day_matrix(df)
    finally:
        S1.MIN_BARS = keep
    px = m["open"][:, 0]
    cb = PP.ETF_SPREAD_CENTS[SYM_OF[t]] / 100.0 / px * 1e4 + PP.ETF_SALE_FEE_BP          # a round trip, bp of the own price
    sim = S1.simulate(m, cb)
    k = np.minimum(sim["lev"], PP.ETF_MAX_LEV) / sim["lev"]
    sim["lev_rule"] = sim["lev"]
    for c in ("net", "gross", "cost", "lev"):
        sim[c] = sim[c] * k
    days = pd.DatetimeIndex(m["days"])
    mod = np.asarray(df.index.hour * 60 + df.index.minute) - 570
    reg = df.index[(mod >= 0) & (mod < S1.N_MIN)]
    sim["bars"] = pd.Series(reg.tz_localize(None).normalize()).value_counts().reindex(sim.index).to_numpy()
    sim["open"] = pd.Series(px, index=days).reindex(sim.index).to_numpy()
    idx_ok = np.flatnonzero(m["ok"])
    log, last = [], []
    for d in sim.index:
        i = int(np.flatnonzero(days == d)[0])
        j = int(np.flatnonzero(idx_ok == i)[0])
        rows, gross, fills = PP.trace(m, i, idx_ok[j - S1.LOOK:j])
        if fills != sim.at[d, "fills"] or abs(sim.at[d, "lev"] * gross - sim.at[d, "gross"]) > 1e-12:
            raise RuntimeError(f"decision log and the registered rule differ on {t} {d.date()}")
        log += [dict(date=d, etf=t, **r) for r in rows]
        last.append(rows[-1]["pos_before"] if rows and rows[-1]["time"] == "16:00" else 0)
    sim["last_pos"] = last
    return sim, pd.DataFrame(log)


# ---------------------------------------------------------------------------------------------------------------------
# the ledger
def add_days(store: Path, now: pd.Timestamp, fetch: bool = True) -> pd.DataFrame:
    led_path = store / "s1e_daily.csv"
    old = pd.read_csv(led_path, parse_dates=["date"]) if led_path.exists() else pd.DataFrame(columns=["date"])
    done = set(pd.DatetimeIndex(old["date"]))
    if fetch:
        update_bars(store, now)
        divs = update_divs(store, now, done)
    else:
        divs = read_divs(store)
    per, logs, last_bar = {}, {}, {}
    for t in ETFS:
        df = bars_adj(store, t, divs)
        last_bar[t] = df.index[-1]
        per[t], logs[t] = market(df, t)
    days = sorted(set().union(*[set(x.index) for x in per.values()]))
    rows = []
    for d in days:
        end = d.tz_localize(NY) + pd.Timedelta(hours=15, minutes=59)
        if d < START or d in done or now < d.tz_localize(NY) + pd.Timedelta(hours=16, minutes=30) or any(x < end for x in last_bar.values()):
            continue
        mk = pd.concat([per[t].loc[[d]].assign(etf=t) for t in ETFS if d in per[t].index]).reset_index()
        mk = mk[["date", "etf", "net", "gross", "cost", "fills", "lev", "lev_rule", "bars", "open", "last_pos"]]
        net = float(mk["net"].mean())
        rows.append(dict(date=d, s1e=net, etfs=len(mk), fills=int(mk["fills"].sum()), lev=float(mk["lev"].mean()),
                         usd=net * ACCOUNT_USD, added=now.strftime("%Y-%m-%d %H:%M")))
        PP._append(store / "s1e_days.csv", mk)
        PP._append(store / "s1e_decisions.csv", pd.concat([logs[t][logs[t]["date"] == d] for t in ETFS if len(logs[t])]))
    PP._append(led_path, pd.DataFrame(rows))
    return pd.read_csv(led_path, parse_dates=["date"]) if led_path.exists() else old


def compare(store: Path, led: pd.DataFrame, p_store: Path) -> dict | None:
    """The same days in the futures book: its `s1_schwab_etf`, and the market-days with different trades."""
    if not (p_store / "daily.csv").exists() or not len(led):
        return None
    fut = pd.read_csv(p_store / "daily.csv", parse_dates=["date"]).set_index("date")
    if "s1_schwab_etf" not in fut:
        return None
    both = led.set_index("date")[["s1e"]].join(fut["s1_schwab_etf"], how="inner").dropna()
    if not len(both):
        return None
    out = dict(days=len(both), own=float(both["s1e"].sum()), fut=float(both["s1_schwab_etf"].sum()),
               corr=float(both["s1e"].corr(both["s1_schwab_etf"])) if len(both) >= 10 else None, market_days=0, differ=0)
    if (p_store / "s1_days.csv").exists() and (store / "s1e_days.csv").exists():
        e = pd.read_csv(store / "s1e_days.csv", parse_dates=["date"])
        e["sym"] = e["etf"].map(SYM_OF)
        f = pd.read_csv(p_store / "s1_days.csv", parse_dates=["date"])[["date", "sym", "fills"]]
        dec = pd.read_csv(p_store / "s1_decisions.csv", parse_dates=["date"]) if (p_store / "s1_decisions.csv").exists() else None
        lp = (dec[dec["time"] == "16:00"].set_index(["date", "sym"])["pos_before"] if dec is not None and len(dec)
              else pd.Series(dtype=float))
        j = e.merge(f, on=["date", "sym"], suffixes=("", "_fut"))
        j["last_fut"] = [lp.get((d, s), 0) for d, s in zip(j["date"], j["sym"])]
        out["market_days"] = len(j)
        out["differ"] = int(((j["fills"] != j["fills_fut"]) | (j["last_pos"] != j["last_fut"])).sum())
    return out


def report(store: Path, led: pd.DataFrame, now: pd.Timestamp, p_store: Path | None = None) -> str:
    out = ["", "## Intraday momentum on the ETFs' own bars (SPY, QQQ, DIA), a separate record, not part of P", ""]
    n = len(led)
    stored = {}
    for t in ETFS:
        p = store / "raw" / f"{t}_1m.parquet"
        if p.exists():
            d = pd.read_parquet(p).index.tz_localize(None).normalize()
            stored[t] = int(pd.Series(d[d < START]).nunique())
    if n == 0:
        out.append(f"No counted day yet (the first is {START.date()}). Days of bars stored before it, used only as the rule's "
                   f"warm-up: " + ", ".join(f"{t} {k}" for t, k in stored.items()) + " (the rule needs 14 full days).")
        return "\n".join(out) + "\n"
    cum = led["usd"].sum()
    eq = led["usd"].cumsum()
    out += [f"**{n} counted day(s), {led['date'].iloc[0].date()} to {led['date'].iloc[-1].date()}.** The registered intraday rule run on the "
            f"ETFs' own 1-minute bars, at Schwab's ETF costs, each ETF at most {PP.ETF_MAX_LEV} times. Total "
            f"{led['s1e'].sum() * 100:+.2f}% of the account, ${cum:,.0f} in a ${ACCOUNT_USD:,.0f} account (the size at which the "
            f"backtest's day swings $1,000); last day ${led['usd'].iloc[-1]:,.0f}; worst drawdown "
            f"${float((eq - eq.cummax().clip(lower=0)).min()):,.0f}.",
            f"{led['fills'].sum() / led['etfs'].sum():.2f} fills a market-day (backtest {PP.BACKTEST_FILLS}), mean leverage "
            f"{led['lev'].mean():.2f}, {int(len(ETFS) * n - led['etfs'].sum())} market-day(s) not traded for missing bars.", ""]
    c = compare(store, led, p_store or PP.STORE)
    if c:
        out.append(f"Against the futures' signal at the same ETF costs (P's `s1_schwab_etf`), {c['days']} shared day(s): own bars "
                   f"{c['own'] * 100:+.2f}%, futures' signal {c['fut'] * 100:+.2f}%, difference {(c['own'] - c['fut']) * 100:+.2f}%"
                   + (f", correlation of the daily returns {c['corr']:.2f}" if c["corr"] is not None else "")
                   + (f". Different trades (another number of fills or another last position) on {c['differ']} of "
                      f"{c['market_days']} market-days." if c["market_days"] else "."))
    divs = read_divs(store)
    divs = divs[divs["ex_date"] >= START] if len(divs) else divs
    if len(divs):
        out.append(f"Dividends since the start: {len(divs)} ({int(divs['late'].sum())} posted by Yahoo after its ex-date's row was written).")
    out += ["", "| expectation (years already seen, futures bars) | expected so far | record minus expected | in standard errors |", "|---|---|---|---|"]
    for name, sh in EXPECT.items():
        exp = sh / np.sqrt(252) * 1000.0 * n
        out.append(f"| {name} | ${exp:,.0f} | ${cum - exp:,.0f} | {(cum - exp) / (1000.0 * np.sqrt(n)):+.2f} |")
    out += ["", "A record, not a test: no pass rule and not a counted try. At Sharpe 0.67 the forward days need about nine "
            "years to reach t 2. What it shows sooner is whether the ETFs' own bars trade like the futures."]
    return "\n".join(out) + "\n"


def run_all(store: Path, now: pd.Timestamp, fetch: bool = True) -> str:
    store.mkdir(parents=True, exist_ok=True)
    return report(store, add_days(store, now, fetch), now)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--store", default=str(STORE))
    a = ap.parse_args()
    print(run_all(Path(a.store), pd.Timestamp.now(tz=NY), fetch=not a.no_fetch))


if __name__ == "__main__":
    main()
