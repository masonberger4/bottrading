"""KM2 bitcoin, the lane's own look at sealed 2026 (rule: LOOK_KM2.md, pushed before any 2026 bitcoin data was requested).

Row KM0023 of PREREG_KM2.md exactly as written, expiries on New York dates 2025-12-31..2026-12-01. One run.

    python -m runs.profit.kalshi_model.look_km2 markets    # 2026 market records of BTC, BTCD, KXBTC, KXBTCD (traded only)
    python -m runs.profit.kalshi_model.look_km2 trades     # their trades from 12 hours to 30 minutes before each expiry
    python -m runs.profit.kalshi_model.look_km2 prices     # Coinbase BTC-USD minutes of 2026
    python -m runs.profit.kalshi_model.look_km2 build      # structure, tape, positions, counts (no result read)
    python -m runs.profit.kalshi_model.look_km2 score      # THE LOOK, once

The index class is closed and is not touched: no SPY, QQQ or futures file is opened here.
"""
from __future__ import annotations

import gzip
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FIRST, LAST = "2025-12-31", "2026-12-01"                 # New York dates of the expiry
LOOK = Path(os.environ.get("KM_LOOK2_DATA", "/home/user/km_look2/kalshi"))
CHOOSE_DATA = Path("/mnt/project-files/mentorship/data/kalshi/")
CHOOSE_WORK = Path("/home/user/km_work/km2")
os.environ.update({"KALSHI_DATA": str(LOOK), "KM_WORK": "/home/user/km_look2/work",
                   "KM_SEAL_FROM": "2026-12-04T00:00:00Z"})

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from runs.profit.kalshi import kalshi_data as kd  # noqa: E402
from runs.profit.kalshi_model import px_data as pxd  # noqa: E402
from runs.profit.kalshi_model import px_model as pm  # noqa: E402
from runs.profit.kalshi_model import score_km1 as S  # noqa: E402
from runs.profit.kalshi_model import score_km2 as K  # noqa: E402
from runs.profit.kalshi_model.look_common import capacity_table, write_look_rows  # noqa: E402

pxd.LAST = "2026-12-02"                                  # Coinbase minutes to the end of the window
K.LAST_EXPIRY = pd.Timestamp("2026-12-02T05:00:00Z")     # expiries to the end of New York's 2026-12-01
COIN = sorted(s for s, u in K.SERIES.items() if u == "BTC")
CUT = 1791072000                                         # 2026-10-04T00:00:00Z: archive / live tier (GET /historical/cutoff)


def _ny_day(close_time: str):
    return pd.Timestamp(close_time).tz_convert("America/New_York").tz_localize(None).normalize()


# ---------------------------------------------------------------- downloads (public endpoints, no account)
def download_markets() -> None:
    LOOK.mkdir(parents=True, exist_ok=True)
    seen, untraded = {}, 0
    a, b = pd.Timestamp(FIRST), pd.Timestamp(LAST)
    for series in COIN:
        for path, extra in (("/historical/markets", {}), ("/markets", {"status": "settled"})):
            cursor, pages = "", 0
            while True:
                p = {"series_ticker": series, "limit": 1000, **extra}
                if cursor:
                    p["cursor"] = cursor
                d = kd.get(path, p)
                ms = d.get("markets") or []
                days = [_ny_day(m["close_time"]) for m in ms if m.get("close_time")]
                for m in ms:
                    if m.get("close_time") and a <= _ny_day(m["close_time"]) <= b and m["ticker"] not in seen:
                        if float(m.get("volume_fp") or 0) > 0:
                            seen[m["ticker"]] = {k: m.get(k) for k in kd.KEEP}
                        else:
                            untraded += 1
                cursor = d.get("cursor") or ""
                pages += 1
                if pages % 50 == 0:
                    print(" ", series, path, "pages", pages, "kept", len(seen), flush=True)
                # both lists come newest first: stop once a whole page is older than the window
                if not ms or not cursor or (days and max(days) < a):
                    break
            print(series, path, "pages", pages, "traded markets kept so far", len(seen), "untraded", untraded, flush=True)
    with gzip.open(LOOK / "markets_by_ticker.jsonl.gz", "wt") as f:
        for m in seen.values():
            f.write(json.dumps(m, separators=(",", ":")) + "\n")
    print("market records written:", len(seen), "untraded markets left out:", untraded)


