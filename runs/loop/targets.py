"""Improvement loop: a target at liquidity instead of a fixed multiple (cycle 11, design log D26).

Table `liq` = existing event rows (15m / 60m promoted arrays from the array table, and every sweep row) with one more
exit, so nothing is rebuilt and the context columns are copied row for row.

    python3 runs/loop/targets.py          # about a minute a market

- r_l: the row's own entry, stop 0.20% away, target at the previous day's high (long) / low (short), flat at 16:00.
  Only when that target is 0.5 to 6 times the risk away at entry; otherwise blank (no trade). Charged cost_b.
- rr_l: the target's distance in R. Previous day = the 18:00-17:00 session before the entry's trading day.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "liq"
RR_MIN, RR_MAX = 0.5, 6.0


def build(sym: str):
    df1 = E.load(sym)
    idx = df1.index
    h, l, c = (df1[k].to_numpy(float) for k in ("high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(len(idx)), -1)).groupby(cal).transform("max").to_numpy()
    daily = E.bars(df1, 1380)
    pdh = pd.Series(daily["high"].shift(1).to_numpy(), index=pd.to_datetime(daily.index))
    pdl = pd.Series(daily["low"].shift(1).to_numpy(), index=pd.to_datetime(daily.index))
    evs, ctxs = [], []
    for folder, keep in ((E.OUT, "tf in ('15m', '60m') and type in ('breaker', 'ifvg', 'fvg')"), (E.OUT.parent / "sweeps", None)):
        ev = pd.read_parquet(folder / f"events_{sym}.parquet")
        ctx = pd.read_parquet(folder / f"ctx_{sym}.parquet")
        assert len(ev) == len(ctx)
        m = ev.eval(keep).to_numpy() if keep else np.ones(len(ev), bool)
        evs.append(ev[m].reset_index(drop=True))
        ctxs.append(ctx[m].reset_index(drop=True))
    ev, ctx = pd.concat(evs, ignore_index=True), pd.concat(ctxs, ignore_index=True)
    e_ = idx.get_indexer(pd.DatetimeIndex(ev["ts"]))
    tgt = np.where(ev["dir"].to_numpy() > 0, pdh.reindex(ev["date"]).to_numpy(), pdl.reindex(ev["date"]).to_numpy())
    r_l, rr_l = np.full(len(ev), np.nan), np.full(len(ev), np.nan)
    for i, (e, d, entry, t) in enumerate(zip(e_, ev["dir"].to_numpy(), ev["entry"].to_numpy(float), tgt)):
        if e < 0 or not t == t:
            continue
        risk = E.FIX_PCT * entry
        rr = (t - entry) * d / risk
        fl = int(flat_of_day[e])
        if not (RR_MIN <= rr <= RR_MAX) or fl <= e:
            continue
        rr_l[i] = rr
        r_l[i] = E.simulate(h, l, c, e, fl, entry, entry - d * risk, int(d), rr=rr)[0]
    ev["r_l"], ev["rr_l"] = r_l, rr_l
    OUT.mkdir(parents=True, exist_ok=True)
    ev.to_parquet(OUT / f"events_{sym}.parquet")
    ctx.to_parquet(OUT / f"ctx_{sym}.parquet")
    d = ev[(ev["date"] >= "2019-01-01") & (ev["date"] <= "2022-12-31") & (ev["ctrl"] == 0)]
    print(f"{sym}: {len(ev)} rows, {int(ev['r_l'].notna().sum())} with a liquidity target; 2019-22 real by tf:",
          d[d["r_l"].notna()].groupby("tf").size().to_dict(), "median rr", round(float(np.nanmedian(rr_l)), 2), flush=True)


if __name__ == "__main__":
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s)
