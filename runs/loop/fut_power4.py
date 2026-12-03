"""Futures lane, cycle 66 (D91): the POWER LINES of three ICT session-hold rules that are not in the ledger, on the choosing
period of D88 (ES / NQ / YM 2010-09-01..2013-12-31 plus 2019-22). Every bar comes through `fut_hist.load_full`, which
refuses 2014-18 and 2023 on.

    python3 runs/loop/fut_power4.py            # prints the lines; writes results/c66_fut_power4.csv and .txt

NO mean and NO sign of any rule's return is computed (as `fut_power3.py`). Each line uses only: how many dates the rule
would trade, the root-mean-square size of the holding window's return on those dates (the same whichever side is taken),
the round-trip cost, and a size that is known AT THE ENTRY (how far the entry price is from the level ICT names as the
target). One bet a date: the date's return is the mean of ES, NQ and YM. Conventions of D89: bp of the TRADED price
(difference of two back-adjusted prices over the traded entry price), cost 2 x $5 / (point value x traded close) by date,
bars 18:00-16:14 New York only, NYSE holidays dropped, a session = at least 150 regular bars on all three markets.

The three rules (the side is fixed at the entry from bars before it; nothing after the entry is read except the exit):

T  TGIF (2023 Mentorship M12, video 066 whole, 074, 075, 084, 089; 2024 L05 / L06 / L10 / L36; 2026 034, 098).
   Friday. Week's range = highest high and lowest low from Sunday 18:00 to Friday 13:29. At 13:30 ("we can assume that is
   the case when we get to about 1:30 or so on the Friday", 066 ~15:07) the 13:29 close lies in the top (bottom) fifth of
   that range, mean position of the three markets: short (long) all three at the 13:30 open, flat at the 15:59 close.
   ICT's size: the week "settles somewhere around the 20 to 30% of the weekly range" off the extreme; 25% is used, so the
   claimed move = entry to the 25% line. Fridays that end early (no regular bar from 15:50) are out; the week needs at
   least three sessions Monday to Thursday.
N  Monday run to the new week opening gap (2026 SMC S12, video 032 ~19:00-20:41, 027; 2024 N3, L16 / L34).
   Monday. Gap = Friday's last close at or before 16:14 to Sunday's 18:00 open (ICT's Friday 17:00 is outside the hours
   both periods have). From 20:00 Sunday to 09:29 Monday no bar trades at or inside the gap, on at least two of the three
   markets on the same side and none on the other: toward the gap at the 09:30 open (short when price is above it), flat
   15:59. ICT gives no rate; the size at the entry is the distance to the gap's near edge.
W  Wednesday takes the Monday-Tuesday extreme and fails: trade Thursday (Charter Model 8, ch24 ~19:52, ~21:42: "Wednesday
   takes Monday's equal highs = probable high of the week, trade Thursday").
   Wednesday's session trades above the high made from Sunday 18:00 to the end of Tuesday's session, does not trade
   under that range's low and closes 15:59 back under that high (mirror for the low), on at least two of the three markets
   on the same side and none on the other: short (long) all three at Thursday's 09:30 open, flat 15:59. ICT gives no size.
"""
from __future__ import annotations

import csv
import datetime as dt
import sys
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fut_hist as FH  # noqa: E402
import fut_power3 as P3  # noqa: E402

RES = Path(__file__).resolve().parent / "results"
FIFTH, TARGET = 0.20, 0.25


