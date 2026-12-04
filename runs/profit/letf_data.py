"""Profit lane, leveraged-fund rebalancing (PREREG_L1.md): the fund table, the size proxy, and THE LOADER.

Sources (all free; standing rule 4):
  * Fund list: the Alpaca asset list already on the shared drive (written by the opening-breakout thread; this module
    never touches the key). A fund is a single-stock geared fund when its name carries a multiple (2X, 1X Bear,
    ProShares Ultra ...) and exactly one ticker of another listed common stock; funds named after the company
    instead of the ticker are mapped by hand (HAND, 11 funds).
  * Daily close and volume of every fund and every underlying stock: Yahoo's chart endpoint (cef_data._chart). INPUT
    ONLY: the fund's dollar volume is the size proxy, the stock's dollar volume is the normaliser. The Yahoo files
    carry no open, so no close-to-open return can be formed from them.
  * 5-minute bars and daily bars (split-adjusted, SIP) of the underlying stocks: downloaded by the opening-breakout
    thread with its Alpaca key into ROOT/alpaca/ (bars5_<SYM>.parquet or .csv, daily.parquet or .csv). These are the only
    files with the scored prices; only `bars5` and `daily_px` read them, and `events_scored` ends with the guard.

    python3 runs/profit/letf_data.py funds      # the fund table -> funds.csv
    python3 runs/profit/letf_data.py yahoo      # Yahoo daily close and volume per fund and stock (resumable)
    python3 runs/profit/letf_data.py request    # the (symbol, start, end) list for the Alpaca download
    python3 runs/profit/letf_data.py count      # COUNTS ONLY: funds, stocks and stand-in events by year

LIMIT, stated with every result: the list is the funds LISTED TODAY (11 of 454 parsed funds are inactive); a fund
closed and removed before today is missing, which can only understate the pressure on its stock.

Periods (the lane's seal, PREREG_L1.md): CHOOSE 2022-08-01..2025-12-31, SEALED 2026-01-01 on.
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cef_data as cd                                                      # noqa: E402

ROOT = Path("/mnt/project-files/mentorship/data/letf_rebal")
RAW_Y, RAW_A = ROOT / "raw" / "yahoo", ROOT / "alpaca"
FUNDS = ROOT / "funds.csv"
ASSETS = Path("/mnt/project-files/mentorship/data/alpaca_sip/assets_2026-12-03.csv")
CHOOSE = ("2022-08-01", "2026-01-01")                                      # [start, end)
SEALED_TEXT = "2026-01-01 onward is sealed for this lane"
K_LONG, K_INV = 4.0, 1.5     # assumed assets / median daily dollar volume of a long and of an inverse geared fund (PREREG)
WIN, WIN_MIN = 63, 5
MIN_PRICE, MIN_DV = 5.0, 100e6

STOP = {"ETF", "X", "II", "I", "US", "USD", "ETN", "AI", "VIX", "T", "REX", "S", "P", "U", "MSCI", "SK", "A", "FTSE",
        "NYSE", "ICE", "DJ", "QQQ", "SPY", "TIPS", "ETFS", "PLC", "AG", "ADR", "ESG", "BDC", "IPO", "MLP", "REIT",
        "CSI", "EM", "UK", "EU", "AXS", "SP", "HCM", "PHLX", "MAX", "GOLD", "IBIT", "ETHA", "BITO", "GLD", "SLV",
        "TLT", "IWM", "DIA", "XBI", "SMH", "SOXX", "KRE", "USO", "UNG", "GDX", "GDXJ", "FXI", "KWEB", "EWZ", "EWY",
        "EWJ", "EEM", "EFA", "XLF", "XLE", "XLK", "ARKK", "BITX", "ETHU", "MAGS", "ARKB", "FBTC", "URA", "BKLN",
        "HYG", "LQD", "IEF", "SHY", "TQQQ", "SQQQ", "XRP", "SOL", "BTC", "ETH", "FANG"}
SKIP = re.compile(r"YieldMax|Option Income|Covered Call|Premium|Buffer|Quarterly|Weekly|Monthly|Income")
NOT_STOCK = re.compile(r"\bETF\b|\bETN\b|\bFund\b|Bitcoin|Ether", re.I)
HAND = {"TSLT": ("TSLA", 2.0), "TSLZ": ("TSLA", -2.0), "NVDX": ("NVDA", 2.0), "NVDQ": ("NVDA", -2.0),
        "MSFX": ("MSFT", 2.0), "AAPX": ("AAPL", 2.0), "GOOX": ("GOOGL", 2.0), "BRKU": ("BRK.B", 2.0),
        "BRKL": ("BRK.B", 2.0), "UNX": ("U", 2.0), "PUL": ("P", 2.0)}


def gear(lev: float) -> float:
    """Dollars the fund must trade at the close per dollar of assets and per unit of the stock's return: L(L-1)."""
    return lev * (lev - 1.0)


