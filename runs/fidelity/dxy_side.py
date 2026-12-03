"""PRE-REGISTERED (docs/fidelity/prereg_dxy_side_2026-12-03.md): does dollar-index SMT pick the side ICT calls?
Source: 2023 videos 031 [0:47:44], 032 [0:33:56], 035 [1:06:43] (model_reviews/dxy_with_stocks_bonds_2026-12-03.md section C).
One rule, one cut, fixed before any count on the calls. It reads 1m contract bars of the call's index and the 1m spot DXY close strictly before
the minute of his call and no outcome of any call: the only thing scored is whether the rule's side equals the side he said.

Rule (fixed): session = 18:00 to the call minute. A = the session before the last 120 minutes, B = the last 120 minutes before the call.
  up   : in B the call's index trades under its A low AND the dollar index does NOT close over its A high (the low is a false break).
  down : in B the call's index trades over its A high AND the dollar index does NOT close under its A low.
  both or neither, or no DXY data (calls after 2025): the rule says nothing.
    python3 runs/fidelity/dxy_side.py selftest   -> mechanical check on 40 fixed non-call days of 2019-21
    python3 runs/fidelity/dxy_side.py score      -> the count on the calls (runs/fidelity/dxy_side_calls.csv). RUN ONCE, by the loop runner."""
import sys, random
from math import comb
import pandas as pd
NY = "America/New_York"
WIN = 120
TRIED_BEFORE = 59            # direction rules already counted on these 105 calls (58 in parts 2 and 3, SMT in part 4)
data = {s: pd.read_parquet(f"data/mentorship/{s}_1min_dbraw.parquet")[["high", "low"]] for s in ("ES", "NQ")}
DXY = pd.read_csv("/mnt/project-files/mentorship/data/dxy/spot_dxy_1m_close_2019-2025_NYtime.csv.gz", parse_dates=["ts_ny"]).drop_duplicates("ts_ny").set_index("ts_ny").dxy_spot_close
DXY.index = DXY.index.tz_localize(NY, ambiguous="NaT", nonexistent="NaT")
DXY = DXY[DXY.index.notna()].sort_index()


def rule(cut, sym):
    sess0 = (cut - pd.Timedelta(hours=18)).normalize() + pd.Timedelta(hours=18)
    mid = cut - pd.Timedelta(minutes=WIN)
    d = data[sym]
    a, b = d[(d.index >= sess0) & (d.index < mid)], d[(d.index >= mid) & (d.index < cut)]
    xa, xb = DXY[(DXY.index >= sess0) & (DXY.index < mid)], DXY[(DXY.index >= mid) & (DXY.index < cut)]
    if min(len(a), len(b), len(xa), len(xb)) < 30:
        return 0
    up = bool(b.low.min() < a.low.min() and not xb.max() > xa.max())
    dn = bool(b.high.max() > a.high.max() and not xb.min() < xa.min())
    return 0 if up == dn else (1 if up else -1)


def need(n, alpha):
    """smallest k with P(Binomial(n, 0.5) >= k) <= alpha"""
    for k in range(n + 1):
        if sum(comb(n, j) for j in range(k, n + 1)) / 2 ** n <= alpha:
            return k
    return n + 1


if sys.argv[1:] == ["selftest"]:
    c = set(pd.read_csv("runs/fidelity/draw_calls.csv", dtype=str).date)
    rnd = random.Random(7)
    days = [d for d in pd.bdate_range("2019-01-07", "2021-12-17") if str(d.date()) not in c]
    out = [rule(pd.Timestamp(d.date(), tz=NY) + pd.Timedelta(minutes=rnd.choice((575, 600, 630, 820))), rnd.choice(("ES", "NQ"))) for d in rnd.sample(days, 40)]
    print("selftest, 40 non-call days: up", out.count(1), "down", out.count(-1), "silent", out.count(0))
elif sys.argv[1:] == ["score"]:
    c = pd.read_csv("runs/fidelity/draw_calls.csv", dtype=str).fillna("")
    c = c[c.ref.str.contains(":")]
    rows = []
    for x in c.itertuples():
        cut = pd.Timestamp(x.date, tz=NY) + pd.Timedelta(hours=int(x.ref[:2]), minutes=int(x.ref[3:5]))
        rows.append(dict(id=x.id, set=x.set, date=x.date, sym=x.sym, ref=x.ref, his=1 if x.dir == "up" else -1, smt=rule(cut, x.sym)))
    r = pd.DataFrame(rows).sort_values("date")
    r.to_csv("runs/fidelity/dxy_side_calls.csv", index=False)
    s = r[r.smt != 0]
    n, k = len(s), int((s.smt == s.his).sum())
    half = len(r) // 2
    f, l = s[s.index.isin(r.index[:half])], s[s.index.isin(r.index[half:])]
    rnd = random.Random(20261203)
    sides = list(s.smt)
    perm = sorted(sum(a == b for a, b in zip(rnd.sample(sides, n), s.his)) for _ in range(200))      # 200 same-frequency random rules
    bar = need(n, 0.05 / (TRIED_BEFORE + 1))
    print(f"calls {len(r)}; rule speaks on {n} (up {sides.count(1)}, down {sides.count(-1)}); right {k} ({100 * k / max(n, 1):.0f}%)")
    print(f"first half by date {int((f.smt == f.his).sum())}/{len(f)}; second half {int((l.smt == l.his).sum())}/{len(l)}")
    print(f"always-up on the same calls: {int((s.his == 1).sum())}/{n}; 200 same-frequency random rules: median {perm[100]}, 95th percentile {perm[189]}")
    print(f"bar with {TRIED_BEFORE + 1} rules tried (one-sided 5% / {TRIED_BEFORE + 1}): {bar} of {n}; needs n >= 20")
    ok = n >= 20 and k >= bar and k > perm[189] and (f.smt == f.his).mean() > 0.5 and (l.smt == l.his).mean() > 0.5
    print("VERDICT:", "PASS (side rule may go to a profit pre-registration)" if ok else "FAIL (not a side rule; do not re-propose with other windows)")
