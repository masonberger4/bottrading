"""Fidelity count, light form, for the 2025 price-and-time layer (loop cycle 51, D71; reviewer part 6).
ICT's 2025 lectures give NO dated example with a stated time and price in our material (runs/fidelity/ict_trades.csv
has none from the 2025 series), so the count on the rule's own examples is 0 of 0: FIDELITY THIN. Printed beside it,
as a description only, the same two flags on his dated ES / NQ trades of 2023-24 that have a minute and a price (they
predate the 2025 rule): is his fill minute inside an hourly :50-:10 window (placebo :20-:40), and is a 25 / 50 / 75%
line of the 20-day range, of a draw-side wick of the last 5 daily candles or of the opening range gap within 4 ES /
16 NQ points of his price (placebo: lines at 12.5 / 37.5 / 62.5%; chance: 200 sets of three random fractions).
Entries only: nothing is simulated and no outcome is read.     python3 runs/fidelity/grade_gate.py"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runs" / "loop"))
import events as E  # noqa: E402
import grade as G  # noqa: E402
TOL = {"ES": 4.0, "NQ": 16.0}
t = pd.read_csv(Path(__file__).parent / "ict_trades.csv", sep="|")
t = t[t["sym"].isin(TOL) & t["t_entry"].fillna("").str.match(r"^\d\d:\d\d") & t["entry"].notna() & (t["date"] < "2025-01-01") & (t["date"] >= "2023-01-01")].copy()
t["mod"] = t["t_entry"].str[:5].map(lambda s: int(s[:2]) * 60 + int(s[3:5]))
t["dir"] = np.where(t["side"] == "long", 1, -1)
rng = np.random.default_rng(71)
sets = {"quadrant": G.Q, "shifted": G.Q_PLC, **{f"r{i}": tuple(rng.uniform(0.05, 0.95, 3)) for i in range(200)}}
hits = {k: [] for k in sets}
for s in TOL:
    df = E.load(s)
    df = df[(df.index >= pd.Timestamp("2022-10-01", tz=df.index.tz)) & (df.index < pd.Timestamp("2025-01-01", tz=df.index.tz))]
    adj = pd.read_parquet(E.DATA / f"{s}_1min_dbmeta.parquet")["adj"].reindex(df.index)
    sub = t[t["sym"] == s]
    for name, q in sets.items():
        days, lines = G.day_lines(df, q)
        for r in sub.itertuples():
            ts = pd.Timestamp(f"{r.date} {r.mod // 60:02d}:{r.mod % 60:02d}", tz=df.index.tz)
            sd = E.trade_date(pd.DatetimeIndex([ts]))[0]
            di = int(np.searchsorted(days, sd))
            a = float(adj.asof(ts))
            L = lines[(r.dir, "rth" if r.mod > 570 and r.mod < 1080 else "pre")][di] - a      # lines put back to the traded contract
            hits[name].append((r.id, bool(np.nanmin(np.abs(L - r.entry)) <= TOL[s])))
mm = t["mod"] % 60
in_mac, in_plc = ((mm >= 50) | (mm <= 10)).to_numpy(), ((mm >= 20) & (mm <= 40)).to_numpy()
order = [h[0] for h in hits["quadrant"]]
tm = dict(zip(t["id"], in_mac))
tp = dict(zip(t["id"], in_plc))
g = {k: np.array([x[1] for x in v]) for k, v in hits.items()}
mac = np.array([tm[i] for i in order]); plc = np.array([tp[i] for i in order])
n = len(order)
rand_g = np.array([g[f"r{i}"].sum() for i in range(200)])
rand_both = np.array([(g[f"r{i}"] & mac).sum() for i in range(200)])
print(f"2025 examples with a date, time and price: 0 -> FIDELITY THIN (nothing to count)")
print(f"description on his {n} dated ES / NQ trades of 2023-24 with a minute and a price:")
print(f"  minute in a :50-:10 macro: {mac.sum()} of {n}   in the :20-:40 placebo: {plc.sum()} of {n}   (share of the hour: 21 of 60 each)")
print(f"  a quadrant line within tolerance: {g['quadrant'].sum()} of {n}   shifted lines: {g['shifted'].sum()}   random lines median {np.median(rand_g):.0f}, p95 {np.percentile(rand_g, 95):.0f}")
print(f"  BOTH (the layer's primary cell): {(g['quadrant'] & mac).sum()} of {n}   shifted lines and macro: {(g['shifted'] & mac).sum()}   quadrant and placebo minutes: {(g['quadrant'] & plc).sum()}   random lines and macro p95 {np.percentile(rand_both, 95):.0f}")
print("  both:", [i for i, a, b in zip(order, g['quadrant'], mac) if a and b])
