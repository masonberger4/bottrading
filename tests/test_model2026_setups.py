"""Synthetic-bar tests for the setups added in v0.3 (S19, S12, S22, S6, S21, S23, S18, S15, S9 adds).

Each test draws one session by hand on a flat tape, runs only that setup in study mode, and checks the entry, the
stop and the target to the tick, then removes one required condition and checks that nothing trades.
No market data file is opened.
"""
import datetime as dt

import numpy as np
import pandas as pd
import pytest

from model2026.arrays import five_min, smooth_groups, swing_points
from model2026.config import ALL_SETUPS, GATES, STUDY_SOFT, model_config, study_config
from model2026.data import Bars
from model2026.engine import Engine

NY = "America/New_York"
COLS = ["open", "high", "low", "close"]
P = 13000.0          # at this price: level tolerance 2.6, minimum stop 2.6, maximum stop 26, equal-high tolerance 1.56


# ---------------------------------------------------------------- drawing a tape
def tape(last: str, back: int = 110, px: float = P) -> pd.DataFrame:
    """Flat 1-minute bars on the futures clock for `back` calendar days, ending with the session dated `last`."""
    end = pd.Timestamp(last, tz=NY) + pd.Timedelta(hours=16, minutes=59)
    idx = pd.date_range(end.normalize() - pd.Timedelta(days=back), end, freq="1min")
    wd, hr = idx.weekday, idx.hour
    idx = idx[~(hr == 17) & ~((wd == 4) & (hr >= 17)) & ~(wd == 5) & ~((wd == 6) & (hr < 18))]
    return pd.DataFrame({"open": px, "high": px, "low": px, "close": px, "adj": 0.0}, index=idx)


def ts(date: str, hhmm: str) -> pd.Timestamp:
    """A clock time of the session dated `date`; 18:00 and later belong to the evening before."""
    h, m = map(int, hhmm.split(":"))
    d = pd.Timestamp(date, tz=NY)
    if h >= 18:
        d -= pd.Timedelta(days=1)                        # Sunday evening for a Monday session
    return d + pd.Timedelta(hours=h, minutes=m)


def span(df, date, a, b, px):
    """Bars from clock time a to b of the session (a may be in the evening before) flat at px."""
    df.loc[ts(date, a):ts(date, b), COLS] = px


def put(df, date, rows):
    for hhmm, o, h, l, c in rows:
        assert ts(date, hhmm) in df.index, (date, hhmm)
        df.loc[ts(date, hhmm), COLS] = (o, h, l, c)


def sessions_before(date: str, n: int) -> list:
    return [str(d.date()) for d in pd.bdate_range(end=date, periods=n + 1)[:-1]]


def run_one(df, date: str, setups, **cfg):
    d = dt.date.fromisoformat(date)
    return Engine(Bars(df), study_config().with_(setups=setups, **cfg)).run(d, d)


def only(res):
    assert len(res.trades) == 1, res.signals.to_string() if len(res.signals) else "no signal"
    return res.trades.iloc[0]


def daily_gap(df, date: str, up: bool):
    """One daily fair value gap 13,000 to 12,900 (bullish, up=True) or 13,000 to 13,100 (bearish) three sessions
    before `date`, with price at 13,000 since: the daily bias is its direction and price sits on its edge."""
    a, b, c = sessions_before(date, 4)[:3]
    far = 12900.0 if up else 13100.0
    first = df.index[0]
    df.loc[first:ts(a, "16:59"), COLS] = far
    put(df, b, [("12:00", P, 13100.0, P, P), ("12:01", P, P, 12900.0, P)])


# ---------------------------------------------------------------- helpers
def test_five_minute_swings_and_smooth_groups():
    t = np.arange(570, 600)
    h = np.full(30, 100.0)
    l = np.full(30, 99.0)
    h[7], h[17] = 105.0, 105.5                     # two 5-minute highs, at 09:35-09:39 and 09:45-09:49
    st, hh, ll, last = five_min(h, l, t, 570, 596)
    assert list(st) == [570, 575, 580, 585, 590]   # the 09:55 candle is not complete at 09:56
    pos = swing_points(hh, top=True)
    assert list(pos) == [1, 3] and list(last[pos]) == [9, 19]
    assert smooth_groups(hh[pos], pos, 1.0, True) == [(105.5, 3)]
    assert smooth_groups(hh[pos], pos, 0.2, True) == []


