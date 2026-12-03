"""Futures lane, cycle 64 (D88 / D89): the POWER SCREEN on the choosing period of D88, true futures in both halves:
ES / NQ / YM 2010-09-01..2013-12-31 (bought 2026-12-03, fixed-roll build `fut_hist.py`) plus 2019-22 (the engine's file).
Every bar comes through `fut_hist.load_full`, which refuses 2014-18 and 2023 on.

    python3 runs/loop/fut_power3.py            # prints the screen; writes results/c64_fut_power3.csv and c64_fut_bar.csv

NO mean and NO sign of any rule's return is computed. Each line uses only: how many trades the rule would take, the
root-mean-square size of the holding window's return on those dates (the same whichever side is taken), the round-trip
cost, and a published effect size. One bet a date: the date's return is the mean of ES, NQ and YM.

Conventions of cycle 64 on (reviewer part 8 / 9, condition 3):
- Returns are in bp of the TRADED price: (back-adjusted exit - back-adjusted entry) / traded entry price. The difference of
  two back-adjusted prices is the true price change (a roll inside the hold is removed); the denominator is what was paid.
- Cost by date: 2 x $5 / (point value x traded close of the entry date), the mean of the three markets.
- Power to reach t 2 at a net effect m: P(Z > 2 - m / se), se = rms / sqrt(dates). 50% needs 2 se (a D72 row), 80% needs
  2.84 se (a confirmatory row). `both_pos` = the chance that the pooled t reaches 2 AND the mean is positive in each
  period alone (the rule of D88), from 200,000 normal draws with the two periods' own spreads and costs (seed 64).

Sessions: a date with at least 150 regular-session bars (09:30-15:59 New York) on all three markets that is not a NYSE
holiday (rule-derived, `nyse_holidays`; the futures trade a short session on most holidays). Daily close = the last
regular-session bar's close at or before 15:59 (half days keep their own last bar). Only bars 09:30-15:59 are read, hours
that every year of both periods has (the evening hours differ: 2010-12 run to 17:29, 2013 to 17:14, 2019-22 to 16:59).

Candidates (fut_power2's, without the closed ones: pre-FOMC drift c62, low / high close c61):
- fomcwk : 5-session blocks 0, 2, 4, 6 from each scheduled FOMC decision (day 0 = the day before), as cycle 61.
- tom    : turn of the month, the close of the second-to-last session of a month to the close of the third session of
           the next (McConnell and Xu 2008).
- prehol : the close two sessions before a NYSE holiday to the close of the session before it (Ariel 1990).
Scale lines (not candidates): every session close to close; every session 09:30 open to 15:59 close; every night
15:59 close to the next 09:30 open.
"""
from __future__ import annotations

import csv
import datetime as dt
import sys
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fut_hist as FH  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RES = Path(__file__).resolve().parent / "results"
PUB = {"fomcwk": 30, "tom": 50, "prehol": 30}
BAR_N = 1438                                   # shared count of hypotheses at cycle 64's start (ledger 1,418 + 16 + 4)


def power(m: float, se: float, need: float = 2.0) -> float:
    return 0.5 * (1 - erf((need - m / se) / sqrt(2)))


def _easter(y: int) -> dt.date:
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    month, day = (h + m - 7 * n + 114) // 31, (h + m - 7 * n + 114) % 31 + 1
    return dt.date(y, month, day)


def nyse_holidays(y: int) -> list[dt.date]:
    """NYSE full closures by rule (no special closures: none fall in 2010-13 or 2019-22 except the storm days
    2012-10-29 / 30, which are not holidays). A Saturday holiday is kept the Friday before, except New Year's Day."""
    def nth(month, wd, n):
        d = dt.date(y, month, 1)
        d += dt.timedelta((wd - d.weekday()) % 7)
        return d + dt.timedelta(7 * (n - 1))

    def last(month, wd):
        d = dt.date(y, month + 1, 1) - dt.timedelta(1)
        return d - dt.timedelta((d.weekday() - wd) % 7)

    def obs(d, sat_to_fri=True):
        if d.weekday() == 6:
            return d + dt.timedelta(1)
        if d.weekday() == 5:
            return d - dt.timedelta(1) if sat_to_fri else None
        return d

    out = [obs(dt.date(y, 1, 1), sat_to_fri=False), nth(1, 0, 3), nth(2, 0, 3), _easter(y) - dt.timedelta(2), last(5, 0),
           obs(dt.date(y, 7, 4)), nth(9, 0, 1), nth(11, 3, 4), obs(dt.date(y, 12, 25))]
    if y >= 2022:
        out.append(obs(dt.date(y, 6, 19)))
    return sorted(d for d in out if d is not None)


