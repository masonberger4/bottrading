"""Synthetic-bar tests for the L12 management layer added in v0.5 (docs/model_2026/ENGINE.md, "The management layer
added in v0.5"): the early partial, the stop to cost on the first close through a short-term low, the structure trail,
the stop to cost after a partial, adds, and the layer switched off. Hand-drawn sessions only: no market data file
is opened.

The short used throughout is the S22 trade of test_model2026_setups: sold 13,044.75 at 08:32, first stop 13,050.75
(6 points), one target at 13,010 (34.75 points, so halfway is 13,027.375). At 13,000 "cost" is 1.5 points beyond
the entry: 13,043.25. The short-term low under the entry is the 08:31 low, 13,038.
"""
import numpy as np
import pandas as pd
import pytest

from model2026.arrays import DayArrays
from model2026.config import Config, model_config
from model2026.data import Bars
from model2026.engine import Engine
from test_model2026_setups import (COLS, NY, P, S22_DAY, S9_ADD_NEAR, only, put, run_one, s22_tape, s6_tape,
                                   sessions_before, span, synth_frame, ts)  # noqa: F401  (synth_frame is a fixture)

ENTRY, STOP0, TGT, COST = 13044.75, 13050.75, 13010.0, 13043.25


def s22(rest, manage=True, setups=("S22",), **kw):
    return run_one(s22_tape(rest), S22_DAY, setups, manage=manage, **kw)


# ---------------------------------------------------------------- the helpers on arrays
def test_swing_unclosed_ignores_wicks_and_leg_start_is_the_pullback_extreme():
    #             0      1      2      3      4      5      6
    h = np.array([10.0, 12.0, 11.0, 12.5, 11.5, 11.8, 14.0])
    l = np.array([9.0, 10.0, 9.5, 10.5, 10.2, 10.4, 11.0])
    c = np.array([9.5, 11.0, 10.0, 11.5, 11.0, 11.5, 13.5])
    A = DayArrays(c.copy(), h, l, c, Config(disp_window=3), 100.0)
    assert list(A.sh) == [1, 3]                                  # swing highs at 12.0 and 12.5
    assert A.swing_unclosed(3, 1, 9.0) == (1, 12.0)              # at bar 3 only the swing at candle 1 is confirmed
    assert A.swing_unclosed(6, 1, 9.0) == (3, 12.5)              # bar 3 wicked through 12.0 and made the newer swing
    assert A.swing_unclosed(6, 1, 12.6) is None                  # nothing beyond 12.6
    c2 = c.copy()
    c2[4] = 12.6                                                 # a CLOSE through 12.5 at bar 4: no longer a line
    A2 = DayArrays(c2.copy(), h, l, c2, Config(disp_window=3), 100.0)
    assert A2.swing_unclosed(6, 1, 9.0) is None                  # and 12.0 was closed through by the same candle
    assert A.leg_start(3, 6, 1) == 10.2                          # the lowest low of candles 4 to 6
    assert A.leg_start(3, 6, -1) == 14.0


def test_cost_is_the_micro_round_trip_scaled_to_the_days_price():
    e = Engine.__new__(Engine)
    e.cfg = Config()
    assert e.cover_pts(25000.0) == 2.75            # 2.62 points, up to the tick
    assert e.cover_pts(13000.0) == 1.5
    assert e.cover_pts(2500.0) == 0.5
    assert e.cover_pts(100.0) == 0.25              # never less than a tick


# ---------------------------------------------------------------- R10.18: the first step, on a close
FIRST_STEP = [("08:33", 13044.0, 13044.5, 13036.0, 13037.0),      # closes under the 13,038 low: stop to cost
              ("08:34", 13037.0, 13043.5, 13037.0, 13042.0)]      # comes back: out at cost, not at the first stop


def test_first_close_through_the_short_term_low_brings_the_stop_to_cost():
    tr = only(s22(FIRST_STEP))
    assert (tr.reason, tr.m_steps, tr.m_stop) == ("trail_stop", 1, COST)
    assert tr.exit == COST + 0.25                                  # a tick given up
    assert tr.R_gross == pytest.approx((ENTRY - (COST + 0.25)) / 6)
    assert tr.stop == STOP0 and not tr.m_early                     # the log keeps the first stop; no partial below halfway
    old = only(s22(FIRST_STEP, manage=False))
    assert old.reason == "flat" and old.m_steps == 0 and old.m_stop == STOP0


