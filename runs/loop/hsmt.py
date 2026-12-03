"""Improvement loop, cycle 59 (design log D81, under the coordinator's D72): SMT DIVERGENCE AT DAILY LIQUIDITY AS A
MULTI-DAY SWING on ES / NQ / YM (wider stop, three-day hold, so costs are about 0.01 R).

ICT-concept rule, NOT an ICT model, no fidelity count. Concept: when the indices run sell-side liquidity (here the low
of the last five sessions) and at least one of them refuses to make the lower low, the run is a stop raid and the
draw is higher. Family: the intraday SMT rows H0227-H0229 (smt.py: session extremes, 0.20% stop, flat 16:00, nothing)
used the divergence inside one session; here the level is a five-session low / high, read once a day, held three days.

    python3 runs/loop/hsmt.py build               # then `enrich.py --folder .../loop/hsmt`
    python3 runs/loop/hsmt.py power BATCH.json    # counts and standard errors only, NO mean and NO sign of a real row
    python3 runs/loop/hsmt.py decide BATCH.json   # after cycle.py has written the ledger rows: the week-clustered read

Clock: New York. Trading date as events.py (bars from 18:00 belong to the next day). Only dates on which all three
markets have a 15:59 bar and a bar from 16:00 to 16:59 are used.
- day low / high of a market = its low / high from the session's first bar to its 15:59 bar.
- L5 / H5 = the lowest low / highest high of its five sessions before (whole sessions).
- took_low = day low < L5; took_high = day high > H5. Read at the 15:59 close, per market.
Types (every market gets the trade; one row a market, date and type):
- smt_d:  one or two of the three markets took_low and no market took_high -> LONG all three.
          one or two took_high and none took_low -> SHORT all three.
- conf_d: PLACEBO: all three took_low and none took_high -> long; all three took_high and none took_low -> short
          (the same raid of a five-session extreme with NO divergence; if SMT means nothing this should do the same).
Entry: the open of the first bar from 16:00 of the same session (a minute after the read). Flat at the close of the
15:59 bar three trading dates later. Stop = 1.0 x the market's mean session range (points) of the 20 sessions before,
no target; a bar that opens beyond the stop fills at that open (`swing.sim_multi`). r_a = that trade. r_b = the same
with a 2R target (the loop's controls run on it); r_c = r_d = r_n = r_a. Costs $5 a side, plus one more round trip
for each roll crossed (cost_a = cost_b). The series is back-adjusted and continuous across rolls; all distances are
in points, so no percentage of an adjusted price decides anything (height_pct, risk_a_pct are on the traded price).
Control (ctrl = 1, same zid): the same entry, stop and exit with the side by coin flip (one flip a date and type, so
the three markets share it, as they share the real side).
Only entry dates 2019-01-01 to 2022-12-31 whose exit bar lies before 2023 are written; bars before 2018-10-01 and
from 2023 on are cut on load. Trades overlap (three-day hold) and the three markets move together: the t that
decides has one cluster per entry WEEK; the month-clustered t is printed beside it; the ledger's day-clustered t is
an upper bound.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import clock as CK  # noqa: E402
import cont as C  # noqa: E402
import swing as S  # noqa: E402

OUT = E.OUT.parent / "hsmt"
SYMS = ("ES", "NQ", "YM")
LOOK, HOLD, K_STOP = 5, 3, 1.0
FIRST, LAST = "2019-01-01", "2022-12-31"


def load(sym: str):
    df = E.load(sym)
    meta = pd.read_parquet(E.DATA / f"{sym}_1min_dbmeta.parquet")
    keep = (df.index >= pd.Timestamp("2018-10-01", tz=df.index.tz)) & (df.index < pd.Timestamp("2023-01-01", tz=df.index.tz))
    return df[keep], meta[keep]


def daily(df1: pd.DataFrame) -> pd.DataFrame:
    """One row a trading date: bar positions and the levels read at the 15:59 close."""
    idx = df1.index
    h, l = df1["high"].to_numpy(float), df1["low"].to_numpy(float)
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    days, starts = np.unique(E.trade_date(idx), return_index=True)
    ends = np.r_[starts[1:], len(idx)]
    rows = []
    for d, a, b in zip(days, starts, ends):
        k = np.flatnonzero(mod[a:b] == 959)
        e = np.flatnonzero((mod[a:b] >= 960) & (mod[a:b] < 1020))
        k = a + int(k[0]) if len(k) else -1
        rows.append((d, k, a + int(e[0]) if len(e) and k >= 0 else -1, h[a:b].max(), l[a:b].min(),
                     h[a:k + 1].max() if k >= 0 else np.nan, l[a:k + 1].min() if k >= 0 else np.nan))
    dd = pd.DataFrame(rows, columns=["date", "k16", "e", "hi", "lo", "hi16", "lo16"]).set_index("date")
    dd["H5"] = dd["hi"].rolling(LOOK).max().shift(1)
    dd["L5"] = dd["lo"].rolling(LOOK).min().shift(1)
    dd["rng20"] = (dd["hi"] - dd["lo"]).rolling(20, min_periods=10).mean().shift(1)
    dd["took_low"], dd["took_high"] = dd["lo16"] < dd["L5"], dd["hi16"] > dd["H5"]
    return dd


def signals(dd: dict) -> pd.DataFrame:
    """{date: (type, side)} from the three markets' daily tables, on the dates all three can trade."""
    ok = None
    for s in SYMS:
        g = (dd[s]["k16"] >= 0) & (dd[s]["e"] >= 0) & dd[s]["L5"].notna() & dd[s]["rng20"].notna()
        ok = g if ok is None else (ok & g.reindex(ok.index, fill_value=False))
    dates = ok.index[ok.to_numpy()]
    dates = [d for d in dates if all(d in dd[s].index for s in SYMS)]
    lo = sum(dd[s].loc[dates, "took_low"].to_numpy().astype(int) for s in SYMS)
    hi = sum(dd[s].loc[dates, "took_high"].to_numpy().astype(int) for s in SYMS)
    out = []
    for d, nl, nh in zip(dates, lo, hi):
        if nh == 0 and nl in (1, 2):
            out.append((d, "smt_d", 1))
        elif nl == 0 and nh in (1, 2):
            out.append((d, "smt_d", -1))
        elif nh == 0 and nl == 3:
            out.append((d, "conf_d", 1))
        elif nl == 0 and nh == 3:
            out.append((d, "conf_d", -1))
    return pd.DataFrame(out, columns=["date", "type", "dir"])