def parse(sym: str, name: str, listed: set) -> tuple | None:
    """(underlying, leverage) of a single-stock geared fund from its name, or None."""
    if sym in HAND:
        return HAND[sym]
    if not re.search(r"ETF|Shares|Fund", name) or SKIP.search(name) or name.isupper():   # all-caps names: BULL is a word
        return None
    n = re.sub(r"T-R[Ee][Xx]", "Trexissuer", name)
    m = re.search(r"(\d(?:\.\d+)?)\s?[xX]\b", n)
    if m:
        lev = float(m.group(1))
    elif "ProShares UltraPro" in n:
        lev = 3.0
    elif "ProShares Ultra" in n:
        lev = 2.0
    elif "ProShares Short" in n:
        lev = 1.0
    else:
        return None
    if re.search(r"\b(Bear|Short|UltraShort|Inverse)\b|UltraPro Short", n):
        lev = -lev
    if lev == 1.0:
        return None
    und = [t for t in re.findall(r"\b[A-Z]{1,5}\b", n) if t not in STOP and t in listed and t != sym]
    return (und[0], lev) if len(und) == 1 else None


def funds() -> pd.DataFrame:
    a = pd.read_csv(ASSETS)
    a = a[a.exchange != "OTC"].copy()
    a["name"] = a.name.fillna("")
    names = dict(zip(a.symbol, a.name))
    listed = {s for s, n in names.items() if not NOT_STOCK.search(n)}
    rows = []
    for s, n, st in a[["symbol", "name", "status"]].itertuples(index=False):
        p = parse(s, n, listed)
        if p and p[0] in listed:
            rows.append(dict(fund=s, und=p[0], lev=p[1], gear=gear(p[1]), status=st, name=n))
    d = pd.DataFrame(rows).drop_duplicates("fund").sort_values(["und", "fund"])
    ROOT.mkdir(parents=True, exist_ok=True)
    d.to_csv(FUNDS, index=False)
    return d


def _ysym(s: str) -> str:
    return s.replace(".", "-")


def yahoo() -> None:
    d = pd.read_csv(FUNDS)
    RAW_Y.mkdir(parents=True, exist_ok=True)
    todo = [s for s in sorted(set(d.fund) | set(d.und)) if not (RAW_Y / f"{s}.csv").exists()]
    for i, s in enumerate(todo):
        try:
            res = cd._chart(_ysym(s))
        except Exception as e:                                             # noqa: BLE001
            print("FAIL", s, type(e).__name__, flush=True)
            continue
        if res is None:
            pd.DataFrame(columns=["date", "close", "volume", "split"]).to_csv(RAW_Y / f"{s}.csv", index=False)
        else:
            res[1][["close", "volume", "split"]].to_csv(RAW_Y / f"{s}.csv")
        time.sleep(cd.SLEEP)
        if i % 100 == 0:
            print(i, len(todo), flush=True)


def _y(s: str) -> pd.DataFrame:
    df = pd.read_csv(RAW_Y / f"{s}.csv", parse_dates=["date"]).set_index("date")
    return df[~df.index.duplicated()]


def dollar_volume(s: str) -> pd.Series:
    """Daily dollar volume from Yahoo (close and volume are both split-adjusted there, so the product is as traded)."""
    df = _y(s)
    return (df["close"] * df["volume"]).astype(float)


