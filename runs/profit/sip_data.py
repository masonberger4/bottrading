"""Profit lane O1 (stocks in play): the Alpaca SIP downloads and THE LOADER for them.

    python3 runs/profit/sip_data.py symbols      # every 1-4 letter ticker that traded 2016 on (yearly bars), + asset list
    python3 runs/profit/sip_data.py daily        # raw daily bars 2015-12..today of every candidate symbol
    python3 runs/profit/sip_data.py check        # counts only; no price, no return

Why the brute force: Alpaca's asset list misses names that died before it kept records (TWX, YHOO, LNKD are absent),
but the bar endpoint still answers for them and silently drops unknown tickers. Asking for yearly bars of ALL 475,254
one-to-four letter strings therefore lists every ticker that printed a trade since 2016, dead or alive. Longer and
dotted tickers (GOOGL, BRK.B) come from the asset list (active + inactive, not OTC), so a five-letter name that died
before the asset list began is missing: a small, known hole.

All files are raw (adjustment=raw): the rule is intraday and its filters are in dollars of the day. Work files live
on local disk (WORK); finished tables are copied to the shared folder (RAW).
"""
from __future__ import annotations

import itertools
import json
import string
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sip_api as A  # noqa: E402

RAW = Path("/mnt/project-files/mentorship/data/alpaca_sip")
WORK = Path("/home/user/alpaca_work")
FIRST, LAST = "2015-12-01", "2026-11-30"
YEARLY = RAW / "symbols_yearly.parquet"
ASSETS = RAW / "assets_2026-12-03.csv"
DAILY = RAW / "daily_raw_2015_2026.parquet"
MIN_YEAR_SHARES = 14_000_000        # a 14-day mean of 1M shares needs 14M in the window; below this in every year = never eligible


def _assets():
    k, s = A._keys()
    out = []
    for st in ("active", "inactive"):
        req = urllib.request.Request(f"https://paper-api.alpaca.markets/v2/assets?status={st}&asset_class=us_equity",
                                     headers={"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s})
        for a in json.load(urllib.request.urlopen(req, timeout=120)):
            out.append({"symbol": a["symbol"], "name": a.get("name", ""), "exchange": a.get("exchange", ""), "status": st})
    return pd.DataFrame(out)


def _batch_yearly(batch):
    return [(s, r["t"][:4], r["v"], r["n"], r["vw"]) for s, r in
            A.pages("bars", batch, "2016-01-01", LAST, timeframe="12Month", adjustment="raw")]


def symbols():
    RAW.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    assets = _assets()
    assets.to_csv(ASSETS, index=False)
    L = string.ascii_uppercase
    brute = ["".join(p) for n in (1, 2, 3, 4) for p in itertools.product(L, repeat=n)]
    extra = sorted(set(assets.loc[assets["exchange"] != "OTC", "symbol"]) - set(brute))
    allsym = brute + extra
    batches = [allsym[i:i + 2500] for i in range(0, len(allsym), 2500)]
    rows = []
    with ThreadPoolExecutor(4) as ex:
        for k, got in enumerate(ex.map(_batch_yearly, batches)):
            rows.extend(got)
            if k % 20 == 0:
                print(f"batch {k + 1}/{len(batches)} rows {len(rows)}", flush=True)
    df = pd.DataFrame(rows, columns=["symbol", "year", "volume", "trades", "vwap"])
    df["year"] = df["year"].astype(int)
    df.to_parquet(YEARLY, index=False)
    print("wrote", YEARLY, len(df), "rows,", df["symbol"].nunique(), "symbols;", len(extra), "long or dotted asked")


def candidates() -> list[str]:
    y = pd.read_parquet(YEARLY)
    return sorted(y.loc[y["volume"] >= MIN_YEAR_SHARES, "symbol"].unique())


def _batch_daily(args):
    """Raw daily bars of one batch, plus the split-adjusted close (so a split factor can be read off: raw / adjusted)."""
    k, batch = args
    f = WORK / "daily" / f"{k:05d}.parquet"
    if f.exists():
        return k, 0
    rows = [(s, r["t"][:10], r["o"], r["h"], r["l"], r["c"], r["v"], r["n"], r["vw"]) for s, r in
            A.pages("bars", batch, FIRST, LAST, timeframe="1Day", adjustment="raw")]
    df = pd.DataFrame(rows, columns=["symbol", "date", "open", "high", "low", "close", "volume", "trades", "vwap"])
    adj = pd.DataFrame([(s, r["t"][:10], r["c"]) for s, r in
                        A.pages("bars", batch, FIRST, LAST, timeframe="1Day", adjustment="split")],
                       columns=["symbol", "date", "close_split"])
    df = df.merge(adj, on=["symbol", "date"], how="left")
    tmp = f.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    tmp.rename(f)
    return k, len(df)


def daily():
    (WORK / "daily").mkdir(parents=True, exist_ok=True)
    c = candidates()
    batches = [(k, c[i:i + 40]) for k, i in enumerate(range(0, len(c), 40))]
    n = 0
    with ThreadPoolExecutor(4) as ex:
        for k, got in ex.map(_batch_daily, batches):
            n += got
            if k % 20 == 0:
                print(f"batch {k + 1}/{len(batches)} new rows {n}", flush=True)
    df = pd.concat([pd.read_parquet(f) for f in sorted((WORK / "daily").glob("*.parquet"))], ignore_index=True)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
    df.to_parquet(DAILY, index=False)
    print("wrote", DAILY, len(df), "rows,", df["symbol"].nunique(), "symbols")


def load_daily() -> pd.DataFrame:
    return pd.read_parquet(DAILY)


def check():
    y = pd.read_parquet(YEARLY)
    print("yearly:", len(y), "rows,", y["symbol"].nunique(), "symbols;", len(candidates()), "candidates")
    print(y.groupby("year")["symbol"].nunique().to_string())
    if DAILY.exists():
        d = load_daily()
        print("daily:", len(d), "rows,", d["symbol"].nunique(), "symbols,", d["date"].min().date(), "..", d["date"].max().date())
        print(d.groupby(d["date"].dt.year)["symbol"].nunique().to_string())


if __name__ == "__main__":
    {"symbols": symbols, "daily": daily, "check": check}[sys.argv[1]]()
