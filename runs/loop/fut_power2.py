"""Futures lane, cycle 62 (D86): the POWER SCREEN again on the longer choosing period (coordinator's ruling D85:
2010-15 on the free HistData index CFDs plus 2019-22 on the futures; 2016-18 and 2023-26 sealed).

    python3 runs/loop/fut_power2.py            # prints the screen; writes results/c62_fut_power2.csv

NO mean and NO sign of any rule's return is computed. Each line uses only: how many trades the rule would take, the
root-mean-square size of the holding window's return on those dates (the same whichever side is taken), the round-trip
cost, and the published effect size. One bet a date: the date's return is the mean of the markets on file (SPXUSD and
NSXUSD for 2010-15; ES, NQ and YM for 2019-22). Cost: the futures model for 2019-22 (about 0.46 bp), twice that for
2010-15 (three times in the last column). Power to reach t 2 at a net effect m: P(Z > 2 - m / se).

Daily close = the last regular-session bar at or before 15:59 New York on a day with at least 150 regular-session
bars on every market (so half days count, with their own last bar). Windows:
- cc      : close to next close.
- prefomc : as cycle 61: the 13:59 close the day before a scheduled FOMC decision to the 13:59 close on the day (last
            bar 13:45-13:59). Decision dates: macro_risk_dates.csv from
            2016, fomc_dates_2010_2015.csv before. Statement times before 2013 were 14:15 or 12:30: a 2010-15 rule would
            have to end before 12:30 on press-conference days; the screen's window size is the same either way.
- fomcwk  : 5-session blocks 0, 2, 4, 6 from each scheduled decision (day 0 = the day before), as cycle 61.
- tom     : turn of the month, the close of the second-to-last session of a month to the close of the third session
            of the next (the last day and the first three; McConnell and Xu 2008).
- prehol  : the close two sessions before an exchange holiday to the close of the session before it (Ariel 1990).
            2010-15: holidays = weekdays with no regular-session bars, except the storm closure 2012-10-29 / 30.
            2019-22: the calendar's holiday_eve rows (the futures trade a short session on the holiday itself, which is
            dropped from the session list).
Closed rules are not listed (low / high close in the day's range: cycle 61).
"""
from __future__ import annotations

import csv
import sys
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import fut_data_long as FL  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "results" / "c62_fut_power2.csv"
STORM = {pd.Timestamp("2012-10-29"), pd.Timestamp("2012-10-30")}


def power(m: float, se: float) -> float:
    return 0.5 * (1 - erf((2 - m / se) / sqrt(2)))


def daily(df: pd.DataFrame) -> pd.DataFrame:
    mod = df.index.hour * 60 + df.index.minute
    d = df.index.tz_localize(None).normalize()
    k = (mod >= 570) & (mod <= 959)
    g = df[k].groupby(d[k])
    s = pd.DataFrame({"close": g["close"].last(), "n": g["close"].count()})
    k2 = (mod >= 825) & (mod <= 839)
    s["c1359"] = df[k2].groupby(d[k2])["close"].last()
    return s[s["n"] >= 150]


def block(frames: dict[str, pd.DataFrame], first: str, last: str, fomc: list, cost_bp: float, eves: list | None = None) -> dict:
    """Window returns in bp (mean of the markets) for one block of years. No mean of any of them is taken here."""
    S = {m: daily(f) for m, f in frames.items()}
    days = None
    for m in S:
        days = S[m].index if days is None else days.intersection(S[m].index)
    days = days[(days >= first) & (days <= last)]
    if eves is not None:                                            # futures trade a short session ON a holiday: not a session here
        days = days.difference(pd.DatetimeIndex([e + pd.offsets.BDay(1) for e in eves]))
    cl = pd.DataFrame({m: S[m].loc[days, "close"] for m in S})
    c14 = pd.DataFrame({m: S[m].loc[days, "c1359"] for m in S})
    pos = {d: i for i, d in enumerate(days)}
    cc = ((cl.shift(-1) / cl - 1).mean(axis=1) * 1e4).dropna().to_numpy()
    f = sorted(set(fomc) & set(days))
    pre = np.array([((c14.loc[d] / c14.iloc[pos[d] - 1] - 1).mean()) * 1e4 for d in f if pos[d] >= 1])
    wk = []
    for d in f:
        for b in (0, 2, 4, 6):
            a, z = pos[d] - 2 + 5 * b, pos[d] - 2 + 5 * b + 5
            nxt = [pos[x] for x in f if x > d]
            if a >= 0 and z < len(days) and (not nxt or z <= nxt[0] - 2 or b == 0):
                wk.append(((cl.iloc[z] / cl.iloc[a] - 1).mean()) * 1e4)
    ym = days.to_period("M")
    tom = []
    for i in range(1, len(days) - 3):
        if ym[i] != ym[i + 1] and i - 1 >= 0:                       # day i is the last session of its month
            tom.append(((cl.iloc[i + 3] / cl.iloc[i - 1] - 1).mean()) * 1e4)
    if eves is None:                                                # CFD years: the session before a weekday with no bars
        allw = pd.bdate_range(days[0], days[-1])
        eves = sorted({days[days < h][-1] for h in allw if h not in pos and h not in STORM and (days < h).any()})
    ph = [((cl.iloc[pos[e]] / cl.iloc[pos[e] - 1] - 1).mean()) * 1e4 for e in eves if e in pos and pos[e] >= 1]
    return dict(cc=cc, prefomc=pre, fomcwk=np.array(wk), tom=np.array(tom), prehol=np.array(ph), cost=cost_bp, days=len(days))


