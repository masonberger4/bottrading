"""Profit lane, earnings lane (E1): daily bars of single stocks from Yahoo's public chart endpoint, and THE LOADER.

    python3 runs/profit/earn_prices.py download [workdir]   # every symbol of the calendar, 2008-06 on; resumable
    python3 runs/profit/earn_prices.py check                # coverage counts only; no price, no return

Survivors only: Yahoo serves today's listings, so a company that was delisted, bought or renamed away has no history
(or the history of whoever holds the ticker now). Everything built on this file is an EXPLORATORY SCREEN, never a
judged row (PREREG_E1.md).

The seal (same as daily_data.py): CHOOSE = first bar..2013-12-31 and 2019-01-01..2022-12-31; 2014-18 and 2023 on are
sealed. The raw file holds every year. Only this module reads it. `panel()` hands out prices AS SIGNAL INPUT ONLY and
`returns_guard` must wrap anything a score is computed from: a return dated in a sealed year is never printed, saved
or scored.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path("/mnt/project-files/mentorship/data/yahoo_stocks")
FILE = RAW / "bars_2008_2026.parquet"
CHOOSE = (("1900-01-01", "2014-01-01"), ("2019-01-01", "2023-01-01"))      # [start, end)
P1 = 1212278400                                                            # 2008-06-01 UTC
HEDGES = ("SPY", "IWM")


class Sealed(Exception):
    pass


def in_choose(idx) -> np.ndarray:
    d = pd.DatetimeIndex(idx)
    ok = np.zeros(len(d), dtype=bool)
    for a, z in CHOOSE:
        ok |= (d >= pd.Timestamp(a)) & (d < pd.Timestamp(z))
    return ok


def returns_guard(df):
    if len(df) and not in_choose(df.index).all():
        raise Sealed("2014-01-01 to 2018-12-31 and 2023 onward are sealed")
    return df


def fetch(t: str):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(t.replace(".", "-"))}"
           f"?period1={P1}&period2=4102444800&interval=1d&events=div%2Csplits")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for k in range(4):
        try:
            res = json.load(urllib.request.urlopen(req, timeout=60))["chart"]["result"][0]
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None                                                # Yahoo has no such symbol
            if k == 3:
                raise
            time.sleep(3 * 2 ** k)
        except Exception:                                                  # noqa: BLE001
            if k == 3:
                raise
            time.sleep(3 * 2 ** k)
    if not res.get("timestamp"):
        return None
    ts = (pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert("America/New_York")
          .normalize().tz_localize(None))
    q = res["indicators"]["quote"][0]
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose", q["close"])
    df = pd.DataFrame({"open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"],
                       "adjclose": adj, "volume": q["volume"]}, index=ts)
    df = df[~df.index.duplicated(keep="last")].sort_index().dropna(subset=["close", "adjclose"])
    df.index.name = "date"
    meta = res.get("meta", {})
    df.attrs = {"type": meta.get("instrumentType"), "first": meta.get("firstTradeDate")}
    return df


def download(symbols, work: Path, workers: int = 4):
    import threading
    from concurrent.futures import ThreadPoolExecutor
    work.mkdir(parents=True, exist_ok=True)
    todo = [s for s in symbols if not (work / f"{s}.parquet").exists() and not (work / f"{s}.none").exists()]
    lock = threading.Lock()                                                # the parquet writer is not thread-safe

    def one(s):
        try:
            df = fetch(s)
            if df is None or df.empty:
                (work / f"{s}.none").write_text("")
            else:
                df["type"] = df.attrs.get("type")
                with lock:
                    df.to_parquet(work / f"{s}.parquet")
            return None
        except Exception as e:                                             # noqa: BLE001
            return f"FAIL {s} {e}"

    bad = 0
    with ThreadPoolExecutor(workers) as ex:
        for k, r in enumerate(ex.map(one, todo), 1):
            if r:
                bad += 1
                print(r, flush=True)
            if k % 250 == 0:
                print(k, "of", len(todo), bad, "failed", flush=True)
    print("done", len(todo), bad, "failed", flush=True)


def consolidate(work: Path):
    RAW.mkdir(parents=True, exist_ok=True)
    parts = []
    for f in sorted(work.glob("*.parquet")):
        d = pd.read_parquet(f).reset_index()
        d.insert(0, "symbol", f.stem)
        parts.append(d)
    out = pd.concat(parts, ignore_index=True)
    out.to_parquet(FILE, index=False)
    print("wrote", FILE, len(out), "rows", out["symbol"].nunique(), "symbols", flush=True)


def panel() -> pd.DataFrame:
    """Long table of every bar (symbol, date, open, high, low, close, adjclose, volume, type). SIGNAL INPUT ONLY."""
    return pd.read_parquet(FILE)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "download":
        sys.path.insert(0, str(Path(__file__).parent))
        import earn_data
        syms = sorted(set(earn_data.calendar()["symbol"]) | set(HEDGES))
        syms = [s for s in syms if s and s.replace(".", "").replace("-", "").isalnum()]
        work = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/yahoo_stocks")
        print(len(syms), "symbols", flush=True)
        download(syms, work)
        consolidate(work)
    elif cmd == "consolidate":
        consolidate(Path(sys.argv[2]))
    else:
        p = panel()
        g = p.groupby("symbol")["date"].agg(["min", "max", "size"])
        print("symbols", len(g), "bars", len(p))
        print("first bar on or before 2010-01-04:", int((g["min"] <= "2010-01-04").sum()))
        print("first bar on or before 2019-01-02:", int((g["min"] <= "2019-01-02").sum()))
        print(p.drop_duplicates("symbol")["type"].value_counts().to_string())
