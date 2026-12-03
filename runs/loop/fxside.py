"""Improvement loop, cycle 54 (design log D75, under the coordinator's D72): the ASIAN-RANGE RAID as a side rule on the
11 free HistData FX / metal / energy markets, at the London and New York opens.

ICT-concept rules, NOT ICT models, no fidelity count. The concept comes from FX (London runs one side of the Asian
range, the day goes the other way); cycle 52 could only try it on three index futures at 09:30.

    python3 runs/loop/fxside.py build                 # 11 markets, under a minute each; prints row counts only
    python3 runs/loop/fxside.py power BATCH.json      # counts and standard errors only, NO mean and NO sign of a real row
    python3 runs/loop/fxside.py score BATCH.json      # the batch and this file must be committed as they stand

Clock: New York time. A session runs 17:00 to 16:59. Asian range = high / low of the session's 20:00-23:59 bars
(side.py's window), at least 120 bars. London window = 02:00-04:59. All conditions read bars BEFORE the entry bar.
Types (one trade a market-session and type at most):
- ldn_fade:   the FIRST bar from 00:00 on that trades beyond the Asian high or low lies inside the London window and
              takes one side only. Entry at the open of the next 1-minute bar (at most 5 minutes later), AGAINST the
              raid (high run -> short, low run -> long). Flat at the day's last bar at or before 11:59.
- ldn_fade_pl: PLACEBO of about the same frequency: the same rule with a range of the SAME WIDTH centred on the open of
              the first bar from 00:00 (levels the same distance apart, not at the Asian high / low; the two sets come
              close together only when midnight opens mid-range).
- ldn_end:    at the 05:00 bar's open: London traded beyond one side of the Asian range and not the other -> toward
              the other side. Flat at the 11:59 bar.
- ny_side:    the same condition, entered at the 08:30 bar's open, flat at the day's last bar at or before 15:59.
Stop = cont.K_SW times the market's 20-session mean daily range (what 0.5% of price is on ES / NQ / YM), no target.
R on the trade's own risk; costs xmkt.COST_PCT (round trip, % of price) over the stop %. Bars are bid bars.
Control (ctrl = 1, same zid): the same entry, stop and exit with the side by coin flip (seeded in the builder).
Only sessions with entries 2019-01-01 to 2022-12-31 are built; bars before 2018-10-01 and from 2023 are cut on load.
Scores cluster by calendar date over all markets (the dollar moves them together).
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
import xmkt as X  # noqa: E402
import xmkt_data as XD  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = E.OUT.parent / "fxside"
MARKETS = XD.GROUPS["fx"] + XD.GROUPS["metal"] + XD.GROUPS["energy"]
ASIA0, LDN0, LDN1, NY0, NOON, FLAT = 1200, 120, 300, 510, 719, 959
COLS = ["zid", "ctrl", "type", "dir", "ts", "date", "mod", "entry", "level", "stop_pct", "r", "exit", "bars", "cost"]


def raid(h, l, mod, a, b, ah, al):
    """First bar i in a..b-1 (the bars from 00:00 on) trading beyond ah / al. Returns (i, side taken +1 high / -1 low) or
    None when there is none, it takes both sides, or it lies outside the London window."""
    out = (h[a:b] > ah) | (l[a:b] < al)
    if not out.any():
        return None
    i = a + int(np.argmax(out))
    up, dn = h[i] > ah, l[i] < al
    if up == dn or not (LDN0 <= mod[i] < LDN1):
        return None
    return i, (1 if up else -1)


def build(sym: str, df1: pd.DataFrame | None = None, seed: int = 75) -> pd.DataFrame:
    t0 = time.time()
    df1 = C.load(sym)[0] if df1 is None else df1
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    mins = idx.values.astype("datetime64[m]").astype("int64")
    td = X.sessions(idx, 17)
    days, starts = np.unique(td, return_index=True)
    ends = np.append(starts[1:], len(idx))
    nbar = ends - starts
    ok_day = nbar >= 0.5 * np.median(nbar)
    rng_d = np.array([(h[a:b].max() - l[a:b].min()) / c[b - 1] for a, b in zip(starts, ends)])
    vol20 = pd.Series(np.where(ok_day, rng_d, np.nan)).rolling(20, min_periods=10).mean().shift(1).to_numpy()
    rng = np.random.default_rng(seed)
    first, last = np.datetime64(C.FIRST), np.datetime64(C.LAST)
    rows, zid = [], 0

    def emit(typ, e, d0, level, end, j):
        nonlocal zid
        pct = C.K_SW * vol20[j]
        if not pct == pct or end <= e:
            return
        zid += 1
        entry = o[e]
        coin = int(rng.choice((-1, 1)))
        for ctrl, d in ((0, int(d0)), (1, coin)):
            r, x, n = E.simulate(h, l, c, e, end, entry, entry - d * pct * entry, d, rr=1e6)
            rows.append((zid, ctrl, typ, d, idx[e], days[j], int(mod[e]), entry, level, pct * 100, r, x, n, X.COST_PCT[sym] / 100 / pct))

    for j, (a, b) in enumerate(zip(starts, ends)):
        m = mod[a:b]
        am = np.flatnonzero(m >= ASIA0)                       # 20:00-23:59 of the session's first evening
        day = np.flatnonzero(m < 1020)                        # the bars from 00:00 to 16:59
        asia = (h[a + am].max(), l[a + am].min()) if len(am) >= 120 else None
        if asia is not None and len(day) and ok_day[j] and first <= days[j] <= last:
            d0 = a + int(day[0])
            noon = np.flatnonzero(m[day] <= NOON)
            flat = np.flatnonzero(m[day] <= FLAT)
            noon = d0 + int(noon[-1]) if len(noon) else -1
            flat = d0 + int(flat[-1]) if len(flat) else -1
            half = (asia[0] - asia[1]) / 2
            for typ, lv in (("ldn_fade", asia), ("ldn_fade_pl", (o[d0] + half, o[d0] - half) if half > 0 else None)):
                got = raid(h, l, mod, d0, b, *lv) if lv is not None else None
                if got is not None and got[0] + 1 < b and mins[got[0] + 1] - mins[got[0]] <= 5 and mod[got[0] + 1] < 1020:
                    emit(typ, got[0] + 1, -got[1], lv[0] if got[1] > 0 else lv[1], noon, j)
            ld = d0 + np.flatnonzero((m[day] >= LDN0) & (m[day] < LDN1))
            if len(ld):
                up, dn = h[ld].max() > asia[0], l[ld].min() < asia[1]
                if up != dn:
                    for typ, at, end in (("ldn_end", LDN1, noon), ("ny_side", NY0, flat)):
                        w = np.flatnonzero(m[day] == at)
                        if len(w):
                            emit(typ, d0 + int(w[0]), -1 if up else 1, asia[0] if up else asia[1], end, j)
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev.insert(1, "group", X.GROUP.get(sym, "fx"))
    ev["date"] = pd.to_datetime(ev["date"])
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; real rows by type:", ev[ev["ctrl"] == 0].groupby("type").size().to_dict(), flush=True)
    return ev


def table(syms) -> pd.DataFrame:
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in syms], ignore_index=True)
    assert ev["date"].min() >= pd.Timestamp(C.FIRST) and ev["date"].max() <= pd.Timestamp(C.LAST)
    ev["net"] = ev["r"] - ev["cost"]
    ev["year"] = ev["date"].dt.year
    ev["day"] = ev["ts"].dt.tz_localize(None).dt.normalize()            # the calendar date of the entry: the cluster
    return ev


def pair(ev: pd.DataFrame, query: str) -> pd.DataFrame:
    sel = ev.query(query)
    real = sel[sel["ctrl"] == 0].copy()
    ctl = sel[sel["ctrl"] == 1].set_index(["sym", "zid"])["net"]
    real["ctl"] = ctl.reindex(pd.MultiIndex.from_frame(real[["sym", "zid"]])).to_numpy()
    real["diff"] = real["net"] - real["ctl"]
    return real


def score_row(ev: pd.DataFrame, query: str) -> dict:
    real = pair(ev, query)
    m, se, nd = C.mstat(real["net"].to_numpy(), real["day"].values)
    dm, dse, _ = C.mstat(real["diff"].to_numpy(), real["day"].values)
    out = dict(trades=len(real), days=nd, r_net=round(m, 4), se=round(se, 4), t=round(m / se, 2) if se else 0.0,
               r_gross=round(float(real["r"].mean()), 4), r_2x=round(float((real["net"] - real["cost"]).mean()), 4),
               r_ctl=round(float(real["ctl"].mean()), 4), diff=round(dm, 4), t_vs_ctl=round(dm / dse, 2) if dse else 0.0)
    for name, d in (("long", 1), ("short", -1)):
        s = real[real["dir"] == d]
        a, ase, _ = C.mstat(s["net"].to_numpy(), s["day"].values)
        out[name] = dict(trades=len(s), r_net=round(a, 4), t=round(a / ase, 2) if ase else 0.0)
    bm, bg, by = (real.groupby(k)["net"].mean() for k in ("sym", "group", "year"))
    cum = real.groupby("day")["net"].sum().sort_index().cumsum()
    out.update(mkts_pos=f"{int((bm > 0).sum())}/{len(bm)}", groups_pos=f"{int((bg > 0).sum())}/{len(bg)}", yrs_pos=f"{int((by > 0).sum())}/{len(by)}",
               usd_1k=round(float(real["net"].sum() * 1000)), dd_1k_daily=round(float((cum - cum.cummax().clip(lower=0)).min() * 1000)),
               win_share=round(float((real["net"] > 0).mean()), 3), stop_pct_median=round(float(real["stop_pct"].median()), 3),
               cost_median=round(float(real["cost"].median()), 4), exits={str(k): int(v) for k, v in real["exit"].value_counts().items()},
               by_market={k: round(float(v), 4) for k, v in bm.items()}, by_group={k: round(float(v), 4) for k, v in bg.items()},
               by_year={str(k): round(float(v), 4) for k, v in by.items()})
    return out


def verdict(p: dict, placebo: dict, rule: dict) -> tuple[str, list[str]]:
    mk, gp, yr = (int(p[k].split("/")[0]) for k in ("mkts_pos", "groups_pos", "yrs_pos"))
    checks = {
        f"net R above zero with a day-clustered t of at least {rule['t_min']}": p["r_net"] > 0 and p["t"] >= rule["t_min"],
        f"beats the coin-flip side at the same entries at t {rule['t_ctl_min']}": p["t_vs_ctl"] >= rule["t_ctl_min"],
        "positive at twice the costs": p["r_2x"] > 0,
        f"positive on at least {rule['mkts_min']} markets and {rule['groups_min']} groups": mk >= rule["mkts_min"] and gp >= rule["groups_min"],
        f"positive in at least {rule['yrs_min']} of 4 years": yr >= rule["yrs_min"],
        f"at least {rule['placebo_gap']} R better than its placebo": p["r_net"] - placebo["r_net"] >= rule["placebo_gap"],
    }
    lines = [f"{'MET' if ok else 'NOT MET'}: {k}" for k, ok in checks.items()]
    return ("small, a usable side rule" if all(checks.values()) else "nothing"), lines


def committed(path: str) -> bool:
    out = subprocess.run(["git", "status", "--porcelain", "--", path, str(HERE / "fxside.py")], capture_output=True, text=True, cwd=HERE.parents[1]).stdout
    tracked = subprocess.run(["git", "ls-files", "--", path], capture_output=True, text=True, cwd=HERE.parents[1]).stdout
    return bool(tracked.strip()) and not out.strip()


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
            real = pair(ev, row["query"])
            _, se, nd = C.mstat(real["net"].to_numpy(), real["day"].values)
            _, dse, _ = C.mstat(real["diff"].to_numpy(), real["day"].values)
            print(f"{row['role']:9s} {row['query']:24s} trades {len(real):5d} days {nd} markets {real['sym'].nunique():2d} se {se:.4f} R "
                  f"(edge for t 2: {2 * se:.3f})  se of the difference to the coin flip {dse:.4f}  median cost {real['cost'].median():.3f} R  "
                  f"median stop {real['stop_pct'].median():.3f}%")
        # gate 0 on the coin-flip rows only: they must be flat, and a planted edge must be found
        ctl = ev[(ev["ctrl"] == 1) & (ev["type"] == batch["rows"][0]["query"].split("'")[1])]
        m, se, _ = C.mstat(ctl["r"].to_numpy(), ctl["day"].values)
        print(f"gate 0, coin-flip rows of the primary before costs: t {m / se:+.2f} (must be inside 2); planted +{batch['plant_r']} R: t {(m + batch['plant_r']) / se:+.2f}")
        return
    if cmd != "score":
        sys.exit(__doc__)
    if not committed(argv[1]):
        sys.exit("the batch file or fxside.py is not committed exactly as it stands: commit and push before scoring (pre-registration)")
    res = {"batch": Path(argv[1]).name, "rows": []}
    for row in batch["rows"]:
        r = score_row(ev, row["query"])
        res["rows"].append({"name": row["name"], "role": row["role"], "query": row["query"], **r})
        print(f"{row['role']:9s} {row['query']:24s} n {r['trades']:5d} days {r['days']} R {r['r_net']:+.3f} t {r['t']:+.2f} coin {r['r_ctl']:+.3f} vs coin t {r['t_vs_ctl']:+.2f} "
              f"L {r['long']['r_net']:+.3f} S {r['short']['r_net']:+.3f} mk {r['mkts_pos']} gr {r['groups_pos']} yr {r['yrs_pos']} 2x {r['r_2x']:+.3f} "
              f"${r['usd_1k']:,} dd ${r['dd_1k_daily']:,}", flush=True)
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