def _ticker_trades(job) -> list:
    ticker, min_ts, max_ts = job
    paths = ("/historical/trades",) if max_ts < CUT - 86400 else \
        ("/markets/trades",) if min_ts > CUT + 86400 else ("/historical/trades", "/markets/trades")
    rows, ids = [], set()
    for path in paths:
        cursor = ""
        while True:
            p = {"ticker": ticker, "limit": 1000, "min_ts": min_ts, "max_ts": max_ts}
            if cursor:
                p["cursor"] = cursor
            d = kd.get(path, p)
            tr = d.get("trades") or []
            for t in tr:
                if t["trade_id"] not in ids:
                    ids.add(t["trade_id"])
                    rows.append((t["ticker"], t["created_time"], t["yes_price_dollars"], t["count_fp"],
                                 t["taker_side"] == "yes", bool(t.get("is_block_trade"))))
            cursor = d.get("cursor") or ""
            if not tr or not cursor:
                break
    return rows


def download_trades(workers: int = 8) -> None:
    """Trades of each market from 12 hours to 30 minutes before its expiry (the whole entry window, a minute of
    slack each side), a file per New York expiry day, written once and complete."""
    d = pd.DataFrame(list(S._records(("ticker", "close_time"))))
    ex = pd.to_datetime(d["close_time"], utc=True, format="ISO8601")
    sec = (ex - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)
    d["min_ts"] = (sec - K.COIN_MAX_H * 3600 - 60).astype(int)
    d["max_ts"] = (sec - K.CUTOFF_MIN * 60 + 60).astype(int)
    d["day"] = ex.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    total = 0
    with ThreadPoolExecutor(workers) as pool:
        for day, g in d.groupby("day"):
            out = LOOK / "trades" / str(day.year) / f"{day.date()}.parquet"
            if out.exists():
                continue
            rows = [r for part in pool.map(_ticker_trades, zip(g["ticker"], g["min_ts"], g["max_ts"])) for r in part]
            df = pd.DataFrame(rows, columns=["ticker", "created_time", "yes_price", "count", "taker_yes", "block"])
            df["ts"] = pd.to_datetime(df.pop("created_time"), utc=True, format="ISO8601")
            df["yes_price"] = df["yes_price"].astype("float64")
            df["count"] = df["count"].astype("float64")
            df = df.sort_values("ts", kind="stable").reset_index(drop=True)
            out.parent.mkdir(parents=True, exist_ok=True)
            tmp = out.with_suffix(".tmp")
            df.to_parquet(tmp, index=False)
            tmp.rename(out)
            total += len(df)
            print(day.date(), len(g), "markets", len(df), "trades; total", total, flush=True)


def download_prices() -> None:
    pxd.download_coinbase("BTC-USD")


def build() -> None:
    d = K.build_structure()
    d = d[(d["why"] == "") & (d["cls"] == "coin")]
    print("coin markets in the look:", len(d), "expiry days:", d["day"].nunique(), d["day"].min(), d["day"].max())
    tape = K.build_tape()
    t = K.priced_trades(tape, d.reset_index(drop=True), {"BTC": pm.coin_model()})
    t.to_parquet(K.WORK / "priced.parquet", index=False)
    pos = S.positions_of(t)
    pos = pos[pos["rule"] == "A_m05"].assign(cls="coin")
    pos.to_parquet(K.WORK / "positions.parquet", index=False)
    print("trades in the entry window with a model price:", len(t), "markets:", t["ticker"].nunique(),
          "days:", t["day"].nunique())
    print("lead rule positions:", len(pos), "days:", pos["day"].nunique(), "by quarter:",
          pos.groupby(pos["day"].dt.to_period("Q")).size().to_dict())


# ---------------------------------------------------------------- the look
def stale_lines(p: pd.DataFrame, priced: pd.DataFrame, label: str) -> pd.DataFrame:
    """Information only (coordinator's request): the row restricted to entries whose model price is under 10
    seconds old, to entries whose trade was not part of a burst, and to both."""
    age = (p["ts"] - p["ts"].dt.floor("min")) / pd.Timedelta(seconds=1)      # seconds since the minute bar closed
    n_sec = priced.groupby([priced["close_time"], priced["ts"].dt.floor("s")]).size().rename("n_sec")
    key = pd.MultiIndex.from_arrays([p["ticker"].map(priced.drop_duplicates("ticker").set_index("ticker")["close_time"]),
                                     p["ts"].dt.floor("s")])
    alone = n_sec.reindex(key).to_numpy() <= 1
    fresh = (age < 10).to_numpy()
    rows = []
    for name, m in (("all entries", np.ones(len(p), bool)), ("model price under 10 s old", fresh),
                    ("trade alone in its second", alone), ("both", fresh & alone),
                    ("neither (stale and in a burst)", ~fresh & ~alone)):
        s = S.stats_of(p[m])
        rows.append({"set": label, "entries": name, "n": int(m.sum()), "share": float(m.mean()), "days": s.get("days"),
                     "mean_r": s.get("mean_r"), "t": s.get("t"), "cents": s.get("cents"), "win": s.get("win"),
                     "avg_cost": s.get("avg_cost")})
    return pd.DataFrame(rows)


