"""Positive-control check of the improvement loop's scoring (thread "Check the engine can find known edges", 2026-12-03).

DIAGNOSTIC ONLY. Nothing here is a candidate, nothing is written to runs/loop/ledger.csv, and no bar from 2023 on is read
into a table. Published effects, and an edge planted in the real 1-minute bars at a known size, go through the loop's own
trade simulator (events.simulate), costs ($5 a side), statistics (gates.evaluate, day-clustered) and gates (gates.gate1 at
the ledger's current count, gates.keep_track).

    python3 runs/diag_known_edges/known_edges.py build      # table .../loop/diag_known_edges/events_{SYM}.parquet
    python3 runs/diag_known_edges/known_edges.py score      # published effects, 2019-22 and 2016-18
    python3 runs/diag_known_edges/known_edges.py plant      # planted edge at several sizes, 2019-22
    python3 runs/diag_known_edges/known_edges.py costs      # the ledger's rows before costs

Types (one trade a market-day, long unless said; ctrl = 1 is the same trade with the side by coin flip):
- overnight: buy the 16:00 bar's open, flat at the 09:29 bar's close of the next session (close-to-open drift).
- intraday:  buy the 09:30 open, flat at the 15:59 close (the published counterpart: about zero).
- c2c:       buy the 16:00 open, flat at the next session's 15:59 close (the plain equity premium).
- tom:       c2c on the last trading day of a month and the first three of the next (turn of the month).
- tom_rest:  c2c on every other day.
- ts12:      c2c, long when yesterday's close is above the close 252 sessions before, else short (12-month trend).
Trades: r_a stop 1.0% of price, no target; r_b stop 0.5%, no target. Costs as in the loop: $10 a round trip over the risk.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "loop"))
import events as E  # noqa: E402
import clock as CK  # noqa: E402
import gates as G  # noqa: E402

OUT = E.OUT.parent / "diag_known_edges"
SYMS = ("ES", "NQ", "YM")
STOP_A, STOP_B = 0.010, 0.005
CUT = "2023-01-01"


def load(sym: str) -> pd.DataFrame:
    df1 = E.load(sym)
    return df1[df1.index < pd.Timestamp(CUT, tz=df1.index.tz)]          # 2023-26 is never read into a table


def sessions(df1: pd.DataFrame):
    idx = df1.index
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    td = E.trade_date(idx)
    days, starts = np.unique(td, return_index=True)
    ends = np.r_[starts[1:], len(idx)]
    at = lambda a, b, m: (lambda w: a + int(w[0]) if len(w) else -1)(np.flatnonzero(mod[a:b] == m))   # noqa: E731
    marks = [(at(a, b, 570), at(a, b, 569), at(a, b, 959), at(a, b, 960)) for a, b in zip(starts, ends)]
    return days, marks


def row(sym, zid, ctrl, typ, d, ts, day, m, o, h, l, c, e, end, rt_cost):
    entry = o[e]
    ra, xa, na = E.simulate(h, l, c, e, end, entry, entry - d * STOP_A * entry, d, rr=1e6)
    rb, xb, nb = E.simulate(h, l, c, e, end, entry, entry - d * STOP_B * entry, d, rr=1e6)
    return (zid, ctrl, typ, "diag", d, ts, day, m, entry, entry, entry, 0.0, 0, False, STOP_A * 100, ra, xa, na,
            rt_cost / (STOP_A * entry), rb, xb, nb, rt_cost / (STOP_B * entry), 0.0, 0.0, 0.0, np.nan, np.nan, np.nan)


def frame(sym, rows):
    ev = pd.DataFrame(rows, columns=CK.COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = "diag"
    return ev


def build(sym: str, seed: int = 303) -> pd.DataFrame:
    df1 = load(sym)
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    days, marks = sessions(df1)
    rt_cost = 2 * E.SIDE_USD / E.PT_USD[sym]
    rng = np.random.default_rng(seed)
    month = days.astype("datetime64[M]")
    ok = np.array([m[0] >= 0 and m[2] >= 0 for m in marks])             # full sessions only (a 09:30 and a 15:59 bar)
    full = np.flatnonzero(ok)
    pos = {int(j): k for k, j in enumerate(full)}
    last = {int(j) for k, j in enumerate(full) if k + 1 < len(full) and month[full[k + 1]] != month[j]}
    first3 = set()
    for k, j in enumerate(full):
        if k >= 1 and month[full[k - 1]] != month[j]:
            first3.update(int(x) for x in full[k:k + 3] if month[x] == month[j])
    close = {int(j): c[marks[j][2]] for j in full}
    rows, zid = [], 0
    for j in full:
        j = int(j)
        k = pos[j]
        if k == 0:
            continue
        p = int(full[k - 1])
        e930, e929, e1559, _ = marks[j]
        p1600 = marks[p][3]
        trades = [("intraday", 1, e930, e1559, 570)]
        if p1600 >= 0 and e929 >= 0:
            trades.append(("overnight", 1, p1600, e929, 960))
        if p1600 >= 0:
            trades.append(("c2c", 1, p1600, e1559, 960))
            trades.append(("tom" if (j in last or j in first3) else "tom_rest", 1, p1600, e1559, 960))
            if k >= 253:
                c1, c252 = close[p], close[int(full[k - 253])]
                if c1 != c252:
                    trades.append(("ts12", 1 if c1 > c252 else -1, p1600, e1559, 960))
        for typ, d0, e, end, m in trades:
            zid += 1
            coin = int(rng.choice((-1, 1)))
            for ctrl, d in ((0, d0), (1, coin)):
                rows.append(row(sym, zid, ctrl, typ, d, idx[e], days[j], m, o, h, l, c, e, end, rt_cost))
    ev = frame(sym, rows)
    print(sym, len(ev), "rows;", ev[ev["ctrl"] == 0].groupby("type").size().to_dict(), flush=True)
    return ev


def table() -> pd.DataFrame:
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in SYMS], ignore_index=True)
    ev["year"] = ev["date"].dt.year
    return ev


def line(ev, query, outcome, period, n):
    r = G.evaluate(ev, query, outcome, period)
    a, b = G.PERIODS[period]
    s = ev[(ev["date"] >= a) & (ev["date"] <= b) & (ev["ctrl"] == 0)].query(query)
    gross = float((s["dir"] * 0 + s[outcome]).mean())
    day = ((s[outcome] - s[G.cost_col(outcome)]) * 1000).groupby(s["date"].values).sum()
    sharpe = float(day.mean() / day.std() * np.sqrt(252 * len(day) / max(1, s["date"].nunique()))) if len(day) > 2 else 0.0
    yrs = (pd.Timestamp(b) - pd.Timestamp(a)).days / 365.25
    sh = r["t"] / np.sqrt(yrs)                                          # Sharpe a year implied by the t-stat over the period
    g1 = G.gate1(r, n) if period == "discovery" else (None, "")
    kp = G.keep_track(r) if period == "discovery" else (None, "")
    r.update(gross=gross, sharpe=sh, gate1=g1[0], gate1_why=g1[1], keep=kp[0], keep_why=kp[1], query=query, outcome=outcome, period=period)
    return r


def show(r):
    v = "" if r["gate1"] is None else ("  PASS" if r["gate1"] else ("  KEEP" if r["keep"] else "  fail"))
    print(f"{r['period'][:5]:5s} {r['query']:22s} {r['outcome']} n {r['events']:5d} days {r['days']:4d} gross {r['gross']:+.3f} net {r['r_net']:+.3f} "
          f"t {r['t']:+.2f} sharpe {r['sharpe']:+.2f} coin {r['r_ctrl']:+.3f} vs coin t {r['t_vs_ctrl']:+.2f} mk {r['mkts_pos']} yr {r['yrs_pos']} "
          f"2x {r['r_2x']:+.3f} ${r['usd_1k']:,.0f} dd ${r['dd_1k']:,.0f}{v}" + (f"  [{r['gate1_why']}]" if r["gate1"] is False else ""))


def score():
    ev = table()
    n = G.Ledger().n + 1                                               # read only: the count a new row would be tested at
    print(f"ledger count N = {n - 1}; bar for the next row t {G.bar(n):.2f}; keep track t {G.KEEP_T}")
    out = []
    for period in ("discovery", "extra"):
        for typ in ("overnight", "intraday", "c2c", "tom", "tom_rest", "ts12"):
            for oc in ("r_a", "r_b"):
                r = line(ev, f"type == '{typ}'", oc, period, n)
                show(r)
                out.append(r)
    pd.DataFrame(out).to_json(Path(__file__).parent / "published_effects.json", orient="records", indent=1)


def planted(dfs, bp: float, share: float, seed: int) -> pd.DataFrame:
    """Real 1m bars with a drift of `bp` basis points (of price) added between the 09:30 open and the 15:59 close on a random
    `share` of days, up or down by coin flip, the same days and sides on all three markets. The rule 'trade the planted
    side at 09:30' then goes through the loop's simulator: stop 0.5% (r_b here), no target, flat 15:59."""
    rng = np.random.default_rng(seed)
    sig = {}
    parts = []
    for sym, (df1, days, marks) in dfs.items():
        idx = df1.index
        o, h, l, c = (df1[k].to_numpy(float).copy() for k in ("open", "high", "low", "close"))
        rt_cost = 2 * E.SIDE_USD / E.PT_USD[sym]
        rows, zid = [], 0
        for j, (e930, _, e1559, _) in enumerate(marks):
            if e930 < 0 or e1559 < 0 or days[j] < np.datetime64("2019-01-01"):
                continue
            key = days[j]
            if key not in sig:
                sig[key] = (rng.random() < share, int(rng.choice((-1, 1))), int(rng.choice((-1, 1))))
            on, d, coin = sig[key]
            if not on:
                continue
            nb = e1559 - e930 + 1
            f0 = 1 + d * bp / 1e4 * np.arange(nb) / nb
            f1 = 1 + d * bp / 1e4 * np.arange(1, nb + 1) / nb
            sl = slice(e930, e1559 + 1)
            o[sl] *= f0
            h[sl] *= f1
            l[sl] *= f1
            c[sl] *= f1
            zid += 1
            for ctrl, dd in ((0, d), (1, coin)):
                rows.append(row(sym, zid, ctrl, "plant", dd, idx[e930], key, 570, o, h, l, c, e930, e1559, rt_cost))
        parts.append(frame(sym, rows))
    ev = pd.concat(parts, ignore_index=True)
    ev["year"] = ev["date"].dt.year
    return ev


def plant():
    dfs = {}
    for s in SYMS:
        df1 = load(s)
        dfs[s] = (df1, *sessions(df1))
    n = G.Ledger().n + 1
    print(f"bar t {G.bar(n):.2f} at N = {n}; trade = planted side at 09:30, stop 0.5%, no target, flat 15:59; 1 R = 50 bp of price")
    out = []
    for share in (1.0, 0.5):
        for bp in (0, 4, 6, 8, 10, 12, 15, 20, 30):
            res = []
            for seed in range(100, 124):          # 24 draws of the days and sides
                ev = planted(dfs, bp, share, seed)
                r = G.evaluate(ev, "type == 'plant'", "r_b", "discovery")
                r.update(p=G.gate1(r, n)[0], k=G.keep_track(r)[0], why=G.gate1(r, n)[1])
                res.append(r)
            m = lambda k: float(np.mean([x[k] for x in res]))           # noqa: E731
            se = m("r_net") / m("t") if m("t") else float("nan")
            rec = dict(share=share, bp=bp, days=int(m("days")), r_net=m("r_net"), t=m("t"), t_vs_ctrl=m("t_vs_ctrl"),
                       gate1_pass=int(sum(x["p"] for x in res)), keep_or_pass=int(sum(x["p"] or x["k"] for x in res)), seeds=len(res))
            out.append(rec)
            print(f"share {share:.1f} planted {bp:4.0f} bp  days {rec['days']:4d}  net R {rec['r_net']:+.3f}  t {rec['t']:+.2f}  vs coin t {rec['t_vs_ctrl']:+.2f}  "
                  f"gate 1 pass {rec['gate1_pass']}/{len(res)}  keep or pass {rec['keep_or_pass']}/{len(res)}  last fail: {res[-1]['why'][:90]}", flush=True)
    pd.DataFrame(out).to_json(Path(__file__).parent / "planted_edge.json", orient="records", indent=1)


def costs():
    """Every 2019-22 ledger row before costs, from its stored numbers: cost = r_net - r_2x, standard error = r_net / t."""
    led = pd.read_csv(G.LEDGER)
    d = led[led["period"] == "discovery"].copy()
    for k in ("r_net", "r_2x", "t", "bar", "events"):
        d[k] = pd.to_numeric(d[k], errors="coerce")
    d = d[(d["events"] > 0) & (d["t"].abs() > 0.05)]
    d["cost"] = d["r_net"] - d["r_2x"]
    d["gross"] = d["r_net"] + d["cost"]
    d["se"] = (d["r_net"] / d["t"]).abs()
    d["t_gross"] = d["gross"] / d["se"]
    print(f"rows {len(d)}; cost a trade in R: median {d['cost'].median():.3f}, 90th pct {d['cost'].quantile(.9):.3f}, max {d['cost'].max():.3f}")
    print(f"net:   mean R {d['r_net'].mean():+.3f}; positive {int((d['r_net'] > 0).sum())}; t >= 2: {int((d['t'] >= 2).sum())}; t >= bar: {int((d['t'] >= d['bar']).sum())}")
    print(f"gross: mean R {d['gross'].mean():+.3f}; positive {int((d['gross'] > 0).sum())}; t >= 2: {int((d['t_gross'] >= 2).sum())}; t >= bar: {int((d['t_gross'] >= d['bar']).sum())}")
    print(f"expected by chance with no edge anywhere: t >= 2 in {0.0228 * len(d):.0f} rows")
    print("by table (rows, median cost R, mean net R, mean gross R, median se):")
    g = d.groupby(d["table"].fillna("arrays")).agg(rows=("id", "size"), cost=("cost", "median"), net=("r_net", "mean"), gross=("gross", "mean"), se=("se", "median"))
    print(g.sort_values("rows", ascending=False).head(25).round(3).to_string())
    top = d.sort_values("t_gross", ascending=False).head(8)[["id", "name", "table", "events", "r_net", "gross", "t", "t_gross", "bar", "verdict"]]
    print(top.to_string(index=False))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "build":
        OUT.mkdir(parents=True, exist_ok=True)
        for s in SYMS:
            build(s).to_parquet(OUT / f"events_{s}.parquet")
    elif cmd in ("score", "plant", "costs"):
        globals()[cmd]()
    else:
        sys.exit(__doc__)
