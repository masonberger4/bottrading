"""Profit lane X1 (single-stock cross-section screen): the data this lane adds, and THE LOADER for it.

    python3 runs/profit/xs_data.py sectors              # today's sector of every listed stock (Nasdaq screener, free)
    python3 runs/profit/xs_data.py download [workdir]   # Yahoo daily bars from 1990 of the earnings lane's symbols
    python3 runs/profit/xs_data.py check                # coverage counts only; no price, no return

Same symbols as `earn_prices.py` (the Nasdaq earnings calendar's, plus SPY and IWM), so SURVIVORS ONLY: everything
built on these files is an exploratory screen, never a judged row (PREREG_X1.md). The longer history exists for one
reason: the seasonality signals need years of a stock's own past. The seal is `earn_prices`'s: a return dated
2014-18 or 2023 on is never printed, saved or scored; `panel()` hands out prices AS SIGNAL INPUT ONLY.
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import earn_prices as EP  # noqa: E402

FILE = EP.RAW / "bars_1990_2026.parquet"
SECT = Path("/mnt/project-files/mentorship/data/nasdaq_screener") / "sectors_2026-12-03.csv"
P1_LONG = 631152000                                                        # 1990-01-01 UTC


def download_sectors():
    url = "https://api.nasdaq.com/api/screener/stocks?tableonly=true&limit=25&download=true"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    rows = json.load(urllib.request.urlopen(req, timeout=120))["data"]["rows"]
    df = pd.DataFrame(rows)[["symbol", "name", "country", "ipoyear", "industry", "sector"]]
    df["symbol"] = df["symbol"].str.strip().str.replace("/", ".", regex=False)
    SECT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(SECT, index=False)
    print("wrote", SECT, len(df), "rows;", int((df["sector"].fillna("") != "").sum()), "with a sector")


def sectors() -> pd.Series:
    """symbol -> sector as listed TODAY ('' when the screener gives none)."""
    df = pd.read_csv(SECT, dtype=str).fillna("")
    return df.drop_duplicates("symbol").set_index("symbol")["sector"]


def panel() -> pd.DataFrame:
    """Long table of every bar from 1990 (symbol, date, open, high, low, close, adjclose, volume, type). SIGNAL INPUT ONLY."""
    return pd.read_parquet(FILE)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "sectors":
        download_sectors()
    elif cmd == "download":
        import earn_data
        syms = sorted(set(earn_data.calendar()["symbol"]) | set(EP.HEDGES))
        syms = [s for s in syms if s and s.replace(".", "").replace("-", "").isalnum()]
        work = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/yahoo_stocks_long")
        EP.P1 = P1_LONG
        print(len(syms), "symbols", flush=True)
        EP.download(syms, work)
        parts = []
        for f in sorted(work.glob("*.parquet")):
            d = pd.read_parquet(f).reset_index()
            d.insert(0, "symbol", f.stem)
            parts.append(d)
        out = pd.concat(parts, ignore_index=True)
        out.to_parquet(FILE, index=False)
        print("wrote", FILE, len(out), "rows", out["symbol"].nunique(), "symbols", flush=True)
    else:
        p = panel()
        g = p.groupby("symbol")["date"].agg(["min", "max", "size"])
        print("symbols", len(g), "bars", len(p))
        for d in ("1990-01-02", "2000-01-03", "2005-01-03", "2010-01-04", "2019-01-02"):
            print("first bar on or before", d, ":", int((g["min"] <= d).sum()))
        s = sectors()
        print("symbols with a sector today:", int((s.reindex(g.index).fillna("") != "").sum()), "of", len(g))
