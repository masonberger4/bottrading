"""Fidelity check: does the loop's New York OTE rule (runs/loop/ote_ny.py, table ote_ny) take the trades ICT shows in
his OTE Pattern Recognition Series (20 videos, May-June 2020)?

    python3 runs/fidelity/ote_examples.py            # writes docs/fidelity/ote_examples_2026-12-03.md

ICT's side: entry and stop are the prices he SAYS (notes mentorship/notes_ote_prs/, words only, no chart frames exist
for this playlist). His leg (origin and end candle) is not said; it is pinned here by runs/fidelity/recon.py: the 5m
low-to-high run on that day whose 62% level is his entry, whose origin fits his stop and whose fill is in 08:30-11:00.
`pin` = 'firm' when one leg fits within a pip, 'loose' when two or three origins fit (the end is firm), 'none' when
the words do not settle it. Markets without data here (EURAUD V9, peso futures V12, bonds V18) are left out.
ES prices are ICT's (June 2020 contract); the back-adjusted file is 808.75 higher on both days.
Nothing here is scored for profit and no row goes to the loop ledger: it is a check of rules against 17 charts.
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runs" / "loop"))
import ote_ny as O  # noqa: E402
import xmkt as X  # noqa: E402

ES_OFF = 808.75
TOL = {"ES": 1.5, "WTIUSD": 0.06, "USDJPY": 0.02}          # entry tolerance; other FX 2 pips
# vol, sym, date, side, ICT entry, ICT stop, leg origin (time, or None), leg end (time), pin, note
EX = [
 (1, "AUDUSD", "2020-05-07", 1, 0.6450, 0.6430, "02:45", "03:15", "firm", "leg made in London, through the previous day's high"),
 (2, "USDJPY", "2020-05-08", 1, 106.315, 106.215, None, None, "none", "leg 'from the previous day's range' (before midnight)"),
 (3, "ES", "2020-05-11", 1, 2900.0, None, "09:30", "09:45", "loose", "origin 2895.5 fits his -1 = 2922 and -2 = 2936; he filled at the 70.5 level"),
 (4, "GBPUSD", "2020-05-12", -1, None, None, None, None, "none", "two shorts, no prices said"),
 (5, "ES", "2020-05-13", -1, 2865.0, None, "08:00", "09:35", "loose", "entry at an order block (about 75% back), not the 62% level"),
 (6, "WTIUSD", "2020-05-13", 1, 25.91, 25.59, None, None, "none", "crude futures against a spot series: prices do not line up"),
 (7, "GBPUSD", "2020-05-15", -1, 1.21928, None, "06:15", "08:00", "firm", "no entry said; leg fixed by his 40 and 75 pip partials"),
 (8, "GBPUSD", "2020-05-18", 1, None, 1.2168, None, None, "none", "his own late entry; only his stop (1.2168) is said"),
 (10, "AUDUSD", "2020-05-20", 1, 0.65776, 0.65676, "08:45", "09:05", "firm", ""),
 (11, "USDCAD", "2020-05-21", 1, 1.39032, 1.38882, "09:40", "10:05", "firm", ""),
 (13, "USDCAD", "2020-05-26", -1, 1.38337, None, "08:30", "09:25", "firm", "he passes over the higher 08:00 wick"),
 (14, "GBPUSD", "2020-05-27", -1, 1.22681, 1.22881, "09:20", "09:50", "firm", ""),
 (15, "AUDUSD", "2020-05-28", 1, 0.6619, 0.6609, None, None, "none", "first entry, on the 08:30 candle"),
 (15.2, "AUDUSD", "2020-05-28", 1, 0.6639, None, "08:55", "09:30", "firm", "second entry"),
 (16, "WTIUSD", "2020-05-29", 1, 32.75, 32.49, "07:00", "08:30", "firm", ""),
 (17, "GBPUSD", "2020-06-01", 1, 1.2388, 1.2373, "07:30", "08:20", "firm", ""),
 (19, "USDJPY", "2020-06-03", 1, 108.70, 108.60, "09:45", "10:10", "loose", "fill on the 10:25 candle as he says"),
 (20, "EURUSD", "2020-06-04", 1, 1.1225, 1.1195, "07:40", "07:55", "firm", "the note's 1.1250 does not fit his own 8-pip drawdown, 30-pip stop and +47 to the old high; 1.1225 does"),
]


def day_slices(df1, sym, date, t0=0):
    """The pieces ote_ny.build makes for one day. t0 = first minute of day used for the 5m scan (ote_ny: 0)."""
    idx = df1.index
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    td = X.sessions(idx, 18 if sym in X.FUT else 17)
    D = np.datetime64(date)
    cur = np.flatnonzero(td == D)
    a = int(cur[0])
    prev_d = td[a - 1]
    pm = (td == prev_d) & (idx.dayofweek.to_numpy() != 6)
    pdh, pdl = df1["high"].to_numpy()[pm].max(), df1["low"].to_numpy()[pm].min()
    day = np.flatnonzero((cal == D) & (mod < O.T_SCAN) & (mod >= t0))
    return a, int(day[0]), int(day[-1]) + 1, pdh, pdl, mod


def our_fills(df1, sym, date, t0=0, scan=None, cap=O.CAP):
    """ote_ny's f618 fills in the 08:30-11:00 window for one day: (time, dir, entry, origin, end, form, p time, q time)."""
    scan = scan or O.scan_day
    a, s0, s1, pdh, pdl, mod = day_slices(df1, sym, date, t0)
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    m = mod[s0:s1]
    k5 = m // 5
    cut = np.flatnonzero(np.diff(k5)) + 1
    first = np.r_[0, cut]
    o5, c5 = o[s0:s1][first], c[s0:s1][np.r_[cut - 1, s1 - s0 - 1]]
    h5, l5 = np.maximum.reduceat(h[s0:s1], first), np.minimum.reduceat(l[s0:s1], first)
    comp = np.r_[cut, s1 - s0]
    t5 = df1.index[s0:s1][first]
    tick = O.TICK[sym]
    fills = []
    for d in (1, -1):
        if d > 0:
            got = scan(h[s0:s1], l[s0:s1], o[s0:s1], m, o5, h5, l5, c5, comp, pdh, h[a:s0].max() if s0 > a else -np.inf, tick)
        else:
            got = scan(-l[s0:s1], -h[s0:s1], -o[s0:s1], m, -o5, -l5, -h5, -c5, comp, -pdl, (-l[a:s0]).max() if s0 > a else -np.inf, tick)
        fills += [(g[0], d, *g[1:]) for g in got]
    fills.sort(key=lambda g: g[0])
    out, used = [], 0
    for e, d, typ, tf, form, fill, org, ext, p, q, known in fills:
        if typ != "f618" or tf != "ny":
            continue
        if used >= cap:
            break
        used += 1
        out.append(dict(t=df1.index[s0 + e].strftime("%H:%M"), dir=d, entry=d * fill, origin=d * org, end=d * ext, form=form,
                        tp=t5[p].strftime("%H:%M"), tq=t5[q].strftime("%H:%M")))
    return out