def test_a_wick_through_the_low_is_not_a_step():
    rest = [("08:33", 13044.0, 13044.5, 13036.0, 13039.0),         # trades under 13,038, closes above it
            ("08:34", 13039.0, 13043.5, 13039.0, 13042.0)]
    tr = only(s22(rest))
    assert (tr.reason, tr.m_steps, tr.m_stop) == ("flat", 0, STOP0)


def test_a_step_waits_when_cost_is_not_a_tick_clear_of_the_close():
    rest = [("08:33", 13044.0, 13046.0, 13043.5, 13045.5), ("08:34", 13045.5, 13046.0, 13044.5, 13045.0),
            ("08:35", 13045.0, 13045.5, 13044.75, 13045.0),        # a shallow low at 13,044.5, a tick under the entry
            ("08:36", 13045.0, 13045.0, 13043.75, 13044.0),        # closes under it, but cost (13,043.25) is below the close
            ("08:37", 13044.0, 13044.0, 13036.5, 13037.0),         # closes under 13,038: now the first step is taken
            ("08:38", 13037.0, 13043.5, 13037.0, 13042.0)]
    tr = only(s22(rest))
    assert (tr.reason, tr.m_steps, tr.m_stop, tr.t_out) == ("trail_stop", 1, COST, 518)
    part = only(s22(rest[:4] + [("08:37", 13044.0, 13051.0, 13044.0, 13050.0)]))
    assert (part.reason, part.m_steps) == ("stop", 0)              # the waiting step left the first stop in place


# ---------------------------------------------------------------- R12.3 / R12.5: the structure trail
TRAIL = [("08:33", 13044.0, 13044.5, 13036.0, 13037.0),           # step 1: to cost
         ("08:34", 13037.0, 13041.0, 13036.5, 13040.0),           # pullback; 08:33's low becomes a short-term low
         ("08:35", 13040.0, 13040.5, 13030.0, 13031.0),           # closes under it: step 2, over the leg's start (13,041)
         ("08:36", 13031.0, 13041.5, 13031.0, 13041.0)]


def test_later_closes_trail_the_stop_behind_the_start_of_the_leg():
    tr = only(s22(TRAIL))
    assert (tr.reason, tr.m_steps, tr.m_stop) == ("trail_stop", 2, 13041.25)
    assert tr.exit == 13041.5 and tr.R_gross == pytest.approx((ENTRY - 13041.5) / 6)


def test_a_stop_is_never_moved_back():
    """Step 2's structure is looser than cost here (the leg started above it): the stop stays at cost."""
    rest = [("08:33", 13044.0, 13044.5, 13036.0, 13037.0),
            ("08:34", 13037.0, 13043.0, 13036.5, 13040.0),         # pullback high 13,043: structure would be 13,043.25
            ("08:35", 13040.0, 13040.5, 13030.0, 13031.0),
            ("08:36", 13031.0, 13043.5, 13031.0, 13043.0)]
    tr = only(s22(rest[:2] + [("08:35", 13040.0, 13042.0, 13030.0, 13031.0)] + rest[3:]))
    assert (tr.m_steps, tr.m_stop, tr.reason) == (2, COST, "trail_stop")
    hi = [("08:33", 13044.0, 13044.5, 13036.0, 13037.0), ("08:34", 13037.0, 13043.0, 13036.5, 13040.0),
          ("08:35", 13040.0, 13043.0, 13030.0, 13031.0)]           # the leg's start is 13,043: one tick over is cost itself
    assert only(s22(hi)).m_stop == COST


# ---------------------------------------------------------------- R11.8: the early partial
FAST = [("08:33", 13044.0, 13044.5, 13026.0, 13027.0),            # past halfway on the first candle after the fill
        ("08:34", 13027.0, 13030.0, 13008.0, 13009.0)]            # then the target
