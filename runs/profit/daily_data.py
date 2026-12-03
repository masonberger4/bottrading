"""Profit lane: daily bars of ETFs from Yahoo's public chart endpoint (free; standing rule 4), and THE LOADER.

Periods of this lane (the same seal as D88, applied to every instrument):
  CHOOSE  first bar .. 2013-12-31  and  2019-01-01 .. 2022-12-31
  SEALED  2014-01-01 .. 2018-12-31  and  2023-01-01 on

    python3 runs/profit/daily_data.py download     # raw files, one per ticker, full history (sealed years included, see below)
    python3 runs/profit/daily_data.py check        # counts and first / last CHOOSE dates per ticker; no price is printed
    python3 runs/profit/daily_data.py download_fxf # P2: the sixth currency ETF
    python3 runs/profit/daily_data.py download_bis # P2: central bank policy rates (BIS, free)

The raw files hold every year, as the Databento raw files do, because (a) a 12-month signal for January 2019 needs the
closes of 2018 and (b) the later look at 2014-18 needs them. Rules that keep the seal:
  * only `_raw` reads a raw file; nothing but this module may name the raw folder (a test checks);
  * `closes(tickers)` returns the adjusted closes of every date AS SIGNAL INPUT ONLY; a module may use it to compute a
    position for a CHOOSE date and must never print, save or score a number dated in a sealed year;
  * `returns(tickers)` returns daily total returns of CHOOSE dates only (a return is dated by the day it ends on), and is
    the only thing a score may be computed from; it ends with `guard`.
Adjusted close = Yahoo's `adjclose` (splits and dividends), so a return is a total return.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path("/mnt/project-files/mentorship/data/yahoo_daily/raw")
CHOOSE = (("1900-01-01", "2014-01-01"), ("2019-01-01", "2023-01-01"))      # [start, end)
SEALED_TEXT = "2014-01-01 to 2018-12-31 and 2023 onward are sealed"

# S2 universe: 24 liquid US-listed ETFs launched by the end of 2007, six per asset class (fixed before any return was read)
EQUITY = ("SPY", "QQQ", "IWM", "EFA", "EEM", "VNQ")
BONDS = ("TLT", "IEF", "LQD", "HYG", "TIP", "EMB")
COMMOD = ("GLD", "SLV", "USO", "DBC", "DBA", "DBB")
FX = ("UUP", "FXE", "FXY", "FXB", "FXA", "FXC")
UNIVERSE = EQUITY + BONDS + COMMOD + FX
CASH = "^IRX"                                                  # 13-week Treasury bill yield, percent a year
TIGHT = ("SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "IEF", "GLD", "LQD", "HYG")
SIDE_BP = {t: (2.0 if t in TIGHT else 5.0) for t in UNIVERSE}  # cost per side, bp of the traded value
BORROW_YR = 0.005                                              # cost of a short, a year, on the short value


# P2: six currency ETFs (FXF added to the downloads; S2's UNIVERSE is unchanged) and their central banks in the BIS file
FX_ETF = {"FXA": "AU", "FXB": "GB", "FXC": "CA", "FXE": "XM", "FXF": "CH", "FXY": "JP"}
BIS = Path("/mnt/project-files/mentorship/data/bis_policy")
BIS_URL = "https://data.bis.org/static/bulk/WS_CBPOL_csv_flat.zip"       # free: central bank policy rates, daily


class Sealed(Exception):
    pass


def in_choose(idx) -> np.ndarray:
    d = pd.DatetimeIndex(idx)
    ok = np.zeros(len(d), dtype=bool)
    for a, z in CHOOSE:
        ok |= (d >= pd.Timestamp(a)) & (d < pd.Timestamp(z))
    return ok


def guard(df):
    if len(df) and not in_choose(df.index).all():
        raise Sealed(SEALED_TEXT)
    return df


def _path(t: str) -> Path:
    return RAW / f"{t.replace('^', '_')}.csv"


def _raw(t: str) -> pd.Series:
    s = pd.read_csv(_path(t), index_col=0, parse_dates=True)["adjclose"].dropna()
    assert s.index.is_monotonic_increasing and s.index.is_unique
    return s


def closes(tickers=UNIVERSE) -> pd.DataFrame:
    """Adjusted closes of every date: SIGNAL INPUT ONLY (see the module docstring)."""
    return pd.concat({t: _raw(t) for t in tickers}, axis=1)


def returns(tickers=UNIVERSE) -> pd.DataFrame:
    """Daily total returns, CHOOSE dates only."""
    r = closes(tickers).pct_change(fill_method=None)
    return guard(r[in_choose(r.index)])


def cash_daily() -> pd.Series:
    """The bill yield as a daily simple rate (percent a year / 100 / 252), known the day before, CHOOSE dates only."""
    y = (_raw(CASH) / 100.0 / 252.0).shift(1)
    return guard(y[in_choose(y.index)])


def download_bis() -> None:
    """The BIS policy-rate file, cut to the seven areas P2 uses (percent a year, one row a calendar day)."""
    import zipfile
    BIS.mkdir(parents=True, exist_ok=True)
    z = BIS / "WS_CBPOL_csv_flat.zip"
    req = urllib.request.Request(BIS_URL, headers={"User-Agent": "Mozilla/5.0"})
    z.write_bytes(urllib.request.urlopen(req, timeout=180).read())
    with zipfile.ZipFile(z) as f:
        df = pd.read_csv(f.open(f.namelist()[0]), low_memory=False, usecols=[3, 4, 5, 6])
    df.columns = ["freq", "area", "date", "value"]
    df["code"] = df["area"].str.split(":").str[0]
    df = df[df["freq"].str.startswith("D") & df["code"].isin(list(FX_ETF.values()) + ["US"])]
    w = df.pivot(index="date", columns="code", values="value")
    w.index = pd.to_datetime(w.index)
    w.index.name = "date"
    w.sort_index().to_csv(BIS / "policy_rates.csv")
    print(f"policy rates: rows {len(w)}, areas {list(w.columns)}")       # counts only


def policy_rates() -> pd.DataFrame:
    """Central bank policy rates, percent a year, every calendar day, last value carried forward: SIGNAL INPUT ONLY
    (a rate is not a return; it may be read for any date to set a position on a CHOOSE date)."""
    w = pd.read_csv(BIS / "policy_rates.csv", index_col=0, parse_dates=True).sort_index()
    return w.asfreq("D").ffill()


def download(tickers=UNIVERSE + (CASH,)) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for t in tickers:
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(t)}"
               "?period1=0&period2=4102444800&interval=1d&events=div%2Csplits")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        for k in range(4):
            try:
                res = json.load(urllib.request.urlopen(req, timeout=60))["chart"]["result"][0]
                break
            except Exception as e:                                             # network: retry with backoff
                if k == 3:
                    raise
                time.sleep(2 ** (k + 1))
        ts = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
        q = res["indicators"]["quote"][0]
        adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose", q["close"])
        df = pd.DataFrame({"close": q["close"], "adjclose": adj, "volume": q["volume"]}, index=ts)
        df = df[~df.index.duplicated(keep="last")].sort_index()
        df.index.name = "date"
        df.to_csv(_path(t))
        print(f"{t:6s} rows {len(df):6d}")                                    # counts only
        time.sleep(0.5)


def check() -> None:
    for t in UNIVERSE + (CASH,):
        s = _raw(t)
        c = s[in_choose(s.index)]
        gaps = int((pd.Series(c.index).diff().dt.days > 5).sum())
        print(f"{t:6s} choose rows {len(c):5d}  first {c.index[0].date()}  last {c.index[-1].date()}  gaps over 5 days {gaps}")


if __name__ == "__main__":
    {"download": download, "check": check, "download_fxf": lambda: download(("FXF",)), "download_bis": download_bis}[sys.argv[1]]()
