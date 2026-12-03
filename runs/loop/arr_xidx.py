"""Improvement loop, cycle 63 (design log D87): the 15-minute array base (H0065's query) against its own random-level
control on FOREIGN stock-index CFDs, 2019-22. One primary row, off-ledger (cross-market, D48's precedent).

    python3 runs/loop/arr_xidx.py datacheck         # bar counts and the clock, per market and year; applies INCLUSION
    python3 runs/loop/arr_xidx.py build GRXEUR      # events.build unchanged on that market's bars; prints counts only
    python3 runs/loop/arr_xidx.py counts            # rows per market and year, costs; no mean, no sign
    python3 runs/loop/arr_xidx.py power             # counts and standard errors only (no mean, no sign) for the batch
    python3 runs/loop/arr_xidx.py score             # ONCE, after the batch is pushed and the reviewer says go

What is tested. Cycle 62's CFD gate showed that on bid-quote CFD bars the LEVEL of an array touch's result is not the
futures level, but real minus random level is (+0.050 R futures, +0.048 R on SPXUSD / NSXUSD, same years). So the only
thing read here is that gap: do ICT's 15-minute arrays (breaker, inversion gap, gap) do better than a level of the same
height moved 1.5 to 4 heights away, on markets the loop has never built an array table for?

Fixed before any build:
- Markets: GRXEUR, UKXGBP, JPXJPY, FRXEUR, HKXHKD, AUXAUD (HistData bid quotes, New York clock, xmkt_data.py).
  ETXEUR is left out: its file ends 2019-02-01 (23 days of 2019-22).
- Bars 2019-01-01 to 2022-12-31 only (asserted on load). Rows dated 2019-01-10 to 2022-12-30 (cfd_gate's A and Z: ten
  days for the 15m arrays' three-session life to fill). 2016-18 is never built for any market.
- events.build as it stands, only E.load swapped (cfd_gate.build's way): touches 02:00-15:30 New York, limit at the near
  edge, trade B = stop 0.20% of the CFD's own price, target 2R, flat at the day's last bar at or before 15:59 New York.
  Sessions and 15-minute bars are clock-aligned from 18:00 New York as for the futures. Not tuned to any market's hours.
- Query Q_BASE (H0065): type in ('breaker', 'ifvg', 'fvg') and tf == '15m'; outcome r_b; rows with pre == True left
  out (gates.evaluate does that).
- Costs: xmkt.COST_PCT (round trip, % of price, fixed in D48 before any score) as R of the 0.20% stop, in `cost_b`.
  They are the same for a real row and its control INSIDE a market, so a market-matched gap does not depend on them.
- E.TICK / E.PT_USD entries for these markets exist only so events.build runs: the tick moves trade A's stop only
  (not scored; `r_a`, `cost_a` are set to NaN) and PT_USD only feeds the cost columns, which are replaced.
- Statistic (`matched_mkt`, one cluster a trading date, the kept markets pooled), both after costs:
  gap_mk / t_vs_ctrl_mk = real minus the control re-weighted to the real rows' MARKET shares, and
  gap_mm / t_vs_ctrl_mm = real minus the control re-weighted to the real rows' MARKET, time of day and age.
  Reviewer part 8: gates.py pools its control rows and its time cells over markets with no weighting; here costs run
  from 0.04 to 0.125 R by market and a control row exists only when its random level is touched, so the stock pooled
  gap would carry a market-mix term that has nothing to do with arrays. The stock gates.evaluate figures (t_vs_ctrl,
  t_vs_ctrl_m) are printed, not used. Per-market, per-half and per-side gaps use gap_mm.
- This is a SIGNAL CHECK, not an edge (the coordinator's 07:25 UTC terms for cycle 62's check, moved to other
  instruments): other instruments, the SAME years as the discovery sample, so not out of sample in time. HOLDS cannot
  make a candidate or justify a look by itself.

INCLUSION RULE (reviewer part 8, 2026-12-03 07:45 UTC; written and pushed before any table is built): the rule's clock
is New York and Nikkei, Hang Seng and ASX cash are shut for most of 02:00-15:59; cycle 62 showed sparse bars break the
array count. A market STAYS only if its median day of 2019-22 (days with at least one bar in the window) has at least
90% of the window's 840 minutes, that is 756 1-minute bars from 02:00 to 15:59 New York (constants WIN_MIN, KEEP_SHARE;
the reviewer's own example, taken as given). Markets that fail are dropped; the rule's "4 of 6 markets" becomes two
thirds of the markets kept, rounded up; under 3 markets kept = NO TEST. DISCLOSED: before this rule was written the
runner had seen each file's mean bars per clock hour over 2019-22 and its bars per year (counts only, no price read
beyond the first close), so the threshold is the reviewer's and not the runner's.

What differs by construction and is NOT tuned away: bid quotes (a buy limit fills when the bid trades at the level, a
spread early; the same for the control); no volume; minutes with no quote are missing, so an array's life in 1m bars
is longer in clock time on a thin market; HKXHKD stops quoting about 12:00 New York; the Asian markets are traded in
their night session by this clock.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import events as E  # noqa: E402
import gates as G  # noqa: E402
import xmkt as X  # noqa: E402
import xmkt_data as XD  # noqa: E402

SYMS = ("GRXEUR", "UKXGBP", "JPXJPY", "FRXEUR", "HKXHKD", "AUXAUD")
OUT = Path("/mnt/project-files/mentorship/loop/arr_xidx")
BATCH = HERE / "batches" / "c63_arr_xidx.json"
RESULT = HERE / "results" / "c63_arr_xidx_result.json"
PRINT = HERE / "results" / "c63_arr_xidx_print.txt"
LOAD_A, LOAD_Z = "2019-01-01", "2022-12-31"
A, Z = "2019-01-10", "2022-12-30"
PROMOTED = ("breaker", "ifvg", "fvg")
Q_BASE = "type in ('breaker', 'ifvg', 'fvg') and tf == '15m'"
HALVES = {"2019-20": (2019, 2020), "2021-22": (2021, 2022)}
SIDES = {"longs": 1, "shorts": -1}
TICK_PLACEHOLDER, PT_PLACEHOLDER = 0.1, 1.0
WIN_A, WIN_Z, WIN_MIN, KEEP_SHARE, MIN_MKTS = 120, 959, 840, 0.90, 3        # 02:00 to the 15:59 bar, New York
DATACHECK = HERE / "results" / "c63_arr_xidx_datacheck.txt"


def frame(sym: str) -> pd.DataFrame:
    """The market's 1m bars of 2019-22 only. 2016-18 is in the file and is cut here before anything reads it."""
    assert sym in SYMS, sym
    df = pd.read_parquet(XD.OUT / f"{sym}_1min_hd.parquet")[["open", "high", "low", "close"]]
    df = df[(df.index >= pd.Timestamp(LOAD_A, tz=df.index.tz)) & (df.index < pd.Timestamp(LOAD_Z, tz=df.index.tz) + pd.Timedelta(days=1))]
    y = df.index.year
    assert len(df) and ((y >= 2019) & (y <= 2022)).all(), "bars outside 2019-22 loaded"
    return df