# ---------------------------------------------------------------- S19 release morning
def s19_tape(reach=True):
    day = "2021-11-10"                                   # CPI
    df = tape(day)
    span(df, "2021-11-08", "18:00", "02:59", 13020.0)    # the week opens 20 above Friday's close: the week gap
    put(df, "2021-11-08", [("03:00", 13020.0, 13020.0, 12980.0, 12980.0)])
    df.loc[ts("2021-11-08", "03:01"):, COLS] = 12980.0
    put(df, day, [("08:30", 12980.0, 13002.0 if reach else 12995.0, 12978.0, 12994.0 if not reach else 13001.0)])
    span(df, day, "08:31", "08:45", 13001.0 if reach else 12994.0)
    if reach:
        put(df, day, [("08:46", 13001.0, 13006.0, 13001.0, 13004.0), ("08:47", 13004.0, 13004.0, 12990.0, 12991.0),
                      ("08:48", 12991.0, 12991.0, 12975.0, 12976.0)])
        span(df, day, "08:49", "16:59", 12976.0)
    return df, day


def test_s19_release_morning_sells_the_array_the_print_reached():
    df, day = s19_tape()
    tr = only(run_one(df, day, ("S19",)))
    assert (tr.setup, tr.side, tr.reason) == ("S19", -1, "target")
    assert tr.entry == 13005.0            # a quarter of the way into the week gap 13,000 to 13,020
    assert tr.stop == 13020.25            # one tick beyond its far edge
    assert tr.t1 == 12978.0               # the low the 08:30 run started from
    assert tr.f_zone == "nwog" and tr.t_signal == 525 and tr.t_in == 526
    assert not tr.g_L03_calendar          # filled before 09:30 on a print day: his C4 window, flagged


def test_s19_needs_the_print_to_reach_a_marked_array_and_a_release_day():
    df, day = s19_tape(reach=False)
    assert not len(run_one(df, day, ("S19",)).trades)
    df, day = s19_tape()
    other = "2021-11-09"                                 # the same tape cut a day early: no release that day
    assert not len(run_one(df[df.index <= ts(other, "16:59")], other, ("S19",)).trades)


# ---------------------------------------------------------------- S12 lunch macro
def s12_tape(close_through=True):
    day = "2021-10-20"
    df = tape(day)
    put(df, day, [("10:00", P, P, 12985.0, 12992.0), ("10:01", 12992.0, 12996.0, 12991.0, 12995.0),
                  ("10:02", 12995.0, 12998.0, 12995.0, 12998.0)])
    span(df, day, "10:03", "10:04", 12998.0)
    put(df, day, [("10:05", 12998.0, P, 12998.0, P),
                  ("10:40", P, 13001.0, P, 13001.0), ("10:41", 13001.0, 13010.0, 13001.0, 13009.0),
                  ("10:42", 13009.0, 13014.0, 13005.0, 13013.0), ("10:43", 13013.0, 13016.0, 13012.0, 13015.0)])
    if close_through:
        put(df, day, [("10:44", 13015.0, 13015.0, 12999.0, P), ("10:45", P, 13003.0, P, 13001.0),
                      ("10:46", 13001.0, 13001.0, 12990.0, 12991.0), ("10:47", 12991.0, 12991.0, 12984.0, 12984.5)])
        span(df, day, "10:48", "16:59", 12984.5)
    else:
        span(df, day, "10:44", "16:59", 13015.0)
    return df, day


def test_s12_lunch_macro_sells_the_gap_before_the_high_back_to_the_first_low_after_ten():
    df, day = s12_tape()
    tr = only(run_one(df, day, ("S12",)))
    assert (tr.setup, tr.side, tr.reason) == ("S12", -1, "target")
    assert tr.entry == 13002.0            # a quarter into the gap 13,001 to 13,005 left before the high, from below
    assert tr.stop == 13015.25            # beyond the candle that closed out through it
    assert tr.t1 == 12985.0 and tr.f_target_name == "first_after_10"
    assert tr.t_signal == 644 and 630 <= tr.t_in <= 810


def test_s12_needs_a_close_out_through_the_gap():
    df, day = s12_tape(close_through=False)
    assert not len(run_one(df, day, ("S12",)).signals)


