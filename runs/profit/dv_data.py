"""Profit lane DV1 (dividend calendar price pressure): the free Nasdaq dividend calendar, 2016-21 only.

    python3 runs/profit/dv_data.py calendar     # one request per weekday, resumable; no price, no return
    python3 runs/profit/dv_data.py check        # counts only

Source: https://api.nasdaq.com/api/calendar/dividends?date=YYYY-MM-DD (no account; a generic client). Each row is one
dividend listed under its EX-DATE with the payment, record and announcement dates and the cash amount. Only ex-dates
inside the choosing window are asked for: 2022 on is sealed for this lane (PREREG_DV1.md) and never requested.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

RAW = Path("/mnt/project-files/mentorship/data/nasdaq_dividends")
WORK = Path("/home/user/dv_work")
FIRST, LAST = "2016-01-01", "2021-12-31"          # ex-dates asked for; choosing years only
CAL = RAW / "dividends_2016_2021.parquet"
COLS = {"symbol": "symbol", "companyName": "name", "dividend_Ex_Date": "ex_date", "payment_Date": "pay_date",
        "record_Date": "record_date", "announcement_Date": "announce_date", "dividend_Rate": "amount",
        "indicated_Annual_Dividend": "annual"}


def _get(day: str):
    f = WORK / "cal" / f"{day}.json"
    if f.exists():
        return day, 0
    url = f"https://api.nasdaq.com/api/calendar/dividends?date={day}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    for k in range(5):
        try:
            d = json.load(urllib.request.urlopen(req, timeout=40))
            rows = (d.get("data") or {}).get("calendar", {}).get("rows") or []
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(rows))
            tmp.rename(f)
            return day, len(rows)
        except Exception as e:  # noqa: BLE001
            time.sleep(2 + 3 * k)
            err = e
    print("FAILED", day, err, flush=True)
    return day, -1


def calendar():
    (WORK / "cal").mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    days = [d.strftime("%Y-%m-%d") for d in pd.bdate_range(FIRST, LAST)]
    n = bad = 0
    with ThreadPoolExecutor(4) as ex:
        for k, (day, got) in enumerate(ex.map(_get, days)):
            n += max(got, 0)
            bad += got < 0
            if k % 200 == 0:
                print(f"day {k + 1}/{len(days)} new rows {n} failed {bad}", flush=True)
    if bad:
        print("some days failed; run again to resume")
        return
    out = []
    for d in days:
        for r in json.loads((WORK / "cal" / f"{d}.json").read_text()):
            out.append({v: r.get(k) for k, v in COLS.items()})
    df = pd.DataFrame(out)
    for c in ("ex_date", "pay_date", "record_date", "announce_date"):
        df[c] = pd.to_datetime(df[c], format="%m/%d/%Y", errors="coerce")
    for c in ("amount", "annual"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[(df["ex_date"] >= FIRST) & (df["ex_date"] <= LAST)].drop_duplicates()
    df.to_parquet(CAL, index=False)
    print("wrote", CAL, len(df), "rows,", df["symbol"].nunique(), "symbols")


def load_calendar() -> pd.DataFrame:
    return pd.read_parquet(CAL)


def check():
    df = load_calendar()
    print(len(df), "rows", df["symbol"].nunique(), "symbols")
    print(df.groupby(df["ex_date"].dt.year).size().to_string())
    print("missing pay date", int(df["pay_date"].isna().sum()), "missing announce", int(df["announce_date"].isna().sum()))


if __name__ == "__main__":
    {"calendar": calendar, "check": check}[sys.argv[1]]()
