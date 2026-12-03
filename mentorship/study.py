"""Rule-by-rule study: each optional rule switched on alone and all together, on SPY, QQQ
and the one-instrument-per-session combination, plus the random-walk control.

    python -m mentorship.study            # SPY/QQQ (Schwab)
    python -m mentorship.study --index    # SPX/NDX index CFDs since 2019 (HistData)
"""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from dataclasses import replace

import pandas as pd

from . import backtest as B
from .strategy import PRESET_EP07, Params

def study_pick(pick: str, runs: int = 2) -> str:
    """D15 smt_pick "middle" needs three instruments' books (ES / NQ / YM): with the two books these studies run it is inert ("first") until a third series
    is loaded (caption-gap BH-D15-middle-index; backtest.combine itself raises on fewer than three runs)."""
    return "first" if (pick == "middle" and runs < 3) else pick


VARIANTS = {
    "base": {},
    "require_htf": dict(require_htf=True),
    "trail": dict(trail=True),
    "adds": dict(adds=(0.5, 0.33)),
    "weekly_bias": dict(weekly_bias=True),
    "sd_targets": dict(sd_targets=True),
    "wick_levels": dict(wick_levels=True),
    "all_but_htf": dict(trail=True, adds=(0.5, 0.33), weekly_bias=True, sd_targets=True, wick_levels=True),
    "all": dict(require_htf=True, trail=True, adds=(0.5, 0.33), weekly_bias=True, sd_targets=True,
                wick_levels=True),
}


def _real(job):
    tf, name = job
    spy, qqq = B.load("SPY", tf), B.load("QQQ", tf)
    q_pt = round(0.10 * qqq.close.median() / spy.close.median(), 4)
    p = replace(Params(), **VARIANTS[name])
    a = B.run(spy, tf, "SPY", p, qqq)
    b = B.run(qqq, tf, "QQQ", replace(p, es_pt=q_pt), spy)
    runs = [a, b]
    if p.smt_pick == "middle":                       # D15 middle needs three books: YM (Dow) is the third, a reference only (exec_exclude)
        ym = B.load("YM", tf, source="databento")
        ym_pt = round(0.10 * ym.close.median() / spy.close.median(), 4)
        runs.append(B.run(ym, tf, "YM", replace(p, es_pt=ym_pt), spy))
    out = {"SPY": a, "QQQ": b, "combined": B.combine(*runs, pick=study_pick(p.smt_pick, len(runs)), laggard_consol_only=p.laggard_consol_only, one_market=p.one_market,
                                                     sb_one_market=p.sb_one_market, sb_am_done=p.sb_am_done, dual_deal=p.dual_deal,
                                                     exec_exclude=p.combine_exec_exclude, prefer=p.combine_prefer, max_exec=p.max_exec_markets,
                                                     max_exposure_pct=p.max_exposure_pct)}
    for k, v in out.items():
        if len(v):
            v["variant"], v["tf"], v["book"] = name, tf, k
    return pd.concat([v for v in out.values() if len(v)], ignore_index=True) if any(len(v) for v in out.values()) else pd.DataFrame()


def _rw(job):
    tf, seed, name = job
    x, y = B.synthetic(tf=tf, seed=200 + seed)
    t = B.run(x, tf, "RW", replace(Params(es_pt=0.0913), **VARIANTS[name]), y)
    if len(t):
        t["variant"], t["tf"], t["seed"] = name, tf, seed
    return t


def main(out="runs/mentorship"):
    jobs = [(tf, v) for tf in (5, 1) for v in VARIANTS]
    rw = [(5, s, v) for s in range(12) for v in ("base", "all_but_htf")] + \
         [(1, s, v) for s in range(3) for v in ("base", "all_but_htf")]
    with ProcessPoolExecutor(6) as ex:
        real = pd.concat(list(ex.map(_real, jobs)), ignore_index=True)
        rand = pd.concat([t for t in ex.map(_rw, rw) if len(t)], ignore_index=True)
    real.to_csv(f"{out}/study_trades.csv", index=False)
    rand.to_csv(f"{out}/study_random_walk.csv", index=False)
    rep = {"real": {f"{tf}m/{b}/{v}": B.stats(g) for (tf, b, v), g in real.groupby(["tf", "book", "variant"])},
           "random_walk": {f"{tf}m/{v}": dict(B.stats(g), R_se=round(g.R.std() / len(g) ** .5, 3))
                           for (tf, v), g in rand.groupby(["tf", "variant"])}}
    base = real[(real.variant == "base") & (real.book == "SPY")]
    for col in ("setup", "day_type", "news", "macro", "htf", "unicorn", "unicorn_side", "smt", "wbias", "side"):
        rep[f"SPY_base_by_{col}"] = {f"{tf}m/{k}": B.stats(g) for (tf, k), g in base.groupby(["tf", base[col].astype(str)])}
    with open(f"{out}/study.json", "w") as f:
        json.dump(rep, f, indent=1, default=str)
    return rep



# --- index CFD study (HistData SPX / NDX, 2019 onward; see histdata.py) -----------------
# Sizing is in micro futures: MES $5/pt (lot 5 units), MNQ $2/pt (lot 2 units). Costs per
# side are one tick of slippage plus $0.62 commission per contract, in points per unit.
INDEX = {"SPX": dict(es_pt=1.0, lot=5, cost_per_share=round((0.25 * 5 + 0.62) / 5, 4)),
         "NDX": dict(lot=2, cost_per_share=round((0.25 * 2 + 0.62) / 2, 4))}
IVARIANTS = dict(VARIANTS, no_bias=dict(use_bias=False), no_day_filter=dict(day_filter=False),
                 # setups_models Ep03.11: smt_pick acts in the combined book (main_index combines)
                 **{"Ep03.11_smt_pick_leader": dict(smt_pick="leader"),
                    "Ep03.11_smt_pick_laggard": dict(smt_pick="laggard")})


def _index_job(job):
    tf, sym, name, year = job
    other = "NDX" if sym == "SPX" else "SPX"
    df, pa = B.load(sym, tf, source="histdata"), B.load(other, tf, source="histdata")
    kw = dict(INDEX[sym], max_notional=1e12)
    if sym == "NDX":   # NQ handles: scale the ES-point tolerances by the NDX/SPX price ratio
        spx = pa if other == "SPX" else df
        kw["es_pt"] = round(float(df.close.median() / spx.close.median()), 2)
    a, b = pd.Timestamp(f"{year}-01-01", tz=B.NY), pd.Timestamp(f"{year + 1}-01-01", tz=B.NY)
    lo = a - pd.Timedelta(days=45)                  # warm-up: prior days' levels and history
    t = B.run(df[(df.index >= lo) & (df.index < b)], tf, sym, replace(Params(), **kw, **IVARIANTS[name]),
              pa[(pa.index >= lo) & (pa.index < b)])
    if len(t):
        t = t[pd.to_datetime(t.entry_time.astype(str).str[:10]) >= f"{year}-01-01"].copy()
        t["variant"], t["tf"], t["year"] = name, tf, year
    return t


def main_index(out="runs/mentorship", variants=None, tfs=(5, 1), workers=6):
    variants = variants or list(IVARIANTS)
    years = range(2019, 2027)
    jobs = [(tf, s, v, y) for tf in tfs for v in variants for s in INDEX for y in years]
    jobs.sort(key=lambda j: (j[0] == 1, j[2] != "base"))     # quick 5-min first, then 1-min base
    cache = Path(out) / "index_jobs"                          # one file per job: resumable
    cache.mkdir(parents=True, exist_ok=True)
    path = lambda j: cache / "{}m_{}_{}_{}.csv".format(*j)
    todo = [j for j in jobs if not path(j).exists()]
    with ProcessPoolExecutor(workers) as ex:
        futs = {ex.submit(_index_job, j): j for j in todo}
        for k, f in enumerate(as_completed(futs), 1):
            j = futs[f]
            f.result().to_csv(path(j), index=False)
            print(f"{k}/{len(todo)} {j}", flush=True)
    parts = [pd.read_csv(path(j)) for j in jobs if path(j).exists() and path(j).stat().st_size > 2]
    t = pd.concat([x for x in parts if len(x)], ignore_index=True)
    books = []
    for (tf, v), g in t.groupby(["tf", "variant"]):
        books.append(B.combine(g[g.symbol == "SPX"], g[g.symbol == "NDX"],
                               pick=study_pick(IVARIANTS.get(v, {}).get("smt_pick", "first")),
                               laggard_consol_only=bool(IVARIANTS.get(v, {}).get("laggard_consol_only", False)),
                               one_market=bool(IVARIANTS.get(v, {}).get("one_market", False)),
                               sb_one_market=IVARIANTS.get(v, {}).get("sb_one_market", False),     # SB package
                               sb_am_done=IVARIANTS.get(v, {}).get("sb_am_done", False)).assign(book="combined"))
    t = pd.concat([t.assign(book=t.symbol)] + books, ignore_index=True)
    t.to_csv(f"{out}/index_trades.csv", index=False)
    rep = {"all": {f"{tf}m/{b}/{v}": B.stats(g) for (tf, b, v), g in t.groupby(["tf", "book", "variant"])}}
    base = t[(t.variant == "base") & (t.book != "combined")]
    for col in ("setup", "day_type", "news", "macro", "htf", "unicorn", "unicorn_side", "smt", "wbias", "side", "year", "swept"):
        rep[f"base_by_{col}"] = {f"{tf}m/{k}": B.stats(g) for (tf, k), g in base.groupby(["tf", base[col].astype(str)])}
    with open(f"{out}/index_study.json", "w") as f:
        json.dump(rep, f, indent=1, default=str)
    return t, rep


if __name__ == "__main__":
    import sys
    if "--news-pools" in sys.argv:                          # caption-gap N6-news-pool-mapping (037 ~00:11:55) / N6-both-pools-news: the study CSVs of the release-pool maps (no trades)
        main_news_sequence()
        raise SystemExit
    if "--index" in sys.argv:
        _, rep = main_index()
        for k, v in rep["all"].items():
            print(k, v)
        raise SystemExit
    rep = main()
    for k, v in rep["real"].items():
        print(k, v)
    for k, v in rep["random_walk"].items():
        print("RW", k, v)


# --- AM model on S&P 500 levels, traded as SPY ------------------------------------------
# Signals from the SPX index CFD (real midnight open), P&L as SPY: a unit is $1 per SPX
# point = 10 SPY shares, so 1 cent per share each way = 0.10 points per unit per side,
# commission $0, buying power $400k (4x a $100k account).
AM_SPY = dict(es_pt=1.0, lot=1, cost_per_share=0.10, max_notional=400_000.0, pm=(0, 0),
              skip_news=True)


def _am_job(job):
    tf, year = job
    df, pa = B.load("SPX", tf, source="histdata"), B.load("NDX", tf, source="histdata")
    a, b = pd.Timestamp(f"{year}-01-01", tz=B.NY), pd.Timestamp(f"{year + 1}-01-01", tz=B.NY)
    lo = a - pd.Timedelta(days=45)
    t = B.run(df[(df.index >= lo) & (df.index < b)], tf, "SPX", replace(Params(), **AM_SPY),
              pa[(pa.index >= lo) & (pa.index < b)])
    if len(t):
        t = t[pd.to_datetime(t.entry_time.astype(str).str[:10]) >= f"{year}-01-01"].copy()
        t["tf"], t["year"] = tf, year
    return t


def main_am_spy(out="runs/mentorship", workers=6, tfs=(1, 5)):
    jobs = [(tf, y) for tf in tfs for y in range(2019, 2027)]
    with ProcessPoolExecutor(workers) as ex:
        t = pd.concat([x for x in ex.map(_am_job, jobs) if len(x)], ignore_index=True)
    t.to_csv(f"{out}/am_spy_trades{'' if tuple(tfs) == (1, 5) else '_' + '_'.join(map(str, tfs))}.csv", index=False)
    return t


# --- daily HTF bias (htf.py) on the AM-as-SPY setup ---------------------------------------
def _bias_job(job):
    tf, year, mode = job
    df, pa = B.load("SPX", tf, source="histdata"), B.load("NDX", tf, source="histdata")
    a, b = pd.Timestamp(f"{year}-01-01", tz=B.NY), pd.Timestamp(f"{year + 1}-01-01", tz=B.NY)
    lo = a - pd.Timedelta(days=120)                 # HTF arrays look back 60 trading days
    p = replace(Params(), **dict(AM_SPY, pm=Params().pm), htf_bias=mode)
    t = B.run(df[(df.index >= lo) & (df.index < b)], tf, "SPX", p, pa[(pa.index >= lo) & (pa.index < b)])
    if len(t):
        t = t[pd.to_datetime(t.entry_time.astype(str).str[:10]) >= f"{year}-01-01"].copy()
        t["tf"], t["year"], t["mode"] = tf, year, mode
    return t


def main_bias(out="runs/mentorship", workers=6, tfs=(5, 1), modes=("off", "react", "draw", "pd", "combo")):
    jobs = [(tf, y, m) for tf in tfs for m in modes for y in range(2019, 2027)]
    with ProcessPoolExecutor(workers) as ex:
        t = pd.concat([x for x in ex.map(_bias_job, jobs) if len(x)], ignore_index=True)
    t.to_csv(f"{out}/bias_trades.csv", index=False)
    return t


# --- the 23 decisions: recommended defaults vs each contradiction -------------------------
# SPX signals, SPY pricing (AM_SPY costs), AM and PM sessions, 2019-2026.
CURRENT = dict(mt_mode="range", exit_mode="before", min_draw_pts=0.0, leg_pd=0.0, am_exit=0, mgmt="t1t2", adds=(),
               breaker_zone="range",                # the engine before the decisions, pinned to the
               ob_entry="post_mss", draw_lock="off",  # pre-owner-directive entry / draw / cap / news /
               htf_resist_cap=False, news_wait="off",  # breaker-MT / risk / session-close behaviour
               breaker_mt_respect=False, breaker_mt_entry_floor=False,
               risk_dollars=1000.0, max_total_risk=2000.0, last_hour=(915, 945), flatten=960,
               sb_target_mode="fixed", price_frame="back_adjusted", round_pools=False,
               seen_from_created=False, sweep_ticks=0.0, fvg_c2_dir=False, nwog_trading_days=False,
               breaker_ll=False, breaker_cand_to="ext",   # review fix: Ep01.6 defaults pinned back
               stop_tick_pts=0.0, nfp_no_adds=False,      # entries_stops_sizing: the old 0.01 pad, adds on NFP days,
               add_arrays=(),                              # no HTF-FVG add zone (owner #7 revised)
               fomc_no_reentry=False, nfp_first_hour=False, fed_chair_skip_am=False, fomc_flat=0,   # news_calendar_times defaults
               flat_0830_extras=False,
               skip_post_holiday_am=False, london_adr_skip=0.0, friday_slow_split=False,   # day_week_context defaults
               sb_pw_pools=False, sb_cancel_sticky=False)   # SB package: the Silver Bullet draw list / cancel of the old build
# the defaults just before the owner directives of 2026-10-18 (A/B baseline for the new defaults).
# Bug fixes it can NOT undo (no switch, by design): the London-pool look-ahead (London 02:00-05:00
# pools hidden before 05:00), the _split news-ahead holiday skip (N3.4), the M1.2 swing-low intact
# start and the mark_levels / causal roll_day fixes - so "reproduces 833350f exactly" holds on the
# tested window (ES 5m 2024 Q1), not on every window.
PRE_OWNER = dict(htf_ob_anchor="extreme", ob_entry="post_mss", draw_lock="off", htf_resist_cap=False, news_wait="off",
                 breaker_mt_respect=False, breaker_mt_entry_floor=False, breaker_zone="body",
                 risk_dollars=1000.0, max_total_risk=2000.0, last_hour=(915, 945), flatten=960,
                 sb_target_mode="fixed", price_frame="back_adjusted", round_pools=False,
                 seen_from_created=False, am_exit_extras=False,
                 # levels_detectors defaults that change the engine (A2 booking tick, A5 c2 check, L5 NWOG
                 # trading-day count): switched back so the golden window still reproduces 833350f
                 sweep_ticks=0.0, fvg_c2_dir=False, nwog_trading_days=False,
                 # review fix (levels_detectors): Ep01.6 breaker lower low + L1 -> H candle are defaults now
                 breaker_ll=False, breaker_cand_to="ext",
                 # owner answers 2026-10-18 (year end against December; stand aside on sloppy days)
                 # came after the golden numbers were recorded
                 year_end="off", sloppy_mode="off",
                 # entries_stops_sizing defaults (Ep08.17 one-tick pad; E12f no adds on NFP days)
                 stop_tick_pts=0.0, nfp_no_adds=False, add_arrays=(),
                 # news_calendar_times defaults (N3.5 no re-entry on FOMC, N1 no first hour on NFP, N5.5 chair days)
                 fomc_no_reentry=False, nfp_first_hour=False, fed_chair_skip_am=False, fomc_flat=0, flat_0830_extras=False,
                 # day_week_context defaults (N7.2 no AM after a holiday, N9.6 London 80% of ADR5, N10.4 Friday 80/20)
                 skip_post_holiday_am=False, london_adr_skip=0.0, friday_slow_split=False,
                 # silver_bullet package: the Silver Bullet draw list (PWH / PWL) and the cancel stay as they were
                 sb_pw_pools=False, sb_cancel_sticky=False)
# owner answers 2026-10-29 (OA1029): the old value of every default changed by that build, so PRE_OWNER
# still reproduces the pre-build engine; each one is also a study variant "OA1029_<switch>_old"
OA1029_OLD = dict(bk_depth="ce", bk_bpr_ce=False, add_ladder="", htf_gap_final="ce",
                  hold_through_0830=False, objective_done_pm="off", tgif_window="pm", pd3_result="flip",
                  org_with_bias=False, htf_monthly_series="adjusted", htf_bias_pools=False,
                  release_ob_entry=False, tgif_exits=False, dagger_level="ce",
                  ifvg_stop="ce", lc_retry_until=0,                      # stage 2: Q98, Q23, D4
                  htf_resist_tfs=("15m", "30m", "1h", "4h", "D"), cisd_ob_px="eq",
                  ifvg_targets_after="mss", qshift_broken="literal",
                  ifvg_sym_ym=False, dxy_filter="off")
# coverage gap 1 (2026-10-31): the pre-build engine also used the legacy news calendar
COVERAGE_OLD = dict(news_cal="legacy", sick_count_at=570, sick_refs="built", sick_consol_only=False)         # (package 1 news calendar; package 3c sick sister: the 09:30 count, the built reference set, any day)
PRE_OWNER.update(OA1029_OLD)
PRE_OWNER.update(COVERAGE_OLD)
CURRENT.update(OA1029_OLD)
# scorecard cards stage S1 (2026-11-08): the pre-build baselines keep the old values of the new card defaults (fed_chair_skip_am is pinned above)
CARDS_S1_OLD = dict(depth_trail=0.0, ath_rule="off", neutral_5050="off", tgif_thu=False)
PRE_OWNER.update(CARDS_S1_OLD)
CURRENT.update(CARDS_S1_OLD)
# stage S2 (2026-11-08): FPFVG / FVG / OB validity, wick rules, range anchor and range regime
CARDS_S2_OLD = dict(fpfvg_def="off", fvg_carry_days=0, fvg_valid="any", ob_valid="any", wick_priority=False, wick_pick="longest", range_regime="off", ob_arm="leave", leg_fib="wick")
PRE_OWNER.update(CARDS_S2_OLD)
CURRENT.update(CARDS_S2_OLD)
# stage S3 (2026-11-09): the pre-market range window and the ORG play
CARDS_S3_OLD = dict(pm_window=None, pm_news_cut=False, org_size="off", org_ce_by=0)
PRE_OWNER.update(CARDS_S3_OLD)
CURRENT.update(CARDS_S3_OLD)
# stage S4 (2026-11-09): OSOK overnight hold
CARDS_S4_OLD = dict(overnight_hold="off", htf_series="adjusted", venom_model=False)
PRE_OWNER.update(CARDS_S4_OLD)
PRE_OWNER["run_cancel_fresh"] = False        # 2026-12-03 run_cancel fix: the golden window reproduces the engine before it (any print at t1 drops a resting order)
CURRENT.update(CARDS_S4_OLD)
CURRENT.update(COVERAGE_OLD)
LEGACY_1PCT_2PCT = dict(risk_dollars=1000.0, max_total_risk=2000.0)   # E8 / owner #12 preset
# setups_models review: the FVG-path variants need the FVG path to trade at all - post_mss with the
# owner #9 lock and #7 cap produced 0 trades on ES 5m 2023H2, so those variants drop both too
SM_POST = dict(ob_entry="post_mss", draw_lock="off", htf_resist_cap=False)
DECISIONS = {
    "current": CURRENT,
    "defaults": {},
    "D1_am_from_1000": dict(am=(600, 660)),
    "D2_sb_only": dict(sb_only=True),
    "D2_sb_only_room5": dict(sb_only=True, min_draw_pts=5.0),
    "D3_mss_wick": dict(mss_mode="wick"),
    "D4_mt_range": dict(mt_mode="range"),
    "D5_exit_before": dict(exit_mode="before"),
    "D6_breaker_body": dict(breaker_zone="body"),   # owner #14: range is the default now
    "D7_pm_from_1400": dict(pm=(840, 950)),
    "D8_fomc_pm_1445": dict(fomc_pm_from=885),
    "D8_nfp_thu": dict(nfp_thu=True),
    "D9_skip_cpi": dict(skip_cpi=True),
    "D11_entry_ce": dict(entry="ce"),
    "D12_leg_062": dict(leg_pd=0.38, leg_pd_min=0.21),   # fixed: 62-79% RETRACE = entry at 21-38% of the leg
    "D12_leg_off": dict(leg_pd=0.0),
    "D13_partial_08": dict(partial=0.8),
    "D14_trail": dict(trail=True),
    "D16_am_exit_1100": dict(am_exit=660),
    "D16_am_hold": dict(am_exit=0),
    "D16_pm_done_1500": dict(pm_done_by=900),
    "D17_pivot_1": dict(pivot_n=1),
    "D17_pivot_2": dict(pivot_n=2),
    "D18_reentry_half": dict(reentry_half=True),
    "D19_no_pm_after_win": dict(no_pm_after_am_win=True),
    "D19_max_3_week": dict(max_trades_week=3),
    "D20_skip_monday": dict(skip_monday=True),
    "L15_room_off": dict(min_draw_pts=0.0),
    "X6_fvg_abort": dict(fvg_abort=True),
    "X9_time_stop_10": dict(time_stop_min=10),
    "combo_sb_mt_range": dict(sb_only=True, mt_mode="range"),
    "combo_sb_mt_range_nfp_thu": dict(sb_only=True, mt_mode="range", nfp_thu=True),
    "D12_leg_at_arm": dict(leg_pd_at="arm"),
    "A_ifvg_entries": dict(ifvg_entries=True),
    "A_fvg_targets": dict(fvg_targets=True),
    "A_cisd": dict(mss_cisd=True),
    "A_globex_pool": dict(globex_pool=True),
    "A_all_arrays": dict(ifvg_entries=True, fvg_targets=True, globex_pool=True),
    "D21_gaps_monday": dict(gap_mode="monday"),
    "D21_org_off": dict(org_days=0),
    "ORG_close_1600": dict(org_close=960),
    "OR_60min": dict(or_minutes=60),
    "OR_off": dict(or_minutes=0),
    "conf_2tf": dict(conf_min_n=2),
    "conf_3tf": dict(conf_min_n=3),
    "conf_4tf": dict(conf_min_n=4),
    "conf_4h_up": dict(conf_min_top="4h"),
    "conf_daily_up": dict(conf_min_top="D"),
    "best5_filters": dict(sb_only=True, mt_mode="range", nfp_thu=True, htf_bias="combo"),
    "best5_additive": dict(mt_mode="range", nfp_thu=True, gap_mode="monday", ifvg_entries=True,
                           htf_bias="combo"),
    "best5_all": dict(sb_only=True, mt_mode="range", nfp_thu=True, gap_mode="monday",
                      ifvg_entries=True, htf_bias="combo"),
    "TF_entry_5m": dict(entry_tf="5m"),
    "TF_nested_5m": dict(entry_tf="nested"),
    "HTF_targets_off": dict(htf_targets=()),
    "CE_hold_on": dict(ce_hold=True),
    "MGMT_t1t2": dict(mgmt="t1t2", adds=()),
    "SB_ladder": dict(sb_model=True, sb_mgmt="ladder"),
    "SB_only_ladder": dict(sb_model=True, sb_mgmt="ladder", am=(0, 0), pm=(0, 0)),
    "MGMT_ladder_80_20": dict(ladder_fracs=(0.8, 0.2)),
    "MGMT_trail_prior": dict(ladder_trail="prior"),
    "MGMT_trail_hit": dict(ladder_trail="hit"),
    "MGMT_be_at_t1": dict(be_on="t1"),
    "MGMT_fixed_split": dict(ladder_by_day=False),
    "MGMT_no_adds": dict(adds=()),
    "PRE_0700": dict(pre_0700=True),
    "PRE_0900": dict(pre_0900=True),
    "PRE_post_news": dict(post_news=True),
    "PRE_ma_deuce": dict(ma_deuce=True),
    "EP07_stop": dict(ep07_stop=True),
    "EP07_body_exit": dict(ep07_body_exit=True),
    "EP07_trail": dict(ep07_trail=True),
    "EP07_all": dict(ep07_stop=True, ep07_body_exit=True, ep07_trail=True),
    "HTF_far_edge": dict(htf_far_edge=True),
    "POOL_prev_week": dict(pool_prev_week=True),
    "POOL_prev_month": dict(pool_prev_month=True),
    "POOL_swings": dict(pool_swings=True),
    "POOL_all": dict(pool_prev_week=True, pool_prev_month=True, pool_swings=True),
    "SB_on": dict(sb_model=True),
    "SB_only": dict(sb_model=True, am=(0, 0), pm=(0, 0)),
    "SB_room10": dict(sb_model=True, sb_room_pts=10.0),
    "SB_runner": dict(sb_model=True, sb_runner=True),
    "BEGINNER_news": dict(nfp_day=False, nfp_week_block=True, nfp_thu=False, fomc_pm_from=0),
    "BEGINNER_no_reverse": dict(reverse_after_loss=False),
    "BEGINNER_room10": dict(min_draw_pts=10.0),
    "BEGINNER_all": dict(nfp_day=False, nfp_week_block=True, nfp_thu=False, fomc_pm_from=0,
                         reverse_after_loss=False, min_draw_pts=10.0, nwog_days=0, nwog_keep=5),
    "NWOG_last5": dict(nwog_days=0, nwog_keep=5),
    "NWOG_last4": dict(nwog_days=0, nwog_keep=4),
    "NWOG_20d": dict(nwog_days=20),
    "wick_levels_off": dict(wick_levels=False),
    "DAY_neutral_skip": dict(neutral_skip=True),
    "DAY_three_day_rule": dict(three_day_rule=True),
    "DAY_tgif": dict(tgif=True),
    "X_pd3_exit": dict(pd3_exit=True),
    "X_sd_targets": dict(sd_targets=True, sd_levels=(0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5)),
    "TD_all4": dict(topdown=("D", "4h", "1h", "15m")),
    "TD_3of4": dict(topdown=("D", "4h", "1h", "15m"), topdown_min=3),
    "TD_D_1h": dict(topdown=("D", "1h")),
    "SMT_1": dict(smt_min=1),
    "SMT_2": dict(smt_min=2),
    "bias_react": dict(htf_bias="react"),
    "bias_draw": dict(htf_bias="draw"),
    "bias_pd": dict(htf_bias="pd"),
    "bias_combo": dict(htf_bias="combo"),
    # --- owner directives 2026-10-18 and the shared helpers (variant name = rule id) ---------
    "D0_pre_owner_directives": PRE_OWNER,
    "T10_last_hour_strict": dict(last_hour_strict=True),                 # #1
    "T11_flatten_1600": dict(flatten=960),
    "Ep03.24_t1_fixed5": dict(t1_fixed_pts=5.0),                         # #2
    "Ep03.24_t1_fixed5_all": dict(t1_fixed_pts=5.0, t1_fixed_all=True),
    "X14a_day_target5": dict(day_target_pts=5.0),
    "M3_sb_target_fixed": dict(sb_model=True, sb_target_mode="fixed"),
    "M3_sb_target_draw": dict(sb_model=True),
    "N7.4_year_end_off": dict(year_end="off"),                           # #3 owner (a) default = december/squaring
    "N7.4_year_end_dec_with": dict(year_end="december", year_end_map="with"),
    "N7.4_year_end_long": dict(year_end="long"),
    "N7.4_year_end_tag": dict(year_end="tag"),
    "N5_news_fixed30": dict(news_wait="fixed"),                          # #4
    "N5_news_off": dict(news_wait="off"),
    "N5_news_range_pd": dict(news_range_pd=True),
    "N5_news_no_target": dict(news_range_target=False),
    "A14_unicorn_long_only": dict(unicorn_sides="long"),                 # #5
    "A14_unicorn_short_only": dict(unicorn_sides="short"),
    "A13.3_breaker_mt_off": dict(breaker_mt_respect=False, breaker_mt_entry_floor=False),   # #6
    "A13.3_breaker_mt_no_floor": dict(breaker_mt_entry_floor=False),
    "A13.3_breaker_mt_body": dict(breaker_mt_mode="body"),
    "A13.3_breaker_mt_exit_after_t1": dict(breaker_mt_exit_after_t1=True),
    "A13.3_conf_breakers": dict(conf_breakers=True),
    "Ep02.10_resist_cap_off": dict(htf_resist_cap=False),                # #7
    "Ep02.10_resist_fvg_ob": dict(htf_resist_src=("fvg", "ob")),
    "Ep02.10_resist_live": dict(htf_resist_live=True),
    "Ep02.10_resist_room5": dict(htf_resist_min_room=5.0),
    "Ep02.5_htf_targets_30m": dict(htf_targets_30m=True),
    "Ep02.5_runner_30m": dict(runner_htf_exit="30m"),
    # --- package targets_partials (build_log.md); the variants that act on the non-lock draw path drop the #9 lock ---
    "Ep02.10_resist_cap": dict(htf_resist_mode="cap"),                   # owner #7 first build: exit before the FVG
    "Ep02.10_resist_split": dict(htf_resist_mode="split"),               # cap on 1h+, speed bump on 15m and lower
    "Ep02.10_resist_split_4h": dict(htf_resist_mode="split", htf_resist_cap_tfs=("4h", "D", "W")),
    "Ep02.10_bump_max1": dict(htf_bump_max=1),
    "X3_run_down": dict(draw_lock="off", run_down=True, ladder_all_pools=True),
    "X3a_ladder_max5": dict(draw_lock="off", ladder_max_levels=5),
    "X3_wick_partials": dict(draw_lock="off", wick_partials=True, wick_partial_tfs=("D", "1h", "4h")),
    "X3c_wick_partials_all": dict(draw_lock="off", wick_ce_partial=True, wick_partial_longest=False,
                                  wick_partial_protect=False, wick_partial_min_pts=1.0),
    "X3_sd_neg05_first": dict(draw_lock="off", sd_neg05_first=True),
    "X3d_sd_half_partial": dict(draw_lock="off", sd_half_partial=True, sd_anchor="broken"),
    "X3d_halfway": dict(draw_lock="off", halfway_partial=True, halfway_min_pts=3.0),
    "X3_extra_share": dict(draw_lock="off", wick_partials=True, sd_half_partial=True, halfway_partial=True,
                           partial_extra_frac=0.15, partial_extra_cap=0.45),
    "X3g_smt_bank": dict(smt_bank=True, smt_bank_frac=0.5, smt_bank_min_r=0.5),
    "X3g_smt_bank_against80": dict(smt_bank_against_frac=0.8, smt_bank_min_r=0.5),    # the 80% half: sister breaks against the trade
    "Ep02.10_bump_max2": dict(htf_bump_max=2),                            # two speed bumps (review: default is 1)
    "Ep02.10_bump_frac50": dict(htf_bump_frac=0.5),
    "Ep02.10_bump_drop_inner": dict(htf_bump_below_min=False),            # a bump under min_rr x risk is dropped
    "X3f_resistance_low_full": dict(draw_lock="off", resistance_mode="low_full", res_low_max=1),
    "X3f_resistance_both": dict(draw_lock="off", resistance_mode="both", res_low_max=0, res_high_min=2),
    "X3h_capture_85": dict(capture_frac=0.85),
    "X3h_capture_80": dict(capture_frac=0.8),
    "X3b_sb_split": dict(sb_model=True, sb_split=True),
    "X3b_slow_frac_half": dict(slow_frac=0.5),
    "X3b_slow_frac_off": dict(slow_frac=0.0),
    "A6_measuring_gap_tag": dict(measuring_gap=True),
    "A6_trail_breakaway": dict(trail_breakaway=True),
    "Ep03.5_measuring_far": dict(draw_lock="off", measuring_gap=True, measuring_target=True, measuring_anchor="far"),
    "Ep03.5_measuring_near": dict(draw_lock="off", measuring_gap=True, measuring_target=True, measuring_anchor="near",
                                  measuring_pool_pts=0.0),
    "Ep03.5_measuring_ce_dup": dict(draw_lock="off", proj_measuring=True, measuring_anchor="dup", measuring_mid_frac=0.25),
    "A22_matrix_targets": dict(draw_lock="off", matrix_targets=("breaker", "mitigation", "rejection"), rb_level="open_close"),   # pinned: the built level1 (A17 rb_level default is now "close")
    "A22_breaker_first": dict(draw_lock="off", breaker_first=True, matrix_targets=("breaker",)),
    "A22_skip_exhausted": dict(skip_exhausted=True),
    "L4_pool_rank": dict(pool_rank=True, rel_tfs=(60, 240)),
    "L4_pool_rank_nolock": dict(draw_lock="off", pool_rank=True, pool_rank_reach=4.0, rel_tfs=(60,)),
    "L4_draw_below_eq": dict(draw_below_eq=True),
    "L4_lrlr_max1": dict(draw_lock="off", lrlr_max=1),
    "L4_pool_runner": dict(pool_runner_pts=5.0),
    "Ep04.11_clean_eq_pref": dict(draw_lock="off", clean_eq_pref=True, eq_pref="rank"),
    "L9_fvg_over_ob": dict(fvg_over_ob=True, htf_resist_src=("fvg", "ob")),
    "L9_fvg_remainder": dict(fvg_remainder=True),
    "L9_weekly_gap_ce_only": dict(weekly_gap_ce_only=True),
    "L11_rb_ladder": dict(draw_lock="off", rb_targets="ladder", rb_level="open_close"),
    "L11_rb_replace": dict(draw_lock="off", rb_targets="replace", rb_min_wick_frac=0.4, rb_level="open_close"),
    "A17_rej_targets": dict(draw_lock="off", rej_targets=True),
    "A17_pool_body_edge": dict(draw_lock="off", pool_body_edge=True),
    "L12_sd_anchor_broken": dict(draw_lock="off", sd_targets=True, sd_anchor="broken"),
    "L12_sd_anchor_downleg": dict(draw_lock="off", sd_targets=True, sd_anchor="downleg", sd_no_pool_fallback=True),
    "L12_sd_anchor_fulcrum": dict(draw_lock="off", sd_targets=True, sd_anchor="fulcrum"),
    "L12_sd_anchor_london": dict(draw_lock="off", sd_targets=True, sd_anchor="london"),
    "L12_sd_multi_cluster": dict(draw_lock="off", sd_targets=True, sd_anchor="multi", sd_cluster_ticks=4, sd_swings=4),
    "L12_sd_roles": dict(draw_lock="off", sd_targets=True, sd_anchor="broken", sd_roles=True,
                         sd_levels=(0.5, 1.0, 1.5, 2.0, 4.5), sd_first_beyond=False),
    "L12_sd_align": dict(draw_lock="off", sd_targets=True, sd_anchor="multi", sd_align=True, sd_align_tol_pts=2.0),
    "D23_sd_levels_05_45": dict(draw_lock="off", sd_targets=True, sd_levels=(0.5, 1.0, 2.0, 3.0, 4.5), sd_anchor="sweep_leg"),
    "Ep06.4_sd_close_hit": dict(draw_lock="off", sd_targets=True, sd_anchor="manip", sd_close_hit=True,
                                sd_close_window=(600, 720)),
    "Ep08.9_mm_leg": dict(draw_lock="off", mm_targets=True, mm_anchor="leg"),
    "Ep08.9_mm_ref": dict(draw_lock="off", mm_targets=True, mm_anchor="ref"),
    "L13_proj_breaker": dict(draw_lock="off", proj_breaker=True),
    "L13_proj_org": dict(draw_lock="off", proj_org_k=(1, 2)),
    "L13_proj_ext": dict(draw_lock="off", proj_ext=(1.27, 1.62)),
    "L14d_target_hygiene": dict(draw_lock="off", target_hygiene=("arrays", "htf", "wick")),
    "M8_org_reprice": dict(draw_lock="off", org_reprice=True),
    "M14.2_tgif_zone": dict(draw_lock="off", tgif=True, tgif_zone=True),
    "M14.2_tgif_zone_cap25": dict(draw_lock="off", tgif=True, tgif_zone=True, tgif_cap=0.25, tgif_stand_down=0.35),
    "M14.4_tgif_exits": dict(draw_lock="off", tgif=True, tgif_zone=True, tgif_exits=True),
    "X1_target_ltf_obs": dict(draw_lock="off", target_ltf_obs=True),
    "X1_keep_inner_levels": dict(draw_lock="off", keep_inner_levels=True, inner_min_pts=2.0),
    "Ep03.22_final_htf": dict(draw_lock="off", final_htf=True),
    "A10_void_targets": dict(draw_lock="off", void_targets=True),
    "A10_leg_start_target": dict(draw_lock="off", leg_start_target=True),
    "Ep01.21_inter_swing_target": dict(draw_lock="off", inter_swing_target=True),
    "A23_wick_tfs": dict(draw_lock="off", wick_tfs=("1h", "4h")),
    "A23_wick_read": dict(wick_read="exit", wick_days=3),
    "A23_wick_week_eth": dict(wick_week=True, wick_daily_src="eth", wick_days=2),
    "L16_adr_target": dict(draw_lock="off", adr_target=True, adr_frac=0.65),
    "L16_adr_early": dict(adr_early=True, adr_early_frac=0.8),
    "Ep03.19_mgmt_unit": dict(mgmt="unit"),
    "Ep04.12_target_order": dict(draw_lock="off", target_order=("eq", "daily", "vi"), daily_vi_targets=True, vi_arrays=True,
                                 ladder_fracs_bulk=(0.8, 0.1, 0.1)),
    "Ep04.12_ladder_news_day": dict(ladder_news_day=True),
    "Ep07.1_close_draw": dict(draw_lock="off", close_draw=True),
    "X10_am_tighten": dict(am_exit_mode="tighten"),                      # #8
    "X10_am_extras_off": dict(sb_model=True, ma_deuce=True, am_exit_extras=False),
    "B3_draw_lock_off": dict(draw_lock="off"),                           # #9
    "B3_lock_neutral_both": dict(draw_lock_neutral="both"),
    "B3_lock_live_levels": dict(draw_lock_levels="live"),
    "B3_lock_no_partials": dict(draw_lock_partials=False),
    "B3_lock_relock": dict(draw_relock=True),
    "B3_lock_near_cap": dict(draw_lock_near_cap=True),
    "B3_lock_min0": dict(draw_lock_min_pts=0.0),
    "B17.4_sloppy_off": dict(sloppy_mode="off"),                         # #10 owner default = stand_aside
    "B17.4_sloppy_nfp_week": dict(sloppy_tests=("big_prev", "chop", "nfp_week")),
    "B17.4_sloppy_scalp": dict(sloppy_mode="scalp"),
    "M1.4_ob_post_mss": dict(ob_entry="post_mss"),                       # #11
    "M1.4_ob_both": dict(ob_entry="both"),
    "M1.4_ob_both_cancel": dict(ob_entry="both", ob_entry_cancel_on_mss=True),
    "M1.4_ob_px_mt": dict(ob_entry_px="mt"),
    "M1.4_ob_px_range_top": dict(ob_entry_px="range_top"),
    "M1.4_ob_arm_touch": dict(ob_arm="touch"),
    "M1.4_ob_stop_ext": dict(ob_stop="ext"),
    "M1.4_ob_adds_off": dict(ob_adds=False),
    "E8_legacy_1pct_2pct": LEGACY_1PCT_2PCT,                             # #12
    "E8_risk_equity": dict(risk_basis="equity"),
    "DATA1_back_adjusted": dict(price_frame="back_adjusted"),            # #13
    "Ep02.2_round_off": dict(round_pools=False),
    "Ep02.2_round_25": dict(round_pool_step_pts=25.0),
    "M7.1_seen_old": dict(seen_from_created=False),                      # verified bugs
    "M7.1_pm_off_lunch": dict(pm_off_lunch=True),
    "M7.1_pm_judas_1330": dict(pm_judas_1330=True),
    "M1.2_displacement_1.5": dict(displacement_mult=1.5),
    "VI_arrays": dict(vi_arrays=True),                                   # shared helpers
    "M12_turtle_2023": dict(turtle_soup="2023"),
    "M12_turtle_2023_htf": dict(turtle_soup="2023", ts_need_htf=True),
    "B8_bias_flip": dict(htf_bias="flip"),
    # --- review fixes / not-built items of package owner_directives_and_bugs (2026-10-18) ------
    "A13.3_ob_both_breaker_mt": dict(ob_entry="both"),                   # #5/#6/#14 act only with an
    "A13.3_ob_both_breaker_mt_off": dict(ob_entry="both", breaker_mt_respect=False,   # FVG entry path
                                         breaker_mt_entry_floor=False),
    "A13.3_post_mss_breaker_mt_off": dict(ob_entry="post_mss", breaker_mt_respect=False,
                                          breaker_mt_entry_floor=False),
    "A13.3_floor_strict": dict(ob_entry="both", breaker_mt_floor_strict=True),
    "D6_breaker_leg": dict(ob_entry="both", breaker_zone="leg"),
    "D6_breaker_last": dict(ob_entry="both", breaker_zone="last"),
    "L17_round_5": dict(round_step_pts=5.0),
    "B17.4_sloppy_premium_run": dict(sloppy_mode="stand_aside", sloppy_tests=("big_prev", "chop", "nfp_week", "premium_run")),
    "B17.4_sloppy_fomc_week": dict(sloppy_mode="stand_aside", sloppy_tests=("big_prev", "chop", "nfp_week", "fomc_week")),
    "B17.4_sloppy_inside_bisi": dict(sloppy_mode="stand_aside", sloppy_tests=("big_prev", "chop", "nfp_week", "inside_bisi")),
    "B17.4_sloppy_all": dict(sloppy_mode="stand_aside", sloppy_tests=("big_prev", "chop", "nfp_week", "premium_run",
                                                                      "fomc_week", "inside_bisi")),
    "B8b_flip_pd3": dict(htf_bias="flip", flip_triggers=("ob_mt", "wk_dc", "flip_pd3")),
    "B8d_flip_close_above": dict(htf_bias="flip", flip_triggers=("ob_mt", "wk_dc", "flip_close_above")),
    "B8e_flip_thu_wopen": dict(htf_bias="flip", flip_triggers=("ob_mt", "wk_dc", "flip_thu_wopen")),
    "B8_flip_all": dict(htf_bias="flip", flip_triggers=("ob_mt", "wk_dc", "flip_pd3", "flip_close_above", "flip_thu_wopen")),
    "B8f_stop_flip_breaker": dict(ob_entry="both", stop_flip="breaker"),
    "B8f_stop_flip_smt": dict(stop_flip="smt"),
    "M12.1_turtle_2023_level": dict(turtle_soup="2023", ts_entry="level", ts_stop="ext"),
    "M12.1_turtle_2023_gap": dict(turtle_soup="2023", ts_stop="gap"),
    "M12.3_turtle_cc_limit": dict(turtle_soup="cc_limit"),
    "M12.3_turtle_cc_1h_ob": dict(turtle_soup="cc_1h_ob"),
    "M12.3_turtle_or60": dict(turtle_soup="or60"),
    "M12.4_turtle_external": dict(turtle_soup="external"),
    "M12.5_ts_gate_mss": dict(ts_gate_mss=True),
    "M3.10_sb_rebalance_ext10": dict(sb_model=True, sb_rebalance_ext=10.0),
    # --- package levels_detectors (one per new switch; name prefix = rule id) -----------------
    "B21_ipda_pools": dict(ipda_pools=True),
    "B21_ipda_next": dict(ipda_next=True),
    "B21_ipda_eq_day_skip": dict(ipda_eq_day="skip"),
    "B21_ipda_eq_day_tag": dict(ipda_eq_day="tag"),
    "A1_mss_ref_itl": dict(ob_entry="post_mss", mss_ref="itl"),
    "A1_mss_ref_ltl": dict(ob_entry="post_mss", mss_ref="ltl"),
    "A1_mss_ref_itl_no_fallback": dict(ob_entry="post_mss", mss_ref="itl", mss_ref_fallback="none"),
    "A1_mss_ref_fallback_highest": dict(ob_entry="post_mss", mss_ref="itl", mss_ref_fallback="highest"),
    "A2_sweep_ticks_off": dict(sweep_ticks=0.0),
    "A2_sweep_ticks_2": dict(sweep_ticks=2.0),
    "A2_pool_swings": dict(pool_swings=True),
    "A2_sb_draw_pools_only": dict(sb_model=True, sb_draw_pools_only=True),
    "A5_fvg_c2_dir_off": dict(fvg_c2_dir=False),
    "A5_fvg_quadrants": dict(fvg_quadrants=True),
    "A5_fvg_vi_extend": dict(ob_entry="both", fvg_vi_extend=True),
    "A5_fvg_skip_above_pool": dict(ob_entry="both", fvg_skip_above_pool=True),
    "A5_htf_ce_draw": dict(htf_ce_draw=True),
    "A5_htf_ce_draw_nolock": dict(htf_ce_draw=True, draw_lock="off"),
    "A5_fvg_q_hold": dict(ob_entry="both", fvg_q_hold=True),
    "A5_fvg_state_open": dict(ob_entry="both", fvg_state_filter=("open",)),
    "A5_fvg_keep_filled": dict(fvg_keep_filled=True),
    "B1_vi_targets": dict(vi_targets=True),
    "B1_wick_days3": dict(wick_days=3),
    "B1_no_draw_tag": dict(no_draw=True),
    "B1_skip_no_draw": dict(skip_no_draw=True),
    "L1_am_range_1200": dict(am_range_end=720),
    "L1_prev_am_pool": dict(prev_am_pool=True),
    "L1_session_priority": dict(session_priority=True, prev_am_pool=True),
    "L1_org_pools": dict(org_pools=True),
    "L2_daily_needs_array": dict(daily_level_needs_array=True),
    "L2_daily_needs_flow": dict(daily_level_needs_array=True, daily_level_needs_flow=True),
    "L2_pd_hl_eth": dict(pd_hl_session="eth"),
    "L2_pool_today_hl": dict(pool_today_hl=True),
    "L5_gap_quarters": dict(gap_quarters=True),
    "L5_nwog_skip_holiday": dict(nwog_skip_holiday=True),
    "L5_nwog_halfway": dict(nwog_halfway=True),
    "L5_nwog_halfway_nolock": dict(nwog_halfway=True, draw_lock="off"),
    "L5_gap_run_stop": dict(gap_run_stop=True),
    "L5_nwog_calendar_days": dict(nwog_trading_days=False),
    "L7_org_draw": dict(org_draw="draw"),
    "L7_org_draw_nolock": dict(org_draw="draw", draw_lock="off"),
    "L7_org_half_draw": dict(org_half_draw=True, draw_lock="off"),
    "L7_org_q_hold_tag": dict(org_q_hold=True, org_draw="tag"),
    "L7_org_days60": dict(org_days=60),
    "L10_wick_weekly": dict(wick_weekly=True),
    "L10_wick_both": dict(wick_both=True),
    "L10_wick_eth": dict(wick_session="eth"),
    "L10_wick_invalidate": dict(wick_invalidate=True),
    "L10_wick_partial": dict(wick_partial=True),
    "M2.1_pool_gaps_far": dict(pool_gaps=True),
    "M2.1_pool_gaps_ce": dict(pool_gaps=True, gap_pool_edge="ce"),
    "T2_release_open": dict(release_open=True),
    "T2_release_open_stop_open": dict(release_open=True, release_open_stop="open"),
    "T2_release_open_stop_wick": dict(release_open=True, release_open_stop="wick_ce"),
    "T2_bias_open_0930": dict(bias_open="0930"),
    "T2_bias_open_0830": dict(bias_open="0830"),
    "Ep01.5_breakaway_tag": dict(ob_entry="both", breakaway="tag"),
    "Ep01.5_breakaway_hold": dict(ob_entry="both", breakaway="hold"),
    "Ep01.5_breakaway_next_fvg": dict(ob_entry="both", breakaway="next_fvg"),
    "Ep01.6_breaker_cand_h": dict(ob_entry="both", breaker_cand_to="h"),
    "Ep01.6_breaker_entry_fallback": dict(ob_entry="post_mss", breaker_entry="fallback"),
    "Ep01.6_breaker_entry_prefer": dict(ob_entry="post_mss", breaker_entry="prefer"),
    "Ep02.8_vi_news_draw": dict(vi_arrays=True, vi_news_draw=True),
    "Ep03.3_vi_body_death": dict(vi_arrays=True, vi_body_death=True),
    "Ep05.1_breaker_levels": dict(ob_entry="both", breaker_levels=True),
    "Ep06.7_eq_pref_rank": dict(eq_pref="rank"),
    "Ep06.7_eq_pref_require": dict(eq_pref="require"),
    "Ep08.10_matrix_ict": dict(matrix_days="ict"),
    "Ep08.10_matrix_full": dict(matrix_full=True),
    "A3_eq_bodies": dict(eq_bodies=True),
    "A3_eq_rank": dict(eq_rank=True, eq_pref="rank"),
    "A3_eq_tol_025": dict(eq_tol_pts=0.25),
    "A3_eq_tol_1": dict(eq_tol_pts=1.0),
    "A7_imm_rebalance_or": dict(displacement_mult=1.5, imm_rebalance_disp="or", ob_entry="post_mss"),
    "A7_imm_rebalance_require": dict(imm_rebalance_disp="require", ob_entry="post_mss"),
    "A9_vi_min_gap1": dict(vi_arrays=True, vi_min_gap_pts=1.0),
    "A9_vi_stop": dict(ob_entry="both", vi_stop=True),
    "A9_vi_porous3": dict(ob_entry="both", vi_porous_n=3),
    "A9_vi_htf_draw": dict(vi_arrays=True, vi_htf_draw=True, draw_lock="off"),
    "A11_bpr_targets": dict(bpr_targets=True, bpr_max_gap_bars=12),
    "A11_bpr_abort": dict(bpr_abort=True),
    "A13.1_breaker_ll": dict(ob_entry="both", breaker_ll=True),
    "A13.5_breaker_time": dict(ob_entry="both", breaker_time="hl2"),
    "A13.5_breaker_time_all": dict(ob_entry="both", breaker_time="all"),
    "A15_mit_targets": dict(mit_targets=True),
    "A15_mit_targets_respect": dict(mit_targets=True, mit_body_respect=True),
    "D6_unicorn_pref_off": dict(ob_entry="both", unicorn_pref=False),
    "D21_monday_ce": dict(gap_mode="monday", monday_ce=True),
    "D21_nwog_quarters": dict(nwog_quarters=True),
    "D21_org_sweep": dict(org_sweep=True),
    "L3_or_extra": dict(or_extra=True),
    "L3_pw_pm_full_session": dict(pool_prev_week=True, pool_prev_month=True, pw_pm_full_session=True),
    "L8_vacuum_blocks": dict(vacuum_blocks=True),
    "Ep01.4_bpr_rule": dict(bpr_rule=True, bpr_max_gap_bars=12),
    "Ep08.1_wick_react_tag": dict(wick_react="tag"),
    "Ep08.1_wick_react_require": dict(wick_react="require"),
    "Ep08.1_daily_fvg_exact": dict(daily_fvg_exact=True),
    # --- review fixes to levels_detectors: new switches, old defaults, interpretive thresholds ------
    "B21_ipda_session_rth": dict(ipda_pools=True, ipda_session="rth"),
    "L2_daily_needs_array_any_tf": dict(daily_level_needs_array=True,
                                        daily_level_array_tfs=("1m", "5m", "15m", "30m", "1h", "4h", "D", "W", "M")),
    "A13.1_breaker_ll_off": dict(ob_entry="both", breaker_ll=False),
    "Ep01.6_breaker_cand_ext": dict(ob_entry="both", breaker_cand_to="ext"),
    "A15_legacy_order": dict(mit_targets=True, mit_legacy_order=True),
    "L7_org_half_draw_lock": dict(org_half_draw=True),
    "A9_vi_htf_draw_lock": dict(vi_arrays=True, vi_htf_draw=True),
    "B21_ipda_eq_frac_010": dict(ipda_eq_day="tag", ipda_eq_frac=0.10),
    "B21_ipda_eq_frac_025": dict(ipda_eq_day="tag", ipda_eq_frac=0.25),
    "B21_ipda_eq_days_20": dict(ipda_eq_day="tag", ipda_eq_days=20),
    "A5_fvg_quad_min_8": dict(fvg_quadrants=True, fvg_quad_min_pts=8.0),
    "A5_fvg_pool_gap_2": dict(ob_entry="both", fvg_skip_above_pool=True, fvg_pool_gap_pts=2.0),
    "B1_no_draw_adr_05": dict(no_draw=True, no_draw_adr=0.5),
    "B1_no_draw_adr_15": dict(no_draw=True, no_draw_adr=1.5),
    "L7_org_break_15": dict(org_draw="draw", org_break_min=15),
    "L7_org_break_60": dict(org_draw="draw", org_break_min=60),
    "L5_gap_run_tol_4": dict(gap_run_stop=True, gap_run_tol_pts=4.0),
    "A11_bpr_targets_any_pair": dict(bpr_targets=True, bpr_max_gap_bars=0),
    "A11_bpr_abort_gap12": dict(bpr_abort=True, bpr_max_gap_bars=12),
    # --- package setups_models (rule_coverage.md section 3; build_log.md). FVG-path switches run
    # with SM_POST (post_mss + no #9 lock + no #7 cap: post_mss with the owner lock / cap gave 0
    # trades on ES 2023H2, review); the MSS-gate switches also run under the default pre-break OB
    # order through ob_pre_gate ("_ob_cancel" = the default, "_ob_hold") -------------------------
    "A19_mss_ref_parent": dict(**SM_POST, mss_ref="parent"),
    "A19.2_mss_eq_wait": dict(**SM_POST, mss_eq_wait=True),
    "A19.4_on_side_tag": dict(**SM_POST, mss_on_side="tag"),
    "Ep04.7_on_side_require": dict(**SM_POST, mss_on_side="require"),
    "Ep08.4_mss_ref_origin": dict(**SM_POST, mss_ref="origin"),
    "A20_disp_mult2": dict(**SM_POST, disp_mult=2.0),
    "A20_disp_through_1": dict(**SM_POST, disp_through_pts=1.0),
    "A20_disp_fvg_after_break": dict(**SM_POST, disp_fvg_after_break=True),
    "A20_disp_all_sb": dict(sb_model=True, disp_mult=2.0, disp_follow=True, disp_fvg_after_break=True),
    "M0.4_disp_body_mult1": dict(**SM_POST, disp_body_mult=1.0),
    "M0.4_disp_follow": dict(**SM_POST, disp_follow=True),
    "Ep07.6_mss_max_bars6": dict(**SM_POST, mss_max_bars=6),
    "Ep07.6_mss_disp15": dict(**SM_POST, mss_disp=1.5),
    "Ep07.6_mss_ref_sibi": dict(**SM_POST, mss_ref_sibi=True),
    "Ep08.16_mss_ref_tf5": dict(**SM_POST, mss_ref_tf=5),
    "M1_am_htf_draw": dict(am_htf_draw=True),
    "M1_am_discount_array": dict(am_discount_array=True),
    "M1_stop_ob_near": dict(**SM_POST, stop_mode="ob_near"),
    "M1.1_mm_context_require": dict(mm_context="require"),
    "M1.1_daily_vi_targets": dict(vi_arrays=True, daily_vi_targets=True),
    "M1.3_speed_check": dict(**SM_POST, speed_check=True, speed_bars=3),
    "M1.3_body_low_cancel": dict(**SM_POST, body_low_cancel=True),
    "M2_no_breakout_fvg": dict(**SM_POST, no_breakout_fvg=True),
    "M2_stop_fvg_candle": dict(**SM_POST, stop_mode="fvg_candle"),
    "M2_stop_ce2": dict(**SM_POST, stop_mode="ce2"),
    "M2_add_leg_cut": dict(**SM_POST, add_leg_cut=True),
    "M2_m2_target": dict(**SM_POST, m2_target=True),
    "M2.3_fvg_pick_2022": dict(**SM_POST, fvg_pick="2022"),
    "M2.7_three_drives_require": dict(three_drives="require"),
    "M4_unicorn_open_only": dict(**SM_POST, unicorn_open_only=True),
    "M4_breaker_retest_add": dict(**SM_POST, breaker_retest_add=True),
    "M4.1_breaker_classic": dict(**SM_POST, breaker_entry="classic"),
    "M4.2_unicorn_rules": dict(**SM_POST, unicorn_rules=True),
    "M4.3_adv_breaker": dict(**SM_POST, adv_breaker=True),
    "M4.4_ts_breaker_pyramid": dict(turtle_soup="2023", ts_breaker_pyramid=True),
    "M4.5_cc_swings_breaker": dict(cc_swings="breaker"),
    "M4.5_cc_swings_failure": dict(cc_swings="failure", cc_fail_pts=5.0),
    "A14_unicorn_only": dict(**SM_POST, unicorn_only=True, unicorn_open_min=30),
    "Ep05.4_unicorn_overlap": dict(**SM_POST, unicorn_entry="overlap"),
    "Ep05.4_add_on_vi": dict(**SM_POST, add_on_vi=True),
    "Ep05.4_adds_in_breaker": dict(**SM_POST, adds_in_breaker=True),
    "M5_pm_last_hour_model": dict(**SM_POST, pm_last_hour_model=True),
    "M5.1_pm_ep01": dict(pm_ep01=True, last_hour_own_slot=True),
    "M5.2_last_hour_own_slot": dict(last_hour_own_slot=True),
    "M5.2_entry_arrays_vi_ob": dict(**SM_POST, entry_arrays=("vi", "ob")),
    "Ep01.13_last_hour_setup": dict(last_hour_setup=True),
    "Ep01.13_lh_parts": dict(last_hour_own_slot=True, lh_unengaged=True, lh_htf_done_skip=True),
    "Ep01.16_pm_4h_ce": dict(pm_4h_ce=True),
    "Ep01.17_lh_start_by_1525": dict(last_hour_own_slot=True, lh_start_by=925),
    "T10_moc_run": dict(moc_run=True, moc_cap_pts=10.0),
    "T10_moc_pool_exit": dict(moc_pool_exit=True),
    "M6_pm_reversal": dict(pm_reversal=True),
    "M7_pm_lunch_target": dict(**SM_POST, pm_lunch_target=True),
    "M7.2_pm_lunch_org": dict(pm_lunch_org=True),
    "M7.3_pm_judas_array": dict(pm_judas_array=True),
    "M10_ifvg_ce_stop3": dict(**SM_POST, ifvg_entries=True, ifvg_entry="ce", ifvg_stop_pts=3.0,
                              ifvg_min_risk_pts=2.0),
    "M10_ifvg_061": dict(**SM_POST, ifvg_entries=True, ifvg_061=True),
    "A8_ifvg_depth_hold": dict(**SM_POST, ifvg_entries=True, ifvg_depth=True, ifvg_hold=True),
    "A8_ifvg_after_htf": dict(**SM_POST, ifvg_entries=True, ifvg_after_htf=True),
    "M11a_ir_entries": dict(ir_entries=True),
    "M11b_cisd_ob_entries": dict(cisd_ob_entries=True),
    "M11c_wick_ce_entries": dict(wick_ce_entries=True),
    "M12_ts_need_flow": dict(turtle_soup="2023", ts_need_flow=True),
    "M12.2_ts_adds_breakers": dict(turtle_soup="2023", ts_adds_breakers=True),
    "Ep08.15_ts_max_run": dict(turtle_soup="2023", ts_need_htf=True, ts_max_run=15),
    "M13_ote_filter": dict(**SM_POST, ote="filter"),
    "M13_ote_limit_stop": dict(**SM_POST, ote="limit", ote_leg_stop=True),
    "M13_leg_pd_strict": dict(**SM_POST, leg_pd_strict=True, ote_stack_tag=True),
    # review fix: the study runs the SPX / NDX CFDs by default (SRC) - SPX is listed so the variant
    # is not inert by design there (ICT trades ES off the signal; the CFD stands in for it)
    "M16.1_smt_entry": dict(smt_entry=True, smt_exit=660, smt_entry_syms=("ES", "MES", "SPX")),
    "M16.1_smt_turtle": dict(smt_entry=True, smt_turtle=True, smt_entry_syms=("ES", "MES", "SPX")),
    "M16.2_sick_sister": dict(sick_sister=True),
    "Ep03.11_smt_pick_leader": dict(smt_pick="leader"),
    "Ep03.11_smt_pick_laggard": dict(smt_pick="laggard"),
    "B18.1_smt_min_gap1": dict(smt_min=1, smt_min_gap_pts=1.0),
    "B18.1_smt_rel_eq": dict(smt_min=1, smt_rel_eq=True),
    "B18_smt_need_array": dict(smt_min=1, smt_need_array=True),
    "B18.2_smt_windows": dict(smt_min=1, smt_windows=((570, 660), (720, 900)), smt_pre=True),
    "N6_news_profile": dict(news_profile="require"),
    "N6_news_ce_target": dict(news_ce_target=True),
    "N6_news_no_unicorn": dict(**SM_POST, news_no_unicorn=True),
    "T13_po3_hold_profiles": dict(po3_hold=True, profile_tags=True),
    "T13_nfp_sd_skip": dict(nfp_sd="skip"),
    "Ep04.3_require_judas": dict(require_judas=True, judas_window=60),
    "Ep04.3_po3_runner": dict(po3_runner=True),
    "Ep04.4_po3_bias_inclusive": dict(po3_require_bias=True, po3_inclusive=True),
    "Ep01.15_nest_tfs": dict(nest_tfs=("4h", "1h", "15m")),
    "Ep05.6_0800_ob_move": dict(pre_0700=True),            # test variant only (one observation)
    "Ep05.8_mmxm": dict(**SM_POST, mmxm_ctx=True, mmxm_breaker=True),
    "Ep01.22_clean_leg2": dict(**SM_POST, clean_leg=2, clean_body=0.5),
    "A18_reclaimed_ob": dict(**SM_POST, reclaimed_ob=True),
    "A24.2_reaper": dict(**SM_POST, reaper=True),
    "A24.2_reaper_confirm": dict(**SM_POST, reaper=True, reaper_confirm=True),
    "M0_candle_draw_daily": dict(candle_draw_bias="daily"),
    "M0_candle_draw_weekly": dict(candle_draw_bias="weekly"),
    "M0.5_entry_arrays_all": dict(ob_entry="post_mss", entry_arrays=("ob", "breaker", "ote", "wick_ce", "vi",
                                                                      "reclaimed_ob")),
    "M15_ma_deuce_full": dict(ma_deuce=True, md_big_candle=1.5, md_second=True, md_ladder=True, md_need_news=True,
                              md_eth=True, md_blocked=True),
    "M15_ma_deuce_ladder": dict(ma_deuce=True, md_ladder=True, md_second=True, md_eth=True),
    # --- setups_models review pass: the MSS gates on the default pre-break OB order (ob_pre_gate),
    # and the switches added by the review (build_log.md "setups_models review fixes") ------------
    "A20_disp_mult2_ob_cancel": dict(disp_mult=2.0),
    "A20_disp_mult2_ob_hold": dict(disp_mult=2.0, ob_pre_gate="hold"),
    "A20_disp_through_1_ob_cancel": dict(disp_through_pts=1.0),
    "M0.4_disp_body_mult1_ob_cancel": dict(disp_body_mult=1.0),
    "M0.4_disp_follow_ob_hold": dict(disp_follow=True, ob_pre_gate="hold"),
    "Ep07.6_mss_max_bars6_ob_cancel": dict(mss_max_bars=6),
    "Ep07.6_mss_disp15_ob_hold": dict(mss_disp=1.5, ob_pre_gate="hold"),
    "M1.3_speed_check_ob_cancel": dict(speed_check=True, speed_bars=3),
    "A19.2_mss_eq_wait_ob_hold": dict(mss_eq_wait=True, ob_pre_gate="hold"),
    "Ep01.22_clean_leg2_ob_hold": dict(clean_leg=2, clean_body=0.5, ob_pre_gate="hold"),
    "A19_mss_ref_parent_ob_hold": dict(mss_ref="parent", ob_pre_gate="hold"),
    "Ep08.4_mss_ref_origin_ob_hold": dict(mss_ref="origin", ob_pre_gate="hold"),
    "Ep08.4_mss_ref_origin_max": dict(**SM_POST, mss_ref="origin_max"),
    "A19.4_on_side_tag_ob": dict(mss_on_side="tag", ob_pre_gate="hold"),
    "D10_ob_pre_gate_hold": dict(ob_pre_gate="hold"),
    "M5.1_pm_ep01_adds": dict(pm_ep01=True, last_hour_own_slot=True, pm_ep01_adds=True),
    "M5.1_pm_ep01_strict": dict(pm_ep01=True, last_hour_own_slot=True, last_hour_strict=True),
    "M5_pm_last_hour_model_strict": dict(**SM_POST, pm_last_hour_model=True, last_hour_strict=True),
    "M5.2_lh_no_lock": dict(last_hour_own_slot=True, lh_no_lock=True),
    "T10_moc_run_synth_po3": dict(moc_run=True, synth_po3=True),
    "M16.2_sick_depth_eq": dict(sick_sister=True, sick_depth=0.5),
    "Ep05.8_mmxm_rel_eq": dict(**SM_POST, mmxm_ctx=True, mmxm_rel_eq=True),
    "A24.1_implied_fvg": dict(**SM_POST, implied_fvg=True),
    "M4.3_adv_breaker_pre": dict(adv_breaker_pre=True),
    "T13_cc_profile_tag": dict(cc_profile="tag"),
    "T13_cc_profile_gate": dict(cc_profile="gate"),
    # --- package entries_stops_sizing (one per new switch; name prefix = rule id) ----------------
    # FVG-path variants run with SM_POST (the default OB-before-break entry never uses them)
    "Ep08.17_stop_tick_off": dict(stop_tick_pts=0.0),                    # DEFAULT ON: the old 0.01 pad
    "Ep08.17_engage_range10": dict(engage_range_pts=10.0),
    "E6_stop_fvg_c1_low": dict(SM_POST, stop_mode="fvg_c1_low", max_risk_pts=25),
    "E6_stop_fvg_bodies": dict(SM_POST, stop_mode="fvg_bodies", max_risk_pts=25),
    "E6_stop_all_ineff": dict(SM_POST, stop_all_ineff=True, max_risk_pts=25),
    "E6_stop_all_ineff_no_wick": dict(SM_POST, stop_all_ineff=True, stop_ineff_wick=False, max_risk_pts=25),
    "E6_ce_stop_pad3": dict(SM_POST, entry="ce", ce_stop_pad_pts=3.0),
    "E6_nfp_stop_wide": dict(SM_POST, nfp_day=True, nfp_stop_wide=True, max_risk_pts=25),
    "E6c_stop_sweep": dict(SM_POST, stop_mode="sweep", max_risk_pts=25),
    "E6b_stop_fvg_candle": dict(SM_POST, stop_mode="fvg_candle"),
    "E6d_stop_all_ineff_ob": dict(stop_all_ineff=True, max_risk_pts=25),
    "E6f_stop_pad_3ticks": dict(stop_pad_ticks=3.0),
    "E6f_stop_pad_0ticks": dict(stop_pad_ticks=0.0001),
    "E6f_nfp_stop_wide_ob": dict(nfp_stop_wide=True, max_risk_pts=25),
    "Ep01.20_stop_fvg_open": dict(SM_POST, stop_mode="fvg_open", max_risk_pts=25),
    "Ep01.20_trail_pad_mohawk": dict(trail=True, mohawk_ticks=2.0),
    "Ep01.20_trail_ref_body": dict(trail=True, trail_ref="body"),
    "M2.5_stop_ob_mt_pure": dict(SM_POST, stop_mode="ob_mt_pure", max_risk_pts=25),
    "M2.5_stop_fvg_candle": dict(SM_POST, stop_mode="fvg_candle"),
    "M2.5_stop_ce2": dict(SM_POST, stop_mode="ce2"),
    "A4_mohawk2": dict(mohawk_ticks=2.0),
    "A4_mohawk4_post": dict(SM_POST, mohawk_ticks=4.0),
    "A4_sweep_body": dict(sweep_body=True),
    "A12_ob_zone_range": dict(ob_zone="range"),
    "A12_ob_zone_sensitive": dict(ob_zone="sensitive"),
    "A12_ob_zone_sensitive_stub10": dict(ob_zone="sensitive", ob_stub_frac=0.1),
    "A12_mt_close_stop": dict(mt_close_stop=True),
    "A12_ob_disp_mult2": dict(SM_POST, ob_disp_mult=2.0),
    "A12_ob_cisd_tag": dict(ob_cisd="tag"),
    "A12_ob_cisd_cancel": dict(ob_cisd="cancel"),
    "A12_ob_targets_1m": dict(ob_targets_1m=True),
    "A12_opp_ob_mt": dict(ob_targets_1m=True, opp_ob_mt=True),
    "Ep02.3_mt_close_stop_post": dict(SM_POST, mt_close_stop=True),
    "A13.4_breaker_entry_classic": dict(SM_POST, breaker_entry="classic"),
    "Ep05.5_breaker_entry_fallback": dict(SM_POST, breaker_entry="fallback"),
    "M1.4_ob_entry_pre_break": dict(ob_entry="pre_break"),
    "M2.4_no_new_extreme": dict(no_new_extreme=True),
    "M2.4_no_new_extreme_post": dict(SM_POST, no_new_extreme=True),
    "E2_entry_edge_1tick": dict(SM_POST, entry="edge_1tick"),
    "E2_entry_iofed": dict(SM_POST, entry="iofed"),
    "E2_entry_iofed_q75": dict(SM_POST, entry="iofed", iofed_ref="q75"),
    "E2_entry_ladder": dict(SM_POST, entry="ladder", max_risk_pts=25),
    "E2_sb_entry_edge_1tick": dict(sb_model=True, sb_entry="edge_1tick"),
    "E2_sb_entry_iofed": dict(sb_model=True, sb_entry="iofed"),
    "D11_entry_edge_1tick": dict(SM_POST, entry="edge_1tick"),
    "D11_entry_ladder_532": dict(SM_POST, entry="ladder", entry_ladder_fracs=(0.5, 0.3, 0.2), max_risk_pts=25),
    "D11_run_cancel_last": dict(run_cancel="last"),
    "D11_run_cancel_off": dict(run_cancel="off"),
    "D11_run_cancel_old_test": dict(run_cancel_fresh=False),      # 2026-12-03 fix off: any print at t1 drops the order, even a rung the leg traded before the order was armed
    "D12_leg_ote_62_79": dict(leg_pd=0.38, leg_pd_min=0.21),            # fixed: the OTE band (62-79% retrace)
    "D12_leg_pd_min": dict(SM_POST, leg_pd_min=0.21),
    "D12_add_cutoff25": dict(add_cutoff=0.25),
    "A21.3_ote_limit_cancel": dict(SM_POST, ote="limit", ote_cancel=True, max_risk_pts=40),
    "A21.3_leg_depth_tag": dict(SM_POST, leg_depth_tag=True),
    "E5_evolve_fvg": dict(SM_POST, evolve_fvg=True),
    "E5_wait_structural": dict(SM_POST, wait_structural=True, max_risk_pts=12),
    "E1_stop_cc": dict(SM_POST, entry_order="stop_cc"),
    "E1_add_order_market": dict(add_order="market"),
    "E3_fill_through1": dict(fill_through=1.0),
    "E3_exit_fill_through1": dict(exit_fill_through=1.0),
    "E3_fill_through1_sb": dict(sb_model=True, fill_through=1.0, exit_fill_through=1.0, ma_deuce=True),
    "E4_retrace_closed": dict(SM_POST, retrace_candle="closed"),
    "E4_retrace_intrabar": dict(SM_POST, retrace_candle="intrabar"),
    "Ep04.6_mo_tol1": dict(mo_tol_pts=1.0),
    "Ep03.9_ob_px_open": dict(ob_entry_px="open"),
    "Ep03.9_ob_px_high": dict(ob_entry_px="high"),
    "Ep08.5_ob_entries_fallback": dict(SM_POST, ob_entries="fallback"),
    "Ep08.5_ob_entries_prefer": dict(SM_POST, ob_entries="prefer"),
    "Ep07.2_vi_entries": dict(SM_POST, vi_entries=True, max_risk_pts=25),
    "Ep07.2_ep07_preset": dict(PRESET_EP07),
    "Ep07.4_vi_stop": dict(SM_POST, vi_stop=True, vi_hold=True),
    "Ep07.4_vi_hold": dict(SM_POST, vi_hold=True),
    "A16_prop_entry": dict(SM_POST, prop_entry=True),
    "A16_prop_mt_exit": dict(SM_POST, prop_mt_exit=True, prop_zone="body"),
    "L14b_irl_fvg_ob_void": dict(SM_POST, irl_entries=("fvg", "ob", "void"), max_risk_pts=25),
    "L14b_irl_void_only": dict(SM_POST, irl_entries=("void",), max_risk_pts=25),
    "L14b_erl_range_swings": dict(erl_range_swings=True),
    "L14b_erl_exits_only": dict(erl_exits_only=True),
    "E9_size_news_eve": dict(size_rules=("news_eve",)),
    "E9_size_fomc_week": dict(size_rules=("fomc_week",)),
    "E9_size_august": dict(size_rules=("august",)),
    "E9_size_all_down": dict(size_rules=("news_eve", "fomc_week", "august", "against_macro", "decoupled", "low_prob")),
    "E9_size_up_bpr_htf": dict(size_up_rules=("bpr", "htf_target")),
    "E10_loss_halving": dict(loss_halving=True),
    "E10_loss_halving_floor1_8": dict(loss_halving=True, halving_floor=0.125, winback_frac=1.0),
    "E10_no_max_after_loss": dict(no_max_after_loss=True),
    "Ep08.12_after_loss_half": dict(after_loss_mult=0.5),
    "Ep08.12_after_loss_no_adds": dict(after_loss_adds=False),
    "E11_max_contracts_6_16": dict(max_contracts_initial=6, max_contracts_total=16, units_per_contract=1),
    "E12_add_points_ce": dict(add_points="ce"),
    "E12_add_cutoff25": dict(add_cutoff=0.25),
    "E12_adds_off_nfp_default": dict(nfp_no_adds=False),                 # DEFAULT ON: adds also on NFP days
    "E12_no_adds_nfp_alias": dict(no_adds_nfp=True),
    "E12b_add_arrays_vi_ifvg": dict(add_arrays=("vi", "ifvg"), ifvg_entries=True),
    "E12b_add_arrays_ob_breaker": dict(add_arrays=("ob", "breaker"), ob_adds=False),
    "E12b_add_hold": dict(add_hold=True),
    "E12c_add_low_end": dict(add_low_end=True),
    "E12e_add_cut_eq": dict(add_cut="eq"),
    "E12e_add_cut_leg75": dict(add_cut="leg75"),
    "E12e_add_cut_eq_leg": dict(add_cut="eq", add_cut_ref="leg"),
    "E12f_decoupled_no_adds": dict(decoupled_no_adds=True),
    "E12f_low_prob_no_adds": dict(low_prob_no_adds=True, low_prob_tests=("against_bias", "no_htf")),
    "Ep01.18_add_on_retest": dict(add_on="retest"),
    "Ep01.18_add_on_breaker": dict(SM_POST, add_on="breaker"),
    "Ep01.19_add_body_stop": dict(add_body_stop=True),
    "Ep04.10_add_fvg_low": dict(add_fvg_low=True),
    "E12_add_fvg_low_end": dict(add_fvg_low_end=True),
    "Ep02.2_add_htf_fvg_off": dict(add_arrays=()),                       # owner #7 revised: the add zone is the default
    "Ep02.2_add_htf_fvg_extra_risk": dict(htf_add_extra_risk_pct=0.005),  # the add may use 0.5% above the 1.3% cap
    "E12e_add_cutoff25_progress": dict(add_cutoff=0.25, add_cutoff_read="progress"),   # the other reading of the 25% line
    "E9_size_up_cap": dict(size_up_rules=("bpr", "htf_target"), size_up_cap_pct=0.005),   # a real 1.5x (cap 1.8%)
    "E12f_nfp_day_adds_blocked": dict(nfp_day=True, nfp_no_adds=True),   # NFP days traded: no pyramiding (default rule)
    "E12f_nfp_day_adds_allowed": dict(nfp_day=True, nfp_no_adds=False),  # NFP days traded and pyramided
    # --- package management_exits (name prefix = rule id) ---------------------------------------------------------
    "M2.6_add_in_pd": dict(add_in_pd=True),
    "M2.6_add_cutoff25_fixed_leg": dict(add_cutoff=0.25, add_cut_ref="leg", add_leg_at_fill=True),
    "M2.6_add_cutoff25_leg_at_arming": dict(add_cutoff=0.25, add_cut_ref="leg", add_leg_at_fill=False),
    "M2.6_pool_size_rank": dict(pool_size_rank=True),
    "X4_be_pad_cost": dict(be_pad_pts=0.5, be_cost_pad=True),
    "X4_be_t1": dict(be_on="t1"),
    "X4_sb_follows_be_t1": dict(sb_model=True, ma_deuce=True, extras_be_on="follow", be_on="t1"),
    "X4_extras_follow_be_expansion": dict(sb_model=True, ma_deuce=True, extras_be_on="follow"),
    "X4_extras_follow_be_after_mss": dict(sb_model=True, ma_deuce=True, extras_be_on="follow", be_on="after_mss"),
    "X4_extras_follow_be_stall": dict(sb_model=True, ma_deuce=True, extras_be_on="follow", be_on="stall"),
    "X4_extras_follow_be_pool": dict(sb_model=True, ma_deuce=True, extras_be_on="follow", be_on="pool"),
    "X4_extras_follow_be_off": dict(sb_model=True, ma_deuce=True, extras_be_on="follow", be_on="off"),
    "D14_be_after_mss": dict(be_on="after_mss"),
    "D14_be_stall": dict(be_on="stall"),
    "D14_be_off": dict(be_on="off"),
    "D14_ladder_trail_off": dict(ladder_trail="off"),
    "D14_ladder_trail_hit": dict(ladder_trail="hit"),
    "D14_ladder_trail_prior": dict(ladder_trail="prior"),
    "Ep03.15_be_pool": dict(be_on="pool"),
    "X5a_trail_pad_025": dict(trail_pad_pts=0.25),
    "X5a_trail_pad_100": dict(trail_pad_pts=1.0),
    "X5a_trail_breakaway": dict(trail_breakaway=True),
    "Ep03.10_trail_first_fvg": dict(trail_first_fvg=True),
    "Ep03.10_first_fvg_fail": dict(first_fvg_fail=True),
    "Ep03.10_first_fvg_trail_and_fail": dict(trail_first_fvg=True, first_fvg_fail=True),
    "X5a_ladder_trail_breakaway": dict(ladder_trail="breakaway", trail_after=1),
    "X5a_ladder_trail_breakaway_after2": dict(ladder_trail="breakaway", trail_after=2),
    "Ep03.20_trail_after2": dict(trail_after=2),
    "Ep03.20_trail_measuring": dict(ladder_trail="measuring", trail_after=2),
    "X5c_day_trade_open": dict(trade_type="day", day_stop="open"),
    "X5c_day_trade_wick_ce": dict(trade_type="day", day_stop="wick_ce"),
    "X6_fvg_abort_legacy": dict(fvg_abort=True, fvg_abort_mode="legacy"),
    "X6_fvg_abort_body": dict(fvg_abort=True, fvg_abort_body=True),
    "X7a_pd3_fixed": dict(pd3_exit=True),
    "X7a_pd3_dynamic": dict(pd3_exit=True, pd3_dynamic=True),
    "X7a_pd3_legacy": dict(pd3_exit=True, pd3_legacy=True),
    "X7a_pd3_fvg_only": dict(pd3_exit=True, pd3_list=("fvg",)),
    "X7b_pd3_half": dict(pd3_half=True),
    "X7c_fails3_trades": dict(session_stop_after_fails=3, reentry_half=True),
    "X7c_fails3_arrays": dict(session_stop_after_fails=3, session_fail_mode="arrays", reentry_half=True),
    "X7c_fails2_trades_sb": dict(session_stop_after_fails=2, sb_model=True, reentry_half=True),
    "X8b_leg_mt_exit": dict(leg_mt_exit=True),
    "X8c_ir_eq_wick": dict(ir_eq_exit=True),
    "X8c_ir_eq_body": dict(ir_eq_exit=True, ir_eq_wick=False),
    "X8d_prop_exit": dict(prop_exit=True),
    "X8e_offside_open": dict(offside_exit=True),
    "X8e_offside_wick_ce": dict(offside_exit=True, offside_level="wick_ce"),
    "X8g_meander4": dict(meander_bars=4),
    "X8g_meander8": dict(meander_bars=8),
    "X9_time_stop_bars2": dict(time_stop_min=0, time_stop_bars=2),
    "X9a_time_stop_leg_high": dict(time_stop_min=10, time_stop_ref="leg_high"),
    "X9a_time_stop_array_far": dict(time_stop_min=10, time_stop_ref="array_far"),
    "X9d_time_stop_half": dict(time_stop_min=10, time_stop_frac=0.5),
    "X9_time_stop_sb_md": dict(time_stop_min=10, sb_model=True, ma_deuce=True),
    "X9c_far_edge2": dict(far_edge_min=2),
    "X9c_far_edge2_all": dict(far_edge_min=2, far_edge_frac=1.0),
    "X10b_am_bulk_1100": dict(am_bulk_t=660, am_bulk_frac=0.8),
    "X10b_am_bulk_1000": dict(am_bulk_t=600, am_bulk_frac=0.8),
    "X10c_smt_hold_1030": dict(smt_hold_until=630, smt_hold_exit=True, am_bulk_t=600),
    "X11c_pm_consol_1400": dict(pm_consol_exit=840),
    "X12_obj_stop_draw": dict(obj_stop=True),
    "X12_obj_stop_htf_ce": dict(obj_stop=True, obj_source="htf_ce"),
    "X13a_reverse_in_session": dict(reverse_in_session=True),
    "X13a_lost_side_session": dict(reverse_after_loss=False, lost_side_session=True),
    "X13a_loss_ends_morning": dict(loss_ends_morning=True, sb_model=True),
    "X13b_reentry_half_gated": dict(reentry_half=True, reentry_gate=True),
    "X13b_reentry_half_gated_fomc_ok": dict(reentry_half=True, reentry_gate=True, reentry_fomc_ok=True),
    "D18_reentry_half_loss_risk": dict(reentry_half=True, reentry_risk="loss"),
    "D18_reentry_lock_target": dict(reentry_half=True, reentry_lock_r=2.0, reentry_target_r=3.0),
    "X14b_chop_one_win": dict(chop_one_win=True, sloppy_tests=("chop",)),
    "X14d_no_trade_after_win": dict(no_trade_after_win=True, sb_model=True, ma_deuce=True),
    "Ep04.13_done_if_target": dict(done_if_target=True),
    "Ep07.5_add_downclose": dict(add_mode="downclose"),
    "Ep07.5_tp_upclose": dict(tp_upclose=True),
    "Ep07.7_body_exit_fixed": dict(ep07_body_exit=True, ep07_body_fixes=True),
    "Ep07.7_body_exit_first_build": dict(ep07_body_exit=True, ep07_body_fixes=False),
    "T11_late_cutoff_off": dict(late_cutoff=0),
    "B18.3_smt_pick_leader": dict(smt_pick="leader"),
    # --- management_exits review fixes: one variant per switch the review listed + the new ones --------------------
    "M2.6_add_pd_level_03": dict(add_in_pd=True, add_pd_level=0.3),
    "M2.6_add_in_pd_low_end": dict(add_in_pd=True, add_fvg_low=True),
    "M2.6_add_in_pd_ep01_adds": dict(add_in_pd=True, pm_ep01_adds=True),
    "D14_be_stall_3bars": dict(be_on="stall", be_stall_bars=3),
    "D14_be_stall_min_r_05": dict(be_on="stall", be_stall_min_r=0.5),
    "Ep03.10_first_fvg_fail_after_t1": dict(first_fvg_fail=True, first_fvg_fail_after_t1=True),
    "X6_fvg_abort_tf1": dict(fvg_abort=True, fvg_abort_tf=1),
    "X6_fvg_abort_tf15": dict(fvg_abort=True, fvg_abort_tf=15),
    "X7a_pd3_n2": dict(pd3_exit=True, pd3_n=2),
    "X7a_pd3_n4": dict(pd3_exit=True, pd3_n=4),
    "X7b_pd3_half_033": dict(pd3_half=True, pd3_half_frac=0.33),
    "X7b_pd3_half_067": dict(pd3_half=True, pd3_half_frac=0.67),
    "X9_time_stop_extras_off": dict(time_stop_min=10, time_stop_extras=False, sb_model=True, ma_deuce=True),
    "X9a_time_stop_leg_high_sb_md": dict(time_stop_min=10, time_stop_ref="leg_high", sb_model=True, ma_deuce=True),
    "X9a_time_stop_array_far_sb_md": dict(time_stop_min=10, time_stop_ref="array_far", sb_model=True, ma_deuce=True),
    "X6_abort_sb_md": dict(fvg_abort=True, sb_model=True, ma_deuce=True),
    "X7a_pd3_sb_md": dict(pd3_exit=True, sb_model=True, ma_deuce=True),
    "X8b_leg_mt_exit_sb_md": dict(leg_mt_exit=True, sb_model=True, ma_deuce=True),
    "X8e_offside_sb_md": dict(offside_exit=True, sb_model=True, ma_deuce=True),
    "X8g_meander4_sb_md": dict(meander_bars=4, sb_model=True, ma_deuce=True),
    "X9c_far_edge2_sb_md": dict(far_edge_min=2, sb_model=True, ma_deuce=True),
    "Ep03.10_first_fvg_fail_sb_md": dict(first_fvg_fail=True, sb_model=True, ma_deuce=True),
    "X6_invalidations_extras_off": dict(fvg_abort=True, pd3_exit=True, sb_model=True, ma_deuce=True, invalidations_extras=False),
    "X7c_stops_one_way": dict(no_trade_after_win=True, sb_model=True, ma_deuce=True, stops_passes=1),
    "X14d_no_trade_after_win_two_way": dict(no_trade_after_win=True, sb_model=True, ma_deuce=True),
    "X13a_reverse_in_session_lost_side": dict(reverse_in_session=True, reverse_after_loss=False, lost_side_session=True),
    "X13a_reverse_in_session_reentry_gate": dict(reverse_in_session=True, reentry_half=True, reentry_gate=True),
    "D18_reentry_stop_only": dict(reentry_half=True, reentry_stop_only=True),
    "Ep04.13_done_target_1030": dict(done_if_target=True, done_target_before=630),
    "B18.3_smt_bias_tag": dict(smt_bias="tag"),
    "B18.3_smt_bias_filter": dict(smt_bias="filter"),
    "B18.3_smt_exit_against": dict(smt_exit_against=True),
    "B18.3_smt_exit_against_bank": dict(smt_exit_against=True, smt_bank=True),
    # --- package news_calendar_times (rule_coverage.md section 3; build_log.md) ----------------------------
    "N1_nfp_first_hour_off": dict(nfp_first_hour=False, pre_0900=True, ma_deuce=True),
    "N1_nfp_first_hour": dict(nfp_first_hour=True, pre_0900=True, ma_deuce=True),
    "D8_nfp_day_from_1000": dict(nfp_day_from=600),
    "D8_nfp_week_block": dict(nfp_week_block=True),                      # the blocked() fix: relative to the real NFP date
    "N3_fomc_flat_off": dict(fomc_flat=0),
    "N3_fomc_flat_before_1330": dict(fomc_flat_before=810),
    "N3_fomc_eve_risk_half": dict(fomc_eve_risk=0.5),
    "N3.4_pre_fomc_risk_half": dict(pre_fomc_risk=0.5),
    "N3_skip_pre_fomc": dict(skip_pre_fomc=True),
    "N3_fomc_after_am_block": dict(fomc_after_am_block=True),
    "D8_skip_post_fomc_am": dict(skip_post_fomc_am=True),
    "N3.5_fomc_reentry_ok": dict(fomc_no_reentry=False),
    "N3.2_fomc_am_recipe": dict(fomc_am="recipe"),
    "N3.2_fomc_am_skip": dict(fomc_am="skip"),
    "N3.3_fomc_only_am_tag": dict(fomc_only_am="tag"),
    "N3.3_fomc_only_am_scalp": dict(fomc_only_am="scalp"),
    "N3.3_fomc_only_am_skip": dict(fomc_only_am="skip"),
    "N3.1_fomc_pm_block_from_1400": dict(fomc_pm_block_from=840),
    "N3.1_fomc_observe_defer": dict(fomc_observe="defer"),
    "N3.1_fomc_observe_judas": dict(fomc_observe="judas"),
    "N3.1_sb_fomc_pm": dict(sb_model=True, sb_fomc_pm=True),
    "N3_fomc_whipsaw_skip_london": dict(fomc_whipsaw_skip_london=True, london_kz=True, sb_model=True, sb_london=True),
    "M9.2_fomc_judas": dict(fomc_judas=True),
    "M9.2_fomc_judas_stage2": dict(fomc_judas=True, fomc_stage2_cont=True),
    "M9.2_fomc_judas_1425": dict(fomc_judas=True, fomc_judas_end=865),
    "N4_pre_cpi_small": dict(pre_cpi="small"),
    "N4_pre_cpi_skip": dict(pre_cpi="skip"),
    "D9_skip_pre_cpi": dict(skip_pre_cpi=True),
    "N4_pre_flat_0830_sb_london_md": dict(pre_flat_0830=True, sb_model=True, sb_london=True, ma_deuce=True),
    "N4_flat_0830_extras_off": dict(flat_0830_extras=False, sb_model=True, sb_london=True, ma_deuce=True),
    "N5_news_claims": dict(news_claims=True),
    "N5_news_conf_board": dict(news_conf_board=True),
    "N5_news_minutes": dict(news_minutes=True),
    "N5_news_claims_minutes": dict(news_claims=True, news_minutes=True),
    "Ep02.1_wait_0945_off": dict(wait_0945=False),
    "N5.4_skip_two_drivers": dict(skip_two_drivers=True),
    "N5.4_two_driver_gate_off": dict(two_driver_gate=False, pre_0900=True),
    "N5.5_fed_chair_skip": dict(fed_chair_skip_am=True),
    "N4_pre_cpi_small_03": dict(pre_cpi="small", pre_cpi_risk=0.3),
    "T4_or_deep_win_1000": dict(or_no_entry=True, or_deep=True, or_deep_win=(580, 600)),
    "T8_lunch_win_1150": dict(lunch=True, lunch_win=(700, 800), lunch_exit=790),
    "T8_lunch_exit_1200": dict(lunch=True, lunch_exit=720),
    "N1_nfp_first_hour_ny_kz": dict(nfp_first_hour=True, ny_kz_futures=True, am_from_0830=True),
    "N5.6_skip_auction_am": dict(skip_auction_am=True),
    "M9_news_judas_block": dict(news_judas="block"),
    "M9.1_news_judas_wait": dict(news_judas="wait"),
    "M9.1_news_judas_ref30": dict(news_judas="wait", news_judas_ref_min=30),
    "T4_or_no_entry": dict(or_no_entry=True),
    "T4_or_no_entry_1030": dict(or_no_entry=True, or_end=630),
    "D1_or_no_entry_news1000": dict(or_no_entry=True, or_no_entry_news1000=True),
    "T4_or_deep": dict(or_no_entry=True, or_deep=True),
    "D1_or_deep_pd33": dict(or_no_entry=True, or_deep=True, or_deep_pd=0.33),
    "T4_or_bias_judas": dict(or_bias="judas"),
    "T4_or_bias_close": dict(or_bias="close"),
    "T4_or_bias_tag": dict(or_bias="judas", or_bias_filter=False),
    "T4_or_wide": dict(or_wide=True),
    "T4_or_wide_1000": dict(or_wide=True, or_wide_end=600, or_wide_adr=0.4),
    "T5_pre_0820": dict(pre_0820=True),
    "Ep01.10_am_from_0830": dict(am_from_0830=True),
    "Ep01.10_am_from_0830_pre_0820": dict(am_from_0830=True, pre_0820=True),
    "Ep06.1_ny_kz_futures": dict(ny_kz_futures=True),
    "Ep06.1_london_kz": dict(london_kz=True),
    "Ep06.1_london_kz_0100": dict(london_kz=True, london_kz_start=60),
    "T8_lunch": dict(lunch=True),
    "T8_lunch_pm_carry": dict(lunch=True, pm_carry_draw=True),
    "T8_pm_carry_draw": dict(pm_carry_draw=True),
    "T8_draw_done_skip": dict(draw_done_skip=True),
    "T9_pm_skip_after_1430": dict(pm_skip_after=870),
    "T9_pm_skip_after_lh": dict(pm_skip_after=870, pm_skip_lh=True),
    "T9_pm_bad_am_1345": dict(pm_bad_am_start=825),
    "T9_pm_continue_am_tag": dict(pm_continue_am="tag"),
    "T9_pm_continue_am_filter": dict(pm_continue_am="filter"),
    "T9_pm_ob_entry_tag": dict(pm_ob_entry="tag"),
    "T9_pm_ob_entry_require": dict(pm_ob_entry="require"),
    "T7_macro_gate": dict(macro_gate=True),
    "Ep07.8_macro_only_0950": dict(macro_only="0950"),
    "Ep07.8_macro_only_0950_start": dict(macro_only="0950", macro_by="start"),
    "Ep07.8_macro_only_all": dict(macro_only="all"),
    "T7_macro_done_skip": dict(macro_gate=True, macro_done_skip=True),
    "T7_macro_done_skip_adr05": dict(macro_gate=True, macro_done_skip=True, run_done_adr=0.5),
    "T7_moc_htf_done": dict(moc_htf_done=True),
    # --- package day_week_context (rule_coverage.md section 3; build_log.md) --------------------------------
    "B11_inside_week_tag": dict(b11_inside_week="tag"),
    "B11c_inside_week_scalp": dict(b11_inside_week="scalp"),
    "B11c_inside_week_scalp_1day": dict(b11_inside_week="scalp", b11_inside_week_days=1),
    "B11c_inside_day_expansion": dict(b11_inside_expansion="no_chop_skip"),
    "B11c_inside_day_expansion_tag": dict(b11_inside_expansion="tag"),
    "B11b_outside_day_block": dict(outside_day_rule="block"),
    "B11b_outside_day_block_no_mirror": dict(outside_day_rule="block", outside_day_mirror=False),
    "B11_nr_tags": dict(nr_tags=("nr3", "nr7", "inside_body"), nr_expansion="tag"),
    "B11_nr_expansion": dict(nr_tags=("nr7",), nr_expansion="no_chop_skip"),
    "B11_nr_expansion_nr3": dict(nr_expansion="tag"),                       # NR3 / NR7 count without nr_tags
    "B17.4_daily_range_tag": dict(daily_range_regime="tag"),
    "B17.4_daily_range_scalp": dict(daily_range_regime="scalp", drr_days=4, drr_net_frac=0.6),
    "B17.4_daily_range_skip": dict(daily_range_regime="skip", drr_range_mult=3.0),
    "B17.4_daily_range_all_tests": dict(daily_range_regime="skip", drr_tests=("range", "inside_bisi", "premium_run")),
    "B15_org_tell_tag": dict(org_tell="tag"),
    "B15_org_tell_filter": dict(org_tell="filter"),
    "B15_org_tell_filter_wait": dict(org_tell="filter", org_tell_wait=True, org_tell_level=0.25),
    "B15_org_bias_gap_filter": dict(org_bias_gap="filter"),
    "B15_org_bias_gap_filter_react": dict(org_bias_gap="filter", org_bias_src="react", org_gap_fill_frac=0.25),
    "B16_sunday_scenario_tag": dict(sunday_scenario="tag"),
    "B16_sunday_scenario_filter": dict(sunday_scenario="filter"),
    "B16_sunday_no_gap_trade": dict(sunday_scenario="filter", sunday_no_gap_trade=True),
    "B16_sunday_scenario_filter_away2": dict(sunday_scenario="filter", sunday_away_mult=2.0, sunday_min_gap_pts=2.0),
    "N7.1_skip_holiday_eve": dict(skip_holiday_eve=True),
    "N7.1_skip_holiday_eve_bank": dict(skip_holiday_eve=True, holiday_eve_bank=True),
    "N7.1_early_close_flat_off": dict(early_close_flat=False),
    "N7.2_post_holiday_am_off": dict(skip_post_holiday_am=False),
    "N7.2_post_holiday_pre_open": dict(post_holiday_pre_open=True),
    "N7.2_post_holiday_pm_sync": dict(post_holiday_pm_sync=True),
    "N7.3_holiday_week_thu_fri": dict(holiday_week_thu_fri="trade", nfp_week_block=True),
    "N7.4_year_first_am_from_1000": dict(year_first_am_from=600),
    "Ep02.7_first_day_wait_1015": dict(first_day_wait=615),
    "Ep02.7_first_day_skip_am": dict(first_day_skip_am=True),
    "Ep01.8_low_vol_inside_scalp": dict(low_vol_inside="scalp"),
    "Ep01.8_low_vol_inside_skip": dict(low_vol_inside="skip", low_vol_holiday_adj=True),
    "N7.5_roll_week_half": dict(roll_risk=0.5),
    "N7.5_roll_week_src_data": dict(roll_week_src="data", roll_risk=0.5),
    "N7.5_roll_week_src_either": dict(roll_week_src="either", skip_roll_week=True),
    "N7.5_skip_roll_week": dict(skip_roll_week=True),
    "N7.6_august_half": dict(august_risk=0.5),
    "N7.6_august_half_last_two_weeks": dict(august_risk=0.5, august_from_day=15),
    "N7.6_skip_august": dict(skip_august=True, august_from_day=15),
    "N8.1_consol_skip_off": dict(consol_skip=False),
    "N8.2_trend_recipe_tag": dict(trend_recipe="tag"),
    "N8.2_trend_recipe_high_news_only": dict(trend_recipe="tag", trend_news=("high",)),
    "N8.2_trend_recipe_only": dict(trend_recipe="only"),
    "N8.2_trend_recipe_side": dict(trend_recipe="side", trend_contract=True, trend_small_frac=1.0, trend_array_days=3),
    "N8.3_consol_day_tag": dict(consol_day_rules="tag"),
    "N8.3_consol_predictors_report_auction": dict(consol_day_rules="tag", consol_predictors=("no_report", "auction")),
    "N8.3_consol_day_apply": dict(consol_day_rules="apply"),
    "N8.3_consol_pm_pools_on": dict(consol_day_rules="apply", consol_pm_pools=("pd", "on")),
    "N8.3_consol_day_apply_2pred": dict(consol_day_rules="apply", consol_min_predictors=2, consol_or_frac=0.35,
                                         consol_am_out=720, consol_pm_rule=False, consol_eq_tol=0.2),
    "N8.4_big_day_am_skip": dict(big_day_am_skip=True),
    "N8.4_big_day_am_skip_2x": dict(big_day_am_skip=True, big_day_range_mult=2.0, big_day_org_frac=0.3),
    "N8.5_expansion_due": dict(expansion_due=True),
    "N8.5_expansion_targets": dict(expansion_due=True, expansion_targets=(1.5, 2.0), expansion_frac=0.8),
    "N8.5_adr_basis_eth": dict(adr_basis="eth", expansion_due=True),
    "N8.6_sd_no_hold": dict(sd_no_hold=True),
    "N8.6_sd_no_hold_context": dict(sd_no_hold=True, sd_context_required=True, sd_week_news=False),
    "N8.6_sd_week_skip": dict(sd_week_skip="skip", sd_week_months=(7, 8)),
    "N8.6_sd_week_tag": dict(sd_week_skip="tag"),
    "N9.2_eve_draw": dict(eve_draw=True),
    "N9.2_pre_draw_pm": dict(pre_draw_pm=True, eve_draw=True),
    "N9.3_objective_done_skip": dict(objective_done_skip=True),
    "N9.4_min_on_range": dict(min_on_range_frac=0.3),
    "N9.4_min_on_range_globex": dict(min_on_range_frac=0.4, on_range_from="globex"),
    "N9.4_min_raid_pts": dict(min_raid_pts=2.0),
    "N9.4_min_raid_pts_london": dict(min_raid_pts=1.0, raid_ref="london"),
    "N9.5_macro_no_move": dict(macro_no_move=True),
    "N9.5_macro_no_move_pm": dict(macro_no_move=True, macro_no_move_pm=True, macro_move_pts=1.0, macro_ref_min=20,
                                    macro_no_move_wins=((590, 610),), macro_no_move_pm_wins=((890, 910),)),
    "N9.6_london_adr_skip_off": dict(london_adr_skip=0.0),
    "N9.6_london_adr_win_0800": dict(london_adr_win=(120, 480)),             # the earlier 02:00-08:00 window
    "N9.6_london_adr_skip_06": dict(london_adr_skip=0.6, london_adr_win=(120, 570)),
    "N10.2_monday_skip": dict(monday_mode="skip"),
    "N10.2_monday_pm_only": dict(monday_mode="pm_only"),
    "N10.2_monday_obvious": dict(monday_mode="obvious"),
    "D20_monday_small_range": dict(monday_small_range=0.6),
    "N10.2_tue_off_monday": dict(tue_off_monday="filter"),
    "N10.2_tue_off_monday_tag": dict(tue_off_monday="tag"),
    "N10.3_pool_mon_wed": dict(pool_mon_wed=True),
    "N10.3_mon_wed_extreme_tag": dict(mon_wed_extreme="tag"),
    "N10.3_thu_fri_break_side": dict(thu_fri_break="side"),
    "N10.4_friday_slow_split_off": dict(friday_slow_split=False),
    "N10_friday_first_pool": dict(friday_first_pool=True),
    "N10.4_friday_objective_scalp": dict(friday_objective="scalp"),
    "N10.4_friday_objective_skip": dict(friday_objective="skip"),
    "N10.4_friday_week_done_draw": dict(friday_week_done="draw"),
    "N10.4_friday_week_done_trades": dict(friday_week_done="trades"),
    "N10_strong_thu_no_long": dict(strong_thu_no_long=True),
    "N10_strong_thu_no_long_mirror": dict(strong_thu_no_long=True, strong_thu_mirror=True, strong_thu_mult=0.8, strong_thu_frac=0.3),
    "N10.4_no_fri_after_strong_thu": dict(no_fri_after_strong_thu=True),
    "T14_tue_week_extreme_side": dict(tue_week_extreme="side"),
    "T14_tue_week_extreme_tag": dict(tue_week_extreme="tag"),
    "M14_tgif_model": dict(tgif_model=True),
    "M14_tgif_model_skip_zone": dict(tgif_model=True, tgif_model_skip=("tgif_zone",)),
    "M14.1_tgif_htf_array": dict(tgif=True, tgif_htf_array=True),
    "M14.1_tgif_htf_array_4h": dict(tgif=True, tgif_htf_array=True, tgif_htf_tfs=("4h",)),
    "M14.3_tgif_timing": dict(tgif=True, tgif_timing=((600, 720), (810, 900))),
    "M14.3_tgif_week_sweep": dict(tgif=True, tgif_week_sweep=True),
    "X10d_am_range_skip_pm": dict(am_range_skip_pm=0.8),
    "X15d_week_done_on_draw": dict(week_done_on_draw="skip"),
    "X15d_week_done_nearest": dict(week_done_on_draw="skip", week_done_pick="nearest", week_done_levels=("pwh", "pwl")),
    "X15d_week_done_tag": dict(week_done_on_draw="tag"),
    "D19_max_3_week_in_engine": dict(max_trades_week=3, sb_model=True, ma_deuce=True),
    "D19_no_pm_after_win_be_loses": dict(no_pm_after_am_win=True, be_counts_as_win=False),
    "B23_seasonal_tag": dict(seasonal_tag=True),
    "B23_seasonal_map_flat": dict(seasonal_tag=True, seasonal_map=("cons",) * 12),
    "B23_seasonal_two_samples": dict(seasonal_tag=True, seasonal_map_b=("bear", "bull", "cons", "bull", "bull", "cons", "bull", "cons", "bear", "bull", "bull", "bull"),
                                       seasonal_fail_day=5),
    "X16_journal_tags_off": dict(journal_tags=False),
    # ---- package bias_htf (name prefix = rule id; the look-ahead test runs each one alone) ----
    "B2_ordered_pick": dict(draw_lock_pick="ordered"),
    "B2_htf_bias_ordered": dict(htf_bias="ordered"),
    "B2_draw_ext_target": dict(draw_lock_pick="ordered", draw_ext_target=True),
    "B3_largest_pick": dict(draw_lock_pick="largest"),
    "B3_want_all_engines_draw": dict(htf_bias="draw", want_all_engines=True),
    "B3_want_main_only_draw": dict(htf_bias="draw", want_all_engines=False),
    "B3_judas_filter": dict(judas_required="filter"),
    "B3_judas_tag": dict(judas_required="tag"),
    "B6_iof": dict(htf_bias="iof"),
    "B6_combo2": dict(htf_bias="combo2"),
    "B6_iof_days5": dict(htf_bias="iof", iof_days=5, iof_min=1),
    "L14_draw_first": dict(draw_first="session"),
    "L14_draw_first_no_cond": dict(draw_first="session", draw_first_skip=("cond",)),
    "L14a_draw_first_pick_only": dict(draw_first="session", draw_first_skip=("hygiene", "ext", "cond")),
    "L14_conf_hygiene": dict(target_hygiene=("htf",), htf_ce_draw=True, vi_htf_draw=True, vi_arrays=True),
    "L14c_matrix_tf_lower": dict(matrix_tf_lower=True),
    "L14e_cond_draw": dict(cond_draw=True),
    "B7_how_rule_tag": dict(how_rule="tag"),
    "B20.1_cot_tag_tag": dict(cot_tag="tag"),
    "B20.3_wpr_tag_tag": dict(wpr_tag="tag"),
    "B10_mwd_nest_tag": dict(mwd_nest="tag"),
    "B17.5_smt_both_tag": dict(smt_both="tag"),
    "L14e_cond_draw_umbrella": dict(draw_first="session", cond_draw=True),
    "B2_draw_ext_target_nearest": dict(draw_ext_target=True),
    "B3_bias_neutral_scalp": dict(htf_bias="combo2", bias_neutral="scalp"),
    "B3_bias_neutral_both": dict(htf_bias="combo2", bias_neutral="both"),
    "B5_news_topdown_tag": dict(news_topdown="tag", vi_arrays=True),
    "B5_weekly_gate_tag": dict(weekly_gate="tag"),
    "B9_objective_neutral_both": dict(htf_bias="combo", objective_neutral="both"),
    "B17.3_objective_met_stop_both": dict(objective_met_stop="both"),
    "B17_neutral_gate_range_market_tag": dict(neutral_gate=("range_market",), neutral_gate_mode="tag"),
    "B17_neutral_gate_range_market_skip": dict(neutral_gate=("range_market",), neutral_gate_mode="skip"),
    "B19.3_bond_range_skip": dict(bond_range="skip"),
    "B17.5_decoupled_skip": dict(decoupled_mode="skip", decouple_corr=0.97),

    "A21_pd_zone_third": dict(htf_bias="pd", pd_zone="third"),
    "A21_pd_zone_ote": dict(htf_bias="pd", pd_zone="ote"),
    "A21_pd_zone_deep": dict(htf_bias="pd", pd_zone="deep"),
    "A21.2_day_pd_20d": dict(htf_bias="pd", day_pd="20d"),
    "A21.2_pd20_bias": dict(htf_bias="pd20"),
    "A21.4_pd_bodies_off": dict(htf_bias="pd", day_pd="20d", pd_body_multiday=False),
    "B5_weekly_gate_filter": dict(weekly_gate="filter"),
    "B5_weekly_gate_bias": dict(htf_bias="wk"),
    "B5_news_topdown_side": dict(news_topdown="side", vi_arrays=True),
    "B5_bellwether_filter": dict(bellwether_15m="filter"),
    "B5_bellwether_tag": dict(bellwether_15m="tag"),
    "B7_ob_mt_bias": dict(htf_bias="ob_mt"),
    "B7_how_rule_no_long": dict(how_rule="no_long"),
    "B7_how_rule_no_short": dict(how_rule="no_short"),
    "B7_how_rule_both": dict(how_rule="both"),
    "B8_flip_all_triggers": dict(htf_bias="flip", flip_triggers=("ob_mt", "wk_dc", "flip_pd3", "flip_close_above", "flip_thu_wopen")),
    "B9_objective_neutral_day": dict(htf_bias="combo", objective_neutral="day"),
    "B9_objective_neutral_week": dict(htf_bias="combo", objective_neutral="week"),
    "B9_bias_persist2": dict(htf_bias="combo", bias_persist=2),
    "B9_next_array_on_fail": dict(htf_bias="combo", next_array_on_fail=True),
    "B10_mwd_bias": dict(htf_bias="mwd"),
    "B10_mwd_nest_filter": dict(htf_bias="mwd", mwd_nest="filter"),
    "B13_weekly_open_sun18": dict(weekly_open="sun18"),
    "B13_weekly_open_mon00": dict(weekly_open="mon00"),
    "B13_weekly_open_either": dict(weekly_open="either"),
    "B14.1_nwog_regime_scalp": dict(nwog_regime="scalp"),
    "B14.1_nwog_regime_skip": dict(nwog_regime="skip", nwog_returns_cons=1),
    "B14.2_nwog_converge_skip": dict(nwog_regime="skip", nwog_converge_pts=40.0),
    "B14.3_nwog_bias_filter": dict(nwog_bias="filter"),
    "B14.3_nwog_bias_ce": dict(htf_bias="nwog", nwog_bias_reclaim="ce"),
    "B17_neutral_gate_fifty": dict(neutral_gate=("fifty_fifty",), neutral_gate_mode="skip"),
    "B17_neutral_gate_premium_chop": dict(neutral_gate=("premium_chop",), neutral_gate_mode="skip"),
    "B17_neutral_gate_draw_delivered": dict(neutral_gate=("draw_delivered",), neutral_gate_mode="skip"),
    "B17_neutral_gate_range_market": dict(neutral_gate=("range_market",), neutral_gate_mode="scalp"),
    "B17_neutral_gate_decoupled": dict(neutral_gate=("decoupled",), neutral_gate_mode="skip", decouple_corr=0.97),
    "B17.1_neutral_5050_armed": dict(neutral_5050="armed"),
    "B17.1_neutral_5050_react": dict(neutral_5050="react"),
    "B17.3_objective_met_stop_day": dict(objective_met_stop="day"),
    "B17.3_objective_met_stop_week": dict(objective_met_stop="week"),
    "B17.5_decoupled_scalp": dict(decoupled_mode="scalp", decouple_corr=0.97),
    "B17.5_smt_both_skip": dict(smt_both="skip"),
    "B19_intermarket_model": dict(intermarket_model=True),
    "B19.1_dxy_gate_block": dict(dxy_gate="block"),
    "B19.3_bond_range_scalp": dict(bond_range="scalp"),
    "B19.3_bond_dir_filter": dict(bond_dir="filter"),
    "B20_cot_oi_model": dict(cot_oi_model=True),
    "B20.1_cot_tag_filter": dict(cot_tag="filter"),
    "B20.2_oi_tag": dict(oi_tag="tag"),
    "B20.3_wpr_tag_filter": dict(wpr_tag="filter"),
    "B22_qshift_tag": dict(qshift_tag=True),
    "B22_qshift_size_half": dict(qshift_size=0.5),
    "M0.1_bias_candle_D": dict(htf_bias="candle", bias_candle="D"),
    "M0.1_bias_candle_W": dict(htf_bias="candle", bias_candle="W"),
    "M0.1_bias_candle_D_midnight": dict(htf_bias="candle", bias_candle="D", bias_candle_open="midnight"),
    "M0.1_bias_candle_W_midnight": dict(htf_bias="candle", bias_candle="W", bias_candle_open="midnight"),
    "D15_smt_pick_trend": dict(smt_pick="trend"),
    "D15_one_market": dict(one_market=True),
    "D22_bias_open_src_spy": dict(bias_open_src="spy"),
    "D22_bias_open_src_es_map": dict(bias_open_src="es_map"),
    "Ep02.6_no_narrative_scalp": dict(no_narrative_scalp=True),
    "Ep03.12_draw_pd": dict(htf_bias="draw_pd", vi_arrays=True),
    "Ep03.12_mmbm_zone_filter": dict(mmbm_zone="filter"),
    "Ep06.6_midnight_target": dict(midnight_target=True),
    "Ep06.6_midnight_confirm_filter": dict(midnight_confirm="filter", htf_bias="combo"),
    "Ep06.6_midnight_below_ok": dict(midnight_confirm="tag", midnight_below_ok=True),
    "Ep08.2_chop_skip": dict(chop_mode="skip"),
    "Ep08.2_chop_scalp": dict(chop_mode="scalp"),
    "Ep08.3_bias_open_all": dict(bias_open="all"),
    "L14c_react_tf_tag": dict(react_tf_tag=True),
    "M0.1_bias_candle_tag": dict(bias_candle_tag=True),
    "A21_pd20_column_only": dict(cond_pd_tags=True),
    "Ep08.2_chop_skip_day": dict(chop_mode="skip_day"),
    "B14.3_nwog_bias_tag": dict(nwog_bias="tag"),
    "B14.2_nwog_converge_shrink": dict(nwog_regime="tag", nwog_converge_mode="shrink"),
}
# --- package silver_bullet (sb_model.py): one variant per switch, the Silver Bullet alone (name prefix = rule id) ---------
SB_ONLY = dict(sb_model=True, am=(0, 0), pm=(0, 0))
_SB_DECISIONS = {
    "M3_sb_only": dict(SB_ONLY),
    "M3_sb_mss_not_required": dict(SB_ONLY, sb_mss_required=False),
    "M3.3_sb_need_mss_off": dict(SB_ONLY, sb_need_mss=False),
    "D2_sb_fvg_in_window": dict(SB_ONLY, sb_fvg_in_window=True),
    "D2_sb_fvg_from_0945": dict(SB_ONLY, sb_fvg_from=585),
    "D2_sb_evolve_off": dict(SB_ONLY, sb_evolve=False),
    "D2_sb_mss_mode_wick": dict(SB_ONLY, mss_mode="wick"),
    "D2_sb_mt_mode_range": dict(SB_ONLY, mt_mode="range"),
    "E2_sb_entry_ce": dict(SB_ONLY, sb_entry="ce"),
    "gap16_sb_fvg_pick_first": dict(SB_ONLY, sb_fvg_pick="first"),
    "gap16_sb_fvg_pick_any_in_leg": dict(SB_ONLY, sb_fvg_pick="any_in_leg"),
    "gap17_sb_cancel_ticks3": dict(SB_ONLY, sb_cancel_ticks=3),
    "gap17_sb_cancel_sticky_off": dict(SB_ONLY, sb_cancel_sticky=False),
    # windows (T6, M3.1, gap 14)
    "T6_sb_london": dict(SB_ONLY, sb_london=True),
    "T6_sb_0700": dict(SB_ONLY, sb_0700=True),
    "T6_sb_last_hour": dict(SB_ONLY, sb_last_hour=True),
    "T6_sb_all_windows": dict(SB_ONLY, sb_london=True, sb_0700=True, sb_last_hour=True),
    "gap14_sb_moc_extra": dict(SB_ONLY, sb_moc_extra=True),
    "M3.1_sb_extra_pm2": dict(SB_ONLY, sb_extra=("pm2",)),
    "M3.1_sb_extra_early": dict(SB_ONLY, sb_extra=("early",)),
    # count (M3, M3.9, gap 14, gap 7)
    "M3_sb_one_per_day": dict(SB_ONLY, sb_london=True, sb_one_per_day=True),
    "M3.9_sb_cascade": dict(SB_ONLY, sb_london=True, sb_cascade=True),
    "M3.9_sb_one_market": dict(SB_ONLY, sb_one_market=True),
    "gap14_sb_max_per_window2": dict(SB_ONLY, sb_max_per_window=2),
    "gap14_sb_adds": dict(SB_ONLY, sb_adds=True),
    "gap7_sb_am_done": dict(SB_ONLY, sb_am_done=True),
    "gap7_sb_imm_tag": dict(SB_ONLY, sb_imm_tag=True),
    # direction filters
    "M3.2_sb_draw_first": dict(SB_ONLY, sb_draw_first=True),
    "SBdir_draw_first_day_dir_lock": dict(SB_ONLY, sb_draw_first=True, sb_day_dir="lock"),
    "SBdir_draw_first_day_dir_free": dict(SB_ONLY, sb_draw_first=True, sb_day_dir="lock", sb_day_dir_delivered="free"),
    "SBdir_day_dir_first_trade": dict(SB_ONLY, sb_day_dir="first_trade"),
    "L14g_sb_pw_pools_off": dict(SB_ONLY, sb_pw_pools=False),
    "L14g_sb_ote_draw": dict(SB_ONLY, sb_ote_draw=True),
    "L14g_sb_htf_fallback": dict(SB_ONLY, sb_draw_first=True, sb_htf_fallback=True),
    "L14g_sb_htf_targets": dict(SB_ONLY, sb_htf_targets=True),
    "M3.3_sb_use_bias_combo": dict(SB_ONLY, htf_bias="combo", bias_neutral="both", sb_use_bias=True),
    "SBdir_sb_weekly_require": dict(SB_ONLY, sb_weekly="require"),
    "SBdir_sb_weekly_tag": dict(SB_ONLY, sb_weekly="tag"),
    "SBdir_sb_weekly_skip_neutral": dict(SB_ONLY, sb_weekly="require", sb_weekly_neutral="skip"),
    "SBdir_sb_sync_require": dict(SB_ONLY, sb_sync="require"),
    "SBdir_sb_sync_dir": dict(SB_ONLY, sb_sync="require", sb_sync_mode="dir"),
    "SBdir_sb_spotty_skip": dict(SB_ONLY, sb_spotty="skip"),
    "SBdir_sb_spotty_tag": dict(SB_ONLY, sb_spotty="tag"),
    "SBdir_sb_disp_pts_1": dict(SB_ONLY, sb_disp_pts=1.0),
    "SBdir_sb_disp_leg_3": dict(SB_ONLY, sb_disp_leg_pts=3.0),
    "SBdir_sb_disp_range_2": dict(SB_ONLY, sb_disp_range_mult=2.0),
    # trigger / entry arrays
    "M3.5_sb_need_sweep": dict(SB_ONLY, sb_need_sweep=True),
    "M3.5_sb_sweep_max_2": dict(SB_ONLY, sb_sweep_max_pts=2.0),
    "gap5_sb_sweep_alt_discount": dict(SB_ONLY, sb_need_sweep=True, sb_sweep_alt="discount_array"),
    "gap6_sb_bpr_exclude": dict(SB_ONLY, sb_bpr_exclude=True),
    "gap21_sb_cons_wait": dict(SB_ONLY, sb_cons_wait=True),
    "gap18_sb_lrc_tag": dict(SB_ONLY, sb_lrc_mult=2.0, sb_lrc_mode="tag"),
    "gap18_sb_lrc_wait": dict(SB_ONLY, sb_lrc_mult=2.0, sb_lrc_mode="wait"),
    "gap18_sb_lrc_skip": dict(SB_ONLY, sb_lrc_mult=2.0, sb_lrc_mode="skip"),
    "gap13_sb_premise_htf_array": dict(SB_ONLY, sb_premise="htf_array"),
    "gap13_sb_premise_smt": dict(SB_ONLY, sb_premise="smt"),
    "gap13_sb_premise_either": dict(SB_ONLY, sb_premise="either"),
    "gap22_sb_nwog_tag": dict(SB_ONLY, sb_nwog_expansion="tag"),
    "gap22_sb_nwog_require": dict(SB_ONLY, sb_nwog_expansion="require"),
    "gap1_sb_ifvg_add": dict(SB_ONLY, sb_ifvg="add"),
    "gap1_sb_ifvg_prefer": dict(SB_ONLY, sb_ifvg="prefer"),
    "gap1_sb_ifvg_market": dict(SB_ONLY, sb_ifvg="prefer", sb_ifvg_market=True),
    "gap1_sb_ifvg_reaper": dict(SB_ONLY, sb_ifvg="add", sb_ifvg_reaper=True),
    "gap1_sb_ifvg_breaker_stop": dict(SB_ONLY, sb_ifvg="prefer", sb_ifvg_stop="breaker"),
    "gap9_sb_ob_entry": dict(SB_ONLY, sb_draw_first=True, sb_entry_arrays=("fvg", "ob")),
    "gap10_sb_confluence_tag": dict(SB_ONLY, sb_entry_arrays=("fvg", "confluence")),
    "gap10_sb_confluence_entry": dict(SB_ONLY, sb_entry_arrays=("fvg", "confluence"), sb_conf_mode="entry"),
    "gap15_sb_reverse_after_target": dict(SB_ONLY, sb_ote_draw=True, sb_reverse_after_target=True),
    "gap20_sb_simple": dict(SB_ONLY, sb_simple=True, sb_ote_draw=True),
    # stop (M3.8, gap 19, 045)
    "M3.8_sb_stop_fvg2": dict(SB_ONLY, sb_stop="fvg2"),
    "M3.8_sb_stop_entry_candle": dict(SB_ONLY, sb_stop="entry_candle"),
    "M3.8_sb_stop_fvg_ce": dict(SB_ONLY, sb_stop="fvg_ce"),
    "gap19_sb_stop_swing": dict(SB_ONLY, sb_stop="swing"),
    "gap19_sb_max_stop4_skip": dict(SB_ONLY, sb_max_stop_pts=4.0, sb_wide="skip"),
    "gap19_sb_max_stop4_size": dict(SB_ONLY, sb_max_stop_pts=4.0, sb_wide="size"),
    "E5_sb_abort_045": dict(SB_ONLY, sb_abort=True),
    # room (L15, gaps 2, 3) and exits (M3.11, gap 8)
    "L15_sb_room_mode_draw": dict(SB_ONLY, sb_room_mode="draw"),
    "gap2_sb_room10_overshoot3": dict(SB_ONLY, sb_room_pts=10.0, sb_room_overshoot_pts=3.0),
    "gap3_sb_room_untaken": dict(SB_ONLY, sb_room_untaken=True),
    "gap3_sb_org_chop": dict(SB_ONLY, sb_org_chop=True),
    "gap3_sb_org_chop_scalp": dict(SB_ONLY, sb_org_chop=True, sb_fail_mode="scalp"),
    "M3.11_sb_gap424": dict(SB_ONLY, sb_mgmt="gap424"),
    "M3.11_sb_ladder": dict(SB_ONLY, sb_mgmt="ladder"),                          # SB package review: the ladder exits
    "M3.11_sb_layered057": dict(SB_ONLY, sb_mgmt="layered057"),                  # (= gap424: an alias, kept for the record)
    "M3.3_sb_use_bias_po3": dict(SB_ONLY, htf_bias="combo", bias_neutral="both", sb_use_bias=True, use_bias=True),   # the PO3 test
    "review_sb_no_overlap_off": dict(SB_ONLY, sb_last_hour=True, sb_no_overlap=False),   # two SB positions at once (double risk)
    "review_sb_stop_entry_candle": dict(SB_ONLY, sb_stop="entry_candle"),        # 086 stop from the last closed bar (no look-ahead)
    "review_sb_conf_tol": dict(SB_ONLY, sb_entry_arrays=("fvg", "ob", "confluence"), sb_conf_mode="entry", sb_conf_min=3, sb_conf_tol_pts=2.0),
    "review_sb_cons_bars": dict(SB_ONLY, sb_cons_wait=True, sb_cons_bars=4),
    "review_sb_windows_shifted": dict(SB_ONLY, sb_windows=((600, 650), (840, 890))),
    "M3.11_sb_runner_if_weekly": dict(SB_ONLY, sb_runner=True, sb_runner_if_weekly=True),
    "gap8_sb_supercharge": dict(SB_ONLY, sb_runner=True, sb_supercharge=True),
}
DECISIONS.update(_SB_DECISIONS)
# caption-gap pass, levels_detectors #1/3 (digests/rulebook_gaps/*.md): one variant per switch, name prefix = the gap id. The FVG-path
# variants run the post-MSS entry (SM_POST) so the new entry zones can arm; look-ahead tests: tests/test_caption_gap_ld1.py.
_LD1_DECISIONS = {
    "X3-l8-vb-exhaustion-gap": dict(vacuum_blocks=True, vb_context=True),
    "X3-b21-ipda-anchor_month": dict(ipda_pools=True, ipda_anchor="month"),
    "X3-b21-ipda-anchor_swing": dict(ipda_pools=True, ipda_anchor="swing"),
    "B21-ipda-windows-arrays": dict(ipda_arrays_first20=True),
    "X3-b5-15m-pools-5m-gaps": dict(pool_swings=True, pool_tf=15),
    "X3-b10-topdown-transposition": dict(topdown_targets=True),
    "N8-consolidation-builds-orders": dict(consol_pools=True),
    "A11-bpr-one-pass-definition_single": dict(bpr_def="single_range", bpr_targets=True, bpr_abort=True),
    "A11-bpr-one-pass-definition_both": dict(bpr_def="both", bpr_targets=True, bpr_abort=True, bpr2_trail=True, bpr2_cont_trigger=True),
    "A11-bpr-one-pass-definition_two_candle": dict(bpr_def="single_range", bpr_targets=True, bpr2_two_candle=True),
    "X-efficient-delivery-two-pass": dict(two_pass_state=True, fvg_targets=True),
    "X-efficient-delivery-two-pass_shield2": dict(two_pass_state=True, fvg_targets=True, shield_passes=2),
    "A12-ob-candle-selection_original": dict(ob_pick="original"),
    "A12-ob-candle-selection_largest_body": dict(ob_pick="largest_body"),
    "A12-ob-candle-selection_blend_in_htf": dict(ob_pick="blend_in_htf"),
    "A12-ob-candle-selection_skip_encapsulated": dict(ob_skip_encapsulated=True),
    "A12-consolidation-ob-open-level": dict(cons_ob_open=True, entry_arrays=("cons_ob_open",), **SM_POST),
    "A8-inversion-any-pd-array": dict(inversions=("ob", "breaker", "vi", "org", "nwog"), **SM_POST),
    "A12-mt-all-blocks-ce-all-gaps": dict(mit_targets=True, mit_mt_invalid=True),
    "A13-breaker-candle-selection_last": dict(breaker_candle="last", breaker_entry="fallback", **SM_POST),
    "A13-breaker-candle-selection_extreme_body": dict(breaker_candle="extreme_body", breaker_body_swing=True, breaker_entry="fallback", **SM_POST),
    "A13-breaker-zone-extent_blend": dict(breaker_zone="blend", breaker_entry="fallback", **SM_POST),
    "A13-breaker-zone-extent_leg_disruptor": dict(breaker_zone="leg_disruptor", breaker_entry="fallback", **SM_POST),
    "A6-breakaway-identification_context": dict(breakaway="hold", breakaway_def="context", **SM_POST),
    "A6-breakaway-identification_context_wide": dict(breakaway="hold", breakaway_def="context", breakaway_ctx_pts=20.0, **SM_POST),
    "A6-breakaway-identification_second_mss": dict(breakaway="hold", breakaway_def="second_mss", **SM_POST),
    "A5-caffeine-bar-bisi": dict(single_bar_fvg_strict=True, **SM_POST),
    "A5-broken-fvg-reclaim": dict(fvg_reclaim=True, **SM_POST),
    "B5-htf-arrays-anchor-transpose": dict(htf_entry_arrays=(15, 60), **SM_POST),
    "N-initial-fvg-reference": dict(initial_fvg=("day", "week", "mon10")),
    "A9-vi-definition-no-wick-condition": dict(vi_arrays=True, vi_wick_overlap=False, vi_entries=True),
    "A9-vi-definition-no-wick-condition_multi": dict(vi_arrays=True, vi_wick_overlap=False, vi_multi=True, vi_entries=True),
    "A9-vi-delivery-state_overlap": dict(vi_arrays=True, vi_dead_rule="overlap", vi_targets=True),
    "A9-vi-delivery-state_two_sided": dict(vi_arrays=True, vi_two_sided_draw=True, vi_targets=True),
    "A9-daily-vi-forward-levels": dict(vi_flip_support=True),
    "A9-daily-vi-forward-levels_entries": dict(vi_flip_support=True, vi_flip_entries=True),
    "A16-propulsion-context-sequence_cc04_008": dict(pb_def="cc04_008", prop_entry=True, **SM_POST),
    "A16-propulsion-context-sequence_cc09_008": dict(pb_def="cc09_008", prop_entry=True, **SM_POST),
    "A17-rejection-block-levels_open_close": dict(rb_level="open_close", rb_targets="ladder"),
    "A17-rejection-block-levels_close": dict(rb_level="close", rb_targets="ladder", rb_ce_level=True),
    "A21-dealing-range-energetic-swing": dict(leg_anchor="energetic"),          # acts through leg_pd (the Params default 0.5)
    "A23-wick-quarter-strength": dict(wick_quarters=True, wick_bias_line=True, judas_wick_cap=True),
    "confluence-stacked-arrays": dict(converge_rank=True, **SM_POST),
    "A3-diagonal-support-is-liquidity": dict(diag_pools=True),
    "A3-diagonal-support-is-liquidity_4": dict(diag_pools=True, diag_min_swings=4),
}
DECISIONS.update(_LD1_DECISIONS)
# caption-gap pass, levels_detectors #2/3 (digests/rulebook_gaps/*.md): one variant per switch, name prefix = the gap id; look-ahead
# tests: tests/test_caption_gap_ld2.py (+ the per-variant ES run of test_bias_htf_lookahead.py).
_LD2_DECISIONS = {
    "A2-which-old-high": dict(active_old_pool=True),
    "A2-round-number-pool_confluence": dict(round_pool_mode="confluence"),
    "A2-round-number-pool_tag_only": dict(round_pool_mode="tag_only"),
    "A3-engineered-liquidity": dict(engineered_pools=True),
    "L1-rth-session-pools": dict(rth_pool_spent=True, extra_pools=True),
    "L3-midnight-session-opening-ranges": dict(session_ors=((0, 30), (0, 60), (120, 30), (810, 30))),
    "L5-partial-redelivery": dict(nwog_rebalanced=True),
    "L5-cfd-nwog-mapping_monday_0930": dict(nwog_cfd_src="monday_0930"),
    "L5-cfd-nwog-mapping_sunday_else_monday": dict(nwog_cfd_src="sunday_else_monday"),
    "A2-open-float": dict(open_float_pools=True),
    "A11-htf-gap-own-tf_legacy": dict(balance_tf="legacy"),
    "A11-htf-gap-own-tf_next_lower": dict(balance_tf="next_lower"),
    "A7-immediate-rebalance-definition_open_space": dict(ir_def="open_space", ir_entries=True, htf_bias="combo"),
    "A7-immediate-rebalance-definition_zero_width": dict(ir_def="zero_width", ir_entries=True, htf_bias="combo"),
    "A12-open-vs-wick-gap-criterion": dict(ob_anchor_rule="gap_presence", ob_entry="both", ob_entries="fallback"),
    "A5-twice-traded-not-fvg": dict(ob_anchor_rule="gap_presence", ob_zone="sensitive", ob_entry="both"),
    "A12-tf-relative-ob": dict(htf_ob_ltf_drill=True),
    "A6-breakaway-depth-qualification": dict(bk_depth="any_open", bk_state=True, bk_bpr_ce=True, breakaway="tag", ladder_trail="breakaway", **SM_POST),
    "A9-vi-breakaway": dict(vi_entries=True, vi_breakaway=True, **SM_POST),
    "A6-gap-hierarchy-common": dict(gap_classes=True, trail_skip_common=True, trail_first_fvg=True, breakaway="tag", **SM_POST),
    "new-single-candle-daily-inefficiency": dict(single_pass_draw=True),
    "A5-vi-extended-ce": dict(fvg_vi_extend=True, fvg_vi_extend_ce=True, vi_arrays=True, **SM_POST),
    "A11-balanced-range-body-filled": dict(balanced_range=True),
    "M1-original-consolidation": dict(mmxm_ctx=True, orig_consol=True, **SM_POST),
    "A21-consolidation-range-def": dict(consol_pools=True, consol_body_range=True, consol_eq_touches=2),
    "A3-clean-high": dict(eq_min_sep_bars=3),
    "A12-void-up-down-ob": dict(void_rt_ob=True),
    "A15-stoprun-variant": dict(mit_def="stoprun", mit_targets=True),
    "M4-failure-swing-no-new-extreme": dict(fs_def="no_new_extreme", cc_swings="failure", cc_fail_pts=5.0),
    "B21-data-range-fv-eq": dict(ipda_pools=True, ipda_fv=True, ipda_consol_eq=True, ipda_eq_day="tag"),
}
DECISIONS.update(_LD2_DECISIONS)
# caption-gap pass, levels_detectors #3/3 (digests/rulebook_gaps/*.md): one variant per switch, name prefix = the gap id; look-ahead tests:
# tests/test_caption_gap_ld3.py (+ the per-variant ES run of test_bias_htf_lookahead.py).
_LD3B_DECISIONS = {
    "L5-rth-and-eth-gap-views": dict(gap_views="both"),
    "L5-holiday-nwog": dict(nwog_skip_holiday=True, nwog_holiday_pick="closest", htf_bias="combo", weekly_open="sun18", tue_open_ref=True),
    "L7-org-lifetime-sr": dict(org_days=60, org_both_ways=True),
    "L10-older-daily-weekly-wick-ce": dict(wick_levels=True, wick_days=10, wick_weekly=True, wick_weeks=3, wick_untraded=True, wick_lod_tag="tag"),
    "new-reactionary-high-liquidity": dict(reactionary_pools=True),
    "new-parent-pool-bodies-short": dict(parent_pools=True),
    "L2-sr-needs-fvg": dict(daily_level_needs_array="fvg"),
    "L1-prior-day-london-pm-pools": dict(prev_london_pool=True, extra_pools=True),
    "new-lookback-per-tf-topdown": dict(tf_lookback={"D": 252, "4h": 63, "1h": 15, "15m": 4}),
    "L3-monthly-ohlc-3m": dict(monthly_ohlc=True),
    "L3-htf-pd-arrays-intraday": dict(htf_targets=("15m", "1h", "4h", "D", "W", "M")),
    "L3-3-6-12-month-pools": dict(ipda_pools=True, ipda_windows=(20, 40, 60, 63, 126, 252)),
    "new-trendline-trap-target": dict(trendline_pools=True),
    "B21-reference-points-in-windows": dict(ipda_pools=True, ipda_rb=True, ipda_arrays=True),
    "B21-progression-20-40-60-beyond": dict(ipda_next=True, ipda_roll_arrays=True, ipda_beyond_days=120),
    "B21-open-float-forward-windows": dict(ipda_pools=True, ipda_anchor="current_month", ipda_forward=True),
    "B21-anchor-month-vs-daily_current_month": dict(ipda_pools=True, ipda_anchor="current_month"),
    "B21-anchor-month-vs-daily_daily": dict(ipda_pools=True, ipda_anchor="daily"),
    "LLT3-london-extreme-preny-range_tag": dict(london_lr_zone="tag"),
    "LLT3-london-extreme-preny-range_require": dict(london_lr_zone="require", htf_bias="combo"),
    "LLT3-0800-0900-pool-stock-open": dict(or0809_pool=True),
    "A17-rejection-block-short-protocol": dict(rb_pools=True),
    "A12-entry-ob-outside-fvg": dict(ob_outside_fvg=True, ob_entry="both"),
    "new-trendline-trap": dict(trendline_trap=True, htf_bias="combo"),
    "new-hs-fade": dict(hs_fade=True, htf_bias="combo", hs_tf=15, hs_stop_pts=10.0),
    "new-intra-week-extreme-raid": dict(week_pools=True),
    "T4-or-length_20": dict(or_minutes=20),
    "L3-or-refs-expire-1100": dict(or_expire=660, or_fvg_entries=True),
    "new-time-distortion": dict(time_distortion=True, td_lunch=True, td_fvg_hold=True, single_bar_fvg_strict=True),
}
DECISIONS.update(_LD3B_DECISIONS)
# caption-gap pass, levels_detectors #3/3 REVIEW FIXES: one variant per added switch (name prefix = the gap id)
_LD3C_DECISIONS = {
    "L2-sr-needs-fvg_flip_retest": dict(daily_level_needs_array="fvg", flip_retest_entry=True, htf_bias="combo"),
    "new-trendline-trap_entries": dict(trendline_trap=True, tl_trap_entries=("ob", "breaker"), htf_bias="combo"),
    "new-trendline-trap-target_adr_tol": dict(trendline_pools=True, trendline_trap=True, tl_tol_adr=0.1, htf_bias="combo"),
    "new-hs-fade_rearm": dict(hs_fade=True, hs_rearm=True, htf_bias="combo", hs_tf=15, hs_stop_pts=10.0),
    "L3-htf-pd-arrays-intraday_monthly": dict(htf_monthly_arrays=True, htf_bias="combo", htf_targets=("15m", "1h", "4h", "D", "W", "M")),
    "new-lookback-per-tf-topdown_pools": dict(tf_lookback={"D": 252, "4h": 63, "1h": 15, "15m": 4}, tf_pools=True, pool_rank=True, rel_tfs=(60, 240)),
    "B21-reference-points-in-windows_arrays": dict(ipda_pools=True, ipda_anchor="current_month", ipda_arrays=True, ipda_window_arrays=True,
                                                   ipda_frame=True, tf_lookback={"D": 252}),
    "B21-progression-20-40-60-beyond_converge": dict(ipda_next=True, ipda_roll_arrays=True, ipda_converge=True),
    "B21-open-float-forward-windows_recompute": dict(ipda_pools=True, ipda_anchor="month", ipda_forward=True, ipda_recompute=True),
    "L3-monthly-ohlc-3m_frame": dict(monthly_ohlc=True, monthly_frame=True, converge_rank=True),
    "LLT3-london-extreme-preny-range_ny_frame": dict(london_lr_zone="tag", ny_hl_frame=True),
    "L5-holiday-nwog_midnight": dict(nwog_skip_holiday=True, nwog_holiday_pick="closest", htf_bias="combo", weekly_open="sun18", tue_open_ref=True,
                                     tue_open_time="midnight"),
    "L7-org-lifetime-sr_revisit_gate": dict(org_days=60, org_both_ways=True, org_revisit_gate=True),
    "new-reactionary-high-liquidity_precond": dict(reactionary_pools=True, reactionary_precond=True),
}
DECISIONS.update(_LD3C_DECISIONS)
# caption-gap pass, setups_models #1/7 (36 specs of rulebook_gaps/bias_htf_intermarket.md, day_selection_news_calendar.md, definitions_pd_arrays_structure.md): one
# variant per behaviour switch, named by the gap id (name prefix = the id). Switches that need an MSS or a bias carry them.
_SM1_DECISIONS = {
    "BH-B12-midnight-open-tolerance": dict(open_tol_pts=3.0, **SM_POST),
    "BH-B12-midnight-open-tolerance_wk_open": dict(wk_open_side=True),
    "BH-B12-po3-sequence": dict(po3_seq="tag", **SM_POST),
    "BH-B12-po3-sequence_filter": dict(po3_seq="filter", **SM_POST),
    "BH-A8-opposing-FVG-inversion-confirms": dict(ifvg_narrative="block", htf_bias="combo", **SM_POST),
    "BH-A8-opposing-FVG-inversion-confirms_require": dict(ifvg_narrative="require", htf_bias="combo", **SM_POST),
    "BH-B12-gap-up-short-below-0930": dict(gap_premium_arm=True),
    "BH-compressed-higher-highs": dict(compressed_hh=True, htf_bias="combo"),
    "BH-D15-sick-sister-laggard": dict(smt_pick="laggard_objective"),
    "BH-D15-sick-sister-laggard_consol_only": dict(smt_pick="laggard_objective", laggard_consol_only=True),
    "BH-D15-middle-index": dict(smt_pick="middle"),           # inert with the two books these studies run (needs a third series, study_pick)
    "BH-D15-clean-swing-point": dict(smt_pick="clean_swing"),
    "D15-short-index-by-premium-depth": dict(smt_pick="depth"),
    "BH-M3-scan-all-indices": dict(markets=("ES", "NQ")),
    "BH-three-pool-runs-exhaustion": dict(pool_runs_max=3),
    "BH-premium-FVG-CE-vs-far-edge-trap": dict(far_edge_trap=True),
    "B18-am-smt-window-points": dict(smt_pre=True, smt_windows=((570, 660),), smt_win_a=120, smt_win_b=660, smt_open_points=True, smt_ref_window=True),
    "NEW-low-of-day-zone-tag-first": dict(lod_zone_first=True),
    "B18-smt-only-with-bias": dict(smt_with_bias=True, htf_bias="combo"),
    "B5-mature-trend-continuation": dict(mature_flag_block=True),
    "M12-classic-patterns-fade": dict(hs_fade=True, htf_bias="combo", hs_tf=15, hs_stop_pts=10.0),      # already built (levels_detectors#3: hs_fade)
    "X3-a15-mitblock-bear-context": dict(mitigation_entry=True, mit_needs_bias=True, htf_bias="combo"),
    "X3-graduated-pricing-second-touch": dict(touch_tag=True),
    "B12-judas-depth-adr": dict(judas_max_adr=0.4),
    "T3-london-close-multiday-reversal": dict(lc_tag=True, lc_reentry=True),
    "D15-which-index-contradiction": dict(smt_pick="swept"),
    "D15-which-index-contradiction_fixed_es": dict(smt_pick="fixed_es"),
    "B18-pm-smt-reference-points": dict(smt_pm_points=True),
    "N1-nfp-release-4h-fvg": dict(nfp_release_fvg=True, htf_bias="combo"),
    "N6-nfp-first-move-fake-if-liquidity": dict(news_profile="pool_test"),
    "N5-entry-at-release": dict(post_news_continuation=True, htf_bias="combo"),
    "N5-entry-at-release_release_ob": dict(release_ob_entry=True, htf_bias="combo"),
    "T13-judas-news-driver": dict(require_judas_news=True, judas_news_tag=True),            # the tag (require_judas_news gates only together with require_judas)
    "T13-judas-news-driver_require": dict(require_judas=True, judas_window=600, require_judas_news=True),     # the default +-30 minute window around a release (a wide judas_window so a 10:00 release day can back a 10:10 sweep)
    "DS2-two-session-close-templates": dict(profile_two_session=True, htf_bias="combo", extra_pools=True),
    "DS2-am-move-pm-reversal-templates": dict(pm_reversal=True, pm_reversal_pool="lunch_or_am", pm_reversal_ltf_only=True, extra_pools=True),
    "DS2-consolidation-profiles": dict(profile_consol_pm=True),
    "A13-breaker-needs-rebalance-and-fvg": dict(breaker_needs_disp=True, breaker_break_ref="body_high", **SM_POST),
    "A13-breaker-close-vs-wick": dict(breaker_by_close=True, mss_mode="wick", breaker_ll=False, **SM_POST),
    "A13-breaker-lifetime": dict(breaker_day_life=True, breaker_keep_original=True, **SM_POST),
    "A19-break-against-htf-stop-run": dict(mss_requires_htf_agreement=True, stoprun_rearm=True, htf_bias="combo", **SM_POST),
    "A5-short-into-htf-sibi": dict(htf_sibi_short_zone=True, htf_sibi_need_smt=True, **SM_POST),
    "A15-mitigation-block-entry": dict(mitigation_entry=True, htf_bias="combo"),
    "A15-mitigation-block-entry_mid": dict(mitigation_entry=True, mit_entry_px="mid", htf_bias="combo"),
    # review fixes (setups_models#1/7): the sub-cases the first build left out
    "DS2-two-session-close-templates_am": dict(profile_two_session=True, two_session_am=True, two_session_catalyst=True, htf_bias="combo", extra_pools=True),
    "DS2-consolidation-profiles_am": dict(profile_consol_am=True),
    "A13-breaker-lifetime_accumulate": dict(breaker_day_life=True, breaker_accumulate=True, **SM_POST),
    "A15-mitigation-block-entry_preopen": dict(mitigation_entry=True, mit_preopen=True, htf_bias="combo"),
    "B12-judas-depth-adr_tag": dict(judas_depth_tag=True),
}
DECISIONS.update(_SM1_DECISIONS)

# --- caption-gap pass, setups_models #2/7 (definitions_pd_arrays_structure.md, levels_liquidity_targets.md): one variant per gap id (name prefix = the gap id) ---
_SM2_DECISIONS = {
    "A5-premium-half-daily-fvg": dict(dfvg_half="tag"),
    "A5-premium-half-daily-fvg_skip": dict(dfvg_half="skip"),
    "L5-nwog-sr-levels": dict(nwog_sr_entries=True, htf_bias="combo", nwog_regime="tag"),
    "new-stop-run-overshoot-next-array": dict(turtle_soup="2023", ts_next_array=True, **SM_POST),
    "new-stop-run-overshoot-next-array_cc_limit": dict(turtle_soup="cc_limit", ts_next_array=True, htf_bias="combo"),
    "L5-quarter-level-no-imbalance": dict(gap_quarter_retrace=True),
    "L6-ndog-nwog-primary-entry": dict(gap_edge_entry=True, htf_bias="combo"),
    "L7-gap-up-premium-template": dict(org_two_rally=True),
    "A18-reclaimed-ob-codeable": dict(reclaimed_ob=True, reclaimed_def="loose", **SM_POST),
    "A18-reclaimed-ob-codeable_strict": dict(reclaimed_ob=True, **SM_POST),
    "A18-traded-through-ok": dict(reclaimed_ob=True, **SM_POST),                       # already built (levels.reclaimed_obs keeps the overrun candidates): the same run as the strict definition
    "A19-mss-when-raid-missing": dict(mss_ref_raid=True, **SM_POST),
    "A19-mss-no-rel-sweep-with-htf-draw": dict(mss_eq_wait=True, mss_eq_wait_unless_draw=True, ob_entry="post_mss", htf_resist_cap=False),      # draw_lock stays "session": the waiver needs the locked draw
    "A19-reh-short-term-low-trap": dict(reh_trap=True, htf_bias="combo", **SM_POST),
    "N-micro-structure-regime": dict(micro_regime=True, **SM_POST),
    "M12-second-takeout-turtle-soup": dict(turtle_soup="2023", ts_skip_reswept=True, second_break_partial=True, **SM_POST),
    "A21-pre-trigger-dealing-range": dict(breaker_entry="fallback", breaker_range_hold=True, **SM_POST),
    "A21-pre-trigger-dealing-range_trigger": dict(breaker_entry="fallback", breaker_range_trigger=True, **SM_POST),
    "A8-ifvg-narrative-liquidity-run": dict(ifvg_entries=True, ifvg_need_run=True, ifvg_over_pool_pref=True, htf_bias="combo", **SM_POST),
    "A8-ifvg-narrative-liquidity-run_quadrant": dict(ifvg_entries=True, ifvg_entry="quadrant", ifvg_need_run=True, ifvg_far_edge_tag=True, htf_bias="combo", **SM_POST),
    "A8-ifvg-stacked-tails-exclusion": dict(ifvg_entries=True, ifvg_tails_block=True, **SM_POST),
    "A7-immediate-rebalance-gates": dict(ir_entries=True, htf_bias="combo"),
    "A7-immediate-rebalance-gates_ungated": dict(ir_entries=True, ir_need_draw=False, ir_need_window=False, htf_bias="combo"),
    "A11-bpr-levels-ce-rejection": dict(entry_arrays=("bpr_ce",), **SM_POST),
    "A11-bpr-levels-ce-rejection_both": dict(entry_arrays=("bpr_ce",), bpr_def="both", bpr_left_far_edge=True, **SM_POST),
    "A12-range-internal-ignore": dict(range_lock=True, **SM_POST),
    "A19-second-mss-no-new-low": dict(mss_rearm_lower_high=True, **SM_POST),
    "A24-reaper-definition": dict(reaper=True, reaper_def="ob_overlap", **SM_POST),
    "A4-wick-poke-vi-invalidation": dict(poke_high_cancel=True, **SM_POST),
    "A8-ifvg-before-pool": dict(ifvg_entries=True, ifvg_pool_intact=True, **SM_POST),
    "A8-ifvg-depth-tolerances": dict(ifvg_entries=True, ifvg_depth="w_cap", **SM_POST),
    "A2-delivery-vs-liquidity": dict(mmxm_ctx=True, mm_ssl_target=True, **SM_POST),
    "A4-ltf-body-qualification": dict(htf_entry_arrays=(15, 60), htf_body_qual=True, **SM_POST),
    "new-state-to-array-map": dict(state_machine=True, state_tool_map=True, **SM_POST),
    "A4-sweep-body-cluster": dict(sweep_ref="body", daily_first_return=True, **SM_POST),
    "A4-sweep-body-cluster_ltf": dict(sweep_ref="body", daily_first_return=True, daily_first_ltf=True, **SM_POST),
    "B18-smt-accum-distrib": dict(turtle_soup="2023", ts_need_smt=True, **SM_POST),
    "new-divergence-types": dict(div_tag=True, **SM_POST),
    "A17-index-or-rejection-block": dict(or_rb=True),
    "A22-htf-definition-nested-arrays": dict(pm_reversal=True, pm_rev_nested=True, extra_pools=True),
    "new-consolidation-exit-direction": dict(consol_fade=True, htf_bias="combo"),
    "new-price-engine-models": dict(),                                                  # a tag only (Trade.setup_model, always on): the default run carries it
    "new-intermediate-term-hl-fade": dict(turtle_soup="2023", ts_itl_context=True, extra_pools=True, **SM_POST),
    "B18-smt-three-point-swing": dict(smt_mode="three_point", smt_pre=True, smt_windows=((570, 660),), **SM_POST),
}
DECISIONS.update(_SM2_DECISIONS)

# --- caption-gap pass, setups_models #3/7 (levels_liquidity_targets.md, management_partials_trailing_exits.md, models_setups_entries.md): one variant per gap id (name prefix = the gap id) ---
_SM3_DECISIONS = {
    "A23-1h-wick-ce-sweep-depth": dict(wick_sweep_depth=True, **SM_POST),
    "new-shallow-rel-sweep-one-more-drive": dict(shallow_sweep_wait=True, **SM_POST),
    "new-leg-grading-quadrants": dict(leg_grade_gate="require", **SM_POST),
    "new-leg-grading-quadrants_tag": dict(leg_grade_gate="tag", leg_origin="session_low", **SM_POST),
    "L7-org-later-day-entry-array": dict(org_entry_array=True, org_entry_confl=False, htf_bias="combo", **SM_POST),
    "L7-org-later-day-entry-array_confl": dict(org_entry_array=True, htf_bias="combo", **SM_POST),                   # (092: the default - another array within 4 ticks required)
    "new-eq-stop-hunt-entry": dict(eq_hunt="prefer", pool_swings=True, **SM_POST),
    "new-prev-day-range-eq-long": dict(prev_eq_long=True, **SM_POST),
    "new-retrace-to-recapitalized-ob": dict(recap_ob_entry=True, htf_bias="combo", **SM_POST),
    "new-retrace-to-recapitalized-ob_nearest": dict(recap_ob_entry=True, unfulfilled_nearest=True, htf_bias="combo", **SM_POST),
    "M1-turning-level-types": dict(am_discount_array=True, mm_turn_types=("ob", "fvg", "old_high", "old_low", "void"), **SM_POST),
    "new-vb-target": dict(vb_trade=True, vb_min_gap_pts=0.5, **SM_POST),
    "new-vb-target_close_above": dict(vb_trade=True, vb_min_gap_pts=0.5, vb_entry="close_above", vb_back_full=True, **SM_POST),
    "L2-raid-level-rolls": dict(turtle_soup="cc_limit", raid_roll=True, ts_cc_below_pts=0.25, htf_bias="combo", **SM_POST),
    "B1-nearby-unrun-high-trap": dict(near_pool_block=True, **SM_POST),
    "L13-weekly-high-london-swing": dict(wk_high_proj=True, weekly_bias=True, weekly_gate="tag", **SM_POST),
    "M4-swept-low-age": dict(turtle_soup="2023", ts_age_rank="prefer", ts_linger_bars=2, **SM_POST),
    "LLT3-equal-highs-fade-condition": dict(reh_fade_gate=True, htf_bias="combo", **SM_POST),
    "LLT3-judas-depth-third-adr": dict(judas_max_adr=0.33),                                       # already built (judas_max_adr)
    "LLT3-consolidation-lunch-vs-am-extreme": dict(profile_consol_pm=True),                       # already built (profile_consol_pm)
    "LLT3-lunch-hl-raid-not-target": dict(pm_lunch_raid=True, htf_bias="combo"),
    "X3-hs-fade-targets": dict(hs_fade=True, htf_bias="combo", hs_tf=15, hs_stop_pts=10.0),       # already built (levels_detectors#3: hs_fade)
    "M11-immediate-rebalance-management": dict(ir_entries=True, ir_filters=True, ir_accel_hold=True, htf_bias="combo"),
    "M14-tgif-draw-hit-first-sd-depth": dict(tgif_model=True, tgif_need_draw=True, tgif_sd_exit=True),
    "M15-ma-deuce-ladder": dict(ma_deuce=True, ma_deuce_ladder=True, md_second=True),
    "M16-sick-sister-exit-ladder": dict(ss_ladder=True),                                           # (the ladder acts under sick_sister, which needs the partner index and so makes no trade in the single-index ES look-ahead windows: tested in the synthetic partner runs, SYN_CASES "sick_sister")
    "A15-mitigation-block-targets": dict(mitigation_entry=True, mb_targets=True, mb_done_at_htf=True, htf_bias="combo"),
    "A15-mitigation-block-body-hold": dict(mitigation_entry=True, mb_body_exit=True, htf_bias="combo"),
    "new-vb-post-fill-management": dict(vb_trade=True, vb_min_gap_pts=0.5, **SM_POST),
    "new-counter-bias-scalp-exit": dict(counter_scalp=True, htf_bias="combo", **SM_POST),
    "M4-immediate-response-swept-extreme": dict(sweep_max_linger=2, **SM_POST),
    "M4-immediate-response-swept-extreme_fs": dict(sweep_max_linger=2, fs_sweep_close=True, cc_swings="failure", cc_fail_pts=5.0, fs_def="no_new_extreme", **SM_POST),
    "X9-repeated-array-taps": dict(breaker_max_taps_for_entry=2, breaker_entry="fallback", **SM_POST),
    "M5-lasthour-draw-frozen-noon": dict(last_hour_own_slot=True, lh_draw_freeze=True),
    "M1-three-entry-plans": dict(mm_plan="full", mmxm_ctx=True),
    "M1-three-entry-plans_mss_scalp": dict(mm_plan="mss_scalp"),
    "M1-three-entry-plans_pyramid": dict(mm_plan="pyramid", adds=(0.5, 0.5)),
    "M4-unicorn-sequence-preopen-breaker": dict(unicorn_preopen=True, unicorn_pref=True, breaker_entry="fallback", **SM_POST),
    "M4-accumulate-in-breaker-needs-bias-draw": dict(breaker_need_bias_draw=True, breaker_entry="fallback", adds_in_breaker=True, htf_bias="combo", **SM_POST),
    "M1-sell-model-fail-to-reach-CE": dict(ce_fail_entry=True, htf_bias="combo", **SM_POST),
    "M1-inside-fvg-expansion-only": dict(expansion_ce_entry=True, draw_lock="session", htf_resist_cap=False, ob_entry="post_mss"),
    "M7-pm-1330-judas-full": dict(pm_judas_array=True, pm_need_htf_target=True, pm_lunch_fvg_array=True, **SM_POST),
    "M1M2-htf-array-replaces-sweep": dict(allow_htf_array_premise=True, **SM_POST),
}
DECISIONS.update(_SM3_DECISIONS)

# --- caption-gap pass, setups_models #4/7 (models_setups_entries.md): one variant per gap id (name prefix = the gap id) ---
_SM4_DECISIONS = {
    "new-falling-dagger-upper-half-buy": dict(dagger_entry=True, htf_bias="combo", **SM_POST),
    "new-falling-dagger-upper-half-buy_ltf": dict(dagger_entry=True, dagger_level="ltf", htf_bias="combo", **SM_POST),
    "M12-0930-htf-fvg-stab-no-mss": dict(turtle_soup="htf_stab", **SM_POST),
    "B12-po3-low-after-0830-into-old-low": dict(po3_ideal="tag", **SM_POST),
    "B12-po3-low-after-0830-into-old-low_require": dict(po3_ideal="require", **SM_POST),
    "new-po3-midnight-open-resting-order": dict(po3_resting=True, po3_rest_off_pts=0.25, po3_rest_mgmt="none", htf_bias="combo"),
    "M5-lasthour-first-unit-at-old-low": dict(lh_old_low_entry=True, lh_add2_mult=1.0, lh_old_low_stop_pts=3.0, last_hour_own_slot=True, htf_bias="combo", **SM_POST),
    "M6-pm-continuation-long-at-old-high": dict(pm_old_high_fvg=True, pm_old_high_bars=6, adds=(0.5,), htf_bias="combo", **SM_POST),
    "M6-ifvg-must-stay-partly-open": dict(pm_reversal=True, pm_rev_partial=True, pm_rev_first_only=True, **SM_POST),
    "new-pm-retracement-short-after-draw-delivered": dict(pm_after_draw=True, pm_after_room_pts=10.0, htf_bias="combo", **SM_POST),
    "new-pm-retracement-short-after-draw-delivered_sb": dict(sb_model=True, sb_counter_after_draw=True, pm_after_room_pts=10.0, htf_bias="combo", **SM_POST),
    "M1-ob-entry-after-mss": dict(entry_arrays=("ob_post",), **SM_POST),
    "B5-multi-tf-fvg-scan": dict(leg_tfs=(15, 5, 4, 3, 2), fvg_pick="2022", **SM_POST),
    "M2-leg-eq-after-low-prints": dict(m2_live_eq=True, fvg_pick="2022", **SM_POST),
    "M2-pyramid-runup-leg-eq": dict(m2_anchor="runup", fvg_pick="2022", **SM_POST),
    "M2-implied-range-eq-gate": dict(implied_range_gate=True, draw_lock="session", ob_entry="post_mss", htf_resist_cap=False),
    "M7-pm-short-after-lunch-run-of-am-stops": dict(pm_am_stops=True, pool_swings=True, **SM_POST),
    "M5-lasthour-short-sequence": dict(lh_array_short=True, **SM_POST),
    "M5-lasthour-short-sequence_sd3": dict(lh_array_short=True, lh_array_target="sd3", lh_array_iofed=True, lh_array_need_draw=True, **SM_POST),      # review fix: -3 SD target, IOFED add, draw required
    "B16-nwog-gapup-return-then-mss": dict(nwog_fill_long=True, nwog_fill_tol_pts=2.0, **SM_POST),
    "M11-wick-ce-fade-short": dict(wick_ce_entries=True, wick_ce_mode="intrabar", wick_ce_pad_pts=1.0, **SM_POST),
    "M11-wick-ce-fade-short_noprec": dict(wick_ce_entries=True, wick_ce_mode="intrabar", wick_ce_precursor=False, **SM_POST),
    "M11-wick-ce-fade-short_retrace": dict(wick_ce_mode="retrace", **SM_POST),
    "M5-lasthour-shallowest-unused-array": dict(entry_arrays=("ob", "vi", "breaker"), entry_pick="shallowest_unused", **SM_POST),
    "new-nwog-edge-to-ce-cookie-cutter": dict(nwog_edge_ce=True, **SM_POST),
    "M8-short-after-reprice-to-prior-close": dict(org_fill_reverse=True, **SM_POST),
    "A12-entry-array-at-key-level": dict(ob_at_key="tag", ob_key_ticks=2, **SM_POST),
    "A12-entry-array-at-key-level_require": dict(ob_at_key="require", **SM_POST),
    "M4-breaker-needs-fvg-inside": dict(breaker_low_invalidate=True, breaker_entry="fallback", unicorn_pref=True, **SM_POST),
    "A13-breaker-inversion-against": dict(breaker_block_counter=True, breaker_entry="fallback", **SM_POST),
    "new-sweep-wick-ce-failure-swing-long": dict(wick_ce_entries=True, wick_ce_tf=15, wick_ce_need_pool=True, **SM_POST),
    "M16-sick-sister-ob-open-entry": dict(sick_entry="ob_open", **SM_POST),          # (the sister needs a partner index: tested in the synthetic partner runs)
    "M16-sick-sister-discount-confluence": dict(sick_entry="ote_stack", sick_units=2, **SM_POST),
    "new-lunch-macro-long-nwog": dict(lunch_nwog_long=True, **SM_POST),
    "new-lunch-macro-long-nwog_ob": dict(lunch_nwog_long=True, lunch_nwog_entry="ob", **SM_POST),
    "A8-symmetry-skip-ifvg-confirmation": dict(ifvg_entries=True, ifvg_hold=True, ifvg_symmetry_skip=True, **SM_POST),
    "A8-ifvg-5m-to-1m-handoff": dict(ifvg_entries=True, ifvg_tf=5, ifvg_hold=True, **SM_POST),
    "new-short-top-of-htf-discount-fvg": dict(htf_fvg_top_short=True, htf_bias="combo", **SM_POST),
    "new-ndog-asian-scalp": dict(ndog_scalp=True, asia_session=True, **SM_POST),
    "M16-trending-divergence-continuation": dict(smt_trend_ignore=True, smt_bias="filter", **SM_POST),         # (the sick-sister half needs a partner index: tested in the synthetic partner runs)
    "M2-three-drives-conditions": dict(three_drives_htf=True, htf_bias="combo", **SM_POST),
    "M4-complete-model-breaker-ote-ob": dict(complete_model="tag", breaker_entry="fallback", unicorn_pref=True, **SM_POST),
    "M4-complete-model-breaker-ote-ob_require": dict(complete_model="require", breaker_entry="fallback", unicorn_pref=True, **SM_POST),
    "M5-lasthour-reversal-into-org": dict(lh_org_fill=True, last_hour_own_slot=True, **SM_POST),
    "D15-one-clean-gap-instrument": dict(smt_pick="clean"),
}
DECISIONS.update(_SM4_DECISIONS)

# --- caption-gap pass, setups_models #5/7 (models_setups_entries.md): one variant per gap id (name prefix = the gap id) ---
_SM5_DECISIONS = {
    "M10-ifvg-fvg-signature-full": dict(ifvg_entries=True, ifvg_061=True, ifvg_061_entry="iofed", **SM_POST),
    "new-false-bull-flag-short": dict(false_flag="tag", **SM_POST),
    "new-false-bull-flag-short_require": dict(false_flag="require", flag_min_bars=4, flag_max_frac=0.6, **SM_POST),
    "M9-news-judas-full-sequence": dict(news_two_sided=True, **SM_POST),
    "new-15m-candle-po3-upper-half": dict(po3_15m=True, po3_15m_n=3, **SM_POST),
    "M12-new-trader-no-turtle-soup": dict(turtle_soup="2023", **SM_POST),                     # (no switch: the Trade.entry_style tag splits raid / confirmed results; this variant produces the raid style)
    "M12-turtle-soup-prev-pm-low": dict(turtle_soup="prev_pm", htf_bias="combo", **SM_POST),
    "M7-second-dip-into-rejection-block": dict(rb_second_dip=True, **SM_POST),
    "M8-org-repricing-full-conditions": dict(org_reprice=True, org_reprice_full=True, stop_mode="ce2", **SM_POST),
    "M0-all-nearby-pools-run-first": dict(all_pools_first="tag", **SM_POST),
    "M0-all-nearby-pools-run-first_require": dict(all_pools_first="require", all_pools_pts=30.0, **SM_POST),
    "M7-lunch-reprice-org-ce-moc": dict(lunch_org_ce_short=True, htf_bias="combo"),
    "D15-dual-dealing": dict(dual_deal="split", **SM_POST),
    "D15-dual-dealing_full": dict(dual_deal="full", **SM_POST),
    "M4-1m-last-upclose-finetune": dict(breaker_entry="fallback", breaker_tf=5, breaker_pref="last_1m", **SM_POST),
    "M4-two-pool-breaker-near-miss": dict(near_miss_pts=3.0, breaker_entry="fallback", **SM_POST),
    "M4-unfinished-high-keep-ab-leg": dict(adv_breaker=True, ab_anchor_lock=True, **SM_POST),
    "M11-cisd-ob-stop-skip-rearm": dict(cisd_ob_entries=True, cisd_need_htf=True, cisd_rearm=True, max_stop_pts=10.0, **SM_POST),
    "M10-ifvg-footholds-buy-program": dict(ifvg_entries=True, ifvg_targets=True, ifvg_need_hunt=True, **SM_POST),
    "A4-bodies-hold-prev-day-50": dict(pd50_bodies=True, **SM_POST),
    "A4-bodies-hold-prev-day-50_5m": dict(pd50_bodies=True, pd50_tf=5, **SM_POST),
    "new-overshoot-ltf-fvg-into-htf-level": dict(htf_overshoot_short=True, overshoot_pts=3.0, **SM_POST),
    "new-open-returns-into-bearish-ob": dict(open_ob_min=10, ob_entry="pre_break"),
    "B5-ltf-at-htf-array": dict(htf_entry_array="tag", entry_arrays=("htf",), **SM_POST),
    "B5-ltf-at-htf-array_require": dict(htf_entry_array="require", **SM_POST),
    "M2-htf-ob-precondition": dict(allow_htf_array_premise=True, premise_tfs=(15, 60, 1440), **SM_POST),
    "M2-three-drives-breaker-fallback": dict(three_drives="tag", td_same_level=True, td_level_pts=2.0, td_fallback=True, ifvg_entries=True, **SM_POST),
    "A15-mitigation-block-entry_array": dict(entry_arrays=("mitigation",), htf_bias="combo", **SM_POST),
    "A15-mitigation-block-entry_daily": dict(entry_arrays=("mitigation",), mit_entry_tf="D", htf_bias="combo", **SM_POST),
    "A15-stair-step-mitigation": dict(mit_stair=True, adds=(0.5, 0.5), htf_bias="combo", **SM_POST),
    "A15-stair-step-mitigation_stop": dict(mit_stair=True, mb_order="stop", htf_bias="combo", **SM_POST),
    "new-next-day-or-reh-short": dict(prev_reh_plan=True, **SM_POST),
    "M2-skip-filter": dict(stop_zone_pool=True, fvg_pick="2022", **SM_POST),
    "A14-unicorn-standalone": dict(unicorn_standalone=True, unicorn_tf=5, **SM_POST),
    "A14-unicorn-standalone_60m": dict(unicorn_standalone=True, unicorn_tf=60, **SM_POST),
    "M13-max-depth-79": dict(max_retrace=0.79, fvg_pick="2022", **SM_POST),
    "M10-ifvg-open-dependent": dict(ifvg_open_mode=True, ifvg_gap_pts=5.0, ifvg_depth=True, htf_bias="combo", **SM_POST),
    "M0-htf-array-not-reached": dict(array_fallback_breaker=True, draw_lock="session", htf_resist_cap=False, ob_entry="post_mss"),
    "M1-original-consolidation-entry": dict(mm_oc_entry=True, mmxm_ctx=True, orig_consol=True, **SM_POST),
    "M1-consolidate-at-discount-array": dict(mm_accum_bars=3, mm_accum_frac=0.8, mmxm_ctx=True, **SM_POST),
    "M1-accumulation-stages": dict(mm_stages=True, mmxm_ctx=True, adds=(0.5, 0.5), **SM_POST),
    "M1-distribution-stages-lowrisk-short": dict(mm_lowrisk=True, mm_oc_frac=0.8, mm_stages=True, mmxm_ctx=True, **SM_POST),
    "M1-distribution-stages-lowrisk-short_reentry": dict(mm_lowrisk=True, mm_lowrisk_reentry="wick_ce", mm_stages=True, mm_stage2=True, mm_oc_frac=0.8, mmxm_ctx=True, **SM_POST),
    "M1-consolidate-at-discount-array_gate": dict(mm_accum_bars=3, mm_accum_frac=0.8, mm_accum_gate=True, mm_oc_entry=True, mm_stages=True, mmxm_ctx=True, **SM_POST),
    "A14-unicorn-standalone_independent": dict(unicorn_standalone=True, unicorn_independent=True, unicorn_tf=5, ob_entry="pre_break"),
    "A18-curve-arrays-reverse-ladder": dict(reclaimed_ladder=True, reclaim_bounce_bars=2, reclaimed_ob=True, adds=(0.5, 0.5), **SM_POST),
    "M1-one-segment": dict(mm_flip=True, mm_stages=True, mmxm_ctx=True, draw_lock="session", htf_resist_cap=False, ob_entry="post_mss"),
}
DECISIONS.update(_SM5_DECISIONS)

# --- caption-gap pass, setups_models #6/7 (models_setups_entries.md): one variant per gap id (name prefix = the gap id) ---
_SM6_DECISIONS = {
    "M1-short-sell-side-of-buy-curve": dict(curve_short=True, **SM_POST),
    "A12-ob-at-consolidation-eq-and-eq-retest": dict(consol_eq_entry=True, consol_eq_mode="ob", **SM_POST),
    "A12-ob-at-consolidation-eq-and-eq-retest_eq": dict(consol_eq_entry=True, consol_eq_mode="eq", consol_bars=12, consol_max_pts=10.0, **SM_POST),
    "A10-void-retrace-trades": dict(void_trades=("fill", "range", "cont"), **SM_POST),
    "new-retrace-to-origin-ob": dict(consol_eq_entry=True, consol_eq_mode="origin_ob", **SM_POST),
    "M13-ote-needs-bias-trigger-structure": dict(ote="limit", ote_need_trigger=True, ote_parent_pd=True, **SM_POST),
    "M13-premium-ote-turtle-soup": dict(turtle_soup="2023", ts_need_htf=True, ts_ote_ok=True, **SM_POST),
    "M13-bodies-stall-62-ob": dict(ote="ob62", **SM_POST),
    "M12-quick-rejection-required": dict(ts_cont=True, ts_cont_bars=10, turtle_soup="2023", **SM_POST),
    "M12-cc-daily-ob-turtle-soup": dict(turtle_soup="cc_1h_ob", **SM_POST),
    "M12-cc-daily-ob-turtle-soup_noval": dict(turtle_soup="cc_1h_ob", cc_ob_validate=False, **SM_POST),
    "M12-cc-daily-ob-turtle-soup_5m": dict(turtle_soup="cc_1h_ob", cc_ob_tf=5, ts_r_preset="cc02_003", cc_ob_offset_ticks=1, **SM_POST),
    "B5-topdown-entry-refinement": dict(turtle_soup="cc_1h_ob", refine_tfs=(60, 15, 5), **SM_POST),
    "A12-secondary-ob": dict(entry_arrays=("ob_secondary",), **SM_POST),
    "new-false-bear-flag-long": dict(false_flag="tag", entry_arrays=("ob",), **SM_POST),       # (already built: false_flag is side-symmetric; this variant adds the OB entry array)
    "M12-setup-selection-order": dict(entry_discipline="turtle_soup", **SM_POST),
    "M12-setup-selection-order_loose": dict(entry_discipline="turtle_soup", entry_discipline_only=False, **SM_POST),
    "M12-setup-selection-order_ob_return": dict(entry_discipline="ob_return", **SM_POST),
    "M12-setup-selection-order_range_void": dict(entry_discipline="range_void", **SM_POST),
    "M12-contrarian-pmh": dict(pmh_contrarian=True, **SM_POST),
    "B12-ob-below-midnight-open": dict(ob_below_open=True, entry_arrays=("ob",), **SM_POST),
    "new-eq-wait-fresh-ob": dict(eq_fresh_ob=True, entry_arrays=("ob",), **SM_POST),
    "M12-counter-run-in-confirmed-trend": dict(sym_swing_ts=True, **SM_POST),
    "E2-body-extreme-entry": dict(turtle_soup="cc_limit", ts_level_src="body", **SM_POST),
    "A13-breaker-reentries-and-wait": dict(breaker_entry="fallback", breaker_retests=3, breaker_leave_pts=3.0, **SM_POST),
    "A17-rejection-block-entries": dict(rb_entry="limit", **SM_POST),
    "A17-rejection-block-entries_stop": dict(rb_entry="stop", **SM_POST),
    "A16-propulsion-entries": dict(entry_arrays=("propulsion",), prop_second=True, **SM_POST),
    "L8-vacuum-block-entries": dict(vb_entry="auto", **SM_POST),
    "L8-vacuum-block-entries_partial": dict(vb_entry="partial", vb_react_bars=2, **SM_POST),
    "L8-vacuum-block-entries_full": dict(vb_entry="full", **SM_POST),
    "new-post-void-fill-gap-sell": dict(void_trades=("void_fill_gap",), **SM_POST),
    "new-last-buyside-offered-level": dict(entry_arrays=("last_offer",), offer_run=3, offer_step_pts=1.0, **SM_POST),
    "M4-two-chance-aggressive-vs-mss-retest": dict(two_chance=True, cc_swings="breaker", turtle_soup="2023", ts_gate_mss=True, **SM_POST),
    "M4-retest-nearer-ob-or-none": dict(cc_swings="breaker", cc_near_ob=True, **SM_POST),
    "A15-mitigation-block-sell-entry": dict(entry_arrays=("mitigation", "breaker"), entry_arrays_order=("mitigation", "breaker"), htf_bias="combo", **SM_POST),
    "new-clarity-filter-pass-if-arguing": dict(clarity="drop", clarity_overlap=4.0, **SM_POST),
    "new-clarity-filter-pass-if-arguing_tag": dict(clarity="tag", **SM_POST),
    "new-bullish-week-daily-routine-london-ny": dict(ny_london_range=True, weekly_bias=True, **SM_POST),
    "M0-judas-ends-in-15m-array": dict(sweep_15m_array="tag", sweep_leave_bars=3, sweep_leave_pts=2.0, **SM_POST),
    "M0-judas-ends-in-15m-array_require": dict(sweep_15m_array="require", **SM_POST),
    "M12-turtle-soup-entry-depth": dict(turtle_soup="cc_limit", ts_cc_below_pts=1.25, **SM_POST),
    "new-consolidation-outer-edge-fade": dict(consol_edge_fade="edge", consol_tf=15, consol_bars=12, **SM_POST),
    "new-consolidation-outer-edge-fade_market": dict(consol_edge_fade="edge", consol_edge_entry="market", consol_tf=15, consol_bars=12, **SM_POST),
    "new-inside-range-expansion-fade": dict(consol_edge_fade="inner", consol_tf=15, consol_bars=12, consol_eq_band=0.15, **SM_POST),
    "new-eight-reversal-catalogue": dict(reversal_tag=True, reversal_need_htf=True, **SM_POST),
    "L2-pdh-pdl-fade-only-in-expansion-retrace": dict(pdl_expansion=True, daily_level_needs_array=True, **SM_POST),
    "new-overlapping-reversal-score": dict(reversal_tag=True, reversal_score=True, **SM_POST),
}
DECISIONS.update(_SM6_DECISIONS)

# --- caption-gap pass, setups_models #7/7 (models_setups_entries.md, other.md, session_day_week_stops_frequency.md, stops_sizing_scaling_in.md, times_sessions_macros.md): one variant per gap id (name prefix = the gap id) ---
_SM7_DECISIONS = {
    "OT-D15-default-instrument": dict(combine_prefer="es", nq_overshoot_mult=1.5, **SM_POST),
    "OT-D15-default-instrument_nq2": dict(combine_prefer="es", nq_overshoot_mult=2.0, **SM_POST),
    "OT-max-two-correlated-markets": dict(max_exec_markets=2, combine_exec_exclude=("YM",), combine_prefer="es", **SM_POST),
    "T3-london-close-counter-trend-scalp": dict(lc_scalp=True, lc_mode="failure_swing", lc_adr_mult=1.0, **SM_POST),
    "T3-london-close-counter-trend-scalp_wide": dict(lc_scalp=True, lc_mode="failure_swing", lc_adr_mult=1.25, lc_fs_win=(600, 720), **SM_POST),
    "new-london-close-scalp-large-range": dict(lc_scalp=True, lc_mode="mss", lc_adr_k=1.25, **SM_POST),
    "new-london-close-scalp-large-range_short_window": dict(lc_scalp=True, lc_mode="mss", lc_adr_k=1.33, london_close=(600, 660), **SM_POST),
    "M17-london-close-asia-only-reversal-profile": dict(lc_rev_need_htf=True, lc_tag=True, **SM_POST),
    "E5-missed-entry-5m-retrace": dict(missed_5m=True, **SM_POST),
    "E5-missed-entry-5m-retrace_lon": dict(missed_5m=True, missed_lon=True, london_kz=True, **SM_POST),
    "B12-dip-below-open-into-converging-15m-array": dict(htf_converge=True, sweep_15m_array="tag", **SM_POST),
    "new-or-reference-arrays-reused": dict(entry_arrays=("or_ref",), or_ref_reuse=2, **SM_POST),
    "new-am-trend-definition-and-start": dict(am_array_open=True, **SM_POST),
    "T9-pm-reversal-turtle-soup-am-high": dict(turtle_soup="2023", pm_am_stops=True, ts_sessions=("PM",), **SM_POST),
    "T13-two-session-close-profile": dict(two_session_smt=True, profile_two_session=True, smt_windows=((720, 810),), **SM_POST),
    "T13-am-move-pm-reversal-htf-nesting": dict(pm_nest_reversal=True, pm_reversal=True, pm_rev_nested=True, **SM_POST),
    "T13-consolidation-profiles": dict(profile_consol=True, profile_consol_pm=True, consol_exit_min=15, **SM_POST),
    "M13-pattern1-full-sequence-ote-fvg": dict(ote="limit", ote_fvg_overlap=True, ote_need_s=True, **SM_POST),
    "M4-pattern3-breaker-half-size-add-ltf": dict(turtle_soup="2023", ts_breaker_pyramid=True, ts_breaker_add_mult=0.5, ts_breaker_ltf=True, two_chance=True, cc_swings="breaker", **SM_POST),
    "OT-M17-cc09_001-checklist": dict(cc09_gate="tag", **SM_POST),
    "OT-M17-cc09_001-checklist_gate": dict(cc09_gate="gate", cc09_room_pts=10.0, cc09_depart_bars=3, **SM_POST),
    "OT-M17-cc09_003-ny-expansion": dict(nyx_model=True, nyx_start=570, nyx_max=2, **SM_POST),
    "OT-M17-cc09_003-ny-expansion_0830": dict(nyx_model=True, nyx_start=510, nyx_max=2, **SM_POST),
    "OT-one-state-tool-pairing": dict(pairing="reversal_pool", **SM_POST),
    "OT-one-state-tool-pairing_state_tag": dict(state_tag=True, **SM_POST),
    "OT-one-state-tool-pairing_expansion_ob": dict(pairing="expansion_ob", entry_arrays=("ob",), **SM_POST),
    "OT-one-state-tool-pairing_retracement_void": dict(pairing="retracement_void", **SM_POST),
    "OT-one-state-tool-pairing_consolidation_eq": dict(pairing="consolidation_eq", **SM_POST),
    "X14-reentry-after-winning-exit": dict(reentry_after_win=True, reentry_win_max=1, **SM_POST),
    "X14-reentry-after-winning-exit_two_sister": dict(reentry_after_win=True, reentry_win_max=2, reentry_need_sister=True, **SM_POST),
    "X13-reentry-after-trail-stop-in-profit": dict(reentry_after_trail_win=True, trail_reentry_entry="ifvg_ce", trail_reentry_max=2, trail=True, **SM_POST),
    "X13-reentry-after-trail-stop-in-profit_breaker": dict(reentry_after_trail_win=True, trail_reentry_entry="breaker", trail=True, **SM_POST),
    "X13-reentry-after-loss-conditions": dict(reentry_half=True, reentry_gate=True, reentry_idea_gate=True, reentry_risk_mult=0.5, **SM_POST),
    "X13-reentry-after-loss-conditions_same_size": dict(reentry_half=True, reentry_gate=True, reentry_idea_gate=True, reentry_risk_mult=1.0, **SM_POST),
    "X13-reentry-after-loss-conditions_sibi_only": dict(reentry_half=True, reentry_gate=True, reentry_trigger="sibi_return", **SM_POST),
    "X13-reentry-after-loss-conditions_sibi": dict(reentry_half=True, reentry_gate=True, reentry_idea_gate=True, reentry_trigger="sibi_return", reentry_stop="wick_ce", **SM_POST),
    "X13-reverse-after-failure-switch": dict(reverse_after_failure="all", reverse_risk_mult=0.5, **SM_POST),
    "X13-reverse-after-failure-switch_inversion": dict(reverse_after_failure="inversion", **SM_POST),
    "X13-reverse-after-failure-switch_prop_fail": dict(reverse_after_failure="prop_fail", entry_arrays=("propulsion",), prop_mt_exit=True, **SM_POST),
    "X13-reverse-after-failure-switch_at_stop": dict(reverse_after_failure="at_stop", offside_frac=0.5, **SM_POST),
    "X14-opposite-second-trade-after-win": dict(allow_opposite_after_target="both", lod_conf_pts=2.0, no_pm_after_am_win=True, **SM_POST),
    "E12-070-rung-order": dict(adv_breaker=True, adv_rungs=True, adv_rung_fracs=(0.1, 0.3, 0.6), **SM_POST),
    "X13-reentry-turtle-soup": dict(turtle_soup="cc_limit", reentry_ts=True, reentry_max=2, reentry_mult=0.5, **SM_POST),
    "E6-breakaway-gap-stop": dict(breakaway_reentry=True, **SM_POST),
    "M12-ts-stop-midpoint": dict(turtle_soup="2023", ts_stop="mid", **SM_POST),
    "T7-0950-reversal-or-continuation": dict(m0950_branch="both", **SM_POST),
    "T7-0950-reversal-or-continuation_rev": dict(m0950_branch="rev", **SM_POST),
    "T7-1050-macro-setup": dict(m1050=True, m1050_cut=True, protect_macro_ext=True, **SM_POST),
    "T10-lasthour-ob-pullback": dict(lh_ob_pullback=True, **SM_POST),
    "T7-lasthour-after-target": dict(lh_after_target=True, last_hour_setup=True, **SM_POST),
    "T7-lasthour-consolidation-direction": dict(moc_run=True, moc_range_dir=True, moc_no_chase_hod=True, **SM_POST),
    "T7-lunch-macro-htf-program": dict(lunch_macro_entry=True, lunch_htf_program=True, htf_bias="combo", **SM_POST),
    "new-ny-runs-london-extreme-news": dict(london_ext_guard=True, **SM_POST),
}
DECISIONS.update(_SM7_DECISIONS)

# --- caption-gap pass, entries_stops_sizing #1/3 (bias_htf_intermarket.md, definitions_pd_arrays_structure.md): one variant per gap id (name prefix = the gap id) ---
_ES1_DECISIONS = {
    "NEW-no-return-to-origin-ob": dict(no_origin_retest=True, turtle_soup="2023", **SM_POST),
    "NEW-no-return-to-origin-ob_cc_limit": dict(no_origin_retest=True, turtle_soup="cc_limit", htf_bias="react", **SM_POST),
    "B5-prior-day-ny-range-retracement": dict(entry_pd_frame="prev_day", **SM_POST),
    "B5-prior-day-ny-range-retracement_ny": dict(entry_pd_frame="prev_ny", **SM_POST),
    "B5-prior-day-ny-range-retracement_any": dict(entry_pd_frame="any", **SM_POST),
    "A12-ob-requires-signatures": dict(ob_need_fvg=True),
    "A12-ob-requires-signatures_anchor": dict(ob_need_fvg=True, ob_entries="prefer", **SM_POST),
    "A12-cisd-open-buy-level": dict(cisd_ob_entries=True, cisd_ob_px="open", **SM_POST),
    "A12-cisd-open-buy-level_adds": dict(cisd_ob_entries=True, cisd_ob_px="open", cisd_adds=True, adds=(0.5, 0.33), **SM_POST),
    "A12-ob-overshoot-to-vi": dict(ob_vi_overshoot=True, vi_arrays=True),
    "A12-ob-overshoot-to-vi_fvg": dict(ob_vi_overshoot=True, **SM_POST),
    "D4-mt-source-tally": dict(mt_mode="sensitive", mt_break="close", **SM_POST),
    "D4-mt-source-tally_blended_warn": dict(mt_mode="body_single_range_blended", mt_break="warn", **SM_POST),
    "D4-mt-source-tally_trade": dict(mt_break="trade", **SM_POST),
    "A13-breaker-fvg-refinement": dict(breaker_entry="fallback", breaker_refine=True, **SM_POST),
    "E2-iofed-full-definition": dict(entry="iofed", iofed_strict=True, **SM_POST),
    "A5-ob-in-vi-over-newer-fvg": dict(add_pref_ob_in_vi=True, adds=(0.5, 0.33), **SM_POST),
    "A5-mtf-gap-refinement": dict(gap_tf_mode="refine_down", htf_entry_arrays=(15,), **SM_POST),
    "A5-mtf-gap-refinement_widen": dict(gap_tf_mode="widen_up", fvg_targets=True, **SM_POST),
    "A9-vi-retest-tolerance": dict(vi_stop=True, vi_tol="ce", vi_arrays=True, **SM_POST),
    "A9-vi-retest-tolerance_adjacent": dict(vi_stop=True, vi_tol="adjacent_extreme", vi_arrays=True, **SM_POST),
    "A16-propulsion-block-full": dict(prop_entry=True, prop_mt_exit=True, prop_mt_test="wick", prop_fail_flip=True, **SM_POST),
    "A16-propulsion-depth-grade": dict(prop_entry=True, prop_deep_mult=0.5, prop_deep_cut=0.4, **SM_POST),
    "A15-mitigation-definition-and-iofed": dict(mit_iofed_edge=True, entry="ce", **SM_POST),
    "A21-implied-range-to-target": dict(leg_pd_anchor="target", **SM_POST),
    "A21-post-cisd-range-retrace": dict(leg_pd_anchor="retrace_range", **SM_POST),
    "A23-broken-wick-ce-inversion": dict(entry_arrays=("broken_wick_ce",), broken_wick_stop="body_edge", **SM_POST),
    "A23-broken-wick-ce-inversion_swing": dict(entry_arrays=("broken_wick_ce",), broken_wick_stop="swing", **SM_POST),
    "A5-far-edge-reach-conditions": dict(far_edge_reach=True, htf_entry_arrays=(15, 60), **SM_POST),
    "A5-partial-reprice-shrink": dict(fvg_edge="remaining", **SM_POST),
    "A12-ob-edge-at-fvg-ce": dict(ob_ce_confluence=True, ob_ce_tol_pts=2.0, **SM_POST),
    "A21-intraday-fib-bodies": dict(leg_fib="body", **SM_POST),
    "A8-htf-gap-resistance-grade": dict(htf_depth_mult=(1.0, 1.0, 0.5), **SM_POST),
    "A12-ob-requires-narrative": dict(ob_need_narrative=True, htf_bias="react"),
    "A12-ob-requires-narrative_no_array": dict(ob_need_narrative=True, ob_need_htf_array=False, htf_bias="react"),
    "A12-ob-open-anchor-ltf-wick": dict(ob_wick_ltf_entry=True, htf_ob_anchor="open", htf_entry_arrays=(15, 60), **SM_POST),
    "A12-ob-anchor-level": dict(htf_ob_anchor="open", htf_targets=("15m", "1h", "4h", "D"), **SM_POST),
    "new-multi-tf-scan": dict(scan_tfs=(1, 2, 3, 4, 5, 15), **SM_POST),
    "new-2m-fvg-ce": dict(two_min_ce=True, **SM_POST),
    "A5-skip-fvg-near-stop-pool": dict(fvg_skip_below_pool_short=True, fvg_pool_gap_pts=2.0, **SM_POST),
    "A5-multitf-hold-test": dict(mtf_hold=True, entry_tf="5m", **SM_POST),
    "M13-swing-confirm-gate": dict(ote="limit", ote_gate_4th=True, **SM_POST),
    "M13-reanchor-parent": dict(ote="limit", ote_reanchor=True, ote_cancel=True, **SM_POST),
    "M13-nested-ranges": dict(ote="limit", ote_nested=True, **SM_POST),
    "M13-nested-ranges_third": dict(ote="filter", ote_nested=True, ote_parent_third=True, **SM_POST),
    "M13-short-ote-mirror": dict(ote="limit", **SM_POST),
    "A12-ltf-ob-upper-half": dict(ob_entry_px="mt", ob_mt_range="range"),
    "A12-ob-reached-body": dict(ob_reach="body", allow_htf_array_premise=True, htf_bias="react"),
}

# --- caption-gap pass, entries_stops_sizing #2/3 (definitions_pd_arrays_structure.md, levels_liquidity_targets.md, management_partials_trailing_exits.md, models_setups_entries.md, stops_sizing_scaling_in.md): one variant per gap id ---
_ES2_DECISIONS = {
    "new-ob-session-filter": dict(ob_session_filter=True),
    "new-ob-session-filter_arrays": dict(ob_session_filter=True, entry_arrays=("ob",), **SM_POST),
    "A12-mt-grading": dict(ob_grade_mult=(1.0, 0.5), mt_break="close"),
    "A12-mt-grading_arrays": dict(ob_grade_mult=(0.5, 1.0), entry_arrays=("ob",), **SM_POST),
    "A6-voids-fill-holding-range": dict(gap_risk="widen", **SM_POST),
    "A6-voids-fill-holding-range_skip": dict(gap_risk="skip", **SM_POST),
    "A17-rb-trend-context": dict(rb_ctx_mult=0.5, rb_pools=True, **SM_POST),
    "B5-execution-tf-15m-min": dict(entry_fvg_min_tf=15, **SM_POST),
    "B5-execution-tf-15m-min_5": dict(entry_fvg_min_tf=5, **SM_POST),
    "A12-mt-worked-both-sides": dict(ob_mt_two_sided=True),
    "A11-bpr-mt-overshoot-cap": dict(stop_bpr_mt=True, bpr_adj_pts=3.0, **SM_POST),
    "new-fvg-wick-ce": dict(fvg_wick_ce=True, **SM_POST),
    "new-fvg-wick-ce_ladder": dict(fvg_wick_ce=True, entry="ladder", **SM_POST),
    "A12-mt-retrace-after-stop-run": dict(ob_mt_if_swept=True),
    "A12-mt-retrace-after-stop-run_arrays": dict(ob_mt_if_swept=True, entry_arrays=("ob",), **SM_POST),
    "A13-breaker-close-beyond-higher-array": dict(bz_higher_array=True, bz_higher_pts=10.0, breaker_entry="fallback", **SM_POST),
    "new-friday-near-draw-shallow-entry": dict(fri_shallow=True, ob_entry="post_mss", htf_resist_cap=False),
    "new-friday-near-draw-shallow-entry_breaker": dict(fri_shallow=True, fri_shallow_edge="breaker", ob_entry="post_mss", htf_resist_cap=False, breaker_entry="fallback"),
    "A12-mt-grading_tol": dict(ob_grade_mult=(1.0, 0.5), ob_grade_tol=0.25, mt_break="close"),
    "A12-mt-grading_fvg_ob": dict(ob_grade_mult=(0.5, 1.0), stop_mode="ob_mt", **SM_POST),
    "A12-mt-worked-both-sides_arrays": dict(ob_mt_two_sided=True, entry_arrays=("ob",), **SM_POST),
    "new-ob-session-filter_windows": dict(ob_session_filter=True, ob_session_windows=((120, 300), (570, 660))),
    "E1-gap-risk_near": dict(gap_risk="widen", gap_risk_near_pts=4.0, **SM_POST),
    "E1-market-on-touch_dead_mult": dict(entry_order="market_on_touch", mot_dead_mult=2.0, **SM_POST),
    "E5-breakaway-gap-chase_bars": dict(breakaway_chase=True, breakaway_chase_bars=1, **SM_POST),
    "E2-iofed-depth-second-gap_tol": dict(entry="auto2", iofed_gap_bars=8, iofed_gap_pts=5.0, **SM_POST),
    "E12-equal-size-adds_n": dict(add_sizes="equal_or_less", add_max_n=2, **SM_POST),
    "E12-ladder-6321": dict(add_ladder="6321", **SM_POST),
    "E12-adds-after-partials-intraday_high_vol_1": dict(add_after_partial="high_vol", add_hv_mult=1.2, **SM_POST),
    "E1-wick-ce-lookback": dict(fvg_wick_ce=True, wick_ce_refine=True, wick_ce_lookback=60, **SM_POST),
    "E12-second-stage-ob-at-MT": dict(vi_ob_add=True, **SM_POST),
    "E12-second-stage-ob-at-MT_entry": dict(vi_ob_entry=True, **SM_POST),
    "E12-add-while-falling-toward-VI": dict(vi_add_early_pts=0.5, **SM_POST),
    "E2-far-edge-fvg-over-breaker": dict(entry="far_on_breaker", breaker_entry="fallback", **SM_POST),
    "E1-close-proximity-entries": dict(close_proximity=True, close_prox_windows=((570, 720),), **SM_POST),
    "E2-vi-primary-entry-array": dict(vi_first=True, **SM_POST),
    "A5-wick-ce-inside-fvg-exact-entry": dict(wick_ce_refine=True, **SM_POST),
    "E4-redelivery-wick-suffices": dict(retrace_candle="intrabar", e4_wick_ok=True, **SM_POST),
    "E4-redelivery-wick-suffices_color": dict(e4_color=True, **SM_POST),
    "E2-fvg-first-then-ob-open": dict(fvg_then_ob=True, **SM_POST),
    "E5-stop-feasibility-at-entry-location": dict(max_stop_pts=6.0, stop_mode="ce2", evolve_fvg=True, **SM_POST),
    "E2-iofed-breaker-exact-match": dict(breaker_iofed=True, breaker_entry="fallback", **SM_POST),
    "E5-breakaway-gap-chase": dict(breakaway_chase=True, **SM_POST),
    "M10-ifvg-stop-below-whole-ifvg": dict(ifvg_entries=True, ifvg_stop="far", ifvg_ob_add=True, **SM_POST),
    "E2-iofed-depth-second-gap": dict(entry="auto2", **SM_POST),
    "E1-market-on-touch": dict(entry_order="market_on_touch", **SM_POST),
    "E1-market-on-touch_level": dict(entry_order="market_on_touch", mot_next_open=False, **SM_POST),
    "E3-entry-spread-offset": dict(entry_offset_ticks=1, **SM_POST),
    "E3-entry-spread-offset_2": dict(entry_offset_ticks=2, **SM_POST),
    "A12-same-candle-retrace": dict(ob_arm="intrabar_htf"),
    "E12-equal-size-adds": dict(add_sizes="equal_or_less", **SM_POST),
    "E12-equal-size-adds_013": dict(add_sizes="equal_013", **SM_POST),
    "E12-equal-size-adds_far_edge": dict(add_far_edge=True, **SM_POST),
    "E12-equal-size-adds_wick_retouch": dict(add_wick_retouch=True, **SM_POST),
    "E12-equal-size-adds_htf_fvg": dict(add_htf_fvg_edge=True, **SM_POST),
    "E12-ladder-631": dict(add_ladder="631", **SM_POST),
    "E12-ladder-631_6421": dict(add_ladder="6421", **SM_POST),
    "E12-067-citation-wrong": dict(add_ladder="067", add_on_ifvg=True, add_stop_under_array=True, ifvg_entries=True, **SM_POST),
    "E12-in-zone-larger-second": dict(in_zone_ladder=True, breaker_entry="fallback", **SM_POST),
    "E12-adds-after-partials-intraday": dict(add_after_partial="inv_fvg", **SM_POST),
    "E12-adds-after-partials-intraday_high_vol": dict(add_after_partial="high_vol", add_hv_mult=0.8, **SM_POST),
    "E12-add-cutoff-definition": dict(add_form_eq=True, **SM_POST),
    "E12-trend-day-adds": dict(add_day_mode="trend_day", add_leg_cut=True, add_cut="leg75", **SM_POST),
    "E12-low-end-add-conditions": dict(add_low_end=True, add_low_end_size="ladder", **SM_POST),
}
DECISIONS.update(_ES1_DECISIONS)

# --- caption-gap pass, entries_stops_sizing #3/3 (stops_sizing_scaling_in.md items 11-62): one variant per gap id ---
_OBPRE = dict(ob_entry="pre_break", htf_resist_cap=False, draw_lock="off")
_ES3_DECISIONS = {
    "E12-repeat-dig-smaller-add": dict(add_dig_mult=0.67, add_on="retest", **SM_POST),
    "E12-single-add-variants": dict(add_momentum=True, add_mom_r=0.25, ob_adds=True, **_OBPRE),
    "E12-wick-ce-add-5m": dict(add_wick_ce=True, **SM_POST),
    "E12-631-vi-wickce-invalidation": dict(vi_ladder=True, vi_ladder_exit=True, add_ladder="631", **SM_POST),
    "E12-liquidity-void-add": dict(add_void=True, **SM_POST),
    "X8-downclose-wickce-add": dict(add_gate_wick=True, **SM_POST),
    "E12-mohawk-add-ifvg": dict(ifvg_entries=True, ifvg_mohawk_add=True, **SM_POST),
    "E12-mm-sell-model-adds": dict(add_reclaimed_ob=True, **SM_POST),
    "E11-funded-account-caps": dict(daily_loss_pct=0.02, **SM_POST),
    "E11-portfolio-exposure-cap": dict(max_exposure_pct=0.02, **SM_POST),
    "E8-alloc-30pct": dict(alloc_frac=0.30, risk_pct=0.01, max_total_risk_pct=0.011, **SM_POST),
    "E8-alloc-30pct_2pct": dict(alloc_frac=0.30, risk_pct=0.02, max_total_risk_pct=0.021, **SM_POST),
    "E8-2pct-new-trader": dict(risk_pct=0.015, max_total_risk_pct=0.016, t1_fixed_r=1.0, t1_fixed_all=True, **SM_POST),
    "E8-E9-5pct-near-htf": dict(htf_near_risk_pct=0.05, **SM_POST),
    "E8-E9-5pct-near-htf_literal": dict(htf_near_risk_pct=0.05, htf_near_add_literal=True, **SM_POST),     # review fix: the first unit and each add at 5 %, total cap htf_near_cap_pct
    "E8-E9-5pct-near-htf_any": dict(htf_near_risk_pct=0.05, htf_near_any=True, **SM_POST),         # the broader reading: any HTF level in range, draw or not
    "E8-risk-by-trade-class": dict(class_risk={"scalp": 0.005, "day": 0.012}, t1_fixed_r=1.0, t1_fixed_all=True, **SM_POST),
    "E8-leverage-cap-3x": dict(max_lev=3.0, **SM_POST),
    "E8-new-trader-drill": dict(stop_mode="fixed", stop_fixed_pts=5.0, t1_fixed_pts=5.0, t1_fixed_all=True, fixed_units=1, entry="edge_1tick", adds=(), **SM_POST),
    "E8-new-trader-graduation": dict(trader_mode="new", grad_block=3, grad_max=4, **SM_POST),
    "E9-deep-discount-reduced": dict(deep_run_mult=0.5, deep_run_weeks=2, **SM_POST),
    "E9-frequency-small-size": dict(freq_ref=1.0, **SM_POST),
    "new-probe-position": dict(probe_mult=0.25, probe_t=600, htf_bias="react", **SM_POST),
    "E6-wick-ce-stop": dict(stop_mode="wick_ce", trail_wick_ce=True, **SM_POST),
    "M2-stop-by-fvg-choice": dict(stop_mode="m2_auto", fvg_pick="2022", **SM_POST),
    "E6-old-low-rejection-body": dict(stop_old_low_body=True, **SM_POST),
    "E6-nwog-stop": dict(stop_gap_edge="own", gap_mode="ict", **SM_POST),
    "E6-nwog-stop_all": dict(stop_gap_edge="all", gap_mode="ict", **SM_POST),
    "E6-three-pd-arrays": dict(stop_mode="three_pd", **SM_POST),
    "E6-next-pd-array": dict(stop_mode="next_pd", **SM_POST),
    "E6-bpr-75-stop": dict(stop_mode="bpr75", **SM_POST),
    "E6-bpr-75-stop_lower": dict(stop_mode="bpr75", bpr75_ref="lower", **SM_POST),
    "E6-new-trader-wide-stops": dict(trader_mode="new", stop_widen_new=True, reentry_half=True, **SM_POST),
    "E6-refined-stop-htf": dict(stop_htf_anchor=True, **SM_POST),
    "E6-attempt-based-stop": dict(reentry_half=True, reentry_stop="ob_low", **SM_POST),
    "E6-ob-body-stop": dict(ob_stop_kind="body", **_OBPRE),
    "E6-ob-body-stop_wick": dict(ob_stop_kind="wick", **_OBPRE),
    "A12-ob-anchor": dict(ob_anchor="last_open", ob_adds=True, **_OBPRE),
    "E6-mitigation-block-stop": dict(mit_entries=True, **SM_POST),
    "E6-propulsion-mt": dict(prop_entry=True, prop_stop="mt", **SM_POST),
}
DECISIONS.update(_ES2_DECISIONS)
DECISIONS.update(_ES3_DECISIONS)

# --- caption-gap pass: targets_partials #1/4 (name prefix = gap id; every variant is a valid Params set) ---------------------------------------------------------------------------------------------
_TP_TBL = dict(htf_bias="combo", draw_lock="off", htf_resist_cap=False, ob_entry="post_mss")        # the variants that read the htf table row (bias_htf columns)
_TP1_DECISIONS = {
    "BH-B14-consolidation-week-reversion": dict(nwog_revert_targets=True, nwog_regime="tag", gap_mode="ict", **_TP_TBL),
    "BH-B19-DXY-falling-risk-on": dict(dxy_rally_cap=True, **SM_POST),
    "BH-L4-resistance-definitions": dict(resist_def="both", resist_overlaps=3, **_TP_TBL),
    "BH-L4-resistance-definitions_filter": dict(resist_def="struct", resist_overlaps=8, resist_filter=True, **_TP_TBL),
    "X3-a21-eq-after-raid": dict(post_raid_cap=True, **_TP_TBL),
    "X3-a21-rebalance-to-eq": dict(eq_first_rung=True, **_TP_TBL),
    "L14-monthly-to-weekly-range": dict(htf_range_runner=True, matrix_tf_lower=True, htf_runner_frac=0.1, htf_bias="react", draw_lock="session", ob_entry="post_mss"),
    "T4-or-needs-bias-iof": dict(or_needs_bias=True, or_extra=True, **_TP_TBL),
    "N2-nfp-week-imprecise-targets": dict(nfp_week_split=True, nfp_week_partial=0.8, nfp_week_inside_pts=1.0, ladder_by_day=True, vi_arrays=True, htf_targets=("1h", "4h", "D"), **SM_POST),
    "N1-nfp-no-htf-hold": dict(nfp_no_htf_targets=True, vi_arrays=True, htf_targets=("1h", "4h", "D"), **SM_POST),
    "N1-nfp-no-htf-hold_flat": dict(nfp_no_htf_targets=True, nfp_flat_by=720, vi_arrays=True, htf_targets=("1h", "4h", "D"), **SM_POST),
    "N4-eve-of-high-impact": dict(eve_mode="tag", eve_risk_mult=0.5, **SM_POST),
    "N4-eve-of-high-impact_bnb": dict(eve_mode="bnb", eve_target_pts=5.0, eve_risk_mult=0.5, **SM_POST),
    "new-skip-high-resistance": dict(skip_high_resistance="tag", hr_max_obstacles=3, **SM_POST),
    "new-skip-high-resistance_skip": dict(skip_high_resistance="skip", hr_max_obstacles=3, **SM_POST),
    "L4-hrlr-news-exception": dict(hrlr_news_only=True, lrlr_max=2, draw_lock="session", ob_entry="post_mss", htf_resist_cap=False),
    "A3-reh-under-older-high": dict(reh_merge_pts=2.0, eq_pref="rank", **SM_POST),
    "A3-reh-under-older-high_3pt": dict(reh_merge_pts=3.0, eq_pref="rank", **SM_POST),
    "A6-measuring-gap-anchor": dict(measuring_gap=True, measuring_target=True, measuring_anchor="far", **SM_POST),
    "A6-measuring-gap-anchor_dup": dict(measuring_gap=True, measuring_target=True, measuring_anchor="dup", **SM_POST),
    "A10-vi-target-ladder": dict(vi_arrays=True, daily_vi_targets=True, vi_void_level=True, vi_ob_levels=True, vi_keep_traded=True, vi_return_tag=True, vi_wick_overlap=False, **SM_POST),
    "A11-bpr-clear-for-htf-targets": dict(bpr_gate_htf=True, htf_targets=("1h", "4h", "D"), **SM_POST),
    "L10-A17-old-high-target-ladder": dict(old_high_ladder=True, speed_frac=0.2, **SM_POST),
    "N-opposing-fvg-speed-bump": dict(speed_bump_tfs=(5,), fvg_targets=True, htf_resist_cap=True, htf_resist_tfs=("5m", "15m", "1h", "4h", "D"), htf_bias="combo", draw_lock="off", ob_entry="post_mss"),
    "A6-measuring-gap-confirmation": dict(measuring_gap=True, measuring_target=True, measuring_qualify=True, measuring_need_pool=True, **SM_POST),
    "A23-stubby-wick-first-approach": dict(stubby_wick_ce=True, stubby_frac=0.2, **SM_POST),
    "A10-void-levels-persistence_days": dict(void_ce_rung=True, void_persist_days=5, vi_arrays=True, vi_wick_overlap=False, **SM_POST),
    "A10-void-levels-persistence": dict(void_ce_rung=True, void_targets=True, vi_arrays=True, vi_wick_overlap=False, **SM_POST),
    "A9-vi-quarters": dict(vi_quarters=True, vi_arrays=True, **SM_POST),
    "A22-array-reuse": dict(array_reuse="reuse", skip_exhausted=True, htf_no_time_stop=True, time_stop_min=10, htf_targets=("1h", "4h", "D"), **SM_POST),
    "A22-array-reuse_tiebreak": dict(array_reuse="tiebreak", skip_exhausted=True, target_hygiene=("htf",), htf_targets=("1h", "4h", "D"), **SM_POST),
    "L4-lrlr-bounds": dict(lrlr_zone=True, **SM_POST),
    "A10-one-sided-leg-levels": dict(leg_mt_target=True, leg_start_target=True, **SM_POST),
    "L14-dealing-range-redefine_irl": dict(erl_range_swings=True, erl_range_update="swing", irl_entries=("fvg", "ob", "void"), **SM_POST),
    "L14-dealing-range-redefine": dict(erl_range_swings=True, erl_range_update="swing", **SM_POST),
    "A22-breaker-precedence": dict(breaker_first=True, breaker_overtake=True, **SM_POST),
    "A22-rejection-block-fallback": dict(rb_fallback=True, rb_targets="ladder", **SM_POST),
    "A22-matrix-anchor-market-price": dict(matrix_anchor="price", matrix_targets=("breaker", "mitigation", "rejection"), **SM_POST),
    "A22-old-level-polarity": dict(level_polarity=True, **SM_POST),
    "A21-ob-strength-by-location": dict(ob_location_cap=True, ob_entry="pre_break", htf_bias="combo", draw_lock="off", htf_resist_cap=False),
    "new-swing-grades": dict(swing_grade_tag=True, **SM_POST),
    "new-swing-projection-fulcrum": dict(sd_targets=True, sd_anchor="fulcrum_week", sd_need_array=True, **SM_POST),
}
DECISIONS.update(_TP1_DECISIONS)


# --- caption-gap pass: targets_partials #2/4 (name prefix = gap id; every variant is a valid Params set) ---------------------------------------------------------------------------------------------
_TP2_DECISIONS = {
    "L4-target-below-eq-leg": dict(draw_below_eq=True, eq_leg="rally", **SM_POST),
    "L4-target-below-eq-leg_imb": dict(draw_below_eq=True, eq_leg="rally", eq_beyond_imb=True, **SM_POST),
    "L4-resistance-runs": dict(hrlr_time_k=1.0, linger_bars=10, linger_pts=1.0, **SM_POST),
    "L4-resistance-runs_clear": dict(clear_path=True, lrlr_max=12, **SM_POST),
    "L4-session-pool-before-rel": dict(session_pool_first=True, eq_pref="rank", **SM_POST),
    "L5-nwog-target-ladder": dict(nwog_ladder=True, nwog_near_frac=0.0, nwog_ce_frac=0.8, nwog_halfway=True, **SM_POST),
    "L5-event-horizon-objective": dict(event_horizon_target=True, **SM_POST),
    "L5-old-nwog-in-consolidation": dict(nwog_magnet=True, consol_min_bars=6, consol_max_adr=0.3, **SM_POST),
    "L7-org-overshoot-discount": dict(org_beyond=True, org_beyond_adr=0.5, org_draw="draw", **SM_POST),
    "L7-org-partial-close-orderflow": dict(org_ce_if_flow=True, org_draw="draw", **SM_POST),
    "L7-org-breaker-inside": dict(org_breaker_stop=True, org_draw="draw", **SM_POST),
    "L9-htf-fvg-target-ladder": dict(htf_gap_gate=True, htf_gap_final="ce", fvg_quadrants=True, htf_far_edge=True, **SM_POST),
    "L9-htf-fvg-target-ladder_far_edge": dict(htf_gap_gate=True, htf_gap_final="far_edge", fvg_quadrants=True, htf_far_edge=True, **SM_POST),
    "L9-htf-fvg-target-ladder_weekly": dict(weekly_bisi_ts_block=True, keep_traded_wfvg=True, turtle_soup="2023", **SM_POST),
    "L10-intraday-wick-ce": dict(wick_tfs=("1h", "4h"), wick_long_only=True, min_obj_frac=0.2, **SM_POST),
    "L12-sd-activation": dict(sd_targets=True, sd_arm="close", sd_arm_bars=1, **SM_POST),
    "L12-ref-rolls-to-new-high": dict(sd_targets=True, sd_ref_roll=True, **SM_POST),
    "L12-cluster-anchors": dict(sd_targets=True, sd_multi_tiers=("itl", "ltl"), sd_cluster_min=3, sd_cluster_ticks=2, sd_ref_roll=True, **SM_POST),
    "L12-projection-exit-1tick": dict(sd_targets=True, sd_anchor="entry_low", proj_exit_ticks=1, **SM_POST),
    "L12-cap-at-htf-array": dict(sd_targets=True, sd_cap_htf=True, sd_first_beyond=False, **SM_POST),
    "L12-prior-session-swing-htf-extreme": dict(sd_targets=True, sd_anchor="m15_leg", sd_htf_extreme=True, sd_htf_tol=1.0, **SM_POST),
    "L12-sd-in-premium-consolidation": dict(sd_targets=True, sd_premium_consol=True, consol_day_rules="tag", **SM_POST),
    "L12-minus3-sd-last-hour": dict(sd_targets=True, sd_anchor="mss_leg", sd_last_hour_k=3.0, **SM_POST),
    "L13-org-sd-projection": dict(proj_org_reprice=True, proj_org_kmax=12, sd_htf_tol=1.0, proj_exit_ticks=1, **SM_POST),
    "L14-session-pools-only": dict(session_pools_mode="only", **SM_POST),
    "L14-session-pools-only_rank": dict(session_pools_mode="rank", **SM_POST),
    "L14-session-pools-only_extended": dict(session_pools_mode="extended", **SM_POST),
    "L15-room-measure-anchors": dict(room_ref="htf_far", **SM_POST),
    "L15-first-sth-offering-5": dict(t1_skip_near=True, **SM_POST),
    "X1-london-0300-fvg-draw": dict(overnight_5m_fvgs=True, draw_lock="session", ob_entry="post_mss", htf_resist_cap=False),
    "X1-htf-ob-open-target": dict(htf_ob_open=True, htf_ob_open_final=True, htf_targets=("1h", "4h", "D", "W"), **SM_POST),
    "B2-target-beyond-pool-inefficiency": dict(beyond_pool_final=True, beyond_pool_adr=0.25, **SM_POST),
    "new-pool-break-accel-vs-reject": dict(break_accel_gate=True, break_accel_mult=1.5, **SM_POST),
    "new-old-pool-redelivery": dict(swept_pool_targets=True, **SM_POST),
    "L13-breaker-range-sd-weekly": dict(proj_breaker=True, proj_breaker_k=(1.0, 2.0), **SM_POST),
    "new-level-confluence-scoring": dict(confl_rank=True, confl_tol_frac=0.001, **SM_POST),
    "D23-inception-fulcrum-anchor": dict(sd_targets=True, sd_anchor="fulcrum", sd_fulcrum_def="inception", sd_arm="close", **SM_POST),
    "L12-deep-sd-pd-convergence": dict(sd_targets=True, sd_deep_conv=True, sd_conv_ticks=2, sd_levels=(1.0, 1.5, 2.0, 2.5, 3.0), **SM_POST),
    "new-defended-level": dict(defended_filter=True, defended_band_adr=0.1, defended_touches=4, defended_bars=200, **SM_POST),
}
DECISIONS.update(_TP2_DECISIONS)


# --- caption-gap pass: targets_partials #3/4 (name prefix = gap id; every variant is a valid Params set) ---------------------------------------------------------------------------------------------
_TP3_DECISIONS = {
    "L15-min-3r-final-draw": dict(min_rr_final=3.0, **SM_POST),
    "new-void-fill-target": dict(void_legs=True, void_leg_mult=1.5, void_max_opp=1, **SM_POST),
    "L13-sweep-low-measured-move": dict(mm_targets=True, mm_anchor="reanchor", **SM_POST),
    "X1-bullish-objective-order": dict(ob_target_order=True, ob_entry="both", draw_lock="off", htf_resist_cap=False),
    "L3-daily-target-weekly-beyond": dict(weekly_beyond_mode="tag", pool_prev_week=True, pool_prev_month=True, **SM_POST),
    "L3-daily-target-weekly-beyond_require": dict(weekly_beyond_mode="require", pool_prev_week=True, pool_prev_month=True, **SM_POST),
    "new-double-top-projection": dict(dt_proj=True, **SM_POST),
    "new-60day-range-grades": dict(grades60=True, grades60_src="body", **SM_POST),
    "new-60day-range-grades_wick": dict(grades60=True, grades60_src="wick", **SM_POST),
    "new-60day-range-grades_range_only": dict(grades60=True, grades60_range_only=True, **SM_POST),
    "L14-target-past-eq": dict(target_past_eq60=True, htf_targets=("1h", "4h", "D", "W"), **SM_POST),
    "L13-cc-extension-projections": dict(proj_ext_anchor="stop_run", proj_ext2=1.62, **SM_POST),
    "L13-cc-extension-projections_sym": dict(proj_ext_anchor="stop_run", proj_ext_sym=True, **SM_POST),
    "L13-cc-extension-projections_midweek": dict(proj_ext_anchor="midweek", proj_ext2=1.68, **SM_POST),
    "new-swing-target-breaker-cap": dict(daily_breaker_cap=True, **SM_POST),
    "LLT3-target-confluence-projection-adr-array": dict(adr_conv_target=True, adr_conv_pts=1.0, adr_conv_last=690, sd_targets=True, **SM_POST),
    "LLT3-adr5-target-ladder": dict(adr_target=True, adr_frac=1.0, adr_t2_htf=True, adr_ext=True, adr_anchor="day_low", **SM_POST),
    "LLT3-adr5-target-ladder_london": dict(adr_target=True, adr_frac=1.0, adr_t2_htf=True, adr_ext=True, adr_anchor="london_low", **SM_POST),
    "LLT3-pm-measured-move-am-leg": dict(pm_am_leg=True, **SM_POST),
    "LLT3-consolidation-day-overnight-targets": dict(consol_overnight_targets=True, consol_day_rules="tag", **SM_POST),
    "LLT3-wide-or-bias-end": dict(wide_or_draw=True, wide_or_mult=1.5, htf_bias="draw", **SM_POST),
    "LLT3-pm-target-am-rejection-block": dict(pm_am_rb=True, **SM_POST),
    "LLT3-pm-reversal-launch-array-filter": dict(pm_launch_filter=True, **SM_POST),
    "LLT3-session-targets-15m-60m": dict(session_obj_tf=True, draw_lock="session", ob_entry="post_mss", htf_resist_cap=False),
    "LLT3-impulse-retrace-expansion": dict(mm_targets=True, mm_anchor="impulse", **SM_POST),
    "X2-pdarray-exit-at-or-inside-edge": dict(fvg_target_level="at_edge", htf_targets=("1h", "4h", "D", "W"), **SM_POST),
    "X2-pdarray-exit-at-or-inside-edge_deep": dict(fvg_target_level="deep", fvg_deep_frac=0.75, htf_targets=("1h", "4h", "D", "W"), **SM_POST),
    "X2-pool-exit-at-or-before": dict(pool_exit="before", pool_before_ticks=2, pool_exit_fomc_before=True, **SM_POST),
    "X2-pool-exit-at-or-before_at": dict(pool_exit="at", **SM_POST),
    "X2-projection-target-1tick-before": dict(proj_kind=True, proj_before_pts=0.25, sd_targets=True, **SM_POST),
    "X2-exit-buffer-range": dict(exit_before_pts=1.0, exit_mode="before", **SM_POST),
    "X2-exit-buffer-before-day-extreme": dict(adr_target=True, adr_frac=1.0, adr_before_frac=0.15, **SM_POST),
    "X3-new-vs-experienced-partials": dict(partial_mode="new", new_first=0.8, **SM_POST),
    "X3-new-vs-experienced-partials_experienced": dict(partial_mode="experienced", **SM_POST),
    "X3-new-vs-experienced-partials_terminus": dict(partial_mode="terminus", **SM_POST),
    "X3-full-pull-vs-mandatory-partial": dict(exit_mode2="pay_first", speed_skip=True, **SM_POST),
    "X3-full-pull-vs-mandatory-partial_full_pull": dict(exit_mode2="full_pull", **SM_POST),
    "X3-full-pull-vs-mandatory-partial_hold_runner": dict(exit_mode2="hold_runner", **SM_POST),
    "X3-pool-below-untraded-htf-partial": dict(pool_milestone=0.5, htf_bias="draw", **SM_POST),
    "X3-no-collapse-intermediate-pools": dict(no_collapse_htf=True, no_collapse_keep=0.2, **SM_POST),
    "D13-speed-bump-ladder-004": dict(ladder_preset="004", **SM_POST),
    "X3-partial-size-by-energy": dict(energy_split=True, energy_room_pts=5.0, **SM_POST),
    "X3-five-handle-first-partial-before-draw": dict(fixed_partials=(5.25, 10.0), fixed_partial_fracs=(0.25, 0.25), exit_fill_through=0.0, **SM_POST),
    "X3-gradient-ladder-htf-target": dict(partial_mode="quarters", ladder_max_levels=6, htf_targets=("1h", "4h", "D", "W"), **SM_POST),
    "X3-037-three-unit-ladder": dict(ladder_preset="037", **SM_POST),
    "X3-037-three-unit-ladder_ce": dict(ladder_preset="037", ladder037_ce=True, **SM_POST),
}
DECISIONS.update(_TP3_DECISIONS)


# --- caption-gap pass: targets_partials #4/4 (name prefix = gap id; every variant is a valid Params set) ---------------------------------------------------------------------------------------------
HT4 = ("1h", "4h", "D", "W")
_TP4_DECISIONS = {
    "X3-041-projection-first-then-nwog": dict(ladder_preset="041", be_on="t1", be_pad_pts=1.0, sd_targets=True, htf_targets=HT4, **SM_POST),
    "X3-resting-1lot-partials-vi-final": dict(ladder_preset="096", vi_arrays=True, **SM_POST),
    "X3-layered-pool-ladder-runner": dict(weekly_hl_rung=True, runner_frac=0.2, **SM_POST),
    "X3-layered-pool-ladder-runner_collapse": dict(weekly_hl_rung=True, collapse_adr_frac=1.0, runner_frac=0.2, **SM_POST),
    "X3-best-case-80-85-capture": dict(capture_zone=True, capture_n=3, **SM_POST),
    "X3-half-range-runner-success": dict(runner_at_half=True, **SM_POST),
    "X3-runner-htf-target": dict(runner_htf=True, runner_htf_pts=2.0, runner_frac=0.2, **SM_POST),
    "X3-runner-htf-target_steps": dict(runner_htf=True, runner_htf_steps=True, runner_htf_pts=2.0, runner_frac=0.2, **SM_POST),
    "X3-gap-speed-bump-before-pool": dict(gap_speed_bump_partial=0.25, bump_max_pts=2.0, **SM_POST),
    "X3-r-multiple-partials": dict(partial_trigger="cc02_001", **SM_POST),
    "X3-r-multiple-partials_cc02_003": dict(partial_trigger="cc02_003", **SM_POST),
    "X3-partial-60m-eq": dict(eq60_rung=True, eq60_frac=0.25, **SM_POST),
    "X3-first-profit-premium-subrange": dict(subrange_first=True, htf_targets=HT4, **SM_POST),
    "X3-scaleout-skip-and-confluence": dict(confluence_weight=True, htf_targets=HT4, **SM_POST),
    "X3-scaleout-skip-and-confluence_only": dict(confluence_weight=True, confluence_only=True, htf_targets=HT4, **SM_POST),
    "X3-scale-through-void": dict(void_ladder=True, void_targets=True, **SM_POST),
    "X3-mm-model-target": dict(mm_first=0.8, mm_targets=True, mm_oc_entry=True, mmxm_ctx=True, **SM_POST),
    "X3-fulcrum-exit-modes": dict(fulcrum_exit="ladder", sd_anchor="fulcrum", sd_targets=True, **SM_POST),
    "X3-fulcrum-exit-modes_trail": dict(fulcrum_exit="trail", sd_anchor="fulcrum", sd_targets=True, htf_bias="combo", use_bias=True, **SM_POST),
    "M14-tgif-management": dict(tgif=True, tgif_zone=True, tgif_exits="066", tgif_reentry_pm=True, tgif_last_hour_cover=True, draw_lock="off", htf_resist_cap=False),
    "L13-multi-sd-breaker-confluence": dict(proj_breaker_multi=True, proj_k_max=7.5, sd_cluster_ticks=4, htf_targets=HT4, **SM_POST),
    "L4-lrlr-ceiling": dict(lrlr_ceiling=True, **SM_POST),
    "L4-lrlr-ceiling_beyond": dict(lrlr_ceiling=True, lrlr_allow_beyond=True, **SM_POST),
    "A12-opposing-ob-time-of-day": dict(ob_target_tod=True, ob_targets_1m=True, **SM_POST),
    "X1-consol-sweep-target-eq": dict(consol_eq_target=True, consol_eq_bars=60, consol_adr_frac=0.35, htf_bias="combo", use_bias=True, **SM_POST),
    "new-strength-no-return-discount-array": dict(strength_hold=True, **SM_POST),
    "B17-consolidation-no-runners": dict(consol_no_runner=True, htf_targets=HT4, **SM_POST),
    "M7-pm-mss-after-1300-targets": dict(pm_ladder_am=True, pm_sd_mult=1.5, **SM_POST),
    "M0-target-opposite-extreme-same-range": dict(same_range_t1=True, extra_pools=True, **SM_POST),
    "L4-lrlr-repeated-buys": dict(lrlr_zone=True, lrlr_ceiling=True, **SM_POST),
    "L15-min-3R-prefer-5R": dict(min_rr_final=5.0, **SM_POST),
    "new-tf-matches-objective": dict(tf_target_cap=True, **SM_POST),
    "new-sellstop-run-before-void-fill": dict(void_draw=True, void_rearm=True, void_targets=True, **SM_POST),
    "OT-target-progression": dict(target_stage=True, stage_targets=(10.0, 15.0, 20.0), stage_weeks=4, stage_drop=True, t1_fixed_pts=10.0, **SM_POST),
    "new-rr-month-gate": dict(rr_month_gate=True, rr_big=5.0, rr_n_big=1, rr_relaxed=2.0, **SM_POST),
    "E8-2pct-split-experienced": dict(ladder_kind="half_3r", risk_pct=0.02, max_total_risk_pct=0.02, adds=(), **SM_POST),
    "L15-min-rr-3": dict(min_rr_final=3.0, **SM_POST),
    "T7-1450-targets": dict(m1450_targets=True, m1450_mid_open=True, extra_pools=True, **SM_POST),
    "T8-pm-carry-condition": dict(pm_carry_draw=True, pm_carry_erase=True, skip_balanced=True, draw_lock="session", ob_entry="post_mss", htf_resist_cap=False),
}
DECISIONS.update(_TP4_DECISIONS)


# --- caption-gap pass: management_exits #1/3 (name prefix = gap id; every variant is a valid Params set) --------------------------------------------------------------------------------------------------------
_ME1_DECISIONS = {
    "BH-B14-NWOG-traverse-large-range": dict(nwog_traverse_hold=True, **SM_POST),
    "BH-micro-BPR-tick-match-LOD": dict(tick_match_hold=True, **SM_POST),
    "B6-untouched-premium-arrays-heavy": dict(heavy_gauge=True, heavy_scale=0.33, **SM_POST),
    "T9-strong-am-no-lunch-retrace": dict(no_lunch_retrace_hold=True, lunch_retr_max=0.3, **SM_POST),
    "T9-strong-am-no-lunch-retrace_pm_ext": dict(no_lunch_retrace_hold=True, lunch_retr_max=0.3, pm=(780, 950), pm_done_by=900, **SM_POST),     # + the PM entry after the lunch-high break keeps the last hour (pm_done_by lifted)
    "N5-hold-through-0830": dict(hold_through_0830=True, pre_0700=True, ma_deuce=True, sb_model=True, sb_london=True, **SM_POST),
    "N5-hold-through-0830_off": dict(no_entry_0825=False, pre_0700=True, **SM_POST),
    "N10-thursday-caps-week": dict(thu_cap=True, pre_0700=True, **SM_POST),
    "A11-bpr-retrace-allowance": dict(bpr_abort=True, bpr_limit="mt_body_close_abort", **SM_POST),
    "A11-bpr-retrace-allowance_no_reentry": dict(bpr_abort=True, bpr_limit="no_reentry", **SM_POST),
    "A11-bpr-retrace-allowance_ce_touch": dict(bpr_abort=True, bpr_limit="ce_touch", **SM_POST),
    "A11-bpr-retrace-allowance_mt_warn_far_exit": dict(bpr_abort=True, bpr_limit="mt_warn_far_exit", **SM_POST),
    "A11-bpr-retrace-allowance_far_edge": dict(bpr_abort=True, bpr_limit="far_edge", **SM_POST),
    "A13-breaker-mt-trade-test": dict(breaker_mt_test="trade", **SM_POST),
    "A5-partial-fill-strength-read": dict(far_half_no_adds=True, **SM_POST),
    "A5-quadrants-any-gap-ladder": dict(ce_exit="trade", ce_hold=True, **SM_POST),
    "A5-reclaimed-fvg-full-revisit": dict(fvg_bpr_backstop=True, fvg_abort=True, bpr_abort=True, **SM_POST),
    "A9-broken-vi-retrace-midpoint": dict(vi_mid_exit=True, vi_mid_bars=2, **SM_POST),
    "A8-rip-through-ce-signature": dict(rip_through=True, stall_partial=0.5, **SM_POST),
    "A8-rip-through-ce-signature_wick": dict(rip_through=True, rip_wick_mult=2.0, stall_partial=0.5, **SM_POST),     # the large-wick path object (caption-gap review fix)
    "X9-entry-fvg-immediate-rejection": dict(fvg_full_fill_void=True, **SM_POST),
    "X9-entry-fvg-immediate-rejection_forming_stop": dict(fvg_full_fill_void=True, stop_mode="fvg_candle", **SM_POST),     # the 1-tick-beyond-the-forming-candle stop = the built stop_mode "fvg_candle" (middle candle) [see also fvg_c1_low]
    "L4-resistance-is-delivery-speed": dict(resistance_def="speed", resist_speed_bars=3, **SM_POST),
    "L4-resistance-is-delivery-speed_low_full": dict(resistance_def="speed", resistance_mode="low_full", **SM_POST),
    "A8-ifvg-15m-body-failure": dict(ifvg_fail_tf=15, ifvg_entries=True, ifvg_hold=True, **SM_POST),
    "A6-breakaway-by-refusal": dict(refusal_breakaway=True, **SM_POST),
    "B6-intraday-iof": dict(iof_intraday_exit=True, **SM_POST),
    "B6-intraday-iof_strict": dict(iof_intraday_exit=True, iof_strict=True, iof_tol_bars=3, iof_min_body_ticks=2, **SM_POST),     # the new-high / reversal conditions of the Rule (caption-gap review fix)
    "new-ignore-dojis": dict(**SM_POST),                                  # no switch: no doji logic exists (a regression variant = the post_mss engine; test_dojis_against_the_position_do_not_exit)
    "new-position-trade-grading-fib": dict(pos_switch_frac=0.5),     # PLACEHOLDER: spec only (deferred to M17), the helper me1.pos_trail has no engine hook; this variant changes nothing
    "A2-quick-run-through": dict(run_through_bars=3, run_through_ticks=2.0, **SM_POST),
    "L12-sd-step-to-time-window": dict(sd_time_roll=True, sd_window=(600, 720), sd_targets=True, **SM_POST),
    "L14-hold-above-reached-objective": dict(hold_reached=True, hold_tf=5, **SM_POST),
    "L12-bodies-hold-sd-continuation": dict(sd_body_hold=True, sd_targets=True, **SM_POST),
    "X2-best-case-resting-limit": dict(best_case_limit=True, best_case_mult=1.0, best_case_bulk=0.65, **SM_POST),
    "E1-manual-touch-exits": dict(exit_fill="touch_1tick", exit_slip_ticks=1, **SM_POST),
    "E1-manual-touch-exits_limit_through": dict(exit_fill="limit_through", **SM_POST),
    "X4-be-vi-then-new-ssl": dict(be_mode="vi_then_new_ssl", **SM_POST),
    "X4-be-without-partials": dict(be_mode="through_opposing_fvg", exit_mode2="full_pull", **SM_POST),
    "X4-be-without-partials_full_pull": dict(exit_mode2="full_pull", **SM_POST),     # the opposing-FVG breakeven for the full-pull trade by itself
    "X4-be-plus-cap-htf": dict(be_cap_htf=True, htf_targets=("1h", "4h", "D", "W"), **SM_POST),
    "D14-be-after-adr-fraction": dict(be_mode="adr_frac", be_adr=0.4, **SM_POST),
    "D14-be-after-adr-fraction_05": dict(be_mode="adr_frac", be_adr=0.5, **SM_POST),
    "X5-runner-stop-half-open-profit": dict(runner_stop="leg_eq", runner_eq_after=0.75, **SM_POST),
    "X5-runner-stop-half-open-profit_half_profit": dict(runner_stop="half_profit", **SM_POST),
    "X5-day-trade-stop-no-trail": dict(day_mode_auto=True, day_mode_size=0.5, htf_bias="combo", use_bias=True, **SM_POST),
    "X5-event-tight-lock-020": dict(event_eve_lock=True, **SM_POST),
    "X5-trail-after-protected-gap-confirmed": dict(trail_confirm=True, **SM_POST),
}
DECISIONS.update(_ME1_DECISIONS)


# --- caption-gap pass: management_exits #2/3 (name prefix = gap id; every variant is a valid Params set) ----------------------------------------------------------------------------------------------
_ME2_DECISIONS = {
    "X5-tight-stop-under-swept-pool-near-target": dict(pool_lock_pts=1.5, pool_lock_after=0.8, **SM_POST),
    "X5-tight-stop-under-swept-pool-near-target_day_done": dict(pool_lock_pts=1.5, pool_lock_after=0.8, pool_lock_day_done=True, **SM_POST),
    "X5-no-trail-into-new-inefficiency": dict(trail_after_pool=True, ladder_trail="fvg", **SM_POST),
    "X5-raise-stop-conditional-structure": dict(raise_on_vi=True, raise_on_sth_break=True, **SM_POST),
    "X5-raise-stop-conditional-structure_5m_fvg": dict(raise_on_vi=True, raise_on_sth_break=True, raise_need_5m_fvg=True, **SM_POST),
    "X5-trail-swing-low-at-intermediate-level": dict(trail_swing_at_array=True, **SM_POST),
    "X5-071-trail-anchors": dict(ladder_trail="071", **SM_POST),
    "X5-071-trail-anchors_candle_mt": dict(ladder_trail="candle_mt", **SM_POST),
    "X5-071-trail-anchors_eq_pause": dict(ladder_trail="eq_pause", **SM_POST),
    "X5-071-trail-anchors_rej_block": dict(ladder_trail="rej_block", **SM_POST),
    "X5-ob-open-after-retests": dict(ob_retests=3, **SM_POST),
    "X5-structure-trail-and-cap": dict(ladder_trail="structure", **SM_POST),
    "X5-roll-after-wick-ce-cleared": dict(trail_wick_gate="trade", **SM_POST),
    "X5-roll-after-wick-ce-cleared_close": dict(trail_wick_gate="close", **SM_POST),
    "X5-stop-to-ob-mt-after-run": dict(ob_stop_to_mt_after_run=True, **SM_POST),
    "X5-stop-to-ob-mt-after-run_range": dict(ob_stop_to_mt_after_run=True, mt_mode="range", **SM_POST),
    "X3-htf-target-bank-partial": dict(htf_bank=0.5, htf_targets=("1h", "4h", "D", "W"), **SM_POST),
    "X3-running-down-equity-trigger": dict(rde_partials=True, rde_arm=0.75, rde_frac=0.2, **SM_POST),
    "X3-020-runner-peel-singles": dict(peel_singles=True, gap_q_hold=True, **SM_POST),
    "X3-027-pm-runner-macro": dict(pm_macro_runner=True, pm=(780, 950), **SM_POST),
    "X3-runner-swing-low-must-hold": dict(hh_low_hold=True, hh_low_frac=1.0, **SM_POST),
    "X3-runner-swing-low-must-hold_half": dict(hh_low_hold=True, hh_low_frac=0.5, **SM_POST),
    "X3-marginal-lower-lows-warning": dict(marginal_ext_warn=True, marginal_pts=1.0, marginal_n=2, **SM_POST),
    "X3-marginal-lower-lows-warning_exit": dict(marginal_ext_warn=True, marginal_exit=True, **SM_POST),
    "X3-runner-stall-exits": dict(stall_exits=True, stall_bars=10, **SM_POST),
    "X3-runner-stall-exits_against": dict(stall_exits=True, stall_bars=10, stall_reh_against=True, **SM_POST),      # review fix: (b) read 'against the trade' (a poke under relative equal lows)
    "X3-nfp-wick-ce-ladder-close-test": dict(wick_ce_close_test=True, wick_partials=True, **SM_POST),
    "L16-adr5-60-80-closed": dict(adr_closed_min=0.7, **SM_POST),
    "M13-ote-leave-discount-fast": dict(ote_leave_bars=3, entry_arrays=("ote",), **SM_POST),
    "X7-three-array-exit-trigger": dict(three_array_mode="trade", **SM_POST),
    "X7-three-array-exit-trigger_close": dict(three_array_mode="close", pd3_close_frac=0.5, **SM_POST),
    "X7-three-array-exit-trigger_into": dict(three_array_mode="into", **SM_POST),
    "X7-three-array-exit-trigger_near": dict(three_array_mode="trade", pd3_near_pts=1.0, sister_breaker_hold=True, **SM_POST),
    "X8-hold-above-broken-session-highs": dict(held_hi_action="partial", **SM_POST),
    "X8-hold-above-broken-session-highs_tighten": dict(held_hi_action="tighten", **SM_POST),
    "X8-nwog-ce-pullback-hold": dict(gap_q_hold=True, **SM_POST),
    "X8-fast-through-next-reference": dict(ref_speed_check=True, speed_k=1.5, ref_speed_bars=3, speed_pare=0.5, **SM_POST),
    "X8-opposing-array-torn-through": dict(opp_tear_check=True, **SM_POST),
    "X8-broken-fvg-edge-bump-once": dict(edge_bump_add=True, edge_bump_guard=True, **SM_POST),
    "X8-late-day-fvg-lost-hod-in": dict(late_fvg_flip=True, pm=(780, 950), **SM_POST),
    "X8-sister-index-breaker-hold": dict(sister_breaker_hold=True, three_array_mode="trade", **SM_POST),
    "X8-profitable-stall-exit": dict(stall_at_htf=True, stall_at_htf_bars=30, htf_targets=("1h", "4h", "D", "W"), **SM_POST),
    "X9-lethargic-or-choppy-trade": dict(chop_close=True, after_chop_exit="end_session", sloppy_tests=("chop",), **SM_POST),
    "X9-lethargic-or-choppy-trade_reentry": dict(chop_close=True, after_chop_exit="reentry_allowed", sloppy_tests=("chop",), **SM_POST),
    "X9-071-move-away-from-up-close-pair": dict(upclose_pair_guard=True, **SM_POST),
    "X9-speed-after-fulcrum-break": dict(fulcrum_speed_bars=5, sd_anchor="fulcrum", sd_targets=True, **SM_POST),
    "A13-breaker-far-edge-partial": dict(breaker_far_partial=0.5, **SM_POST),
    "A13-breaker-far-edge-partial_25": dict(breaker_far_partial=0.25, **SM_POST),
    "new-small-fvg-last-line": dict(small_fvg_linger=2, **SM_POST),
    "new-no-down-close-urgency": dict(urgency_runner=True, urgency_stop_pts=1.0, **SM_POST),
    "new-no-down-close-urgency_bulk": dict(urgency_runner=True, urgency_stop_pts=1.0, urgency_bulk=True, **SM_POST),      # review fix: the T1 bulk exit of the first build as an explicit option
}
DECISIONS.update(_ME2_DECISIONS)

# --- caption-gap pass, management_exits #3/3 (rulebook_gaps/management_partials_trailing_exits.md 109 .. 132, models_setups_entries.md 57 / 65 / 118 / 128 / 199, session_day_week_stops_frequency.md 1 .. 30,
# stops_sizing_scaling_in.md 41 / 42, times_sessions_macros.md 8 / 16 / 25; me3.py): one variant per switch, the name prefix = the gap id ---------------------------------------------------------------
_ME3_DECISIONS = {
    "new-implied-range-behaviour": dict(implied_range=True, time_stop_min=10, **SM_POST),
    "new-rolling-bpr-ceiling": dict(ladder_trail="rolling_bpr", **SM_POST),
    "new-laggard-slow-delivery": dict(laggard_mult=2.0, time_stop_min=10, meander_bars=6, **SM_POST),
    "new-volume-divergence-exit": dict(vol_div_exit=True, vol_div_ratio=1.0, **SM_POST),
    "D16-am-trade-held-into-pm": dict(day_mode_no_am_exit=True, day_mode_auto=True, **SM_POST),
    "D16-am-trade-held-into-pm_runner": dict(am_runner_hold_to=900, **SM_POST),
    "D16-am-trade-held-into-pm_day": dict(day_mode_no_am_exit=True, trade_type="day", **SM_POST),
    "D16-big-range-day-runner-past-noon": dict(explosive_runner=True, explosive_frac=1.25, explosive_until=900, **SM_POST),
    "X11-last-hour-target-hit-done": dict(last_hour_target_done=True, **SM_POST),
    "X11-two-stage-pm-delivery": dict(pm_two_stage=True, time_stop_min=20, **SM_POST),
    "X10-cc-day-trade-exit-1400": dict(cc_day_exit=840, turtle_soup="cc_limit", **SM_POST),
    "X10-london-time-of-day-scaleouts": dict(london_tod_partials=True, london_tod_frac=0.25, london_kz=True, **SM_POST),
    "new-scalp-fixed-1to1-2h": dict(scalp_mode="fixed_1to1", scalp_max_min=120, sloppy_mode="scalp", **SM_POST),
    "new-no-close-to-reenter": dict(abort_blocks_side=True, fvg_abort=True, reentry_half=True, **SM_POST),
    "new-no-working-stop-close-exit": dict(stop_ack_sec=10, **SM_POST),
    "new-drawdown-recovery-exit": dict(recovery_exit="new", reentry_half=True, **SM_POST),
    "new-drawdown-recovery-exit_experienced": dict(recovery_exit="experienced", reentry_half=True, **SM_POST),
    "T13-reclaim-0930-open-expansion": dict(open_reclaim_runner=True, **SM_POST),
    "new-reentry-after-breakaway-fill": dict(reentry_breakaway=True, reentry_half=True, **SM_POST),
    "M12-ote-failure-turtle-soup": dict(ote_fail_ts=True, ote="limit", reentry_half=True, **SM_POST),
    "X13-reentry-mechanics": dict(reentry_mode="cc_ob", reentry_cc_entry="high", reentry_half=True, reentry_stop="ob_low", **SM_POST),
    "X13-reentry-mechanics_open": dict(reentry_mode="cc_ob", reentry_cc_entry="open", reentry_half=True, reentry_stop="ob_low", **SM_POST),
    "new-london-close-second-swipe-reentry": dict(lc_second_swipe=True, lc_tag=True, **SM_POST),
    "X13-am-fail-no-reverse-pm-reset": dict(lost_side_scope="session", am_idea_fail=True, pm_reset_t=840, reverse_after_loss=False, **SM_POST),
    "D18-reentry-count-max-2": dict(reentry_half=True, reentry_count_max=2, reentry_ob_stop="full", **SM_POST),
    "N3-021-citation-misread": dict(runner_stop_no_reentry=True, runner_frac_done=0.75, reentry_after_trail_win=True, trail=True, **SM_POST),
    "L15-chop-micro-scalps": dict(sloppy_mode="scalp", chop_scalp_pts=2.5, chop_scalp_max=2, chop_scalp_day_pts=5.0, **SM_POST),
    "X7-three-failures-flatten-open-trade": dict(session_fail_flatten=True, session_stop_after_fails=3, pd3_pm_window=True, **SM_POST),
    "X14-new-trader-stop-when-day-positive": dict(trader_mode="new", **SM_POST),
    "X14-new-trader-stop-when-day-positive_experienced": dict(trader_mode="experienced", pm_after_am_win="draw_open", **SM_POST),
    "X14-beginner-template-numbers": dict(beginner_template=True, beginner_target_pts=12.5, **SM_POST),
    "X14-conflicted-htf-one-entry": dict(conflicted_mode="one", **SM_POST),
    "X14-conflicted-htf-one-entry_skip": dict(conflicted_mode="skip", **SM_POST),
    "X14-conflicted-htf-one-entry_one_win": dict(conflicted_mode="one_win", **SM_POST),
    "new-late-week-close-flat": dict(late_week_flat=True, late_flat_t=900, recover_trail=True, reentry_half=True, **SM_POST),
    "E7-reduce-size": dict(abort_mode="half", abort_frac=0.5, fvg_abort=True, **SM_POST),
    "X8-offside-flip": dict(offside_flip=True, **SM_POST),
    "T10-1550-pool-timing": dict(lh_pool_timing=True, lh_keep_frac=0.1, lh_late_ext_pts=3.0, last_hour_own_slot=True, pm_last_hour_model=True, **SM_POST),
    "T8-lunch-trending-days": dict(am_exit_trend_hold=True, **SM_POST),
    "new-hold-pre0930-through-open": dict(pre_hold_open=True, pre_0900=True, **SM_POST),
}
DECISIONS.update(_ME3_DECISIONS)


# --- caption-gap pass, package news_calendar_times#1/1 (variant name prefix = gap id; digests/rulebook_gaps) -----------------------------------------------------------------------
_NCT_DECISIONS = {
    "BH-consolidation-near-highs-before-news": dict(pre_news_coil=True, **SM_POST),
    "N1-nfp-30min-wait_0900": dict(nfp_day_from=540, **SM_POST),
    "N1-nfp-30min-wait_0930": dict(nfp_day_from=570, **SM_POST),
    "N1-nfp-30min-wait_1000": dict(nfp_day_from=600, **SM_POST),
    "N1-nfp-both-sides-macro": dict(nfp_day_from=590, nfp_both_sides=True, nfp_macro_only=True, **SM_POST),
    "N1-nfp-both-sides-macro_sides_only": dict(nfp_day_from=590, nfp_both_sides=True, **SM_POST),
    "N5-soft-bias-pre-open": dict(pre_0900=True, pre_0900_no_news=True, **SM_POST),
    "N5-soft-bias-pre-open_bnb": dict(pre_open_bnb=True, htf_targets=("1h", "4h", "D"), **SM_POST),
    "N4-cpi-day-new-traders": dict(cpi_from=600, **SM_POST),
    "N5-two-driver-session": dict(two_driver_mode="tag", **SM_POST),
    "N5-two-driver-session_wait2": dict(two_driver_mode="wait2", **SM_POST),
    "N5-two-driver-session_skip": dict(two_driver_mode="skip", **SM_POST),
    "N5-multi-release-count": dict(multi_release="tag", **SM_POST),
    "N5-multi-release-count_skip": dict(multi_release="skip", **SM_POST),
    "N5-multi-release-count_half": dict(multi_release="half", **SM_POST),
    "N6-both-pools-news": dict(news_seq_study=True, **SM_POST),
    "N6-news-runs-trailed-stops": dict(news_trend_side=True, htf_bias="combo", **SM_POST),
    "DS2-killzone-news-manipulation-time": dict(kz_release_tag=True, htf_bias="combo", pre_0700=True, **SM_POST),
    "N3-fomc-two-stage": dict(fomc_stage_study=True, **SM_POST),
    "N3-skip-am-before-pm-event": dict(fomc_am="skip", **SM_POST),
    "N3-fomc-minutes_block": dict(fomc_minutes_mode="block", **SM_POST),
    "N3-fomc-minutes_pm_only": dict(fomc_minutes_mode="pm_only", **SM_POST),
    "N3-fomc-move-ends-1500": dict(fomc_end=900, fomc_pm_from=0, fomc_observe="defer", **SM_POST),
    "N3-fomc-week-mon-wed": dict(pre_fomc_week_light=True, **SM_POST),
    "N3-fomc-week-mon-wed_smt": dict(pre_fomc_week_light=True, pre_fomc_week_smt=True, **SM_POST),
    "N3-post-fomc-thu-fri_skip": dict(post_fomc_am="skip", **SM_POST),
    "N3-post-fomc-thu-fri_symmetry": dict(post_fomc_am="symmetry", **SM_POST),
    "N3-fomc-whipsaw-skip-london": dict(fomc_whipsaw_skip="london", london_kz=True, **SM_POST),
    "N3-fomc-whipsaw-skip-london_am": dict(fomc_whipsaw_skip="am", london_kz=True, **SM_POST),
    "DS2-fomc-only-week-prescan": dict(fomc_only_am="skip", skip_pre_fomc=False, **SM_POST),
    "N2-nfp-date-from-calendar": dict(nfp_week_block=True, nfp_thu=False, **SM_POST),
    "N2-nfp-wed-after-11": dict(nfp_week_block=True, nfp_wed_cutoff=660, **SM_POST),
    "N2-nfp-wed-after-11_1200": dict(nfp_week_block=True, nfp_wed_cutoff=720, **SM_POST),
    "N6-news-pool-mapping": dict(news_seq_study=True, **SM_POST),
    "X10-pre-nfp-noon-exit": dict(event_eve_noon=True, am_exit=0, **SM_POST),
    "B4-prefer-calendar-driven-manipulation": dict(news_sweep_min=60, **SM_POST),
    "new-am-search-timebox-60min": dict(am_search_minutes=60, **SM_POST),
    "new-am-search-timebox-60min_90": dict(am_search_minutes=90, **SM_POST),
    "new-am-search-timebox-60min_include_sb": dict(am_search_minutes=60, am_search_sb="include", sb_setup=True, **SM_POST),
    "N9-macro-failure-any-macro": dict(macro_fail_windows="all", **SM_POST),
    "N9-macro-failure-any-macro_day": dict(macro_fail_windows="all", macro_fail_scope="day", **SM_POST),
    "T7-macro-start-only-all": dict(macro_gate=True, macro_by="start", **SM_POST),
    "T7-macro-start-only-all_ext": dict(macro_gate=True, macro_by="start", macro_gate_set=("0950", "1050", "1150", "1330", "1450", "1515"), **SM_POST),
    "T7-no-macro-trending": dict(macro_gate=True, macro_by="start", macro_trend_off=True, **SM_POST),
    "T8-lunch-raid-target": dict(lunch_raid="recent", lunch_raid_wait=True, lunch_trail_guard=True, **SM_POST),
    "T8-lunch-raid-target_am_low": dict(lunch_raid="am_low", lunch_raid_wait=True, **SM_POST),
    "T8-lunch-raid-target_post_news": dict(lunch_raid="post_news", lunch_raid_wait=True, **SM_POST),
    "T8-lunch-raid-target_first_of": dict(lunch_raid="first_of", lunch_raid_wait=True, lunch_trail_guard=True, **SM_POST),
    "T8-lunch-entries-switch": dict(lunch_macro_entry=True, lunch_first_rung_only=True, **SM_POST),
    "T8-lunch-length-am-speed": dict(lunch_by_speed=True, **SM_POST),
    "T8-lunch-length-am-speed_fast750": dict(lunch_by_speed=True, lunch_fast_pm=750, **SM_POST),
    "T8-lunch-length-am-speed_fast780_slow870": dict(lunch_by_speed=True, lunch_fast_pm=780, lunch_slow_pm=870, **SM_POST),
    "T8-lunch-length-am-speed_k": dict(lunch_by_speed=True, am_fast_k=0.8, am_slow_k=0.4, **SM_POST),
    "T8-lunch-length-am-speed_k_loose": dict(lunch_by_speed=True, am_fast_k=0.5, am_slow_k=0.2, **SM_POST),
    "T8-lunch-raid-target_by810": dict(lunch_raid="first_of", lunch_raid_wait=True, lunch_raid_by=810, **SM_POST),
    "T8-lunch-raid-target_by840": dict(lunch_raid="first_of", lunch_raid_wait=True, lunch_raid_by=840, **SM_POST),
    "N3-fomc-move-ends-1500_min5": dict(fomc_end=900, fomc_end_min_pts=5.0, **SM_POST),
    "N3-fomc-move-ends-1500_min10": dict(fomc_end=900, fomc_end_min_pts=10.0, **SM_POST),
    "N3-pre-fomc-week-light_mult25": dict(pre_fomc_week_light=True, pre_fomc_week_mult=0.25, **SM_POST),
    "N3-fomc-whipsaw-skip-london_frac": dict(fomc_whipsaw_skip="am", fomc_whip_frac=0.5, london_kz=True, **SM_POST),
    "T9-pm-start-time_800": dict(pm_array_from=800, **SM_POST),
    "T9-pm-start-time_810": dict(pm_array_from=810, **SM_POST),
    "T9-pm-start-time_840": dict(pm_array_from=840, pm_1400_disp=True, **SM_POST),
    "T5-am-session-to-noon": dict(am_session="0830_1200", **SM_POST),
    "T5-am-session-to-noon_trend_end": dict(am_session="0830_1200", am_trend_end=660, **SM_POST),
    "N5-pre0930-entries": dict(post_news_fade=True, pre_draw_done_am=True, pre_0900=True, htf_targets=("1h", "4h", "D"), **SM_POST),
    "new-premarket-difficult-days": dict(pre_0700_hard_days=True, hard_day_one_trade=True, **SM_POST),
    "T4-no-early-entry-conditions": dict(pre_entry_guard=True, pre_0700=True, pre_0900=True, **SM_POST),
    "M9-fomc-1430": dict(fomc_judas=True, fomc_judas_end=870, fomc_pm_from=885, **SM_POST),
    "new-10min-wait-choppy": dict(chop_wait_bars=2, sloppy_tests=("chop",), sloppy_mode="off", **SM_POST),
}
DECISIONS.update(_NCT_DECISIONS)


def news_sequence_rows(df, hist_days, p=None, symbol="ES"):
    """N6-both-pools-news / N6-news-pool-mapping (study flags --news-pools / news_seq_study): one row per release day of `df` (a multi-day frame): the pools marked at the bar before each
    08:30 / 10:00 / 14:00 release (nct2.news_sequence) and which was taken first. No trades - the sequence of the release minute and the minute of each pool. Returns a DataFrame."""
    from . import nct2, strategy as S
    p = p or Params(news_seq_study=True)
    rows = []
    for d, g in df.groupby(df.index.date):
        hist = [x for x in hist_days if x.index[0].date() < d]
        ctx = S.DayCtx(g, d, hist, 5)
        ctx.hist = hist
        ctx.sides_map = {1: S.Side(1, ctx.o, ctx.h, ctx.l, ctx.c, p.pivot_n, 0.0), -1: S.Side(-1, ctx.o, ctx.h, ctx.l, ctx.c, p.pivot_n, 0.0)}
        for R in nct2.NC.releases(d, p):
            q = nct2.news_sequence(ctx, p, R, len(ctx.t) - 1)
            if q is not None:
                rows.append(dict(symbol=symbol, date=d, release=R, **{k: v for k, v in q.items() if k not in ("fvg",)}, fvg=q["fvg"]))
    return pd.DataFrame(rows)


def news_pool_rows(df, hist_days, p=None, symbol="ES"):
    """N6-news-pool-mapping (study flag --news-pools): for FOMC / jobs / Fed-chair days one row per release: the untaken 5m / 15m pools within 1 x ADR5 marked one minute before it
    (nct2.pool_study) and which side's nearest pool was taken first (+1 buy side / -1 sell side / 0), whether the other followed. No trades."""
    from . import calendar as CAL, nct2, strategy as S
    from mentorship.calendar import events
    p = p or Params(news_seq_study=True)
    rows = []
    for d, g in df.groupby(df.index.date):
        if not (events(d) & {"fomc", "jobs"} or d in CAL.FED_CHAIR or d in CAL.FED_CHAIR_EXTRA):
            continue
        hist = [x for x in hist_days if x.index[0].date() < d]
        ctx = S.DayCtx(g, d, hist, 5)
        ctx.hist = hist
        for R in nct2.NC.releases(d, p):
            q = nct2.pool_study(ctx, p, R, len(ctx.t) - 1)
            if q is not None:
                rows.append(dict(symbol=symbol, date=d, release=R, **q))
    return pd.DataFrame(rows)


def stage_label_rows(df, hist_days, p=None, symbol="ES"):
    """N3-fomc-two-stage (fomc_stage_study): one row per FOMC (14:00) and jobs (08:30) day with the stage-2 label A / B / none at release + 60 minutes."""
    from . import nct2, strategy as S
    from mentorship.calendar import events
    p = p or Params(fomc_stage_study=True)
    rows = []
    for d, g in df.groupby(df.index.date):
        hist = [x for x in hist_days if x.index[0].date() < d]
        ctx = S.DayCtx(g, d, hist, 5)
        ctx.hist = hist
        ctx.sides_map = {1: S.Side(1, ctx.o, ctx.h, ctx.l, ctx.c, p.pivot_n, 0.0), -1: S.Side(-1, ctx.o, ctx.h, ctx.l, ctx.c, p.pivot_n, 0.0)}
        for R, on in ((840, "fomc" in events(d)), (510, "jobs" in events(d))):
            if on:
                q = nct2.stage_label(ctx, p, R, len(ctx.t) - 1)
                if q is not None:
                    rows.append(dict(symbol=symbol, date=d, release=R, **q))
    return pd.DataFrame(rows)


def main_news_sequence(out="runs/mentorship", symbol="ES", tf=5, start="2023-01-01", end="2026-12-31"):
    """Writes news_sequence.csv (news_seq_study / --news-pools): the pre-release pools of every release day and the order they were taken in."""
    df = B.load(symbol, tf, source="databento")
    df = df[(df.index >= pd.Timestamp(start, tz=B.NY)) & (df.index < pd.Timestamp(end, tz=B.NY))]
    days = [g for _, g in df.groupby(df.index.date)]
    rows = news_sequence_rows(df, days, Params(news_seq_study=True), symbol)
    Path(out).mkdir(parents=True, exist_ok=True)
    rows.to_csv(f"{out}/news_sequence.csv", index=False)
    news_pool_rows(df, days, Params(news_seq_study=True), symbol).to_csv(f"{out}/news_pools.csv", index=False)
    stage_label_rows(df, days, Params(fomc_stage_study=True), symbol).to_csv(f"{out}/fomc_stage.csv", index=False)
    return rows



def exit_buffer_grid(base: Params | None = None) -> list:
    """X2-exit-buffer-range (070 ~1:05:10): the exit-buffer grid - exit_before_pts in (0.25, 0.5, 1.0, 1.5) crossed with exit_mode in ("split", "before") (so the buffer also hits the pools: 070's target was a pool). Eight Params; every other field of `base` unchanged."""
    base = base or Params()
    return [replace(base, exit_before_pts=b, exit_mode=m) for m in ("split", "before") for b in (0.25, 0.5, 1.0, 1.5)]


def risk_grid(base: Params | None = None) -> list:
    """E8-2pct-new-trader (cc02_001 ~00:03:41, ~00:16:41; 022 ~1:38:24): the risk-per-trade grid - risk_pct in (1.0, 1.2, 1.5, 2.0) % with max_total_risk_pct = risk_pct + 0.1 %; every other field of `base` unchanged."""
    base = base or Params()
    return [replace(base, risk_pct=r, max_total_risk_pct=round(r + 0.001, 6)) for r in (0.010, 0.012, 0.015, 0.020)]


def cc_starter(base: Params | None = None) -> Params:
    """E8-2pct-new-trader (cc02_001 ~00:16:41): the CC starter model - 1.5 % risk, a single exit at 1R (t1_fixed_r with t1_fixed_all), aiming at 6 % a month."""
    return replace(base or Params(), risk_pct=0.015, max_total_risk_pct=0.016, t1_fixed_r=1.0, t1_fixed_all=True)


def deploy_gate(trades) -> dict:
    """E8-new-trader-graduation (048 ~02:26:37): the paper / demo deployment gate as a report (months at 1 micro, share of non-negative weeks; PASS at >= 6 months and >= 70 %)."""
    from . import es3
    return es3.deploy_gate(trades)
SB_VARIANTS = tuple(_SB_DECISIONS)       # silver_bullet package (sb_model.py): their look-ahead tests are in test_silver_bullet.py

DEC_BASE = dict(AM_SPY, pm=Params().pm, skip_news=False)

# scorecard cards (Mase 2026-11-08): every non-default card position and every one-source rule's
# old engine behaviour as a switch over the card defaults (cards.py)
from . import cards as _cards
DECISIONS.update(_cards.variants())
DECISIONS["SC-VENOM-off"] = dict(venom_model=False)             # the Venom model's own contribution (built with the VENOM-STOP card)


import os
SRC = os.environ.get("MENTORSHIP_SRC", "histdata")      # "histdata" (SPX/NDX CFDs) or "databento"
SYMS = {"histdata": ("SPX", "NDX"), "merged": ("SPX", "NDX"), "databento": ("ES", "NQ", "YM")}[SRC]


_BX_TABLES: dict = {}
_CODE_HASH: list = []


def _table_code_hash() -> str:
    """A hash of the engine's source files (the on-disk raw table is rebuilt after any code change)."""
    if not _CODE_HASH:
        import hashlib
        h = hashlib.md5()
        for f in sorted(Path(__file__).parent.glob("*.py")):
            h.update(f.read_bytes())
        _CODE_HASH.append(h.hexdigest()[:8])
    return _CODE_HASH[0]


def _hashable(v):
    """A dict / list / set switch value as nested sorted tuples, so it can sit in a cache key (tf_lookback is a dict)."""
    if isinstance(v, dict):
        return tuple(sorted((str(k), _hashable(x)) for k, x in v.items()))
    if isinstance(v, (list, tuple, set, frozenset)):
        return tuple(_hashable(x) for x in (sorted(v, key=str) if isinstance(v, (set, frozenset)) else v))
    return v


def _bias_cache(tf: int, cut: int = 570, vi: bool = False, flip: tuple = ("ob_mt", "wk_dc"),
                kw: dict | None = None) -> pd.DataFrame:
    """The htf table (cut at `cut` minutes; 570 = the ordinary bias table), cached per source,
    VI wiring and flip triggers (review: the VI_arrays variant used to get the non-VI table), and
    the levels_detectors table switches `kw` (backtest.htf_kw: A5 c2 check, A9 VI size / death)."""
    from . import htf
    kw = kw or {}
    import hashlib
    tag = ("" if cut == 570 else f"_cut{cut}") + ("_vi" if vi else "") + \
        ("" if tuple(flip) == ("ob_mt", "wk_dc") else "_" + "-".join(flip)) + \
        "".join(f"_{k}{v}" if k != "bx" and not isinstance(v, (dict, list, set)) else f"_{k}" + hashlib.md5(str(_hashable(v)).encode()).hexdigest()[:8]
                for k, v in sorted(kw.items()))           # (2026-12-01 fix: a dict / list value, e.g. tf_lookback, is hashed into the file name like bx)
    if "bx" in kw:        # bias_htf columns hold lists / strings a CSV would flatten: built once per process instead
        key = (tf, cut, vi, tuple(flip), tuple(sorted(((k_, _hashable(v_)) for k_, v_ in kw.items() if "raw" not in kw or k_ not in ("raw", "adj")), key=lambda kv: kv[0])))   # (2026-12-01 fix: dict values such as tf_lookback made this key unhashable)
        if key not in _BX_TABLES:
            kw_ = dict(kw)
            if ('"hs":"raw"' in str(kw.get("bx", "")) or '"ms":"raw"' in str(kw.get("bx", ""))) and SRC == "databento" and "raw" not in kw_:     # caption-gap OT-htf-array-data-series (bias_htf#7/7)
                m_ = B.load_meta(SYMS[0], tf, SRC)
                r_ = B.load_raw(SYMS[0], tf)
                if m_ is not None and r_ is not None and "adj" in m_:
                    kw_["raw"], kw_["adj"] = r_, m_["adj"]
            df_ = B.load(SYMS[0], tf, source=SRC)
            if "raw" in kw_ and (not len(kw_["raw"]) or kw_["raw"].index[-1].date() < df_.index[-1].date()):
                import warnings
                warnings.warn(f"htf_series raw: {SYMS[0]}_1min_dbraw ends before the engine frame: the adjusted table is used", stacklevel=2)
                del kw_["raw"], kw_["adj"]                    # (review: the same stale-file fallback as backtest.raw_series)
            pk = None
            if "raw" in kw_:            # (cards: CONTRACT B makes the raw table the default) kept on disk as a pickle, keyed by the raw file's last bar, the adj and the table code
                rk = f"{kw_['raw'].index[-1]:%Y%m%d%H%M}_{hashlib.md5(pd.util.hash_pandas_object(kw_['adj']).values.tobytes()).hexdigest()[:8]}_{_table_code_hash()}"
                pk = Path(f"runs/mentorship/htf_table_{SRC}_{tf}m{tag}_raw{rk}.pkl")
            if pk is not None and pk.exists():
                _BX_TABLES[key] = pd.read_pickle(pk)
            else:
                _BX_TABLES[key] = htf.table(df_, cut_min=cut, vi=vi, flip_triggers=tuple(flip), **kw_)
                if pk is not None:
                    import os
                    pk.parent.mkdir(parents=True, exist_ok=True)
                    tmp = pk.with_suffix(f".{os.getpid()}.tmp")
                    try:
                        _BX_TABLES[key].to_pickle(tmp)
                        os.replace(tmp, pk)                   # (workers may build the same lock-cut table at once)
                    except OSError:
                        pass                                  # (Windows: another worker has it open; it holds the same table)
        t = _BX_TABLES[key].copy()
        t.index = pd.to_datetime(t.index).date
        return t
    f = Path(f"runs/mentorship/htf_table_{SRC}_{tf}m{tag}.csv")
    if not f.exists() or "flip" not in pd.read_csv(f, nrows=1).columns:     # B8 flip column
        htf.table(B.load(SYMS[0], tf, source=SRC), cut_min=cut, vi=vi, flip_triggers=tuple(flip), **kw).to_csv(f)
    t = pd.read_csv(f, index_col=0)
    t.index = pd.to_datetime(t.index).date
    return t


def _lock_cache(tf: int, p: Params) -> dict:
    """#9: the per-lock-time tables of backtest.lock_tables (same cuts: B.lock_cuts), from the cache."""
    if p.draw_lock == "off":
        return {}
    return {m: _bias_cache(tf, m, p.vi_arrays, p.flip_triggers, B.table_kw(p)) for m in sorted(B.lock_cuts(p))}


def _dec_job(job):
    tf, year, name = job
    df, pa = B.load(SYMS[0], tf, source=SRC), B.load(SYMS[1], tf, source=SRC)
    a, b = pd.Timestamp(f"{year}-01-01", tz=B.NY), pd.Timestamp(f"{year + 1}-01-01", tz=B.NY)
    lo = a - pd.Timedelta(days=45)
    p = replace(Params(), **{**DEC_BASE, **DECISIONS[name]})
    p2 = None
    if len(SYMS) > 2:
        p2 = B.load(SYMS[2], tf, source=SRC)
        p2 = p2[(p2.index >= lo) & (p2.index < b)]
    ref = None
    if p.bias_open_src == "es_map":                 # D22: the futures midnight open mapped to the traded frame
        ref = B.load("ES", tf, source="databento")
        ref = ref[(ref.index >= lo) & (ref.index < b)]
    t = B.run(df[(df.index >= lo) & (df.index < b)], tf, SYMS[0], p, pa[(pa.index >= lo) & (pa.index < b)],
              partner2=p2, ref_df=ref,
              bias_table=_bias_cache(tf, 570, p.vi_arrays, p.flip_triggers, B.table_kw(p)), meta=B.load_meta(SYMS[0], tf, SRC),
              lock_cuts=_lock_cache(tf, p))
    if t.attrs.get("day_summary") and name in ("current", "defaults"):          # caption-gap day_week_context#2/3 (LLT 63 / 157 / 160): print the day-summary distributions once per year
        print("day_summary", tf, year, day_summary_report(t), flush=True)
    if p.smt_pick != "first" or p.one_market or p.sb_one_market or p.sb_am_done or p.dual_deal or len(p.markets) > 1 or p.combine_prefer != "none" or p.max_exposure_pct:    # SB package: M3.9 / gap 7 need the second market too (BH-M3-scan-all-indices: markets)
        # Ep03.11 (review fix): smt_pick only acts when two instruments are combined - run the
        # partner as its own book (es_pt scaled by the price ratio, as main_index) and combine
        q = replace(p, es_pt=round(p.es_pt * float(pa.close.median() / df.close.median()), 2))
        tb = B.run(pa[(pa.index >= lo) & (pa.index < b)], tf, SYMS[1], q, df[(df.index >= lo) & (df.index < b)],
                   meta=B.load_meta(SYMS[1], tf, SRC) if SRC == "databento" else None, lock_cuts={} if p.draw_lock == "off" else None)
        t = B.combine(t, tb, pick=study_pick(p.smt_pick), laggard_consol_only=p.laggard_consol_only, one_market=p.one_market,
                      sb_one_market=p.sb_one_market, sb_am_done=p.sb_am_done, dual_deal=p.dual_deal,   # SB package (+ setups_models #5/7 D15-dual-dealing)
                      exec_exclude=p.combine_exec_exclude, prefer=p.combine_prefer, max_exec=p.max_exec_markets,
                      max_exposure_pct=p.max_exposure_pct)       # E11-portfolio-exposure-cap; setups_models #7/7: OT-D15-default-instrument / OT-max-two-correlated-markets
    if len(t):
        t = t[pd.to_datetime(t.entry_time.astype(str).str[:10]) >= f"{year}-01-01"].copy()
        t["tf"], t["year"], t["variant"] = tf, year, name
    return t


def main_decisions(out="runs/mentorship", workers=6, tfs=(5, 1), variants=None, tag="dec"):
    variants = variants or list(DECISIONS)
    for tf in tfs:
        _bias_cache(tf, kw=B.table_kw(Params()))
    jobs = [(tf, y, v) for tf in tfs for v in variants for y in range(2019, 2027)]
    jobs.sort(key=lambda j: (j[0] == 1, j[2] not in ("current", "defaults")))
    cache = Path(out) / f"{tag}_jobs"
    cache.mkdir(parents=True, exist_ok=True)
    path = lambda j: cache / "{}m_{}_{}.csv".format(*j)
    todo = [j for j in jobs if not path(j).exists()]
    with ProcessPoolExecutor(workers) as ex:
        futs = {ex.submit(_dec_job, j): j for j in todo}
        for k, f in enumerate(as_completed(futs), 1):
            j = futs[f]
            f.result().to_csv(path(j), index=False)
            print(f"{k}/{len(todo)} {j}", flush=True)
    parts = [pd.read_csv(path(j)) for j in jobs if path(j).exists() and path(j).stat().st_size > 2]
    t = pd.concat([x for x in parts if len(x)], ignore_index=True)
    t.to_csv(f"{out}/{tag}_trades.csv", index=False)
    return t


# --- caption-gap pass, package day_week_context#1/3 (variant name prefix = gap id; digests/rulebook_gaps) -----------------------------------------------------------------------
# manual macro-risk flags for the macro_risk_dates variants ("YYYY-MM-DD:direction"; the owner supplies the real list - a CSV path works the same): the 2020 crash weeks and the 2022 rate-shock weeks as examples [our interpretation]
MACRO_RISK_EXAMPLE = ("2020-03-02:-1", "2020-03-09:-1", "2020-03-16:-1", "2022-09-26:-1", "2022-10-03:-1")
_DWC1_DECISIONS = {
    "N4-pre-cpi-monday-gap": dict(pre_cpi_mon="tag", **SM_POST),
    "N4-pre-cpi-monday-gap_gap": dict(pre_cpi_mon="gap", **SM_POST),
    "N4-pre-cpi-monday-gap_skip_small": dict(pre_cpi_mon="skip_small", pre_cpi_gap_adr=0.4, **SM_POST),
    "D20-landmine-week-monday": dict(monday_mode="skip", landmine_min=2, **SM_POST),
    "D20-landmine-week-monday_skip_monday": dict(skip_monday=True, landmine_min=2, **SM_POST),
    "N7-post-holiday-am-symmetry_skip": dict(post_holiday_am="skip", **SM_POST),
    "N7-post-holiday-am-symmetry_symmetry": dict(post_holiday_am="symmetry", **SM_POST),
    "N7-holiday-week": dict(nfp_week_block=True, holiday_nfp_override=True, holiday_week_mult=0.5, **SM_POST),
    "N7-august_skip": dict(august_mode="skip", **SM_POST),
    "N7-august_light": dict(august_mode="light", **SM_POST),
    "N7-august_summer_off": dict(summer_off=True, **SM_POST),
    "B23-seasonal-quality": dict(season_quality="tag", **SM_POST),
    "B23-seasonal-quality_size": dict(season_quality="size", **SM_POST),
    "B23-seasonal-quality_size_oct": dict(season_quality="size", season_autumn_start=10, season_march_mult=0.5, **SM_POST),
    "B23-daily-seasonal-review": dict(seasonal_tag=True, **SM_POST),
    "N7-election_two_weeks": dict(skip_election="two_weeks", **SM_POST),
    "N7-election_narrow": dict(skip_election="narrow", **SM_POST),
    "DS2-holiday-eve-friday-before-tue-holiday": dict(skip_holiday_eve=True, holiday_eve_cases="ab", **SM_POST),
    "N9-objective-before-lunch": dict(objective_frac_gate=0.5, **SM_POST),
    "N9-objective-before-lunch_pm_reversal": dict(objective_done_skip=True, objective_done_pm="reversal_only", pm_lunch_target=True, **SM_POST),
    "N8-intraday-seek-destroy": dict(sd_intraday="tag", **SM_POST),
    "N8-intraday-seek-destroy_rules": dict(sd_intraday="rules", **SM_POST),
    "N8-intraday-seek-destroy_rules_nohold": dict(sd_intraday="rules", sd_fvg_hold=False, **SM_POST),
    "N8-seek-destroy-week": dict(sd_week_skip="skip", sd_week_detect=True, **SM_POST),
    "N8-seek-destroy-week_array": dict(sd_week_skip="skip", sd_week_detect=True, sd_after_array=True, sd_shallow_frac=0.35, **SM_POST),
    "N8-large-org-day": dict(big_day_am_skip=True, big_day_am_resume=645, **SM_POST),
    "BH-NWOG-week-open-scenarios": dict(nwog_templates="tag", htf_bias="combo", **SM_POST),
    "BH-NWOG-week-open-scenarios_gate": dict(nwog_templates="gate", htf_bias="combo", **SM_POST),
    "BH-N10-thursday-not-top-call": dict(thu_strict=True, **SM_POST),
    "BH-B17-friday-after-one-sided-week": dict(fri_one_sided="tag", **SM_POST),
    "BH-B17-friday-after-one-sided-week_raid_first": dict(fri_one_sided="raid_first", fri_t1_pts=5.0, **SM_POST),
    "BH-B23-index-seasonal-windows": dict(season_windows="tag", **SM_POST),
    "B23-intramonth-detail": dict(season_windows="tag", season_gate=True, **SM_POST),
    "BH-B23-seasonal-failure": dict(season_windows="tag", season_move_adr=1.0, **SM_POST),
    "BH-B23-seasonal-failure_half": dict(season_windows="tag", season_move_adr=0.5, **SM_POST),
    "X3-seasonal-trend-condition": dict(season_windows="tag", season_gate=True, **SM_POST),
    "X3-seasonal-strength-grading": dict(season_windows="tag", season_min_rank=0.67, **SM_POST),
    "X3-seasonal-regime-picks-window": dict(season_windows="tag", season_gate=True, **SM_POST),
    "X3-seasonal-macro-override": dict(season_windows="tag", season_gate=True, macro_risk_dates=MACRO_RISK_EXAMPLE, **SM_POST),
    "X3-seasonal-consolidation-breakout": dict(season_windows="tag", season_gate=True, **SM_POST),
    "BH-M14-TGIF-preconditions": dict(tgif=True, tgif_strict=True, **SM_POST),
    "BH-M14-TGIF-preconditions_3w": dict(tgif=True, tgif_strict=True, tgif_weeks=3, **SM_POST),
    "BH-mixed-HTF-intraday-only": dict(macro_risk_dates=MACRO_RISK_EXAMPLE, **SM_POST),
    "B11-monthly-five-up-closes": dict(mo_overdue=True, **SM_POST),
    "NEW-monday-high-of-week-profile": dict(mon_how="tag", htf_bias="combo", **SM_POST),
    "NEW-monday-high-of-week-profile_gate": dict(mon_how="gate", htf_bias="combo", **SM_POST),
    "NEW-monday-high-of-week-profile_ce": dict(mon_how="gate", mon_how_edge="ce", htf_bias="combo", **SM_POST),
    "NEW-failed-weekly-push-range": dict(wk_push_range=True, **SM_POST),
    "M17-weekly-profiles-selection": dict(wk_profile="tag", htf_bias="combo", **SM_POST),
    "B17-intraweek-reversal-profile": dict(iw_reversal_watch=True, iw_no_measured=True, iw_k=1.5, **SM_POST),
    "B17-intraweek-reversal-profile_k2": dict(iw_reversal_watch=True, iw_k=2.0, **SM_POST),
    "B11-three-closes-day4": dict(three_day_rule=True, three_day_small=True, **SM_POST),
    "T13-day-profile-selection": dict(day_profile="tag", htf_bias="iof", **SM_POST),
    "T13-day-profile-selection_gate": dict(day_profile="tag", day_profile_gate=True, htf_bias="iof", **SM_POST),
    "N8-overnight-not-precursor": dict(n8_use_overnight=False, **SM_POST),
}
DECISIONS.update(_DWC1_DECISIONS)


# --- Caption-gap pass, package day_week_context#2/3 (digests/rulebook_gaps; dwc2.py) -------------------------------------------------------------------------------------------
_DWC2_DECISIONS = {
    "N8-consolidation-tradeable_range_trade": dict(consolidation_mode="range_trade", **SM_POST),
    "N8-consolidation-tradeable_fade_with_htf": dict(consolidation_mode="fade_with_htf", htf_bias="combo", **SM_POST),
    "N8-consolidation-tradeable_scalp": dict(consolidation_mode="scalp", **SM_POST),
    "N8-expansion-day-conditions": dict(expansion_due=True, expansion_targets=(1.5, 2.0), expansion_strict=True, htf_bias="combo", **SM_POST),
    "DS2-contraction-precedes-expansion": dict(expansion_mode="tag", **SM_POST),
    "DS2-contraction-precedes-expansion_full": dict(expansion_mode="full", **SM_POST),
    "DS2-trending-day-direction": dict(trend_recipe="side", trend_side_rule=True, htf_bias="combo", **SM_POST),
    "N10-friday-preopen-delivered": dict(fri_delivered_stop=True, eve_draw=True, **SM_POST),
    "N10-friday-pool-choice": dict(fri_pool_choice=True, **SM_POST),
    "N10-monday-weekly-extreme": dict(monday_mode="big_into_array", mon_big_frac=0.5, htf_bias="combo", **SM_POST),
    "N10-mon-wed-range-break": dict(thu_fri_break="side", mw_break_bias=True, mw_carry=True, **SM_POST),
    "T14-wednesday-weekly-extreme": dict(wed_week_extreme=True, htf_bias="combo", **SM_POST),
    "new-consolidation-thursday-reversal": dict(thu_reversal_tag=True, **SM_POST),
    "new-consolidation-thursday-reversal_trade": dict(thu_reversal_trade=True, htf_bias="combo", **SM_POST),
    "DS2-monday-ideal-day_mon_wed": dict(days_mode="mon_wed", **SM_POST),
    "DS2-monday-ideal-day_tue_wed": dict(days_mode="tue_wed", **SM_POST),
    "DS2-mon-wed-fallback-thu-fri": dict(days_mode="mon_wed", late_week_fallback=True, **SM_POST),
    "DS2-weekly-template-sequence": dict(no_long_after_thu_noon=True, htf_bias="combo", **SM_POST),
    "DS2-tue-to-thu-horizon": dict(tue_off_monday="ote", **SM_POST),
    "DS2-ny-continuation-adr-pending": dict(ny_cont_gate=True, htf_bias="combo", **SM_POST),
    "DS2-adr-filled-news-extends": dict(london_adr_skip=0.8, adr_news_exempt=True, **SM_POST),
    "new-london-low-violated": dict(london_low_guard=True, htf_bias="combo", **SM_POST),
    "N8-london-filters-gate-london": dict(london_filters=True, london_kz=True, fomc_whipsaw_skip="off", **SM_POST),
    "T13-po3-small-open-wick": dict(po3_adr_invalid=True, htf_bias="combo", **SM_POST),
    "M14-reversal-threshold_30": dict(tgif_model=True, tgif_reversal_pct=0.30, **SM_POST),
    "M14-reversal-threshold_40": dict(tgif_model=True, tgif_reversal_pct=0.40, **SM_POST),
    "M14-tgif-daily-fvg-ce-cap": dict(tgif_model=True, tgif_fvg_cap=True, **SM_POST),
    "LLT3-adr-fib-close-zone": dict(adr_close_runner=True, adr_target=True, **SM_POST),
    "X5-friday-tight-trail": dict(fri_trail_from=900, **SM_POST),
    "L16-adr-contraction-runner": dict(adr_met_runner=True, adr_runner_until=840, runner_frac=0.2, adr_contracted_tag=True, **SM_POST),
}
DECISIONS.update(_DWC2_DECISIONS)


def day_summary_report(trades) -> dict:
    """Items 63 (5-handle legs), 157 (PDH / PDL touch rate), 160 (the ADR fib close zone): the distributions of the per-day reporting fields a backtest keeps in `trades.attrs["day_summary"]`
    (dwc2.day_summary). Printed by `python -m mentorship.study` runs that call it; no trading effect."""
    from . import dwc2
    return dwc2.summary_stats(trades.attrs.get("day_summary") or [])


# --- Caption-gap pass, package day_week_context#3/3 (digests/rulebook_gaps; dwc3.py) -------------------------------------------------------------------------------------------
_DWC3_DECISIONS = {
    "T13-consolidation-pm-fizzle": dict(consol_pm_need_sweep=True, consol_day_rules="tag", **SM_POST),
    "N8-choppy-week-no-hold": dict(choppy_week_tag=True, htf_bias="combo", **SM_POST),
    "M14-tgif-invalidation-timing": dict(tgif=True, tgif_week_high_exit=True, **SM_POST),
    "M14-tgif-am-timing_am": dict(tgif=True, tgif_window="am", tgif_htf_array=True, tgif_min_adr=3.0, **SM_POST),
    "M14-tgif-am-timing_london_close": dict(tgif=True, tgif_window="london_close", **SM_POST),
    "M14-tgif-am-timing_pm": dict(tgif=True, tgif_window="pm", tgif_need_htf_array=True, **SM_POST),
    "M14-tgif-am-timing_no_array": dict(tgif=True, tgif_window="am", tgif_need_htf_array=False, tgif_min_adr=0.0, **SM_POST),
    "B17-M15-madeuce-inside-bisi": dict(sloppy_tests=("inside_bisi",), inside_bisi_redelivered=True, bisi_ce_band=0.15, ma_deuce=True, **SM_POST),
    "M17-weekly-judas-po3": dict(weekly_po3=True, htf_bias="combo", **SM_POST),
    "OT-X16-time-to-move-journal": dict(journal_timing=True, fav_pts=2.0, **SM_POST),
    "OT-filters-before-bias": dict(**SM_POST),
    "OT-pre-session-checklist-order_tag": dict(checklist="tag", **SM_POST),
    "OT-pre-session-checklist-order_gate": dict(checklist="gate", cl_days=(0, 1, 2), cl_pm_ok=True, **SM_POST),
    "OT-stocks-swing-only": dict(stock_intraday=False, **SM_POST),
    "N9-pm-narrative-from-am-chop": dict(pm_narrative=True, pm_narr_gap_pts=5.0, **SM_POST),
    "X15-monthly-cap_3": dict(max_trades_month=3, **SM_POST),
    "X15-monthly-cap_10": dict(max_trades_month=10, **SM_POST),
    "X15-monthly-cap_skip_aug": dict(skip_months=(8,), **SM_POST),
    "X15-three-per-week-htf-quality": dict(htf_quality_only=True, max_trades_week=3, **SM_POST),
    "X15-weekly-goal-stop_pct": dict(weekly_target_pct=1.5, **SM_POST),
    "X15-weekly-goal-stop_pts": dict(weekly_cap_pts=12.0, **SM_POST),
    "N10-unmet-target-carries-to-monday": dict(carry_weekly_draw=True, carry_neutral_after=True, htf_bias="combo", **SM_POST),
    "N10-thursday-reversal-after-targets-met": dict(thu_targets_met_block=True, **SM_POST),
    "N10-friday-skip-profitable-week": dict(skip_fri_if_week_up=True, **SM_POST),
    "N10-mon-wed-extreme-trending-week": dict(mw_extreme_need_array=True, trend_k=0.8, **SM_POST),
    "N10-missed-mon-wed-no-chase_nearest": dict(missed_week_mode="nearest", **SM_POST),
    "N10-missed-mon-wed-no-chase_skip": dict(missed_week_mode="skip", **SM_POST),
    "M14-tgif-timing-and-precondition_loose": dict(tgif=True, tgif_htf_array=True, tgif_precond="loose", **SM_POST),
    "M14-tgif-timing-and-precondition_seq": dict(tgif=True, tgif_seq=True, tgif_thu=True, tgif_consol_frac=0.25, tgif_no_rel=True, **SM_POST),
    "N8-consolidation-pm-full-exit-at-pool": dict(consol_pm_pool_exit=True, consol_day_rules="apply", **SM_POST),
    "N7-august-drawdown-restart": dict(aug_dd_stop_pct=2.5, **SM_POST),
    "E9-may-october": dict(low_mag_months=(5, 6, 7, 8, 9, 10), low_mag_mult=0.5, low_mag_week_cap=2, **SM_POST),
    "T8-lunch-three-behaviours-reversal_tag": dict(lunch_kind_tag=True, **SM_POST),
    "T8-lunch-three-behaviours-reversal_flat": dict(noon_rev_flat=True, noon_rev_pm=True, **SM_POST),
    "T9-pm-faster-measured-move": dict(pm_mm_target=True, **SM_POST),
    "T3-london-extreme-consolidation": dict(london_ext_consol=True, london_low_guard=True, htf_bias="combo", **SM_POST),
    "M14-tgif-timing": dict(tgif=True, tgif_branch=True, tgif_pm_from=810, **SM_POST),
    "N8-consolidation-pm-news": dict(consol_pm_news_skip_am=True, consol_day_rules="apply", **SM_POST),
}
DECISIONS.update(_DWC3_DECISIONS)


# --- Caption-gap pass, package bias_htf#1/7 (digests/rulebook_gaps/bias_htf_intermarket.md; bh1.py / bh1e.py): one variant per switch (name prefix = the gap id). The lock stays on (draw_lock "session") - most of
# these act on the lock; the bias reading is named where the switch needs it. -------------------------------------------------------------------------------------------------------------------
BH1_BASE = dict(ob_entry="post_mss", htf_resist_cap=False, htf_bias="combo")
BH1_FLIPS = ("ob_mt", "wk_dc", "wk_bisi", "inv3", "ob_low_touch", "wk_rb", "d_breaker")
_BH1_DECISIONS = {
    "BH-B17-daily-range-scalp-regime_close": dict(drange_scalp=True, drange_n=5, drange_break="close", drange_t1_pts=5.0, drange_day_pts=10.0, **BH1_BASE),
    "BH-B17-daily-range-scalp-regime_wick": dict(drange_scalp=True, drange_break="wick", **BH1_BASE),
    "BH-B7-last-daily-OB-guard_fresh_break": dict(b7_mode="mt_close", b7_fresh_break=True, wk_high_in_gate=True, flip_triggers=("ob_mt", "wk_dc"), **BH1_BASE),
    "BH-B7-last-daily-OB-guard_mt_close": dict(b7_mode="mt_close", wk_high_in_gate=True, flip_triggers=("ob_mt", "wk_dc"), **BH1_BASE),
    "BH-B7-last-daily-OB-guard_mt_trade": dict(b7_mode="mt_trade", wk_high_in_gate=True, flip_triggers=("ob_mt", "wk_dc"), **BH1_BASE),
    "BH-B7-last-daily-OB-guard_ob_close": dict(b7_mode="ob_close", wk_high_in_gate=True, flip_triggers=("ob_mt", "wk_dc"), **BH1_BASE),
    "BH-A8-60m-BISI-loss-draw": dict(bisi60_draw=True, **BH1_BASE),
    "BH-B17-neutral-lean": dict(neutral_lean=True, lean_n=2, lean_tol_pts=5.0, **BH1_BASE),
    "BH-weekly-BISI-CE-and-full-close_close": dict(htf_bias="flip", flip_triggers=("ob_mt", "wk_dc", "wk_bisi"), ob_entry="post_mss", htf_resist_cap=False),
    "BH-weekly-BISI-CE-and-full-close_ce_neutral": dict(htf_bias="flip", flip_triggers=("ob_mt", "wk_dc", "wk_bisi"), wk_bisi_ce_neutral=True, ob_entry="post_mss", htf_resist_cap=False),
    "BH-B8-draw-flip-via-inversion_literal": dict(htf_bias="flip", flip_triggers=("ob_mt", "wk_dc", "inv3_lit"), ob_entry="post_mss", htf_resist_cap=False),
    "BH-B8-draw-flip-via-inversion": dict(htf_bias="flip", flip_triggers=("ob_mt", "wk_dc", "inv3"), ob_entry="post_mss", htf_resist_cap=False),
    "BH-B1-imbalance-ceiling-ladder": dict(ceiling_ladder=True, vi_arrays=True, **BH1_BASE),
    "BH-A11-BPR-lean": dict(bpr_lean=True, htf_bias="flip", ob_entry="post_mss", htf_resist_cap=False),
    "BH-B14-NWOG-flip-edge_current_high": dict(nwog_bias="filter", nwog_flip_edge="high", nwog_ref="current", nwog_bias_basis="close", htf_bias="nwog", ob_entry="post_mss", htf_resist_cap=False),
    "BH-B14-NWOG-flip-edge_previous_low": dict(nwog_bias="filter", nwog_flip_edge="low", nwog_ref="previous", nwog_bias_basis="px", htf_bias="nwog", ob_entry="post_mss", htf_resist_cap=False),
    "BH-B14-NWOG-flip-edge_current_low_close": dict(nwog_bias="filter", nwog_flip_edge="low", nwog_ref="current", nwog_bias_basis="close", htf_bias="nwog", ob_entry="post_mss", htf_resist_cap=False),
    "BH-B14-protective-gap-and-low": dict(raid_gap_guard=True, **BH1_BASE),
    "BH-B8-pre-stated-invalidation-price_array": dict(inval_src="array", **BH1_BASE),
    "BH-B8-pre-stated-invalidation-price_manual": dict(inval_src="manual", **BH1_BASE),
    "BH-B9-HTF-OB-low-trade-through": dict(htf_bias="flip", flip_triggers=("ob_mt", "wk_dc", "ob_low_touch"), objective_neutral="week", ob_entry="post_mss", htf_resist_cap=False),
    "BH-B5-bellwether_15": dict(bellwether_tf=15, **BH1_BASE),
    "BH-B5-bellwether_60": dict(bellwether_tf=60, **BH1_BASE),
    "BH-B15-gap-down-ORG-no-shorts": dict(org_gap_filter=True, htf_bias="flip", ob_entry="post_mss", htf_resist_cap=False),
    "BH-B15-ORG-tell-details": dict(org_tell_seq=True, org_attempt_frac=0.25, org_tell_skip_min=3, org_tell_end=600, ob_entry="post_mss", htf_resist_cap=False),
    "BH-B15-ORG-consolidation-case": dict(org_consol_case=True, drange_scalp=True, objective_met_stop="off", **BH1_BASE),
    "BH-B19-DXY-soft-filter-for-indices_tag": dict(dxy_filter="tag", ob_entry="post_mss", htf_resist_cap=False),
    "BH-B19-DXY-soft-filter-for-indices_soft": dict(dxy_filter="soft", dxy_soft_risk=0.5, ob_entry="post_mss", htf_resist_cap=False),
    "BH-B19-DXY-soft-filter-for-indices_hard": dict(dxy_filter="hard", ob_entry="post_mss", htf_resist_cap=False),
    "BH-failed-sweeps-low-in": dict(low_in_relock=True, low_in_min_highs=3, low_in_ratio=2.0, ob_entry="post_mss", htf_resist_cap=False),
    "BH-B17-REL-REH-both-intact": dict(fifty_rel=True, ob_entry="post_mss", htf_resist_cap=False),
    "BH-B6-intraday-iof_15": dict(iof_tf=15, ob_entry="post_mss", htf_resist_cap=False),
    "BH-B6-intraday-iof_60": dict(iof_tf=60, ob_entry="post_mss", htf_resist_cap=False),
    "BH-B3-counter-bias-modes": dict(allow_counter_trend=True, **BH1_BASE),
    "BH-B2-draw-by-proximity_tb": dict(draw_order="nearest_tb", ob_entry="post_mss", htf_resist_cap=False),
    "BH-B2-draw-by-proximity_inefficiency_first": dict(draw_order="inefficiency_first", htf_bias="draw", ob_entry="post_mss", htf_resist_cap=False),
    "BH-B2-wick-CE-draw": dict(wick_ce_draw=True, htf_bias="ordered", draw_lock_pick="ordered", ob_entry="post_mss", htf_resist_cap=False),
    "BH-B2-two-HTF-FVGs-farther": dict(stack_far=True, htf_bias="ordered", draw_lock_pick="ordered", ob_entry="post_mss", htf_resist_cap=False),
    "BH-no-HTF-top-picking": dict(no_htf_top_pick=True, htf_bias="flip", objective_neutral="week", turtle_soup="external", ob_entry="post_mss", htf_resist_cap=False),
    "BH-B4-HTF-bias-minimum-criteria": dict(min_criteria=True, **BH1_BASE),
    "BH-B13-weekly-PO3": dict(wk_po3=True, weekly_open="either", **BH1_BASE),
    "BH-consolidation-takes-run-high": dict(run_extreme_lean=True, **BH1_BASE),
    "BH-PWH-run-giveback-weekly-gap": dict(pwh_giveback_draw=True, giveback_frac=0.5, **BH1_BASE),
    "BH-A5-HTF-FVG-own-timeframe": dict(htf_monthly=True, htf_bias="combo", htf_targets=("15m", "1h", "4h", "D", "W", "M"), ob_entry="post_mss", htf_resist_cap=False),
    "BH-weekly-rejection-block-range-proof": dict(htf_bias="flip", flip_triggers=("ob_mt", "wk_dc", "wk_rb"), ob_entry="post_mss", htf_resist_cap=False),
    "BH-B8-1h-BISI-CE-hold_trade": dict(bisi60_hold="trade", **BH1_BASE),
    "BH-B8-1h-BISI-CE-hold_close": dict(bisi60_hold="close", **BH1_BASE),
    "BH-B8-daily-breaker-bias": dict(htf_bias="flip", flip_triggers=("ob_mt", "wk_dc", "d_breaker"), ob_entry="post_mss", htf_resist_cap=False),
    "B8-weekly-ith-both-indices-close": dict(htf_bias="flip", wk_dc_joint=True, ob_entry="post_mss", htf_resist_cap=False),
    "B9-retrace-above-swing-low": dict(htf_bias="flip", b9_persist=True, ob_entry="post_mss", htf_resist_cap=False),
}
DECISIONS.update(_BH1_DECISIONS)


# --- Caption-gap pass, package bias_htf#2/7 (digests/rulebook_gaps/bias_htf_intermarket.md; bh2.py / bh2e.py): one variant per switch (name prefix = the gap id). The lock stays on (draw_lock "session"); the bias
# reading is named where the switch needs it (the htf_bias columns: "combo" the default reading, "flip" the stateful flip column). ----------------------------------------------------------------------
BH2_BASE = dict(ob_entry="post_mss", htf_resist_cap=False, htf_bias="combo")
BH2_FLIP = dict(ob_entry="post_mss", htf_resist_cap=False, htf_bias="flip")
_BH2_DECISIONS = {
    "B17-neutral-htf-monday-close": dict(bias_neutral="scalp_week", scalp_week_risk=0.5, **BH2_BASE),
    "B22-quarterly-shift": dict(qshift_bias=True, q_obj_lean=True, q_obj_days=84, **BH2_BASE),
    "B22-timing-tool": dict(q_days_tag=True, q_window_gate=True, q_window_lo=40, q_window_hi=60, q_window_size=1.5, dsmt_bias=True, dsmt_days=18, **BH2_BASE),
    "B6-weekly-iof": dict(iof_weekly_weight=True, iof_w_risk=0.5, iof_w_weeks=10, **BH2_BASE),
    "NEW-daily-sibi-bias-gate": dict(sibi_gate=True, **BH2_BASE),
    "A23-intraday-close-line-in-sand_60m": dict(wick_ce_60m=True, **BH2_BASE),
    "A23-intraday-close-line-in-sand_15m": dict(wick_ce_60m=True, sibi15_ce_cancel=True, **BH2_BASE),
    "B3-reversal-after-target": dict(allow_reversal_after_target=True, no_trade_after_win=True, **BH2_BASE),
    "B17-unreached-draw-soft-bias": dict(soft_carry=True, soft_carry_risk=0.5, **BH2_FLIP),
    "B17-inside-daily-range-no-trade": dict(inside_bisi_release=True, release_pts=1.0, sloppy_tests=("inside_bisi",), **BH2_BASE),
    "NEW-speed-into-weekly-draw": dict(fast_draw_extend=True, fast_draw_mult=1.5, objective_neutral="week", **BH2_BASE),
    "NEW-rates-dxy-fx-direction": dict(dxy_needs_rates=True, dxy_filter="soft", **BH2_BASE),
    "B8-three-pd-array-abort_neutral": dict(pd3_result="neutral", pd3_disp_adr=1.5, flip_triggers=("ob_mt", "wk_dc", "flip_pd3"), **BH2_FLIP),
    "B8-three-pd-array-abort_caution": dict(pd3_result="neutral", pd3_first_caution=True, flip_triggers=("ob_mt", "wk_dc", "flip_pd3"), **BH2_FLIP),
    "B8-weekly-wick-quadrant-gate": dict(wk_q75_confirm=True, **BH2_FLIP),
    "N8-consolidation-breakout-direction_first_expansion": dict(consol_dir="first_expansion", consol_chase_frac=0.25, **BH2_BASE),
    "N8-consolidation-breakout-direction_prior_strongest": dict(consol_dir="prior_strongest", **BH2_BASE),
    "B17-after-draw-retrace-or-reverse": dict(htf_after_draw="reverse", objective_neutral="both", **BH2_BASE),
    "A21-two-level-discount": dict(pd_two_level=True, **BH2_BASE),
    "B3-range-trading-without-bias": dict(range_no_bias=True, range_no_bias_pct=0.62, ob_entry="post_mss", htf_resist_cap=False),
    "B3-eq-recent-structure-break": dict(eq_tiebreak=True, eq_tie_frac=0.10, **BH2_BASE),
    # tier_stl_mode / tug_required default choice (review Q260, 2026-11-01): the same switches on the default bias reading (BH2_BASE's htf_bias="combo" leaves ~12 trades in 2019-22, too few to bind the gate)
    "TT-gate_last2": dict(tier_regime_gate=True),
    "TT-gate_two_of_four": dict(tier_regime_gate=True, tier_stl_mode="two_of_four"),
    "TT-tug_spec_last2": dict(tier_regime_gate=True, tug_required=True),
    "TT-tug_post_raid_last2": dict(tier_regime_gate=True, tug_required=True, tug_mode="post_raid"),
    "TT-tug_spec_two_of_four": dict(tier_regime_gate=True, tug_required=True, tier_stl_mode="two_of_four"),
    "TT-tug_post_raid_two_of_four": dict(tier_regime_gate=True, tug_required=True, tier_stl_mode="two_of_four", tug_mode="post_raid"),
    # coverage gap 3b / 3c / 3d (coverage_build_2026-10-31.md): study variants - one per switch, old values via COVERAGE_OLD
    "CG3b-ndog_min0": dict(ndog_min_pts=0.0),
    "CG3b-ndog_16h": dict(ndog_life="16h"),
    "CG3b-ndog_5d": dict(ndog_life="5d"),
    "CG3b-ndog_ce_filter": dict(ndog_ce_filter=True),
    "CG3c-sick_sister_old": dict(sick_sister=True, sick_count_at=570, sick_refs="built", sick_consol_only=False),
    "CG3c-sick_sister_new": dict(sick_sister=True),
    "CG3c-sick_sister_new_nwog_regime": dict(sick_sister=True, nwog_regime="tag"),            # the table column nwog_regime exists only with this on: the converging-NWOG half of the gate
    "CG3c-sick_sister_new_anyday": dict(sick_sister=True, sick_consol_only=False),
    "CG3d-smt_partial_a": dict(smt_partial="a"),
    "CG3d-smt_partial_b": dict(smt_partial="b"),
    "CG3d-smt_partial_both": dict(smt_partial="both"),
    "CG3d-smt_partial_a_half": dict(smt_partial="a", smt_partial_a_frac=0.5),
    # coverage gap 2 / 3a (coverage_build_2026-10-31.md; dxy_intraday_spec_2026-10-31.md items 12-16): study variants - judge on 2019-2022, check 2023-2026 (the DX 1h series covers 2026)
    "CG2-sym_gate_tag": dict(sym_gate="tag"),
    "CG2-sym_gate_hold": dict(sym_gate="hold"),
    "CG2-sym_gate_scalp": dict(sym_gate="scalp"),
    "CG2-sym_gate_skip": dict(sym_gate="skip"),
    "CG2-sym_gate_scalp_5m": dict(sym_gate="scalp", sym_tf=5),
    "CG2-sym_gate_scalp_indices_only": dict(sym_gate="scalp", sym_dxy="off"),
    "CG2-sym_crack_block_reversal": dict(sym_crack_block_reversal=True),
    "CG3a-dxy_ts_raid_tag": dict(dxy_ts_raid="tag"),
    "CG3a-dxy_ts_raid_filter": dict(dxy_ts_raid="filter"),
    "CG3a-dxy_daily_mt_tag": dict(dxy_daily_mt="tag"),
    "CG3a-dxy_daily_mt_scalp": dict(dxy_daily_mt="scalp"),
    "CG3a-dxy_daily_mt_skip": dict(dxy_daily_mt="skip"),
    "CG3a-dxy_week_done": dict(week_done_on_draw="skip", week_done_levels=("dxy_pwh", "dxy_pwl", "dxy_obj")),
    "CG3a-dxy_end_day_block": dict(dxy_end_day="block"),
    "CG3a-dxy_end_day_block_day": dict(dxy_end_day="block_day"),
    # DXY intraday rules (dxy_intraday_spec_2026-10-31.md items 1-11): need the 1-minute spot file (2019-2025); judge on 2019-2022, check 2023-2025
    "DXY1-states_tag": dict(dxy_states="tag"),
    "DXY1-states_filter": dict(dxy_states="filter"),
    "DXY1-states_soft": dict(dxy_states="soft"),
    "DXY2-pool_run_cap": dict(dxy_pool_run="cap"),
    "DXY3-smt_qualify": dict(dxy_smt="qualify"),
    "DXY3-smt_need": dict(dxy_smt="need"),
    "DXY4-session_gate_filter": dict(dxy_session_gate="filter"),
    "DXY5-eq_gate_block": dict(dxy_eq_gate="block"),
    "DXY5-eq_gate_block_0930": dict(dxy_eq_gate="block", dxy_range_from="0930"),
    "DXY6-range_trigger_gate": dict(dxy_range_trigger="gate"),
    "DXY6-range_trigger_break_only": dict(dxy_range_trigger="break_only"),
    "DXY7-intrade_bank": dict(dxy_intrade="bank"),
    "DXY8-unicorn_qualify": dict(dxy_unicorn="qualify"),
    "DXY8-unicorn_need": dict(dxy_unicorn="need"),
    "DXY9-target_partial": dict(dxy_target_partial="partial"),
    "DXY10-nonconf_after_partial": dict(dxy_nonconf_exit="after_partial"),
    "DXY10-nonconf_any": dict(dxy_nonconf_exit="any"),
    "DXY10-staged_D3": dict(dxy_intrade="bank", dxy_nonconf_exit="after_partial"),
    "DXY11-sym_swing_dxy": dict(sym_swing_ts=True, sym_swing_dxy=True),
    "BH2-base": dict(**BH2_BASE),                       # the common base of the bias_htf#2/7 variants, no rule on (comparison baseline)
    "B6-hrlr-lrlr-structure-regime": dict(tier_regime_gate=True, **BH2_BASE),
    "B6-hrlr-lrlr-structure-regime_two_of_four": dict(tier_regime_gate=True, tier_stl_mode="two_of_four", **BH2_BASE),
    "B6-consolidation-raid-profile": dict(raid_profile_bias=True, raid_profile_n=2, **BH2_BASE),
    "B5-monthly-first-hierarchy_M": dict(htf_bias_tf="M", htf_rank_tf=True, **BH2_BASE),
    "B5-monthly-first-hierarchy_W": dict(htf_bias_tf="W", **BH2_BASE),
    "B5-monthly-first-hierarchy_pools": dict(htf_bias_tf="M", htf_bias_pools=True, **BH2_BASE),
    "B17-hold-bias-most-recent-htf-setup": dict(flip_terminus=True, flip_max_days=126, bias_neutral="both", **BH2_FLIP),
    "B18-htf-daily-smt": dict(dsmt_bias=True, dsmt_days=18, **BH2_BASE),
    "B19-bond-stock-dxy-sign": dict(im_regime_tag=True, **BH2_BASE),
    "E4-daily-one-way-delivery-rebalance": dict(oneway_n=4, **BH2_BASE),
    "X3-iof-60day-framing-raids": dict(raid_side_gate=True, raid_ratio=2.0, **BH2_BASE),
    "X3-b22-shift-trigger-quarter-bias": dict(qshift_bias=True, **BH2_BASE),
    "X3-b21-draw-side-and-flip": dict(ipda_draw_side=True, ipda_next=True, **BH2_BASE),
    "X3-b22-shift-form-strong-trend": dict(qshift_bias=True, qshift_strong_consol=True, qshift_strong_pct=0.10, **BH2_BASE),
    "X3-shift-due-six-months": dict(shift_due_tag=True, **BH2_BASE),
    "X3-b6-tug-of-war-new-ground": dict(tier_regime_gate=True, tug_required=True, **BH2_BASE),
    "X3-b6-tug-of-war-new-ground_post_raid": dict(tier_regime_gate=True, tug_required=True, tug_mode="post_raid", **BH2_BASE),
    "X3-b6-tug-of-war-new-ground_two_of_four": dict(tier_regime_gate=True, tug_required=True, tier_stl_mode="two_of_four", **BH2_BASE),
    "X3-b6-tug-of-war-new-ground_two_of_four_post_raid": dict(tier_regime_gate=True, tug_required=True, tier_stl_mode="two_of_four", tug_mode="post_raid", **BH2_BASE),
    "X3-one-sided-delivery-first-clue": dict(first_clue_neutral=True, **BH2_FLIP),
    "X3-60day-low-deep-discount-bounce": dict(ipda_extreme_pause=True, **BH2_BASE),
    "B19-four-asset-risk-map": dict(decoupled_scalp=True, **BH2_BASE),
    "B20-oi-own-market-only": dict(oi_tag="tag", **BH2_BASE),
}
DECISIONS.update(_BH2_DECISIONS)


# --- Caption-gap pass, package bias_htf#3/7 (digests/rulebook_gaps/bias_htf_intermarket.md items 147 .. 227, day_selection_news_calendar.md item 45; cot.py / bh3.py / bh3e.py): one variant per switch (name prefix = the gap id).
# The lock stays on (draw_lock "session"); the bias reading is named where the switch needs it. -------------------------------------------------------------------------------------------------------------
BH3_BASE = dict(ob_entry="post_mss", htf_resist_cap=False, htf_bias="combo")
BH3_FLIP = dict(ob_entry="post_mss", htf_resist_cap=False, htf_bias="flip")


def _v3(base, **kw):
    return {**base, **kw}


_BH3_DECISIONS = {
    "B20-cot-zero-line-vs-hedging": dict(cot_two_states=True, cot_gate="hedge_iof", **BH3_BASE),
    "B20-cot-data-spec": dict(cot_tag="tag", cot_two_states=True, **BH3_BASE),
    "X3-notes-dollar-regime": dict(tandem_scalp=True, notes_dxy_tag=True, **BH3_BASE),
    "X3-seasonal-quarterly-qualifier": dict(season_windows="tag", season_qualified=True, dsmt_bias=True, **BH3_BASE),
    "X3-full-confluence-stack": dict(stack_tag=True, stack_min=3, season_windows="tag", **BH3_FLIP),
    "X3-swing-two-group-trending-gate": dict(swing_gate_runners=True, trend_slope_min=0.5, **BH3_BASE),
    "X3-bonds-lead-stocks": dict(bond_lt_tag=True, **BH3_BASE),
    "B20-williams-r_daily": dict(wpr_daily_tag=True, **BH3_BASE),
    "B20-williams-r_weekly_20": dict(wpr_tag="tag", wpr_len=20, **BH3_BASE),
    "X3-swing-checklist-pipeline": dict(hallmarks_tag=True, **BH3_BASE),
    "X3-htf-market-profile": dict(profile_gate=True, **BH3_BASE),
    "X3-b10-tf-test": _v3(BH3_BASE, htf_bias="mwd", mwd_tf_test=True),
    "X3-b10-cancel-condition": _v3(BH3_BASE, htf_bias="mwd", mwd_cancel_case=True),
    "X3-b10-case-c-to-b-upgrade": _v3(BH3_BASE, htf_bias="mwd", mwd_upgrade=True, mwd_levels_entries=True),
    "B17-no-active-array": dict(retire_arrays=True, no_draw=True, skip_no_draw=True, **BH3_BASE),
    "B9-ltf-arrays-break-in-succession": dict(pause_on_hold=True, **BH3_FLIP),
    "B5-monthly-weekly-range-bookkeeping": dict(mw_bookkeeping=True, **BH3_BASE),
    "B8-tuesday-failure-swing-flip": dict(flip_triggers=("ob_mt", "wk_dc", "tue_fail"), **BH3_FLIP),
    "A21-trend-vs-consolidation-first": _v3(BH3_BASE, htf_bias="pd", day_pd="20d", pd_day_range=60, pd_body_multiday=True, pd60_only_consol=True, consol_ratio=0.25),
    "B13-weekly-bias-from-daily-arrays": _v3(BH3_BASE, htf_bias="week_pre"),
    "B5-htf-arrays-respected-and-in-play": dict(in_play_gate=True, in_play_days=3, **BH3_BASE),
    "B6-iof-checklist-extended": _v3(BH3_BASE, htf_bias="iof", iof_mode="score"),
    "B5-daily-and-4h-bias_both": dict(bias_dh="both", **BH3_BASE),
    "B5-daily-and-4h-bias_either": dict(bias_dh="either", **BH3_BASE),
    "B5-daily-and-4h-bias_tag": dict(bias_dh="tag", **BH3_BASE),
    "N9-ny-continues-london": dict(ny_continue_london=True, **BH3_BASE),
    "A21-discount-not-buy-signal": _v3(BH3_BASE, htf_bias="pd", pd_needs_iof=True),
    "B3-countertrend-from-range-extreme": dict(counter_range_extreme=True, **BH3_BASE),
    "B6-bullish-iof-at-premium-wait": dict(iof_premium_wait=True, **BH3_BASE),
    "B23-fall-seasonal-low-setup": dict(fall_low_bias=True, season_windows="tag", **BH3_BASE),
    "B23-market-poised-first": dict(season_poised=True, season_windows="tag", season_gate=True, **BH3_BASE),
    "MB-monthly-bias-routine": dict(mo_bias_gate=True, q_dir_tag=True, season_windows="tag", dsmt_bias=True, **BH3_BASE),
    "B22-quarterly-shift-direction": dict(q_dir_tag=True, q_obj_lean=True, **BH3_BASE),
    "WB-weekly-checklist-order": _v3(BH3_BASE, htf_bias="week_check", dsmt_bias=True),
    "B10-weekly-structure-control": dict(wk_struct_weight=True, mo_bias_gate=True, **BH3_BASE),
    "B6-daily-iof-htf-relative": dict(iof_sponsor_gate="skip", **BH3_FLIP),
    "B6-daily-iof-htf-relative_tag": dict(iof_sponsor_gate="tag", **BH3_FLIP),
    "B5-daily-checklist-fallback": _v3(BH3_BASE, htf_bias="wd_check", dsmt_bias=True),
    "B17-chop-revert-middle": dict(chop_lean=True, chop_target_baseline=True, sloppy_tests=("chop",), sloppy_mode="scalp", **BH3_BASE),
}
DECISIONS.update(_BH3_DECISIONS)


# --- Caption-gap pass, package bias_htf#4/7 (day_selection_news_calendar.md items 46, 51, 74, 75; definitions_pd_arrays_structure.md items 27 .. 185; bh4.py / bh4e.py): one variant per switch (name prefix = the gap id).
# The lock stays on (draw_lock "session"); the htf bias is 'combo' (the table's react / P/D reading) so a neutral-bias fallback or a gate has something to act on. ----------------------------------------------------
BH4_BASE = dict(ob_entry="post_mss", htf_resist_cap=False, htf_bias="combo", bias_neutral="both")

_BH4_DECISIONS = {
    "B17-range-day-sit-out-am": dict(range_day_mode="pm_only", pm_carry_draw=True, **BH4_BASE),
    "B17-range-day-sit-out-am_scalp": dict(range_day_mode="scalp", **BH4_BASE),
    "N8-middle-of-range": dict(ipda_mid_skip=True, **BH4_BASE),
    "DS2-buy-day-checklist": dict(htf_checklist=True, **BH4_BASE),
    "new-perspective-cadence": dict(bias_cadence="weekly", **BH4_BASE),
    "new-perspective-cadence_midweek": dict(bias_cadence="weekly_midweek", **BH4_BASE),
    "A5-ltf-fvgs-inside-daily-bisi": dict(dbisi_lower_half=True, **BH4_BASE),
    "A21-htf-fvg-upper-half-and-discount": dict(dbisi_upper_and_discount=True, **BH4_BASE),
    "A5-pd-array-lookback-priority": dict(array_age_tiers=True, **BH4_BASE),
    "A8-ce-line-bearish-read": dict(ce_line_bias=True, **BH4_BASE),
    "A8-ifvg-bias-without-retest": dict(ifvg_bias=True, **BH4_BASE),
    "A8-ifvg-bias-without-retest_edge_add": dict(ifvg_bias=True, ifvg_edge_add=True, **BH4_BASE),
    "A21-salient-dealing-ranges": dict(salient_pd=(60,), **BH4_BASE),
    "A21-salient-dealing-ranges_all": dict(salient_pd=(15, 60, 240, 1440), **BH4_BASE),
    "A5-A10-htf-lifetime": dict(htf_lifetime_wm=0, **BH4_BASE),
    "A11-trapped-trader-bpr": dict(trapped_bpr_bias=True, bpr_max_gap_bars=8, **BH4_BASE),
    "A4-event-wick-ignore": dict(event_wick_ignore=True, event_wick_mult=2.0, **BH4_BASE),
    "A15-htf-ob-as-mitigation": dict(htf_ob_mitigation=True, htf_monthly_arrays=True, **BH4_BASE),
    "A12-sponsorship-origin-ob": dict(origin_ob=True, **BH4_BASE),
    "new-monthly-dealing-range": dict(monthly_range=True, **BH4_BASE),
    "A12-bearish-activation": dict(monthly_flow_gate=True, **BH4_BASE),
    "A12-stepping-ob": dict(ob_ladder=True, ob_ladder_px="open", **{**BH4_BASE, "htf_bias": "mwd"}),
    "A12-stepping-ob_high": dict(ob_ladder=True, ob_ladder_px="high", **{**BH4_BASE, "htf_bias": "mwd"}),
    "new-buy-program": dict(program_tag=True, program_days=3, **BH4_BASE),
    "A22-matrix-range-tf": dict(matrix_tfs=("M", "W", "D"), **BH4_BASE),
    "A21-60day-body-range": dict(htf_bias="pd", day_pd="20d", pd_day_range=60, pd_body_multiday=True, ob_entry="post_mss", htf_resist_cap=False, bias_neutral="both"),
    "A21-htf-range-anchored-at-arrays": dict(htf_range_arrays=True, **BH4_BASE),
    "A21-swing-no-new-longs-80-90": dict(swing_extreme_block=True, **BH4_BASE),
    "A21-swing-discount-exception": dict(swing_ignore_eq=True, htf_range_arrays=True, **BH4_BASE),
    "A21-quadrant-grid": dict(pd_grid=True, pd_grid_days=60, **BH4_BASE),
    "new-pd-array-at-quadrant-level": dict(grade_confluence=True, **BH4_BASE),
    "A21-range-position-needs-array": dict(pd_need_array=True, pd_grid=True, **BH4_BASE),
    "A21-range-excursion-tolerance": dict(pd_range_break="two_close", pd_grid=True, **BH4_BASE),
    "new-monthly-failed-consolidation-break": dict(failed_consol_break=True, **BH4_BASE),
    "A21-nested-ranges": dict(nested_pd_bias=True, **BH4_BASE),
    "A21-htf-eq-not-violated": dict(htf_eq_invalid=True, htf_range_arrays=True, **BH4_BASE),
    "A12-htf-ob-trade-through-to-mt": dict(htf_ob_to_mt=True, htf_monthly_arrays=True, **BH4_BASE),
    "new-layered-orders-before-level": dict(htf_reach_tol_pts=3.0, **BH4_BASE),
    "B5-htf-lookback-9-18-months": dict(htf_history_months=18, **BH4_BASE),
    "A13-daily-breaker-regime": dict(breaker_regime=True, **BH4_BASE),
}
DECISIONS.update(_BH4_DECISIONS)


# --- Caption-gap pass, package bias_htf#5/7 (definitions_pd_arrays_structure.md items 191, 192, 193, 199, 201, 204; levels_liquidity_targets.md items 22, 23, 29, 30, 35, 38, 55, 58, 59, 69, 75, 78, 80, 93, 102,
# 103, 115, 133, 135, 136, 138, 142, 143, 147, 149, 164, 176, 179, 180; bh5.py / bh5e.py): one variant per switch (name prefix = the gap id). The htf bias is 'combo' (the table's react / P/D reading) so a want
# override or fallback has something to act on; the lock stays on. ----------------------------------------------------------------------------------------------------------------------------------------
BH5_BASE = dict(ob_entry="post_mss", htf_resist_cap=False, htf_bias="combo", bias_neutral="both")
BH5_IOF = {**BH5_BASE, "htf_bias": "combo2"}

_BH5_DECISIONS = {
    "A5-htf-fvg-last-upclose-anchor": dict(dfvg_upclose_anchor=True, **BH5_BASE),
    "A12-4h-ob-mt-invalidation-flip": dict(h4_ob_flip=True, **BH5_IOF),
    "B6-broken-highs-follow-through": dict(iof_follow=True, iof_follow_days=5, **BH5_IOF),
    "M17-swing-trade-definition": dict(swing_min_days=10, **BH5_BASE),
    "new-monthly-structure-control": dict(monthly_ctrl=True, **BH5_BASE),
    "new-monthly-structure-control-smt": dict(monthly_ctrl=True, monthly_ctrl_smt=True, **BH5_BASE),
    "new-mega-trade-definition": dict(mega_min_days=126, **BH5_BASE),
    "L5-friday-close-location-fill": dict(nwog_fill_rule=True, nwog_eq_band=0.10, **BH5_BASE),
    "L5-below-nwog-low": dict(nwog_below_return=True, **BH5_BASE),
    "L5-nwog-not-standalone": dict(nwog_draw_confl=True, confl_pts=2.0, **BH5_BASE),
    "L7-breakaway-test": dict(org_with_bias=True, org_draw="draw", **BH5_BASE),
    "L7-org-fill-delayed-pm": dict(org_pm_draw=True, prev_am_pool=True, **BH5_BASE),
    "L13-old-high-to-daily-ce-projection": dict(dce_proj_study=True, **BH5_BASE),
    "L14-consolidation-alternation": dict(range_alternate=True, range_block_probed=3, sloppy_tests=("chop",), **BH5_BASE),
    "L14-conditional-pm-draw-up": dict(pm_flip_draw=True, pm_flip_adr=0.25, pm_flip_days=5, **BH5_BASE),
    "new-range-edge-break-retest": dict(pm_range_break=True, **BH5_BASE),
    "B2-stacked-unrun-highs": dict(stack_draw=True, stack_n=3, **BH5_BASE),
    "B2-buy-program-eq-draw": dict(program_gate=True, **BH5_BASE),
    "new-gap-theory": dict(gap_theory_bias=True, **BH5_BASE),
    "L14-consolidation-above-ssl": dict(wk_ssl_draw=True, **BH5_BASE),
    "L14-weekly-two-sided-map": dict(wk_two_draw=True, **BH5_BASE),
    "B7-spike-floor-1h-ob-fvg": dict(b7_spike_floor=True, **BH5_BASE),
    "new-shift-origin-pool": dict(shift_origin_pool=True, **BH5_BASE),
    "L14-target-timeframe": dict(target_tf="one_lower", **BH5_BASE),
    "L14-target-timeframe_same": dict(target_tf="same", **BH5_BASE),
    "new-weekly-market-price-friday-close": dict(wk_ref_friday=True, **BH5_BASE),
    "B7-fast-week-htf-reversal-level": dict(fast_week_rev=True, fast_week_adr=1.5, **BH5_BASE),
    "B1-eq-consolidation-breakout": dict(eq_breakout_draw=True, **BH5_BASE),
    "B23-seasonal-entry-arrays": dict(seasonal_tag=True, **BH5_BASE),
    "LLT3-weekly-dealing-range": dict(wk_range=True, **BH5_BASE),
    "LLT3-daily-draw-multiday": dict(d_draw_carry=True, **BH5_BASE),
    "LLT3-pdh-raid-after-multiday-run": dict(pdh_raid_rev=True, raid_run_days=3, **BH5_BASE),
    "LLT3-or-forms-day-extreme": dict(or60_bias=True, **BH5_BASE),
    "LLT3-stock-low-resistance-distance": dict(stock_old_high_max_pct=0.10, **BH5_BASE),
    "LLT3-dealing-range-rollover": dict(range_rollover=True, day_pd="20d", **BH5_BASE),
    "LLT3-weekly-open-pd-array": dict(weekly_open="either", weekly_open_array=True, **BH5_BASE),
}
DECISIONS.update(_BH5_DECISIONS)


# --- Caption-gap pass, package bias_htf#6/7 (management_partials_trailing_exits.md items 97, 133, 134 and models_setups_entries.md items 129, 133; bh6.py / bh6e.py): one variant per switch (name prefix = the
# gap id). The study-only items (13, 15, 31-33, 135-142 and 96, 100, 155-162, 164-170) are the research functions below (bh6s.py / bh6t.py), not Params switches. ------------------------------------------
BH6_BASE = dict(ob_entry="post_mss", htf_resist_cap=False, htf_bias="combo", bias_neutral="both")

_BH6_DECISIONS = {
    "X8-061-continuation-after-both-pools": dict(both_pools_gate=True, bp_leg_days=2, **BH6_BASE),
    "new-live-vs-analysis-mismatch": dict(scenario_check=True, **BH6_BASE),
    "new-live-vs-analysis-mismatch-flip": dict(scenario_check=True, scenario_flip=True, **BH6_BASE),
    "new-weekly-idea-persistence": dict(weekly_persist=True, **{**BH6_BASE, "htf_bias": "wk"}),
    "new-seven-factor-context": dict(factor_tag=True, **BH6_BASE),
    "new-htf-regime-trigger-and-entry": dict(**{**BH6_BASE, "htf_bias": "mob"}),
}
DECISIONS.update(_BH6_DECISIONS)


def swing_mgmt_study(df_daily, entries, mode="be_t1", trail="none", ladder=None, readd=False, confirm4h=False, max_hold_days=None, df_4h=None, **cfg):
    """X4-be-by-timeframe / X4-swing-stop-thirds-partial-quarter / X5-swing-final-exit-4h-trail / X5-swing-eq-stop-runs / new-position-40-20-day-trail / new-htf-partial-and-readd /
    new-position-hold-horizon / M17-swing-horizon / B6-swing-in-trade-confirmation / X3-swing-htf-array-scaleout / X1-swing-opposing-ob-ladder (research, bh6s.swing_mgmt_study): replays daily swing /
    position entries with pluggable management; one row per trade. See bh6s.swing_mgmt_study for the modes."""
    from . import bh6s
    return bh6s.swing_mgmt_study(df_daily, entries, mode, trail, ladder, readd, confirm4h, max_hold_days, df_4h, **cfg)


def daily_limit_model(df_daily, weekly_arrays, bias=None, quick_bars=2, tick=0.0, side=1):
    """M17-daily-limit-repeat-to-weekly (cc05_017 ~00:09:16), research: a limit at each down-close daily candle's close until the weekly array is touched. See bh6s.daily_limit_model."""
    from . import bh6s
    return bh6s.daily_limit_model(df_daily, weekly_arrays, bias, quick_bars, tick, side)


def weekly_template_study(df_daily, signals):
    """T11-weekly-template-hold (cc07_003 ~00:13:14), research: Tuesday / Wednesday entries held to the weekly target or Friday's close vs the same-day flatten. See bh6s.weekly_template_study."""
    from . import bh6s
    return bh6s.weekly_template_study(df_daily, signals)


def opening_price_model(df, bias, draw=None, ref_min=0, tick=0.0):
    """new-opening-price-position-model (095 ~00:15:42), research: the buy stop at the midnight open after a trade below it. See bh6t.opening_price_model."""
    from . import bh6t
    return bh6t.opening_price_model(df, bias, draw, ref_min, tick)


def daily_fvg_sellstop(df_daily, bias, tbl=None, **kw):
    """M17-daily-swing-sellstop-midnight (098 ~00:22:11), research: the sell stop at the open after the prior day traded up into a daily bearish FVG. See bh6t.daily_fvg_sellstop."""
    from . import bh6t
    return bh6t.daily_fvg_sellstop(df_daily, bias, tbl, **kw)


def monthly_ob_study(df_daily, **kw):
    """new-htf-regime-trigger-and-entry (cc03_002 ~00:14:23), research: the monthly OB activation -> return -> target statistics. See bh6t.monthly_ob_study."""
    from . import bh6t
    return bh6t.monthly_ob_study(df_daily, **kw)


def daily_candle_entries(df_daily, target, **kw):
    """M17-daily-stop-entry-at-open-with-roll / M17-daily-limit-at-close / M17-daily-candle-entry-needs-daily-pd-array / M17-daily-limit-after-mss / E1-stop-vs-limit-ob-tradeoff (research). See bh6t."""
    from . import bh6t
    return bh6t.daily_candle_entries(df_daily, target, **kw)


def position_checklist(day, side, df_daily, **kw):
    """M17-position-trade-checklist (cc05_018 ~00:02:49), report only. See bh6t.position_checklist."""
    from . import bh6t
    return bh6t.position_checklist(day, side, df_daily, **kw)


def hallmarks(day, side, df_daily, **kw):
    """new-eight-hallmark-swing-checklist (cc06_007 ~00:20:56), report only. See bh6t.hallmarks."""
    from . import bh6t
    return bh6t.hallmarks(day, side, df_daily, **kw)


def swing_entries(df_4h, df_daily, arrays, **kw):
    """B10-swing-entry-location-mwd-discount / M12-no-turtle-soup-inside-consolidation-swing / M17-swing-sequence-condition-impulse-retrace / new-4h-bounce-must-make-higher-high / B10-swing-requires-
    sequential / M17-swing-framework-mw-map-4h-execution / A21-swing-short-premium-of-major-range / new-htf-ob-mt-entry-4h-ob-confirm (research). See bh6t.swing_entries."""
    from . import bh6t
    return bh6t.swing_entries(df_4h, df_daily, arrays, **kw)


def dce_proj_hits(table, d, within: int = 10) -> dict:
    """L13-old-high-to-daily-ce-projection (019 ~2:35), research (dce_proj_study): the share of the table's daily A-B projection levels traded to within `within` sessions, per level. See bh5.dce_proj_hits."""
    from . import bh5
    return bh5.dce_proj_hits(table, d, within).to_dict("records")


def stock_lrlr(weekly, max_pct: float = 0.10, ext_atr: float = 2.0) -> dict:
    """LLT3-stock-low-resistance-distance (cc10_016 ~12:49): the weekly-chart screen of a stock candidate (clean old high close above, no broken intermediate high, not extended). No effect on index runs. See bh5.stock_lrlr."""
    from . import bh5
    return bh5.stock_lrlr(weekly, max_pct, ext_atr)


def stock_lrlr_symbol(symbol: str, start: str, end: str | None = None, max_pct: float = 0.10, ext_atr: float = 2.0, daily=None) -> dict:
    """stock_lrlr on a symbol's Alpaca daily bars aggregated to weekly bars (a daily frame can be passed in). See bh5.stock_lrlr_symbol."""
    from . import bh5
    return bh5.stock_lrlr_symbol(symbol, start, end, max_pct, ext_atr, daily)


def seasonal_entry_report(table, seasonal_map=None, ahead: int = 20):
    """B23-seasonal-entry-arrays (cc05_011 ~24:21), report only: the bullish seasonal window starts with the weekly-array context and the next return. See bh5.seasonal_entry_report."""
    from . import bh5
    return bh5.seasonal_entry_report(table, seasonal_map, ahead)


def or60_study(days) -> dict:
    """LLT3-or-forms-day-extreme (cc10_006 ~3:50; cc10_010 ~3:18), conditional stat: over the day frames `days` (5m bars, chronological) how often the day's low (high) lies inside the OR60 (09:30-10:30) when
    the OR60 low (high) swept the previous day's low (high) vs not. See bh5e.or60_stat."""
    from . import bh5e
    return bh5e.or60_stat(days)


def macro_runs_study(days, macro_run_pts: float = 5.0, leg_extra_min: int = 0) -> dict:
    """T7-1500-at-least-one (022 ~03:16:44): see dwc3.macro_runs_study. No engine change."""
    from . import dwc3
    return dwc3.macro_runs_study(days, macro_run_pts, leg_extra_min)


def pm_profile_study(days) -> dict:
    """T9-pm-faster-measured-move (067 ~39:22): see dwc3.pm_profile_study. No engine change."""
    from . import dwc3
    return dwc3.pm_profile_study(days)


def session_template_study(days) -> dict:
    """T13-fx-daily-session-template (065 ~02:10:04): see dwc3.session_template_study. No engine change."""
    from . import dwc3
    return dwc3.session_template_study(days)


def wed_news_reversal(weeks) -> dict:
    """new-wednesday-news-weekly-reversal (cc07_003 ~00:36:11): see dwc3.wed_news_reversal. Report only."""
    from . import dwc3
    return dwc3.wed_news_reversal(weeks)


# --- Caption-gap pass, package bias_htf#7/7 (models_setups_entries.md items 177-179, 190, 205, 215; other.md item 5; times_sessions_macros.md items 32, 42, 53, 65; bh7.py / bh7e.py): one variant per switch
# (name prefix = gap id). The study-only items (OSOK, the swing / position studies, the stock watch lists) are the research functions below (bh7s.py / stocks.py / stocks_watch.py), not Params switches. ---
BH7_BASE = dict(ob_entry="post_mss", htf_resist_cap=False, htf_bias="combo", bias_neutral="both")

_BH7_DECISIONS = {
    "new-after-of-shift-sell-any-premium-array": dict(weekly_flip_follow=True, **BH7_BASE),
    "A21-longs-above-eq-subrange-discount": dict(pd_two_level=True, pd_subrange=True, pd_top_skip=True, **BH7_BASE),
    "B6-intraweek-reversal-1h-confirmation": dict(**{**BH7_BASE, "htf_bias": "h1_sponsor"}),
    "B20-15m-williams-r-entry": dict(wr15_tag=True, **BH7_BASE),
    "new-stopout-at-planned-array-next-day-flip": dict(array_lost_flip=True, **BH7_BASE),
    "new-london-breaker-precursor": dict(london_breaker_bias=True, **BH7_BASE),
    "OT-htf-array-data-series": dict(htf_series="raw", **BH7_BASE),
    "OT-htf-array-data-series-monthly": dict(htf_monthly=True, htf_monthly_series="raw", **BH7_BASE),
    "new-london-confirm-after-daily-signal": dict(london_confirm="block", **BH7_BASE),
    "new-london-confirm-after-daily-signal-half": dict(london_confirm="half", **BH7_BASE),
    "new-ipda-true-day": dict(true_day="ipda", late_obj_k=0.5, **BH7_BASE),
    "new-ipda-true-day-cc-daytrade": dict(cc_daytrade=True, **BH7_BASE),
    "new-ny-continues-london": dict(london_dir_gate=True, london_dir_tag=True, **BH7_BASE),
    "T13-po3-breaker-regime": dict(**{**BH7_BASE, "htf_bias": "breaker"}),
}
DECISIONS.update(_BH7_DECISIONS)


# --- Caption-gap pass 2, package silver_bullet#1/1 (models_setups_entries.md item 61; levels_liquidity_targets.md item 72; management_partials_trailing_exits.md items 22, 73;
# session_day_week_stops_frequency.md item 14; stops_sizing_scaling_in.md items 20, 50; times_sessions_macros.md item 66; sb_model.py): one variant per switch (name prefix = gap id).
# The Silver Bullet alone (SB_ONLY) unless the switch needs the main engine; the x5 flush tag is a POST-HOC study column (Trade.post_sb_flush: report its mean over the SB wins). ---
_SB1_DECISIONS = {
    "M3-sb-extended-htf-target": dict(SB_ONLY, sb_t2="htf_fvg"),
    "M3-sb-extended-htf-target-15m": dict(SB_ONLY, sb_t2="htf_fvg", sb_t2_tf=15),
    "X5-trailed-stops-run-after-sb-target": dict(SB_ONLY, sb_runner=True, sb_t2="htf_fvg", sb_runner_trail="none"),
    "X5-trailed-stops-run-after-sb-target-flush-tag": dict(SB_ONLY, sb_flush_tag=True),
    "M3-sb-simple-vs-day-trade": dict(SB_ONLY, sb_mgmt="day_trade"),
    "M3-sb-reversal-variant": dict(SB_ONLY, sb_reversal=True),
    "M3-sb-reversal-variant-room10": dict(SB_ONLY, sb_reversal=True, sb_rev_room_pts=10.0),
    "M3-sb-ob-entry": dict(SB_ONLY, sb_entry_arrays=("fvg", "ob"), sb_ob_min_pts=6.0),
    "M3-sb-reversal-variant-pre30": dict(SB_ONLY, sb_reversal=True, sb_rev_pre=30),
    "X15-one-am-trade-is-sb-priority": dict(sb_model=True, one_am_trade_mode="sb_only"),
    "E12-sb-as-add": dict(sb_model=True, sb_as_add=True),
    "E2-sb-split-limits": dict(SB_ONLY, sb_split_limits=True),
    "E2-sb-split-limits-50-50": dict(SB_ONLY, sb_split_limits=True, sb_split_frac=0.5, sb_split_ticks=1),
    "T3-london-then-ny-reposition": dict(sb_model=True, sb_london=True, london_reposition=True, loss_ends_morning=True),
    "M3-sb-supercharge-runner-seasonal": dict(SB_ONLY, sb_runner=True, sb_supercharge=True, sb_supercharge_seasonal=True),
}
DECISIONS.update(_SB1_DECISIONS)

# owner answers 2026-10-29: one variant per changed default, back at its old value
DECISIONS.update({f"OA1029_{k}_old": {k: v} for k, v in OA1029_OLD.items()})
# ... and the study-only items (defaults unchanged): D1 / Q103 three-PD-array stop vs ob_mt, D3 / Q226b one counter trade after the locked draw
# Q92 (Mase 2026-11-01: more trades): ob_need_narrative stays off by default; the narrative OB rule is the switch
DECISIONS.update({"OA1029_Q92_ob_need_narrative_on": dict(ob_need_narrative=True)})
DECISIONS.update({"OA1029_D1_stop_three_pd": dict(stop_mode="three_pd"), "OA1029_D3_counter_trend": dict(allow_counter_trend=True)})
# coverage gap 1: the news calendar study (NEWS-csv is the default; report 2016-2018 and 2019-2026 separately)
DECISIONS.update({"NEWS-csv": dict(news_cal="csv"), "NEWS-legacy": dict(news_cal="legacy"), "NEWS-gdp-all": dict(gdp_tags=("gdp_adv", "gdp_2nd", "gdp_3rd", "gdp_other"))})


def osok_study(df, direction=None, **kw):
    """M17-osok-short-term-trade-definition / M17-osok-execution-chain-1h-minimum / new-missed-monthly-array-use-lower-tf / M17-osok-weekly-to-daily (research, bh7s.osok): One Shot One Kill on a minute
    frame - weekly holding, 1h execution at 1h arrays inside weekly / daily / 4h arrays, Mon-Wed entries, the nearest untouched daily opposing array as the target. Rows are trades with origin_tf / leg / seq."""
    from . import bh7s
    return bh7s.osok(df, direction, **kw)


def osok_origin_report(trades, origin_tfs=("M", "W", "D", "4h")):
    """new-frequency-by-origin-tf (cc07_001 ~00:18:29), report only: the signals per leg by origin timeframe. See bh7s.origin_report."""
    from . import bh7s
    return bh7s.origin_report(trades, origin_tfs)


def swing_reentry_study(h4, arrays, **kw):
    """X13-swing-reentry-next-htf-array (cc06_003 ~00:23:43), research: the re-entry cascade (next lower untested 4h array, else D / W / M; half size per failure). See bh7s.swing_reentry_study."""
    from . import bh7s
    return bh7s.swing_reentry_study(h4, arrays, **kw)


def trend_tired_study(signals, **kw):
    """X13-two-failed-trend-signals (cc06_001 ~00:09:01), research: the trend-tired flag after two stopped with-trend swing signals. See bh7s.trend_tired."""
    from . import bh7s
    return bh7s.trend_tired(signals, **kw)


def position_freq_study(signals, pos_max_per_quarter=1, pos_flag_per_year=4):
    """X15-position-trade-frequency (cc05_013 ~00:24:19), report only: one per quarter, the over-firing flag at > 4 a year. See bh7s.position_freq."""
    from . import bh7s
    return bh7s.position_freq(signals, pos_max_per_quarter, pos_flag_per_year)


def swing_frequency_study(signals, swing_one_open=True, swing_flag_per_year=12):
    """X15-swing-frequency (cc06_006 ~00:14:25), report only: one open swing, the > 12 a year flag. See bh7s.swing_frequency."""
    from . import bh7s
    return bh7s.swing_frequency(signals, swing_one_open, swing_flag_per_year)


def osok_scale_in(daily, arrays, bias, **kw):
    """E12-start-small-build (cc07_008 ~00:29:33), research: the weekly OSOK built small-first (a quarter on Monday, the rest on a Tue / Wed higher high). See bh7s.osok_scale_in."""
    from . import bh7s
    return bh7s.osok_scale_in(daily, arrays, bias, **kw)


def osok_scale_in_small(daily, arrays, bias, **kw):
    """E12-start-small-build, the beginner version (cc07_008): a quarter of the size on Monday, the rest on the Tue / Wed higher high. `osok_scale_in` itself defaults to the experienced full-size fill."""
    kw.setdefault("first_frac", 0.25)
    return osok_scale_in(daily, arrays, bias, **kw)


def swing_readd(h4, entries, **kw):
    """E12-readd-after-partials-swing (098 ~00:25:13), research: the partial re-added at the first new same-side 4h FVG / OB. See bh7s.swing_readd."""
    from . import bh7s
    return bh7s.swing_readd(h4, entries, **kw)


def daily_stop_model(daily, arrays, **kw):
    """E12-daily-downclose-add-stops (cc05_016 ~00:03:14), research: the daily buy stop at the latest down-close candle's open (`first_frac` 1.0 = the experienced full-size start; the `daily_stop_half` variant: 0.5). See bh7s.daily_stop_model."""
    from . import bh7s
    return bh7s.daily_stop_model(daily, arrays, **kw)


def daily_stop_half(daily, arrays, **kw):
    """E12-start-small-build / E12-daily-downclose-add-stops, the beginner version (cc05_016): the daily stop-entry model starting at HALF size and adding at the prior trigger-candle opens (`daily_stop_model`
    itself defaults to the experienced full-size start)."""
    kw.setdefault("first_frac", 0.5)
    return daily_stop_model(daily, arrays, **kw)


def stock_watchlist(asof, universe, index_d, p, **kw):
    """OT-stocks-smt-weekly-screen / OT-stocks-exclusions-selection / OT-stocks-rs-leadership (parked, M17; needs Params.stocks_mode): the buy watch list. See stocks.watchlist."""
    from . import stocks
    return stocks.watchlist(asof, universe, index_d, p, **kw)


def stock_sell_list(asof, stocks_d, dia, p, **kw):
    """M17-stock-sell-watchlist-smt / new-stock-short-prefer-rally-into-premium (parked; needs Params.stocks_mode): the sell watch list. See stocks_watch.sell_list."""
    from . import stocks_watch
    return stocks_watch.sell_list(asof, stocks_d, dia, p, **kw)


def stock_jan_study(year, stocks_d, dia, p):
    """M17-stock-jan-fvg-refill-entry (parked; needs Params.stocks_mode): the January stock-vs-Dow SMT and the February refill of the January gaps, with forward returns. See stocks_watch.jan_smt / gap_refill."""
    from . import stocks_watch
    names = stocks_watch.jan_smt(year, stocks_d, dia, p)
    return {s: stocks_watch.gap_refill(stocks_d[s], year, p) for s in names}


def stock_mega(asof, stocks_d, indices, p, **kw):
    """new-stock-mega-trade-process-and-filters / new-stock-no-gapped-away-or-overextended (parked; needs Params.stocks_mode). See stocks_watch.mega."""
    from . import stocks_watch
    return stocks_watch.mega(asof, stocks_d, indices, p, **kw)