SLOW = [("08:33", 13044.0, 13044.5, 13040.0, 13041.0), ("08:34", 13041.0, 13041.5, 13037.5, 13039.5),
        ("08:35", 13039.5, 13040.0, 13034.0, 13034.5), ("08:36", 13034.5, 13036.0, 13033.0, 13035.0),
        ("08:37", 13035.0, 13035.5, 13031.0, 13032.0), ("08:38", 13032.0, 13033.0, 13029.5, 13030.0),
        ("08:39", 13030.0, 13030.5, 13026.0, 13027.0),            # past halfway on the seventh candle: not a fast run
        ("08:40", 13027.0, 13027.0, 13008.0, 13009.0)]


def test_fast_run_past_halfway_banks_a_third_and_brings_the_stop_to_cost():
    tr = only(s22(FAST))
    assert tr.reason == "target" and tr.m_early and tr.m_early_px == 13027.25 and tr.m_early_t == 513
    assert tr.m_stop == COST and tr.m_steps == 1
    assert tr.R_gross == pytest.approx(((ENTRY - 13027.25) / 3 + (ENTRY - TGT) * 2 / 3) / 6)
    assert tr.n_micros == 3                                        # one micro off early, two at the target
    assert tr.usd_micro == pytest.approx((ENTRY - 13027.25) * 2 + 2 * (ENTRY - TGT) * 2 - 3 * 5.24)
    old = only(s22(FAST, manage=False))
    assert not old.m_early and old.R_gross == pytest.approx((ENTRY - TGT) / 6)


def test_the_partial_then_protects_the_rest_at_cost():
    tr = only(s22(FAST[:1] + [("08:34", 13027.0, 13043.5, 13027.0, 13043.0)]))
    assert tr.reason == "trail_stop" and tr.m_early
    assert tr.R_gross == pytest.approx(((ENTRY - 13027.25) / 3 + (ENTRY - 13043.5) * 2 / 3) / 6)


def test_no_partial_below_halfway_and_none_for_a_slow_run_with_no_pool_cleared():
    below = [("08:33", 13044.0, 13044.5, 13027.5, 13028.0), ("08:34", 13028.0, 13030.0, 13008.0, 13009.0)]
    tr = only(s22(below))                                          # a fast run that closes short of 13,027.375
    assert tr.reason == "target" and not tr.m_early
    tr = only(s22(SLOW))
    assert tr.reason == "target" and not tr.m_early and tr.m_steps == 1
    assert tr.R_gross == pytest.approx((ENTRY - TGT) / 6)


def test_a_cleared_session_low_banks_the_partial_after_the_fast_window():
    """The same slow run, but the 08:39 candle also takes the overnight low (13,030): bank something."""
    df = s22_tape(SLOW)
    put(df, S22_DAY, [("03:00", 13050.0, 13050.0, 13030.0, 13050.0)])
    tr = only(run_one(df, S22_DAY, ("S22",), manage=True))
    assert tr.m_early and tr.m_early_t == 519 and tr.m_early_px == 13027.25 and tr.reason == "target"


# ---------------------------------------------------------------- R12.2: after the first-target partial, to cost
def s6_two_targets(after):
    """The S6 long (bought 13,004.5, stop 12,999.25, first hour's high 13,015) with a second pool above: the prior
    day's high at 13,030."""
    df, day = s6_tape()
    prev = sessions_before(day, 1)[0]
    put(df, prev, [("12:00", P, 13030.0, P, P)])
    put(df, day, after)
    span(df, day, "10:47", "16:59", after[-1][4])
    return df, day


def test_first_target_partial_moves_the_stop_to_cost_not_to_the_entry():
    after = [("10:46", 13015.5, 13016.0, 13005.5, 13006.5)]       # back to 13,005.5: under cost, above the entry
    df, day = s6_two_targets(after)
    tr = only(run_one(df, day, ("S6",), manage=True))
    assert (tr.entry, tr.t1, tr.t2) == (13004.5, 13015.0, 13030.0)
    assert tr.m_early and tr.m_early_px == 13010.75 and tr.hit_t1 and tr.reason == "be_stop"
    assert tr.m_stop == 13006.0 and tr.exit == 13005.75           # cost is 13,006; a tick given up
    assert tr.R_gross == pytest.approx((6.25 + 10.5 + 1.25) / 3 / 5.25)   # a third each: early, first target, cost
    old = only(run_one(df, day, ("S6",), manage=False))
    assert old.reason == "flat" and old.hit_t1 and not old.m_early        # v0.4: stop at the entry, never touched
    assert old.R_gross == pytest.approx((10.5 + (13006.25 - 13004.5)) / 2 / 5.25)


