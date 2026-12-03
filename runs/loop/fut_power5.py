"""Futures lane, cycle 67 (D92): the POWER LINE of ICT's opening range gap half by 10:00, on the choosing period of D88
(ES / NQ / YM 2010-09-01..2013-12-31 plus 2019-22). Every bar comes through `fut_hist.load_full` (it refuses 2014-18 and
2023 on), under D89 rule 5 (`tgif.frames`).

    python3 runs/loop/fut_power5.py            # prints the line; writes results/c67_fut_power5.csv and .txt

Source: 2024 Mentorship N1 (L29 ~35:10 "70% of the time in the first 30 minutes"; ~50:19 "a gap of 40 handles or more ...
the larger above 40 handles the better"; ~1:09:13), Charter te64 / te65 ~56:55 ("with 70% likelihood by 10:00 a.m."),
2025 Y1 h, 2026 SMC 016 ~16:07.

THE RULE AS IT WOULD BE TRADED (coordinator's ruling 09:36 UTC; New York time; one trade a market and date):
- settlement = the last close at or before 16:14 of the previous session (the last earlier date that is not a NYSE
  holiday and has at least 150 bars 09:30-15:59 on that market; Friday's for a Monday).
- gap = the 09:30 bar's open minus the settlement (difference of two back-adjusted prices), in % of the TRADED 09:30
  open. The market trades when |gap| is at least GAP_PCT = 0.20% (OUR conversion of "40 handles": NQ was near 20,000
  when ICT gave the number in 2024, 40 / 20,000 = 0.20%; the same percent on ES and YM, as the engine's `org_handle`).
- side: toward mid-gap (open above the settlement: short; below: long). Entry at the 09:30 open. Target = mid-gap,
  half the gap away, filled at the level by any bar from 09:30 to 09:59. Otherwise flat at the close of the last bar
  at or before 09:59. A stop 0.50% of the traded entry away defines 1 R (H1298's stop); in a bar that trades both the
  stop and the target the stop is taken.
- entry day: a weekday that is not a NYSE holiday, with a bar stamped 09:30 on that market (all known at the entry).

WHAT THIS FILE COMPUTES. NO mean and NO sign of the rule's return, and no hit rate of the rule's side. Each trade is
simulated TWICE, toward mid-gap and as its MIRROR (away from the settlement, target the same distance beyond the open,
the same stop and exit), and only quantities that are the same when the two are swapped are kept:
- dates and market-days, by period, year and gap bucket; premium / discount counts (the side is known at the entry);
- p0 = the share of the 2 x market-days simulations that reach their target (the touch rate of a level half a gap away
  whichever side it lies on: the rate ICT's 70% has to beat);
- lam = minus the mean result of the simulations that do NOT reach their target, in units of the half gap;
- se = the root mean square of the date's result (mean of the date's markets), both sides pooled, over sqrt(dates).
THE LINE AT ICT'S STATED RATE: a trade that reaches mid-gap on 70% of market-days and loses lam half-gaps on the other
30% earns gross 0.70 x half - 0.30 x lam x half; with p0 and lam by gap bucket (40-75, 75-120, 120+ handles), net of
the cost 2 x $5 / (point value x traded open). Power = P(pooled t at least 2) at that net mean; and the same with the
net mean positive in each period alone. Also printed: the same at half and at a quarter of ICT's excess over p0 (the
quarter line was added at reviewer part 10's request after the first run; it reads nothing new), and the hit rate that
gives 50%.

HOW THE RULE DIFFERS FROM WHAT IS CLOSED (for the family ruling):
- H1298 (cycle 52, D73; +0.003 R, t 0.1): the same entry and side on EVERY gap, stop 0.50%, no target, flat 15:59,
  2019-22 only, percents of the adjusted price. D92 keeps only gaps of 0.20% or more (about two thirds of market-days,
  so most of H1298's dates are in it), takes the profit at mid-gap and is flat by 10:00: a 30-minute capped trade
  against a 6.5-hour open hold. H1298's hold contains this trade's 30 minutes, so the two are NOT independent: had the
  first half hour paid ICT's rate and not been given back, H1298 would have shown it. What H1298 cannot say is whether
  a move to mid-gap by 10:00 is given back later in the day (ICT's "one trade, win or lose, done in 30 minutes").
- `runs/single_ideas_2026-11-16/` plain 09:30 gap fade (every size, entry at the open; +0.02 R 2019-22): as H1298.
- H0169-H0180 (cycle 10, table `clock`): entries by the clock against or with an earlier MOVE (judas_ny 10:00 against
  09:30-10:00, amd against the midnight open, ldn_fade, orb, pm_cont, last_hour). None uses the settlement or the gap;
  judas_ny starts at 10:00, where this trade ends.
- Cycle 49 (D69): entries AT the NWOG / NDOG levels; failed fidelity, not scored. This rule's gap is its target.
"""
from __future__ import annotations