def window_days(df: pd.DataFrame) -> pd.Series:
    """1-minute bars from 02:00 to 15:59 New York per calendar day (days with at least one such bar)."""
    mod = df.index.hour * 60 + df.index.minute
    w = df[(mod >= WIN_A) & (mod <= WIN_Z)]
    return w.groupby(w.index.tz_localize(None).normalize()).size()


def stays(per_day: pd.Series) -> bool:
    return float(per_day.median()) >= KEEP_SHARE * WIN_MIN


def kept(frames: dict | None = None) -> list[str]:
    """The markets that pass INCLUSION, in SYMS order. Counts of bars only."""
    return [s for s in SYMS if stays(window_days(frames[s] if frames else frame(s)))]


def datacheck() -> None:
    lines, keep = [f"inclusion: median day of 2019-22 needs {KEEP_SHARE * WIN_MIN:.0f} of {WIN_MIN} bars 02:00-15:59 New York"], []
    for s in SYMS:
        df = frame(s)
        d = window_days(df)
        ok = stays(d)
        keep += [s] if ok else []
        lines.append(f"{s}: {len(df)} bars {df.index[0]} to {df.index[-1]}; window days {len(d)}, median {d.median():.0f} bars "
                     f"({d.median() / WIN_MIN:.1%}), days under 75% of the median {float((d < 0.75 * d.median()).mean()):.1%}: "
                     f"{'STAYS' if ok else 'DROPPED'}")
        for y, g in d.groupby(d.index.year):
            lines.append(f"   {y}: days {len(g)}, median {g.median():.0f} ({g.median() / WIN_MIN:.1%}), under 75% of it {float((g < 0.75 * g.median()).mean()):.1%}")
        days = df.index.tz_localize(None).normalize().nunique()
        h = df.groupby(df.index.hour).size() / days
        lines.append("   mean bars a day by New York hour: " + " ".join(f"{k}:{v:.0f}" for k, v in h.items()))
        # clock: the modal first and last bar of the 02:00-17:00 day in January and in July. Europe changes its clocks
        # within three weeks of New York, so a New York local stamp keeps the same minute; Tokyo and Hong Kong do not
        # change theirs, so their fixed local closes move one hour between the two months on a New York local clock.
        mod = pd.Series(df.index.hour * 60 + df.index.minute, index=df.index)
        day = mod[(mod >= WIN_A) & (mod <= 17 * 60)]
        for mon, name in ((1, "January"), (7, "July")):
            g = day[day.index.month == mon].groupby(day[day.index.month == mon].index.tz_localize(None).normalize())
            f_, l_ = g.min().mode(), g.max().mode()
            hm = lambda m: f"{int(m) // 60:02d}:{int(m) % 60:02d}"   # noqa: E731
            lines.append(f"   {name}: modal first bar {hm(f_.iloc[0])}, modal last bar {hm(l_.iloc[0])}")
    n = len(keep)
    lines.append(f"KEPT {n}: {keep}" + (f"; the markets condition is {-(-2 * n // 3)} of {n}" if n >= MIN_MKTS else "; under 3 markets: NO TEST"))
    text = "\n".join(lines)
    print(text)
    DATACHECK.write_text(text + "\n")


