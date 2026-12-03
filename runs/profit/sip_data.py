"""Profit lane O1 (stocks in play): the Alpaca SIP downloads and THE LOADER for them.

    python3 runs/profit/sip_data.py symbols      # every 1-4 letter ticker with a bar on 24 sample days 2016-21, + asset list
    python3 runs/profit/sip_data.py daily        # raw daily bars 2016-21 of every such ticker, with the split-adjusted close
    python3 runs/profit/sip_data.py check        # counts only; no price, no return

Why the brute force: Alpaca's asset list misses names that died before it kept records (TWX, YHOO, LNKD are absent),
but the bar endpoint still answers for them and silently drops unknown tickers. Asking for yearly bars of ALL 475,254
one-to-four letter strings on sample days therefore lists the tickers that traded then, dead or alive. Longer and
dotted tickers (GOOGL, BRK.B) come from the asset list (active + inactive, not OTC), so a five-letter name that died
before the asset list began is missing: a small, known hole.

All files are raw (adjustment=raw): the rule is intraday and its filters are in dollars of the day. Work files live
on local disk (WORK); finished tables are copied to the shared folder (RAW).
"""
from __future__ import annotations

import itertools
import re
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
FIRST, LAST = "2016-01-01", "2021-12-31"            # choosing years only; 2022 on is sealed
YEARLY = RAW / "symbols_sampled_2016_21.parquet"
ASSETS = RAW / "assets_2026-12-03.csv"
DAILY = RAW / "daily_raw_2016_2021.parquet"


def _assets():
    k, s = A._keys()
    out = []
    for st in ("active", "inactive"):
        req = urllib.request.Request(f"https://paper-api.alpaca.markets/v2/assets?status={st}&asset_class=us_equity",
                                     headers={"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s})
        for a in json.load(urllib.request.urlopen(req, timeout=120)):
            out.append({"symbol": a["symbol"], "name": a.get("name", ""), "exchange": a.get("exchange", ""), "status": st})
    return pd.DataFrame(out)


SAMPLE_DATES = [f"{y}-{m}" for y in range(2016, 2022) for m in ("02-10", "05-10", "08-10", "11-10")]


def _sample_days():
    """The first SPY trading day on or after each sample date (one a quarter, 2016-21)."""
    spy = sorted(r["t"][:10] for _, r in A.pages("bars", ["SPY"], "2016-01-01", "2021-12-31", timeframe="1Day"))
    return [next(d for d in spy if d >= s) for s in SAMPLE_DATES]


def _batch_day(args):
    day, batch = args
    return [(s, day, r["v"]) for s, r in A.pages("bars", batch, day, day, timeframe="1Day", adjustment="raw")]


def symbols():
    """Every ticker with a daily bar on one of 24 sample days (one a quarter, 2016-21).

    A yearly-bar request pages by the daily bars under it (about 40 yearly rows a page), which made the full-range
    enumeration a matter of hours; one single-day request answers a whole batch in one page instead. Cost: a ticker
    that lived less than a quarter between two sample days is missed. 2022 on is not enumerated (sealed; a look
    would need its own pass).
    """
    RAW.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    assets = _assets()
    assets.to_csv(ASSETS, index=False)
    L = string.ascii_uppercase
    brute = ["".join(p) for n in (1, 2, 3, 4) for p in itertools.product(L, repeat=n)]
    extra = sorted(x for x in set(assets.loc[assets["exchange"] != "OTC", "symbol"]) - set(brute)
                   if re.fullmatch(r"[A-Z]{1,5}(\.[A-Z]{1,2})?", x))
    allsym = brute + extra
    batches = [allsym[i:i + 2500] for i in range(0, len(allsym), 2500)]
    jobs = [(d, b) for d in _sample_days() for b in batches]
    rows = []
    with ThreadPoolExecutor(8) as ex:
        for k, got in enumerate(ex.map(_batch_day, jobs)):
            rows.extend(got)
            if k % 200 == 0:
                print(f"request {k + 1}/{len(jobs)} rows {len(rows)}", flush=True)
    df = pd.DataFrame(rows, columns=["symbol", "date", "volume"])
    df.to_parquet(YEARLY, index=False)
    print("wrote", YEARLY, len(df), "rows,", df["symbol"].nunique(), "symbols;", len(extra), "long or dotted asked")


def candidates() -> list[str]:
    return sorted(pd.read_parquet(YEARLY)["symbol"].unique())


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
    print("sampled:", len(y), "rows,", y["symbol"].nunique(), "symbols")
    print(y.groupby(y["date"].str[:4])["symbol"].nunique().to_string())
    if DAILY.exists():
        d = load_daily()
        print("daily:", len(d), "rows,", d["symbol"].nunique(), "symbols,", d["date"].min().date(), "..", d["date"].max().date())
        print(d.groupby(d["date"].dt.year)["symbol"].nunique().to_string())


if __name__ == "__main__":
    {"symbols": symbols, "daily": daily, "check": check}[sys.argv[1]]()
