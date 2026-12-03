"""Fidelity count for entries at the opening-gap levels (loop cycle 49, D69): the loop's own NWOG / NDOG arrays
(events.level_zones: gap between a session's 17:00 close and the next 18:00 open; a new-week gap lives 5 weeks here,
a new-day gap 5 sessions) traded the way the stage 1 table trades a level: the first touch of a gap in a session, side
by where price comes from (from below: short at the gap's low; from above: long at its high). Counted against ICT's
dated trades he describes as entered at one of these gaps: E10, E11, E15, E17, N12, N13 (N14 has no time, not
checkable). 2023-01 to 2024-12, entries only: no trade is simulated and no outcome is read. Match = D-FIDELITY (k):
same side, within 10 minutes, within 4 ES / 16 NQ points. Chance (l): the mirrored rule and 200 random rules with
the same entries a session (bar uniform over the session, side by coin flip, price = that bar's open).
    python3 runs/fidelity/gaplevel_gate.py [win]     # win = FITTED variant: first touch in each of six session windows"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runs" / "loop"))
import events as E  # noqa: E402
TOL, TMIN = {"ES": 4.0, "NQ": 16.0}, 10
# id, market, session date (the day the 18:00-17:00 session ends), side, first and last minute of his fill, price
HIS = [("E10", "ES", "2023-02-09", -1, 570, 720, 4147.75, "AM short at NWOG high 4146 (no minute given: 09:30-12:00 used)"),
       ("E11", "ES", "2023-02-15", -1, 470, 509, 4133.0, "pre-market: NDOG tag, return to prev NWOG low"),
       ("E15", "ES", "2023-05-04", -1, 600, 600, 4083.70, "return to old NWOG"),
       ("E17", "ES", "2023-05-04", -1, 835, 840, 4085.25, "PM rally to NDOG / NWOG top"),
       ("N12", "NQ", "2024-08-09", 1, 1140, 1140, 18559.75, "Asia 19:00 on 08-08: bullish OB into NDOG"),
       ("N13", "NQ", "2024-08-19", 1, 600, 600, 19580.50, "sweep under equal lows into NDOG, 10:00 FVG")]
PER_WINDOW = 'win' in sys.argv[1:]     # FITTED variant: the first touch in each session window instead of each session
WINS = ((1080, 1440), (0, 420), (420, 570), (570, 720), (720, 810), (810, 960))
f = lambda m: f"{m // 60}:{m % 60:02d}"  # noqa: E731
rows, sess_bars, nsess = [], {}, 0
for s in ("ES", "NQ"):
    df = E.load(s)
    df = df[(df.index >= pd.Timestamp("2022-11-01", tz=df.index.tz)) & (df.index < pd.Timestamp("2025-01-01", tz=df.index.tz))]
    adj = pd.read_parquet(E.DATA / f"{s}_1min_dbmeta.parquet")["adj"].reindex(df.index).to_numpy()
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    mod = (df.index.hour * 60 + df.index.minute).to_numpy()
    sd = E.trade_date(df.index)                                  # the session's date
    sd = pd.DatetimeIndex(sd).strftime("%Y-%m-%d").to_numpy()
    starts = np.flatnonzero(np.r_[True, sd[1:] != sd[:-1]])
    ends = np.r_[starts[1:], len(sd)]
    wk = pd.DatetimeIndex(sd[starts]).to_period("W-FRI")
    gaps = []                                                    # (kind, top, bottom, session index it opens)
    tick = E.TICK[s]
    for j in range(1, len(starts)):
        a, b = starts[j], ends[j]
        top, bot = max(c[a - 1], o[a]), min(c[a - 1], o[a])
        if top > bot:
            gaps.append(("nwog" if wk[j] != wk[j - 1] else "ndog", top, bot, j))
        if sd[a] < "2023-01-01":
            continue
        nsess += 1
        if any(hh[1] == s and hh[2] == sd[a] for hh in HIS):
            sess_bars[(s, sd[a])] = (mod[a:b].copy(), o[a:b] - adj[a:b])
        live = [g for g in gaps if (g[0] == "ndog" and j - g[3] < 5) or (g[0] == "nwog" and (wk[j] - wk[g[3]]).n < 5)]
        for kind, top, bot, j0 in live:
            pc = np.r_[c[a - 1], c[a:b - 1]]                      # the close before each bar
            for w0, w1 in (WINS if PER_WINDOW else ((0, 1440),)):
                inw = ((mod[a + 1:b] - 1080) % 1440 >= (w0 - 1080) % 1440) & ((mod[a + 1:b] - 1080) % 1440 < (w1 - 1 - 1080) % 1440 + 1) if PER_WINDOW else True
                up = np.flatnonzero((pc[1:] < bot) & (h[a + 1:b] >= bot) & inw)
                dn = np.flatnonzero((pc[1:] > top) & (l[a + 1:b] <= top) & inw)
                k_up, k_dn = (int(up[0]) if len(up) else 10 ** 9), (int(dn[0]) if len(dn) else 10 ** 9)
                if min(k_up, k_dn) == 10 ** 9 or k_up == k_dn:
                    continue
                d, k = (-1, k_up) if k_up < k_dn else (1, k_dn)
                e = a + 1 + k
                rows.append((s, sd[a], kind, j - j0, d, int(mod[e]), (bot if d < 0 else top) - adj[e], top - adj[e], bot - adj[e]))
ev = pd.DataFrame(rows, columns=["sym", "day", "kind", "age", "dir", "mod", "px", "top", "bot"])
freq = len(ev) / nsess
print(f"per window {PER_WINDOW}; sessions 2023-24 (ES + NQ): {nsess}; entries a session {freq:.2f}; by kind {ev.groupby('kind').size().to_dict()}")


def match(hh, rr):
    i, s, d, sg, t0, t1, px = hh[:7]
    near = [r for r in rr if t0 - TMIN <= r[0] <= t1 + TMIN]
    return bool([r for r in near if r[1] == sg and abs(r[2] - px) <= TOL[s]]), bool([r for r in near if r[1] == -sg])


take = opp = mir = 0
for hh in HIS:
    d = ev[(ev.sym == hh[1]) & (ev.day == hh[2])]
    rr = list(zip(d["mod"], d["dir"], d["px"]))
    a, b = match(hh, rr)
    cc, _ = match(hh, [(m, -dd, p) for m, dd, p in rr])
    take += a; opp += b; mir += cc
    ours = "; ".join(f"{k} age {g} {'long' if dd > 0 else 'short'} {f(m)} @{p:.2f}" for k, g, dd, m, p in zip(d["kind"], d["age"], d["dir"], d["mod"], d["px"])) or "no row"
    print(f"  {hh[0]:<4} {hh[2]} {hh[1]} his {'long' if hh[3] > 0 else 'short'} {f(hh[4])}" + (f"-{f(hh[5])}" if hh[5] != hh[4] else "") + f" @{hh[6]} ({hh[7]}) | ours: {ours} | take {a}, opposite {b}")
rng = np.random.default_rng(11)
sims = []
for _ in range(200):
    k = 0
    for hh in HIS:
        m_, o_ = sess_bars[(hh[1], hh[2])]
        jj = rng.integers(0, len(m_), rng.poisson(freq))
        k += match(hh, [(int(m_[j]), int(rng.choice((-1, 1))), float(o_[j])) for j in jj])[0]
    sims.append(k)
p95 = float(np.percentile(sims, 95))
print(f"takes {take} of 6; opposite-side rows in his minutes {opp}; mirrored rule {mir}; random rules: mean {np.mean(sims):.2f}, 95th percentile {p95:.0f}; "
      f"gate {'PASS' if take >= 3 and take > p95 and take > mir else 'FAIL'} (needs 3 of 6 and above both chance counts)")
