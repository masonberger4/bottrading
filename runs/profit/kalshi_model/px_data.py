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


def download_yahoo(symbols=("^GSPC", "^NDX", "SPY", "QQQ")) -> None:
    """Daily closes (raw) and cash dividends, 2021-06-01..2025-12-31, one csv per symbol."""
    import json
    out = RAW / "yahoo"
    out.mkdir(parents=True, exist_ok=True)
    p1 = int(pd.Timestamp("2021-06-01", tz="UTC").timestamp())
    p2 = int(pd.Timestamp("2026-01-01", tz="UTC").timestamp())
    for sym in symbols:
        r = _s.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{requests.utils.quote(sym)}",
                   params={"period1": p1, "period2": p2, "interval": "1d", "events": "div"},
                   headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
        r.raise_for_status()
        res = r.json()["chart"]["result"][0]
        off = res["meta"]["gmtoffset"]
        day = pd.to_datetime([t + off for t in res["timestamp"]], unit="s").normalize()
        d = pd.DataFrame({"day": day, "close": res["indicators"]["quote"][0]["close"]}).dropna()
        div = {pd.Timestamp(int(k) + off, unit="s").normalize(): v["amount"]
               for k, v in (res.get("events", {}).get("dividends") or {}).items()}
        d["div"] = d["day"].map(div).fillna(0.0)
        d = d[d["day"] <= pd.Timestamp(LAST)]
        d.to_csv(out / f"{sym.strip('^')}.csv", index=False)
        print(sym, len(d), d["day"].min().date(), d["day"].max().date(), "dividends:", int((d["div"] > 0).sum()))
        time.sleep(1)


def load_yahoo(sym: str) -> pd.DataFrame:
    return pd.read_csv(RAW / "yahoo" / f"{sym}.csv", parse_dates=["day"])


EARLY_CLOSE = pd.to_datetime(["2021-11-26", "2022-11-25", "2023-07-03", "2023-11-24", "2024-07-03", "2024-11-29",
                              "2024-12-24", "2025-07-03", "2025-11-28", "2025-12-24"])   # 13:00 closes: not traded


def load_minutes(symbol: str) -> pd.DataFrame:
    """SPY or QQQ 1-minute bars (Alpaca SIP, raw), downloaded by the stocks-in-play thread for this lane."""
    fs = sorted(Path("/mnt/project-files/mentorship/data/alpaca_sip/minute_spy_qqq/").glob("spy_qqq_1min_*.parquet"))
    d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    d = d[d["symbol"] == symbol].rename(columns={"timestamp": "ts"})[["ts", "close"]]
    return d[d["ts"] < pd.Timestamp("2026-01-01", tz="UTC")].sort_values("ts").reset_index(drop=True)


def load_coinbase(product: str) -> pd.DataFrame:
    fs = sorted((RAW / "coinbase").glob(f"{product}_*.parquet"))
    return pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True).sort_values("ts").reset_index(drop=True)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "coinbase":
        download_coinbase(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == "yahoo":
        download_yahoo()
    else:
        print(__doc__)
