"""KM1, the lane's own look at sealed 2026 (rule: LOOK_KM1.md, pushed before anything dated 2026 was requested).

Row KM0001 of PREREG_KM1.md exactly as written, on climate days 2025-12-31..2026-12-01. One run.

    python -m runs.profit.kalshi_model.look_km1 markets    # 2026 market records of the eight cities' series
    python -m runs.profit.kalshi_model.look_km1 trades     # their day-ahead trades (to the start of the climate day)
    python -m runs.profit.kalshi_model.look_km1 weather    # National Blend runs and climate reports of 2026
    python -m runs.profit.kalshi_model.look_km1 build      # structure, tape, positions, counts (no result read)
    python -m runs.profit.kalshi_model.look_km1 score      # THE LOOK, once

Everything of the look lives in its own folders (LOOK data, LOOK work); the choosing-year files are not touched.
"""
from __future__ import annotations

import gzip
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FIRST, LAST = "2025-12-31", "2026-12-01"
LOOK = Path(os.environ.get("KM_LOOK_DATA", "/home/user/km_look/kalshi"))
CHOOSE_DATA = Path("/mnt/project-files/mentorship/data/kalshi/")
CHOOSE_WORK = Path("/home/user/km_work")
os.environ.update({"KM_LAST": LAST, "KALSHI_DATA": str(LOOK), "KM_WORK": "/home/user/km_look/work",
                   "KM_SEAL_FROM": "2026-12-04T00:00:00Z", "KM_LAST_DAY": LAST, "KM_FIRST_DAY": FIRST})

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from runs.profit.kalshi import kalshi_data as kd  # noqa: E402
from runs.profit.kalshi_model import score_km1 as S  # noqa: E402
from runs.profit.kalshi_model import wx_data as wd  # noqa: E402

OUT = S.OUT


# ---------------------------------------------------------------- downloads (public endpoints, no account)
def _in_window(m) -> bool:
    d = S._day_of(m.get("event_ticker") or "")
    return (not pd.isna(d)) and pd.Timestamp(FIRST) <= d <= pd.Timestamp(LAST)


def download_markets() -> None:
    LOOK.mkdir(parents=True, exist_ok=True)
    seen = {}
    for series in sorted(S.SERIES):
        for path, extra in (("/historical/markets", {}), ("/markets", {"status": "settled"})):
            cursor, pages = "", 0
            while True:
                p = {"series_ticker": series, "limit": 1000, **extra}
                if cursor:
                    p["cursor"] = cursor
                d = kd.get(path, p)
                ms = d.get("markets") or []
                days = [S._day_of(m.get("event_ticker") or "") for m in ms]
                for m in ms:
                    if _in_window(m):
                        seen[m["ticker"]] = {k: m.get(k) for k in kd.KEEP}
                cursor = d.get("cursor") or ""
                pages += 1
                # both lists come newest first: stop once a whole page is older than the window
                if not ms or not cursor or all((not pd.isna(x)) and x < pd.Timestamp(FIRST) for x in days):
                    break
            print(series, path, "pages", pages, "markets kept so far", len(seen), flush=True)
    with gzip.open(LOOK / "markets_by_ticker.jsonl.gz", "wt") as f:
        for m in seen.values():
            f.write(json.dumps(m, separators=(",", ":")) + "\n")
    print("market records written:", len(seen))


def _ticker_trades(job) -> list:
    ticker, max_ts = job
    rows, ids = [], set()
    # the archive holds trades made before 2026-10-04, the live tier the later ones; near the cutoff ask both
    cut = 1791072000                                             # 2026-10-04T00:00:00Z (GET /historical/cutoff)
    paths = ("/historical/trades",) if max_ts < cut - 86400 else \
        ("/markets/trades",) if max_ts > cut + 3 * 86400 else ("/historical/trades", "/markets/trades")
    for path in paths:
        cursor = ""
        while True:
            p = {"ticker": ticker, "limit": 1000, "max_ts": max_ts}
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


def download_trades(workers: int = 6) -> None:
    """Trades of each market up to the start of its climate day (the entry window ends there), a file per climate
    day, written once and complete."""
    ms = [m for m in S._records(("ticker", "event_ticker")) if S._series_of(m["ticker"]) in S.SERIES]
    d = pd.DataFrame(ms)
    d["day"] = d["event_ticker"].map(S._day_of)
    d["city"] = d["ticker"].map(S._series_of).map(S.SERIES)
    off = d["city"].map({c: v[1] for c, v in wd.CITIES.items()})
    start = (d["day"] + pd.to_timedelta(off, unit="h")).dt.tz_localize("UTC")
    d["max_ts"] = ((start - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1) + 60).astype(int)
    total = 0
    with ThreadPoolExecutor(workers) as ex:
        for day, g in d.groupby("day"):
            out = LOOK / "trades" / str(day.year) / f"{day.date()}.parquet"
            if out.exists():
                continue
            rows = [r for part in ex.map(_ticker_trades, zip(g["ticker"], g["max_ts"])) for r in part]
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


def download_weather() -> None:
    wd.download_mos(models=("NBS",))
    wd.download_cli()


def build() -> None:
    S.build_structure()
    S.build_tape()
    S.build_positions()
    S.counts()


# ---------------------------------------------------------------- the look
def capped(p: pd.DataFrame, scale: float) -> pd.Series:
    """Dollar result of each position when its size is capped by the contracts in the trade behind the entry.
    scale 1 = $1,000 a day, 0.1 = $100 a day. The taker fee is rounded up to a cent on the order."""
    want = np.maximum(np.floor(p["usd"] * scale / p["cost"] + S.EPS), 1.0)
    c = np.minimum(want, p["count"])
    fee = np.ceil(S.TAKER * c * p["cost"] * (1 - p["cost"]) * 100 - 1e-6) / 100
    return c * (p["payoff"] - p["cost"]) - fee


