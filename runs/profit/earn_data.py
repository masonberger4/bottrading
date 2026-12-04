"""Profit lane, earnings lane (E1): the free Nasdaq earnings calendar, raw download and THE LOADER.

    python3 runs/profit/earn_data.py download [first] [last]   # one row per (date, symbol); resumable
    python3 runs/profit/earn_data.py check                     # counts by year; no return, no price

What the source is (checked 2026-12-03): https://api.nasdaq.com/api/calendar/earnings?date=YYYY-MM-DD, Zacks-sourced.
Each row: symbol, eps, consensus forecast, % surprise, number of estimates, fiscal quarter, name, market cap, time.
Three facts that limit it (see PREREG_E1.md):
  * it is keyed to TODAY's symbols: an old row survives only if its ticker still exists (the same company, or another
    company or fund that took the ticker later; name and market cap are today's holder's, not the announcer's).
    Companies whose ticker is gone are missing. It is a survivor list with reused-ticker noise.
  * `time` is "time-not-supplied" on every historical row: before or after the bell is unknown.
  * the surprise is as stored today (not a point-in-time file).
The raw file holds every year (the seal is on RETURNS; a calendar row is not a return). Sealed-year rows are never
joined to a price outside `earn_prices.py`'s guarded loader.
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
import time
import urllib.request
from datetime import date, timedelta
from pathlib import Path

RAW = Path("/mnt/project-files/mentorship/data/nasdaq_earnings")
FILE = RAW / "calendar_2009_2026.csv.gz"
URL = "https://api.nasdaq.com/api/calendar/earnings?date={d}"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
COLS = ["date", "symbol", "eps", "epsForecast", "surprise", "noOfEsts", "fiscalQuarterEnding", "time", "name", "marketCap"]


def fetch(d: str, tries: int = 5):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(URL.format(d=d), headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=40) as r:
                j = json.loads(r.read().decode("utf-8"))
            if (j.get("status") or {}).get("rCode") != 200:
                raise RuntimeError(f"rCode {(j.get('status') or {}).get('rCode')}")
            return (j.get("data") or {}).get("rows") or []
        except Exception as e:                                   # noqa: BLE001
            last = e
            time.sleep(2.0 * (k + 1))
    raise RuntimeError(f"{d}: {last}")


def download(first: str, last: str, work: Path, workers: int = 6):
    """Weekdays first..last into `work`/YYYY-MM-DD.json (local disk), then one gz csv on the shared folder."""
    from concurrent.futures import ThreadPoolExecutor
    work.mkdir(parents=True, exist_ok=True)
    d, end, todo = date.fromisoformat(first), date.fromisoformat(last), []
    while d <= end:
        if d.weekday() < 5 and not (work / f"{d.isoformat()}.json").exists():
            todo.append(d.isoformat())
        d += timedelta(days=1)

    def one(ds):
        try:
            (work / f"{ds}.json").write_text(json.dumps(fetch(ds)))
            return None
        except Exception as e:                                   # noqa: BLE001
            return f"FAIL {e}"

    bad = 0
    with ThreadPoolExecutor(workers) as ex:
        for k, r in enumerate(ex.map(one, todo), 1):
            if r:
                bad += 1
                print(r, flush=True)
            if k % 200 == 0:
                print(todo[k - 1], k, "of", len(todo), "days", bad, "failed", flush=True)
    print("done", len(todo), "days", bad, "failed", flush=True)
    consolidate(work)


def consolidate(work: Path):
    RAW.mkdir(parents=True, exist_ok=True)
    k = 0
    with gzip.open(FILE, "wt", newline="", encoding="utf-8") as g:
        w = csv.writer(g)
        w.writerow(COLS)
        for f in sorted(work.glob("*.json")):
            for r in json.loads(f.read_text()):
                w.writerow([f.stem] + [(r.get(c) or "") for c in COLS[1:]])
                k += 1
    print("wrote", FILE, k, "rows", flush=True)


def _num(s):
    s = (s or "").replace("$", "").replace(",", "").strip()
    if s in ("", "N/A"):
        return float("nan")
    neg = s.startswith("(") and s.endswith(")")
    try:
        v = float(s.strip("()"))
    except ValueError:
        return float("nan")
    return -v if neg else v


def calendar():
    """Every calendar row, typed. Event facts only (no price, no return)."""
    import pandas as pd
    df = pd.read_csv(FILE, dtype=str, keep_default_na=False)
    df["date"] = pd.to_datetime(df["date"])
    for c in ("eps", "epsForecast", "surprise", "noOfEsts"):
        df[c] = df[c].map(_num)
    return df.drop_duplicates(["date", "symbol"]).reset_index(drop=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "download":
        first = sys.argv[2] if len(sys.argv) > 2 else "2009-01-01"
        last = sys.argv[3] if len(sys.argv) > 3 else date.today().isoformat()
        download(first, last, Path(sys.argv[4]) if len(sys.argv) > 4 else Path("/tmp/nasdaq_cal"))
    elif cmd == "consolidate":
        consolidate(Path(sys.argv[2]))
    else:
        c = calendar()
        g = c.groupby(c["date"].dt.year)
        print(g.agg(rows=("symbol", "size"), symbols=("symbol", "nunique"),
                    with_surprise=("surprise", lambda s: int(s.notna().sum()))).to_string())