def day_table(sym: str, period: str) -> pd.DataFrame:
    """One row a CME session date of one market, from bars 18:00-16:14 only. Back-adjusted levels, traded entry prices."""
    df = FH.load_full(sym, period)
    mod = np.asarray(df.index.hour * 60 + df.index.minute)
    keep = (mod >= 1080) | (mod <= 974)
    df, mod = df[keep], mod[keep]
    sd = pd.DatetimeIndex(FH.session_date(df.index))
    b = pd.DataFrame({"o": df["open"].to_numpy(), "h": df["high"].to_numpy(), "l": df["low"].to_numpy(), "c": df["close"].to_numpy(),
                      "adj": df["adj"].to_numpy(), "mod": mod, "sd": sd})
    reg = (b["mod"] >= 570) & (b["mod"] <= 959)
    out = pd.DataFrame(index=pd.DatetimeIndex(sorted(set(sd))))

    def agg(mask, cols):
        g = b[mask].groupby("sd")
        for name, (col, how) in cols.items():
            out[name] = getattr(g[col], how)()

    agg(slice(None), {"hi_full": ("h", "max"), "lo_full": ("l", "min"), "o_first": ("o", "first"), "mod_first": ("mod", "first")})
    agg(b["mod"] <= 974, {"c_last": ("c", "last")})                                    # the last close at or before 16:14
    upto = lambda m: (b["mod"] >= 1080) | (b["mod"] <= m)                              # noqa: E731  session start to minute m
    agg(upto(809), {"hi_1329": ("h", "max"), "lo_1329": ("l", "min"), "c_1329": ("c", "last")})
    agg(upto(959), {"hi_1559": ("h", "max"), "lo_1559": ("l", "min"), "c_1559": ("c", "last")})
    agg((b["mod"] >= 1200) | (b["mod"] <= 569), {"hi_on": ("h", "max"), "lo_on": ("l", "min")})     # 20:00 to 09:29
    agg(reg, {"o_0930": ("o", "first"), "adj_0930": ("adj", "first"), "mod_reg_last": ("mod", "last")})
    agg(reg & (b["mod"] >= 810), {"o_1330": ("o", "first"), "adj_1330": ("adj", "first"), "mod_1330": ("mod", "first")})
    return out


