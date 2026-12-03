"""Entries-only scan for a FITTED lunch-raid variant (cycle 48, D68), made after lunchraid_gate.py showed the review's
12:00-13:29 range can take at most 2 of his 6 trades while the 12:00-12:59 range is raided on his side on 4 of 6.
Range = 12:00-12:59. From 13:00 to 14:59 a 1m bar trades a tick beyond one side (per side, first time), then the first
1m close back inside. r1: enter at the next open, against the raid. r2: from 13:30 (the PM session) the first bar that
trades back to the raided level after the close back inside: enter there (limit at the level), against the raid.
2023-01 to 2024-12 bars, entries only, no trade simulated, nothing after 15:00 read. Match = D-FIDELITY (k). Chance (l):
the mirrored rule and 200 random rules (same entries per market-day, minute uniform 13:00-14:59, side by coin flip,
price = that bar's open).
    python3 runs/fidelity/lunchraid_scan.py"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runs" / "loop"))
import events as E  # noqa: E402
from lunchraid_gate import HIS, TOL, TMIN, f  # noqa: E402  (prints the bound first)
rows, bars, ndays = [], {}, 0
for s in ("ES", "NQ"):
    df = E.load(s)
    df = df[(df.index >= pd.Timestamp("2023-01-01", tz=df.index.tz)) & (df.index < pd.Timestamp("2025-01-01", tz=df.index.tz))]
    adj = pd.read_parquet(E.DATA / f"{s}_1min_dbmeta.parquet")["adj"].reindex(df.index).to_numpy()
    y = df[["open", "high", "low", "close"]].sub(adj, axis=0)
    y["m"] = df.index.hour * 60 + df.index.minute
    y["day"] = df.index.strftime("%Y-%m-%d")
    y = y[(y.m >= 720) & (y.m < 900)]
    tick = E.TICK[s]
    for day, g in y.groupby("day"):
        L, P = g[g.m < 780], g[g.m >= 780].reset_index(drop=True)
        if len(L) < 50 or len(P) < 100:
            continue
        ndays += 1
        bars[(s, day)] = P
        for d, lvl in ((1, L.low.min()), (-1, L.high.max())):
            hit = np.flatnonzero((P.low <= lvl - tick) if d > 0 else (P.high >= lvl + tick))
            if not len(hit):
                continue
            back = np.flatnonzero(((P.close > lvl) if d > 0 else (P.close < lvl)).to_numpy() & (np.arange(len(P)) >= hit[0]))
            if not len(back) or back[0] + 1 >= len(P):
                continue
            b = int(back[0])
            rows.append((s, day, "r1", d, int(P.m[b + 1]), float(P.open[b + 1])))
            re = np.flatnonzero(((P.low <= lvl) if d > 0 else (P.high >= lvl)).to_numpy() & (np.arange(len(P)) > b) & (P.m >= 810).to_numpy())
            if len(re):
                rows.append((s, day, "r2", d, int(P.m[int(re[0])]), float(lvl)))
ev = pd.DataFrame(rows, columns=["sym", "day", "type", "dir", "mod", "px"])


def match(h, rr):
    i, s, d, sg, t0, t1, px = h
    near = [r for r in rr if t0 - TMIN <= r[0] <= t1 + TMIN]
    return bool([r for r in near if r[1] == sg and abs(r[2] - px) <= TOL[s]]), bool([r for r in near if r[1] == -sg])


rng = np.random.default_rng(11)
for typ in ("r1", "r2"):
    x = ev[ev.type == typ]
    freq = len(x) / ndays
    take = opp = mir = 0
    print(f"\ntype {typ}: {freq:.2f} entries a market-day")
    for h in HIS:
        d = x[(x.sym == h[1]) & (x.day == h[2])]
        rr = list(zip(d["mod"], d["dir"], d["px"]))
        a, b = match(h, rr)
        c, _ = match(h, [(m, -dd, p) for m, dd, p in rr])
        take += a; opp += b; mir += c
        print(f"  {h[0]:<7} {h[2]} {h[1]} his {'long' if h[3] > 0 else 'short'} {f(h[4])}" + (f"-{f(h[5])}" if h[5] != h[4] else "") + f" @{h[6]} | ours: "
              + ("; ".join(f"{'long' if dd > 0 else 'short'} {f(m)} @{p:.2f}" for m, dd, p in rr) or "no row") + f" | take {a}, opposite {b}")
    sims = []
    for _ in range(200):
        k = 0
        for h in HIS:
            P = bars[(h[1], h[2])]
            rr = []
            for _ in range(rng.poisson(freq)):
                j = int(rng.integers(0, len(P)))
                rr.append((int(P.m[j]), int(rng.choice((-1, 1))), float(P.open[j])))
            k += match(h, rr)[0]
        sims.append(k)
    p95 = float(np.percentile(sims, 95))
    print(f"  takes {take} of 6; opposite-side rows in his minutes {opp}; mirrored rule {mir}; random rules: mean {np.mean(sims):.2f}, 95th percentile {p95:.0f}; "
          f"gate {'PASS' if take >= 3 and take > p95 and take > mir else 'FAIL'} (needs 3 of 6 and above both chance counts)")