def scan_live(hu, lu, ou, mod, o5, h5, l5, c5, comp, ph, pre_hi, tick, lookback=24, need_form=True, stair=False, disp=0):
    """Switch tested here (NOT ote_ny's rule). Two changes to ote_ny.scan_day, nothing else:
    1. a leg's END is a 5m high that is the highest of the last `lookback` candles (2 hours) when it is made, not
       the highest of the whole day;
    2. a leg stays LIVE (its 62% limit keeps resting) until it fills or a 1m bar trades above its end, so a London
       leg can still fill at 08:30 after a later, smaller leg has formed.
    Origin = the latest 3-candle swing low before the end, as in ote_ny."""
    out, n5, n1 = [], len(h5), len(hu)
    swings, live, seen = [], {}, set()
    for k in range(n5):
        if k >= 2 and l5[k - 1] < l5[k - 2] and l5[k - 1] < l5[k]:
            swings.append(k - 1)
        a, b = int(comp[k]), (int(comp[k + 1]) if k + 1 < n5 else n1)
        if a >= b:
            continue
        lo = max(0, k - lookback + 1)
        q = lo + int(np.argmax(h5[lo:k + 1]))
        ps = [next((s for s in reversed(swings) if s < q), -1)]
        if stair:                                   # part 2 switch: every successively lower swing low of the last `lookback` candles is an origin
            ps, low = [], np.inf
            for s in reversed(swings):
                if s < q and s >= k - lookback + 1 and l5[s] < low:
                    ps.append(s); low = l5[s]
            lo_k = lo + int(np.argmin(l5[lo:q + 1]))    # and the window's lowest candle, when it is not a 3-candle swing
            if lo_k < q and lo_k not in ps:
                ps.append(lo_k)
        if disp:                                    # part 2 switch, from ICT's words (Vol. 13 "the direct displacement from this high", Vol. 14 "one clear
            d0 = max(0, q - disp + 1)               # candle"): the largest-bodied 5m candle in the leg's direction among the last `disp` candles up to the
            dc = d0 + int(np.argmax((c5 - o5)[d0:q + 1]))   # end; the origin is the lowest low of that candle and the two before it
            a0 = max(0, dc - 2)
            ps = [a0 + int(np.argmin(l5[a0:dc + 1]))] if dc <= q and c5[dc] > o5[dc] else []
        for p in ps:
            if p >= 0 and p < q and (p, q) not in seen and l5[p:q + 1].min() >= l5[p] and h5[q] - l5[p] >= O.MIN_LEG * abs(h5[q]):
                seen.add((p, q))
                if ou[a] > h5[q] - 0.618 * (h5[q] - l5[p]):
                    live[(p, q)] = a
        for e in range(a, b):
            for (p, q), known in list(live.items()):
                org, ext = l5[p], h5[q]
                if hu[e] > ext:
                    del live[(p, q)]
                    continue
                lvl = ext - 0.618 * (ext - org)
                if lu[e] <= lvl - tick:
                    del live[(p, q)]
                    fill = min(lvl, ou[e])
                    form = "A" if ext > ph else ("B" if max(pre_hi, ext) <= ph and ph - ext <= O.FORM_B_MAX * (ext - org) else "")
                    if O.T_NY[0] <= mod[e] < O.T_NY[1] and fill - (org - tick) > 0 and (form or not need_form):
                        out.append((e, "f618", "ny", form or "-", fill, org, ext, p, q, known))
    return out