def main():
    cal = pd.read_csv(ROOT / "data" / "mentorship" / "macro_risk_dates.csv", comment="#", parse_dates=["date"])
    f_late = list(cal.loc[cal["tag"] == "fomc", "date"])
    f_early = list(pd.read_csv(ROOT / "data" / "mentorship" / "fomc_dates_2010_2015.csv", comment="#", parse_dates=["date"])["date"])
    fut = {}
    for m in ("ES", "NQ", "YM"):
        df = E.load(m)
        fut[m] = df[(df.index >= pd.Timestamp("2019-01-01", tz=df.index.tz)) & (df.index < pd.Timestamp("2023-01-01", tz=df.index.tz))]
    cost_late = float(np.mean([(2 * E.SIDE_USD / E.PT_USD[m] / daily(fut[m])["close"] * 1e4).mean() for m in fut]))
    late = block(fut, "2019-01-01", "2022-12-31", f_late, cost_late, eves=list(cal.loc[cal["tag"] == "holiday_eve", "date"]))
    early = block({s: FL.load(s) for s in ("SPXUSD", "NSXUSD")}, "2010-01-01", "2015-12-31", f_early, 2 * cost_late)
    print(f"days: 2010-15 {early['days']}, 2019-22 {late['days']}; cost 2019-22 {cost_late:.2f} bp, 2010-15 {2 * cost_late:.2f} bp (3x {3 * cost_late:.2f})")
    rows = []

    def line(name, key, pub, note):
        a, b = early[key], late[key]
        a, b = a[~np.isnan(a)], b[~np.isnan(b)]
        x = np.concatenate([a, b])
        n, rms = len(x), float(np.sqrt((x ** 2).mean()))
        se = rms / sqrt(n)
        cost = (len(a) * early["cost"] + len(b) * late["cost"]) / n
        cost3 = (len(a) * early["cost"] * 1.5 + len(b) * late["cost"]) / n
        se_b = float(np.sqrt((b ** 2).mean())) / sqrt(len(b))
        rows.append(dict(candidate=name, dates_2010_15=len(a), dates_2019_22=len(b), rms_bp=round(rms, 1), se_bp=round(se, 2),
                         need50_net_bp=round(2 * se, 1), need80_net_bp=round(2.84 * se, 1), published_gross_bp=pub, cost_bp=round(cost, 2),
                         power=round(power(pub - cost, se), 3), power_half_size=round(power(pub / 2 - cost, se), 3),
                         power_3x_early_cost=round(power(pub - cost3, se), 3),
                         power_2019_22_alone=round(power(pub - late["cost"], se_b), 3), note=note))

    line("1 pre-FOMC drift: 13:59 the day before to 13:59 on a scheduled decision day, long", "prefomc", 40,
         "Lucca-Moench 2015: 49 bp 1994-2011 (my recollection); Kurov-Wolfe-Gilbert 2021: gone after 2015. Sizes unverified")
    line("2 FOMC cycle even weeks (0, 2, 4, 6): long the 5-session block", "fomcwk", 30,
         "Cieslak-Morse-Vissing-Jorgensen 2019: +0.57% week 0, +0.30% week 2, 1994-2016; 30 bp as the typical even week. Unverified")
    line("3 turn of the month: last session and the first three, long", "tom", 50,
         "McConnell-Xu 2008: about 0.15% a day over the four days, 1926-2005 (my recollection, unverified); reported weaker since")
    line("4 pre-holiday session, long", "prehol", 30,
         "Ariel 1990: about 0.5% before holidays 1963-82; later studies about 0.2-0.3% and fading (my recollection, unverified); 30 bp used")
    line("5 every day long, close to next close (the equity premium, for scale)", "cc", 3, "not a candidate")
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(f"{r['candidate']}\n   dates {r['dates_2010_15']} + {r['dates_2019_22']}, rms {r['rms_bp']} bp, se {r['se_bp']} bp; 50% needs {r['need50_net_bp']} bp net, "
              f"80% needs {r['need80_net_bp']}; published {r['published_gross_bp']} bp gross, cost {r['cost_bp']}: power {r['power']:.0%} "
              f"(half the size {r['power_half_size']:.0%}; early cost 3x {r['power_3x_early_cost']:.0%}); 2019-22 alone {r['power_2019_22_alone']:.0%}")


if __name__ == "__main__":
    main()
