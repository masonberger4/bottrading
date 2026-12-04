"""Profit lane FM1 (forum strategies): daily OHLC bars from Yahoo's public chart endpoint (free), and THE LOADER.

    python3 runs/profit/forum_data.py download     # one raw file per ticker, full history (sealed years included)
    python3 runs/profit/forum_data.py check        # counts and first / last CHOOSE dates per ticker; no price printed

Same seal as `daily_data.py` (CHOOSE = first bar..2013 and 2019-22; 2014-18 and 2023 on sealed), same reason for
keeping every year in the raw files (a 300-day average for January 2019 needs 2018). Rules that keep the seal:
  * only `_raw` reads a raw file and only this module names the raw folder;
  * `bars(t)` (open, high, low, close as Yahoo gives them, split-adjusted; adjclose) is SIGNAL INPUT ONLY: a module may
    use it to compute a position and must never print, save or score a number dated in a sealed year;
  * a score is computed only from a frame that went through `choose`, which ends with `daily_data.guard`.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daily_data as DD  # noqa: E402

RAW = Path("/mnt/project-files/mentorship/data/forum/raw")
FM_A = ("QQQ",)
FM_B_SIG = ("XLI", "DBB", "IGE", "SHY", "UUP", "GLD", "SLV", "XLU", "FXF", "FXA")
FM_B = ("SPY", "TLT", "IEF") + FM_B_SIG
FM_C = ("SPY", "TQQQ", "SPXL", "UVXY", "TECL", "UPRO", "SQQQ", "TLT")
TICKERS = tuple(dict.fromkeys(FM_A + FM_B + FM_C))
SIDE_BP = {**{t: 2.0 for t in ("SPY", "QQQ", "TLT", "IEF")},
           **{t: 5.0 for t in ("TQQQ", "UPRO", "SPXL", "TECL", "SQQQ")}, "UVXY": 10.0}


def _path(t: str) -> Path:
    return RAW / f"{t}.csv"


def _raw(t: str) -> pd.DataFrame:
    df = pd.read_csv(_path(t), index_col=0, parse_dates=True).dropna(subset=["close", "adjclose"])
    assert df.index.is_monotonic_increasing and df.index.is_unique
    return df


def bars(t: str) -> pd.DataFrame:
    """Every date: SIGNAL INPUT ONLY (see the module docstring)."""
    return _raw(t)


def closes(tickers) -> pd.DataFrame:
    """Split-adjusted closes (indicator input) of every date: SIGNAL INPUT ONLY."""
    return pd.concat({t: _raw(t)["close"] for t in tickers}, axis=1)


def total_returns(tickers) -> pd.DataFrame:
    """Daily total returns of EVERY date. Not a score input until it has passed `choose`."""
    return pd.concat({t: _raw(t)["adjclose"].pct_change(fill_method=None) for t in tickers}, axis=1)


def choose(df):
    return DD.guard(df[DD.in_choose(df.index)])


def cash_all() -> pd.Series:
    return (DD.closes((DD.CASH,))[DD.CASH] / 100.0 / 252.0).shift(1)


def download(tickers=TICKERS) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for t in tickers:
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(t)}"
               "?period1=0&period2=4102444800&interval=1d&events=div%2Csplits")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        for k in range(5):
            try:
                res = json.load(urllib.request.urlopen(req, timeout=60))["chart"]["result"][0]
                break
            except Exception:                                                  # network: retry with backoff
                if k == 4:
                    raise
                time.sleep(2 ** (k + 1))
        ts = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
        q = res["indicators"]["quote"][0]
        adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose", q["close"])
        df = pd.DataFrame({"open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"],
                           "adjclose": adj, "volume": q["volume"]}, index=ts)
        df = df[~df.index.duplicated(keep="last")].sort_index()
        df.index.name = "date"
        df.to_csv(_path(t))
        print(f"{t:6s} rows {len(df):6d}")                                    # counts only
        time.sleep(0.5)


def check() -> None:
    for t in TICKERS:
        s = _raw(t)["close"]
        c = s[DD.in_choose(s.index)]
        gaps = int((pd.Series(c.index).diff().dt.days > 5).sum())
        print(f"{t:6s} choose rows {len(c):5d}  first {c.index[0].date()}  last {c.index[-1].date()}  gaps over 5 days {gaps}")


if __name__ == "__main__":
    {"download": download, "check": check}[sys.argv[1]]()
