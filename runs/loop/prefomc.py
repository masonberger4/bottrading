"""Improvement loop, confirmatory track rule 2 of 5 (coordinator D80 / D85; design log D86, cycle 62): the pre-FOMC drift.

Published rule (Lucca and Moench 2015, "The pre-FOMC announcement drift"): the S&P 500 rose about 49 bp in the 24 hours
before scheduled FOMC statements, 2 pm to 2 pm, September 1994 to March 2011. Later reports (the reviewer checked the
sources, 2026-12-03): after 2011 about 40 bp on press-conference days and none on the others (4 of 8 meetings a year had
one, 2011-18); Kurov, Wolfe and Gilbert 2021 (to December 2019): gone without a press conference, weaker with one since
2016. Since 2019 every meeting has a press conference. Never read in this project: cycle 27 (release reactions), cycle 29
(news-day array rules) and the news_big layer are other families (reviewer part 8).

    python3 runs/loop/prefomc.py build        # table `prefomc` (2019-22, futures); prints counts only
    python3 runs/loop/prefomc.py build early  # table `prefomc_early` (2010-15, HistData CFDs): ONLY after the CFD gate and the reviewer's go
    python3 runs/loop/prefomc.py power        # counts and day-clustered standard errors, no mean, no sign
    python3 runs/loop/prefomc.py wgate [thin] # WINDOW GATE for the 2010-15 leg (below); prints a correlation and a difference only
    python3 runs/loop/prefomc.py count        # how many of the 2010-15 decision dates have both CFD bars (a count, no price)
    python3 runs/loop/prefomc.py decide       # after cycle.py has scored the batch: the batch rule, both periods in one print

Definitions (New York time):
- session list of a period: calendar dates with at least 150 one-minute bars 09:30-15:59 on every market of the period;
  for the futures the short sessions traded ON an exchange holiday are left out (the day after a holiday_eve row).
- trade for two consecutive sessions (p, d): long each market at the OPEN of p's first bar from 14:00 (14:00-15:59),
  flat at the CLOSE of d's last bar at or before 12:25 (09:30-12:25). One window for every date in both periods: it ends
  before every statement time used in these years (12:30, 14:00, 14:15), so no per-meeting table is needed. It is
  SHORTER than the published 2 pm to 2 pm window, so the published size is an upper bound.
- stop: 1.0 x the market's mean 09:30-15:59 range of the 20 sessions before p; no target (swing.sim_multi). The same
  $1k risk on every trade.
- types: `pre`  d is a SCHEDULED decision date (2019-22: macro_risk_dates.csv tag fomc, not fomc_unscheduled;
                2010-15: fomc_dates_2010_2015.csv, read from the Fed's fomchistorical pages).
         `pre_m5` placebo: d is the session five sessions before a scheduled decision date.
- control rows (ctrl = 1) of a type: the SAME trade on every other pair of sessions, so t_vs_ctrl is "better than the
  same 14:00 to 12:25 hold on the other dates", one cluster a date (date = d).
- costs: futures $5 a side as R of the risk. 2010-15 CFD rows: cost_a holds ONE times the futures model in bp of price
  (FUT_BP, the 2019-22 mean of $10 / point value / price); `decide` scores them at 2x (base) and prints 1x and 3x.
- columns (clock.COLS): r_a = the trade. r_b = the same with a 2R target (gate 0 only). r_c = the window with no stop.
  r_d = 0. r_n = r_a. age_min = calendar days from p to d. Only r_a is scored.
WINDOW GATE for the 2010-15 leg (reviewer part 8, 2026-12-03 07:31 UTC; the array gate of cfd_gate.py failed, and this leg
is a 22-hour window, not a touch). Tolerance WTOL, written and pushed before any CFD pre-FOMC table is built:
the same table is built on the 2019-22 CFD bars (SPXUSD as ES, NSXUSD as NQ) and compared with the futures table's ES
and NQ rows, one number a date (the mean r_a of the two markets), ALL pairs pooled, decision dates not separated:
correlation at least 0.98, and the mean of (CFD - futures) within 0.0075 R AND within 1.0 bp (each date's difference
times that date's CFD risk in bp). It prints only counts, the correlation and the difference: never a level. It is run
again with SPXUSD thinned to its 2012-13 pattern (cfd_gate.thin, seed 62), same tolerance; both must pass. If the
window gate fails, the 2010-15 leg is dropped, the batch rule's "2010-15 positive" condition falls away and nothing
else changes.
Missing bars on CFD tables (overlap, thin, early), fixed here first: the entry bar is the first bar from 14:00 and must
be at most 5 minutes late (14:00-14:05); the exit bar is the last bar at or before 12:25 and must be at most 5 minutes
old (12:20-12:25); otherwise the pair is dropped on every market. `count` prints how many of the 2010-15 decision
dates that drops.

2019-22 table: d from 2019-01-01 to 2022-12-31, bars from 2018-11-01 for the 20-session range only. Nothing from 2016-18
or 2023 on is loaded for a trade. 2010-15 table: bars 2010-11-14 to 2015-12-31, markets SPXUSD (as ES) and NSXUSD (as NQ).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import clock as CK  # noqa: E402
import swing as SW  # noqa: E402
import gates as G  # noqa: E402

OUT = E.OUT.parent / "prefomc"
OUT_E = E.OUT.parent / "prefomc_early"
SYMS = ("ES", "NQ", "YM")
EARLY = {"ES": "SPXUSD", "NQ": "NSXUSD"}
T_IN, T_IN_LAST, T_OUT_FIRST, T_OUT = 840, 959, 570, 745
STOP_K, RANGE_N, MIN_BARS, PLACEBO_BACK = 1.0, 20, 150, 5
FUT_BP = {"ES": 0.456, "NQ": 0.346}       # 2019-22 mean round-trip cost in bp of the (adjusted) futures price, from the stored 15m rows
MACRO = E.ROOT / "data" / "mentorship" / "macro_risk_dates.csv"
FOMC_EARLY = E.ROOT / "data" / "mentorship" / "fomc_dates_2010_2015.csv"
PERIOD = {"late": ("2019-01-01", "2022-12-31"), "early": ("2010-01-01", "2015-12-31")}
WTOL = {"corr_min": 0.98, "diff_R": 0.0075, "diff_bp": 1.0}
CFD_SLACK = 5                             # minutes: CFD entry bar 14:00-14:05, exit bar 12:20-12:25


def _per(which: str) -> str:
    return "early" if which == "early" else "late"        # overlap / thin = CFD bars of 2019-22


def decision_dates(which: str) -> list[pd.Timestamp]:
    if which == "late":
        m = pd.read_csv(MACRO, comment="#", parse_dates=["date"])
        d = m.loc[m["tag"] == "fomc", "date"]
    else:
        d = pd.read_csv(FOMC_EARLY, comment="#", parse_dates=["date"])["date"]
    a, b = PERIOD[which]
    return sorted(set(d[(d >= a) & (d <= b)]))


def load(which: str) -> dict[str, pd.DataFrame]:
    if which == "late":
        out = {}
        for s in SYMS:
            df = E.load(s)
            out[s] = df[(df.index >= pd.Timestamp("2018-11-01", tz=df.index.tz)) & (df.index < pd.Timestamp("2023-01-01", tz=df.index.tz))]
        return out
    import fut_data_long as FL
    if which == "early":
        return {s: FL.load(c)[["open", "high", "low", "close"]] for s, c in EARLY.items()}
    out = {s: FL.load_overlap(c)[["open", "high", "low", "close"]] for s, c in EARLY.items()}
    if which == "thin":
        import cfd_gate as CG
        out["ES"] = CG.thin(out["ES"])
    return out


def sessions(df1: pd.DataFrame, slack: int | None = None) -> pd.DataFrame:
    """One row a calendar date: regular-session bar count and range, the entry bar (first from 14:00) and the exit bar
    (last at or before 12:25)."""
    idx = df1.index
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values
    pos = np.arange(len(idx))
    rth = (mod >= 570) & (mod <= 959)
    f = pd.DataFrame({"cal": cal[rth], "pos": pos[rth], "mod": mod[rth], "h": df1["high"].to_numpy(float)[rth], "l": df1["low"].to_numpy(float)[rth]})
    g = f.groupby("cal")
    s = pd.DataFrame({"n": g.size(), "rng": g["h"].max() - g["l"].min()})
    in_last, out_first = (T_IN_LAST, T_OUT_FIRST) if slack is None else (T_IN + slack, T_OUT - slack)
    s["k_in"] = f[(f["mod"] >= T_IN) & (f["mod"] <= in_last)].groupby("cal")["pos"].first()
    s["k_out"] = f[(f["mod"] >= out_first) & (f["mod"] <= T_OUT)].groupby("cal")["pos"].last()
    return s[s["n"] >= MIN_BARS]


def build(which: str = "late", bars: dict[str, pd.DataFrame] | None = None, fomc: list | None = None, eves: list | None = None) -> dict[str, pd.DataFrame]:
    bars = bars or load(which)
    syms = list(bars)
    fomc = set(fomc if fomc is not None else decision_dates(_per(which)))
    S = {s: sessions(bars[s], None if which == "late" else CFD_SLACK) for s in syms}
    days = S[syms[0]].index
    for s in syms[1:]:
        days = days.intersection(S[s].index)
    if which != "early":
        if eves is None:
            m = pd.read_csv(MACRO, comment="#", parse_dates=["date"])
            eves = list(m.loc[m["tag"] == "holiday_eve", "date"])
        days = days.difference(pd.DatetimeIndex([e + pd.offsets.BDay(1) for e in eves]))
    days = days.sort_values()
    pos = {d: i for i, d in enumerate(days)}
    placebo = {days[pos[d] - PLACEBO_BACK] for d in fomc if d in pos and pos[d] >= PLACEBO_BACK}
    a, b = (pd.Timestamp(x) for x in PERIOD[_per(which)])
    ok = np.ones(len(days), bool)                                   # a pair needs its entry and exit bar on every market
    for s in syms:
        ss = S[s].loc[days]
        ok &= ss["k_in"].shift(1).notna().to_numpy() & ss["k_out"].notna().to_numpy()
    out, no_bar = {}, 0
    for sym in syms:
        df1, ss = bars[sym], S[sym].loc[days]
        o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        mean_rng = ss["rng"].rolling(RANGE_N).mean().shift(1)       # the 20 sessions before p, read at p's index
        rows = []
        for j in range(RANGE_N + 1, len(days)):
            d, p = days[j], days[j - 1]
            if not (a <= d <= b):
                continue
            if not ok[j]:
                no_bar += sym == syms[0]
                continue
            e, end = int(ss["k_in"].iloc[j - 1]), int(ss["k_out"].iloc[j])
            entry, risk = o[e], STOP_K * float(mean_rng.iloc[j - 1])
            stop = entry - risk
            ra, xa, na, _ = SW.sim_multi(o, h, l, c, e, end, entry, stop, np.inf, 1)
            rb, xb, nb, _ = SW.sim_multi(o, h, l, c, e, end, entry, stop, entry + 2 * risk, 1)
            rc = (c[end] - entry) / risk
            cost = (2 * E.SIDE_USD / E.PT_USD[sym] if which == "late" else FUT_BP[sym] / 1e4 * entry) / risk
            for typ, took in (("pre", d in fomc), ("pre_m5", d in placebo)):
                rows.append((j, 0 if took else 1, typ, "fomc", 1, df1.index[e], d, T_IN, entry, entry, entry, 0.0, int((d - p).days), False,
                             risk / entry * 100, ra, xa, na, cost, rb, xb, nb, cost, 0.0, 0.0, 0.0, rc, 0.0, ra))
        ev = pd.DataFrame(rows, columns=CK.COLS)
        ev.insert(0, "sym", sym)
        ev["date"] = pd.to_datetime(ev["date"])
        ev["session"] = "pm"
        out[sym] = ev
    x = out[syms[0]]
    real = x[(x["type"] == "pre") & (x["ctrl"] == 0)]
    missing = sorted(str(d.date()) for d in fomc if a <= d <= b and d not in set(real["date"]))
    print(f"{which}: sessions {len(days)}, pairs with a trade {x['date'].nunique()} ({x['date'].min().date()} to {x['date'].max().date()}); pairs "
          f"dropped for a missing entry or exit bar {no_bar}; real rows a market:", x[x["ctrl"] == 0].groupby("type").size().to_dict(),
          "; scheduled decision dates with no trade:", missing, "; median risk % of price:",
          {s: round(float(out[s]["risk_a_pct"].median()), 2) for s in syms}, "; median cost R:",
          {s: round(float(out[s]["cost_a"].median()), 4) for s in syms}, flush=True)
    print("   decision dates traded:", " ".join(str(d.date()) for d in sorted(real["date"])), flush=True)
    return out


def wgate(which: str = "overlap") -> None:
    """The window gate: correlation and mean difference of the per-date r_a, CFD against futures, all pairs. No level."""
    fut = table("late")
    fut = fut[(fut["type"] == "pre") & fut["sym"].isin(list(EARLY))]
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):                  # build prints counts and the decision dates: not needed here
        cfd = pd.concat(build(which).values(), ignore_index=True)
    cfd = cfd[cfd["type"] == "pre"]
    a = fut.groupby("date").agg(r_f=("r_a", "mean"), k=("r_a", "size"))
    b = cfd.groupby("date").agg(r_c=("r_a", "mean"), k2=("r_a", "size"), bp=("risk_a_pct", "mean"))
    j = a[a["k"] == 2].join(b[b["k2"] == 2], how="inner")
    d = j["r_c"] - j["r_f"]
    corr, d_r, d_bp = float(np.corrcoef(j["r_f"], j["r_c"])[0, 1]), float(d.mean()), float((d * j["bp"] * 100).mean())
    ok = corr >= WTOL["corr_min"] and abs(d_r) <= WTOL["diff_R"] and abs(d_bp) <= WTOL["diff_bp"]
    print(f"window gate ({which}): futures dates {len(a)}, CFD dates {len(b)}, shared {len(j)}; correlation {corr:.4f} (at least {WTOL['corr_min']}); "
          f"mean CFD - futures {d_r:+.4f} R (within {WTOL['diff_R']}), {d_bp:+.2f} bp (within {WTOL['diff_bp']}): {'PASS' if ok else 'FAIL'}")


def count_early() -> None:
    """How many 2010-15 scheduled decision dates have the entry and the exit bar on both CFD markets. Bars only, no price."""
    bars = load("early")
    S = {s: sessions(bars[s], CFD_SLACK) for s in bars}
    days = S["ES"].index.intersection(S["NQ"].index).sort_values()
    ok = np.ones(len(days), bool)
    for s in S:
        ss = S[s].loc[days]
        ok &= ss["k_in"].shift(1).notna().to_numpy() & ss["k_out"].notna().to_numpy()
    ok[:RANGE_N + 1] = False
    good = set(days[ok])
    f = decision_dates("early")
    inside = [d for d in f if d >= days[0]]
    print(f"2010-15: scheduled decision dates {len(f)}, on or after the first CFD session {len(inside)}, with a trade {sum(d in good for d in inside)}, "
          f"dropped {sum(d not in good for d in inside)}")


def table(which: str = "late") -> pd.DataFrame:
    folder, syms = (OUT, SYMS) if which == "late" else (OUT_E, tuple(EARLY))
    ev = pd.concat([pd.read_parquet(folder / f"events_{s}.parquet") for s in syms], ignore_index=True)
    ev["year"] = ev["date"].dt.year
    return ev


def _se(net: pd.Series, dates) -> tuple[float, int, int]:
    m, n, s, k = G._cl(net, dates)
    return float(np.sqrt((G._infl(m, n, s, k) ** 2).sum())), int(n), len(s)


def power(which: str = "late"):
    ev = table(which)
    mult = 1.0 if which == "late" else 2.0
    for typ in ("pre", "pre_m5"):
        x = ev[(ev["type"] == typ) & (ev["ctrl"] == 0)]
        se, n, days = _se(x["r_a"] - mult * x["cost_a"], x["date"].values)
        bp = float(x["risk_a_pct"].mean()) * 100
        print(f"{which} {typ}: n {n} on {days} dates, day-clustered se {se:.4f} R (1 R is about {bp:.0f} bp of price, so se {se * bp:.1f} bp); "
              f"t 2 needs {2 * se:.3f} R = {2 * se * bp:.1f} bp net; stopped {float((x['exit_a'] == -1).mean()):.0%}; "
              f"mean cost {mult * float(x['cost_a'].mean()):.4f} R")


def _line(ev: pd.DataFrame, typ: str, period: str, mult: float = 1.0) -> dict:
    x = ev.copy()
    x["cost_a"] = x["cost_a"] * mult
    r = G.evaluate(x, f"type == '{typ}'", "r_a", period)
    real = x[(x["type"] == typ) & (x["ctrl"] == 0)]
    r["bp"] = float(real["risk_a_pct"].mean()) * 100
    r["nostop"] = float(real["r_c"].mean())
    return r


def decide():
    """The batch rule. Run only after cycle.py has scored the batch; both periods are printed in this one command."""
    G.PERIODS["early"] = PERIOD["early"]
    late = table("late")
    early = table("early") if (OUT_E / "events_ES.parquet").exists() else None     # None: the window gate failed, the leg was dropped
    res = {}
    for typ in ("pre", "pre_m5"):
        r = res[typ] = _line(late, typ, "discovery")
        print(f"2019-22 {typ}: n {r['events']} dates {r['days']} net {r['r_net']:+.4f} R ({r['r_net'] * r['bp']:+.1f} bp of the adjusted price) t {r['t']:+.2f} | other dates "
              f"{r['r_ctrl']:+.4f} R, difference t {r['t_vs_ctrl']:+.2f} | 2x costs {r['r_2x']:+.4f} | markets {r['mkts_pos']} years {r['yrs_pos']} | "
              f"$ {r['usd_1k']:,.0f} dd {r['dd_1k']:,.0f} | with no stop {r['nostop']:+.4f} R before costs")
    e = {}
    for typ in (("pre", "pre_m5") if early is not None else ()):
        for mult in (1.0, 2.0, 3.0):
            r = e[(typ, mult)] = _line(early, typ, "early", mult)
            if mult == 2.0:
                print(f"2010-15 {typ} (CFD, cost 2x): n {r['events']} dates {r['days']} net {r['r_net']:+.4f} R ({r['r_net'] * r['bp']:+.1f} bp of the adjusted price) t {r['t']:+.2f} | "
                      f"other dates {r['r_ctrl']:+.4f} R, difference t {r['t_vs_ctrl']:+.2f} | markets {r['mkts_pos']} years {r['yrs_pos']} | "
                      f"$ {r['usd_1k']:,.0f} dd {r['dd_1k']:,.0f} | with no stop {r['nostop']:+.4f} R before costs")
        print(f"   2010-15 {typ} net at 1x / 2x / 3x costs: {e[(typ, 1.0)]['r_net']:+.4f} / {e[(typ, 2.0)]['r_net']:+.4f} / {e[(typ, 3.0)]['r_net']:+.4f} R")
    p = res["pre"]
    ok = dict(t_zero=p["t"] >= 2.0, t_control=p["t_vs_ctrl"] >= 2.0, twice_costs=p["r_2x"] > 0)
    if early is not None:
        ok["early_positive_at_2x"] = e[("pre", 2.0)]["r_net"] > 0
    else:
        print("2010-15 leg: not built (the window gate failed; batch c62_prefomc.json), so the batch rule has three conditions")
    print("batch rule:", ok, "->", "CONFIRMED on 2019-22 (report to the coordinator; a 2016-18 repeat is its decision)" if all(ok.values()) else "NOT confirmed")


if __name__ == "__main__":
    cmd = sys.argv[1:]
    if cmd[:1] == ["build"]:
        which = "early" if cmd[1:2] == ["early"] else "late"
        folder = OUT_E if which == "early" else OUT
        folder.mkdir(parents=True, exist_ok=True)
        for s, ev in build(which).items():
            ev.to_parquet(folder / f"events_{s}.parquet")
            pd.DataFrame({"dow": ev["date"].dt.dayofweek.to_numpy()}).to_parquet(folder / f"ctx_{s}.parquet")   # cycle.py wants a context file
    elif cmd[:1] == ["power"]:
        power("early" if cmd[1:2] == ["early"] else "late")
    elif cmd[:1] == ["wgate"]:
        wgate("thin" if cmd[1:2] == ["thin"] else "overlap")
    elif cmd == ["count"]:
        count_early()
    elif cmd == ["decide"]:
        decide()
    else:
        sys.exit(__doc__)