# ---------------------------------------------------------------- adds
def test_an_add_takes_no_partial_and_steps_from_its_own_entry():
    tr = s22(S9_ADD_NEAR, setups=("S22", "S9")).trades
    assert list(tr.setup) == ["S9", "S22"] and list(tr.reason) == ["target", "target"]
    add, par = tr.iloc[0], tr.iloc[1]
    assert par.m_early and par.m_early_t == 515 and par.m_steps == 2 and par.m_stop == 13034.25
    assert add.entry == 13033.25 and add.stop == COST              # the position's stop, already at cost, is the closer
    assert not add.m_early and add.m_steps == 1 and add.m_stop == 13033.25 - 1.5
    assert add.R_gross == pytest.approx((13033.25 - TGT) / (COST - 13033.25))


# ---------------------------------------------------------------- the layer as a whole
def test_layer_off_changes_nothing_and_layer_on_keeps_the_books(synth_frame):
    b = Bars(synth_frame)
    off = Engine(b, model_config("v0.4", study=True)).run().trades
    assert not off.m_early.any() and (off.m_steps == 0).all() and "trail_stop" not in set(off.reason)
    assert np.allclose(off.m_stop, np.where(off.hit_t1, off.entry, off.stop))    # v0.4: to the entry after the first target
    cfg = model_config("v0.5", study=True)
    assert cfg.manage and cfg.setups == model_config("v0.4").setups and model_config("v0.5").soft == model_config("v0.4").soft
    on = Engine(b, cfg).run().trades
    assert len(on) >= 20 and on.m_early.any() and (on.m_steps > 0).any() and "trail_stop" in set(on.reason)
    assert set(on.reason) <= {"stop", "trail_stop", "be_stop", "target", "target2", "time_test", "flat", "parent"}
    ts_ = on[on.reason == "trail_stop"]
    assert (ts_.R_gross > 0).all()                                 # no gaps on this tape: out at cost or better
    assert ((ts_.m_stop - ts_.entry) * ts_.side > 0).all()
    assert (((on.m_stop - on.stop) * on.side) >= 0).all()          # a stop only ever tightens
    assert not on[on.setup == "S9"].m_early.any()
    st = on[on.reason == "stop"]
    assert (st.R_gross <= -1.0).all() and (st.m_steps == 0).all() and not st.m_early.any()
    e = on[on.m_early]
    assert (((e.m_early_px - e.entry) * e.side) > 0).all() and (e.m_early_t > e.t_in).all()


def test_no_lookahead_with_the_layer_on(synth_frame):
    cfg = model_config("v0.5", study=True)
    full = Engine(Bars(synth_frame), cfg).run()
    for frac, hh, mm in ((0.4, 10, 47), (0.7, 13, 5)):
        cut_day = full.days["date"].iloc[int(len(full.days) * frac)]
        cut = pd.Timestamp(cut_day, tz=NY) + pd.Timedelta(hours=hh, minutes=mm)
        part = Engine(Bars(synth_frame[synth_frame.index <= cut]), cfg).run()
        ft = full.trades[full.trades["date"] < cut_day].reset_index(drop=True)
        qt = part.trades[part.trades["date"] < cut_day].reset_index(drop=True)
        assert set(qt.columns) <= set(ft.columns)
        pd.testing.assert_frame_equal(ft[list(qt.columns)], qt)
        tcut = hh * 60 + mm                                        # and the cut day itself, up to the cut
        f = full.trades[(full.trades["date"] == cut_day) & (full.trades["t_out"] < tcut)].reset_index(drop=True)
        q = part.trades[(part.trades["date"] == cut_day) & (part.trades["t_out"] < tcut)].reset_index(drop=True)
        pd.testing.assert_frame_equal(f[list(q.columns)], q)