def scan_live_any(*a):
    return scan_live(*a, need_form=False)


def scan_stair(*a):
    return scan_live(*a, need_form=False, stair=True)


def scan_disp(*a):
    """Part 2 leg rule (the one sent to the loop): end = the highest 5m high of the last 45 minutes (9 candles) when made;
    origin = the lowest low of the largest-bodied up candle of the 60 minutes (12 candles) up to the end and the two
    candles before it; limits stay live; no form A / B test. 9 and 12 were picked from a 4 x 5 grid on ICT's 13 pinned legs."""
    return scan_live(*a, lookback=9, need_form=False, disp=12)


def scan_disp_form(*a):
    return scan_live(*a, lookback=9, need_form=True, disp=12)


def diagnose(df1, sym, date, side, tp, tq):
    """Why ote_ny does or does not see ICT's leg."""
    a, s0, s1, pdh, pdl, mod = day_slices(df1, sym, date)
    x = df1.iloc[s0:s1]
    x5 = x.resample("5min").agg({"high": "max", "low": "min"}).dropna()
    H = (x5["high"] if side > 0 else -x5["low"]).to_numpy()
    L = (x5["low"] if side > 0 else -x5["high"]).to_numpy()
    T = [t.strftime("%H:%M") for t in x5.index]
    p, q = T.index(tp), T.index(tq)
    day_ext = H[q] >= H[:q + 1].max()
    sw = [k for k in range(1, q) if L[k] < L[k - 1] and L[k] < L[k + 1]]
    latest = sw[-1] if sw else -1
    back = next((q - j for j in range(q - 1, -1, -1) if H[j] > H[q]), q)      # candles for which the end is the highest high
    ph = pdh if side > 0 else -pdl
    pre = (df1["high"].to_numpy()[a:s0].max() if side > 0 else (-df1["low"].to_numpy()[a:s0]).max()) if s0 > a else -np.inf
    h = H[q] - L[p]
    form = "A" if H[q] > ph else ("B" if max(pre, H[q]) <= ph and ph - H[q] <= 2 * h else "none")
    return dict(day_ext=bool(day_ext), origin_latest=bool(latest == p), end_back_min=int(back * 5), form=form,
                origin=side * L[p], end=side * H[q], l618=side * (H[q] - 0.618 * h))