def score() -> None:
    pos = pd.read_parquet(K.WORK / "positions.parquet")
    priced = pd.read_parquet(K.WORK / "priced.parquet")
    y = S.load_outcomes(set(priced["ticker"]))
    p1 = S.row_frame(pos, y, "A_m05", None, False)
    p2 = S.row_frame(pos, y, "A_m05", None, True)
    s1, s2 = S.stats_of(p1), S.stats_of(p2)
    R = pd.DataFrame([{"id": "KML003", "name": "LOOK 2026: coin taker, margin 5c, band 5-95c (row KM0023 as written)", **s1},
                      {"id": "KML004", "name": "LOOK 2026: the same, paying one cent more (row KM0024)", **s2}])
    pd.set_option("display.width", 250)
    print("THE LOOK, bitcoin, expiries on New York dates", FIRST, "to", LAST)
    print(R[["id", "n", "days", "mean_r", "se", "t", "t_city_month", "win", "avg_cost", "cents", "edge_at_entry",
             "usd_year", "usd_total", "dd", "sharpe", "first", "last"]].round(4).to_string(index=False))
    ok = bool(s1["mean_r"] > 0 and s1["t"] >= 1.5 and s2["mean_r"] > 0)
    v = "PASSED" if ok else "FAILED"
    print(f"\nRULE (LOOK_KM2.md): KM0023 positive with t >= 1.5 by expiry day AND one cent worse still positive: {v}")

    print("\n--- information only: by quarter (row KM0023)")
    g = pd.DataFrame({str(k): S.stats_of(x) for k, x in p1.groupby(p1["day"].dt.to_period("Q"))}).T
    print(g[["n", "days", "mean_r", "t", "win", "avg_cost", "cents", "usd_total"]].astype(float).round(3).to_string())

    def left_of(p, pr):
        ex = p["ticker"].map(pr.drop_duplicates("ticker").set_index("ticker")["close_time"])
        return pd.cut((ex - p["ts"]) / pd.Timedelta(minutes=1), [29, 35, 45, 60, 120, 360, 721])
    p1 = p1.assign(left=left_of(p1, priced))

    # the same lines for the choosing years, from the positions already scored
    S.META, S.SEAL_FROM = CHOOSE_DATA / "markets_by_ticker.jsonl.gz", pd.Timestamp("2026-01-01T00:00:00Z")
    cpos = pd.read_parquet(CHOOSE_WORK / "positions.parquet")
    cpos = cpos[(cpos["rule"] == "A_m05") & (cpos["cls"] == "coin")]
    cpriced = pd.read_parquet(CHOOSE_WORK / "priced.parquet", columns=["ticker", "ts", "close_time", "cls"])
    cpriced = cpriced[cpriced["cls"] == "coin"]
    c1 = S.row_frame(cpos, S.load_outcomes(set(cpos["ticker"])), "A_m05", None, False)
    c1 = c1.assign(left=left_of(c1, cpriced))

    print("\n--- information only: stale-quote lines (model price age; bursts)")
    st = pd.concat([stale_lines(p1, priced, "look 2026"), stale_lines(c1, cpriced, "choosing 2024-25"),
                    stale_lines(c1[c1["day"] >= S.HALF_B], cpriced, "choosing 2025 only")], ignore_index=True)
    print(st.round(4).to_string(index=False))
    T = pd.concat([capacity_table(p1, "look 2026", "left"), capacity_table(c1, "choosing 2024-25", "left"),
                   capacity_table(c1[c1["day"] >= S.HALF_B], "choosing 2025 only", "left")], ignore_index=True)
    print("\n--- information only: dollars a year with each position capped by the contracts traded behind its entry,"
          " in total and by minutes to expiry")
    print(T.round(3).to_string(index=False))
    st.to_csv(S.OUT / "km2_look_stale.csv", index=False)
    T.to_csv(S.OUT / "km2_look_capacity.csv", index=False)
    R.to_csv(S.OUT / "km2_look_rows.csv", index=False)
    write_look_rows(R, v, "LOOK_KM2", "KML003")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"markets": download_markets, "trades": download_trades, "prices": download_prices, "build": build,
     "score": score}.get(cmd, lambda: print(__doc__))()
