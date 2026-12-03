"""Draw fidelity, offline pick rules (2026-12-03): re-pick the session draw from the engine's own marked levels with
simple alternative rules and count agreement with ICT's stated side and target on the logged calls.
    python runs/fidelity/draw_rules.py MARKSDIR
This FITS on the calls themselves (the count of calls is printed); nothing is scored for profit here."""
import sys, glob, json, os
import pandas as pd
D = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
calls = pd.read_csv(f"{HERE}/draw_calls.csv")
calls = calls[calls.session.notna() & (calls.verdict != "his target already behind price at the lock")]
marks = pd.concat([pd.read_csv(f) for f in glob.glob(f"{D}/marks_*.csv")], ignore_index=True)
SES = {"pmh", "pml", "am_high", "am_low", "lunch_high", "lunch_low", "overnight_high", "overnight_low"}
base = lambda n: n.rstrip("0123456789")


def rules(scale):
    R = {"engine: nearest level, 5 pts away": lambda x: x[0] >= 5 * scale}
    for d in (10, 15, 20, 30):
        R[f"nearest level, {d} pts away"] = lambda x, d=d: x[0] >= d * scale
    R["nearest, no opening-range-gap quarter levels"] = lambda x: x[0] >= 5 * scale and not x[3].startswith("org_play")
    R["nearest, no quarter levels, no round numbers"] = lambda x: x[0] >= 5 * scale and not x[3].startswith("org_play") and x[3] != "round"
    R["nearest liquidity pool (highs / lows), no round numbers"] = lambda x: x[0] >= 5 * scale and x[2] == "pool" and x[3] != "round"
    R["nearest pool, 10 pts away"] = lambda x: x[0] >= 10 * scale and x[2] == "pool" and x[3] != "round"
    R["nearest pool, 20 pts away"] = lambda x: x[0] >= 20 * scale and x[2] == "pool" and x[3] != "round"
    R["nearest session high / low (overnight, AM, lunch)"] = lambda x: x[0] >= 5 * scale and x[3] in SES
    R["nearest session or previous-day high / low"] = lambda x: x[0] >= 5 * scale and (x[3] in SES or base(x[3]) in ("pdh", "pdl"))
    R["nearest gap level (NWOG, NDOG, opening range gap, HTF FVG)"] = lambda x: x[0] >= 5 * scale and x[2] == "array" and not x[3].startswith("org_play")
    return R


res = {}
for c in calls.itertuples():
    m = marks[(marks.day == c.date) & (marks.sym == c.sym) & (marks.session == c.session)]
    t = int(c.t_lock[:2]) * 60 + int(c.t_lock[3:])
    at = m[m.t_lock == t].iloc[-1]
    px, sign = at.px, 1 if c.dir == "up" else -1
    scale = px / 4400.0 if c.sym == "NQ" and False else (at.px / at.px)      # es_pt scaling handled below
    scale = 1.0 if c.sym == "ES" else 3.5
    mk = [(abs(v - px), v - at.adj, kd, nm) for v, kd, nm, dr in json.loads(at.marked)]
    for name, ok in rules(scale).items():
        up = sorted(x for x in mk if x[1] > px - at.adj and ok(x))
        dn = sorted(x for x in mk if x[1] < px - at.adj and ok(x))
        side = 0 if not (up or dn) else 1 if up and (not dn or up[0][0] < dn[0][0]) else -1 if dn and (not up or dn[0][0] < up[0][0]) else 0
        tg = (up if side > 0 else dn)[0][1] if side else None
        r = res.setdefault(name, dict(n=0, decided=0, side=0, same=0, near=0))
        r["n"] += 1; r["decided"] += side != 0; r["side"] += side == sign
        r["same"] += side == sign and abs(tg - c.his_target) <= 0.0005 * c.his_target
        r["near"] += side == sign and abs(tg - c.his_target) <= 0.0015 * c.his_target
o = pd.DataFrame(res).T
o["side_pct"] = (100 * o.side / o.decided).round(0)
print(len(calls), "calls with a lock and a target still ahead of price")
print(o.to_string())
o.to_csv(f"{HERE}/draw_rules.csv")