def trailing(x: pd.Series, cal: pd.DatetimeIndex) -> pd.Series:
    """Median of the previous up-to-63 trading days (at least 5), known before the day opens."""
    return x.reindex(cal).shift(1).rolling(WIN, min_periods=WIN_MIN).median()


def ratio_panel() -> dict:
    """Per underlying stock and day, from data dated before the day: G = sum over its funds of L(L-1) x K x the fund's
    trailing dollar volume (K x volume stands in for the fund's assets); V = the stock's trailing dollar volume;
    rho = G / V (the share of a day's volume the funds must trade per unit of the stock's return); price =
    yesterday's close. INPUT ONLY."""
    d = pd.read_csv(FUNDS)
    cal = _y("NVDA").index
    cal = cal[cal >= "2022-06-01"]
    G, V, PX, NF = {}, {}, {}, {}
    for u, grp in d.groupby("und"):
        try:
            yu = _y(u)
        except FileNotFoundError:
            continue
        if yu.empty:
            continue
        g = pd.Series(0.0, index=cal)
        nf = pd.Series(0, index=cal)
        for f, ge, lev in zip(grp.fund, grp.gear, grp.lev):
            try:
                dv = trailing(dollar_volume(f), cal)
            except (FileNotFoundError, KeyError):
                continue
            g = g.add(((K_LONG if lev > 0 else K_INV) * ge * dv).fillna(0.0), fill_value=0.0)
            nf = nf.add(dv.notna().astype(int), fill_value=0)
        G[u], NF[u] = g, nf
        V[u] = trailing(dollar_volume(u), cal)
        PX[u] = yu["close"].reindex(cal).shift(1)
    G, V, PX, NF = (pd.DataFrame(x) for x in (G, V, PX, NF))
    rho = G / V
    ok = (PX >= MIN_PRICE) & (V >= MIN_DV) & (NF > 0)
    return dict(G=G, V=V, px=PX, nf=NF, rho=rho.where(ok), cal=cal)


def in_choose(idx) -> np.ndarray:
    idx = pd.DatetimeIndex(idx)
    return np.asarray((idx >= CHOOSE[0]) & (idx < CHOOSE[1]))


class Sealed(Exception):
    pass


def guard(df):
    if len(df) and not in_choose(df.index.get_level_values(0) if isinstance(df.index, pd.MultiIndex) else df.index).all():
        raise Sealed(SEALED_TEXT)
    return df


HALF_DAYS = ("2022-11-25", "2023-07-03", "2023-11-24", "2024-07-03", "2024-11-29", "2024-12-24", "2025-07-03",
             "2025-11-28", "2025-12-24", "2026-11-27", "2026-12-24")       # 13:00 closes: no 15:30 in the session


def _read(path: Path) -> pd.DataFrame:
    return pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path)


def _find(stem: str) -> Path | None:
    for ext in (".parquet", ".csv"):
        if (RAW_A / f"{stem}{ext}").exists():
            return RAW_A / f"{stem}{ext}"
    return None


def daily_px() -> tuple[pd.DataFrame, pd.DataFrame]:
    """(official open, official close), date x stock, split-adjusted, every date in the file (inputs and outcomes)."""
    d = _read(_find("daily"))
    d["date"] = pd.to_datetime(d["date"]).dt.tz_localize(None).dt.normalize()
    d = d.drop_duplicates(["date", "symbol"])
    return d.pivot(index="date", columns="symbol", values="open"), d.pivot(index="date", columns="symbol", values="close")


