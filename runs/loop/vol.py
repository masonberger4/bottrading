"""Improvement loop: volatility regime columns (cycle 16 batch `c16_vol.json`, design log D33).

Why: the two rules taken outside 2019-22 (H0080, H0188) made money in 2016 and 2019-22 and lost in 2017-18, the calm
years. This asks, on 2019-22 only, whether the near-miss rules earn their result on wide-range days.

Table `vol` = the `liq` table row for row (15m / 60m promoted arrays and the sweep rows, with r_b and r_l), plus regime
columns that use only data complete before the entry's trading day starts (18:00 the evening before).

    python3 runs/loop/vol.py              # about 20 seconds a market

The three measures were fixed on 2026-12-02 before any outcome was split by them:
- atr20_hi  = 1 when the market's own 20-session average daily range (high - low as a percent of the close, 18:00-17:00
              sessions, through the previous session) is above its median over the 252 sessions before that.
- atr20_top = 1 when that same 20-session average is in the top third of its previous 252 sessions (stricter).
- vix_hi    = 1 when the VIX closed at 20 or more on the last cash day before the entry's trading day.
Raw values are kept as atr20_pct, atr20_rank (share of the previous 252 sessions below it) and vix_prev.
Rows with under 272 sessions of history have blank flags (none in 2019-22; data starts 2016).

Known limit (D27): prices are back-adjusted, so a range as a percent of the close is understated in early years. The
ATR flags compare the measure with its own last 252 sessions, where that ratio hardly moves; vix_hi does not use prices.

VIX: free daily history from Cboe, saved at /mnt/project-files/mentorship/data/vix/VIX_History.csv
(https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv, downloaded 2026-12-02).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

SRC = E.OUT.parent / "liq"
OUT = E.OUT.parent / "vol"
VIX = Path("/mnt/project-files/mentorship/data/vix/VIX_History.csv")
ATR_N, HIST_N, VIX_LEVEL, TOP = 20, 252, 20.0, 2 / 3


def regime_by_day(daily: pd.DataFrame) -> pd.DataFrame:
    """Per trading date: the regime values known before that session starts. `daily` has high / low / close by date."""
    rng = (daily["high"] - daily["low"]) / daily["close"] * 100
    atr = rng.rolling(ATR_N).mean().shift(1)                # through the previous session
    hist = atr.shift(1)                                     # the 252 sessions before that one
    med = hist.rolling(HIST_N).median()
    rank = atr.rolling(HIST_N + 1).apply(lambda w: float((w[:-1] < w[-1]).mean()), raw=True)
    ok = med.notna() & rank.notna()
    out = pd.DataFrame({"atr20_pct": atr, "atr20_rank": rank.where(ok)}, index=pd.to_datetime(daily.index))
    out["atr20_hi"] = np.where(ok, (atr > med).astype(float), np.nan)
    out["atr20_top"] = np.where(ok, (rank >= TOP).astype(float), np.nan)
    return out


def vix_prev(dates: pd.Series, path: Path = VIX) -> np.ndarray:
    """The VIX close of the last cash day strictly before each trading date."""
    v = pd.read_csv(path)
    v = pd.DataFrame({"d": pd.to_datetime(v["DATE"], format="%m/%d/%Y").astype("datetime64[ns]"), "vix_prev": v["CLOSE"].astype(float)}).sort_values("d")
    q = pd.DataFrame({"d": pd.to_datetime(dates).astype("datetime64[ns]").to_numpy(), "i": np.arange(len(dates))}).sort_values("d")
    m = pd.merge_asof(q, v, on="d", allow_exact_matches=False).sort_values("i")
    return m["vix_prev"].to_numpy()


def build(sym: str):
    daily = E.bars(E.load(sym), 1380)
    reg = regime_by_day(daily)
    ev = pd.read_parquet(SRC / f"events_{sym}.parquet")
    ctx = pd.read_parquet(SRC / f"ctx_{sym}.parquet")
    assert len(ev) == len(ctx)
    day = pd.to_datetime(ev["date"]).astype("datetime64[ns]")
    for k in reg.columns:
        ctx[k] = reg[k].reindex(day).to_numpy()
    ctx["vix_prev"] = vix_prev(day)
    ctx["vix_hi"] = np.where(np.isnan(ctx["vix_prev"]), np.nan, (ctx["vix_prev"] >= VIX_LEVEL).astype(float))
    OUT.mkdir(parents=True, exist_ok=True)
    ev.to_parquet(OUT / f"events_{sym}.parquet")
    ctx.to_parquet(OUT / f"ctx_{sym}.parquet")
    d = pd.DataFrame({"y": day.dt.year, "date": day, **{k: ctx[k] for k in ("atr20_hi", "atr20_top", "vix_hi")}}).drop_duplicates("date")
    print(f"{sym}: {len(ev)} rows; share of trading days flagged, by year:")
    print(d.groupby("y")[["atr20_hi", "atr20_top", "vix_hi"]].mean().round(2).to_string(), flush=True)


if __name__ == "__main__":
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s)