def build(data: dict | None = None, seed: int = 80) -> dict:
    t0 = time.time()
    data = {s: load(s) for s in SYMS} if data is None else data
    dd = {s: daily(data[s][0]) for s in SYMS}
    sig = signals(dd)
    sig = sig[(sig["date"] >= np.datetime64(FIRST)) & (sig["date"] <= np.datetime64(LAST))].reset_index(drop=True)
    rng = np.random.default_rng(seed)
    sig["coin"] = rng.choice((-1, 1), size=len(sig))
    out = {}
    for s in SYMS:
        df1, meta = data[s]
        idx = df1.index
        o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        adj = meta["adj"].to_numpy(float)
        rollc = np.cumsum(meta["roll"].to_numpy(bool))
        d = dd[s]
        pos = {x: i for i, x in enumerate(d.index)}
        rt = 2 * E.SIDE_USD / E.PT_USD[s]
        rows = []
        for zid, (date, typ, d0, coin) in enumerate(sig.itertuples(index=False), 1):
            i = pos[date]
            if i + HOLD >= len(d) or d["k16"].iloc[i + HOLD] < 0:
                continue
            e, end, risk = int(d["e"].iloc[i]), int(d["k16"].iloc[i + HOLD]), K_STOP * float(d["rng20"].iloc[i])
            entry, raw = o[e], o[e] - adj[e]
            for ctrl, sd in ((0, int(d0)), (1, int(coin))):
                ra, xa, na, _ = S.sim_multi(o, h, l, c, e, end, entry, entry - sd * risk, entry + sd * 1e9, sd)
                rb, xb, nb, _ = S.sim_multi(o, h, l, c, e, end, entry, entry - sd * risk, entry + sd * 2 * risk, sd)
                ca = rt * (1 + int(rollc[e + na] - rollc[e])) / risk
                cb = rt * (1 + int(rollc[e + nb] - rollc[e])) / risk
                lvl = float(d["L5"].iloc[i] if d0 > 0 else d["H5"].iloc[i])
                rows.append((zid, ctrl, typ, "hsmt", sd, idx[e], pd.Timestamp(date), 960, lvl, lvl, entry, abs(entry - lvl) / raw * 100, 0, False,
                             risk / raw * 100, ra, xa, na, ca, rb, xb, nb, cb, 0.0, 0.0, 0.0, ra, ra, ra))
        ev = pd.DataFrame(rows, columns=CK.COLS)
        ev.insert(0, "sym", s)
        ev["date"] = pd.to_datetime(ev["date"])
        ev["session"] = "pm"
        out[s] = ev
        print(f"{s}: {len(ev)} rows in {time.time() - t0:.0f}s; real rows by type:", ev[ev["ctrl"] == 0].groupby("type").size().to_dict(), flush=True)
    return out


