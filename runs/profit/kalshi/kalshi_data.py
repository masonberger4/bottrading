"""Kalshi public data: downloader and loader (profit lane, Kalshi favorites; thread "Test Kalshi favorites strategy").

Public, unauthenticated endpoints of https://api.elections.kalshi.com/trade-api/v2 only. No account, no orders.
Raw files live outside the repo (RAW below). This is the only module that names the raw folder.

    python -m runs.profit.kalshi.kalshi_data markets      # every settled non-combo market (metadata)
    python -m runs.profit.kalshi.kalshi_data series       # series list (category, fee type)
    python -m runs.profit.kalshi.kalshi_data trades       # full tape of each market in the pre-registered sample

SEAL: PREREG_K1.md seals every market that closed on or after SEAL_FROM. `load_markets` drops them and
`download_trades` refuses them unless the caller passes the look flag, which only the coordinator's approval sets.
"""
from __future__ import annotations

import gzip
import json
import os
import sys
import time
from pathlib import Path

import requests

BASE = "https://api.elections.kalshi.com/trade-api/v2"
RAW = Path(os.environ.get("KALSHI_RAW", "/home/user/kalshi_data/raw"))
SEAL_FROM = "2026-01-01T00:00:00Z"          # close_time >= this is sealed (PREREG_K1.md)
KEEP = ("ticker", "event_ticker", "market_type", "open_time", "close_time", "settlement_ts",
        "expected_expiration_time", "latest_expiration_time", "can_close_early", "volume_fp",
        "open_interest_fp", "result", "settlement_value_dollars", "last_price_dollars", "strike_type",
        "price_level_structure", "status", "title", "yes_sub_title")

_s = requests.Session()
_s.headers["User-Agent"] = "research-client"


def get(path: str, params: dict, tries: int = 400) -> dict:
    """GET with a short fixed wait on 429 (the bucket refills continuously) and backoff on 5xx / network errors."""
    wait, last = 0.5, ""
    for i in range(tries):
        try:
            r = _s.get(BASE + path, params=params, timeout=60)
            if r.status_code == 200:
                return r.json()
            last = f"{r.status_code} {r.text[:120]}"
            if r.status_code == 429:
                time.sleep(0.3)
                continue
            if r.status_code not in (500, 502, 503, 504):
                raise RuntimeError(f"{path} {params}: {last}")
        except requests.RequestException as e:
            last = repr(e)[:160]
        print(f"  retry {i} {path}: {last}", flush=True)
        time.sleep(wait)
        wait = min(wait * 2, 30)
    raise RuntimeError(f"{path} {params}: gave up after {tries} tries; last: {last}")


def _page_all(path: str, key: str, params: dict, out: Path, keep=None, pace: float = 0.0) -> int:
    """Page a list endpoint to a gzip jsonl file. Resumable through a .cursor side file."""
    cur_file = out.with_suffix(out.suffix + ".cursor")
    cursor = cur_file.read_text().strip() if cur_file.exists() else ""
    if cursor == "DONE":
        return 0
    n = 0
    with gzip.open(out, "at") as f:
        while True:
            p = dict(params)
            if cursor:
                p["cursor"] = cursor
            t0 = time.time()
            d = get(path, p)
            rows = d.get(key) or []
            for m in rows:
                f.write(json.dumps({k: m.get(k) for k in keep} if keep else m, separators=(",", ":")) + "\n")
            n += len(rows)
            cursor = d.get("cursor") or ""
            if not rows or not cursor:
                break
            f.flush()
            cur_file.write_text(cursor)
            if n % 50000 < len(rows):
                print(f"  {out.name}: {n} rows", flush=True)
            dt = time.time() - t0
            if dt < pace:
                time.sleep(pace - dt)
    cur_file.write_text("DONE")
    return n


def download_markets() -> None:
    """Every settled non-combo market: the archive first, then the live tier (settled after the cutoff)."""
    RAW.mkdir(parents=True, exist_ok=True)
    n = _page_all("/historical/markets", "markets", {"limit": 1000, "mve_filter": "exclude"},
                  RAW / "markets_historical.jsonl.gz", KEEP)
    print("historical markets:", n)
    n = _page_all("/markets", "markets", {"limit": 1000, "mve_filter": "exclude", "status": "settled"},
                  RAW / "markets_live_settled.jsonl.gz", KEEP)
    print("live settled markets:", n)


TRADES = RAW.parent / "trades"          # one parquet per UTC day: trades/YYYY/YYYY-MM-DD.parquet


def _day_trades(day) -> list:
    """Every trade of one UTC day from the archive (newest first), one page at a time."""
    import datetime as dt
    a = int(dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc).timestamp())
    b = a + 86400
    lo = dt.datetime.fromtimestamp(a, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    hi = dt.datetime.fromtimestamp(b, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    rows, cursor = [], ""
    while True:
        p = {"limit": 1000, "min_ts": a - 1, "max_ts": b + 1}
        if cursor:
            p["cursor"] = cursor
        d = get("/historical/trades", p)
        tr = d.get("trades") or []
        for t in tr:
            ct = t["created_time"]
            if lo <= ct[:19] < hi:                     # the window overlaps a second each side; keep the day only
                rows.append((t["ticker"], ct, t["yes_price_dollars"], t["count_fp"],
                             t["taker_side"] == "yes", bool(t.get("is_block_trade"))))
        cursor = d.get("cursor") or ""
        if not tr or not cursor:
            return rows


def download_trades(first: str, last: str, look: bool = False) -> None:
    """The whole public tape, day by day, oldest first. Resumable (a day's file is written once, complete).
    Refuses sealed days (PREREG_K1.md) unless look=True, which only the coordinator's approval sets."""
    import datetime as dt
    import pandas as pd
    d0, d1 = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    if not look and d1 >= dt.date.fromisoformat(SEAL_FROM[:10]):
        raise SystemExit("sealed: trades on or after " + SEAL_FROM[:10] + " are not downloaded without the look flag")
    day = d0
    while day <= d1:
        out = TRADES / str(day.year) / f"{day}.parquet"
        if not out.exists():
            t0 = time.time()
            rows = _day_trades(day)
            df = pd.DataFrame(rows, columns=["ticker", "created_time", "yes_price", "count", "taker_yes", "block"])
            df["ts"] = pd.to_datetime(df.pop("created_time"), utc=True, format="ISO8601")
            df["yes_price"] = df["yes_price"].astype("float64")
            df["count"] = df["count"].astype("float64")
            df["ticker"] = df["ticker"].astype("category")
            df = df.sort_values("ts", kind="stable").reset_index(drop=True)
            out.parent.mkdir(parents=True, exist_ok=True)
            tmp = out.with_suffix(".tmp")
            df.to_parquet(tmp, index=False)
            tmp.rename(out)
            print(f"{day} {len(df)} trades {time.time() - t0:.0f}s", flush=True)
        day += dt.timedelta(days=1)


def download_series() -> None:
    d = get("/series", {"include_volume": "true"})
    (RAW / "series.json").write_text(json.dumps(d))
    print("series:", len(d.get("series") or []))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "markets":
        download_markets()
    elif cmd == "series":
        download_series()
    elif cmd == "trades":
        download_trades(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
