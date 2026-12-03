"""Improvement loop, cycle 55 (design log D76, under the coordinator's D72): the WEEKLY DRAW as a multi-day side rule
on the 11 free HistData FX / metal / energy markets.

ICT-concept rules, NOT ICT models, no fidelity count. Concept: once one side of the previous week's range has been run
early in the week, the other side is the draw for the rest of the week.

    python3 runs/loop/wkdraw.py build                 # 11 markets, seconds each; prints row counts only
    python3 runs/loop/wkdraw.py power BATCH.json      # counts and standard errors only, NO mean and NO sign of a real row
    python3 runs/loop/wkdraw.py score BATCH.json      # the batch and this file must be committed as they stand

Clock: New York. A session runs 17:00 to 16:59 and carries the date it ends on; a week = its Monday to Friday sessions.
Previous week = the last earlier week with at least 4 usable sessions (a session with under half the usual bars is not usable).
Types (one trade a market-week and type at most; all conditions read bars BEFORE the entry bar):
- wk_tue:    from the week's first bar to the end of Tuesday's session, price traded under the previous week's low and
             NOT over its high -> long (over the high and not under the low -> short). Entry at the open of the first
             bar at or after 02:00 of Wednesday's session. Target = the untaken side of the previous week's range.
- wk_tue_pl: PLACEBO, the same with the range of the week BEFORE the previous week.
- wk_mon:    the same condition read to the end of Monday's session, entry at 02:00 of Tuesday's session.
Stop = K_WK (1.0) times the market's 20-session mean daily range. No trade when the target is not ahead of the entry.
Flat at Friday's last bar at or before 15:59 (the week's last session when there is no Friday). `swing.sim_multi`
(a bar that opens beyond the stop fills at that open). R on the trade's own risk; costs xmkt.COST_PCT over the stop %.
NOT modelled: overnight financing of a spot position held up to three nights.
Control (ctrl = 1, same zid): the same entry, stop, target distance and exit with the side by coin flip (seeded).
Only weeks 2019-01-01 to 2022-12-31 are built; bars before 2018-10-01 and from 2023 are cut on load.
Scores cluster by WEEK over all markets.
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
import cont as C  # noqa: E402
import fxside as F  # noqa: E402
import swing as S  # noqa: E402
import xmkt as X  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = E.OUT.parent / "wkdraw"
K_WK = 1.0
COLS = ["zid", "ctrl", "type", "dir", "ts", "date", "week", "mod", "entry", "level", "stop_pct", "rr", "r", "exit", "bars", "gap", "cost"]


def build(sym: str, df1: pd.DataFrame | None = None, seed: int = 76) -> pd.DataFrame:
    t0 = time.time()
    df1 = C.load(sym)[0] if df1 is None else df1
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
    week = (days - wd.astype("timedelta64[D]"))
    rng = np.random.default_rng(seed)
    first, last = np.datetime64(C.FIRST), np.datetime64(C.LAST)
    rows, zid, hist = [], 0, []                                 # hist = (high, low) of earlier weeks with >= 4 usable sessions

    def emit(typ, e, end, d0, target, j, wk):
        nonlocal zid
        pct = K_WK * vol20[j]
        entry = o[e]
        if not pct == pct or end <= e or (target - entry) * d0 <= 0:
            return
        zid += 1
        risk, dist = pct * entry, abs(target - entry)
        coin = int(rng.choice((-1, 1)))
        for ctrl, d in ((0, int(d0)), (1, coin)):
            r, x, n, g = S.sim_multi(o, h, l, c, e, end, entry, entry - d * risk, entry + d * dist, d)
            rows.append((zid, ctrl, typ, d, idx[e], days[j], wk, int(mod[e]), entry, target, pct * 100, dist / risk, r, x, n, g, X.COST_PCT[sym] / 100 / pct))

    for wk in np.unique(week):
        js = np.flatnonzero((week == wk) & (wd < 5))
        if not len(js):
            continue
        a0 = int(starts[js[0]])
        if first <= wk <= last and len(hist) >= 2:
            fri = js[-1]
            fl = np.flatnonzero((mod[starts[fri]:ends[fri]] <= 959))
            end = int(starts[fri]) + int(fl[-1]) if len(fl) else -1
            for typ, upto, ent, lv in (("wk_tue", 1, 2, hist[-1]), ("wk_tue_pl", 1, 2, hist[-2]), ("wk_mon", 0, 1, hist[-1])):
                je = js[wd[js] == ent]
                if not len(je) or not ok_day[je[0]]:
                    continue
                j = int(je[0])
                w = np.flatnonzero((mod[starts[j]:ends[j]] >= 120) & (mod[starts[j]:ends[j]] < 1020))
                if not len(w):
                    continue
                e = int(starts[j]) + int(w[0])
                jb = js[wd[js] <= upto]
                if not len(jb):
                    continue
                b0 = int(ends[jb[-1]])                          # the bars a0..b0-1: week start to the end of Mon / Tue
                up, dn = h[a0:b0].max() > lv[0], l[a0:b0].min() < lv[1]
                if up != dn:
                    emit(typ, e, end, -1 if up else 1, lv[1] if up else lv[0], j, wk)
        if int(ok_day[js].sum()) >= 4:
            hist.append((max(h[starts[j]:ends[j]].max() for j in js), min(l[starts[j]:ends[j]].min() for j in js)))
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev.insert(1, "group", X.GROUP.get(sym, "fx"))
    ev["date"], ev["week"] = pd.to_datetime(ev["date"]), pd.to_datetime(ev["week"])
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; real rows by type:", ev[ev["ctrl"] == 0].groupby("type").size().to_dict(), flush=True)
    return ev


def table(syms) -> pd.DataFrame:
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in syms], ignore_index=True)
    assert ev["week"].min() >= pd.Timestamp(C.FIRST) and ev["date"].max() <= pd.Timestamp(C.LAST)
    ev["net"] = ev["r"] - ev["cost"]
    ev["year"] = ev["date"].dt.year
    ev["day"] = ev["week"]                                      # the cluster F.score_row uses: one per week
    return ev


def verdict(p: dict, placebo: dict, rule: dict) -> tuple[str, list[str]]:
    mk, gp, yr = (int(p[k].split("/")[0]) for k in ("mkts_pos", "groups_pos", "yrs_pos"))
    checks = {
        f"net R above zero with a week-clustered t of at least {rule['t_min']}": p["r_net"] > 0 and p["t"] >= rule["t_min"],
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
            _, se, nw = C.mstat(real["net"].to_numpy(), real["day"].values)
            _, dse, _ = C.mstat(real["diff"].to_numpy(), real["day"].values)
            print(f"{row['role']:9s} {row['query']:24s} trades {len(real):5d} weeks {nw} markets {real['sym'].nunique():2d} se {se:.4f} R "
                  f"(edge for t 2: {2 * se:.3f})  se of the difference to the coin flip {dse:.4f}  median cost {real['cost'].median():.3f} R  "
                  f"median stop {real['stop_pct'].median():.3f}%  median target {real['rr'].median():.2f} R")
        ctl = ev[(ev["ctrl"] == 1) & (ev["type"] == batch["rows"][0]["query"].split("'")[1])]
        m, se, _ = C.mstat(ctl["r"].to_numpy(), ctl["day"].values)
        print(f"gate 0, coin-flip rows of the primary before costs: t {m / se:+.2f} (must be inside 2); planted +{batch['plant_r']} R: t {(m + batch['plant_r']) / se:+.2f}")
        return
    if cmd != "score":
        sys.exit(__doc__)
    import subprocess
    dirty = subprocess.run(["git", "status", "--porcelain", "--", argv[1], str(HERE / "wkdraw.py"), str(HERE / "fxside.py")], capture_output=True, text=True, cwd=HERE.parents[1]).stdout
    tracked = subprocess.run(["git", "ls-files", "--", argv[1]], capture_output=True, text=True, cwd=HERE.parents[1]).stdout
    if dirty.strip() or not tracked.strip():
        sys.exit("the batch file, wkdraw.py or fxside.py is not committed exactly as it stands: commit and push before scoring (pre-registration)")
    res = {"batch": Path(argv[1]).name, "rows": []}
    for row in batch["rows"]:
        r = F.score_row(ev, row["query"])
        r["weeks"] = r.pop("days")
        r["dd_1k_weekly"] = r.pop("dd_1k_daily")
        res["rows"].append({"name": row["name"], "role": row["role"], "query": row["query"], **r})
        print(f"{row['role']:9s} {row['query']:24s} n {r['trades']:5d} weeks {r['weeks']} R {r['r_net']:+.3f} t {r['t']:+.2f} coin {r['r_ctl']:+.3f} vs coin t {r['t_vs_ctl']:+.2f} "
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