def build_from(sym: str, df1: pd.DataFrame) -> pd.DataFrame:
    """events.build unchanged on `df1`; keeps the 15m promoted rows and replaces the cost columns."""
    real_load, had_t, had_p = E.load, sym in E.TICK, sym in E.PT_USD
    E.load = lambda s, _df=df1: _df
    E.TICK.setdefault(sym, TICK_PLACEHOLDER)
    E.PT_USD.setdefault(sym, PT_PLACEHOLDER)
    try:
        ev = E.build(sym)
    finally:
        E.load = real_load
        if not had_t:
            E.TICK.pop(sym, None)
        if not had_p:
            E.PT_USD.pop(sym, None)
    ev = ev[(ev["tf"] == "15m") & ev["type"].isin(PROMOTED)].reset_index(drop=True)
    ev["r_a"], ev["cost_a"] = np.nan, np.nan                      # trade A is not scored on these markets
    ev["cost_b"] = X.COST_PCT[sym] / 100.0 / E.FIX_PCT            # round trip in % of price, as R of the 0.20% stop
    return ev


def build(sym: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ev = build_from(sym, frame(sym))
    ev.to_parquet(OUT / f"events_{sym}.parquet")
    print(f"{sym}: {len(ev)} 15m promoted rows (real {int((ev['ctrl'] == 0).sum())}, control {int((ev['ctrl'] == 1).sum())}), "
          f"{ev['date'].min().date()} to {ev['date'].max().date()}, cost {ev['cost_b'].iloc[0]:.3f} R", flush=True)


def table(syms=None) -> pd.DataFrame:
    syms = syms or kept()
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in syms], ignore_index=True)
    assert ev["date"].dt.year.between(2019, 2022).all(), "rows outside 2019-22"
    return ev[(ev["date"] >= A) & (ev["date"] <= Z)].reset_index(drop=True)


def counts() -> None:
    ev = table().query(Q_BASE)
    ev = ev[~ev["pre"] & ev["r_b"].notna()]
    c = ev.groupby(["sym", "ctrl", ev["date"].dt.year]).size().unstack(-1)
    print(c.to_string())
    n = ev.groupby(["sym", "ctrl"]).size().unstack()
    print("control rows per real row:", {k: round(float(v), 3) for k, v in (n[1] / n[0]).items()}, "| pooled", round(float(n[1].sum() / n[0].sum()), 3))
    print("dates with a real row:", ev.loc[ev["ctrl"] == 0, "date"].nunique(), "| cost (R):",
          {s: round(X.COST_PCT[s] / 100.0 / E.FIX_PCT, 3) for s in sorted(ev["sym"].unique())})