def table() -> pd.DataFrame:
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in SYMS], ignore_index=True)
    assert ev["date"].min() >= pd.Timestamp(FIRST) and ev["date"].max() <= pd.Timestamp(LAST)
    ev["net"] = ev["r_a"] - ev["cost_a"]
    ev["week"] = ev["date"] - pd.to_timedelta(ev["date"].dt.dayofweek, unit="D")
    ev["month"] = ev["date"].dt.to_period("M").dt.to_timestamp()
    return ev


def pair(ev: pd.DataFrame, typ: str) -> pd.DataFrame:
    sel = ev[ev["type"] == typ]
    real = sel[sel["ctrl"] == 0].copy()
    ctl = sel[sel["ctrl"] == 1].set_index(["sym", "zid"])["net"]
    real["diff"] = real["net"] - ctl.reindex(pd.MultiIndex.from_frame(real[["sym", "zid"]])).to_numpy()
    return real


def main(argv: list[str]) -> None:
    cmd = argv[0]
    if cmd == "build":
        OUT.mkdir(parents=True, exist_ok=True)
        for s, ev in build().items():
            ev.to_parquet(OUT / f"events_{s}.parquet")
        return
    batch = json.loads(Path(argv[1]).read_text())
    ev = table()
    for hyp in batch["hypotheses"]:
        typ = hyp["query"].split("'")[1]
        real = pair(ev, typ)
        _, wse, nw = C.mstat(real["net"].to_numpy(), real["week"].values)
        _, mse, nm = C.mstat(real["net"].to_numpy(), real["month"].values)
        _, dse, _ = C.mstat(real["diff"].to_numpy(), real["week"].values)
        head = f"{typ:7s} trades {len(real):4d} dates {real['date'].nunique():3d} weeks {nw} months {nm}"
        if cmd == "power":
            print(f"{head} week-clustered se {wse:.4f} R (edge for t 2: {2 * wse:.3f}); month-clustered se {mse:.4f}; se of the difference to the coin flip {dse:.4f}; "
                  f"median cost {real['cost_a'].median():.4f} R; median stop {real['risk_a_pct'].median():.2f}%; stopped {float((real['exit_a'] == -1).mean()):.3f}")
        elif cmd == "decide":
            m, dm = float(real["net"].mean()), float(real["diff"].mean())
            by, bs = real.groupby(real["date"].dt.year)["net"].mean(), real.groupby("sym")["net"].mean()
            lg, sh = real[real["dir"] > 0]["net"], real[real["dir"] < 0]["net"]
            cum = real.groupby("date")["net"].sum().sort_index().cumsum()
            print(f"{head} R {m:+.4f} week t {m / wse:+.2f} month t {m / mse:+.2f} vs coin {dm:+.4f} t {dm / dse:+.2f} long n {len(lg)} {lg.mean():+.3f} short n {len(sh)} {sh.mean():+.3f} "
                  f"mk {int((bs > 0).sum())}/3 yr {int((by > 0).sum())}/{len(by)} 2x {float((real['net'] - real['cost_a']).mean()):+.4f} "
                  f"${real['net'].sum() * 1000:,.0f} dd ${(cum - cum.cummax().clip(lower=0)).min() * 1000:,.0f} by year {by.round(3).to_dict()} by market {bs.round(3).to_dict()}")
        else:
            sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