def daily(sym: str, period: str) -> pd.DataFrame:
    """One row a date: adjusted and traded 09:30 open and last close at or before 15:59, regular-session bar count, cost."""
    df = FH.load_full(sym, period)
    mod = np.asarray(df.index.hour * 60 + df.index.minute)
    k = (mod >= 570) & (mod <= 959)
    df = df[k]
    d = df.index.tz_localize(None).normalize()
    g = df.groupby(d)
    s = pd.DataFrame({"open": g["open"].first(), "close": g["close"].last(), "adj": g["adj"].last(), "adj_o": g["adj"].first(), "n": g["close"].count()})
    s["tclose"], s["topen"] = s["close"] - s["adj"], s["open"] - s["adj_o"]
    s["cost"] = FH.cost_bp(sym, s["tclose"])
    return s[s["n"] >= 150]


def block(period: str, fomc: list) -> dict:
    """Window returns in bp of the traded entry price (mean of the markets) and the entry dates' costs for one period.
    No mean of any return is taken here."""
    S = {m: daily(m, period) for m in FH.SYMS}
    days = None
    for m in S:
        days = S[m].index if days is None else days.intersection(S[m].index)
    a, z = FH.CHOOSE[period]
    hol = pd.DatetimeIndex([h for y in range(int(a[:4]), int(z[:4]) + 1) for h in nyse_holidays(y)])
    days = days.difference(hol)
    days = days[(days >= a) & (days < z)]
    assert FH.in_choose(days).all()
    cl = pd.DataFrame({m: S[m].loc[days, "close"] for m in S})
    op = pd.DataFrame({m: S[m].loc[days, "open"] for m in S})
    tc = pd.DataFrame({m: S[m].loc[days, "tclose"] for m in S})
    to = pd.DataFrame({m: S[m].loc[days, "topen"] for m in S})
    cost = pd.DataFrame({m: S[m].loc[days, "cost"] for m in S}).mean(axis=1).to_numpy()
    pos = {d: i for i, d in enumerate(days)}
    C, O, TC, TO = cl.to_numpy(), op.to_numpy(), tc.to_numpy(), to.to_numpy()

    def hold(i0: int, i1: int) -> float:                        # close of day i0 to close of day i1
        return float(((C[i1] - C[i0]) / TC[i0]).mean() * 1e4)

    out: dict = {"days": len(days), "first": str(days[0].date()), "last": str(days[-1].date())}
    n = len(days)
    out["cc"] = (np.array([hold(i, i + 1) for i in range(n - 1)]), cost[:-1])
    out["oc"] = (((C - O) / TO).mean(axis=1) * 1e4, cost)
    out["night"] = (((O[1:] - C[:-1]) / TC[:-1]).mean(axis=1) * 1e4, cost[:-1])
    f = sorted(set(fomc) & set(days))
    wk, wkc = [], []
    for d in f:
        for b in (0, 2, 4, 6):
            i0, i1 = pos[d] - 2 + 5 * b, pos[d] - 2 + 5 * b + 5
            nxt = [pos[x] for x in f if x > d]
            if i0 >= 0 and i1 < n and (not nxt or i1 <= nxt[0] - 2 or b == 0):
                wk.append(hold(i0, i1))
                wkc.append(cost[i0])
    out["fomcwk"] = (np.array(wk), np.array(wkc))
    ym = days.to_period("M")
    tom, tomc = [], []
    for i in range(1, n - 3):
        if ym[i] != ym[i + 1]:                                   # day i is the last session of its month
            tom.append(hold(i - 1, i + 3))
            tomc.append(cost[i - 1])
    out["tom"] = (np.array(tom), np.array(tomc))
    ph, phc = [], []
    for h in hol:
        if not ((days < h).any() and (days > h).any()):
            continue
        e = pos[days[days < h][-1]]                              # the session before the holiday
        if e >= 1:
            ph.append(hold(e - 1, e))
            phc.append(cost[e - 1])
    out["prehol"] = (np.array(ph), np.array(phc))
    out["fomc_dates"] = len(f)
    return out


