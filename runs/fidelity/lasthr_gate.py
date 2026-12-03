"""Fidelity count for the loop's last-hour table (runs/loop/lasthr.py, cycle 47, D67) against ICT's five dated
last-hour trades (fill 15:15-15:46): E06, E08 (= C23-04), C23-08, CTE-04, C26-19. The table is rebuilt here on 2023-01 to
2026-06 ONLY to read entries: every outcome column is dropped before anything is printed or saved (2023-26 is the
loop's holdout; no return is read). D-FIDELITY (k): a take = a real model row (ctrl 0, mac 1), same market, day and
side, entry within 10 minutes of his fill, and within 4 ES / 16 NQ points of his price; where he gives no price,
within 4 / 16 points of the range his fill minute traded (a first count without this took CTE-04 on the minute alone,
21 NQ points under any price of his fill minute). The
opposite-side rows in his minutes are shown beside it. (l) chance: 200 random rules with the same number of entries
per type on the same market-days as the rule's (minute uniform 15:15-15:45, side by coin flip, price = that bar's
open), and the mirrored rule (every side flipped).
    python3 runs/fidelity/lasthr_gate.py [newest|first] [side]"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runs" / "loop"))
import lasthr as P  # noqa: E402
import events as E  # noqa: E402
P.YEARS = ("2023-01-01", "2026-06-30")
P.PLACEBO = ()
P.ENTRIES_ONLY = True
if len(sys.argv) > 1:
    P.FVG_PICK = sys.argv[1]
P.PER_SIDE = "side" in sys.argv[2:]
TOL, TMIN = {"ES": 4.0, "NQ": 16.0}, 10
HIS = [("E06", "2023-01-26", "ES", 1, 946, 946, 4063.25, "sweep of the 15:24 low, FVG on the 15s chart"),
       ("E08=C23-04", "2023-01-31", "ES", 1, 935, 938, 4068.25, "order block entry, draw NWOG CE 4080.50"),
       ("C23-08", "2023-02-10", "ES", 1, 932, 932, None, "hypothetical long off the 1m gap toward the day's high"),
       ("CTE-04", "2024-01-17", "NQ", 1, 942, 942, None, "long at the wick midpoint into the 15:50 run"),
       ("C26-19", "2026-05-26", "ES", 1, 915, 915, None, "long into the relative equal highs")]
ev, opens, band = [], {}, {}
for s in ("ES", "NQ"):
    x = P.build(s)
    x = x[x.ctrl == 0].drop(columns=P.OUTCOMES).copy()
    adj = pd.read_parquet(E.DATA / f"{s}_1min_dbmeta.parquet")["adj"]
    x["px"] = x.entry - adj.reindex(x.ts).to_numpy()
    ev.append(x)
    df = E.load(s)
    for i, date, sym, *_ in HIS:
        if sym == s:
            d = df[df.index.strftime("%Y-%m-%d") == date]
            a, mm = adj.reindex(d.index).to_numpy(), d.index.hour * 60 + d.index.minute
            opens[i] = pd.Series((d.open - a).to_numpy(), index=mm)
            t0, t1 = next((r[4], r[5]) for r in HIS if r[0] == i)
            k = (mm >= t0) & (mm <= t1)
            band[i] = (float((d.low - a)[k].min()), float((d.high - a)[k].max()))      # the range of his fill minute(s)
ev = pd.concat(ev, ignore_index=True)
ev["day"] = ev.ts.dt.strftime("%Y-%m-%d")
days = ev.groupby("sym").day.nunique().to_dict()
print("entries a market-day, 2023-01 to 2026-06:", {t: round(len(g) / sum(days.values()), 3) for t, g in ev.groupby("type")})


def match(i, date, sym, sg, t0, t1, px, rows):
    """rows: iterable of (mod, dir, px). Returns (same-side takes, opposite-side rows in his minutes)."""
    near = [(m, d, p) for m, d, p in rows if t0 - TMIN <= m <= t1 + TMIN]
    lo, hi = (px, px) if px is not None else band[i]
    same = [r for r in near if r[1] == sg and lo - TOL[sym] <= r[2] <= hi + TOL[sym]]
    return same, [r for r in near if r[1] == -sg]


rng = np.random.default_rng(11)
for typs in (("b",), ("bm",), ("moc",), ("b", "moc"), ("bm", "moc")):
    x = ev[ev.type.isin(typs)]
    freq = len(x) / sum(days.values())
    n_take, n_opp, n_mir, lines = 0, 0, 0, []
    for hrow in HIS:
        i, date, sym = hrow[:3]
        d = x[(x.day == date) & (x.sym == sym)]
        rows = list(zip(d["mod"], d["dir"], d["px"]))
        same, opp = match(*hrow[:7], rows)
        mir, _ = match(*hrow[:7], [(m, -dd, p) for m, dd, p in rows])
        n_take += bool(same); n_opp += bool(opp); n_mir += bool(mir)
        ours = "; ".join(f"{t} {'long' if dd > 0 else 'short'} {m // 60}:{m % 60:02d} @{p:.2f} ({z or '-'}, sweep {sm // 60}:{sm % 60:02d})" if sm >= 0 else
                         f"{t} {'long' if dd > 0 else 'short'} {m // 60}:{m % 60:02d} @{p:.2f}"
                         for t, dd, m, p, z, sm in zip(d["type"], d["dir"], d["mod"], d["px"], d["zone"], d["sweep_mod"])) or "no row"
        lines.append(f"  {i:<11} {date} {sym} his {'long' if hrow[3] > 0 else 'short'} {hrow[4] // 60}:{hrow[4] % 60:02d}" + (f"-{hrow[5] // 60}:{hrow[5] % 60:02d}" if hrow[5] != hrow[4] else "")
                     + f" @{hrow[6] if hrow[6] else 'no price, fill bar %.2f-%.2f' % band[i]} ({hrow[7]}) | ours: {ours} | take {bool(same)}, opposite {bool(opp)}")
    sims = []
    for _ in range(200):
        k = 0
        for hrow in HIS:
            n = rng.binomial(1, min(freq, 1.0)) if freq <= 1 else rng.poisson(freq)
            rows = []
            for _ in range(n):
                m = int(rng.integers(915, 946))
                if m in opens[hrow[0]].index:
                    rows.append((m, int(rng.choice((-1, 1))), float(opens[hrow[0]][m])))
            k += bool(match(*hrow[:7], rows)[0])
        sims.append(k)
    p95 = float(np.percentile(sims, 95))
    print(f"\ntypes {'+'.join(typs)} (fvg pick {P.FVG_PICK}, per side {P.PER_SIDE}): takes {n_take} of 5; opposite-side rows in his minutes {n_opp}; mirrored rule {n_mir}; "
          f"random rules (200, {freq:.2f} entries a market-day): mean {np.mean(sims):.2f}, 95th percentile {p95:.0f}; "
          f"gate {'PASS' if n_take >= 3 and n_take > p95 and n_take > n_mir else 'FAIL'} (needs 3 of 5 and above both chance counts)")
    print("\n".join(lines))
