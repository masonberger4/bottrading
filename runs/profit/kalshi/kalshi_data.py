"""Kalshi public data: downloader and loader (profit lane, Kalshi favorites; thread "Test Kalshi favorites strategy").

Public, unauthenticated endpoints of https://api.elections.kalshi.com/trade-api/v2 only. No account, no orders.
Raw files live outside the repo (RAW below). This is the only module that names the raw folder.

    python -m runs.profit.kalshi.kalshi_data series       # series list (category, fee type)
    python -m runs.profit.kalshi.kalshi_data trades 2021-06-01 2025-12-31   # the whole public tape, a file per day
    python -m runs.profit.kalshi.kalshi_data meta         # market records for every ticker on the tape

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
RAW = Path(os.environ.get("KALSHI_RAW", "/mnt/project-files/mentorship/data/kalshi/"))     # shared project folder
WORK = Path(os.environ.get("KALSHI_WORK", "/home/user/kalshi_data"))                       # derived files (shards, positions): local, rebuildable
SEAL_FROM = "2026-01-01T00:00:00Z"          # close_time >= this is sealed (PREREG_K1.md)
KEEP = ("ticker", "event_ticker", "market_type", "open_time", "close_time", "settlement_ts",
        "expected_expiration_time", "latest_expiration_time", "can_close_early", "volume_fp",
        "open_interest_fp", "result", "settlement_value_dollars", "last_price_dollars", "strike_type",
        "price_level_structure", "status", "title", "yes_sub_title", "floor_strike", "cap_strike")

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
                raise RuntimeError(f"{path} {str(params)[:300]}: {last}")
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


TRADES = RAW / "trades"                 # one parquet per UTC day: trades/YYYY/YYYY-MM-DD.parquet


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


META = RAW / "markets_by_ticker.jsonl.gz"


def read_jsonl_gz(path: Path) -> list:
    """Lines of an appended gzip jsonl file. A run that was killed leaves a cut last member: whatever it still
    yields is kept and a cut last line is dropped."""
    import zlib
    raw = path.read_bytes()
    out, pos = bytearray(), 0
    while pos < len(raw):
        d = zlib.decompressobj(31)
        try:
            out += d.decompress(raw[pos:])
        except zlib.error:
            break
        if not d.eof:
            break
        pos = len(raw) - len(d.unused_data)
    rows = []
    for line in out.split(b"\n"):
        if line:
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
    return rows


def _rewrite_meta(rows: list) -> None:
    tmp = META.with_suffix(".tmp")
    with gzip.open(tmp, "wt") as f:
        for m in rows:
            f.write(json.dumps(m, separators=(",", ":")) + "\n")
    tmp.replace(META)


def tape_days() -> list:
    return sorted(TRADES.glob("*/*.parquet"))


def download_market_meta(batch: int = 150) -> None:
    """Market records for every non-combo ticker on the tape (the full market list is tens of millions of
    untraded markets, so it is not paged). Appends; a ticker already in the file is not asked again."""
    import pandas as pd
    have = set()
    if META.exists():
        rows = read_jsonl_gz(META)
        _rewrite_meta(rows)                         # heals a file cut by a killed run
        have = {m["ticker"] for m in rows}
    want = set()
    for fp in tape_days():
        t = pd.read_parquet(fp, columns=["ticker"])["ticker"]
        want.update(x for x in t.astype(str).unique() if not x.startswith("KXMVE"))
    todo = sorted(want - have)
    print(f"tickers on tape {len(want)}, already have {len(have)}, to fetch {len(todo)}", flush=True)
    single = [t for t in todo if "," in t]            # a comma in a ticker breaks the tickers= list
    todo = [t for t in todo if "," not in t]
    missing = 0
    with gzip.open(META, "at") as f:
        def put(m):
            f.write(json.dumps({k: m.get(k) for k in KEEP}, separators=(",", ":")) + "\n")
        chunks, cur, size = [], [], 0                  # a request line over about 8 kB is refused (414)
        for t in todo:
            if cur and (len(cur) >= batch or size + len(t) + 3 > 5000):
                chunks.append(cur)
                cur, size = [], 0
            cur.append(t)
            size += len(t) + 3
        if cur:
            chunks.append(cur)
        for i, chunk in enumerate(chunks):
            d = get("/historical/markets", {"tickers": ",".join(chunk), "limit": 1000})
            got = set()
            for m in d.get("markets") or []:
                put(m)
                got.add(m["ticker"])
            single += sorted(set(chunk) - got)
            if i % 50 == 0:
                f.flush()
                print(f"  batch {i + 1}/{len(chunks)}", flush=True)
        for tk in single:                              # one by one: the archive, then the live tier
            m = None
            for path in ("/historical/markets/", "/markets/"):
                try:
                    m = get(path + requests.utils.quote(tk, safe=""), {}).get("market")
                except RuntimeError:
                    m = None
                if m:
                    break
            if m:
                put(m)
            else:
                f.write(json.dumps({"ticker": tk, "status": "no_record"}) + "\n")
                missing += 1
    print(f"done; asked one by one: {len(single)}; no record anywhere: {missing}", flush=True)


def load_markets():
    """Market records as a DataFrame. Results of markets that closed on or after SEAL_FROM are blanked here,
    so nothing downstream can read a sealed outcome."""
    import pandas as pd
    rows = {m["ticker"]: m for m in read_jsonl_gz(META)}
    df = pd.DataFrame(list(rows.values()))
    for c in ("open_time", "close_time", "settlement_ts", "expected_expiration_time", "latest_expiration_time"):
        df[c] = pd.to_datetime(df[c], utc=True, format="ISO8601", errors="coerce")
    df["volume"] = pd.to_numeric(df["volume_fp"], errors="coerce")
    df["settle_value"] = pd.to_numeric(df["settlement_value_dollars"], errors="coerce")
    sealed = ~(df["close_time"] < pd.Timestamp(SEAL_FROM))          # NaT counts as sealed
    df["sealed"] = sealed
    df.loc[sealed, ["result", "settle_value", "last_price_dollars", "settlement_ts"]] = None
    return df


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
    elif cmd == "meta":
        download_market_meta()
    elif cmd == "trades":
        download_trades(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
