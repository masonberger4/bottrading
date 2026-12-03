"""Improvement loop, cycle 65 (design log D90): the 15-minute array base (H0065's query) against its own random-level
control on ES / NQ / YM in FRESH YEARS, 2010-09 to 2013 (the true futures bought 2026-12-03). One primary row, off-ledger.

    python3 runs/loop/arr_hist.py stored_check ES   # no adj column: the changed events.build equals the stored 2019-22 rows
    python3 runs/loop/arr_hist.py build ES     # events.build on the 2010-13 bars (through fut_hist); prints row counts only
    python3 runs/loop/arr_hist.py counts       # rows per market and year, costs; no mean, no sign
    python3 runs/loop/arr_hist.py power        # counts and standard errors only (no mean, no sign) for the batch
    python3 runs/loop/arr_hist.py score        # ONCE, after the batch is pushed and the reviewer says go

What is tested. H0065 (ES / NQ / YM 2019-22): real 15-minute arrays (breaker, inversion gap, gap) did +0.047 R better than
the same array moved 1.5 to 4 heights to a price with no array, t 4.2. It did not carry to five foreign index CFDs in the
same years (cycle 63). The question here is the one cycle 63 could not ask: the SAME markets in OTHER years.

Fixed before any build:
- Bars: `fut_hist.load_full(sym, "early")` only (2010-09-01..2013-12-31; the loader refuses 2014-18 and 2023 on), under
  D89 rule 5 (`rule5`): bars from 18:00 to 16:14 New York only and no session dated on a NYSE holiday. Rows
  dated 2010-09-10 to 2013-12-31 (ten days for the 15m arrays' three-session life to fill, as cfd_gate and cycle 63).
- events.build with the D89 change only: the frame carries `adj`, so every percent quantity is of the TRADED price
  (stop 0.20% of the traded entry price, so 1 R = 20 bp of the traded price; the control's 0.02% minimum shift; height_pct).
  Levels, fills and point differences stay on the back-adjusted series. First touch 02:00-15:30 New York, limit at the
  near edge, target 2R, flat at the day's last bar at or before 15:59 New York (inside the hours both periods have).
- Query Q_BASE (H0065): type in ('breaker', 'ifvg', 'fvg') and tf == '15m'; outcome r_b; rows with pre == True left out.
- Costs: events.build's cost_b = $10 a round trip / (point value x 0.20% of the traded entry price), by row. About
  0.06-0.12 R here against 0.02-0.04 R in 2019-22, and it differs by market (NQ highest).
- Statistic (cycle 63's `arr_xidx.matched_mkt`, one cluster a trading date, three markets pooled), both after costs:
  gap_mk / t_vs_ctrl_mk = real minus the control re-weighted to the real rows' MARKET shares, and
  gap_mm / t_vs_ctrl_mm = real minus the control re-weighted to the real rows' MARKET, time of day and age.
  The market is in the cell because costs in R now differ by market; a real row and its control pay the same cost inside
  a market, so the market-matched gap does not depend on costs. The stock gates.evaluate figures (t_vs_ctrl,
  t_vs_ctrl_m; the ledger's own for H0065) are printed and decide nothing.
- NOT pooled with 2019-22: the stored 2019-22 table takes its stop as 0.20% of the back-adjusted price (0.24-0.30% of the
  traded price), so its +0.047 R is a reference size only. 2010-13 stands alone.
- Pass rule (`RULE`, cycle 63's with 2 of 3 markets): HOLDS only if t_vs_ctrl_mk >= 2.0 and t_vs_ctrl_mm >= 2.0 and both
  gaps >= 0.0235 R (half the reference gap) and gap_mm positive on at least 2 of the 3 markets and in 2010-09..2011 and in
  2012-13. DOES NOT HOLD if gap_mk <= 0 or t_vs_ctrl_mk < 1.0. Anything between is INCONCLUSIVE and ends the same way.
  ONE score. No second stop, hour, array type or subset on 2010-13 whatever it says (reviewer part 9, condition e).
  No score at all if the power line (counts and standard errors) gives under 50% at +0.047 R on either t line.
- This is a SIGNAL CHECK IN FRESH YEARS, not an edge: after costs of about 0.08 R the plain touch trade is expected to
  lose. HOLDS cannot make a candidate or justify a look by itself.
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
import arr_xidx as AX  # noqa: E402
import events as E  # noqa: E402
import fut_hist as FH  # noqa: E402
import fut_power3 as FP  # noqa: E402
import gates as G  # noqa: E402

SYMS = FH.SYMS
OUT = Path("/mnt/project-files/mentorship/loop/arr_hist")
BATCH = HERE / "batches" / "c65_arr_hist.json"
RESULT = HERE / "results" / "c65_arr_hist_result.json"
PRINT = HERE / "results" / "c65_arr_hist_print.txt"
A, Z = "2010-09-10", "2013-12-31"
PROMOTED = ("breaker", "ifvg", "fvg")
Q_BASE = AX.Q_BASE
assert Q_BASE == "type in ('breaker', 'ifvg', 'fvg') and tf == '15m'"
HALVES = {"2010-09..2011": (2010, 2011), "2012-13": (2012, 2013)}
SIDES = {"longs": 1, "shorts": -1}
REF_GAP = 0.047                                 # H0065 on 2019-22 (stop 0.20% of the adjusted price): a reference size only
# THE RULE, written before the build (reviewer part 9, 2026-12-03 08:57 UTC). The size line is half the reference gap in R;
# 1 R here is 20 bp of the traded price against 24-30 bp in the reference, so in bp the line is lower here (0.47 bp
# against 0.56-0.71 bp), which makes HOLDS a little easier on size and no easier on the t lines.
RULE = {"t_ctl_min": 2.0, "gap_min": 0.0235, "mkts_min": 2, "t_fail_below": 1.0, "t_min": 2.0}
MIN_POWER = 0.50                                # under 50% power at REF_GAP on either t line: no score


def rule5(df: pd.DataFrame) -> pd.DataFrame:
    """D89 rule 5: only bars from 18:00 to 16:14 New York, and no bar of a session dated on a NYSE holiday (the session
    that opens at 18:00 the evening before it). The evening hours and the holiday sessions differ between the periods."""
    mod = np.asarray(df.index.hour * 60 + df.index.minute)
    sess = pd.DatetimeIndex(E.trade_date(df.index))
    hol = pd.DatetimeIndex([h for y in sorted(set(sess.year)) for h in FP.nyse_holidays(int(y))])
    return df[((mod >= 1080) | (mod < 975)) & ~sess.isin(hol)]


def frame(sym: str) -> pd.DataFrame:
    """The market's 1m bars of 2010-09..2013 with `adj`, through the loader (it raises on any sealed bar), under rule 5."""
    df = rule5(FH.load_full(sym, "early")[["open", "high", "low", "close", "adj"]])
    assert len(df) and df.index.year.max() <= 2013 and FH.in_choose(df.index).all()
    return df