def main():
    rows, data = [], {}
    for vol, sym, date, side, e_ict, s_ict, tp, tq, pin, note in EX:
        if sym not in data:
            data[sym] = X.load(sym)
            data[sym] = data[sym][(data[sym].index >= pd.Timestamp("2020-04-20", tz=data[sym].index.tz)) & (data[sym].index < pd.Timestamp("2020-06-10", tz=data[sym].index.tz))]
        df1 = data[sym]
        off = ES_OFF if sym == "ES" else 0.0
        tol = TOL.get(sym, 0.0002)
        dg = diagnose(df1, sym, date, side, tp, tq) if tp else {}
        e_ref = e_ict if e_ict is not None else (dg["l618"] - off if dg else None)
        res = {}
        for name, kw in (("ours", {}), ("alt", dict(scan=scan_live)), ("alt2", dict(scan=scan_live_any)), ("alt3", dict(scan=scan_live_any, cap=99)), ("alt4", dict(scan=scan_stair, cap=99)), ("alt5", dict(scan=scan_disp, cap=99))):
            f = our_fills(df1, sym, date, **kw)
            same = [g for g in f if g["dir"] == side]
            same.sort(key=lambda g: abs(g["entry"] - off - e_ref) if e_ref is not None else 0)
            hit = [g for g in same if e_ref is not None and abs(g["entry"] - off - e_ref) <= tol]
            near = [g for g in same if e_ref is not None and abs(g["entry"] - off - e_ref) <= 3 * tol]
            verdict = "MATCH" if hit else ("near" if near else ("same side, other leg" if same else ("opposite side only" if f else "no trade")))
            if e_ref is None:
                verdict = "not checkable"
            res[name] = (verdict, f, (hit or near or same or [None])[0])
        rows.append(dict(vol=vol, sym=sym, date=date, side=side, e_ict=e_ict, s_ict=s_ict, pin=pin, note=note, dg=dg, off=off, **res))
    write(rows)


def fmt(x, sym):
    if x is None:
        return "-"
    return f"{x:.2f}" if sym in ("ES", "WTIUSD") else (f"{x:.3f}" if sym == "USDJPY" else f"{x:.5f}")


