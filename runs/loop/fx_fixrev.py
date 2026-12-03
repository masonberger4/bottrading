"""Improvement loop, FX lane cycle F1 (lane design log DF1, under the coordinator's D72): the dollar's reversal around
the three currency fixes, on the 7 HistData FX pairs.

ICT-concept rule (ICT's session times with a mechanical direction rule), NOT an ICT model, no fidelity count. The
direction rule is a published effect: Krohn, Mueller and Whelan, "Foreign Exchange Fixings and Returns Around the
Clock" (Journal of Finance 2024; data 1999-2019): the dollar rises before the Tokyo fix and before the ECB fix and
falls after the Tokyo fix and after the London fix. The paper says full quoted spreads remove the profit.

    python3 runs/loop/fx_fixrev.py build                 # 7 pairs, seconds each; prints row counts only
    python3 runs/loop/fx_fixrev.py power BATCH.json      # counts and standard errors only, NO mean and NO sign of a real row
    python3 runs/loop/fx_fixrev.py score BATCH.json      # the batch and this file must be committed as they stand

Clock: the bars are New York time. A session runs 17:00 to 16:59 and carries the date it ends on (Monday to Friday).
The fix times are local and are converted for each date (daylight saving in each place):
  T = 09:55 Tokyo, EO = 08:00 Frankfurt (European open), E = 14:15 Frankfurt (ECB fix), L = 16:00 London.
Types (one trade a pair-session and type; `usd` = +1 long the dollar, -1 short the dollar):
- pre_t:  18:00 New York to T, long the dollar.   The paper starts at 17:00; the first hour is left out because the
          bars are bid quotes and the spread is wide at the daily rollover.
- post_t: T to EO, short the dollar.
- pre_e:  EO to E, long the dollar.
- post_l: L to 16:30 New York, short the dollar.  The paper ends at 17:00; the last half hour is left out (same reason).
- e_l:    E to L, long the dollar. PLACEBO: the paper finds no pattern between the two fixes.
Entry = the open of the first 1-minute bar at or after the window's start (at most 5 minutes late). Exit = the close of
the last bar before the window's end (at most 5 minutes early). A window needs bars in at least half of its minutes.
Stop = cont.K_SW times the pair's 20-session mean daily range (sessions before this one), no target (`swing.sim_multi`).
R on the trade's own risk; costs xmkt.COST_PCT (round trip, % of price) over the stop %. Bars are bid bars.
Control (ctrl = 1, same zid): the same entry, stop and exit with the side by coin flip (seeded in the builder).
Only sessions 2019-01-01 to 2022-12-31 are built; bars before 2018-10-01 and from 2023 are cut on load (cont.load).
Scores cluster by session date over all pairs and windows (the dollar moves every trade together).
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
OUT = E.OUT.parent / "fx_fixrev"
MARKETS = XD.GROUPS["fx"]
NY = "America/New_York"
LEGS = {"pre_t": 1, "post_t": -1, "pre_e": 1, "post_l": -1, "e_l": 1}       # the dollar side of each window
SLACK = 5                                                                  # minutes an entry may be late / an exit early
COLS = ["zid", "ctrl", "type", "usd", "dir", "ts", "date", "mod", "entry", "stop_pct", "r", "exit", "bars", "mins", "cost"]


def usd_sign(sym: str) -> int:
    """+1 when buying the pair buys the dollar (USDJPY), -1 when it sells the dollar (EURUSD)."""
    return 1 if sym.startswith("USD") else -1


def windows(day: pd.Timestamp) -> dict[str, tuple[pd.Timestamp, pd.Timestamp]]:
    """The five windows of the session ending on `day` (a date), as New York instants (start, end)."""
    d, p = pd.Timestamp(day).normalize().tz_localize(None), pd.Timestamp(day).normalize().tz_localize(None) - pd.Timedelta(days=1)

    def at(base, hm, tz):
        return (base + pd.Timedelta(hm)).tz_localize(tz).tz_convert(NY)

    t = at(d, "09:55:00", "Asia/Tokyo")
    eo, e, lon = at(d, "08:00:00", "Europe/Berlin"), at(d, "14:15:00", "Europe/Berlin"), at(d, "16:00:00", "Europe/London")
    return {"pre_t": (at(p, "18:00:00", NY), t), "post_t": (t, eo), "pre_e": (eo, e), "e_l": (e, lon), "post_l": (lon, at(d, "16:30:00", NY))}


def build(sym: str, df1: pd.DataFrame | None = None, seed: int = 101) -> pd.DataFrame:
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
    rng = np.random.default_rng(seed)
    first, last = np.datetime64(C.FIRST), np.datetime64(C.LAST)
    us, slack = usd_sign(sym), pd.Timedelta(minutes=SLACK)
    rows, zid = [], 0
    for j, day in enumerate(days):
        if not (first <= day <= last) or pd.Timestamp(day).dayofweek > 4 or not vol20[j] == vol20[j]:
            continue
        pct = C.K_SW * vol20[j]
        for typ, (a, b) in windows(pd.Timestamp(day)).items():
            e, x = int(idx.searchsorted(a, "left")), int(idx.searchsorted(b, "left")) - 1
            mins = int((b - a).total_seconds() // 60)
            if x <= e or idx[e] - a > slack or b - idx[x] > slack + pd.Timedelta(minutes=1) or (x - e + 1) < 0.5 * mins:
                continue
            zid += 1
            entry = o[e]
            risk = pct * entry
            coin = int(rng.choice((-1, 1)))
            for ctrl, usd in ((0, LEGS[typ]), (1, coin)):
                d = usd * us
                r, ex, n, _ = S.sim_multi(o, h, l, c, e, x, entry, entry - d * risk, d * np.inf, d)
                rows.append((zid, ctrl, typ, usd, d, idx[e], day, int(mod[e]), entry, pct * 100, r, ex, n, mins, X.COST_PCT[sym] / 100 / pct))
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev.insert(1, "group", "fx")
    ev["date"] = pd.to_datetime(ev["date"])
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; real rows by type:", ev[ev["ctrl"] == 0].groupby("type").size().to_dict(), flush=True)
    return ev


def table(syms) -> pd.DataFrame:
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in syms], ignore_index=True)
    assert ev["date"].min() >= pd.Timestamp(C.FIRST) and ev["date"].max() <= pd.Timestamp(C.LAST)
    ev["net"] = ev["r"] - ev["cost"]
    ev["year"] = ev["date"].dt.year
    ev["day"] = ev["date"]                                      # the cluster: one per session date
    return ev


def verdict(p: dict, placebo: dict, rule: dict) -> tuple[str, list[str]]:
    mk, yr, lg = int(p["mkts_pos"].split("/")[0]), int(p["yrs_pos"].split("/")[0]), sum(v > 0 for v in p["by_leg"].values())
    checks = {
        f"net R above zero with a date-clustered t of at least {rule['t_min']}": p["r_net"] > 0 and p["t"] >= rule["t_min"],
        f"beats the coin-flip side at the same entries at t {rule['t_ctl_min']}": p["t_vs_ctl"] >= rule["t_ctl_min"],
        "positive at twice the costs": p["r_2x"] > 0,
        f"positive on at least {rule['mkts_min']} of 7 pairs": mk >= rule["mkts_min"],
        f"positive in at least {rule['yrs_min']} of 4 years": yr >= rule["yrs_min"],
        f"positive after costs in at least {rule['legs_min']} of its windows": lg >= rule["legs_min"],
        f"at least {rule['placebo_gap']} R better than its placebo": p["r_net"] - placebo["r_net"] >= rule["placebo_gap"],
    }
    lines = [f"{'MET' if ok else 'NOT MET'}: {k}" for k, ok in checks.items()]
    if all(checks.values()):
        return "small, a usable side rule", lines
    if p["gross_t"] >= rule["t_min"] and p["t_vs_ctl"] >= rule["t_ctl_min"]:
        return "the published effect is there before costs, not tradeable at these costs", lines
    return "nothing", lines


def score_row(ev: pd.DataFrame, query: str) -> dict:
    r = F.score_row(ev, query)
    real = F.pair(ev, query)
    g, gse, _ = C.mstat(real["r"].to_numpy(), real["day"].values)
    r["gross_t"] = round(g / gse, 2) if gse else 0.0
    r["by_leg"] = {k: round(float(v), 4) for k, v in real.groupby("type")["net"].mean().items()}
    r["by_leg_gross"] = {k: round(float(v), 4) for k, v in real.groupby("type")["r"].mean().items()}
    r["stopped_share"] = round(float((real["exit"] == -1).mean()), 3)
    r["worst_day_1k"] = round(float(real.groupby("day")["net"].sum().min() * 1000))
    for k in ("groups_pos", "by_group"):
        r.pop(k, None)
    return r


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
            print(f"{row['role']:9s} {row['query'][:60]:60s} trades {len(real):6d} dates {nd} pairs {real['sym'].nunique()} se {se:.4f} R "
                  f"(edge for t 2: {2 * se:.3f})  se of the difference to the coin flip {dse:.4f}  median cost {real['cost'].median():.3f} R  "
                  f"median stop {real['stop_pct'].median():.3f}%  stopped {float((real['exit'] == -1).mean()):.3f}")
        prim = next(r for r in batch["rows"] if r["role"] == "primary")
        ctl = ev[ev["ctrl"] == 1].query(prim["query"])
        m, se, _ = C.mstat(ctl["r"].to_numpy(), ctl["day"].values)
        print(f"gate 0, coin-flip rows of the primary before costs: t {m / se:+.2f} (must be inside 2); planted +{batch['plant_r']} R: t {(m + batch['plant_r']) / se:+.2f}")
        return
    if cmd != "score":
        sys.exit(__doc__)
    paths = [argv[1]] + [str(HERE / f) for f in ("fx_fixrev.py", "fxside.py", "cont.py", "swing.py", "xmkt.py")]
    dirty = subprocess.run(["git", "status", "--porcelain", "--", *paths], capture_output=True, text=True, cwd=HERE.parents[1]).stdout
    tracked = subprocess.run(["git", "ls-files", "--", argv[1]], capture_output=True, text=True, cwd=HERE.parents[1]).stdout
    if dirty.strip() or not tracked.strip():
        sys.exit("the batch file or the code is not committed exactly as it stands: commit and push before scoring (pre-registration)")
    res = {"batch": Path(argv[1]).name, "rows": []}
    for row in batch["rows"]:
        r = score_row(ev, row["query"])
        res["rows"].append({"name": row["name"], "role": row["role"], "query": row["query"], **r})
        print(f"{row['role']:9s} {row['name'][:44]:44s} n {r['trades']:6d} dates {r['days']} R {r['r_net']:+.3f} t {r['t']:+.2f} gross {r['r_gross']:+.3f} (t {r['gross_t']:+.2f}) "
              f"coin {r['r_ctl']:+.3f} vs coin t {r['t_vs_ctl']:+.2f} mk {r['mkts_pos']} yr {r['yrs_pos']} 2x {r['r_2x']:+.3f} ${r['usd_1k']:,} dd ${r['dd_1k_daily']:,}", flush=True)
        print("          by window, net:", r["by_leg"], "gross:", r["by_leg_gross"], flush=True)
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
