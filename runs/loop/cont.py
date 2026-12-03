"""Improvement loop, cycle 50 (design log D70): the multi-day CONTINUATION base, tested on other markets only.

NOT offered as an ICT model (no fidelity count). It was CHOSEN AFTER SEEING cycle 28's mirrored rows (both of Mase's
swing fades lost to their mirrored trades), so its ES / NQ / YM 2019-22 figure is a description and decides nothing.
The only test is the primary row on the free HistData markets, with the rule written before any mean was seen.

    python3 runs/loop/cont.py build                 # all HistData markets, then ES NQ YM (about a minute a market)
    python3 runs/loop/cont.py power BATCH.json      # counts and standard errors only, NO mean and NO sign
    python3 runs/loop/cont.py score BATCH.json      # the batch must be committed as it stands

Event (bullish side; bearish mirrored), on 240-minute candles and on daily candles (a session: 17:00 start on the
HistData markets, 18:00 on the futures; 240m candles are counted from the session start):
- level: a 3-candle swing high (a candle whose high is above both neighbours' highs), known when the candle after it
  has closed. It lives 10 sessions (240m) / 30 sessions (daily) and dies at the first later candle that trades above it.
- displacement through the level: that first candle CLOSES above the level, closes above its open, its body is at least
  half its range, and its range is at least the mean range of the 20 candles before it. Type 'disp'.
  Type 'plain' = the first candle closes above the level but is not a displacement candle (read beside the primary).
  A candle that trades above and closes back under is a run on the level: no trade, the level is dead.
- at most one trade per candle and side (several levels broken by one candle = one trade).
- entry: at the market, the open of the first 1-minute bar between 02:00 and 15:30 New York that lies inside the NEXT
  candle of that timeframe (daily: the next session's 02:00 bar). No such bar = no trade.
- stop: K_SW times the 20-session mean daily range of the market (sessions before the entry's), which is what 0.5% of
  price is on ES / NQ / YM (0.5 / 1.3086, the pooled 2019-22 median of D48). Target 2R. No other exit rule.
- hold: to the 15:59 bar 10 sessions (240m) / 30 sessions (daily) after the entry's session, or the last bar on file.
  `swing.sim_multi`: a bar that opens beyond the stop fills at that open; one that opens beyond the target fills at
  the target; in the entry bar only the stop can be hit; a later bar holding both counts as the stop.
- costs: HistData markets `xmkt.COST_PCT` (round trip, % of price) over the stop %; futures $5 a side plus one more
  round trip per roll crossed. NOT modelled on the HistData markets: overnight financing (swap) of a spot position.
  The bars are bid bars; a market entry needs no fill assumption beyond the round-trip cost.
- control (ctrl 1..N_CTRL of the same zid): the SAME SIDE entered at a random 1-minute bar (02:00-15:30) of the same
  market in the same calendar month, with the stop rule, target and hold of the real trade. Seeded.
Only entries from 2019-01-01 to 2022-12-31 are built; bars before 2018-10-01 and after 2022-12-31 are cut off on load.
The t-stat that decides has one cluster per entry calendar month over all markets (trades overlap for weeks).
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
import swing as S  # noqa: E402
import xmkt as X  # noqa: E402
import xmkt_data as XD  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = E.OUT.parent / "cont"
K_SW = 0.5 / 1.3086                      # stop as a share of the 20-session mean daily range (0.5% on the futures)
RR = 2.0
TF = {"240m": (240, 10), "D": (0, 30)}   # candle minutes (0 = the session), life of a level and hold in sessions
N_CTRL = 5
LOAD_FROM, FIRST, LAST = "2018-10-01", "2019-01-01", "2022-12-31"
PRIMARY_GROUPS = ("fx", "metal", "energy")
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "month", "mod", "entry", "level", "stop_pct", "r", "exit", "bars",
        "hold_days", "gap", "cost"]


def load(sym: str):
    df = X.load(sym)
    keep = (df.index >= pd.Timestamp(LOAD_FROM, tz=df.index.tz)) & (df.index < pd.Timestamp("2023-01-01", tz=df.index.tz))
    df = df[keep]
    meta = None
    if sym in X.FUT:
        meta = pd.read_parquet(E.DATA / f"{sym}_1min_dbmeta.parquet")[keep]
    return df, meta


def candles(o, h, l, c, sess_i, mins, tfmin):
    """Candles of one timeframe: arrays (open, high, low, close, last 1m bar, session index). 240m candles are counted from
    the session start."""
    key = sess_i.astype(np.int64) * 10 + (mins // tfmin if tfmin else 0)
    st = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    en = np.r_[st[1:], len(key)]
    return (o[st], np.maximum.reduceat(h, st), np.minimum.reduceat(l, st), c[en - 1], en - 1, sess_i[st])


def breaks(co, ch, cl, cc, csess, life):
    """(candle index, side, level, is displacement) for every first close beyond a live swing level; one per candle and side."""
    n = len(co)
    rng = ch - cl
    mean20 = pd.Series(rng).rolling(20).mean().shift(1).to_numpy()
    out = []
    live = {1: [], -1: []}                                # (level, session of the swing candle)
    for k in range(2, n):
        i = k - 2                                         # swing candle i is known once candle i + 1 = k - 1 has closed
        if i >= 1:
            if ch[i] > ch[i - 1] and ch[i] > ch[i + 1]:
                live[1].append((ch[i], csess[i]))
            if cl[i] < cl[i - 1] and cl[i] < cl[i + 1]:
                live[-1].append((cl[i], csess[i]))
        for d in (1, -1):
            keep, hit = [], []
            for lv, s0 in live[d]:
                if csess[k] - s0 > life:
                    continue
                if (ch[k] > lv) if d > 0 else (cl[k] < lv):
                    hit.append(lv)
                else:
                    keep.append((lv, s0))
            live[d] = keep
            closed = [lv for lv in hit if (cc[k] - lv) * d > 0]
            if not closed:
                continue
            disp = bool((cc[k] - co[k]) * d > 0 and abs(cc[k] - co[k]) >= 0.5 * rng[k] and mean20[k] == mean20[k] and rng[k] >= mean20[k])
            out.append((k, d, max(closed) if d > 0 else min(closed), disp))
    return out


def build(sym: str, data=None, seed: int = 70) -> pd.DataFrame:
    t0 = time.time()
    fut = sym in X.FUT
    df1, meta = data if data is not None else load(sym)
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n1 = len(idx)
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    start_hour = 18 if fut else 17
    td = X.sessions(idx, start_hour)
    days, starts, sess_i = np.unique(td, return_index=True, return_inverse=True)
    ends = np.r_[starts[1:], n1]
    mins = (mod - start_hour * 60) % 1440
    nbar = ends - starts
    ok_day = np.ones(len(days), bool) if fut else nbar >= 0.5 * np.median(nbar)
    drng = np.array([(h[a:b].max() - l[a:b].min()) / c[b - 1] for a, b in zip(starts, ends)])
    vol20 = pd.Series(np.where(ok_day, drng, np.nan)).rolling(20, min_periods=10).mean().shift(1).to_numpy()
    flat = np.array([a + int(np.flatnonzero(mod[a:b] <= E.T_FLAT)[-1]) if (mod[a:b] <= E.T_FLAT).any() else b - 1
                     for a, b in zip(starts, ends)])
    adj = meta["adj"].to_numpy(float) if fut else np.zeros(n1)
    rollc = np.cumsum(meta["roll"].to_numpy(bool)) if fut else np.zeros(n1, int)
    rt_pts = 2 * E.SIDE_USD / E.PT_USD[sym] if fut else 0.0
    in_win = (mod >= E.T_OPEN) & (mod <= E.T_LAST)
    cal_month = idx.tz_localize(None).values.astype("datetime64[M]")
    first, last = np.datetime64(FIRST), np.datetime64(LAST)
    rng = np.random.default_rng(seed + sum(map(ord, sym)))
    rows, zid = [], 0

    def one(e, d, hold):
        """(row tail) of a trade entered at the open of bar e, or None."""
        j = sess_i[e]
        pct = K_SW * vol20[j]
        raw = o[e] - adj[e]
        if not pct == pct or raw <= 0:
            return None
        end = int(flat[min(j + hold, len(days) - 1)])
        if end <= e:
            end = n1 - 1
        if end <= e:
            return None
        risk = pct * raw
        r, x, nb, g = S.sim_multi(o, h, l, c, e, end, o[e], o[e] - d * risk, o[e] + d * RR * risk, d)
        cost = rt_pts * (1 + int(rollc[e + nb] - rollc[e])) / risk if fut else X.COST_PCT[sym] / 100 / pct
        return (idx[e], days[j], cal_month[e], int(mod[e]), o[e], pct * 100, r, x, nb, int(sess_i[e + nb] - j), g, cost)

    for tf, (tfmin, life) in TF.items():
        co, ch, cl, cc, cend, csess = candles(o, h, l, c, sess_i, mins, tfmin)
        for k, d, level, disp in breaks(co, ch, cl, cc, csess, life):
            if k + 1 >= len(cend):
                continue
            a, b = int(cend[k]) + 1, int(cend[k + 1]) + 1          # the next candle's 1m bars
            w = np.flatnonzero(in_win[a:b])
            if not len(w):
                continue
            e = a + int(w[0])
            if not (first <= days[sess_i[e]] <= last):
                continue
            real = one(e, d, life)
            if real is None:
                continue
            zid += 1
            typ = "disp" if disp else "plain"
            rows.append((zid, 0, typ, tf, d, *real[:5], level, *real[5:]))
            pool = np.flatnonzero(in_win & (cal_month == cal_month[e]))
            got, tries = 0, 0
            while got < N_CTRL and tries < 50:
                tries += 1
                ctl = one(int(rng.choice(pool)), d, life)
                if ctl is not None:
                    got += 1
                    rows.append((zid, got, typ, tf, d, *ctl[:5], np.nan, *ctl[5:]))
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev.insert(1, "group", "fut" if fut else X.GROUP[sym])
    ev["date"] = pd.to_datetime(ev["date"])
    ev["month"] = pd.to_datetime(ev["month"])
    real = ev[ev["ctrl"] == 0]
    print(f"{sym}: {len(real)} real trades in {time.time() - t0:.0f}s:", real.groupby(["tf", "type"]).size().to_dict(),
          "median stop %:", round(float(real["stop_pct"].median()), 3), "median cost R:", round(float(real["cost"].median()), 3), flush=True)
    return ev


def table(syms) -> pd.DataFrame:
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in syms], ignore_index=True)
    assert ev["date"].min() >= pd.Timestamp(FIRST) and ev["date"].max() <= pd.Timestamp(LAST)
    ev["net"] = ev["r"] - ev["cost"]
    ev["year"] = ev["date"].dt.year
    return ev


def mstat(x: np.ndarray, months) -> tuple[float, float, int]:
    """(mean, standard error with one cluster per calendar month, months)."""
    n = len(x)
    if not n:
        return 0.0, 0.0, 0
    m = float(np.mean(x))
    infl = pd.Series(x - m).groupby(np.asarray(months)).sum() / n
    return m, float(np.sqrt((infl ** 2).sum())), int(len(infl))


def pair(ev: pd.DataFrame, query: str) -> pd.DataFrame:
    """Real trades of a row with `ctl` = the mean net R of their own controls and `diff` = net - ctl."""
    sel = ev.query(query)
    real = sel[sel["ctrl"] == 0].copy()
    ctl = sel[sel["ctrl"] > 0].groupby(["sym", "zid"])["net"].mean()
    real["ctl"] = ctl.reindex(pd.MultiIndex.from_frame(real[["sym", "zid"]])).to_numpy()
    real["diff"] = real["net"] - real["ctl"]
    return real


def score_row(ev: pd.DataFrame, query: str) -> dict:
    real = pair(ev, query)
    mo = real["month"].values
    m, se, nm = mstat(real["net"].to_numpy(), mo)
    dm, dse, _ = mstat(real["diff"].to_numpy(), mo)
    out = dict(trades=len(real), months=nm, r_net=round(m, 4), se=round(se, 4), t=round(m / se, 2) if se else 0.0,
               r_gross=round(float(real["r"].mean()), 4), r_2x=round(float((real["net"] - real["cost"]).mean()), 4),
               r_ctl=round(float(real["ctl"].mean()), 4), diff=round(dm, 4), t_vs_ctl=round(dm / dse, 2) if dse else 0.0)
    for name, d in (("long", 1), ("short", -1)):
        s = real[real["dir"] == d]
        a, ase, _ = mstat(s["net"].to_numpy(), s["month"].values)
        b, bse, _ = mstat(s["diff"].to_numpy(), s["month"].values)
        out[name] = dict(trades=len(s), r_net=round(a, 4), t=round(a / ase, 2) if ase else 0.0, r_ctl=round(float(s["ctl"].mean()), 4) if len(s) else 0.0,
                         diff=round(b, 4), t_vs_ctl=round(b / bse, 2) if bse else 0.0)
    bm, bg, by = (real.groupby(k)["net"].mean() for k in ("sym", "group", "year"))
    mon = real.groupby("month")["net"].sum().sort_index()
    cum = mon.cumsum()
    out.update(r_2019_20=round(float(real[real["year"] <= 2020]["net"].mean()), 4), r_2021_22=round(float(real[real["year"] > 2020]["net"].mean()), 4),
               mkts_pos=f"{int((bm > 0).sum())}/{len(bm)}", groups_pos=f"{int((bg > 0).sum())}/{len(bg)}", yrs_pos=f"{int((by > 0).sum())}/{len(by)}",
               usd_1k=round(float(real["net"].sum() * 1000)), dd_1k_monthly=round(float((cum - cum.cummax().clip(lower=0)).min() * 1000)),
               win_share=round(float((real["net"] > 0).mean()), 3), hold_days_median=float(real["hold_days"].median()),
               exits={str(k): int(v) for k, v in real["exit"].value_counts().items()},
               by_market={k: round(float(v), 4) for k, v in bm.items()}, by_group={k: round(float(v), 4) for k, v in bg.items()},
               by_year={str(k): round(float(v), 4) for k, v in by.items()})
    return out


def verdict(p: dict, rule: dict) -> tuple[str, list[str]]:
    mk, gp = int(p["mkts_pos"].split("/")[0]), int(p["groups_pos"].split("/")[0])
    checks = {
        f"net R above zero with a month-clustered t of at least {rule['t_min']}": p["r_net"] > 0 and p["t"] >= rule["t_min"],
        f"beats the same-side random entry of the same month at t {rule['t_ctl_min']}": p["t_vs_ctl"] >= rule["t_ctl_min"],
        "longs and shorts each better than their own control": p["long"]["diff"] > 0 and p["short"]["diff"] > 0,
        "positive in 2019-20 and in 2021-22": p["r_2019_20"] > 0 and p["r_2021_22"] > 0,
        f"positive on at least {rule['mkts_min']} markets and {rule['groups_min']} groups": mk >= rule["mkts_min"] and gp >= rule["groups_min"],
        "positive at twice the costs": p["r_2x"] > 0,
    }
    lines = [f"{'MET' if ok else 'NOT MET'}: {k}" for k, ok in checks.items()]
    if all(checks.values()):
        return "holds", lines
    if p["r_net"] <= 0 or p["t"] < rule["t_fail_below"]:
        return "does not hold", lines
    return "inconclusive (treated as not holding: no look follows)", lines


def committed(path: str) -> bool:
    out = subprocess.run(["git", "status", "--porcelain", "--", path, str(HERE / "cont.py")], capture_output=True, text=True, cwd=HERE.parents[1]).stdout
    tracked = subprocess.run(["git", "ls-files", "--", path], capture_output=True, text=True, cwd=HERE.parents[1]).stdout
    return bool(tracked.strip()) and not out.strip()


def main(argv: list[str]) -> None:
    cmd = argv[0]
    if cmd == "build":
        OUT.mkdir(parents=True, exist_ok=True)
        for sym in (argv[1:] or XD.SYMS + list(X.FUT)):
            build(sym).to_parquet(OUT / f"events_{sym}.parquet")
        return
    batch = json.loads(Path(argv[1]).read_text())
    if cmd == "power":
        ev = table(batch["markets"] + batch["index_markets"])
        for row in batch["rows"]:
            if row["role"] == "description":
                continue
            real = pair(ev, row["query"])
            _, se, nm = mstat(real["net"].to_numpy(), real["month"].values)
            _, dse, _ = mstat(real["diff"].to_numpy(), real["month"].values)
            print(f"{row['role']:9s} {row['name'][:60]:60s} trades {len(real):5d} months {nm} markets {real['sym'].nunique():2d} "
                  f"se {se:.4f} R (edge for t 2: {2 * se:.3f})  se of the difference to the control {dse:.4f} "
                  f"median cost {real['cost'].median():.3f} R  median hold {real['hold_days'].median():.0f} sessions")
        return
    if cmd != "score":
        sys.exit(__doc__)
    if not committed(argv[1]):
        sys.exit("the batch file or cont.py is not committed exactly as it stands: commit and push before scoring (pre-registration)")
    ev = table(batch["markets"] + batch["index_markets"] + batch["futures"])
    res = {"batch": Path(argv[1]).name, "rows": []}
    for row in batch["rows"]:
        r = score_row(ev, row["query"])
        res["rows"].append({"name": row["name"], "role": row["role"], "query": row["query"], **r})
        print(f"{row['role']:11s} {row['name'][:52]:52s} n {r['trades']:5d} R {r['r_net']:+.3f} t {r['t']:+.2f} ctl {r['r_ctl']:+.3f} vs ctl t {r['t_vs_ctl']:+.2f} "
              f"L {r['long']['diff']:+.3f} S {r['short']['diff']:+.3f} 19-20 {r['r_2019_20']:+.3f} 21-22 {r['r_2021_22']:+.3f} mk {r['mkts_pos']} gr {r['groups_pos']} "
              f"2x {r['r_2x']:+.3f} ${r['usd_1k']:,} dd ${r['dd_1k_monthly']:,}", flush=True)
    prim = next(r for r in res["rows"] if r["role"] == "primary")
    res["verdict"], res["checks"] = verdict(prim, batch["rule"])
    print("VERDICT:", res["verdict"])
    print("\n".join(res["checks"]))
    out = HERE / "results" / (Path(argv[1]).stem + "_result.json")
    out.write_text(json.dumps(res, indent=1))
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1:])
