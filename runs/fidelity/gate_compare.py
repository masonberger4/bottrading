"""D-FIDELITY count for ICT's video trades, coordinator wording of 2026-12-03 04:39:
a video trade is TAKEN when an engine trade is on the same side, fills within his stated minutes +/- TMIN (default 10; AM / PM / no time as
in compare.py), on the right leg, at a price inside 4 ES / 16 NQ points of his.
"Right leg" [our reading]: the engine trade's stop is not traded between its fill and his entry minutes (1m contract-price bars), so
both fills belong to one leg. Bars are read only up to his last entry minute or the engine's fill: no outcome is read.
    python3 runs/fidelity/gate_compare.py OUTDIR VARIANT [MIRROR_VARIANT]
Always printed with it: the opposite-side count (an engine trade the OTHER way meeting the same tests), the old 1-point count, and, when
MIRROR_VARIANT is given (an entry-test run with ICT_MIRROR=1), the chance rate: how often the engine, told the other side in the same
minutes, also fills inside the band; and the price placebo: his price moved by a random 5 to 30 ES points (x4 NQ) up or down, 200 draws,
95th percentile of the takes. A pass must be above both (coordinator 04:40 to 04:45: above the 95th percentile of 200 same-frequency
random or mirrored rules; half alone is not enough).
GATE_HOLD=1 (part 7, Mase 2026-12-03 "why re-enter rather than not exit early"): also prints the HOLD count. A timed video trade is HELD when an
engine trade on his side was filled BEFORE his minutes (earlier than the time test allows), is still open at his first entry minute, and its
entry is at his price or better (not more than 4 ES / 16 NQ points worse). The same count is printed for the other side in the same run and for
the mirrored run. Exit TIMES of the engine's trades are read for it; no price result, P&L or R."""
import random
import os, re, sys
import pandas as pd
OUT, V = sys.argv[1], sys.argv[2]
MV = sys.argv[3] if len(sys.argv) > 3 else None
TMIN = int(os.environ.get("GATE_TMIN", 10))
TOL = {"ES": 4.0, "NQ": 16.0}
ict = pd.read_csv(os.environ.get("ICT_TRADES", "runs/fidelity/ict_trades.csv"), sep="|", dtype=str).fillna("")
_bars = {}


def bars(sym):
    if sym not in _bars:
        _bars[sym] = pd.read_parquet(f"data/mentorship/{sym}_1min_dbraw.parquet")[["high", "low"]]
    return _bars[sym]


def mins(s):
    return int(s[:2]) * 60 + int(s[3:5])


def window(t):
    ts = re.findall(r"\d\d:\d\d", t)
    if ts:
        return mins(ts[0]), mins(ts[-1]), True
    return (*{"AM": (570, 720), "PM": (720, 960)}.get(t, (0, 1440)), False)


HOLD = bool(os.environ.get("GATE_HOLD"))      # part 7: also count "still in on his side when he enters" (see the docstring)
ADDS = bool(os.environ.get("GATE_ADDS"))      # part 6: each pyramid add of an engine trade also counts as an entry (its time and price, the trade's side and stop)
_rd = {}


def rd(v, sym, y):
    k = (v, sym, y)
    if k not in _rd:
        try:
            t = pd.read_csv(f"{OUT}/trades_{sym}_{v}_{y}.csv")
        except Exception:
            t = pd.DataFrame()
        if os.environ.get("ICT_ENTRY_ONLY"):          # fresh-trades test: refuse a trade file that carries any outcome column
            bad = [c for c in t.columns if c in ("exit_time", "exit_reason", "R", "net", "gross", "costs", "n_adds", "adds_list", "mfe", "mae")]
            assert not bad and not HOLD and not ADDS, f"ICT_ENTRY_ONLY: outcome columns {bad} (or GATE_HOLD / GATE_ADDS) are not allowed in the fresh-trades test"
        if ADDS and len(t) and "adds_list" in t.columns:
            extra = []
            for r in t[t.adds_list.notna()].itertuples():
                for a in str(r.adds_list).split(";"):
                    ts, px, _ = a.split("|")
                    extra.append(dict(date=r.date, side=r.side, entry_time=ts, entry=float(px), stop=r.stop))
            t = pd.concat([t[["date", "side", "entry_time", "entry", "stop", "exit_time"]], pd.DataFrame(extra)], ignore_index=True) if extra else t
        _rd[k] = t
    return _rd[k]