# ---------------------------------------------------------------- S22 Monday run to the new week opening gap
S22_DAY = "2021-11-15"
S22_ENTRY = [("08:20", 13050.0, 13050.0, 13048.0, 13049.0), ("08:21", 13049.0, 13050.0, 13049.0, 13050.0),
             ("08:29", 13050.0, 13050.5, 13049.5, 13050.0), ("08:30", 13050.0, 13050.0, 13040.0, 13041.0),
             ("08:31", 13041.0, 13043.0, 13038.0, 13039.0), ("08:32", 13039.0, 13045.5, 13039.0, 13044.0)]


def s22_tape(rest, london_touch=False):
    df = tape(S22_DAY)
    span(df, S22_DAY, "18:00", "18:59", 13010.0)         # the week opens 10 above Friday's close, then runs away
    put(df, S22_DAY, [("19:00", 13010.0, 13050.0, 13010.0, 13050.0)])
    df.loc[ts(S22_DAY, "19:01"):, COLS] = 13050.0
    if london_touch:
        put(df, S22_DAY, [("03:00", 13050.0, 13050.0, 13009.0, 13050.0)])
    put(df, S22_DAY, S22_ENTRY + rest)
    last = rest[-1]
    span(df, S22_DAY, f"{last[0][:3]}{int(last[0][3:]) + 1:02d}", "16:59", last[4])
    return df


S22_RUN = [("08:33", 13044.0, 13044.0, 13020.0, 13021.0), ("08:34", 13021.0, 13021.0, 13008.0, 13009.0)]


def test_s22_monday_run_to_the_week_gap():
    tr = only(run_one(s22_tape(S22_RUN), S22_DAY, ("S22",)))
    assert (tr.setup, tr.side, tr.reason) == ("S22", -1, "target")
    assert tr.entry == 13044.75           # a quarter into the 08:30 gap 13,043 to 13,049.5
    assert tr.stop == 13050.75            # one tick beyond candle one
    assert tr.t1 == 13010.0               # the week gap's near edge
    assert tr.t_in == 512


def test_s22_not_when_london_traded_the_gap_and_not_on_another_weekday():
    assert not len(run_one(s22_tape(S22_RUN, london_touch=True), S22_DAY, ("S22",)).signals)
    df = s22_tape(S22_RUN)
    shifted = df.copy()
    shifted.index = shifted.index + pd.Timedelta(days=1)          # the same bars on a Tuesday
    assert not len(run_one(shifted, "2021-11-16", ("S22",)).signals)


# ---------------------------------------------------------------- S9 adds and L16d
S9_ADD_NEAR = [("08:33", 13044.0, 13044.5, 13040.0, 13043.0), ("08:34", 13043.0, 13043.0, 13028.0, 13028.5),
               ("08:35", 13028.5, 13031.0, 13026.0, 13027.0), ("08:36", 13027.0, 13034.0, 13027.0, 13033.0),
               ("08:37", 13033.0, 13033.0, 13015.0, 13016.0), ("08:38", 13016.0, 13016.0, 13008.0, 13009.0)]
S9_ADD_FAR = [("08:33", 13044.0, 13044.5, 13040.0, 13041.0), ("08:34", 13041.0, 13041.0, 13030.0, 13032.0),
              ("08:35", 13032.0, 13034.0, 13031.0, 13033.0), ("08:36", 13033.0, 13033.5, 13031.5, 13032.0),
              ("08:37", 13032.0, 13032.0, 13020.0, 13020.5), ("08:38", 13020.5, 13024.0, 13018.0, 13019.0),
              ("08:39", 13019.0, 13027.0, 13019.0, 13026.0), ("08:40", 13026.0, 13026.0, 13012.0, 13013.0),
              ("08:41", 13013.0, 13013.0, 13008.0, 13009.0)]


def test_s9_add_inside_the_run_shares_the_target():
    res = run_one(s22_tape(S9_ADD_NEAR), S22_DAY, ("S22", "S9"))
    tr = res.trades
    assert list(tr.setup) == ["S9", "S22"] and list(tr.reason) == ["target", "target"]
    add, par = tr.iloc[0], tr.iloc[1]
    assert add.entry == 13033.25          # a quarter into the new gap 13,031 to 13,040, between the entry and the pool
    assert add.stop == 13044.75           # its own candle one, closer than the position's stop
    assert add.t1 == par.t1 == 13010.0 and add.n_micros == 1
    assert add.g_L16d_add_half            # above the equilibrium of 13,050.75 to 13,010: the entry-side half
    assert add.f_parent == "S22" and add.t_in > par.t_in
    assert len(run_one(s22_tape(S9_ADD_NEAR), S22_DAY, ("S22",)).trades) == 1       # no S9, no add


