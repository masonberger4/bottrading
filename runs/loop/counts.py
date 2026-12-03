"""Improvement loop: cheap counts of ICT claims, NO trades and no ledger rows (queue item 5, coordinator 2026-12-03).
Each count asks "how often does price do what ICT says", with a placebo that has the same distance to travel.
2019-22 only (the choosing years), ES / NQ / YM. Definitions were fixed in this file before any count was printed.

    python3 runs/loop/counts.py            # prints the four tables (kept in counts_note.md)

A. 2024 Mentorship N1 (docs/model_reviews/2024_mentorship.md, proposal 1): "the middle of the opening range gap trades
   in the first 30 minutes 70% of the time", for gaps of 40+ NQ handles.
   Settlement = close of the previous trading day's 16:14 bar. Open = open of the 09:30 bar. Gap = open - settlement.
   Hit = a bar from 09:30 to 09:59 trades at the gap's midpoint. Placebo = the level the same distance on the other
   side of the open (away from the settlement) in the same bars. Also: the settlement side's 3/4 level (three quarters
   of the way back) by 10:00, and the midpoint by 16:00. Buckets: NQ in handles as ICT gives them; ES and YM by the
   same share of price (NQ handles / 11,000).
B. 2026 SMC S9 (docs/model_reviews/2026_smc.md 6.7 item 6): a trending pre-market gives a ranging morning and the
   reverse. Efficiency of a window = |last close - first open| / (high - low). Trend = efficiency >= 0.5.
   Windows: London 02:00-05:00, pre-market 07:00-09:00, placebo 05:00-07:00; morning 09:30-11:30.
C. 2026 SMC S10 (item 7): the day's RTH high or low forms at the -0.5 projection of the 07:00-09:00 range.
   Hit = the 09:30-16:00 high is within X of (range high + 0.5 H), or the low within X of (range low - 0.5 H).
   X = 3 / 5 / 10 NQ handles (ES, YM: same share of price). Placebos: -0.3, -0.4, -0.6, -0.7, and -0.5 of the
   05:00-07:00 range.
D. 2026 SMC S12 (item 9): the new week opening gap (Friday's last close to Sunday's 18:00 open) draws price on Monday
   when the overnight session left it alone. Untouched = no bar from 18:01 Sunday to 06:59 Monday trades a tick
   inside the gap. Hit = a bar from 07:00 to 15:59 Monday trades at the gap's near edge (the Sunday open). Placebo =
   the level the same distance on the other side of the 07:00 price. Also the gap's midpoint and far edge, and the
   same for Tuesday (Tuesday's 18:00-06:59 untouched, Tuesday 07:00-15:59).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

SYMS = ("ES", "NQ", "YM")
A, B = "2019-01-01", "2022-12-31"
NQ_REF = 11000.0


def frame(sym: str) -> pd.DataFrame:
    d = E.load(sym)
    d["mod"] = d.index.hour * 60 + d.index.minute
    d["td"] = E.trade_date(d.index)
    return d[(d["td"] >= np.datetime64("2018-12-20")) & (d["td"] <= np.datetime64(B))]


def win(g: pd.DataFrame, a: int, b: int) -> pd.DataFrame:
    """Bars of one trading day from minute a to minute b (exclusive) of the New York clock, same calendar day as 09:30."""
    return g[(g["mod"] >= a) & (g["mod"] < b)]


def days(d: pd.DataFrame):
    for td, g in d.groupby("td", sort=True):
        yield td, g


def count_a(sym: str, d: pd.DataFrame) -> pd.DataFrame:
    rows, settle = [], None
    for td, g in days(d):
        rth = win(g, 570, 600)
        if settle is not None and len(rth) and rth["mod"].iloc[0] == 570 and str(td) >= A:
            o = rth["open"].iloc[0]
            gap = o - settle
            if gap != 0:
                s = np.sign(gap)
                def hit(x, level):                  # level on the settlement side of the open
                    return bool(((x["low"] <= level) if s > 0 else (x["high"] >= level)).any())
                def hit_away(x, level):
                    return bool(((x["high"] >= level) if s > 0 else (x["low"] <= level)).any())
                full = win(g, 570, 960)
                rows.append(dict(sym=sym, td=td, gap=abs(gap), pct=abs(gap) / o * 100, prem=s > 0, mid30=hit(rth, o - gap / 2),
                                 away30=hit_away(rth, o + gap / 2), q30=hit(rth, o - 0.75 * gap), full30=hit(rth, settle),
                                 mid_day=hit(full, o - gap / 2), away_day=hit_away(full, o + gap / 2)))
        s16 = g[(g["mod"] <= 974) & (g["mod"] >= 570)]
        if len(s16):
            settle = s16["close"].iloc[-1]
    return pd.DataFrame(rows)


def eff(x: pd.DataFrame) -> float:
    r = x["high"].max() - x["low"].min()
    return abs(x["close"].iloc[-1] - x["open"].iloc[0]) / r if len(x) > 10 and r > 0 else np.nan


def count_b(sym: str, d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for td, g in days(d):
        if str(td) < A:
            continue
        rows.append(dict(sym=sym, td=td, london=eff(win(g, 120, 300)), pre=eff(win(g, 420, 540)), placebo=eff(win(g, 300, 420)),
                         am=eff(win(g, 570, 690))))
    return pd.DataFrame(rows).dropna()


def count_c(sym: str, d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for td, g in days(d):
        r, p, rth = win(g, 420, 540), win(g, 300, 420), win(g, 570, 960)
        if str(td) < A or len(r) < 60 or len(p) < 60 or len(rth) < 200:
            continue
        hi, lo = rth["high"].max(), rth["low"].min()
        unit = rth["open"].iloc[0] / NQ_REF if sym != "NQ" else 1.0
        row = dict(sym=sym, td=td)
        for name, x, ks in (("pre", r, (0.3, 0.4, 0.5, 0.6, 0.7)), ("p0507", p, (0.5,))):
            rh, rl = x["high"].max(), x["low"].min()
            h = rh - rl
            for k in ks:
                dist = min(abs(hi - (rh + k * h)), abs(lo - (rl - k * h))) / unit
                for X in (3, 5, 10):
                    row[f"{name}_{k}_{X}"] = dist <= X
        rows.append(row)
    return pd.DataFrame(rows)


def count_d(sym: str, d: pd.DataFrame) -> pd.DataFrame:
    rows, tick = [], E.TICK[sym]
    prev_close, gap, last_td = None, None, None
    for td, g in days(d):
        dow = pd.Timestamp(td).dayofweek
        if dow == 0 and prev_close is not None and g["mod"].iloc[0] == 1080:
            gap = (prev_close, g["open"].iloc[0])                 # (Friday's last close, Sunday's open)
        elif dow == 0:
            gap = None
        if gap is not None and dow in (0, 1) and str(td) >= A and gap[0] != gap[1]:
            fri, opn = gap
            s = np.sign(opn - fri)                               # +1 gap up: the gap lies below the Sunday open
            night = g[(g["mod"] >= 1080) | (g["mod"] < 420)]
            night = night.iloc[1:] if dow == 0 else night
            day = win(g, 420, 960)
            if len(night) > 100 and len(day) > 300:
                inside = bool((((night["low"] <= opn - tick) & (night["high"] >= fri + tick)) if s > 0 else
                               ((night["high"] >= opn + tick) & (night["low"] <= fri - tick))).any())
                p7 = day["open"].iloc[0]
                def reach(level):
                    return bool(((day["low"] <= level) & (day["high"] >= level)).any() or (p7 - level) * (day["close"].iloc[-1] - level) < 0)
                beyond = (p7 - opn) * s                            # > 0: the 07:00 price is outside the gap, on the open's side
                rows.append(dict(sym=sym, td=td, day="Mon" if dow == 0 else "Tue", untouched=not inside, outside=beyond > 0,
                                 dist_pct=abs(p7 - opn) / p7 * 100, near=reach(opn), placebo=reach(2 * p7 - opn),
                                 mid=reach((opn + fri) / 2), far=reach(fri), gap_pct=abs(opn - fri) / opn * 100))
        prev_close = g["close"].iloc[-1]
    return pd.DataFrame(rows)


def pct(x) -> str:
    return f"{100 * float(np.mean(x)):.0f}%" if len(x) else "-"


def main() -> None:
    fr = {s: frame(s) for s in SYMS}
    a = pd.concat([count_a(s, fr[s]) for s in SYMS], ignore_index=True)
    a["h"] = np.where(a["sym"] == "NQ", a["gap"], a["pct"] / 100 * NQ_REF)
    a["bucket"] = pd.cut(a["h"], [0, 20, 40, 75, 120, 1e9], labels=["under 20", "20-40", "40-75", "75-120", "over 120"])
    print("A. opening range gap: midpoint traded 09:30-10:00 (gap in NQ-equivalent handles)")
    for name, x in (("NQ only", a[a["sym"] == "NQ"]), ("ES+NQ+YM", a)):
        for bk, y in x.groupby("bucket", observed=True):
            print(f"  {name:<9} {bk:<9} days {len(y):>4}  mid by 10:00 {pct(y['mid30']):>4}  placebo (same distance away) {pct(y['away30']):>4}  "
                  f"3/4 by 10:00 {pct(y['q30']):>4}  full fill by 10:00 {pct(y['full30']):>4}  mid by 16:00 {pct(y['mid_day']):>4} (placebo {pct(y['away_day'])})  "
                  f"premium {pct(y[y['prem']]['mid30'])} / discount {pct(y[~y['prem']]['mid30'])}")
    b = pd.concat([count_b(s, fr[s]) for s in SYMS], ignore_index=True)
    print("B. session regime: morning (09:30-11:30) efficiency by the earlier window's label (trend = efficiency >= 0.5)")
    for w in ("london", "pre", "placebo"):
        t, r = b[b[w] >= 0.5], b[b[w] < 0.5]
        print(f"  {w:<8} trend days {len(t):>4}: morning trends {pct(t['am'] >= 0.5)}, mean efficiency {t['am'].mean():.3f} | "
              f"range days {len(r):>4}: morning trends {pct(r['am'] >= 0.5)}, mean efficiency {r['am'].mean():.3f} | correlation {b[w].corr(b['am']):+.3f}")
    three = b[(b["london"] >= 0.5) & (b["pre"] >= 0.5)]
    print(f"  London and pre-market both trend: {len(three)} days, morning trends {pct(three['am'] >= 0.5)} (all days {pct(b['am'] >= 0.5)})")
    c = pd.concat([count_c(s, fr[s]) for s in SYMS], ignore_index=True)
    print(f"C. RTH high or low within X NQ-equivalent handles of a projection of the 07:00-09:00 range ({len(c)} market-days)")
    for col in [k for k in c.columns if k not in ("sym", "td") and k.endswith("_3")]:
        base = col[:-2]
        print(f"  {base:<12} within 3: {pct(c[base + '_3']):>4}  within 5: {pct(c[base + '_5']):>4}  within 10: {pct(c[base + '_10']):>4}   NQ only within 5: {pct(c[c['sym'] == 'NQ'][base + '_5'])}")
    dd = pd.concat([count_d(s, fr[s]) for s in SYMS], ignore_index=True)
    print("D. new week opening gap: near edge (Sunday open) traded 07:00-15:59, price outside the gap at 07:00")
    o = dd[dd["outside"]]
    for (day, unt), y in o.groupby(["day", "untouched"]):
        print(f"  {day} overnight {'untouched' if unt else 'touched  '} days {len(y):>4}  near edge {pct(y['near']):>4}  placebo (same distance other side) {pct(y['placebo']):>4}  "
              f"midpoint {pct(y['mid']):>4}  far edge {pct(y['far']):>4}  median distance {y['dist_pct'].median():.2f}%")
    print(f"  (price inside or through the gap at 07:00: {len(dd) - len(o)} of {len(dd)} market-days, not counted)")


if __name__ == "__main__":
    main()