_leg = {}


def same_leg(x, r, lo, hi):
    k = (x.id, str(r.entry_time), r.stop)
    if k not in _leg:
        _leg[k] = _same_leg(x, r, lo, hi)
    return _leg[k]


def _same_leg(x, r, lo, hi):
    te = mins(str(r.entry_time)[11:16])
    a, b = min(te, lo), max(te, hi)
    d = pd.Timestamp(x.date, tz="America/New_York")
    w = bars(x.sym)
    w = w[(w.index > d + pd.Timedelta(minutes=a)) & (w.index <= d + pd.Timedelta(minutes=b))]
    if not len(w):
        return True
    return bool(w.low.min() > r.stop) if r.side == "long" else bool(w.high.max() < r.stop)


def count(v, flip, shift=None):
    """ids taken by variant v; flip=True counts engine trades on the OTHER side (the opposite-side / mirrored count)."""
    took, took1, run, held = [], [], 0, []
    for x in ict.itertuples():
        t = rd(v, x.sym, x.date[:4])
        if not len(t):
            continue
        run += 1
        t = t[t.date == x.date]
        lo, hi, timed = window(x.t_entry)
        px = float(x.entry) if x.entry else None
        if shift is not None:
            if px is None:
                continue
            px += shift[x.id] * (4.0 if x.sym == "NQ" else 1.0)
        want = x.side if not flip else ("short" if x.side == "long" else "long")
        ok = ok1 = hd = False
        for r in t.itertuples():
            tm = mins(str(r.entry_time)[11:16])
            if (HOLD and timed and shift is None and r.side == want and tm < lo - TMIN and hasattr(r, "exit_time")
                    and (str(r.exit_time)[:10] > x.date or mins(str(r.exit_time)[11:16]) >= lo)
                    and (px is None or (1 if r.side == "long" else -1) * (r.entry - px) <= TOL[x.sym])):
                hd = True                    # filled before his minutes, still open when he enters, at his price or better
            if r.side != want or not (lo - (TMIN if timed else 0) <= tm <= hi + (TMIN if timed else 0)):
                continue
            if px is not None and abs(r.entry - px) > TOL[x.sym]:
                continue
            if timed and not same_leg(x, r, lo, hi):          # the leg test applies to the opposite-side and mirrored counts too
                continue
            ok = True
            ok1 |= px is None or abs(r.entry - px) <= 1.0
        if ok:
            took.append(x.id)
        if ok1:
            took1.append(x.id)
        if hd and not ok:
            held.append(x.id)
    return took, took1, run, held


took, took1, run, held = count(V, False)
opp, _, _, opp_h = count(V, True)
print(f"{V}: takes {len(took)} of {run} (4 ES / 16 NQ points, +/-{TMIN} min, same leg); 1-point {len(took1)}; opposite side in the same run {len(opp)}")
print("  taken:", " ".join(took))
print("  missed:", " ".join(i for i in ict.id if i not in took))
rnd = random.Random(20261203)
if HOLD:
    print(f"  HOLD: held (not taken) {len(held)}  ->  taken or held {len(took) + len(held)} of {run}; other side in the same run: held {len(opp_h)}, taken or held {len(opp) + len(opp_h)}")
    print("  held:", " ".join(held))
pl = sorted(len(count(V, False, {i: rnd.choice((-1, 1)) * rnd.uniform(5, 30) for i in ict.id})[0]) for _ in range(200))
n_px = sum(1 for x in ict.itertuples() if x.entry and x.id in took)
print(f"  price placebo (200 draws, trades with a spoken price): median {pl[100]}, 95th percentile {pl[189]}; real takes with a price {n_px}  ->  {'above' if n_px > pl[189] else 'NOT above'} the 95th percentile")
if MV:
    ch, _, _, ch_h = count(MV, True)
    print(f"  chance (mirrored run {MV}: engine told the other side): {len(ch)} of {run}  ->  {'beats' if len(took) > len(ch) else 'does NOT beat'} chance, lead {len(took) - len(ch)}")
    print("  mirrored takes:", " ".join(ch))
    if HOLD:
        print(f"  HOLD chance (mirrored run): held {len(ch_h)}  ->  taken or held {len(ch) + len(ch_h)} of {run}; lead {len(took) + len(held) - len(ch) - len(ch_h)}")
        print("  mirrored held:", " ".join(ch_h))