def block(period: str) -> dict:
    """Unsigned hold returns (bp of the traded entry price, mean of the markets), costs and entry-time sizes of T, N, W."""
    S = {m: P3.daily(m, period) for m in FH.SYMS}
    days = None
    for m in S:
        days = S[m].index if days is None else days.intersection(S[m].index)
    a, z = FH.CHOOSE[period]
    hol = pd.DatetimeIndex([h for y in range(int(a[:4]), int(z[:4]) + 1) for h in P3.nyse_holidays(y)])
    days = days.difference(hol)
    days = days[(days >= a) & (days < z)]
    assert FH.in_choose(days).all()
    dayset = set(days)
    cost = pd.DataFrame({m: S[m].loc[days, "cost"] for m in S}).mean(axis=1)
    D = {m: day_table(m, period) for m in FH.SYMS}
    one = pd.Timedelta(days=1)

    def hold(d, o_col, adj_col):                                 # entry open of day d to its 15:59 close, bp of the traded entry
        return float(np.mean([(D[m].at[d, "c_1559"] - D[m].at[d, o_col]) / (D[m].at[d, o_col] - D[m].at[d, adj_col]) for m in D]) * 1e4)

    def side_vote(sides):                                        # +1 / -1 when at least two markets agree and none opposes
        s = [x for x in sides if x]
        return s[0] if len(s) >= 2 and len(set(s)) == 1 else 0

    T, N, W = [], [], []
    for d in days:
        wd, mon = d.weekday(), d - pd.Timedelta(days=d.weekday())
        if wd == 4:                                              # T: Friday
            prior = [mon + k * one for k in range(4) if mon + k * one in dayset]
            if len(prior) < 3 or any(D[m].at[d, "mod_reg_last"] < 950 or D[m].at[d, "mod_1330"] > 815 for m in D):
                continue
            pos, claim = [], []
            for m in D:
                wk = D[m].loc[(D[m].index >= mon) & (D[m].index < d)]
                hi = max(wk["hi_full"].max(), D[m].at[d, "hi_1329"])
                lo = min(wk["lo_full"].min(), D[m].at[d, "lo_1329"])
                pos.append((D[m].at[d, "c_1329"] - lo) / (hi - lo))
                claim.append((hi, lo))
            p = float(np.mean(pos))
            if FIFTH < p < 1 - FIFTH:
                continue
            sz = []
            for m, (hi, lo) in zip(D, claim):                    # the entry's distance to ICT's 25% line, toward the trade
                e = D[m].at[d, "o_1330"]
                line = hi - TARGET * (hi - lo) if p >= 1 - FIFTH else lo + TARGET * (hi - lo)
                sz.append((e - line if p >= 1 - FIFTH else line - e) / (e - D[m].at[d, "adj_1330"]) * 1e4)
            T.append((d, hold(d, "o_1330", "adj_1330"), cost[d], float(np.mean(sz))))
        if wd == 0:                                              # N: Monday
            fri = d - 3 * one
            if fri not in dayset or any(not 1080 <= D[m].at[d, "mod_first"] <= 1085 for m in D):
                continue
            sides, dist = [], []
            for m in D:
                c, o = D[m].at[fri, "c_last"], D[m].at[d, "o_first"]
                top, bot = max(c, o), min(c, o)
                s = -1 if D[m].at[d, "lo_on"] > top else (1 if D[m].at[d, "hi_on"] < bot else 0)   # above the gap: short toward it
                sides.append(s)
                e = D[m].at[d, "o_0930"]
                dist.append(((e - top) if s == -1 else (bot - e) if s == 1 else np.nan) / (e - D[m].at[d, "adj_0930"]) * 1e4)
            if side_vote(sides):
                N.append((d, hold(d, "o_0930", "adj_0930"), cost[d], float(np.nanmean(dist))))
        if wd == 3:                                              # W: Thursday, after Wednesday's failed run
            mo, tu, we = mon, mon + one, mon + 2 * one
            if not {mo, tu, we} <= dayset:
                continue
            sides = []
            for m in D:
                hi_a, lo_a = max(D[m].at[mo, "hi_full"], D[m].at[tu, "hi_full"]), min(D[m].at[mo, "lo_full"], D[m].at[tu, "lo_full"])
                h, l, c = D[m].at[we, "hi_1559"], D[m].at[we, "lo_1559"], D[m].at[we, "c_1559"]
                sides.append(-1 if (h > hi_a and l >= lo_a and c < hi_a) else (1 if (l < lo_a and h <= hi_a and c > lo_a) else 0))
            if side_vote(sides):
                W.append((d, hold(d, "o_0930", "adj_0930"), cost[d], np.nan))

    def pack(rows):
        return dict(dates=[r[0] for r in rows], x=np.array([r[1] for r in rows]), cost=np.array([r[2] for r in rows]),
                    size=np.array([r[3] for r in rows]))

    return {"days": len(days), "T": pack(T), "N": pack(N), "W": pack(W)}


