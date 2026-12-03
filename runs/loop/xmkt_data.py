"""Improvement loop, cross-market check (design log D48): free 1-minute bars for markets other than ES / NQ / YM.

Source: HistData.com free ASCII 1-minute bars (bid quotes, no volume, no account), one zip per symbol and year.

    python3 runs/loop/xmkt_data.py download [RAW_DIR]     # zips, about 3 seconds a file
    python3 runs/loop/xmkt_data.py build [RAW_DIR]        # one parquet a symbol in OUT, New York time

Clock: HistData documents fixed EST (UTC-5, no daylight saving) for its files, but the index and dollar-index files
this project checked before carry New York local time. `clock()` decides per symbol and year from the data: the last
bar before the weekend is 16:59 if the stamps are New York local time all year, and 15:59 in summer if they are fixed EST.
"""
from __future__ import annotations

import io
import re
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path("/mnt/project-files/mentorship/data/histdata_xmkt")
RAW = Path("/home/user/xmkt_raw")
YEARS = range(2016, 2023)                      # 2023-26 is never downloaded here: it stays untouched for every market
GROUPS = {
    "fx": ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD"],
    "metal": ["XAUUSD", "XAGUSD"],
    "energy": ["WTIUSD", "BCOUSD"],
    "index": ["GRXEUR", "UKXGBP", "JPXJPY", "FRXEUR", "HKXHKD", "AUXAUD", "ETXEUR"],
}
SYMS = [s for g in GROUPS.values() for s in g]
PAGE = "https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{}/{}"
GET = "https://www.histdata.com/get.php"


def download(raw: Path = RAW) -> None:
    import requests
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 (research backtest)"
    raw.mkdir(parents=True, exist_ok=True)
    for sym in SYMS:
        for y in YEARS:
            path = raw / f"{sym}_{y}.zip"
            if path.exists() and path.stat().st_size > 1000:
                continue
            ok = False
            for attempt in range(4):
                try:
                    page = PAGE.format(sym.lower(), y)
                    r = s.get(page, timeout=60)
                    m = re.search(r'name="tk" id="tk" value="([^"]+)"', r.text)
                    if not m:
                        break
                    z = s.post(GET, data={"tk": m.group(1), "date": str(y), "datemonth": str(y), "platform": "ASCII", "timeframe": "M1",
                                          "fxpair": sym}, headers={"Referer": page}, timeout=180)
                    if z.status_code == 200 and z.content.startswith(b"PK"):
                        path.write_bytes(z.content)
                        ok = True
                        break
                except Exception as e:  # noqa: BLE001
                    print(sym, y, "retry", type(e).__name__, flush=True)
                time.sleep(2 ** (attempt + 1))
            print(sym, y, "ok" if ok else "missing", flush=True)
            time.sleep(1.5)


def read_zip(path: Path) -> pd.DataFrame:
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.endswith(".csv"))
        df = pd.read_csv(io.BytesIO(z.read(name)), sep=";", header=None, names=["ts", "open", "high", "low", "close", "volume"])
    df.index = pd.to_datetime(df.pop("ts"), format="%Y%m%d %H%M%S")
    return df[["open", "high", "low", "close"]]


def clock(df: pd.DataFrame) -> str:
    """'ny' or 'est' from the last bar before each weekend in June-August (see the module text)."""
    d = df[(df.index.month >= 6) & (df.index.month <= 8) & (df.index.dayofweek == 4)]
    if d.empty:
        return "ny"
    last = pd.Series(d.index, index=d.index).groupby(d.index.date).max()
    hr = (last.dt.hour * 60 + last.dt.minute).median()
    return "est" if hr < 16 * 60 + 30 else "ny"


def build(raw: Path = RAW) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for sym in SYMS:
        parts, clocks = [], {}
        for y in YEARS:
            p = raw / f"{sym}_{y}.zip"
            if not p.exists():
                continue
            df = read_zip(p)
            ck = clocks[y] = clock(df)
            if ck == "est":
                idx = df.index.tz_localize("Etc/GMT+5").tz_convert("America/New_York")
            else:
                idx = df.index.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
            df.index = idx
            parts.append(df[df.index.notna()])
        if not parts:
            print(sym, "no files", flush=True)
            continue
        df = pd.concat(parts)
        df = df[~df.index.duplicated()].sort_index()
        bad = (df[["open", "high", "low", "close"]] <= 0).any(axis=1) | (df["high"] < df["low"])
        df = df[~bad]
        df.astype(np.float64).to_parquet(OUT / f"{sym}_1min_hd.parquet")
        per_year = df.groupby(df.index.year).size().to_dict()
        print(sym, len(df), "bars", str(df.index[0])[:16], "->", str(df.index[-1])[:16], "clock", clocks, "bars a year", per_year,
              "dropped", int(bad.sum()), flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "download"
    raw = Path(sys.argv[2]) if len(sys.argv) > 2 else RAW
    download(raw) if cmd == "download" else build(raw)
