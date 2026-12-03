"""Futures lane, cycle 61 (D84): POWER SCREEN for confirmatory-track candidates on ES / NQ / YM, before any builder.

    python3 runs/loop/fut_power.py            # prints the screen; writes results/c61_fut_power.csv

NO mean and NO sign of any rule's return is computed. Each line uses only: how many trades the rule would take in
2019-22, the root-mean-square size of the holding window's return on those dates (a spread, the same whichever side is
taken), our round-trip cost, and the published effect size. The three indices are treated as ONE bet a date (their daily
returns are about 0.9 correlated): the date's return is the mean of the three markets, the standard error is
rms / sqrt(dates). Power to reach t 2 at a net effect m: P(Z > 2 - m / se); 50% needs 2 se, 80% needs 2.84 se.
A second column scales the count to 15 years (2005-15 + 2019-22, same spread assumed) to show what longer free history
would buy; no such data is read here.

Windows (New York time, 1m closes): close = the 15:59 bar's close.
- cc      : close to next session's close.
- ibs_lo  : cc on dates whose internal bar strength (close - low) / (high - low) of the 09:30-15:59 session is under 0.20.
- ibs_hi  : cc on dates with it over 0.80.
- prefomc : 14:00 the day before a scheduled FOMC decision to 13:59 on the day (data/mentorship/macro_risk_dates.csv).
- fomcwk  : 5-session blocks 0, 2, 4, 6 counted from each scheduled decision day (day 0 = the day before), entry at the
            prior close, exit at the block's last close.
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

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "results" / "c61_fut_power.csv"
FIRST, LAST = "2019-01-01", "2022-12-31"
YEARS_LONG = 15 / 4


def power(m: float, se: float) -> float:
    return 0.5 * (1 - erf((2 - m / se) / sqrt(2)))


def sessions(sym: str) -> pd.DataFrame:
    """One row a date 2019-22: session high / low / close (09:30-15:59), the 13:59 close, and cost in bp."""
    df = E.load(sym)
    df = df[(df.index >= pd.Timestamp(FIRST, tz=df.index.tz)) & (df.index < pd.Timestamp("2023-01-01", tz=df.index.tz))]
    mod = df.index.hour * 60 + df.index.minute
    d = df.index.tz_localize(None).normalize()
    rth = df[(mod >= 570) & (mod <= 959)]
    g = rth.groupby(d[(mod >= 570) & (mod <= 959)])
    s = pd.DataFrame({"high": g["high"].max(), "low": g["low"].min(), "close": g["close"].last(), "n": g["close"].count()})
    s["c1359"] = df[mod == 839].groupby(d[mod == 839])["close"].last()
    s = s[s["n"] >= 380]                                             # full sessions only
    s["cost_bp"] = 2 * E.SIDE_USD / E.PT_USD[sym] / s["close"] * 1e4
    return s


def main():
    S = {m: sessions(m) for m in ("ES", "NQ", "YM")}
    days = S["ES"].index.intersection(S["NQ"].index).intersection(S["YM"].index)
    cl = pd.DataFrame({m: S[m].loc[days, "close"] for m in S})
    cost = float(np.mean([S[m].loc[days, "cost_bp"].mean() for m in S]))
    cc = (cl.shift(-1) / cl - 1).mean(axis=1) * 1e4                  # close to next close, mean of the three, bp
    ibs = pd.DataFrame({m: (S[m].loc[days, "close"] - S[m].loc[days, "low"]) / (S[m].loc[days, "high"] - S[m].loc[days, "low"]) for m in S}).mean(axis=1)
    cal = pd.read_csv(ROOT / "data" / "mentorship" / "macro_risk_dates.csv", comment="#", parse_dates=["date"])
    fomc = sorted(set(cal.loc[cal["tag"] == "fomc", "date"]) & set(days))
    pos = {d: i for i, d in enumerate(days)}
    c1359 = pd.DataFrame({m: S[m].loc[days, "c1359"] for m in S})
    pre = np.array([((c1359.loc[d] / c1359.iloc[pos[d] - 1] - 1).mean()) * 1e4 for d in fomc if pos[d] >= 1])
    wk = []
    for d in fomc:
        for b in (0, 2, 4, 6):
            a, z = pos[d] - 2 + 5 * b, pos[d] - 2 + 5 * b + 5
            nxt = [pos[x] for x in fomc if x > d]
            if a >= 0 and z < len(days) and (not nxt or z <= nxt[0] - 2 or b == 0):
                wk.append(((cl.iloc[z] / cl.iloc[a] - 1).mean()) * 1e4)
    wk = np.array(wk)
    rows = []

    def line(name, x, pub, note):
        x = np.asarray(x, float)
        x = x[~np.isnan(x)]
        n, rms = len(x), float(np.sqrt((x ** 2).mean()))
        se, se_l = rms / sqrt(n), rms / sqrt(n * YEARS_LONG)
        net = pub - cost
        rows.append(dict(candidate=name, dates=n, rms_bp=round(rms, 1), cost_bp=round(cost, 2), se_bp=round(se, 2),
                         need50_net_bp=round(2 * se, 1), need80_net_bp=round(2.84 * se, 1), published_gross_bp=pub,
                         published_net_bp=round(net, 1), power=round(power(net, se), 3), power_half_size=round(power(pub / 2 - cost, se), 3),
                         power_15y=round(power(net, se_l), 3), power_15y_half_size=round(power(pub / 2 - cost, se_l), 3), note=note))

    line("1 low close in the day's range (IBS < 0.20): long, close to next close", cc[ibs < 0.20], 35,
         "Pagonidis 2013 via secondary summary: +0.35% next day, equity ETFs 1990s-2013; same family as the retired pd_close (H1301 / H1310 traded it 09:30-15:59 only)")
    line("2 high close in the day's range (IBS > 0.80): short, close to next close", cc[ibs > 0.80], 13,
         "Pagonidis 2013 via secondary summary: -0.13% next day")
    line("3 pre-FOMC drift: 14:00 the day before to 13:59 on a scheduled decision day, long", pre, 40,
         "Lucca-Moench 2015: 49 bp 1994-2011 (my recollection), New York Fed 2018 about 40 bp; Kurov-Wolfe-Gilbert 2021: gone after 2015")
    line("4 FOMC cycle even weeks (0, 2, 4, 6): long the 5-session block", wk, 30,
         "Cieslak-Morse-Vissing-Jorgensen 2019: +0.57% week 0, +0.30% week 2, 1994-2016; 30 bp used as the typical even week")
    line("5 every day long, close to next close (the equity premium, for scale)", cc, 3,
         "about 8% a year; not a candidate (known-edges check already read it)")
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(f"{r['candidate']}\n   dates {r['dates']}, rms {r['rms_bp']} bp, cost {r['cost_bp']} bp, se {r['se_bp']} bp; 50% needs {r['need50_net_bp']} bp net, "
              f"80% needs {r['need80_net_bp']}; published {r['published_gross_bp']} bp gross = {r['published_net_bp']} net: power {r['power']:.0%} "
              f"(half the size {r['power_half_size']:.0%}); with 15 years {r['power_15y']:.0%} (half the size {r['power_15y_half_size']:.0%})")


if __name__ == "__main__":
    main()
