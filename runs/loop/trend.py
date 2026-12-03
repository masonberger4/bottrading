"""Improvement loop, cycle 57 (design log D78, under the coordinator's D72): HIGHER-TIMEFRAME ORDER FLOW AS PLAIN TREND
FOLLOWING on the 11 free HistData FX / metal / energy markets, one trade a market-week.

ICT-concept rules, NOT ICT models, no fidelity count. Concept: trade with the higher-timeframe order flow. Its plainest
candle-only form, and the one with the strongest evidence outside this project (time-series momentum), is the sign of
the trailing 12-month return.

    python3 runs/loop/trend.py build                 # 11 markets, seconds each; prints row counts only
    python3 runs/loop/trend.py power BATCH.json      # counts and standard errors only, NO mean and NO sign of a real row
    python3 runs/loop/trend.py score BATCH.json      # the batch and this file must be committed as they stand

Clock: New York. A session runs 17:00 to 16:59 and carries the date it ends on; a week = its Monday to Friday sessions.
A session with under half the market's usual bars is not usable. The daily close = the last bar of a usable session.
Signal, fixed at the last usable session BEFORE the week (its close p0, the close L usable sessions earlier pL):
- tr12:       L = 252, side = sign(p0 / pL - 1).
- tr6, tr3:   L = 126, 63.
- tr12_stale: PLACEBO of the same frequency: the 252-session return that ENDED 252 sessions before (sign(pL / p2L - 1),
              L = 252): a trend sign that is a year old. If the fresh sign is no better than this, there is no trend
              effect, only markets that kept one direction for years.
Entry: the open of the first bar at or after 02:00 of the week's first session, when that session is a usable Monday
or Tuesday session (else no trade that week). Flat at the last bar at or before 15:59 of the week's last session.
Stop = K_TR (2.0) times the market's 20-session mean daily range (of the sessions before the entry session), no
target; a bar that opens beyond the stop fills at that open (`swing.sim_multi`). R on the trade's own risk; costs
xmkt.COST_PCT (round trip, % of price) over the stop %, paid every week.
NOT modelled: overnight financing (carry) of a spot position held four nights a week.
Control (ctrl = 1, same zid): the same entry, stop and exit with the side by coin flip (seeded in the builder).
The lookback reads daily closes from 2016 on (504 sessions for the placebo); trades are built for weeks
2019-01-01 to 2022-12-31 only and no bar from 2023 on is loaded. No outcome of any 2016-18 trade is computed.
Scores cluster by calendar MONTH of the week's Monday over all markets (weekly P&L of a slow sign, markets tied).
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import cont as C  # noqa: E402
import fxside as F  # noqa: E402
import swing as S  # noqa: E402
import xmkt as X  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = E.OUT.parent / "trend"
K_TR = 2.0
LOOKS = {"tr12": (252, 0), "tr6": (126, 0), "tr3": (63, 0), "tr12_stale": (252, 252)}     # (window, lag) in usable sessions
COLS = ["zid", "ctrl", "type", "dir", "ts", "date", "week", "mod", "entry", "ret_pct", "stop_pct", "r", "exit", "bars", "gap", "cost"]


def load(sym: str) -> pd.DataFrame:
    df = X.load(sym)
    return df[df.index < pd.Timestamp("2023-01-01", tz=df.index.tz)]


def build(sym: str, df1: pd.DataFrame | None = None, seed: int = 78) -> pd.DataFrame:
    t0 = time.time()
    df1 = load(sym) if df1 is None else df1
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    td = X.sessions(idx, 17)
    days, starts = np.unique(td, return_index=True)
    ends = np.append(starts[1:], len(idx))
    nbar = ends - starts
    ok_day = nbar >= 0.5 * np.median(nbar)
    rng_d = np.array([(h[a:b].max() - l[a:b].min()) / c[b - 1] for a, b in zip(starts, ends)])
    vol20 = pd.Series(np.where(ok_day, rng_d, np.nan)).rolling(20, min_periods=10).mean().shift(1).to_numpy()
    wd = pd.DatetimeIndex(days).dayofweek.to_numpy()
    week = days - wd.astype("timedelta64[D]")
    use = np.flatnonzero(ok_day & (wd < 5))                     # usable sessions, in order
    close = c[ends[use] - 1]                                    # their daily closes
    rng = np.random.default_rng(seed)
    first, last = np.datetime64(C.FIRST), np.datetime64(C.LAST)
    rows, zid = [], 0
    for wk in np.unique(week):
        js = np.flatnonzero((week == wk) & (wd < 5))
        if not len(js) or not (first <= wk <= last):
            continue
        j = int(js[0])
        if wd[j] > 1 or not ok_day[j]:
            continue
        w = np.flatnonzero((mod[starts[j]:ends[j]] >= 120) & (mod[starts[j]:ends[j]] < 1020))
        fl = np.flatnonzero(mod[starts[js[-1]]:ends[js[-1]]] <= 959)
        pct = K_TR * vol20[j]
        if not len(w) or not len(fl) or not pct == pct:
            continue
        e, end = int(starts[j]) + int(w[0]), int(starts[js[-1]]) + int(fl[-1])
        if end <= e:
            continue
        k = int(np.searchsorted(use, j)) - 1                    # the last usable session before the week's first
        entry = o[e]
        for typ, (win, lag) in LOOKS.items():
            if k - lag - win < 0:
                continue
            ret = close[k - lag] / close[k - lag - win] - 1.0
            if ret == 0 or not np.isfinite(ret):
                continue
            zid += 1
            coin = int(rng.choice((-1, 1)))
            for ctrl, d in ((0, 1 if ret > 0 else -1), (1, coin)):
                r, x, n, g = S.sim_multi(o, h, l, c, e, end, entry, entry - d * pct * entry, entry + d * 1e9 * entry if d > 0 else -1e9, d)
                rows.append((zid, ctrl, typ, d, idx[e], days[j], wk, int(mod[e]), entry, ret * 100, pct * 100, r, x, n, g, X.COST_PCT[sym] / 100 / pct))
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev.insert(1, "group", X.GROUP.get(sym, "fx"))
    ev["date"], ev["week"] = pd.to_datetime(ev["date"]), pd.to_datetime(ev["week"])
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; first bar {idx[0].date()}; real rows by type:", ev[ev["ctrl"] == 0].groupby("type").size().to_dict(), flush=True)
    return ev


def table(syms) -> pd.DataFrame:
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in syms], ignore_index=True)
    assert ev["week"].min() >= pd.Timestamp(C.FIRST) and ev["date"].max() <= pd.Timestamp(C.LAST)
    ev["net"] = ev["r"] - ev["cost"]
    ev["year"] = ev["week"].dt.year
    ev["day"] = ev["week"].dt.to_period("M").dt.to_timestamp()  # the cluster F.score_row uses: one per calendar month
    return ev


def score_row(ev: pd.DataFrame, query: str) -> dict:
    r = F.score_row(ev, query)
    real = F.pair(ev, query)
    cum = real.groupby("week")["net"].sum().sort_index().cumsum()
    r["months"] = r.pop("days")
    r.pop("dd_1k_daily")
    r["dd_1k_weekly"] = round(float((cum - cum.cummax().clip(lower=0)).min() * 1000))
    r["weeks"] = int(real["week"].nunique())
    r["long_share"] = round(float((real["dir"] > 0).mean()), 3)
    return r


def verdict(p: dict, placebo: dict, rule: dict) -> tuple[str, list[str]]:
    mk, gp, yr = (int(p[k].split("/")[0]) for k in ("mkts_pos", "groups_pos", "yrs_pos"))
    checks = {
        f"net R above zero with a month-clustered t of at least {rule['t_min']}": p["r_net"] > 0 and p["t"] >= rule["t_min"],
        f"beats the coin-flip side at the same entries at t {rule['t_ctl_min']}": p["t_vs_ctl"] >= rule["t_ctl_min"],
        "positive at twice the costs": p["r_2x"] > 0,
        f"positive on at least {rule['mkts_min']} markets and {rule['groups_min']} groups": mk >= rule["mkts_min"] and gp >= rule["groups_min"],
        f"positive in at least {rule['yrs_min']} of 4 years": yr >= rule["yrs_min"],
        f"at least {rule['placebo_gap']} R better than its placebo": p["r_net"] - placebo["r_net"] >= rule["placebo_gap"],
    }
    lines = [f"{'MET' if ok else 'NOT MET'}: {k}" for k, ok in checks.items()]
    return ("small, a usable side rule" if all(checks.values()) else "nothing"), lines


def main(argv: list[str]) -> None:
    cmd = argv[0]
    if cmd == "build":
        OUT.mkdir(parents=True, exist_ok=True)
        for sym in (argv[1:] or F.MARKETS):
            build(sym).to_parquet(OUT / f"events_{sym}.parquet")
        return
    batch = json.loads(Path(argv[1]).read_text())
    ev = table(batch["markets"])
    if cmd == "power":
        for row in batch["rows"]:
            real = F.pair(ev, row["query"])
            _, se, nm = C.mstat(real["net"].to_numpy(), real["day"].values)
            _, dse, _ = C.mstat(real["diff"].to_numpy(), real["day"].values)
            _, wse, nw = C.mstat(real["net"].to_numpy(), real["week"].values)
            print(f"{row['role']:9s} {row['query']:22s} trades {len(real):5d} weeks {nw} months {nm} markets {real['sym'].nunique():2d} se {se:.4f} R "
                  f"(edge for t 2: {2 * se:.3f}; week-clustered se {wse:.4f})  se of the difference to the coin flip {dse:.4f}  "
                  f"median cost {real['cost'].median():.4f} R  median stop {real['stop_pct'].median():.3f}%  stopped {float((real['exit'] == -1).mean()):.3f}")
        ctl = ev[(ev["ctrl"] == 1) & (ev["type"] == batch["rows"][0]["query"].split("'")[1])]
        m, se, _ = C.mstat(ctl["r"].to_numpy(), ctl["day"].values)
        print(f"gate 0, coin-flip rows of the primary before costs: t {m / se:+.2f} (must be inside 2); planted +{batch['plant_r']} R: t {(m + batch['plant_r']) / se:+.2f}")
        return
    if cmd != "score":
        sys.exit(__doc__)
    dirty = subprocess.run(["git", "status", "--porcelain", "--", argv[1], str(HERE / "trend.py"), str(HERE / "fxside.py")], capture_output=True, text=True, cwd=HERE.parents[1]).stdout
    tracked = subprocess.run(["git", "ls-files", "--", argv[1]], capture_output=True, text=True, cwd=HERE.parents[1]).stdout
    if dirty.strip() or not tracked.strip():
        sys.exit("the batch file, trend.py or fxside.py is not committed exactly as it stands: commit and push before scoring (pre-registration)")
    res = {"batch": Path(argv[1]).name, "rows": []}
    for row in batch["rows"]:
        r = score_row(ev, row["query"])
        res["rows"].append({"name": row["name"], "role": row["role"], "query": row["query"], **r})
        print(f"{row['role']:9s} {row['query']:22s} n {r['trades']:5d} months {r['months']} R {r['r_net']:+.3f} t {r['t']:+.2f} coin {r['r_ctl']:+.3f} vs coin t {r['t_vs_ctl']:+.2f} "
              f"L {r['long']['r_net']:+.3f} S {r['short']['r_net']:+.3f} mk {r['mkts_pos']} gr {r['groups_pos']} yr {r['yrs_pos']} 2x {r['r_2x']:+.3f} "
              f"${r['usd_1k']:,} dd ${r['dd_1k_weekly']:,}", flush=True)
    prim = next(r for r in res["rows"] if r["role"] == "primary")
    plac = next(r for r in res["rows"] if r["role"] == "placebo")
    res["verdict"], res["checks"] = verdict(prim, plac, batch["rule"])
    print("VERDICT (primary):", res["verdict"])
    print("\n".join(res["checks"]))
    out = HERE / "results" / (Path(argv[1]).stem + "_result.json")
    out.write_text(json.dumps(res, indent=1))
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1:])
