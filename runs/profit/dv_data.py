"""Profit lane DV1 (dividend calendar price pressure): the free Nasdaq dividend calendar, 2016-21 only.

    python3 runs/profit/dv_data.py calendar     # one request per weekday, resumable; no price, no return
    python3 runs/profit/dv_data.py check        # counts only

Source: https://api.nasdaq.com/api/calendar/dividends?date=YYYY-MM-DD (no account; a generic client). Each row is one
dividend listed under its EX-DATE with the payment, record and announcement dates and the cash amount. Only ex-dates
inside the choosing window are asked for: 2022 on is sealed for this lane (PREREG_DV1.md) and never requested.
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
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


# ---- second source (PREREG_DV1.md, addendum 1): digrin.com dividend tables, for names not listed on Nasdaq ----
DIG = RAW / "dividends_digrin_2016_2021.parquet"
SCREENER = Path("/mnt/project-files/mentorship/data/nasdaq_screener/sectors_2026-12-03.csv")
CAND = WORK / "digrin_candidates.csv"
_ROW = re.compile(r"<tr>\s*<td>(\d{4}-\d\d-\d\d)</td>\s*<td>(\d{4}-\d\d-\d\d)</td>\s*<td>\s*([0-9.]+)\s*USD", re.S)


def parse_digrin(html: str) -> list:
    """(ex-date, pay date, amount) for ex-dates inside the choosing window only; nothing else of the page is read."""
    return [(a, b, float(c)) for a, b, c in _ROW.findall(html) if FIRST <= a <= LAST]


def _dig(sym: str):
    f = WORK / "dig" / f"{sym}.json"
    if f.exists():
        return sym, 0
    url = f"https://www.digrin.com/stocks/detail/{sym.replace('.', '-')}/"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    err = None
    for k in range(4):
        try:
            rows = parse_digrin(urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace"))
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                rows = []
                break
            err = e
            time.sleep(3 + 5 * k)
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(3 + 5 * k)
    else:
        print("FAILED", sym, err, flush=True)
        return sym, -1
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows))
    tmp.rename(f)
    return sym, len(rows)


def digrin(part: str = "all"):
    (WORK / "dig").mkdir(parents=True, exist_ok=True)
    syms = list(pd.read_csv(CAND)["symbol"])
    if part == "back":
        syms = syms[::-1]
    n = bad = 0
    with ThreadPoolExecutor(4) as ex:
        for k, (s, got) in enumerate(ex.map(_dig, syms)):
            n += max(got, 0)
            bad += got < 0
            if k % 250 == 0:
                print(f"symbol {k + 1}/{len(syms)} new rows {n} failed {bad}", flush=True)
    if bad or part != "all":
        print("failed", bad, "; run `digrin` again to resume and write the table")
        return
    out = [(s, a, b, c) for s in syms for a, b, c in json.loads((WORK / "dig" / f"{s}.json").read_text())]
    df = pd.DataFrame(out, columns=["symbol", "ex_date", "pay_date", "amount"])
    for c in ("ex_date", "pay_date"):
        df[c] = pd.to_datetime(df[c])
    df.to_parquet(DIG, index=False)
    print("wrote", DIG, len(df), "rows,", df["symbol"].nunique(), "symbols of", len(syms), "asked")


def load_events_source(use_digrin: bool = True) -> pd.DataFrame:
    """Calendar rows plus digrin rows (name from the screener); the calendar wins on the same symbol and ex-date."""
    cal = load_calendar()[["symbol", "name", "ex_date", "pay_date", "announce_date", "amount"]].assign(adj=False)
    if not use_digrin:
        return cal
    names = pd.read_csv(SCREENER).drop_duplicates("symbol").set_index("symbol")["name"]
    d = pd.read_parquet(DIG)
    d["name"] = d["symbol"].map(names).fillna("")
    d["announce_date"] = pd.NaT
    d["adj"] = True                                # digrin amounts are split-adjusted to today (addendum 2)
    key = set(zip(cal["symbol"], cal["ex_date"]))
    d = d[[k not in key for k in zip(d["symbol"], d["ex_date"])]]
    return pd.concat([cal, d[cal.columns]], ignore_index=True)


def crosscheck() -> float:
    """Dates only: on (symbol, ex-date) pairs both sources have, the share with the same pay date."""
    cal, d = load_calendar(), pd.read_parquet(DIG)
    m = cal.merge(d, on=["symbol", "ex_date"], suffixes=("", "_dig"))
    both_syms = set(cal["symbol"]) & set(d["symbol"])
    c2 = cal[cal["symbol"].isin(both_syms)]
    share = float((m["pay_date"] == m["pay_date_dig"]).mean()) if len(m) else float("nan")
    print(f"symbols in both {len(both_syms)}; calendar events of those {len(c2)}; matched on ex-date {len(m)} "
          f"({len(m) / max(len(c2), 1):.1%}); same pay date {share:.1%}; same amount "
          f"{float(((m['amount'] - m['amount_dig']).abs() < 0.0051).mean()):.1%}")
    return share


def check():
    df = load_calendar()
    print(len(df), "rows", df["symbol"].nunique(), "symbols")
    print(df.groupby(df["ex_date"].dt.year).size().to_string())
    print("missing pay date", int(df["pay_date"].isna().sum()), "missing announce", int(df["announce_date"].isna().sum()))


if __name__ == "__main__":
    {"calendar": calendar, "check": check, "digrin": digrin, "crosscheck": crosscheck}[sys.argv[1]](*sys.argv[2:])
