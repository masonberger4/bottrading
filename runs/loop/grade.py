"""Improvement loop: ICT's 2025 "price AND time" gate as context columns on the array table (cycle 51, D71).

2025 Lectures review (docs/model_reviews/2025_lectures.md, Y6, proposal 2): a gap is worth trading only when it sits on a
quadrant of a graded range AND is entered in a macro; otherwise "it's just a common gap ... 50 / 50" (L04 2:07:43);
"Entries must occur on time and price" (L04 2:13:27). Adds four columns to .../loop/events/ctx_{SYM}.parquet IN PLACE
(run again after enrich.py on that folder). Every column uses only what is known before the touch bar.

    python3 runs/loop/grade.py                    # about half a minute a market
    python3 runs/loop/grade.py --power BATCH.json # counts only, no outcomes

- on_grade: the zone [bottom, top] holds (edges included) a 25 / 50 / 75% line of any of
    (a) the range of the 20 trading dates before the row's (highest high to lowest low);
    (b) the wick on the draw side of each of the 5 daily candles before the row's date (a long: the upper wick, body top
        to high; a short: the lower wick), graded from the body to the extreme;
    (c) the opening range gap (16:14 close to the next 09:30 open): today's for touches after the 09:30 bar, else the
        day before's.
- on_plc: the same test with every range graded at 12.5 / 37.5 / 62.5% (lines that are NOT quadrants; placebo).
- in_macro: the touch minute is in an hourly :50 to :10 window (minute of the hour >= 50 or <= 10).
- in_plc: the touch minute is :20 to :40 (placebo for the window).
Not modelled: the second arm (an on-grade gap touched off time, carried to the next macro), NDOG / NWOG quadrants, the
"gap-forming candles" (the table holds the zone only, so the test is on the zone itself, the stricter reading).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

FOLDER = E.OUT
COLS = ["on_grade", "on_plc", "in_macro", "in_plc"]
Q, Q_PLC = (0.25, 0.5, 0.75), (0.125, 0.375, 0.625)


def day_lines(df1: pd.DataFrame, q) -> tuple[np.ndarray, dict]:
    """(trading dates, {(dir, part): lines array [dates, k]}); part 'pre' = touches up to the 09:30 bar, 'rth' = after it."""
    idx = df1.index
    td = E.trade_date(idx)
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    g = df1.groupby(td)
    d = pd.DataFrame({"o": g["open"].first(), "h": g["high"].max(), "l": g["low"].min(), "c": g["close"].last()})
    rth = df1[(mod >= 570) & (mod <= 974)]
    rg = rth.groupby(E.trade_date(rth.index))
    d["settle"] = rg["close"].last()
    o930 = df1[mod == 570]
    d["o930"] = pd.Series(o930["open"].to_numpy(), index=E.trade_date(o930.index))
    grade = lambda lo, hi: np.stack([lo + k * (hi - lo) for k in q], axis=1)   # noqa: E731
    hi20, lo20 = d["h"].rolling(20).max().shift(1).to_numpy(), d["l"].rolling(20).min().shift(1).to_numpy()
    top, bot = d[["o", "c"]].max(axis=1), d[["o", "c"]].min(axis=1)
    up = [grade(top.shift(k).to_numpy(), d["h"].shift(k).to_numpy()) for k in range(1, 6)]         # body to the extreme
    dn = [grade(bot.shift(k).to_numpy(), d["l"].shift(k).to_numpy()) for k in range(1, 6)]
    org_today = grade(d["settle"].shift(1).to_numpy(), d["o930"].to_numpy())
    org_prev = grade(d["settle"].shift(2).to_numpy(), d["o930"].shift(1).to_numpy())
    base = grade(lo20, hi20)
    out = {}
    for dr, wick in ((1, up), (-1, dn)):
        for part, org in (("pre", org_prev), ("rth", org_today)):
            out[(dr, part)] = np.concatenate([base, *wick, org], axis=1)
    return d.index.values.astype("datetime64[D]"), out


def columns(ev: pd.DataFrame, df1: pd.DataFrame) -> pd.DataFrame:
    res = {}
    date = ev["date"].values.astype("datetime64[D]")
    assert ev["mod"].between(E.T_OPEN, E.T_LAST).all(), "touches after 15:30 would read the next day's 09:30 open"
    part_rth = (ev["mod"].to_numpy() > 570)
    lo, hi, dr = ev["bottom"].to_numpy(float), ev["top"].to_numpy(float), ev["dir"].to_numpy()
    for name, q in (("on_grade", Q), ("on_plc", Q_PLC)):
        days, lines = day_lines(df1, q)
        di = np.searchsorted(days, date)
        ok = (di < len(days)) & (days[np.minimum(di, len(days) - 1)] == date)
        flag = np.zeros(len(ev), np.int8)
        for (d, part), arr in lines.items():
            m = np.flatnonzero(ok & (dr == d) & (part_rth == (part == "rth")))
            for a in range(0, len(m), 200_000):
                s = m[a:a + 200_000]
                L = arr[di[s]]
                flag[s] = ((L >= lo[s, None]) & (L <= hi[s, None])).any(axis=1)       # NaN lines compare False
        res[name] = flag
    mm = ev["mod"].to_numpy() % 60
    res["in_macro"] = ((mm >= 50) | (mm <= 10)).astype(np.int8)
    res["in_plc"] = ((mm >= 20) & (mm <= 40)).astype(np.int8)
    return pd.DataFrame(res, index=ev.index)


def main(argv):
    if argv and argv[0] == "--power":
        from cycle import load_events
        batch = json.loads(Path(argv[1]).read_text())
        ev = load_events(batch.get("load_tf"))
        ev = ev[(ev["date"] >= "2019-01-01") & (ev["date"] <= "2022-12-31") & (ev["ctrl"] == 0)]
        for h in batch["hypotheses"]:
            s = ev.query(h["query"])
            print(f"{h['name'][:70]:70s} rows {len(s):7d} days {s['date'].nunique():5d}")
        return
    for sym in (argv or ["ES", "NQ", "YM"]):
        ev = pd.read_parquet(FOLDER / f"events_{sym}.parquet")
        ctx = pd.read_parquet(FOLDER / f"ctx_{sym}.parquet")
        assert len(ev) == len(ctx)
        new = columns(ev, E.load(sym))
        ctx = pd.concat([ctx.drop(columns=[c for c in COLS if c in ctx.columns]), new.reset_index(drop=True)], axis=1)
        ctx.to_parquet(FOLDER / f"ctx_{sym}.parquet")
        real = ev["ctrl"].to_numpy() == 0
        print(sym, len(ev), "rows; share of real rows:", {c: round(float(new[c].to_numpy()[real].mean()), 3) for c in COLS}, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
