"""Improvement loop, FX lane cycle F2 (lane design log DF2, under the coordinator's D72; track "D72", NOT confirmatory:
the power written before the score is under D80's 80%): gold's overnight drift on HistData spot gold and silver.

ICT-concept rule (a time-of-day window with a fixed side), NOT an ICT model, no fidelity count. Published effect:
Blose and Gondhalekar, "Overnight gold returns" (Applied Economics Letters 2014; COMEX front contract 1985-2012) and
Blose, Gondhalekar and Kort (Journal of Economics and Finance 2018): returns from the COMEX close to the next open are
positive, returns from the open to the close are negative; "weakened substantially over the years, but still present".

    python3 runs/loop/fx_goldnight.py build
    python3 runs/loop/fx_goldnight.py power BATCH.json      # counts and standard errors only, NO mean and NO sign of a real row
    python3 runs/loop/fx_goldnight.py score BATCH.json      # the batch and this file must be committed as they stand

Clock: New York. COMEX gold floor hours 08:20 to 13:30. One row a market, weekday and type:
- night: LONG at the open of the 13:30 bar, flat at the close of the last bar before 08:20 of the next weekday that has
         bars (Friday's trade ends Monday). `nights` = calendar nights held.
- day:   SHORT at the open of the 08:20 bar, flat at the close of the last bar before 13:30 the same day.
Entry at most 5 minutes late, exit at most 5 minutes early, else no trade.
Stop = K_GN (1.0) times the market's 20-session mean daily range (sessions before the entry's), no target
(`swing.sim_multi`: a bar that opens beyond the stop fills at that open). R on the trade's own risk.
Costs: xmkt.COST_PCT (round trip, % of price) plus FIN_PCT (0.010% of price) for each calendar night held, charged to
the long as financing of a spot position, all over the stop %. Bars are bid bars.
Control (ctrl = 1, same zid): the same entry, stop, exit and costs with the side by coin flip (seeded).
Only entries 2019-01-01 to 2022-12-31 are built; bars before 2018-10-01 and from 2023 are cut on load (cont.load).
Scores cluster by entry date over both markets (gold and silver move together).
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
import xmkt_data as XD  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = E.OUT.parent / "fx_goldnight"
MARKETS = XD.GROUPS["metal"]
OPEN, CLOSE, SLACK = 500, 810, 5            # 08:20 and 13:30 as minutes of the day
K_GN, FIN_PCT = 1.0, 0.010
COLS = ["zid", "ctrl", "type", "dir", "ts", "date", "mod", "entry", "stop_pct", "r", "exit", "bars", "nights", "cost"]


def build(sym: str, df1: pd.DataFrame | None = None, seed: int = 102) -> pd.DataFrame:
    t0 = time.time()
    df1 = C.load(sym)[0] if df1 is None else df1
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    td = X.sessions(idx, 17)
    days, starts = np.unique(td, return_index=True)
    ends = np.append(starts[1:], len(idx))
    nbar = ends - starts
    ok_day = nbar >= 0.5 * np.median(nbar)
    rng_d = np.array([(h[a:b].max() - l[a:b].min()) / c[b - 1] for a, b in zip(starts, ends)])
    vol20 = pd.Series(np.where(ok_day, rng_d, np.nan)).rolling(20, min_periods=10).mean().shift(1).to_numpy()
    vol_of = dict(zip(days, vol20))
    rng = np.random.default_rng(seed)
    first, last = np.datetime64(C.FIRST), np.datetime64(C.LAST)
    cdays, cstart = np.unique(cal, return_index=True)
    cend = np.append(cstart[1:], len(idx))
    rows, zid = [], 0

    def at(k, minute):
        """First bar of calendar day k at or after `minute` (at most SLACK late), and the last bar before it (at most SLACK early)."""
        m = mod[cstart[k]:cend[k]]
        i = int(np.searchsorted(m, minute, "left"))
        ent = cstart[k] + i if i < len(m) and m[i] - minute <= SLACK else -1
        ex = cstart[k] + i - 1 if i > 0 and minute - m[i - 1] <= SLACK + 1 else -1
        return ent, ex

    def emit(typ, d0, e, x, day, nights):
        nonlocal zid
        v = vol_of.get(td[e], np.nan)
        if e < 0 or x <= e or not v == v:
            return
        zid += 1
        pct = K_GN * v
        entry = o[e]
        risk = pct * entry
        cost = (X.COST_PCT[sym] + FIN_PCT * nights) / 100 / pct
        for ctrl, d in ((0, d0), (1, int(rng.choice((-1, 1))))):
            r, ex, n, _ = S.sim_multi(o, h, l, c, e, x, entry, entry - d * risk, d * np.inf, d)
            rows.append((zid, ctrl, typ, d, idx[e], day, int(mod[e]), entry, pct * 100, r, ex, n, nights, cost))

    wk = [k for k in range(len(cdays)) if pd.Timestamp(cdays[k]).dayofweek < 5]
    for a, k in enumerate(wk):
        day = cdays[k]
        if not (first <= day <= last):
            continue
        e_open, x_open = at(k, OPEN)
        e_close, x_close = at(k, CLOSE)
        emit("day", -1, e_open, x_close, day, 0)
        if a + 1 < len(wk):
            k2 = wk[a + 1]
            nights = int((cdays[k2] - day).astype(int))
            if nights <= 4 and cdays[k2] <= last:
                emit("night", 1, e_close, at(k2, OPEN)[1], day, nights)
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev.insert(1, "group", "metal")
    ev["date"] = pd.to_datetime(ev["date"])
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; real rows by type:", ev[ev["ctrl"] == 0].groupby("type").size().to_dict(), flush=True)
    return ev


def table(syms) -> pd.DataFrame:
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in syms], ignore_index=True)
    assert ev["date"].min() >= pd.Timestamp(C.FIRST) and ev["date"].max() <= pd.Timestamp(C.LAST)
    ev["net"] = ev["r"] - ev["cost"]
    ev["year"] = ev["date"].dt.year
    ev["day"] = ev["date"]
    return ev


def score_row(ev: pd.DataFrame, query: str) -> dict:
    r = F.score_row(ev, query)
    real = F.pair(ev, query)
    g, gse, _ = C.mstat(real["r"].to_numpy(), real["day"].values)
    r["gross_t"] = round(g / gse, 2) if gse else 0.0
    r["stopped_share"] = round(float((real["exit"] == -1).mean()), 3)
    r["worst_day_1k"] = round(float(real.groupby("day")["net"].sum().min() * 1000))
    r["gross_pct_of_price"] = round(float((real["r"] * real["stop_pct"]).mean()), 4)
    for k in ("groups_pos", "by_group"):
        r.pop(k, None)
    return r


def verdict(p: dict, rule: dict) -> tuple[str, list[str]]:
    yr = int(p["yrs_pos"].split("/")[0])
    checks = {
        f"net R above zero with a date-clustered t of at least {rule['t_min']}": p["r_net"] > 0 and p["t"] >= rule["t_min"],
        f"beats the coin-flip side at the same entries at t {rule['t_ctl_min']}": p["t_vs_ctl"] >= rule["t_ctl_min"],
        "positive at twice the costs": p["r_2x"] > 0,
        f"positive in at least {rule['yrs_min']} of 4 years": yr >= rule["yrs_min"],
    }
    lines = [f"{'MET' if ok else 'NOT MET'}: {k}" for k, ok in checks.items()]
    if all(checks.values()):
        return "small, a usable side rule", lines
    if p["r_net"] > 0 and p["t"] >= rule["t_line"]:
        return "in line with the published effect, not provable on four years", lines
    return "nothing", lines


def main(argv: list[str]) -> None:
    cmd = argv[0]
    if cmd == "build":
        OUT.mkdir(parents=True, exist_ok=True)
        for sym in (argv[1:] or MARKETS):
            build(sym).to_parquet(OUT / f"events_{sym}.parquet")
        return
    batch = json.loads(Path(argv[1]).read_text())
    ev = table(batch["markets"])
    if cmd == "power":
        for row in batch["rows"]:
            real = F.pair(ev, row["query"])
            _, se, nd = C.mstat(real["net"].to_numpy(), real["day"].values)
            _, dse, _ = C.mstat(real["diff"].to_numpy(), real["day"].values)
            pct = float(real["stop_pct"].median())
            print(f"{row['role']:9s} {row['query'][:44]:44s} trades {len(real):5d} dates {nd} se {se:.4f} R = {se * pct * 100:.2f} bp of price (edge for t 2: {2 * se:.3f} R)  "
                  f"se of the difference to the coin flip {dse:.4f}  median cost {real['cost'].median():.4f} R  median stop {pct:.3f}%  stopped {float((real['exit'] == -1).mean()):.3f}")
        prim = next(r for r in batch["rows"] if r["role"] == "primary")
        ctl = ev[ev["ctrl"] == 1].query(prim["query"])
        m, se, _ = C.mstat(ctl["r"].to_numpy(), ctl["day"].values)
        print(f"gate 0, coin-flip rows of the primary before costs: t {m / se:+.2f} (must be inside 2); planted +{batch['plant_r']} R: t {(m + batch['plant_r']) / se:+.2f}")
        return
    if cmd != "score":
        sys.exit(__doc__)
    paths = [argv[1]] + [str(HERE / f) for f in ("fx_goldnight.py", "fxside.py", "cont.py", "swing.py", "xmkt.py")]
    dirty = subprocess.run(["git", "status", "--porcelain", "--", *paths], capture_output=True, text=True, cwd=HERE.parents[1]).stdout
    tracked = subprocess.run(["git", "ls-files", "--", argv[1]], capture_output=True, text=True, cwd=HERE.parents[1]).stdout
    if dirty.strip() or not tracked.strip():
        sys.exit("the batch file or the code is not committed exactly as it stands: commit and push before scoring (pre-registration)")
    res = {"batch": Path(argv[1]).name, "rows": []}
    for row in batch["rows"]:
        r = score_row(ev, row["query"])
        res["rows"].append({"name": row["name"], "role": row["role"], "query": row["query"], **r})
        print(f"{row['role']:9s} {row['name'][:40]:40s} n {r['trades']:5d} dates {r['days']} R {r['r_net']:+.4f} t {r['t']:+.2f} gross {r['r_gross']:+.4f} (t {r['gross_t']:+.2f}, {r['gross_pct_of_price'] * 100:+.2f} bp) "
              f"coin {r['r_ctl']:+.4f} vs coin t {r['t_vs_ctl']:+.2f} yr {r['yrs_pos']} 2x {r['r_2x']:+.4f} ${r['usd_1k']:,} dd ${r['dd_1k_daily']:,} stopped {r['stopped_share']}", flush=True)
    prim = next(r for r in res["rows"] if r["role"] == "primary")
    res["verdict"], res["checks"] = verdict(prim, batch["rule"])
    print("VERDICT (primary):", res["verdict"])
    print("\n".join(res["checks"]))
    out = HERE / "results" / (Path(argv[1]).stem + "_result.json")
    out.write_text(json.dumps(res, indent=1))
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1:])