def _se(ev: pd.DataFrame) -> dict:
    """Standard errors only, by the same day-clustering as the score. No mean and no sign is returned."""
    sel = ev[~ev["pre"] & ev["r_b"].notna()].query(Q_BASE)
    real, ctrl = sel[sel["ctrl"] == 0], sel[sel["ctrl"] == 1]
    net, netc = real["r_b"] - real["cost_b"], ctrl["r_b"] - ctrl["cost_b"]
    m, n, s, k = G._cl(net, real["date"].values)
    mk, mm = matched_mkt(real, ctrl, net, netc, time=False), matched_mkt(real, ctrl, net, netc)
    return dict(real=int(n), control=int(len(ctrl)), dates=int(len(s)), se_net=float(np.sqrt((G._infl(m, n, s, k) ** 2).sum())),
                se_gap=mk["se_mk"], se_gap_mm=mm["se_mm"], cover_mm=mm["cover_mm"])


def power() -> None:
    from statistics import NormalDist
    ev = table()
    p = _se(ev)
    nd = NormalDist()
    pw = lambda eff, se: 1 - nd.cdf(2.0 - eff / se)   # noqa: E731
    print(f"pooled {ev['sym'].nunique()} markets: real {p['real']}, control {p['control']}, dates {p['dates']}, se of net R {p['se_net']:.4f}, "
          f"se of real minus market-matched control (gap_mk) {p['se_gap']:.4f} R = {p['se_gap'] * 20:.2f} bp of the traded price (1 R = 20 bp); "
          f"se of the market-and-time-matched gap (gap_mm) {p['se_gap_mm']:.4f} R = {p['se_gap_mm'] * 20:.2f} bp, cover {p['cover_mm']:.3f}")
    print(f"t 2.0 needs a gap_mk of {2 * p['se_gap']:.4f} R = {40 * p['se_gap']:.2f} bp, a gap_mm of {2 * p['se_gap_mm']:.4f} R = {40 * p['se_gap_mm']:.2f} bp")
    for name, eff in (("the futures gap +0.047 R", 0.047), ("half of it", 0.0235), ("a quarter", 0.01175)):
        print(f"power at {name}: t_vs_ctrl_mk line alone {pw(eff, p['se_gap']):.0%}, t_vs_ctrl_mm line alone {pw(eff, p['se_gap_mm']):.0%}")
    for s in sorted(ev["sym"].unique()):
        q = _se(ev[ev["sym"] == s])
        print(f"  {s}: real {q['real']}, control {q['control']}, dates {q['dates']}, se of the gap {q['se_gap']:.4f} R")


