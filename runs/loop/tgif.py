"""Improvement loop, cycle 66 (design log D91, track D72): TGIF as a session hold, pooled on the choosing period of D88
(ES / NQ / YM 2010-09-01..2013-12-31 plus 2019-22, true futures, every bar through `fut_hist`).

LABEL (reviewer part 9, 2026-12-03 09:20 UTC): "ICT-concept rule: TGIF without the higher-timeframe array and the shift
entry; not the ICT model". No fidelity count. A new family: the Friday afternoon fade of the week's extreme.
Source: 2023 Mentorship M12 (video 066 whole, 074, 075, 084, 089); 2024 L05 / L06 / L10 / L36; 2026 SMC 034, 098.
"we can assume that is the case when we get to about 1:30 or so on the Friday" (066 ~15:07); the week "settles somewhere
around the 20 to 30% of the weekly range" off its extreme (2026 034 ~41:36).

    python3 runs/loop/tgif.py build     # table `tgif`; prints COUNTS only (dates, long / short by period, excluded dates)
    python3 runs/loop/tgif.py power     # day-clustered standard errors by type, no mean, no sign
    python3 runs/loop/tgif.py decide    # after cycle.py has scored the batch: the batch rule and the sub-rows, one print

THE RULE (New York time; exactly `fut_power4.py`'s T, with the two points the reviewer set: bars under D89 rule 5, and the
early close by a calendar rule):
- bars: `fut_hist.load_full`, then D89 rule 5 (`arr_hist.rule5`): 18:00 to 16:14 only, no bar of a session dated on a
  NYSE holiday.
- entry day (type `tgif`): a Friday that is not a NYSE holiday and not an early close by the calendar (`early_close`:
  the day after Thanksgiving, 24 December, 3 July when the 4th is a weekday), with at least MIN_BARS one-minute bars
  09:30-13:29 and a bar from 13:30 to 13:35 on EVERY market (both known at the entry), and at least 3 sessions Monday to
  Thursday of that week (a session = a date with at least MIN_BARS bars 09:30-15:59 on every market; all before the
  entry day).
- week's range, each market: the highest high and the lowest low of every bar from the week's first bar (Sunday 18:00)
  to the last bar BEFORE the entry bar (the 13:29 bar). Position = (last close before the entry - low) / (high - low).
- side: the mean position of the three markets is at or above 0.80: SHORT all three; at or under 0.20: LONG all three;
  otherwise no trade.
- trade, each market: at the OPEN of the entry bar (the first bar from 13:30), stop 0.50% of the TRADED entry price away
  (traded = back-adjusted price minus `adj`; 1 R = 50 bp of what was paid), no target, flat at the CLOSE of the day's
  last bar at or before 15:59. A bar that opens beyond the stop is filled at its open (`swing.sim_multi`).
- cost: 2 x $5 / (point value x traded entry price), in R of the 0.50% risk (`cost_a`).
- PLACEBO (type `tgif_thu`), in full: the same rule with THURSDAY as the entry day: a Thursday that is not a NYSE
  holiday and not an early close, the same bar conditions, at least 2 sessions Monday to Wednesday of that week; range
  from the week's first bar to the last bar before Thursday's entry bar; the same fifths, entry, stop and exit.
  (ICT's 2023 form is Friday only; his 2024 form says it "can start at 13:00 Thursday", so a placebo that works reads
  as "a fade on both days, not TGIF", the reviewer's rule.)
- control rows (ctrl = 1): the same dates and the same trade with the side by a coin flip, one flip a date (seed 66).
  It answers "is it the side, or being in the market on those afternoons".
- columns (clock.COLS): r_a = the trade. r_b = the same with a 2R target (gate 0 only). r_c = the hold with no stop.
  r_d = 0. r_n = r_a. height_pct = the week's range in % of the traded entry. top / bottom = the range. Only r_a is
  scored. Context file: `pos` (mean position), `period` (early / late), `dow`.

THE BATCH RULE (reviewer part 9, condition b; `decide`): H1322 (`tgif`) is SMALL only if ALL hold: pooled net t at
least 2.0 by date; net positive in each period alone at its own costs; positive at twice the costs; net positive on at
least 2 of 3 markets; net mean above the placebo's (the difference and its t are printed). The placebo can pass nothing;
a placebo with net t at least 2 changes the label to "a fade on both days, not TGIF". Long and short sub-rows are
printed after the score and decide nothing.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import clock as CK  # noqa: E402
import swing as SW  # noqa: E402
import gates as G  # noqa: E402
import fut_hist as FH  # noqa: E402
import fut_power3 as P3  # noqa: E402
import arr_hist as AH  # noqa: E402

OUT = E.OUT.parent / "tgif"
SYMS = FH.SYMS
FIFTH, STOP_PCT, MIN_BARS, SEED = 0.20, 0.50, 150, 66
T_IN, T_IN_LATE, T_OUT, T_OPEN = 810, 815, 959, 570
TYPES = {"tgif": dict(wd=4, need=3), "tgif_thu": dict(wd=3, need=2)}       # entry weekday, sessions needed earlier in the week
SPAN = {"choose": ("2010-09-01", "2022-12-31"), "early": ("2010-09-01", "2013-12-31"), "late": ("2019-01-01", "2022-12-31")}


def early_close(d: dt.date) -> bool:
    """NYSE 13:00 closes by the calendar, known before the day: the day after Thanksgiving, 24 December, and 3 July when
    the 4th is a weekday. (A date that is itself a holiday is dropped elsewhere.)"""
    nov1 = dt.date(d.year, 11, 1)
    thanksgiving = nov1 + dt.timedelta((3 - nov1.weekday()) % 7 + 21)
    return (d == thanksgiving + dt.timedelta(1) or (d.month, d.day) == (12, 24)
            or ((d.month, d.day) == (7, 3) and dt.date(d.year, 7, 4).weekday() < 5))


def frames(period: str) -> dict[str, pd.DataFrame]:
    out = {s: AH.rule5(FH.load_full(s, period)[["open", "high", "low", "close", "adj"]]) for s in SYMS}
    for df in out.values():
        assert len(df) and FH.in_choose(df.index).all()
    return out


def _prep(df: pd.DataFrame) -> dict:
    idx = df.index
    mod = np.asarray(idx.hour * 60 + idx.minute)
    sd = pd.DatetimeIndex(FH.session_date(idx)).values.astype("datetime64[D]")
    assert (np.diff(sd.astype("int64")) >= 0).all(), "bars are not in session order"
    days, start = np.unique(sd, return_index=True)
    end = np.r_[start[1:], len(sd)]
    reg = (mod >= T_OPEN) & (mod <= T_OUT)
    n_reg = np.add.reduceat(reg.astype(int), start)
    return dict(idx=idx, mod=mod, sd=sd, days=days, start=dict(zip(days, start)), end=dict(zip(days, end)), n_reg=dict(zip(days, n_reg)),
                o=df["open"].to_numpy(float), h=df["high"].to_numpy(float), l=df["low"].to_numpy(float), c=df["close"].to_numpy(float),
                adj=df["adj"].to_numpy(float))


def _entry(p: dict, d) -> tuple[int, int, int]:
    """(entry bar, exit bar, regular bars before 13:30) of session date d on one market; entry -1 when no bar 13:30-13:35.
    The exit bar is read only for the trade, never to choose a date."""
    s0, s1 = p["start"][d], p["end"][d]
    m = p["mod"][s0:s1]
    k = np.flatnonzero((m >= T_IN) & (m <= T_IN_LATE))
    x = np.flatnonzero((m >= T_OPEN) & (m <= T_OUT))
    return (s0 + int(k[0]) if len(k) else -1), (s0 + int(x[-1]) if len(x) else -1), int(((m >= T_OPEN) & (m < T_IN)).sum())


def build(period: str, bars: dict[str, pd.DataFrame] | None = None, quiet: bool = False) -> dict[str, pd.DataFrame]:
    """The rows of one period ("early" or "late"). Prints counts only."""
    bars = bars or frames(period)
    P = {s: _prep(bars[s]) for s in SYMS}
    common = set(P[SYMS[0]]["days"])
    for s in SYMS[1:]:
        common &= set(P[s]["days"])
    hol = {np.datetime64(h) for y in {int(str(d)[:4]) for d in common} for h in P3.nyse_holidays(y)}
    common = sorted(d for d in common if d not in hol)
    full = {d for d in common if all(P[s]["n_reg"][d] >= MIN_BARS for s in SYMS)}          # sessions (read only for EARLIER days)
    one = np.timedelta64(1, "D")
    rows = {s: [] for s in SYMS}
    note = {t: dict(candidates=0, early_close=[], few_sessions=0, no_entry_bar=[], thin_morning=[], middle=0, long=0, short=0) for t in TYPES}
    zid = 0
    for typ, spec in TYPES.items():
        rng = np.random.default_rng([SEED, spec["wd"]])
        for d in common:
            day = d.astype(object)
            if day.weekday() != spec["wd"]:
                continue
            nt = note[typ]
            nt["candidates"] += 1
            if early_close(day):
                nt["early_close"].append(str(d))
                continue
            mon = d - spec["wd"] * one
            if sum((mon + k * one) in full for k in range(spec["wd"])) < spec["need"]:
                nt["few_sessions"] += 1
                continue
            ent = {s: _entry(P[s], d) for s in SYMS}
            if any(e < 0 or x < e for e, x, _ in ent.values()):
                nt["no_entry_bar"].append(str(d))
                continue
            if any(n < MIN_BARS for _, _, n in ent.values()):
                nt["thin_morning"].append(str(d))
                continue
            lv = {}
            for s in SYMS:
                p, e = P[s], ent[s][0]
                w0 = int(np.searchsorted(p["sd"], mon, "left"))                             # the week's first bar (Sunday 18:00)
                hi, lo = float(p["h"][w0:e].max()), float(p["l"][w0:e].min())               # every bar BEFORE the entry bar
                lv[s] = (hi, lo, (p["c"][e - 1] - lo) / (hi - lo))
            pos = float(np.mean([v[2] for v in lv.values()]))
            side = -1 if pos >= 1 - FIFTH else (1 if pos <= FIFTH else 0)
            if not side:
                nt["middle"] += 1
                continue
            nt["short" if side < 0 else "long"] += 1
            coin = 1 if rng.random() < 0.5 else -1
            zid += 1
            for s in SYMS:
                p, (e, end, _) = P[s], ent[s]
                o, h, l, c = p["o"], p["h"], p["l"], p["c"]
                entry = o[e]
                traded = entry - p["adj"][e]
                risk = STOP_PCT / 100 * traded
                cost = 2 * FH.SIDE_USD / (FH.PT_USD[s] * risk)                           # $ a round trip over $ risked a contract = cost in R
                hi, lo, _ = lv[s]
                for ctrl, dr in ((0, side), (1, coin)):
                    ra, xa, na, _ = SW.sim_multi(o, h, l, c, e, end, entry, entry - dr * risk, dr * np.inf, dr)
                    rb, xb, nb, _ = SW.sim_multi(o, h, l, c, e, end, entry, entry - dr * risk, entry + dr * 2 * risk, dr)
                    rc = (c[end] - entry) * dr / risk
                    rows[s].append((zid, ctrl, typ, "clock", dr, p["idx"][e], pd.Timestamp(d), int(p["mod"][e]), hi, lo, entry,
                                    (hi - lo) / traded * 100, 0, False, STOP_PCT, ra, xa, na, cost, rb, xb, nb, cost, 0.0, 0.0, 0.0,
                                    rc, 0.0, ra, pos))
    out = {}
    for s in SYMS:
        ev = pd.DataFrame(rows[s], columns=CK.COLS + ["pos"])
        ev.insert(0, "sym", s)
        ev["date"] = pd.to_datetime(ev["date"])
        ev["session"] = "pm"
        ev["period"] = period
        assert FH.in_choose(ev["date"]).all()
        out[s] = ev
    if not quiet:
        for typ, nt in note.items():
            print(f"{period} {typ}: weekday dates {nt['candidates']}; early close by the calendar {len(nt['early_close'])} {nt['early_close']}; "
                  f"too few sessions earlier in the week {nt['few_sessions']}; no entry bar 13:30-13:35 on a market {len(nt['no_entry_bar'])} "
                  f"{nt['no_entry_bar']}; under {MIN_BARS} bars 09:30-13:29 {len(nt['thin_morning'])} {nt['thin_morning']}; position in the "
                  f"middle (no trade) {nt['middle']}; TRADES: long {nt['long']}, short {nt['short']} = {nt['long'] + nt['short']} dates", flush=True)
        x = out[SYMS[0]]
        real = x[x["ctrl"] == 0]
        print(f"   rows a market: real {len(real)}, control {len(x) - len(real)}; by year (dates, tgif / tgif_thu): "
              + " ".join(f"{y}:{int((g['type'] == 'tgif').sum())}/{int((g['type'] == 'tgif_thu').sum())}" for y, g in real.groupby(real['date'].dt.year))
              + "; median cost R: " + str({s: round(float(out[s]['cost_a'].median()), 4) for s in SYMS}), flush=True)
    return out


def write() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    parts = {p: build(p) for p in ("early", "late")}
    for s in SYMS:
        ev = pd.concat([parts["early"][s], parts["late"][s]], ignore_index=True)
        ev[["sym"] + CK.COLS + ["session"]].to_parquet(OUT / f"events_{s}.parquet")
        pd.DataFrame({"dow": ev["date"].dt.dayofweek.to_numpy(), "pos": ev["pos"].to_numpy(), "period": ev["period"].to_numpy()}).to_parquet(OUT / f"ctx_{s}.parquet")
    print("written:", OUT)


def table() -> pd.DataFrame:
    import cycle as C
    return C.load_events(folder=OUT)


def _spans() -> None:
    for k, v in SPAN.items():
        G.PERIODS[k] = v


def _se(net: pd.Series, dates) -> tuple[float, int, int]:
    m, n, s, k = G._cl(net, dates)
    return float(np.sqrt((G._infl(m, n, s, k) ** 2).sum())), int(n), len(s)


def power() -> None:
    """Counts and day-clustered standard errors of the net r_a. No mean and no sign is printed."""
    ev = table()
    bp = STOP_PCT * 100
    for typ in TYPES:
        for per in ("choose", "early", "late"):
            a, b = SPAN[per]
            x = ev[(ev["type"] == typ) & (ev["ctrl"] == 0) & (ev["date"] >= a) & (ev["date"] <= b)]
            se, n, days = _se(x["r_a"] - x["cost_a"], x["date"].values)
            print(f"{typ} {per}: n {n} on {days} dates, day-clustered se {se:.4f} R = {se * bp:.2f} bp of the traded price; t 2 needs "
                  f"{2 * se:.4f} R = {2 * se * bp:.1f} bp net; stopped {float((x['exit_a'] == -1).mean()):.0%}; mean cost {float(x['cost_a'].mean()):.4f} R "
                  f"= {float(x['cost_a'].mean()) * bp:.2f} bp")


def _diff(ev: pd.DataFrame, q1: str, q2: str) -> tuple[float, float]:
    """Mean net r_a of q1 minus q2 (real rows, the whole table) and its t, one cluster a date."""
    real = ev[ev["ctrl"] == 0]
    x, y = real.query(q1), real.query(q2)
    nx, ny = x["r_a"] - x["cost_a"], y["r_a"] - y["cost_a"]
    mx, kx, sx, cx = G._cl(nx, x["date"].values)
    my, ky, sy, cy = G._cl(ny, y["date"].values)
    return mx - my, G._t(mx - my, G._infl(mx, kx, sx, cx).sub(G._infl(my, ky, sy, cy), fill_value=0.0))


def decide() -> dict:
    """The batch rule. Run only after cycle.py has scored the batch."""
    _spans()
    ev = table()
    bp = STOP_PCT * 100
    res = {}
    for typ in TYPES:
        for per in ("choose", "early", "late"):
            r = res[(typ, per)] = G.evaluate(ev, f"type == '{typ}'", "r_a", per)
            real = ev[(ev["type"] == typ) & (ev["ctrl"] == 0) & (ev["date"] >= SPAN[per][0]) & (ev["date"] <= SPAN[per][1])]
            print(f"{typ} {per}: n {r['events']} dates {r['days']} net {r['r_net']:+.4f} R = {r['r_net'] * bp:+.2f} bp of the traded price, t {r['t']:+.2f} | "
                  f"coin-flip side {r['r_ctrl']:+.4f} R, difference t {r['t_vs_ctrl']:+.2f} | 2x costs {r['r_2x']:+.4f} | markets {r['mkts_pos']} years {r['yrs_pos']} | "
                  f"$ {r['usd_1k']:,.0f} dd {r['dd_1k']:,.0f} | no stop, before costs {float(real['r_c'].mean()):+.4f} R | stopped {float((real['exit_a'] == -1).mean()):.0%}")
    d, td = _diff(ev, "type == 'tgif'", "type == 'tgif_thu'")
    print(f"tgif minus tgif_thu (pooled, net): {d:+.4f} R = {d * bp:+.2f} bp, t {td:+.2f}")
    p, pl = res[("tgif", "choose")], res[("tgif_thu", "choose")]
    ok = dict(t_at_least_2=p["t"] >= 2.0, early_positive=res[("tgif", "early")]["r_net"] > 0, late_positive=res[("tgif", "late")]["r_net"] > 0,
              twice_costs=p["r_2x"] > 0, two_of_three_markets=int(p["mkts_pos"].split("/")[0]) >= 2, above_placebo=p["r_net"] > pl["r_net"])
    verdict = "SMALL (report only; the coordinator decides on the one shared 2014-15 plus 2016-18 check)" if all(ok.values()) else "NOTHING (closed: no other fifth, hour, day, stop or hold)"
    print("batch rule:", ok, "->", verdict)
    if pl["t"] >= 2.0:
        print("placebo net t is at least 2: the label changes to 'a fade on both days, not TGIF'")
    print("sub-rows (printed after the score; they decide nothing):")
    for typ in TYPES:
        for name, q in (("long", "dir == 1"), ("short", "dir == -1")):
            r = G.evaluate(ev, f"type == '{typ}' and {q}", "r_a", "choose")
            print(f"   {typ} {name}: n {r['events']} dates {r['days']} net {r['r_net']:+.4f} R, t {r['t']:+.2f}")
        for s in SYMS:
            r = G.evaluate(ev[ev["sym"] == s], f"type == '{typ}'", "r_a", "choose")
            print(f"   {typ} {s}: n {r['events']} net {r['r_net']:+.4f} R, t {r['t']:+.2f}")
    return dict(ok=ok, small=all(ok.values()), res={f"{t}|{k}": v for (t, k), v in res.items()}, diff=d, diff_t=td)


if __name__ == "__main__":
    cmd = sys.argv[1:]
    if cmd == ["build"]:
        write()
    elif cmd == ["power"]:
        power()
    elif cmd == ["decide"]:
        import json
        out = decide()
        (Path(__file__).resolve().parent / "results" / "c66_tgif_result.json").write_text(json.dumps(out, indent=1, default=float))
    else:
        sys.exit(__doc__)
