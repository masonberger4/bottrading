"""Improvement loop, execution track (coordinator D80; design log D82, cycle 60): the 15m promoted-array touch held to the close.

The H0100 family (15m fair value gap / inversion / breaker, first touch, limit at the near edge) makes about 0.8 basis
points of price a trade before costs with the 0.20% stop and 2R target, and a round trip costs about 0.46 bp whatever the
stop. This table asks one thing: does the SAME entry make more basis points a trade when it is held longer?

    python3 runs/loop/wide.py build      # writes table `wide` (events + ctx per market), prints counts only
    python3 runs/loop/wide.py power      # counts and day-clustered standard errors of each batch row, no mean, no sign

Table `wide` = the rows of the array table (`loop/events`) with tf 15m and type fvg / ifvg / breaker, real and random-level
control, dated 2019-01-01 to 2022-12-31 ONLY (rows of other years are dropped before any bar is read), with:
- r_a / exit_a / bars_a / cost_a / risk_a_pct REPLACED by the wide trade: the row's own touch bar and entry price, stop
  0.50% of price away, NO target, flat at the close of the 15:59 bar (E.simulate with rr 1e9: stop checked first in a
  bar, also in the entry bar). cost_a = the same $5 a side as R of the 0.50% risk (= cost_b * 0.4).
- r_b and the other columns unchanged (0.20% stop, 2R): gate 0 runs on r_b, and `build` checks that this file's walk of
  the 1m bars reproduces every stored r_b exactly before it writes anything.
- first = 1 on the first touch of the market-day (earliest ts, then lowest zid) among the table's rows that are not
  `pre`, counted separately for real rows and for control rows.
The control is the array table's own: the same array moved to a price with no array, traded the same way.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import gates as G  # noqa: E402

SRC = E.OUT
OUT = E.OUT.parent / "wide"
FIRST, LAST = "2019-01-01", "2022-12-31"
TYPES = ("breaker", "ifvg", "fvg")
WIDE_PCT = 0.0050
TALL = 0.074                                       # the height cut of H0163 (cycle 8), not chosen on this table


def walk(df1: pd.DataFrame, ev: pd.DataFrame, pct: float, rr: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Each row's trade from its touch bar: entry at the row's price, stop `pct` of price away, target rr x risk, flat 15:59."""
    idx = df1.index
    h, l, c = (df1[k].to_numpy(float) for k in ("high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    flat = pd.Series(np.where(mod <= E.T_FLAT, np.arange(len(idx)), -1)).groupby(cal).transform("max").to_numpy()
    e_ = idx.get_indexer(pd.DatetimeIndex(ev["ts"]))
    assert (e_ >= 0).all(), "a touch bar is missing from the 1m file"
    r, x, n = np.zeros(len(ev)), np.zeros(len(ev)), np.zeros(len(ev))
    for i, (e, d, entry) in enumerate(zip(e_, ev["dir"].to_numpy(), ev["entry"].to_numpy(float))):
        r[i], x[i], n[i] = E.simulate(h, l, c, int(e), int(flat[e]), entry, entry - d * pct * entry, int(d), rr=rr)
    return r, x, n


def first_of_day(ev: pd.DataFrame) -> np.ndarray:
    """1 on the earliest touch of the date (then lowest zid) among rows that are not `pre`, per ctrl."""
    out = np.zeros(len(ev), int)
    ok = ev[~ev["pre"].to_numpy(bool)].sort_values(["ts", "zid"], kind="stable")
    out[ok.groupby(["ctrl", "date"], sort=False).head(1).index.to_numpy()] = 1
    return out


def make(sym: str, df1: pd.DataFrame, ev: pd.DataFrame, ctx: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The wide table of one market from its array-table rows (events and context, same row order)."""
    keep = ((ev["tf"] == "15m") & ev["type"].isin(TYPES) & (ev["date"] >= FIRST) & (ev["date"] <= LAST)).to_numpy()
    ev, ctx = ev[keep].reset_index(drop=True), ctx[keep].reset_index(drop=True)
    df1 = df1[(df1.index >= pd.Timestamp(FIRST, tz=df1.index.tz)) & (df1.index < pd.Timestamp("2023-01-01", tz=df1.index.tz))]
    rb, _, _ = walk(df1, ev, E.FIX_PCT, 2.0)
    assert np.array_equal(rb, ev["r_b"].to_numpy(float)), f"{sym}: the walk does not reproduce the stored r_b"
    ev["r_a"], ev["exit_a"], ev["bars_a"] = walk(df1, ev, WIDE_PCT, 1e9)
    ev["cost_a"] = ev["cost_b"] * (E.FIX_PCT / WIDE_PCT)
    ev["risk_a_pct"] = WIDE_PCT * 100
    ctx["first"] = first_of_day(ev)
    return ev, ctx


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    for sym in ("ES", "NQ", "YM"):
        ev, ctx = make(sym, E.load(sym), pd.read_parquet(SRC / f"events_{sym}.parquet"), pd.read_parquet(SRC / f"ctx_{sym}.parquet"))
        ev.to_parquet(OUT / f"events_{sym}.parquet")
        ctx.to_parquet(OUT / f"ctx_{sym}.parquet")
        real = ev["ctrl"] == 0
        print(f"{sym}: {len(ev)} rows ({int(real.sum())} real, {int((~real).sum())} control), dates {ev['date'].min().date()} to "
              f"{ev['date'].max().date()}, r_b reproduced on every row, first touches {int(ctx['first'][real].sum())} real "
              f"{int(ctx['first'][~real].sum())} control, stopped {float((ev['exit_a'][real] == -1).mean()):.0%} of real rows, "
              f"median cost_a {float(ev['cost_a'].median()):.4f} R, median bars held {float(ev['bars_a'][real].median()):.0f}", flush=True)


def power(batch_path: str):
    """Counts and day-clustered standard errors only: no mean and no sign of any row is printed."""
    import json
    import cycle as C
    ev = C.load_events(folder=OUT)
    for hyp in json.loads(Path(batch_path).read_text())["hypotheses"]:
        sel = ev[(ev["ctrl"] == 0) & ~ev["pre"]].query(hyp["query"])
        net = sel[hyp["outcome"]] - sel[G.cost_col(hyp["outcome"])]
        m, n, sm, k = G._cl(net, sel["date"].values)
        day = sm
        se = float(np.sqrt((G._infl(m, n, sm, k) ** 2).sum()))          # the gates' own day-clustered standard error
        print(f"{hyp['query']:<95} n {len(net):>6} days {len(day):>4} se {se:.4f} R = {se * WIDE_PCT * 1e4:.2f} bp; "
              f"bar 4.14 needs {4.14 * se:.3f} R = {4.14 * se * WIDE_PCT * 1e4:.2f} bp net a trade; t 2 needs {2 * se:.3f} R")


if __name__ == "__main__":
    if sys.argv[1:2] == ["build"]:
        build()
    elif sys.argv[1:2] == ["power"]:
        power(sys.argv[2])
    else:
        sys.exit(__doc__)
