"""Improvement loop, cycle 67 (design log D92, track D72): ICT's opening range gap half by 10:00, pooled on the choosing
period of D88 (ES / NQ / YM 2010-09-01..2013-12-31 plus 2019-22, true futures, every bar through `fut_hist`).

LABEL: "ICT-concept rule: the opening range gap's mid-gap by 10:00, entered at the 09:30 open without ICT's first-gap
entry and his day filters; not the ICT model". No fidelity count.
Source: 2024 Mentorship N1 (L29 ~35:10 "70% of the time in the first 30 minutes"; ~50:19 "you're looking for a gap of 40
handles or more ... the larger above 40 handles the better"; ~1:09:13 "there has to be 40 handles from previous
settlement price to where we open"); Charter te64, te65 ~56:55 ("with 70% likelihood by 10:00 a.m."); 2025 Y1 h;
2026 SMC 016 ~16:07. Under 30-40 handles: "little unchanged ... I'm right away going to sit on my hands and wait till
10:00" (2024 L17 ~9:38). At 75+ handles ICT himself enters at the first print (L44 ~40:00).

    python3 runs/loop/orgh.py build     # table `orgh`; prints COUNTS only (market-days, dates, premium / discount, excluded)
    python3 runs/loop/orgh.py power     # day-clustered standard errors by type, no mean, no sign
    python3 runs/loop/orgh.py decide    # after cycle.py has scored the batch: the batch rule and the sub-rows, one print

THE RULE (New York time; exactly `fut_power5.py`'s rule, one trade a market and date):
- bars: `fut_hist.load_full`, then D89 rule 5 (`arr_hist.rule5`, through `tgif.frames`): 18:00 to 16:14 only, no bar of
  a session dated on a NYSE holiday.
- entry day: a weekday that is not a NYSE holiday, with a bar stamped 09:30 on that market. Both are known at the entry;
  no bar after the entry chooses a date.
- settlement: the last close at or before 16:14 of the previous session of that market = the last earlier weekday that
  is not a NYSE holiday and has at least MIN_BARS one-minute bars 09:30-15:59 (Friday's for a Monday; after an early
  close, that day's last close).
- gap = the 09:30 bar's open minus the settlement, a difference of two back-adjusted prices (the same contract on a roll
  day), in % of the TRADED 09:30 open (traded = back-adjusted minus `adj`).
- type `org_half` (the rule): |gap| at least 0.20%. This is OUR conversion of "40 handles": NQ was near 20,000 when ICT
  gave the number in 2024 (40 / 20,000 = 0.20%), and the same percent is used on ES and YM and in both periods.
- side: toward mid-gap. Open above the settlement (premium gap): SHORT. Open below (discount gap): LONG.
- trade: at the OPEN of the 09:30 bar. Target = mid-gap = half the gap from the entry, a limit filled at the level by
  any bar from the 09:30 bar to the 09:59 bar. Otherwise flat at the CLOSE of the last bar at or before 09:59. Stop
  0.50% of the traded entry away (1 R = 50 bp of what was paid; H1298's stop; ICT gives none for a first-print entry).
  A bar that trades both the stop and the target takes the stop; a later bar that opens beyond the stop fills at its
  open (`sim`, the same as `fut_power5.sim` with the bars held).
- cost: 2 x $5 / (point value x traded entry price), in R of the 0.50% risk (`cost_a`).
- PLACEBO (type `org_small`), in full: the same rule on the gaps ICT says to sit out, |gap| at least 0.05% and under
  0.20% (10 to 40 handles), the same entry, target (its own mid-gap), stop and exit.
- control rows (ctrl = 1): the same market-days and the same trade with the side by a coin flip, one flip a date and
  type (seed 67): heads keeps every market's side, tails takes every market's MIRROR (away from the settlement, target
  the same distance beyond the open). It answers "is it the side, or being in the market for that half hour".
- columns (clock.COLS): r_a = the trade. r_b = the same with no target (gate 0 only). r_c = the 09:30 open to the 09:59
  close with no stop and no target. r_d = 0. r_n = r_a. height_pct = |gap| in % of the traded entry. top / bottom = the
  gap's edges (open and settlement). Only r_a is scored. Three spare columns carry what the reviewer asked to see WITH
  the score: f30 = the exit code of the row's MIRROR trade (the other side from the same open, target the same distance
  away; 1 target / -1 stop / 0 time), f60 = the mirror's result in R, f120 = on a target fill, how many ticks the fill
  bar's extreme went beyond the target (0 = the level was touched and no more; -1 on rows that did not fill). Tick =
  0.25 on ES and NQ, 1 on YM. Context file: `gap_pct`, `period` (early / late), `dow`.
- NOT modelled (ICT's own exceptions to the 70%, all would be read after the fact here): NFP days, the day before
  FOMC, "several hundred handles: wait", low-resistance run days, the first-gap entry for 40-75 handles, 75-80% off
  at mid-gap with a runner.

THE BATCH RULE (reviewer part 10's ruling 09:44 UTC, condition d; `decide`): H1324 (`org_half`) is SMALL only if ALL
hold: pooled net t at least 2.0 by date; net positive in each period alone at its own costs; positive at twice the
costs; net positive on at least 2 of 3 markets; beats the coin-flip control at t at least 2 (`t_vs_ctrl`). Otherwise
NOTHING. The placebo H1325 (`org_small`) is reported, not a gate: its target is nearer, so the two are compared on the
hit rate minus the both-sides rate (the mean of the trade's and its mirror's touch rates), not on bp. A NOTHING rules
out a hit rate above the both-sides rate plus 4.9 points (`fut_power5.py`). With the score: the share of target fills
whose bar's extreme was within one tick of mid-gap. Long and short sub-rows, the three gap buckets and the three
markets are printed after the score and decide nothing. SMALL is a report only: the coordinator decides on the one
shared 2014-15 plus 2016-18 look (4 of 5). NOTHING closes the 09:30-open gap fade: no other size, time, target
fraction, stop or side. N1's first-gap entry stays under D-FIDELITY.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import clock as CK  # noqa: E402
import gates as G  # noqa: E402
import fut_hist as FH  # noqa: E402
import fut_power3 as P3  # noqa: E402
import tgif as TG  # noqa: E402

OUT = E.OUT.parent / "orgh"
SYMS = FH.SYMS
STOP_PCT, MIN_BARS, SEED = 0.50, 150, 67
T_OPEN, T_OUT, T_SETTLE, T_REG_END = 570, 599, 974, 959
TICK = {"ES": 0.25, "NQ": 0.25, "YM": 1.0}
TYPES = {"org_half": (0.20, np.inf), "org_small": (0.05, 0.20)}            # |gap| in % of the traded open: [low, high)
SPAN = {"choose": ("2010-09-01", "2022-12-31"), "early": ("2010-09-01", "2013-12-31"), "late": ("2019-01-01", "2022-12-31")}


def sim(o, h, l, c, e: int, end: int, entry: float, stop: float, target: float, d: int) -> tuple[float, int, int]:
    """`fut_power5.sim` with the bars held: entry at the OPEN of bar e, so bar e itself can trade the stop or the target;
    the stop first when a bar trades both; a later bar that opens beyond the stop fills at its open. Returns (result in
    price units in the trade's direction, 1 target / -1 stop / 0 time, bars from the entry bar)."""
    for k in range(e, end + 1):
        if (l[k] <= stop) if d > 0 else (h[k] >= stop):
            px = o[k] if (k > e and (o[k] - stop) * d < 0) else stop
            return (px - entry) * d, -1, k - e
        if (h[k] >= target) if d > 0 else (l[k] <= target):
            return (target - entry) * d, 1, k - e
    return (c[end] - entry) * d, 0, end - e


def candidates(p: dict, sym: str) -> tuple[list[dict], dict]:
    """Every weekday, non-holiday date of one market with a 09:30 bar and an earlier full session: what is known at the
    09:30 open (settlement, gap, side) and the bar numbers of the trade. The exit bar is read only for the trade."""
    hol = {np.datetime64(x) for y in {int(str(d)[:4]) for d in p["days"]} for x in P3.nyse_holidays(y)}
    note = dict(weekdays=0, no_0930_bar=[], no_prev=0)
    rows, prev = [], None
    for d in p["days"]:
        day = d.astype(object)
        s0, s1 = p["start"][d], p["end"][d]
        m = p["mod"][s0:s1]
        if day.weekday() >= 5 or d in hol:
            continue
        note["weekdays"] += 1
        k = np.flatnonzero(m == T_OPEN)
        if not len(k):
            note["no_0930_bar"].append(str(d))
        elif prev is None:
            note["no_prev"] += 1
        else:
            e = s0 + int(k[0])
            x = np.flatnonzero((m >= T_OPEN) & (m <= T_OUT))
            traded = p["o"][e] - p["adj"][e]
            gap = p["o"][e] - prev
            rows.append(dict(sym=sym, d=d, e=e, end=s0 + int(x[-1]), entry=float(p["o"][e]), traded=float(traded), gap=float(gap),
                             gap_pct=abs(gap) / traded * 100, side=-1 if gap > 0 else 1, settle=prev))
        if p["n_reg"][d] >= MIN_BARS:                                   # this session is "previous" for LATER days only
            q = np.flatnonzero((m >= T_OPEN) & (m <= T_SETTLE))
            prev = float(p["c"][s0 + int(q[-1])])
    return rows, note


def build(period: str, bars: dict[str, pd.DataFrame] | None = None, quiet: bool = False) -> dict[str, pd.DataFrame]:
    """The rows of one period ("early" or "late"). Prints counts only."""
    bars = bars or TG.frames(period)
    P = {s: TG._prep(bars[s]) for s in SYMS}
    cand, notes = {}, {}
    for s in SYMS:
        cand[s], notes[s] = candidates(P[s], s)
    rows = {s: [] for s in SYMS}
    count = {t: dict(market_days={s: 0 for s in SYMS}, dates=set(), short=0, long=0) for t in TYPES}
    zid = 0
    for typ, (lo, hi) in TYPES.items():
        keep = {s: [r for r in cand[s] if r["gap"] != 0 and lo <= r["gap_pct"] < hi] for s in SYMS}
        dates = sorted({r["d"] for s in SYMS for r in keep[s]})
        rng = np.random.default_rng([SEED, list(TYPES).index(typ)])
        coin = {d: (1 if rng.random() < 0.5 else -1) for d in dates}    # +1 keeps the side, -1 takes the mirror, one flip a date
        zids = {d: zid + i + 1 for i, d in enumerate(dates)}
        zid += len(dates)
        count[typ]["dates"] = set(dates)
        for s in SYMS:
            p = P[s]
            o, h, l, c = p["o"], p["h"], p["l"], p["c"]
            for r in keep[s]:
                count[typ]["market_days"][s] += 1
                count[typ]["short" if r["side"] < 0 else "long"] += 1
                e, end, entry, traded = r["e"], r["end"], r["entry"], r["traded"]
                half, risk = abs(r["gap"]) / 2, STOP_PCT / 100 * r["traded"]
                cost = 2 * FH.SIDE_USD / (FH.PT_USD[s] * risk)             # $ a round trip over $ risked a contract = cost in R
                top, bottom = max(entry, r["settle"]), min(entry, r["settle"])
                for ctrl, dr in ((0, r["side"]), (1, r["side"] * coin[r["d"]])):
                    xa, ca, na = sim(o, h, l, c, e, end, entry, entry - dr * risk, entry + dr * half, dr)
                    xb, cb, nb = sim(o, h, l, c, e, end, entry, entry - dr * risk, dr * np.inf, dr)
                    xm, cm, _ = sim(o, h, l, c, e, end, entry, entry + dr * risk, entry - dr * half, -dr)     # the row's mirror
                    past = ((h[e + na] if dr > 0 else -l[e + na]) - dr * (entry + dr * half)) / TICK[s] if ca == 1 else -1.0
                    rc = (c[end] - entry) * dr / risk
                    rows[s].append((zids[r["d"]], ctrl, typ, "clock", dr, p["idx"][e], pd.Timestamp(r["d"]), int(p["mod"][e]), top, bottom, entry,
                                    r["gap_pct"], 0, False, STOP_PCT, xa / risk, ca, na, cost, xb / risk, cb, nb, cost, float(cm), xm / risk, float(past),
                                    rc, 0.0, xa / risk, r["gap_pct"]))
    out = {}
    for s in SYMS:
        ev = pd.DataFrame(rows[s], columns=CK.COLS + ["gap_pct"])
        ev.insert(0, "sym", s)
        ev["date"] = pd.to_datetime(ev["date"])
        ev["session"] = "am"
        ev["period"] = period
        assert FH.in_choose(ev["date"]).all()
        out[s] = ev
    if not quiet:
        for s in SYMS:
            nt = notes[s]
            print(f"{period} {s}: weekday non-holiday dates {nt['weekdays']}; no bar at 09:30 {len(nt['no_0930_bar'])} {nt['no_0930_bar']}; "
                  f"no earlier session {nt['no_prev']}; candidates {len(cand[s])}", flush=True)
        for typ, ct in count.items():
            n = sum(ct["market_days"].values())
            yrs = pd.Series([int(str(d)[:4]) for d in ct["dates"]]).value_counts().sort_index()
            print(f"{period} {typ}: market-days {n} {ct['market_days']} on {len(ct['dates'])} dates; premium gaps (short) {ct['short']}, discount gaps "
                  f"(long) {ct['long']}; dates by year " + " ".join(f"{y}:{k}" for y, k in yrs.items()), flush=True)
        print("   median cost R: " + str({s: round(float(out[s]['cost_a'].median()), 4) for s in SYMS}), flush=True)
    return out


def write() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    parts = {p: build(p) for p in ("early", "late")}
    for s in SYMS:
        ev = pd.concat([parts["early"][s], parts["late"][s]], ignore_index=True)
        ev[["sym"] + CK.COLS + ["session"]].to_parquet(OUT / f"events_{s}.parquet")
        pd.DataFrame({"dow": ev["date"].dt.dayofweek.to_numpy(), "gap_pct": ev["gap_pct"].to_numpy(), "period": ev["period"].to_numpy()}).to_parquet(OUT / f"ctx_{s}.parquet")
    print("written:", OUT)


def table() -> pd.DataFrame:
    import cycle as C
    return C.load_events(folder=OUT)


def power() -> None:
    """Counts and day-clustered standard errors of the net r_a. No mean and no sign is printed."""
    ev = table()
    bp = STOP_PCT * 100
    for typ in TYPES:
        for per in ("choose", "early", "late"):
            a, b = SPAN[per]
            x = ev[(ev["type"] == typ) & (ev["ctrl"] == 0) & (ev["date"] >= a) & (ev["date"] <= b)]
            se, n, days = TG._se(x["r_a"] - x["cost_a"], x["date"].values)
            print(f"{typ} {per}: n {n} on {days} dates, day-clustered se {se:.4f} R = {se * bp:.2f} bp of the traded price; t 2 needs "
                  f"{2 * se:.4f} R = {2 * se * bp:.1f} bp net; mean cost {float(x['cost_a'].mean()):.4f} R = {float(x['cost_a'].mean()) * bp:.2f} bp; "
                  f"mean half gap {float(x['height_pct'].mean()) * 50:.1f} bp")


def decide() -> dict:
    """The batch rule. Run only after cycle.py has scored the batch."""
    TG._spans()
    ev = table()
    bp = STOP_PCT * 100
    res, rates = {}, {}
    for typ in TYPES:
        for per in ("choose", "early", "late"):
            r = res[(typ, per)] = G.evaluate(ev, f"type == '{typ}'", "r_a", per)
            real = ev[(ev["type"] == typ) & (ev["ctrl"] == 0) & (ev["date"] >= SPAN[per][0]) & (ev["date"] <= SPAN[per][1])]
            hit, mir = float((real["exit_a"] == 1).mean()), float((real["f30"] == 1).mean())
            fills = real[real["exit_a"] == 1]
            rates[(typ, per)] = dict(hit=hit, mirror=mir, both_sides=(hit + mir) / 2, excess=hit - (hit + mir) / 2, stopped=float((real["exit_a"] == -1).mean()),
                                     fills=len(fills), fills_within_one_tick=int((fills["f120"] <= 1.0).sum()))
            print(f"{typ} {per}: n {r['events']} dates {r['days']} net {r['r_net']:+.4f} R = {r['r_net'] * bp:+.2f} bp of the traded price, t {r['t']:+.2f} | "
                  f"coin-flip side {r['r_ctrl']:+.4f} R, difference t {r['t_vs_ctrl']:+.2f} | 2x costs {r['r_2x']:+.4f} | markets {r['mkts_pos']} years {r['yrs_pos']} | "
                  f"$ {r['usd_1k']:,.0f} dd {r['dd_1k']:,.0f} | reached mid-gap {hit:.1%}, mirror reached its target {mir:.1%}, both sides {(hit + mir) / 2:.1%}, "
                  f"hit rate minus both sides {hit - (hit + mir) / 2:+.1%} | stopped {rates[(typ, per)]['stopped']:.1%} | target fills with the bar's extreme within one "
                  f"tick of mid-gap {rates[(typ, per)]['fills_within_one_tick']} of {len(fills)}")
    d, td = TG._diff(ev, "type == 'org_half'", "type == 'org_small'")
    print(f"org_half minus org_small (pooled, net; reported, the placebo's target is nearer): {d:+.4f} R = {d * bp:+.2f} bp, t {td:+.2f}; "
          f"hit rate minus both sides: org_half {rates[('org_half', 'choose')]['excess']:+.1%}, org_small {rates[('org_small', 'choose')]['excess']:+.1%}")
    p, pl = res[("org_half", "choose")], res[("org_small", "choose")]
    ok = dict(t_at_least_2=p["t"] >= 2.0, early_positive=res[("org_half", "early")]["r_net"] > 0, late_positive=res[("org_half", "late")]["r_net"] > 0,
              twice_costs=p["r_2x"] > 0, two_of_three_markets=int(p["mkts_pos"].split("/")[0]) >= 2, beats_coin_flip_at_t2=p["t_vs_ctrl"] >= 2.0)
    verdict = ("SMALL (report only; the coordinator decides on the one shared 2014-15 plus 2016-18 check)" if all(ok.values())
               else "NOTHING (the 09:30-open gap fade is closed: no other size, time, target fraction, stop or side)")
    print("batch rule:", ok, "->", verdict)
    print("sub-rows (printed after the score; they decide nothing):")
    for name, q in (("long (discount gap)", "dir == 1"), ("short (premium gap)", "dir == -1"), ("40-75 handles", "height_pct < 0.375"),
                    ("75-120 handles", "height_pct >= 0.375 and height_pct < 0.60"), ("120+ handles", "height_pct >= 0.60")):
        r = G.evaluate(ev, f"type == 'org_half' and {q}", "r_a", "choose")
        print(f"   org_half {name}: n {r['events']} dates {r['days']} net {r['r_net']:+.4f} R, t {r['t']:+.2f}")
    for typ in TYPES:
        for s in SYMS:
            r = G.evaluate(ev[ev["sym"] == s], f"type == '{typ}'", "r_a", "choose")
            print(f"   {typ} {s}: n {r['events']} net {r['r_net']:+.4f} R, t {r['t']:+.2f}")
    return dict(ok=ok, small=all(ok.values()), res={f"{t}|{k}": v for (t, k), v in res.items()}, rates={f"{t}|{k}": v for (t, k), v in rates.items()},
                diff=d, diff_t=td)


if __name__ == "__main__":
    cmd = sys.argv[1:]
    if cmd == ["build"]:
        write()
    elif cmd == ["power"]:
        power()
    elif cmd == ["decide"]:
        import json
        out = decide()
        (Path(__file__).resolve().parent / "results" / "c67_orgh_result.json").write_text(json.dumps(out, indent=1, default=float))
    else:
        sys.exit(__doc__)