def capacity_table(p: pd.DataFrame, label: str) -> pd.DataFrame:
    p = p.copy()
    p["full"] = p["usd"] * p["r"]
    p["cap1000"], p["cap100"] = capped(p, 1.0), capped(p, 0.1)
    span = (p["day"].max() - p["day"].min()).days + 1
    rows = []
    for name, g in [("ALL", p)] + [(k, x) for k, x in p.groupby("city")]:
        s = S.stats_of(g)
        rows.append({"set": label, "city": name, "n": len(g), "mean_r": s.get("mean_r"), "t": s.get("t"),
                     "usd_year_uncapped_1k": g["full"].sum() / span * 365,
                     "usd_year_capped_1k": g["cap1000"].sum() / span * 365,
                     "usd_year_capped_100": g["cap100"].sum() / span * 365,
                     "covers_1k": float((g["count"] * g["cost"] >= g["usd"]).mean()),
                     "covers_100": float((g["count"] * g["cost"] >= g["usd"] / 10).mean())})
    return pd.DataFrame(rows)


def score() -> None:
    pos = pd.read_parquet(S.WORK / "positions.parquet")
    priced = pd.read_parquet(S.WORK / "priced.parquet")
    y = S.load_outcomes(set(priced["ticker"]))
    p1 = S.row_frame(pos, y, "A_m05", None, False)
    p2 = S.row_frame(pos, y, "A_m05", None, True)
    s1, s2 = S.stats_of(p1), S.stats_of(p2)
    R = pd.DataFrame([{"id": "KML001", "name": "LOOK 2026: A taker, margin 5c, band 5-95c (row KM0001 as written)", **s1},
                      {"id": "KML002", "name": "LOOK 2026: the same, paying one cent more (row KM0002)", **s2}])
    pd.set_option("display.width", 250)
    print("THE LOOK, climate days", FIRST, "to", LAST)
    print(R[["id", "n", "days", "mean_r", "se", "t", "t_city_month", "win", "avg_cost", "cents", "edge_at_entry",
             "usd_year", "usd_total", "dd", "sharpe", "first", "last"]].round(4).to_string(index=False))
    ok = bool(s1["mean_r"] > 0 and s1["t"] >= 1.5 and s2["mean_r"] > 0)
    v = "PASSED" if ok else "FAILED"
    print(f"\nRULE (LOOK_KM1.md): KM0001 positive with t >= 1.5 by climate day AND one cent worse still positive: {v}")

    print("\n--- information only: by quarter (row KM0001)")
    g = pd.DataFrame({str(k): S.stats_of(x) for k, x in p1.groupby(p1["day"].dt.to_period("Q"))}).T
    print(g[["n", "days", "mean_r", "t", "win", "avg_cost", "cents", "usd_total"]].astype(float).round(3).to_string())
    print("\n--- information only: by run hour")
    g = pd.DataFrame({str(k): S.stats_of(x) for k, x in p1.groupby("key")}).T
    print(g[["n", "days", "mean_r", "t", "cents", "usd_total"]].astype(float).round(3).to_string())

    # the same capacity table for the choosing years, from the positions already scored
    S.META, S.SEAL_FROM = CHOOSE_DATA / "markets_by_ticker.jsonl.gz", pd.Timestamp("2026-01-01T00:00:00Z")
    cpos = pd.read_parquet(CHOOSE_WORK / "positions.parquet")
    cpos = cpos[cpos["rule"] == "A_m05"]
    c1 = S.row_frame(cpos, S.load_outcomes(set(cpos["ticker"])), "A_m05", None, False)
    T = pd.concat([capacity_table(p1, "look 2026"), capacity_table(c1, "choosing 2021-25"),
                   capacity_table(c1[c1["day"] >= S.HALF_B], "choosing 2025 only")], ignore_index=True)
    print("\n--- information only: dollars a year with each position capped by the contracts traded behind its entry")
    print(T.round(3).to_string(index=False))
    T.to_csv(OUT / "km1_look_capacity.csv", index=False)
    R.to_csv(OUT / "km1_look_rows.csv", index=False)
    write_look_rows(R, v)


def write_look_rows(R: pd.DataFrame, v: str) -> None:
    """Appends the two look rows (ids KML, not counted). Other lines are left byte for byte."""
    import csv
    import io
    reg = S.HERE.parent / "registry.csv"
    with open(reg, newline="") as fh:
        lines = [ln for ln in fh.read().splitlines(keepends=True) if not ln.startswith("KML")]
    if not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    cols = lines[0].strip().split(",")
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    for _, r in R.iterrows():
        row = {"id": r["id"], "date": "2026-12-04", "prereg": "LOOK_KM1", "name": r["name"],
               "window": f"{r['first']}..{r['last']}", "days": str(int(r["days"])), "sharpe": str(round(r["sharpe"], 3)),
               "t": str(round(r["t"], 2)), "usd_year_1k_day": str(int(round(r["usd_year"]))),
               "usd_total_1k_day": str(int(round(r["usd_total"]))), "dd_1k_day": str(int(round(r["dd"]))),
               "judged": "look row (not counted)" if r["id"] == "KML001" else "no",
               "verdict": f"LOOK {v}" if r["id"] == "KML001" else "reported"}
        w.writerow([row.get(c, "") for c in cols])
    with open(reg, "w", newline="") as fh:
        fh.write("".join(lines) + buf.getvalue())
    print("look rows written:", len(R))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"markets": download_markets, "trades": download_trades, "weather": download_weather, "build": build,
     "score": score}.get(cmd, lambda: print(__doc__))()
