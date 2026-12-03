"""Fidelity count for the loop's pre-market range / news range table (runs/loop/pmr.py, cycle 46, D66) against ICT's
dated trades: Trade Executions (runs/ict_calls_2026-11-17/calls_te.csv, calls_te2.csv) and the pinned video and live
trades (runs/fidelity/ict_trades.csv). The table is rebuilt here on 2022-01 to 2024-12 ONLY to read entries: every
outcome column is dropped before anything is printed or saved (2023-26 is the loop's holdout; no return is read).
Takes = a real row (ctrl 0), same market, day and side, entry within 10 minutes of his fill (or of his fill window),
and within the price rule of his entry when he gives one (strict D-FIDELITY: 1 ES / NQ point, 10 YM; loose: 6 / 25 /
50). Contract prices = table price minus the roll adjustment.
In scope for 'pm' = his fill is 08:30-09:29 on a day with an 08:30 release (rel or claims). For 'nr' = his fill is
T+30 to 11:59 on a day with a release at T. The opposite-side check counts a real row of the other side in his minutes.
    python3 runs/fidelity/pmr_gate.py"""
import re, sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runs" / "loop"))
import pmr as P  # noqa: E402
import events as E  # noqa: E402
P.YEARS = ("2022-01-01", "2024-12-31")
STRICT, LOOSE, TMIN = {"ES": 1.0, "NQ": 1.0, "YM": 10.0}, {"ES": 6.0, "NQ": 25.0, "YM": 50.0}, 10
ev = []
for s in P.SYMS:
    x = P.build(s)
    x = x[x.ctrl == 0].drop(columns=P.OUTCOMES + ["rr_a"]).copy()
    adj = pd.read_parquet(E.DATA / f"{s}_1min_dbmeta.parquet")["adj"]
    x["px"] = x.entry - adj.reindex(x.ts).to_numpy()
    ev.append(x)
ev = pd.concat(ev, ignore_index=True)
ev["day"] = ev.ts.dt.strftime("%Y-%m-%d")
his = []
for f in ("te", "te2"):
    for c in pd.read_csv(ROOT / f"runs/ict_calls_2026-11-17/calls_{f}.csv", sep="|", dtype=str).fillna("").itertuples():
        m = re.search(r" at ([\d,]+\.?\d*)", c.trade)
        t = int(c.ref[:2]) * 60 + int(c.ref[3:5])
        his.append((c.id, c.date, c.sym, 1 if c.dir == "up" else -1, t, t, float(m.group(1).replace(",", "")) if m else None, c.trade[:70]))
for c in pd.read_csv(ROOT / "runs/fidelity/ict_trades.csv", sep="|", dtype=str).fillna("").itertuples():
    tt = re.findall(r"(\d\d):(\d\d)", c.t_entry)
    if not tt:
        continue
    ts_ = [int(a) * 60 + int(b) for a, b in tt]
    his.append((c.id, c.date, c.sym, 1 if c.side == "long" else -1, min(ts_), max(ts_), float(c.entry) if c.entry else None, c.setup[:70]))
rows = []
for i, date, sym, sg, t0, t1, px, txt in his:
    rel, claims, big, rel10 = P.day_cal(pd.Timestamp(date).date())
    scope = ("pm" if (rel or claims) and t1 >= 510 and t0 < 570 else "") + ("+nr" if ((rel or claims) and t1 >= 540 and t0 < 720) or (rel10 and t1 >= 630 and t0 < 720) else "")
    d = ev[(ev.day == date) & (ev.sym == sym)]
    near = d[(d["mod"] >= t0 - TMIN) & (d["mod"] <= t1 + TMIN)]
    same, opp = near[near.dir == sg], near[near.dir == -sg]
    def hit(tol):
        return same if px is None else same[(same.px - px).abs() <= tol[sym]]
    hs, hl = hit(STRICT), hit(LOOSE)
    best = hl.iloc[0] if len(hl) else (same.iloc[0] if len(same) else None)
    rows.append(dict(id=i, date=date, sym=sym, side=sg, fill=f"{t0 // 60:02d}:{t0 % 60:02d}" + ("" if t1 == t0 else f"-{t1 // 60:02d}:{t1 % 60:02d}"), his_px=px,
                     rel=rel, claims=claims, rel10=rel10, scope=scope, strict=bool(len(hs)), loose=bool(len(hl)), types=",".join(sorted(set(hl.type))),
                     our=("" if best is None else f"{int(best['mod']) // 60:02d}:{int(best['mod']) % 60:02d} {best.type} @{best.px:.2f}"),
                     opposite=",".join(sorted(set(opp.type))), his=txt))
o = pd.DataFrame(rows)
o.to_csv(Path(__file__).with_name("pmr_gate.csv"), index=False)
print(f"his dated trades with a fill time: {len(o)}")
for typ in ("pm", "nr"):
    s = o[o.scope.str.contains(typ)]
    st = s[s.strict & s.types.str.contains(typ)]
    lo = s[s.loose & s.types.str.contains(typ)]
    print(f"type {typ}: in scope {len(s)}; takes at the strict price rule {len(st)}; at the loose rule {len(lo)}; an opposite-side {typ} row in his minutes {int(s.opposite.str.contains(typ).sum())}")
pd.set_option("display.width", 260)
print(o[o.scope != ""][["id", "date", "sym", "side", "fill", "his_px", "rel", "claims", "rel10", "scope", "strict", "loose", "our", "opposite", "his"]].to_string(index=False))