def test_l16d_blocks_an_add_past_the_equilibrium_of_the_run():
    soft = run_one(s22_tape(S9_ADD_FAR), S22_DAY, ("S22", "S9")).trades
    add = soft[soft.setup == "S9"].iloc[0]
    assert add.entry == 13026.0 and not add.g_L16d_add_half          # below 13,030.375: the half toward the target
    hard = run_one(s22_tape(S9_ADD_FAR), S22_DAY, ("S22", "S9"), soft=STUDY_SOFT - {"L16d_add_half"})
    assert list(hard.trades.setup) == ["S22"]
    sg = hard.signals[hard.signals.setup == "S9"]                     # an earlier gap, in the right half, was allowed
    assert list(sg.placed) == [True, False] and sg.iloc[1].blocked_by == "L16d_add_half"


def test_adds_leave_with_the_position():
    """The parent is stopped: the add was stopped first (its stop is the closer one); nothing is left open."""
    rest = S9_ADD_NEAR[:4] + [("08:37", 13033.0, 13052.0, 13033.0, 13051.0)]
    tr = run_one(s22_tape(rest), S22_DAY, ("S22", "S9")).trades
    assert list(tr.setup) == ["S9", "S22"] and list(tr.reason) == ["stop", "stop"]
    assert (tr.R_gross <= -1).all()


# ---------------------------------------------------------------- S6 first hour's dealing range
def s6_tape(bias=True):
    day = "2021-10-20"
    df = tape(day)
    if bias:                                             # three rising sessions: a bullish daily gap, bias up
        a, b = sessions_before(day, 4)[:2]
        df.loc[df.index[0]:ts(a, "16:59"), COLS] = 12900.0
        span(df, b, "18:00", "16:59", 12950.0)
    put(df, day, [("09:40", P, P, 12985.0, P), ("09:50", P, 13015.0, P, P),
                  ("10:35", P, 13002.0, P, 13001.0), ("10:36", 13001.0, 13001.0, P, P),
                  ("10:40", P, 13000.5, 12999.5, P), ("10:41", P, 13008.0, P, 13007.5),
                  ("10:42", 13007.5, 13009.0, 13006.0, 13008.5), ("10:43", 13008.5, 13008.5, 13004.0, 13005.0),
                  ("10:44", 13005.0, 13012.0, 13005.0, 13011.0), ("10:45", 13011.0, 13016.0, 13011.0, 13015.5)])
    span(df, day, "10:46", "16:59", 13015.5)
    return df, day


def test_s6_first_hour_range_buys_a_gap_on_the_midpoint_when_the_daily_is_bullish():
    df, day = s6_tape()
    tr = only(run_one(df, day, ("S6",)))
    assert (tr.setup, tr.side, tr.reason) == ("S6", 1, "target")
    assert tr.entry == 13004.5            # a quarter into the gap 13,000.5 to 13,006 lying on the range midpoint
    assert tr.stop == 12999.25
    assert tr.t1 == 13015.0               # the first hour's high
    assert tr.f_fh_grade == 0.5 and tr.bias == 1 and tr.t_signal == 642


def test_s6_needs_a_daily_read():
    df, day = s6_tape(bias=False)
    assert not len(run_one(df, day, ("S6",)).signals)


# ---------------------------------------------------------------- S21 inside a graded daily array
def s21_tape(with_array=True):
    day = "2021-10-20"
    df = tape(day)
    if with_array:
        daily_gap(df, day, up=True)                      # daily gap 12,900 to 13,000; eighths every 12.5
    put(df, day, [("09:35", P, P, 12998.0, 12999.0), ("09:36", 12999.0, P, 12999.0, P),
                  ("09:40", P, 13000.5, 12999.5, P), ("09:41", P, P, 12990.0, 12990.5),
                  ("09:42", 12990.5, 12993.0, 12988.0, 12989.0), ("09:43", 12989.0, 12995.5, 12989.0, 12994.0),
                  ("09:44", 12994.0, 12994.0, 12980.0, 12981.0)])
    span(df, day, "09:45", "16:59", 12981.0)
    return df, day


def test_s21_sells_a_gap_on_an_octant_in_the_upper_half_of_the_daily_array():
    df, day = s21_tape()
    tr = only(run_one(df, day, ("S21",)))
    assert (tr.setup, tr.side) == ("S21", -1)
    assert tr.entry == 12994.75 and tr.stop == 13000.75
    assert tr.t1 == 12987.5               # the first octant at least one stop away
    assert tr.t2 == 12900.0               # the array's far edge
    assert tr.hit_t1 and tr.reason == "flat" and tr.f_octant == 8
    assert tr.R_gross == pytest.approx(0.5 * 7.25 / 6 + 0.5 * 13.5 / 6)