import csv
import sys
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fut_hist as FH  # noqa: E402
import fut_power3 as P3  # noqa: E402
import tgif as TG  # noqa: E402

RES = Path(__file__).resolve().parent / "results"
GAP_PCT, STOP_PCT, MIN_BARS, ICT_RATE = 0.20, 0.50, 150, 0.70
T_OPEN, T_OUT, T_SETTLE, T_REG_END = 570, 599, 974, 959
BUCKETS = ((0.20, 0.375, "40-75"), (0.375, 0.60, "75-120"), (0.60, np.inf, "120+"))


def sim(o, h, l, c, e: int, end: int, entry: float, stop: float, target: float, d: int) -> tuple[float, int]:
    """Entry at the OPEN of bar e, so bar e itself can trade the stop or the target; the stop first when a bar trades
    both. Returns (result in price units in the trade's direction, 1 target / -1 stop / 0 time)."""
    for k in range(e, end + 1):
        if (l[k] <= stop) if d > 0 else (h[k] >= stop):
            px = o[k] if (k > e and (o[k] - stop) * d < 0) else stop
            return (px - entry) * d, -1
        if (h[k] >= target) if d > 0 else (l[k] <= target):
            return (target - entry) * d, 1
    return (c[end] - entry) * d, 0


def candidates(period: str, bars: dict | None = None) -> tuple[pd.DataFrame, dict]:
    """One row a qualifying market-day: everything known AT the 09:30 open plus the bar numbers of the trade."""
    bars = bars or TG.frames(period)
    rows, note = [], {}
    for s in FH.SYMS:
        p = TG._prep(bars[s])
        hol = {np.datetime64(x) for y in {int(str(d)[:4]) for d in p["days"]} for x in P3.nyse_holidays(y)}
        nt = note[s] = dict(weekdays=0, no_0930_bar=[], no_prev=0, small=0, kept=0)
        prev = None                                                    # (settlement close, date) of the last full session
        for d in p["days"]:
            day = d.astype(object)
            s0, s1 = p["start"][d], p["end"][d]
            m = p["mod"][s0:s1]
            if day.weekday() < 5 and d not in hol:
                nt["weekdays"] += 1
                k = np.flatnonzero(m == T_OPEN)
                if not len(k):
                    nt["no_0930_bar"].append(str(d))
                elif prev is None:
                    nt["no_prev"] += 1
                else:
                    e = s0 + int(k[0])
                    x = np.flatnonzero((m >= T_OPEN) & (m <= T_OUT))
                    end = s0 + int(x[-1])
                    o_adj = p["o"][e]
                    traded = o_adj - p["adj"][e]
                    gap = o_adj - prev[0]
                    pct = abs(gap) / traded * 100
                    if pct < GAP_PCT:
                        nt["small"] += 1
                    else:
                        nt["kept"] += 1
                        rows.append(dict(sym=s, date=pd.Timestamp(d), e=e, end=end, entry=o_adj, traded=traded, gap=gap, gap_pct=pct,
                                         side=-1 if gap > 0 else 1, settle=prev[0], prev_date=pd.Timestamp(prev[1]),
                                         cost_bp=float(FH.cost_bp(s, traded)), period=period))
                if p["n_reg"][d] >= MIN_BARS:                           # this session becomes "previous" for LATER days only
                    q = np.flatnonzero((m >= T_OPEN) & (m <= T_SETTLE))
                    prev = (float(p["c"][s0 + int(q[-1])]), d)
        note[s]["p"] = p
    return pd.DataFrame(rows), note