def stored_check(sym: str) -> None:
    """Reviewer part 9, condition (c): with no `adj` column the changed events.build gives the stored table again. The
    stored tables were built on the engine's whole file, so this builds on it the same way and compares the rows dated
    2019-22, column by column. Prints equal / not equal and counts only."""
    fresh = E.build(sym)
    stored = pd.read_parquet(E.OUT / f"events_{sym}.parquet")
    cut = lambda d: d[(d["date"] >= "2019-01-01") & (d["date"] <= "2022-12-31")].reset_index(drop=True)   # noqa: E731
    a, b = cut(fresh), cut(stored)
    print(f"{sym}: rows dated 2019-22 fresh {len(a)}, stored {len(b)}; columns equal: {list(a.columns) == list(b.columns)}")
    bad = []
    if len(a) == len(b):
        for c in b.columns:
            x, y = a[c], b[c]
            same = bool(np.allclose(x.to_numpy(float), y.to_numpy(float), rtol=0, atol=0, equal_nan=True)) if x.dtype.kind == "f" else bool((x.astype(str) == y.astype(str)).all())
            bad += [] if same else [c]
    print(f"{sym}: STORED == FRESH: {len(a) == len(b) and not bad}; columns that differ: {bad}")


def build_from(sym: str, df1: pd.DataFrame) -> pd.DataFrame:
    """events.build on `df1` (which carries `adj`: percents of the traded price); keeps the 15m promoted rows."""
    assert "adj" in df1.columns, "the frame must carry adj (D89)"
    real_load = E.load
    E.load = lambda s, _df=df1: _df
    try:
        ev = E.build(sym)
    finally:
        E.load = real_load
    ev = ev[(ev["tf"] == "15m") & ev["type"].isin(PROMOTED)].reset_index(drop=True)
    ev["r_a"], ev["cost_a"] = np.nan, np.nan                      # trade A (zone stop) is not part of this check
    return ev