def test_s21_needs_a_daily_array():
    df, day = s21_tape(with_array=False)
    assert not len(run_one(df, day, ("S21",)).signals)


# ---------------------------------------------------------------- S23 macro trap
def s23_tape(in_macro=True):
    day = "2021-10-20"
    df = tape(day)
    daily_gap(df, day, up=False)                         # bearish daily gap: the draw is down
    span(df, day, "18:00", "04:57", 13015.0)
    put(df, day, [("04:58", 13015.0, 13015.0, 13011.0, 13012.0), ("04:59", 13012.0, 13012.0, 13004.0, 13005.0),
                  ("05:00", 13005.0, 13007.0, P, P),             # a 1-minute gap down, 13,007 to 13,011, left overnight
                  ("07:30", P, 13006.0, P, 13005.0), ("07:31", 13005.0, 13005.0, P, P),      # the pre-market high
                  ("08:00", P, P, 12990.0, P)])                                              # and its low
    hhmm = "09:5" if in_macro else "09:3"
    put(df, day, [(hhmm + "5", P, 13008.0, P, 13007.5), (hhmm + "6", 13007.5, 13010.0, 13007.0, 13008.0),
                  (hhmm + "7", 13008.0, 13008.0, 12995.0, 12996.0), (hhmm + "8", 12996.0, 12996.0, 12989.0, 12989.5)])
    span(df, day, hhmm + "9", "16:59", 12989.5)
    return df, day


def test_s23_macro_trap_sells_the_midpoint_of_the_gap_the_run_reached():
    df, day = s23_tape()
    tr = only(run_one(df, day, ("S23",)))
    assert (tr.setup, tr.side, tr.reason) == ("S23", -1, "target")
    assert tr.entry == 13009.0            # the midpoint of the gap 13,007 to 13,011
    assert tr.stop == 13011.75            # beyond the gap, widened to the minimum stop
    assert tr.t1 == 12990.0 and tr.f_purged == "pm_high" and tr.t_signal == 595


def test_s23_only_inside_a_macro():
    df, day = s23_tape(in_macro=False)
    assert not len(run_one(df, day, ("S23",)).signals)


# ---------------------------------------------------------------- S18 last hour
def s18_tape(both_sides=False):
    day = "2021-10-20"
    df = tape(day)
    put(df, day, [("11:00", P, 13010.0, P, P), ("12:00", P, 13010.5, P, P),          # relative equal highs, untouched
                  ("15:10", P, 13002.0, P, 13001.0), ("15:11", 13001.0, 13001.0, P, P),
                  ("15:16", P, 13000.5, 12999.5, P), ("15:17", P, 13005.0, P, 13004.5),
                  ("15:18", 13004.5, 13006.0, 13003.0, 13005.5), ("15:19", 13005.5, 13005.5, 13002.0, 13003.0),
                  ("15:20", 13003.0, 13009.0, 13003.0, 13008.5), ("15:21", 13008.5, 13011.0, 13008.5, 13010.75)])
    if both_sides:
        put(df, day, [("13:00", P, P, 12990.0, P), ("14:00", P, P, 12990.5, P)])    # and equal lows: no clear side
    span(df, day, "15:22", "16:59", 13010.75)
    return df, day


def test_s18_last_hour_runs_to_the_smooth_pool():
    df, day = s18_tape()
    tr = only(run_one(df, day, ("S18",)))
    assert (tr.setup, tr.side, tr.reason) == ("S18", 1, "target")
    assert tr.entry == 13002.25 and tr.stop == 12999.25
    assert tr.t1 == 13010.5               # the higher of the two equal highs
    assert 915 <= tr.t_signal <= 945


def test_s18_stands_aside_when_both_sides_are_smooth():
    df, day = s18_tape(both_sides=True)
    assert not len(run_one(df, day, ("S18",)).signals)


