"""Underlying prices for the Kalshi range contracts (lane KM, file KM2). Free public data, no account.

    python -m runs.profit.kalshi_model.px_data coinbase BTC-USD     # 1-minute candles, a parquet per month

Coinbase is one of the exchanges inside the CF Benchmarks index the bitcoin contracts settle on, and it quotes in
dollars. SEAL: nothing dated 2026 is requested. Raw files live outside the repo (RAW).
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests

RAW = Path(os.environ.get("KALSHI_PX_RAW", "/mnt/project-files/mentorship/data/kalshi_px/"))
FIRST, LAST = "2021-01-01", "2025-12-31"

_s = requests.Session()
_s.headers["User-Agent"] = "research-client"


def _candles(product: str, a: pd.Timestamp, b: pd.Timestamp) -> list:
    wait = 1.0
    for i in range(40):
        try:
            r = _s.get(f"https://api.exchange.coinbase.com/products/{product}/candles",
                       params={"granularity": 60, "start": a.strftime("%Y-%m-%dT%H:%M:%SZ"),
                               "end": b.strftime("%Y-%m-%dT%H:%M:%SZ")}, timeout=60)
            if r.status_code == 200:
                return r.json()
            last = f"{r.status_code} {r.text[:80]}"
        except requests.RequestException as e:
            last = repr(e)[:120]
        time.sleep(wait)
        wait = min(wait * 1.6, 30)
    raise RuntimeError(f"{product} {a}: gave up; {last}")


def download_coinbase(product: str, pace: float = 0.12) -> None:
    out = RAW / "coinbase"
    out.mkdir(parents=True, exist_ok=True)
    months = pd.date_range(FIRST, pd.Timestamp(LAST) + pd.Timedelta(days=1), freq="MS")
    end_all = pd.Timestamp(LAST) + pd.Timedelta(days=1)
    for m in months:
        f = out / f"{product}_{m:%Y%m}.parquet"
        if f.exists() or m >= end_all:
            continue
        stop = min(m + pd.offsets.MonthBegin(1), end_all)
        rows, a = [], m
        while a < stop:
            b = min(a + pd.Timedelta(minutes=299), stop - pd.Timedelta(minutes=1))
            rows += _candles(product, a, b)                 # [time, low, high, open, close, volume], newest first
            a = b + pd.Timedelta(minutes=1)
            time.sleep(pace)
        d = pd.DataFrame(rows, columns=["t", "low", "high", "open", "close", "volume"]).drop_duplicates("t")
        d["ts"] = pd.to_datetime(d.pop("t"), unit="s", utc=True)
        d = d[(d["ts"] >= m.tz_localize("UTC")) & (d["ts"] < stop.tz_localize("UTC"))].sort_values("ts")
        tmp = f.with_suffix(".tmp")
        d.to_parquet(tmp, index=False)
        tmp.rename(f)
        print(f"{f.name}: {len(d)} minutes", flush=True)


def load_coinbase(product: str) -> pd.DataFrame:
    fs = sorted((RAW / "coinbase").glob(f"{product}_*.parquet"))
    return pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True).sort_values("ts").reset_index(drop=True)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "coinbase":
        download_coinbase(sys.argv[2])
    else:
        print(__doc__)