def _both_pos(m_gross: float, a, ca, b, cb, need: float = 2.0, draws: int = 200_000) -> float:
    """P(pooled t >= need and the net mean positive in each period alone) at a gross effect m_gross in both periods."""
    rng = np.random.default_rng(64)
    na, nb = len(a), len(b)
    sa, sb = sqrt((a ** 2).mean() / na), sqrt((b ** 2).mean() / nb)
    xa = rng.normal(m_gross - ca.mean(), sa, draws)
    xb = rng.normal(m_gross - cb.mean(), sb, draws)
    pooled = (na * xa + nb * xb) / (na + nb)
    se = sqrt((np.concatenate([a, b]) ** 2).mean() / (na + nb))
    return float(((pooled / se >= need) & (xa > 0) & (xb > 0)).mean())


def main():
    from statistics import NormalDist
    bar = NormalDist().inv_cdf(1 - 0.025 / BAR_N)
    cal = pd.read_csv(ROOT / "data" / "mentorship" / "macro_risk_dates.csv", comment="#", parse_dates=["date"])
    f_late = [d for d in cal.loc[cal["tag"] == "fomc", "date"] if 2019 <= d.year <= 2022]
    fe = pd.read_csv(ROOT / "data" / "mentorship" / "fomc_dates_2010_2015.csv", comment="#", parse_dates=["date"])["date"]
    f_early = [d for d in fe if pd.Timestamp("2010-09-01") <= d <= pd.Timestamp("2013-12-31")]
    # the rule-derived holidays against the calendar file's holiday eves of 2019-22 (the day after each eve, skipping weekends)
    eves = sorted(d for d in cal.loc[cal["tag"] == "holiday_eve", "date"] if 2019 <= d.year <= 2022)
    rule = sorted(pd.Timestamp(h) for y in range(2019, 2024) for h in nyse_holidays(y))
    rule_eves = sorted({(h - pd.offsets.BDay(1)).normalize() for h in rule if pd.Timestamp("2019-01-02") <= h <= pd.Timestamp("2023-01-02")})
    rule_eves = [e if e not in rule else (e - pd.offsets.BDay(1)).normalize() for e in rule_eves]
    print(f"holiday rule against the calendar file, 2019-22: {len(eves)} eves on file, {len(set(eves) & set(rule_eves))} matched by the rule; "
          f"only on file {[str(d.date()) for d in sorted(set(eves) - set(rule_eves))]}, only by rule {[str(d.date()) for d in sorted(set(rule_eves) - set(eves))]}")
    early, late = block("early", f_early), block("late", f_late)
    yrs_e, yrs_l = early["days"] / 252, late["days"] / 252
    print(f"sessions: 2010-09..2013 {early['days']} ({early['first']} to {early['last']}), 2019-22 {late['days']} ({late['first']} to {late['last']}); "
          f"scheduled FOMC decisions {early['fomc_dates']} + {late['fomc_dates']}")
    print(f"cost, bp of the traded price, mean over sessions: 2010-09..2013 {early['cc'][1].mean():.2f}, 2019-22 {late['cc'][1].mean():.2f}")
    rows = []

    def line(name, key, pub, note):
        (a, ca), (b, cb) = early[key], late[key]
        x = np.concatenate([a, b])
        n = len(x)
        rms, rms_a, rms_b = sqrt((x ** 2).mean()), sqrt((a ** 2).mean()), sqrt((b ** 2).mean())
        se, se_a, se_b = rms / sqrt(n), rms_a / sqrt(len(a)), rms_b / sqrt(len(b))
        cost = float(np.concatenate([ca, cb]).mean())
        r = dict(candidate=name, dates_2010_13=len(a), dates_2019_22=len(b), rms_bp_2010_13=round(rms_a, 1), rms_bp_2019_22=round(rms_b, 1),
                 se_bp=round(se, 2), need50_net_bp=round(2 * se, 1), need80_net_bp=round(2.84 * se, 1),
                 need50_at_counted_bar_net_bp=round(bar * se, 1), cost_bp_2010_13=round(float(ca.mean()), 2), cost_bp_2019_22=round(float(cb.mean()), 2),
                 se_bp_2019_22_alone=round(se_b, 2), need50_2019_22_alone_net_bp=round(2 * se_b, 1), published_gross_bp=pub if pub else "",
                 power=round(power(pub - cost, se), 3) if pub else "", power_half_size=round(power(pub / 2 - cost, se), 3) if pub else "",
                 power_both_pos=round(_both_pos(pub, a, ca, b, cb), 3) if pub else "",
                 power_2010_13_alone=round(power(pub - ca.mean(), se_a), 3) if pub else "",
                 power_2019_22_alone=round(power(pub - cb.mean(), se_b), 3) if pub else "", note=note)
        rows.append(r)
        return r

    line("1 FOMC cycle even weeks (0, 2, 4, 6): long the 5-session block", "fomcwk", PUB["fomcwk"],
         "Cieslak-Morse-Vissing-Jorgensen 2019: +0.57% week 0, +0.30% week 2, 1994-2016; 30 bp as the typical even week. Unverified; 2010-13 is INSIDE its sample")
    line("2 turn of the month: last session and the first three, long", "tom", PUB["tom"],
         "McConnell-Xu 2008: about 0.15% a day over the four days, 1926-2005 (my recollection, unverified); reported weaker since")
    line("3 pre-holiday session, long", "prehol", PUB["prehol"],
         "Ariel 1990: about 0.5% before holidays 1963-82; later studies about 0.2-0.3% and fading (my recollection, unverified); 30 bp used")
    line("4 scale: every session, close to next close", "cc", 0, "not a candidate")
    line("5 scale: every session, 09:30 open to 15:59 close", "oc", 0, "not a candidate")
    line("6 scale: every night, 15:59 close to the next 09:30 open", "night", 0, "not a candidate")
    RES.mkdir(exist_ok=True)
    with (RES / "c64_fut_power3.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(f"{r['candidate']}\n   dates {r['dates_2010_13']} + {r['dates_2019_22']}; rms {r['rms_bp_2010_13']} / {r['rms_bp_2019_22']} bp; se {r['se_bp']} bp "
              f"(2019-22 alone {r['se_bp_2019_22_alone']}); net bp needed: 50% {r['need50_net_bp']}, 80% {r['need80_net_bp']}, 50% at the counted bar {r['need50_at_counted_bar_net_bp']} "
              f"(2019-22 alone 50% {r['need50_2019_22_alone_net_bp']}); cost {r['cost_bp_2010_13']} / {r['cost_bp_2019_22']} bp"
              + (f"; published {r['published_gross_bp']} bp gross: power {r['power']:.0%} (half the size {r['power_half_size']:.0%}; and positive in each period "
                 f"{r['power_both_pos']:.0%}); 2010-13 alone {r['power_2010_13_alone']:.0%}, 2019-22 alone {r['power_2019_22_alone']:.0%}" if r["published_gross_bp"] != "" else ""))

    # THE BAR in plain units: the yearly Sharpe ratio (net) a rule that trades every session needs, old period against new
    years_old, years_new = yrs_l, yrs_e + yrs_l
    bars = []
    for label, need in (("t 2, 50% power (a D72 row)", 2.0), ("t 2, 80% power (a confirmatory row)", 2.84), (f"the counted bar {bar:.2f}, 50% power (gate 1)", bar),
                        (f"the counted bar {bar:.2f}, 80% power", bar + 0.84)):
        bars.append(dict(line=label, sharpe_needed_2019_22_alone=round(need / sqrt(years_old), 2), sharpe_needed_2010_13_plus_2019_22=round(need / sqrt(years_new), 2)))
    with (RES / "c64_fut_bar.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(bars[0]))
        w.writeheader()
        w.writerows(bars)
    print(f"\nTHE BAR as a net yearly Sharpe ratio (t = Sharpe x sqrt(years); {years_old:.2f} years before, {years_new:.2f} now; shared count {BAR_N}, counted bar {bar:.2f}):")
    for b in bars:
        print(f"   {b['line']}: {b['sharpe_needed_2019_22_alone']} on 2019-22 alone -> {b['sharpe_needed_2010_13_plus_2019_22']} on both")
    print(f"   a rule's standard error falls to {sqrt(years_old / years_new):.2f} of what it was if its spread per trade is the same in both periods")


if __name__ == "__main__":
    main()