def matched_mkt(real: pd.DataFrame, ctrl: pd.DataFrame, net: pd.Series, netc: pd.Series, time: bool = True) -> dict:
    """gates.matched_control with the MARKET in the cell (reviewer part 8, 2026-12-03 07:45 UTC): a control row stands only
    for real rows of the same market, the same 30-minute bucket of the day and the same age band. gates.py pools the cells
    over markets, which is fine for ES / NQ / YM (same hours) and wrong here (a DAX row at 03:00 New York would be matched
    with Hang Seng control rows). On one market it equals gates.matched_control (tests/test_loop_arr_xidx.py).
    time=False: the cell is the market ONLY (keys end _mk): the control is re-weighted to the real rows' market shares, so
    a different control-to-real ratio or cost by market cannot enter the pooled gap (reviewer part 8, 07:48 UTC)."""
    if not len(real) or not len(ctrl):
        return {}
    k = "mm" if time else "mk"
    code = {s: i for i, s in enumerate(sorted(set(real["sym"]) | set(ctrl["sym"])))}
    cell = lambda d: (d["sym"].map(code).to_numpy() * 100000 + ((d["mod"].to_numpy() // 30) * 10   # noqa: E731
                      + np.digitize(d["age_min"].to_numpy(), G.AGE_EDGES) if time else 0))
    cr, cc = cell(real), cell(ctrl)
    n_c = pd.Series(cc).value_counts()
    keep = np.isin(cr, n_c.index.to_numpy())
    if not keep.any():
        return {}
    n_r = pd.Series(cr[keep]).value_counts()
    n_cov = float(keep.sum())
    use = np.isin(cc, n_r.index.to_numpy())
    w = (n_r.reindex(cc[use]).to_numpy() / n_cov) / n_c.reindex(cc[use]).to_numpy()
    xc = netc.to_numpy()[use]
    m_cell = pd.Series(xc).groupby(cc[use]).transform("mean").to_numpy()
    m_ctrl = float((w * xc).sum())
    xr = net.to_numpy()[keep]
    m_real = float(xr.mean())
    i_r = pd.Series((xr - m_real) / n_cov).groupby(real["date"].values[keep]).sum()
    i_c = pd.Series(w * (xc - m_cell)).groupby(ctrl["date"].values[use]).sum()
    infl = i_r.sub(i_c, fill_value=0.0)
    return {f"r_real_{k}": m_real, f"r_ctrl_{k}": m_ctrl, f"gap_{k}": m_real - m_ctrl, f"t_vs_ctrl_{k}": G._t(m_real - m_ctrl, infl),
            f"cover_{k}": float(keep.mean()), f"se_{k}": float(np.sqrt((infl ** 2).sum()))}


def evalx(ev: pd.DataFrame) -> dict:
    """gates.evaluate unchanged (its 'discovery' period is 2019-22), plus the market-matched control beside it."""
    res = G.evaluate(ev, Q_BASE, "r_b", "discovery")
    a, b = G.PERIODS["discovery"]
    sel = ev[(ev["date"] >= a) & (ev["date"] <= b) & ~ev["pre"] & ev["r_b"].notna()].query(Q_BASE)
    real, ctrl = sel[sel["ctrl"] == 0], sel[sel["ctrl"] == 1]
    net, netc = real["r_b"] - real["cost_b"], ctrl["r_b"] - ctrl["cost_b"]
    res.update(matched_mkt(real, ctrl, net, netc))
    res.update(matched_mkt(real, ctrl, net, netc, time=False))
    res["gap"] = res["r_net"] - res["r_ctrl"]
    res["gap_m"] = res["r_net"] - res["r_ctrl_m"] if "r_ctrl_m" in res else float("nan")      # the stock pooled cells, printed only
    return res


def score_table(ev: pd.DataFrame) -> dict:
    """The primary row, and the same figures per market, per half and per side."""
    sub = {s: evalx(ev[ev["sym"] == s]) for s in sorted(ev["sym"].unique())}
    for h, (y0, y1) in HALVES.items():
        sub[h] = evalx(ev[ev["date"].dt.year.between(y0, y1)])
    for name, d in SIDES.items():
        sub[name] = evalx(ev[ev["dir"] == d])
    return dict(primary=evalx(ev), sub=sub)


def verdict(out: dict, rule: dict) -> dict:
    p, sub = out["primary"], out["sub"]
    mk = [s for s in sub if s not in HALVES and s not in SIDES]
    mk_pos = sum(sub[s]["gap_mm"] > 0 for s in mk)
    halves_pos = all(sub[h]["gap_mm"] > 0 for h in HALVES)
    c = {"t_vs_ctrl_mk": p["t_vs_ctrl_mk"] >= rule["t_ctl_min"], "t_vs_ctrl_mm": p["t_vs_ctrl_mm"] >= rule["t_ctl_min"],
         "size": p["gap_mk"] >= rule["gap_min"] and p["gap_mm"] >= rule["gap_min"],
         "markets": mk_pos >= rule["mkts_min"], "halves": bool(halves_pos)}
    if all(c.values()):
        concept = "HOLDS"
    elif p["gap_mk"] <= 0 or p["t_vs_ctrl_mk"] < rule["t_fail_below"]:
        concept = "DOES NOT HOLD"
    else:
        concept = "INCONCLUSIVE (treated as not holding)"
    mk_net = sum(sub[s]["r_net"] > 0 for s in mk)
    t = {"net": p["r_net"] > 0 and p["t"] >= rule["t_min"], "2x": p["r_2x"] > 0, "markets_net": mk_net >= rule["mkts_min"]}
    tradeable = concept == "HOLDS" and all(t.values())
    return dict(concept=concept, concept_checks=c, markets_gap_pos=f"{mk_pos}/{len(mk)}",
                mean_market_gap_mm=float(np.mean([sub[s]["gap_mm"] for s in mk])), tradeable=bool(tradeable),
                tradeable_checks=t, markets_net_pos=f"{mk_net}/{len(mk)}")


def committed(path: Path) -> bool:
    """True when the batch and this module are in git, unchanged, and their last commits are on a remote branch."""
    git = lambda *a: subprocess.run(["git", "-C", str(HERE), *a], capture_output=True, text=True)   # noqa: E731
    for p in (path, Path(__file__).resolve()):
        if git("ls-files", "--error-unmatch", str(p)).returncode != 0 or git("status", "--porcelain", "--", str(p)).stdout.strip():
            return False
        sha = git("log", "-1", "--format=%H", "--", str(p)).stdout.strip()
        if not sha or not git("branch", "-r", "--contains", sha).stdout.strip():
            return False
    return True


def score() -> None:
    if not committed(BATCH):
        sys.exit(f"{BATCH} or arr_xidx.py is not committed and pushed as it stands")
    if RESULT.exists():
        sys.exit(f"{RESULT} exists: this row is scored once")
    batch = json.loads(BATCH.read_text())
    out = score_table(table())
    v = verdict(out, batch["rule"])
    lines = []
    nan = float("nan")
    f = lambda d: (f"n {d['events']}, dates {d['days']}, net {d['r_net']:+.4f} R, t {d['t']:+.2f}, market-matched control {d.get('r_ctrl_mk', nan):+.4f}, "   # noqa: E731
                   f"gap_mk {d.get('gap_mk', nan):+.4f} (t {d.get('t_vs_ctrl_mk', nan):+.2f}), market-and-time-matched control {d.get('r_ctrl_mm', nan):+.4f}, "
                   f"gap_mm {d.get('gap_mm', nan):+.4f} (t {d.get('t_vs_ctrl_mm', nan):+.2f}, cover {d.get('cover_mm', nan):.2f}), "
                   f"stock unweighted control {d['r_ctrl']:+.4f}, gap {d['gap']:+.4f} (t {d['t_vs_ctrl']:+.2f}), "
                   f"stock pooled-cell gap {d['gap_m']:+.4f} (t {d.get('t_vs_ctrl_m', nan):+.2f}), 2x {d['r_2x']:+.4f}, "
                   f"mk {d['mkts_pos']}, yr {d['yrs_pos']}, ${d['usd_1k']:,.0f}, dd ${d['dd_1k']:,.0f}")
    P = out["primary"]
    lines.append(f"PRIMARY {len([k for k in out['sub'] if k not in HALVES and k not in SIDES])} markets pooled: " + f(P))
    lines.append(f"   in bp of the traded price (1 R = 20 bp): gap_mk {P['gap_mk'] * 20:+.2f}, gap_mm {P['gap_mm'] * 20:+.2f}; "
                 f"mean of the per-market matched gaps {v['mean_market_gap_mm']:+.4f} R")
    for s, d in out["sub"].items():
        lines.append(f"   {s}: " + f(d))
    lines.append(f"SIGNAL CHECK (arrays against random levels; not an edge): {v['concept']}  checks {v['concept_checks']}  markets with a positive matched gap {v['markets_gap_pos']}")
    lines.append(f"TRADEABLE after costs (expected NO): {'YES' if v['tradeable'] else 'NO'}  checks {v['tradeable_checks']}  markets positive net {v['markets_net_pos']}")
    text = "\n".join(lines)
    print(text)
    PRINT.write_text(text + "\n")
    RESULT.write_text(json.dumps(dict(batch=BATCH.name, rows=out, verdict=v), indent=1, default=float))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "datacheck":
        datacheck()
    elif cmd == "build":
        ks = kept()
        assert len(ks) >= MIN_MKTS, f"only {ks} pass INCLUSION: no test"
        for s_ in sys.argv[2:] or ks:
            assert s_ in ks, f"{s_} did not pass INCLUSION"
            build(s_)
    elif cmd == "counts":
        counts()
    elif cmd == "power":
        power()
    elif cmd == "score":
        score()
    else:
        sys.exit(__doc__)
