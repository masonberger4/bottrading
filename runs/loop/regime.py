"""Improvement loop: market-condition columns on H0188's table (cycle 41, D62). Mase 2026-12-03 03:56 UTC: "maybe it
would have worked if we layered other factors like economic calendar, smt divergence, rising or lowering interest
rate environment, bull market vs bear market". The coordinator made a one-time exception to D40 (no layers on a
retired parent) for this one pre-registered family.

Table `regime` = the `liq` table row for row (H0188 is `tf == '15m' and swept == 1`, outcome r_l) with its context
columns (which already hold `news_any`, `news_big`, `smt_al`) plus columns that use only data complete before the
entry's trading day starts:

    python3 runs/loop/regime.py              # about 20 seconds a market
    python3 runs/loop/regime.py --days       # share of trading days in each state by year (no outcome)
    python3 runs/loop/regime.py --diagnose   # H0188 on 2016-18 ONLY, split by each condition (the burned look; a
                                             # diagnosis, not a selection; nothing from 2019-22 or later is printed)

The measures were fixed on 2026-12-03 before any outcome was split by them ("our interpretation": ICT gives no rule):
- rate_up  = 1 when the 2-year Treasury yield (FRED series DGS2, daily) on the last day strictly before the trading
             date is above its value 63 observations (about three months) earlier; 0 when at or below.
- bull     = 1 when the market's previous session close is above the mean of the 200 session closes ending with it
             (18:00-17:00 sessions of the fixed-roll file); 0 when at or below. `trend_al` = 1 when the trade is on that
             side (long in a bull state, short in a bear state), else 0.
- news_any = 1 on a day with a release in macro_risk_dates.csv (enrich.py; `news_big` = CPI, employment, FOMC).
- smt_al   = 1 when ES / NQ / YM diverged in the trade's direction in the 60 minutes before the entry, -1 against,
             0 none (enrich.py).
Known limit (D27): prices are back-adjusted, so the 200-session comparison is on adjusted closes; the adjustment moves
the close and its average together and rarely changes the side.
DGS2: free download from https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS2 (2026-12-03), saved at
/mnt/project-files/mentorship/data/rates/DGS2.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

SRC = E.OUT.parent / "liq"
OUT = E.OUT.parent / "regime"
DGS2 = Path("/mnt/project-files/mentorship/data/rates/DGS2.csv")
RATE_N, MA_N = 63, 200
H0188 = "tf == '15m' and swept == 1"
STATES = ["rate_up == 1", "rate_up == 0", "bull == 1", "bull == 0", "trend_al == 1", "trend_al == 0", "news_any == 1", "news_any == 0",
          "smt_al == 1", "smt_al == 0", "smt_al == -1"]


def rate_state(dates: pd.Series) -> np.ndarray:
    r = pd.read_csv(DGS2)
    r.columns = ["d", "y"]
    r = r[pd.to_numeric(r["y"], errors="coerce").notna()].copy()
    r["d"], r["y"] = pd.to_datetime(r["d"]).astype("datetime64[ns]"), r["y"].astype(float)
    r["rate_up"] = np.where(r["y"].shift(RATE_N).notna(), (r["y"] > r["y"].shift(RATE_N)).astype(float), np.nan)
    q = pd.DataFrame({"d": pd.to_datetime(dates).astype("datetime64[ns]").to_numpy(), "i": np.arange(len(dates))}).sort_values("d")
    return pd.merge_asof(q, r[["d", "rate_up"]].sort_values("d"), on="d", allow_exact_matches=False).sort_values("i")["rate_up"].to_numpy()


def bull_by_day(daily: pd.DataFrame) -> pd.Series:
    c = daily["close"]
    ma = c.rolling(MA_N).mean()
    s = pd.Series(np.where(ma.notna(), (c > ma).astype(float), np.nan), index=pd.to_datetime(daily.index))
    return s.shift(1)                                       # known before the session starts


def build(sym: str) -> None:
    ev = pd.read_parquet(SRC / f"events_{sym}.parquet")
    ctx = pd.read_parquet(SRC / f"ctx_{sym}.parquet")
    assert len(ev) == len(ctx)
    day = pd.to_datetime(ev["date"]).astype("datetime64[ns]")
    ctx["rate_up"] = rate_state(day)
    ctx["bull"] = bull_by_day(E.bars(E.load(sym), 1380)).reindex(day).to_numpy()
    d = ev["dir"].to_numpy()
    ctx["trend_al"] = np.where(np.isnan(ctx["bull"]), np.nan, ((d > 0) == (ctx["bull"] == 1)).astype(float))
    OUT.mkdir(parents=True, exist_ok=True)
    ev.to_parquet(OUT / f"events_{sym}.parquet")
    ctx.to_parquet(OUT / f"ctx_{sym}.parquet")
    print(f"{sym}: {len(ev)} rows", flush=True)


def _load():
    import cycle
    return cycle.load_events(folder=OUT)


def days() -> None:
    ev = _load()
    x = ev[(ev["ctrl"] == 0) & (ev["date"] <= "2022-12-31")].query(H0188)
    d = x.drop_duplicates(["sym", "date"])
    print("share of H0188 market-days in each state, by year (no outcome):")
    print(d.assign(y=d["date"].dt.year).groupby("y")[["rate_up", "bull", "news_any", "news_big"]].mean().round(2).to_string())
    x = x[x["date"] >= "2019-01-01"]
    print("H0188 entries 2019-22 per state:", {q: int(len(x.query(q))) for q in STATES})


def diagnose() -> None:
    import gates as G
    ev = _load()
    print("H0188 on 2016-18 only (the look already used, H0226), by condition: entries, net R, t")
    for q in [""] + STATES:
        r = G.evaluate(ev, f"({H0188})" + (f" and {q}" if q else ""), "r_l", "extra")
        print(f"  {q or 'all':<16} {r['events']:>6} {r['r_net']:+.3f} {r['t']:+.2f}  ${r['usd_1k']:,.0f}")


if __name__ == "__main__":
    if "--days" in sys.argv:
        days()
    elif "--diagnose" in sys.argv:
        diagnose()
    else:
        for s in ("ES", "NQ", "YM"):
            build(s)