# ---------------------------------------------------------------- S15 short near the all-time high
def s15_tape(back=380):
    day = "2021-10-20"
    df = tape(day, back=back, px=12900.0)
    for j, d in enumerate(sessions_before(day, 8)):      # eight rising sessions up to 13,000: a year's high
        span(df, d, "18:00", "16:59", 12930.0 + 10 * j)
    span(df, day, "18:00", "16:59", P)
    put(df, day, [("03:00", P, P, 12985.0, 12990.0), ("03:01", 12990.0, P, 12990.0, P),     # the overnight low
                  ("09:35", P, 13008.0, P, 13007.0),                                         # the run above the old high
                  ("09:36", 13007.0, 13007.5, 13007.0, 13007.0), ("09:37", 13007.0, 13007.0, 13005.0, 13006.0),
                  ("09:38", 13006.0, 13007.0, 13006.0, 13007.0), ("09:39", 13007.0, 13007.5, 13006.5, 13007.0),
                  ("09:40", 13007.0, 13007.0, 12998.0, 12998.5), ("09:41", 12998.5, 13001.0, 12996.0, 12997.0),
                  ("09:42", 12997.0, 13003.5, 12997.0, 13002.0), ("09:43", 13002.0, 13002.0, 12990.0, 12991.0),
                  ("09:44", 12991.0, 12991.0, 12984.0, 12984.5)])
    span(df, day, "09:45", "16:59", 12984.5)
    return df, day


def test_s15_short_near_the_old_high_with_the_stop_above_the_day_high():
    df, day = s15_tape()
    tr = only(run_one(df, day, ("S15",)))
    assert (tr.setup, tr.side, tr.reason) == ("S15", -1, "target")
    assert tr.entry == 13002.5            # a quarter into the first gap down after the run, 13,001 to 13,006.5
    assert tr.stop == 13008.25            # above the day's high, not candle one
    assert tr.t1 == 12985.0 and tr.f_up_days == 7 and tr.f_above_old_high


def test_s15_needs_a_year_of_history_for_the_old_high():
    df, day = s15_tape(back=150)
    assert not len(run_one(df, day, ("S15",)).signals)


# ---------------------------------------------------------------- the whole model
@pytest.fixture(scope="module")
def synth_frame():
    from tests.test_model2026 import synth
    return synth()


def test_v03_runs_every_setup_and_strict_enforces_every_gate(synth_frame):
    assert model_config("v0.3").setups == ALL_SETUPS and len(ALL_SETUPS) == 14
    b = Bars(synth_frame)
    study = Engine(b, model_config("v0.3", study=True)).run().trades
    assert {"S1", "S5", "S11", "S20"} <= set(study.setup) and len(set(study.setup)) >= 8
    for g in GATES:
        assert f"g_{g}" in study.columns
    assert (((study["entry"] - study["stop"]) * study["side"]) > 0).all()
    assert set(study["reason"]) <= {"stop", "be_stop", "target", "target2", "time_test", "flat", "parent"}
    strict = Engine(b, model_config("v0.3s")).run().trades
    for g in GATES:
        if g != "L04_side" and len(strict):
            assert strict[f"g_{g}"].all(), g
    assert len(strict) < len(study)


def test_no_lookahead_with_every_setup(synth_frame):
    """Cutting the tape mid-session must not change anything any of the fourteen setups did before the cut."""
    cfg = model_config("v0.3", study=True)
    full = Engine(Bars(synth_frame), cfg).run()
    for frac, hh, mm in ((0.4, 10, 47), (0.6, 13, 5), (0.8, 15, 31)):
        cut_day = full.days["date"].iloc[int(len(full.days) * frac)]
        cut = pd.Timestamp(cut_day, tz=NY) + pd.Timedelta(hours=hh, minutes=mm)
        part = Engine(Bars(synth_frame[synth_frame.index <= cut]), cfg).run()
        tcut = hh * 60 + mm
        cols = ["date", "t", "setup", "side", "placed", "blocked_by"]
        f = full.signals[(full.signals["date"] < cut_day) | ((full.signals["date"] == cut_day) & (full.signals["t"] < tcut))]
        q = part.signals[(part.signals["date"] < cut_day) | ((part.signals["date"] == cut_day) & (part.signals["t"] < tcut))]
        pd.testing.assert_frame_equal(f[cols].reset_index(drop=True), q[cols].reset_index(drop=True))
        ft = full.trades[full.trades["date"] < cut_day].reset_index(drop=True)
        qt = part.trades[part.trades["date"] < cut_day].reset_index(drop=True)
        assert set(qt.columns) <= set(ft.columns)        # the full run only adds feature columns of later trades
        pd.testing.assert_frame_equal(ft[list(qt.columns)], qt)