def bars5(sym: str) -> pd.DataFrame | None:
    """5-minute bars of one stock, indexed by New York time of the bar's start; None when the file is missing."""
    path = _find(f"bars5_{sym}")
    if path is None:
        return None
    b = _read(path)
    ts = pd.to_datetime(b["timestamp"], utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    return b.assign(ts=ts).drop_duplicates("ts").set_index("ts").sort_index()[["open", "close"]]


def at_time(b: pd.DataFrame, hhmm: str, col: str) -> pd.Series:
    """The `col` of the bar that starts at hhmm, by date."""
    x = b.loc[b.index.strftime("%H:%M") == hhmm, col]
    x.index = x.index.normalize()
    return x


def tables(decision: str = "15:30") -> dict:
    """The tables of letf_rules for CHOOSE dates only: sig = the last trade before the decision time over yesterday's
    official close - 1; entry = the first trade at or after it; close; nxt = the next session's official open. A day
    whose next open is dated in the sealed period, or a 13:00 close, is dropped. Ends with the guard."""
    op, cl = daily_px()
    before = (pd.Timestamp(f"2000-01-01 {decision}") - pd.Timedelta(minutes=5)).strftime("%H:%M")
    last, first = {}, {}
    for s in cl.columns:
        b = bars5(s)
        if b is None:
            continue
        last[s], first[s] = at_time(b, before, "close"), at_time(b, decision, "open")
    last, first = (pd.DataFrame(x).reindex(cl.index) for x in (last, first))
    cols = last.columns
    nxt = op.shift(-1)
    nxt_date = pd.Series(cl.index, index=cl.index).shift(-1)
    keep = in_choose(cl.index) & in_choose(pd.DatetimeIndex(nxt_date.fillna(pd.Timestamp("2100-01-01")))) \
        & ~cl.index.isin(pd.to_datetime(list(HALF_DAYS)))
    idx = cl.index[keep]
    out = dict(sig=(last / cl.shift(1)[cols] - 1.0).loc[idx], entry=first.loc[idx], close=cl[cols].loc[idx],
               nxt=nxt[cols].loc[idx])
    for v in out.values():
        guard(v)
    return out


def request() -> pd.DataFrame:
    """One row per underlying: the first day any of its funds has a trailing dollar volume, less 10 days, to today."""
    p = ratio_panel()
    rows = []
    for u in p["nf"].columns:
        on = p["nf"][u] > 0
        if on.any():
            rows.append(dict(symbol=u, start=str((on.idxmax() - pd.Timedelta(days=10)).date()), end="2026-11-30"))
    r = pd.DataFrame(rows)
    r.to_csv(ROOT / "alpaca_request.csv", index=False)
    return r


def count(theta: float = 0.01) -> None:
    """COUNTS ONLY. The stand-in event uses Yahoo's close-to-close move in place of the 15:30 move (which this
    module does not have yet); it prints how many stock-days clear the pressure line, never a return after it."""
    d = pd.read_csv(FUNDS)
    p = ratio_panel()
    print("funds", len(d), "underlyings", d.und.nunique(), "gear", d.gear.value_counts().to_dict())
    rcc = pd.DataFrame({u: _y(u)["close"].reindex(p["cal"]).pct_change() for u in p["rho"].columns})
    phi = (p["rho"] * rcc.abs())
    yr = p["cal"].year
    print("stocks with a fund and passing price/volume, median per day by year:",
          p["rho"].notna().sum(axis=1).groupby(yr).median().to_dict())
    print("median rho of those, by year:", p["rho"].stack().groupby(lambda k: k[0].year).median().round(3).to_dict())
    for th in (0.005, 0.01, 0.02, 0.04):
        ev = phi >= th
        print(f"theta {th}: stand-in events by year", ev.sum(axis=1).groupby(yr).sum().to_dict(),
              "days with one+", (ev.sum(axis=1) > 0).groupby(yr).sum().to_dict(),
              "stocks", int(ev.any().sum()))
    ev = phi >= theta
    top = ev.sum().sort_values(ascending=False).head(25)
    print("most frequent stocks at theta", theta, top.to_dict())
    capped = ev.sum(axis=1).clip(upper=5)
    print("events after the 5-a-day cap, by year:", capped.groupby(yr).sum().to_dict())


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "count"
    if cmd == "funds":
        x = funds()
        print(len(x), x.und.nunique(), x.status.value_counts().to_dict())
    elif cmd == "yahoo":
        yahoo()
    elif cmd == "request":
        print(request().shape)
    else:
        count()