def both_sides(cand: pd.DataFrame, note: dict) -> pd.DataFrame:
    """The toward trade and its mirror, in bp of the traded entry. Columns a / b are an UNORDERED pair for every use below."""
    out = []
    for r in cand.itertuples():
        p = note[r.sym]["p"]
        half, risk = abs(r.gap) / 2, STOP_PCT / 100 * r.traded
        res = []
        for d in (r.side, -r.side):
            x, code = sim(p["o"], p["h"], p["l"], p["c"], r.e, r.end, r.entry, r.entry - d * risk, r.entry + d * half, d)
            res.append((x / r.traded * 1e4, code))
        out.append((res[0][0], res[0][1], res[1][0], res[1][1], half / r.traded * 1e4))
    return pd.DataFrame(out, columns=["x_t", "code_t", "x_m", "code_m", "half_bp"], index=cand.index)


def bucket(pct: float) -> str:
    return next(name for lo, hi, name in BUCKETS if lo <= pct < hi)


def main():
    parts = []
    lines = []
    for period in ("early", "late"):
        cand, note = candidates(period)
        sims = both_sides(cand, note)
        for s in FH.SYMS:
            nt = note[s]
            lines.append(f"{period} {s}: weekday non-holiday dates {nt['weekdays']}; no bar at 09:30 {len(nt['no_0930_bar'])} {nt['no_0930_bar'][:8]}; "
                         f"no earlier session {nt['no_prev']}; gap under {GAP_PCT}% {nt['small']}; KEPT {nt['kept']}")
        parts.append(cand.drop(columns=["e", "end"]).join(sims))
    t = pd.concat(parts, ignore_index=True)
    assert FH.in_choose(t["date"]).all()
    t["bucket"] = t["gap_pct"].map(bucket)
    t["year"] = t["date"].dt.year

    # ---- symmetric quantities only (a swap of toward and mirror leaves every one unchanged) ----
    def sym_stats(g: pd.DataFrame) -> dict:
        hit = np.r_[g["code_t"].to_numpy() == 1, g["code_m"].to_numpy() == 1]
        x = np.r_[g["x_t"].to_numpy(), g["x_m"].to_numpy()]
        half = np.r_[g["half_bp"].to_numpy(), g["half_bp"].to_numpy()]
        stop = np.r_[g["code_t"].to_numpy() == -1, g["code_m"].to_numpy() == -1]
        return dict(market_days=len(g), half_bp=float(g["half_bp"].mean()), p0=float(hit.mean()),
                    lam=float(-(x[~hit] / half[~hit]).mean()) if (~hit).any() else 0.0, stopped=float(stop.mean()),
                    martingale_check_bp=float(x.mean()))

    bk = {name: sym_stats(g) for name, g in t.groupby("bucket")}
    allb = sym_stats(t)
    t["lam"] = t["bucket"].map({k: v["lam"] for k, v in bk.items()})
    t["p0"] = t["bucket"].map({k: v["p0"] for k, v in bk.items()})

    def gross(rate_of) -> pd.Series:                                  # per market-day gross bp at a hit rate
        r = rate_of(t)
        return r * t["half_bp"] - (1 - r) * t["lam"] * t["half_bp"]

    by_date = t.groupby(["period", "date"])
    n_mk = by_date.size()
    sq = by_date[["x_t", "x_m"]].mean()                                # the date's result on each side, mean of its markets
    cost = by_date["cost_bp"].mean()
    per = sq.index.get_level_values("period")
    rms2 = ((sq["x_t"] ** 2 + sq["x_m"] ** 2) / 2)
    n = len(sq)
    na, nb = int((per == "early").sum()), int((per == "late").sum())
    se = sqrt(rms2.mean() / n)
    se_a, se_b = sqrt(rms2[per == "early"].mean() / na), sqrt(rms2[per == "late"].mean() / nb)

    def power_at(rate_of, label) -> dict:
        g = gross(rate_of).groupby([t["period"], t["date"]]).mean()
        net = g - cost
        m, ma, mb = float(net.mean()), float(net[per == "early"].mean()), float(net[per == "late"].mean())
        rng = np.random.default_rng(67)
        xa, xb = rng.normal(ma, se_a, 200_000), rng.normal(mb, se_b, 200_000)
        both = float((((na * xa + nb * xb) / n / se >= 2) & (xa > 0) & (xb > 0)).mean())
        return dict(case=label, gross_bp=round(float(g.mean()), 2), net_bp=round(m, 2), net_bp_2010_13=round(ma, 2), net_bp_2019_22=round(mb, 2),
                    power=round(P3.power(m, se), 3), power_and_each_period_positive=round(both, 3))

    cases = [power_at(lambda x: ICT_RATE, "ICT's stated rate: 70% of market-days reach mid-gap by 10:00"),
             power_at(lambda x: (ICT_RATE + x["p0"]) / 2, "half of ICT's excess over the chance rate p0"),
             power_at(lambda x: x["p0"] + (ICT_RATE - x["p0"]) / 4, "a quarter of ICT's excess over the chance rate p0"),
             power_at(lambda x: x["p0"], "the chance rate p0 (no edge): costs only")]
    need50 = 2 * se + float(cost.mean())
    unit = float((t["half_bp"] * (1 + t["lam"])).groupby([t["period"], t["date"]]).mean().mean())   # gross bp for each +1.00 of hit rate

    yrs = sq.reset_index().assign(y=lambda x: x["date"].dt.year)["y"].value_counts().sort_index()
    text = [__doc__.split("\n")[0], ""] + lines + [
        "",
        f"dates {n} ({na} in 2010-13 + {nb} in 2019-22; by year " + " ".join(f"{y}:{k}" for y, k in yrs.items()) + f"); market-days {len(t)} "
        f"(a date has {n_mk.mean():.2f} markets on average; ES {int((t['sym'] == 'ES').sum())}, NQ {int((t['sym'] == 'NQ').sum())}, YM {int((t['sym'] == 'YM').sum())}); "
        f"premium gaps (short) {int((t['side'] == -1).sum())}, discount gaps (long) {int((t['side'] == 1).sum())}",
        f"gap % of the traded open: median {t['gap_pct'].median():.3f}, mean {t['gap_pct'].mean():.3f}; half gap {t['half_bp'].mean():.1f} bp on average "
        f"({t.loc[t['period'] == 'early', 'half_bp'].mean():.1f} / {t.loc[t['period'] == 'late', 'half_bp'].mean():.1f})",
        f"cost {cost[per == 'early'].mean():.2f} / {cost[per == 'late'].mean():.2f} bp; se of the date mean {se:.2f} bp ({se_a:.2f} / {se_b:.2f}); "
        f"net bp needed: 50% {2 * se:.1f}, 80% {2.84 * se:.1f}; gross needed for 50%: {need50:.1f} bp",
        "",
        "BOTH SIDES POOLED (the same whichever side is the rule's):",
        f"   all: market-days {allb['market_days']}, half gap {allb['half_bp']:.1f} bp, chance touch rate p0 {allb['p0']:.1%}, miss costs lam {allb['lam']:.2f} half-gaps, "
        f"stopped {allb['stopped']:.1%}, mean of both sides {allb['martingale_check_bp']:+.2f} bp (0 = fair game)",
    ] + [f"   {name} handles: market-days {v['market_days']}, half gap {v['half_bp']:.1f} bp, p0 {v['p0']:.1%}, lam {v['lam']:.2f}, stopped {v['stopped']:.1%}"
         for name, v in ((b[2], bk[b[2]]) for b in BUCKETS if b[2] in bk)] + [
        "",
        "THE LINE:",
    ] + [f"   {c['case']}: gross {c['gross_bp']:+.2f} bp, net {c['net_bp']:+.2f} bp ({c['net_bp_2010_13']:+.2f} / {c['net_bp_2019_22']:+.2f}); power {c['power']:.0%}; "
         f"and positive in each period {c['power_and_each_period_positive']:.0%}" for c in cases] + [
        f"   each +10 points of hit rate over p0 is worth {unit / 10:.2f} bp gross; 50% power needs the hit rate at p0 + {need50 / unit:.1%} "
        f"(pooled p0 {allb['p0']:.1%})",
    ]
    text = "\n".join(text)
    print(text)
    RES.mkdir(exist_ok=True)
    (RES / "c67_fut_power5.txt").write_text(text + "\n")
    with (RES / "c67_fut_power5.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cases[0]))
        w.writeheader()
        w.writerows(cases)


if __name__ == "__main__":
    main()
