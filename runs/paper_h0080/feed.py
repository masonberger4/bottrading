"""Forward data for the H0080 paper test: free Yahoo futures bars (about 10 minutes delayed), one contract at a time.

Yahoo keeps 1m bars for about 30 days (8 days a request) and 5m bars for about 60 days, so `update()` must run at least
every few weeks; each run appends what is new to the per-contract files in STORE/raw. `front()` joins the contracts with
the engine's own roll rule (18:00 New York on the Thursday eight days before the third Friday of the expiry month) and
back-adjusts the older contract by the spread on the last shared bar before the roll, so the newest contract keeps its
real prices, the same as the fixed-roll Databento files (mentorship/databento_extra.back_adjust).
"""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

STORE = Path("/mnt/project-files/mentorship/paper_h0080/")
NY = "America/New_York"
SUFFIX = {"ES": ".CME", "NQ": ".CME", "YM": ".CBT"}
MONTHS = {3: "H", 6: "M", 9: "U", 12: "Z"}
URL = "https://query1.finance.yahoo.com/v8/finance/chart/{t}"
UA = {"User-Agent": "Mozilla/5.0"}


def third_friday(y: int, m: int) -> pd.Timestamp:
    d = pd.Timestamp(year=y, month=m, day=1)
    return d + pd.Timedelta(days=(4 - d.dayofweek) % 7 + 14)


def roll_time(y: int, m: int) -> pd.Timestamp:
    """When the contract expiring in (y, m) stops being the front: 18:00 on the Thursday of the week before expiry."""
    return (third_friday(y, m) - pd.Timedelta(days=8)).tz_localize(NY) + pd.Timedelta(hours=18)


def contracts(start: pd.Timestamp, end: pd.Timestamp) -> list[tuple[str, pd.Timestamp, pd.Timestamp]]:
    """(month code + 2-digit year, front from, front until) for every contract that is the front between start and end."""
    out, prev = [], None
    for y in range(start.year - 1, end.year + 2):
        for m in (3, 6, 9, 12):
            r = roll_time(y, m)
            if prev is not None and r > start and prev < end:
                out.append((f"{MONTHS[m]}{y % 100:02d}", prev, r))
            prev = r
    return out


def ticker(sym: str, code: str) -> str:
    return f"{sym}{code}{SUFFIX[sym]}"


def fetch(tk: str, interval: str, p1: int | None = None, p2: int | None = None, rng: str | None = None) -> pd.DataFrame:
    q = {"interval": interval, "includePrePost": "true"}
    if rng:
        q["range"] = rng
    else:
        q["period1"], q["period2"] = p1, p2
    for k in range(4):
        try:
            r = requests.get(URL.format(t=tk), params=q, headers=UA, timeout=30)
            if r.status_code == 200:
                break
        except requests.RequestException:
            pass
        time.sleep(2 ** k)
    else:
        raise RuntimeError(f"Yahoo fetch failed for {tk} {interval}")
    res = r.json()["chart"]["result"]
    if not res or "timestamp" not in res[0]:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    q0 = res[0]["indicators"]["quote"][0]
    df = pd.DataFrame({k: q0[k] for k in ("open", "high", "low", "close", "volume")},
                      index=pd.to_datetime(res[0]["timestamp"], unit="s", utc=True).tz_convert(NY))
    df = df.dropna(subset=["open", "high", "low", "close"])
    step = int(interval[:-1])
    df = df[(df.index.second == 0) & (df.index.minute % step == 0)]        # the last row can be a live quote, not a bar
    return df[~df.index.duplicated(keep="last")].sort_index()


def update(syms=("ES", "NQ", "YM"), now: pd.Timestamp | None = None) -> dict:
    """Pull what Yahoo still has for the current and the next contract and append it to the stored files. The bar still
    forming is never stored."""
    now = now or pd.Timestamp.now(tz=NY)
    raw = STORE / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    got = {}
    cs = contracts(now - pd.Timedelta(days=60), now + pd.Timedelta(days=30))
    for sym in syms:
        for code, _, _ in cs:
            tk = ticker(sym, code)
            parts = {"5m": [fetch(tk, "5m", rng="60d")], "1m": []}
            t = now - pd.Timedelta(days=29, hours=12)
            while t < now:
                t2 = min(now, t + pd.Timedelta(days=7))
                parts["1m"].append(fetch(tk, "1m", int(t.timestamp()), int(t2.timestamp())))
                t = t2
            for iv, fr in parts.items():
                new = pd.concat([f for f in fr if len(f)]) if any(len(f) for f in fr) else None
                if new is None:
                    continue
                new = new[new.index + pd.Timedelta(minutes=int(iv[:-1])) <= now]
                path = raw / f"{tk}_{iv}.parquet"
                if path.exists():
                    old = pd.read_parquet(path)
                    new = pd.concat([old[~old.index.isin(new.index)], new])
                new = new[~new.index.duplicated(keep="last")].sort_index()
                new.to_parquet(path)
                got[f"{tk}_{iv}"] = (len(new), str(new.index[0]), str(new.index[-1]))
    return got


def front(sym: str, iv: str, store: Path = STORE) -> pd.DataFrame:
    """Front-contract bars from the stored files, back-adjusted at each roll (columns open, high, low, close, volume, adj)."""
    files = sorted((store / "raw").glob(f"{sym}???{SUFFIX[sym]}_{iv}.parquet"))
    if not files:
        raise FileNotFoundError(f"no stored {iv} bars for {sym}")
    data = {f.name[len(sym):len(sym) + 3]: pd.read_parquet(f) for f in files}
    lo = min(d.index[0] for d in data.values())
    hi = max(d.index[-1] for d in data.values())
    pieces = []
    for code, a, b in contracts(lo, hi):
        if code in data:
            d = data[code]
            pieces.append((code, b, d[(d.index >= a) & (d.index < b)]))
    pieces = [p for p in pieces if len(p[2])]
    out, adj = [], 0.0
    for j in range(len(pieces) - 1, -1, -1):                   # newest first: it keeps its real prices
        code, b, d = pieces[j]
        if j < len(pieces) - 1:
            nxt = data[pieces[j + 1][0]]
            both = d.index.intersection(nxt.index)
            if len(both):
                adj += float(nxt.close[both[-1]] - d.close[both[-1]])
            else:
                adj += float(pieces[j + 1][2].open.iloc[0] - d.close.iloc[-1])
        d = d.copy()
        d[["open", "high", "low", "close"]] += adj
        d["adj"] = adj
        out.append(d)
    return pd.concat(out[::-1])


if __name__ == "__main__":
    for k, v in update().items():
        print(k, v)