def main():
    early, late = block("early"), block("late")
    rows, out = [], []

    def line(key, name, note):
        a, b = early[key], late[key]
        xa, xb, ca, cb = a["x"], b["x"], a["cost"], b["cost"]
        x = np.concatenate([xa, xb])
        n = len(x)
        rms, rms_a, rms_b = sqrt((x ** 2).mean()), sqrt((xa ** 2).mean()), sqrt((xb ** 2).mean())
        se = rms / sqrt(n)
        cost = float(np.concatenate([ca, cb]).mean())
        size = np.concatenate([a["size"], b["size"]])
        claim = float(np.nanmean(size)) if np.isfinite(size).any() else None
        yrs = pd.Series([d.year for d in a["dates"] + b["dates"]]).value_counts().sort_index()
        r = dict(rule=name, dates_2010_13=len(xa), dates_2019_22=len(xb), rms_bp_2010_13=round(rms_a, 1), rms_bp_2019_22=round(rms_b, 1),
                 se_bp=round(se, 2), need50_net_bp=round(2 * se, 1), need80_net_bp=round(2.84 * se, 1),
                 cost_bp_2010_13=round(float(ca.mean()), 2), cost_bp_2019_22=round(float(cb.mean()), 2),
                 need50_gross_bp=round(2 * se + cost, 1), need50_as_share_of_rms=round((2 * se + cost) / rms, 3),
                 size_at_entry_bp=round(claim, 1) if claim is not None else "",
                 size_at_entry_bp_2010_13=round(float(np.nanmean(a["size"])), 1) if claim is not None else "",
                 size_at_entry_bp_2019_22=round(float(np.nanmean(b["size"])), 1) if claim is not None else "")
        for label, frac in (("full", 1.0), ("half", 0.5), ("quarter", 0.25), ("tenth", 0.10)):
            g = claim * frac if claim is not None else None
            r[f"power_{label}_size"] = round(P3.power(g - cost, se), 3) if g is not None else ""
            r[f"both_pos_{label}_size"] = round(P3._both_pos(g, xa, ca, xb, cb), 3) if g is not None else ""
        g10 = 0.10 * rms                                        # a like-for-like yardstick: a gross effect of a tenth of the hold's own rms
        r["power_at_tenth_of_rms"] = round(P3.power(g10 - cost, se), 3)
        r["both_pos_at_tenth_of_rms"] = round(P3._both_pos(g10, xa, ca, xb, cb), 3)
        r["dates_by_year"] = " ".join(f"{y}:{c}" for y, c in yrs.items())
        r["note"] = note
        rows.append(r)
        s = (f"{name}\n   dates {r['dates_2010_13']} + {r['dates_2019_22']} ({r['dates_by_year']}); rms {r['rms_bp_2010_13']} / {r['rms_bp_2019_22']} bp; "
             f"se {r['se_bp']} bp; net bp needed: 50% {r['need50_net_bp']}, 80% {r['need80_net_bp']}; cost {r['cost_bp_2010_13']} / {r['cost_bp_2019_22']} bp; "
             f"gross needed for 50%: {r['need50_gross_bp']} bp = {r['need50_as_share_of_rms']:.0%} of the hold's rms\n"
             f"   yardstick (gross effect = a tenth of the hold's rms, {g10:.1f} bp): power {r['power_at_tenth_of_rms']:.0%}, and positive in each period {r['both_pos_at_tenth_of_rms']:.0%}")
        if claim is not None:
            s += (f"\n   size at the entry (distance to ICT's level): {r['size_at_entry_bp']} bp ({r['size_at_entry_bp_2010_13']} / {r['size_at_entry_bp_2019_22']}); power if price covers "
                  f"all of it {r['power_full_size']:.0%}, half {r['power_half_size']:.0%}, a quarter {r['power_quarter_size']:.0%} (and positive in each period "
                  f"{r['both_pos_quarter_size']:.0%}), a tenth {r['power_tenth_size']:.0%} ({r['both_pos_tenth_size']:.0%})")
        out.append(s)

    out.append(f"sessions: 2010-09..2013 {early['days']}, 2019-22 {late['days']}. No mean and no sign of a rule's return is computed.")
    line("T", "T  TGIF: Friday 13:30 to 15:59 against a week closing in its top / bottom fifth",
         "ICT: the week settles 20-30% of its range off the extreme (2023 video 066; 2026 034); size = entry to the 25% line")
    line("N", "N  Monday 09:30 to 15:59 toward a new week opening gap not traded to since 20:00 Sunday",
         "ICT gives no rate (2026 video 032); size = entry to the gap's near edge")
    line("W", "W  Thursday 09:30 to 15:59 against Wednesday's failed run of the Monday-Tuesday extreme",
         "ICT gives no size (Charter ch24)")
    RES.mkdir(exist_ok=True)
    with (RES / "c66_fut_power4.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    text = "\n".join(out)
    (RES / "c66_fut_power4.txt").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
