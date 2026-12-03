"""Improvement loop: volume as an input (table `volume`). Every idea before this one used only price and time.

Table `volume` = existing event rows (5m / 15m / 60m array rows from the array table, real and random-level, and every sweep
row) with volume columns added to the context, so nothing is rebuilt and the shared tables are not touched. Written to
.../loop/volume/{events,ctx}_{SYM}.parquet; a batch with "table": "volume" loads it (`vol` is the volatility regime table, vol.py).

    python3 runs/loop/volume.py           # all three markets, about a minute each

The 1m fixed-roll bars carry the traded volume of the contract in the series. Volume has a strong time-of-day shape, so
every column is RELATIVE volume: traded volume over what is normal for those minutes of the day.
- normal (base): for each minute of the New York day, the median volume of that minute over the 20 trading days BEFORE
  the bar's trading day (at least 10 of them present). Trading day = 18:00 to 17:00.
- every column at bar t uses bars up to t - 1 only (the event's entry bar and anything after it are never read).

Columns (direction-free; a batch combines them with the aligned price columns such as ext60_15):
- rv5 / rv15 / rv60: volume of the last 5 / 15 / 60 bars over the normal volume of those same bars. 2 = twice normal.
- vmax5:   the largest single-bar relative volume in the last 5 bars (a climax bar).
- vdry:    rv5 / rv60. Below 1 = volume is drying up into the event (a quiet pullback); above 1 = it is building.
- rv15_45: rv15 over the relative volume of the 45 bars before those 15. Below 1 with a fresh extreme (ext60_15) = a new
           extreme on falling volume (volume divergence).
- rv_day:  the trading day's volume so far over the normal volume so far (a heavy or a light day).
- rv_x:    this market's rv15 over the mean rv15 of the other two markets at the same minute (ES / NQ / YM divergence in
           participation). Blank when either other market has no reading.
- rv5_prev: PLACEBO. rv5 of the same minute on the previous trading day. If volume right at the event matters, this
           should not work as well as rv5.
Limits: around a contract roll the series' volume falls before the roll and jumps after it; the 20-day median follows
with a lag, and rv_x is not affected (all three roll together). Blank (NaN) columns never match a query.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "volume"
SYMS = ("ES", "NQ", "YM")
BASE_DAYS, BASE_MIN = 20, 10
KEEP_TF = ("5m", "15m", "60m")
VCOLS = ["rv5", "rv15", "rv60", "vmax5", "vdry", "rv15_45", "rv_day", "rv_x", "rv5_prev"]


def load(sym: str) -> pd.DataFrame:
    return pd.read_parquet(E.DATA / f"{sym}_1min_db.parquet")[["open", "high", "low", "close", "volume"]]


def _day_minute(idx: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray, int]:
    """(row of the trading day, minute of the New York day, number of trading days) for a day x minute matrix."""
    td = E.trade_date(idx)
    di = np.unique(td, return_inverse=True)[1]
    return di, (idx.hour * 60 + idx.minute).to_numpy(), int(di.max()) + 1 if len(di) else 0


def base_volume(idx: pd.DatetimeIndex, vol: np.ndarray) -> np.ndarray:
    """Normal volume for each bar: the median of its minute over the 20 trading days before its own."""
    di, mod, nd = _day_minute(idx)
    m = np.full((nd, 1440), np.nan)
    m[di, mod] = vol
    b = pd.DataFrame(m).rolling(BASE_DAYS, min_periods=BASE_MIN).median().shift(1).to_numpy()
    return b[di, mod]


def features(idx: pd.DatetimeIndex, vol: np.ndarray) -> pd.DataFrame:
    """One row per 1m bar: what an event AT that bar may know about volume (bars before it only). No rv_x here."""
    v = pd.Series(np.asarray(vol, float))
    base = pd.Series(base_volume(idx, v.to_numpy()))
    base = base.where(base > 0)
    f = pd.DataFrame(index=idx)

    def rel(n: int, lag: int = 1) -> np.ndarray:
        return (v.rolling(n).sum().shift(lag) / base.rolling(n).sum().shift(lag)).to_numpy()

    f["rv5"], f["rv15"], f["rv60"] = rel(5), rel(15), rel(60)
    f["vmax5"] = (v / base).rolling(5).max().shift(1).to_numpy()
    f["vdry"] = f["rv5"] / f["rv60"]
    f["rv15_45"] = f["rv15"] / rel(45, 16)
    di, mod, nd = _day_minute(idx)
    ok = base.notna().to_numpy()
    cv = pd.Series(np.where(ok, v.to_numpy(), 0.0)).groupby(di).cumsum()
    cb = pd.Series(np.where(ok, base.to_numpy(), 0.0)).groupby(di).cumsum()
    rd = (cv.groupby(di).shift(1) / cb.groupby(di).shift(1)).to_numpy()
    f["rv_day"] = np.where(np.isfinite(rd), rd, np.nan)
    m = np.full((nd, 1440), np.nan)
    m[di, mod] = f["rv5"].to_numpy()
    f["rv5_prev"] = np.vstack([np.full((1, 1440), np.nan), m[:-1]])[di, mod] if nd else np.nan
    return f


def all_features(frames: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """features() for every market, plus rv_x (this market's rv15 over the mean of the other two at the same minute)."""
    out = {s: features(frames[s].index, frames[s]["volume"].to_numpy()) for s in frames}
    for s in out:
        others = [out[o]["rv15"].reindex(out[s].index).to_numpy() for o in out if o != s]
        other = np.mean(others, axis=0) if others else np.full(len(out[s]), np.nan)      # NaN if either is missing
        out[s]["rv_x"] = out[s]["rv15"].to_numpy() / np.where(other > 0, other, np.nan)
    return {s: f[VCOLS].astype(np.float32) for s, f in out.items()}


def build(sym: str, feats: pd.DataFrame, out: Path = OUT) -> pd.DataFrame:
    evs, ctxs = [], []
    for folder, keep in ((E.OUT, KEEP_TF), (E.OUT.parent / "sweeps", None)):
        ev = pd.read_parquet(folder / f"events_{sym}.parquet")
        ctx = pd.read_parquet(folder / f"ctx_{sym}.parquet")
        assert len(ev) == len(ctx), f"{sym}: {folder.name} context is out of step with its events"
        m = ev["tf"].isin(keep).to_numpy() if keep else np.ones(len(ev), bool)
        evs.append(ev[m].reset_index(drop=True))
        ctxs.append(ctx[m].reset_index(drop=True))
    ev, ctx = pd.concat(evs, ignore_index=True), pd.concat(ctxs, ignore_index=True)
    e = feats.index.get_indexer(pd.DatetimeIndex(ev["ts"]))
    assert (e >= 0).all(), "event times must be 1m bar times"
    for c in VCOLS:
        ctx[c] = feats[c].to_numpy()[e]
    out.mkdir(parents=True, exist_ok=True)
    for name, df in (("events", ev), ("ctx", ctx)):                 # written whole, then renamed: no reader sees half a file
        tmp = out / f".{name}_{sym}.tmp"
        df.to_parquet(tmp)
        tmp.replace(out / f"{name}_{sym}.parquet")
    return pd.concat([ev, ctx], axis=1)


if __name__ == "__main__":
    t0 = time.time()
    feats = all_features({s: load(s) for s in SYMS})
    print(f"volume features {time.time() - t0:.0f}s", flush=True)
    for s in (sys.argv[1:] or SYMS):
        t = build(s, feats[s])
        d = t[(t["date"] >= "2019-01-01") & (t["date"] <= "2022-12-31") & (t["ctrl"] == 0)]
        print(f"{s}: {len(t)} rows; 2019-22 real by tf {d.groupby('tf').size().to_dict()}; "
              f"blank rv5 {float(t['rv5'].isna().mean()):.3f}, blank rv_x {float(t['rv_x'].isna().mean()):.3f}, {time.time() - t0:.0f}s", flush=True)