def write(rows):
    out = ROOT / "docs" / "fidelity" / "ote_examples_2026-12-03.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    L = ["# Fidelity check: the loop's New York OTE rule against ICT's own OTE examples", "",
         "Generated by `python3 runs/fidelity/ote_examples.py` (2026-12-03). ICT's prices are his spoken ones; his legs are pinned from those prices on our 1-minute candles (see the script's docstring). No chart frames exist for this playlist.", "",
         "## Table 1. Trade by trade (ote_ny as scored in loop cycles 35-36)", "",
         "| Vol | Market, day | Side | ICT entry | ICT stop | Our verdict | Our fill (time, entry, stop) | Our other fills that day |", "|---|---|---|---|---|---|---|---|"]
    tally = {}
    for r in rows:
        v, f, best = r["ours"]
        tally[v] = tally.get(v, 0) + 1
        sym, off = r["sym"], r["off"]
        tick = O.TICK[sym]
        b = "-" if best is None else f"{best['t']}, {fmt(best['entry'] - off, sym)}, {fmt(best['origin'] - off - best['dir'] * tick, sym)}"
        others = "; ".join(f"{g['t']} {'long' if g['dir'] > 0 else 'short'} {fmt(g['entry'] - off, sym)}" for g in f if g is not best) or "-"
        L.append(f"| {r['vol']} | {sym} {r['date'][5:]} | {'long' if r['side'] > 0 else 'short'} | {fmt(r['e_ict'], sym)} | {fmt(r['s_ict'], sym)} | {v} | {b} | {others} |")
    L += ["", "Verdicts: " + ", ".join(f"{k} {n}" for k, n in sorted(tally.items(), key=lambda kv: -kv[1])) + f" (of {len(rows)} trades on markets we hold).", "",
          "## Table 2. Why: ICT's leg against the rule's two leg tests", "",
          "| Vol | Pin | ICT leg (origin to end) | End is the day's extreme since 00:00? | End is the extreme of the last ... | Origin is the latest 3-candle swing? | Form (ours) | Note |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        d = r["dg"]
        if not d:
            L.append(f"| {r['vol']} | {r['pin']} | not pinned | | | | | {r['note']} |")
            continue
        L.append(f"| {r['vol']} | {r['pin']} | {fmt(d['origin'] - r['off'], r['sym'])} to {fmt(d['end'] - r['off'], r['sym'])} | {'yes' if d['day_ext'] else 'NO'} | {d['end_back_min']} min | {'yes' if d['origin_latest'] else 'NO'} | {d['form']} | {r['note']} |")
    names = (("ours", "ote_ny as scored"), ("alt", "switch (2-hour end, legs stay live)"), ("alt2", "switch, previous-day level not required"), ("alt3", "the same with no cap of 2 a day"), ("alt4", "the same, every lower swing low of the last 2 hours is an origin (part 2)"), ("alt5", "displacement origin, 45-minute end, no form, no cap (part 2, sent to the loop)"))
    L += ["", "## Table 3. One switch tried on the same examples (nothing scored for profit, not tuned further)", "",
          "Switch: (1) a leg's end is the highest 5m high of the last 2 hours when it is made, not of the whole day; (2) a leg's limit stays live until it fills or its end is exceeded. Origin, entry, window and cap as ote_ny.", "",
          "| Rule | " + " | ".join(("MATCH", "near", "same side, other leg", "opposite side only", "no trade")) + " | fills on the example days |", "|---|---|---|---|---|---|---|"]
    for key, label in names:
        t = {}
        for r in rows:
            t[r[key][0]] = t.get(r[key][0], 0) + 1
        nf = sum(len(f) for f in {(r["sym"], r["date"]): r[key][1] for r in rows}.values())
        L.append(f"| {label} | " + " | ".join(str(t.get(k, 0)) for k in ("MATCH", "near", "same side, other leg", "opposite side only", "no trade")) + f" | {nf} |")
    L += ["", "| Vol | " + " | ".join(l for _, l in names) + " |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['vol']} | " + " | ".join(r[k][0] for k, _ in names) + " |")
    ans = out.with_name("ote_examples_answer.md")
    text = "\n".join(L) + "\n"
    if ans.exists():
        i = text.index("## Table 1")
        text = text[:i] + ans.read_text() + "\n" + text[i:]
    out.write_text(text)
    print("\n".join(L))


if __name__ == "__main__":
    main()