def build(sym: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ev = build_from(sym, frame(sym))
    ev.to_parquet(OUT / f"events_{sym}.parquet")
    print(f"{sym}: {len(ev)} 15m promoted rows (real {int((ev['ctrl'] == 0).sum())}, control {int((ev['ctrl'] == 1).sum())}), "
          f"{ev['date'].min().date()} to {ev['date'].max().date()}, cost_b median {ev['cost_b'].median():.3f} R", flush=True)


def table(syms=SYMS) -> pd.DataFrame:
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in syms], ignore_index=True)
    assert ev["date"].dt.year.between(2010, 2013).all() and FH.in_choose(ev["date"]).all(), "rows outside 2010-09..2013"
    return ev[(ev["date"] >= A) & (ev["date"] <= Z)].reset_index(drop=True)


def _sel(ev: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    sel = ev[~ev["pre"] & ev["r_b"].notna()].query(Q_BASE)
    real, ctrl = sel[sel["ctrl"] == 0], sel[sel["ctrl"] == 1]
    return real, ctrl, real["r_b"] - real["cost_b"], ctrl["r_b"] - ctrl["cost_b"]


def counts() -> None:
    ev = table().query(Q_BASE)
    ev = ev[~ev["pre"] & ev["r_b"].notna()]
    print(ev.groupby(["sym", "ctrl", ev["date"].dt.year]).size().unstack(-1).to_string())
    n = ev.groupby(["sym", "ctrl"]).size().unstack()
    print("control rows per real row:", {k: round(float(v), 3) for k, v in (n[1] / n[0]).items()}, "| pooled", round(float(n[1].sum() / n[0].sum()), 3))
    print("dates with a real row:", ev.loc[ev["ctrl"] == 0, "date"].nunique(), "| cost_b (R), median by market:",
          {s: round(float(v), 3) for s, v in ev.groupby("sym")["cost_b"].median().items()},
          "| by year:", {int(y): round(float(v), 3) for y, v in ev.groupby(ev["date"].dt.year)["cost_b"].median().items()})


def _se(ev: pd.DataFrame) -> dict:
    """Standard errors only, by the same day-clustering as the score. No mean and no sign is returned."""
    real, ctrl, net, netc = _sel(ev)
    m, n, s, k = G._cl(net, real["date"].values)
    mk, mm = AX.matched_mkt(real, ctrl, net, netc, time=False), AX.matched_mkt(real, ctrl, net, netc)
    return dict(real=int(n), control=int(len(ctrl)), dates=int(len(s)), se_net=float(np.sqrt((G._infl(m, n, s, k) ** 2).sum())),
                se_gap=mk["se_mk"], se_gap_mm=mm["se_mm"], cover_mm=mm["cover_mm"])


def power() -> None:
    from statistics import NormalDist
    ev = table()
    p = _se(ev)
    nd = NormalDist()
    pw = lambda eff, se, need=2.0: 1 - nd.cdf(need - eff / se)   # noqa: E731
    print(f"pooled {ev['sym'].nunique()} markets: real {p['real']}, control {p['control']}, dates {p['dates']}, se of net R {p['se_net']:.4f}, "
          f"se of real minus market-matched control (gap_mk) {p['se_gap']:.4f} R = {p['se_gap'] * 20:.2f} bp of the traded price (1 R = 20 bp); "
          f"se of the market-and-time-matched gap (gap_mm) {p['se_gap_mm']:.4f} R = {p['se_gap_mm'] * 20:.2f} bp, cover {p['cover_mm']:.3f}")
    print(f"t 2.0 needs a gap_mk of {2 * p['se_gap']:.4f} R = {40 * p['se_gap']:.2f} bp, a gap_mm of {2 * p['se_gap_mm']:.4f} R = {40 * p['se_gap_mm']:.2f} bp")
    for name, eff in ((f"the 2019-22 gap +{REF_GAP} R", REF_GAP), ("half of it", REF_GAP / 2), ("a quarter", REF_GAP / 4)):
        print(f"power at {name}: t_vs_ctrl_mk line alone {pw(eff, p['se_gap']):.0%}, t_vs_ctrl_mm line alone {pw(eff, p['se_gap_mm']):.0%}; "
              f"size line (gap >= {REF_GAP / 2:.4f}) on gap_mk {pw(eff, p['se_gap'], REF_GAP / 2 / p['se_gap']):.0%}, on gap_mm {pw(eff, p['se_gap_mm'], REF_GAP / 2 / p['se_gap_mm']):.0%}")
    for s in sorted(ev["sym"].unique()):
        q = _se(ev[ev["sym"] == s])
        print(f"  {s}: real {q['real']}, control {q['control']}, dates {q['dates']}, se of the gap {q['se_gap']:.4f} R, of the matched gap {q['se_gap_mm']:.4f} R")
    for h, (y0, y1) in HALVES.items():
        q = _se(ev[ev["date"].dt.year.between(y0, y1)])
        print(f"  {h}: real {q['real']}, control {q['control']}, dates {q['dates']}, se of the gap {q['se_gap']:.4f} R, of the matched gap {q['se_gap_mm']:.4f} R")


def evalx(ev: pd.DataFrame) -> dict:
    """gates.evaluate unchanged on the rows of A..Z (a period name added for the call only), plus the market-matched control."""
    old = G.PERIODS
    G.PERIODS = {**old, "early": (A, Z)}
    try:
        res = G.evaluate(ev, Q_BASE, "r_b", "early")
    finally:
        G.PERIODS = old
    real, ctrl, net, netc = _sel(ev[(ev["date"] >= A) & (ev["date"] <= Z)])
    res.update(AX.matched_mkt(real, ctrl, net, netc))
    res.update(AX.matched_mkt(real, ctrl, net, netc, time=False))
    res["gap"] = res["r_net"] - res["r_ctrl"]
    res["gap_m"] = res["r_net"] - res["r_ctrl_m"] if "r_ctrl_m" in res else float("nan")      # the stock pooled cells, printed only
    res["r_gross"] = float(real["r_b"].mean()) if len(real) else float("nan")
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
    return dict(concept=concept, concept_checks=c, markets_gap_pos=f"{mk_pos}/{len(mk)}",
                mean_market_gap_mm=float(np.mean([sub[s]["gap_mm"] for s in mk])), tradeable=bool(concept == "HOLDS" and all(t.values())),
                tradeable_checks=t, markets_net_pos=f"{mk_net}/{len(mk)}")


def committed(path: Path) -> bool:
    """True when the batch, this module, the loader and the event builder are in git, unchanged, and pushed."""
    git = lambda *a: subprocess.run(["git", "-C", str(HERE), *a], capture_output=True, text=True)   # noqa: E731
    for p in (path, Path(__file__).resolve(), HERE / "fut_hist.py", HERE / "events.py", HERE / "arr_xidx.py", HERE / "gates.py"):
        if git("ls-files", "--error-unmatch", str(p)).returncode != 0 or git("status", "--porcelain", "--", str(p)).stdout.strip():
            return False
        sha = git("log", "-1", "--format=%H", "--", str(p)).stdout.strip()
        if not sha or not git("branch", "-r", "--contains", sha).stdout.strip():
            return False
    return True


def score() -> None:
    if not committed(BATCH):
        sys.exit(f"{BATCH}, arr_hist.py, fut_hist.py, events.py, arr_xidx.py or gates.py is not committed and pushed as it stands")
    if RESULT.exists():
        sys.exit(f"{RESULT} exists: this row is scored once")
    batch = json.loads(BATCH.read_text())
    out = score_table(table())
    v = verdict(out, batch["rule"])
    nan = float("nan")
    f = lambda d: (f"n {d['events']}, dates {d['days']}, before costs {d['r_gross']:+.4f} R, net {d['r_net']:+.4f} R, t {d['t']:+.2f}, "   # noqa: E731
                   f"market-matched control {d.get('r_ctrl_mk', nan):+.4f}, gap_mk {d.get('gap_mk', nan):+.4f} (t {d.get('t_vs_ctrl_mk', nan):+.2f}), "
                   f"market-and-time-matched control {d.get('r_ctrl_mm', nan):+.4f}, gap_mm {d.get('gap_mm', nan):+.4f} "
                   f"(t {d.get('t_vs_ctrl_mm', nan):+.2f}, cover {d.get('cover_mm', nan):.2f}), stock control {d['r_ctrl']:+.4f}, gap {d['gap']:+.4f} "
                   f"(t {d['t_vs_ctrl']:+.2f}), stock pooled-cell gap {d['gap_m']:+.4f} (t {d.get('t_vs_ctrl_m', nan):+.2f}), 2x {d['r_2x']:+.4f}, "
                   f"mk {d['mkts_pos']}, yr {d['yrs_pos']}, ${d['usd_1k']:,.0f}, dd ${d['dd_1k']:,.0f}")
    P = out["primary"]
    lines = [f"PRIMARY ES / NQ / YM pooled, {A} to {Z}: " + f(P),
             f"   in bp of the traded price (1 R = 20 bp): gap_mk {P['gap_mk'] * 20:+.2f}, gap_mm {P['gap_mm'] * 20:+.2f}; "
             f"mean of the per-market matched gaps {v['mean_market_gap_mm']:+.4f} R; reference 2019-22 gap +{REF_GAP} R (stop 0.24-0.30% of traded)"]
    for s, d in out["sub"].items():
        lines.append(f"   {s}: " + f(d))
    lines.append(f"SIGNAL CHECK IN FRESH YEARS (arrays against random levels; not an edge): {v['concept']}  checks {v['concept_checks']}  "
                 f"markets with a positive matched gap {v['markets_gap_pos']}")
    lines.append(f"TRADEABLE after costs (expected NO): {'YES' if v['tradeable'] else 'NO'}  checks {v['tradeable_checks']}  markets positive net {v['markets_net_pos']}")
    text = "\n".join(lines)
    print(text)
    PRINT.write_text(text + "\n")
    RESULT.write_text(json.dumps(dict(batch=BATCH.name, rows=out, verdict=v), indent=1, default=float))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "build":
        for s_ in sys.argv[2:] or SYMS:
            assert s_ in SYMS, s_
            build(s_)
    elif cmd == "stored_check":
        stored_check(sys.argv[2])
    elif cmd == "counts":
        counts()
    elif cmd == "power":
        power()
    elif cmd == "score":
        score()
    else:
        sys.exit(__doc__)
