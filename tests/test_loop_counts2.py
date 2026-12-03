"""Cycle 68 (`runs/loop/counts2.py`): counts of three ICT numbers against mechanical baselines. Synthetic bars only."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import counts2 as C  # noqa: E402
import fut_hist as FH  # noqa: E402


def _blocks(rows):
    """rows = five (h, l, c) triples, each relative to the close before the block; the window extremes equal the block's."""
    return np.array([[(h, l, c, h, l) for h, l, c in rows]], float)


def test_tuesday_low_of_an_up_week_is_found_and_the_shuffle_removes_only_the_order():
    # Monday flat, Tuesday dips 5 and closes up 1, then three days up 2 each: an up week whose low is Tuesday's
    blk = _blocks([(0.5, -0.5, 0.0), (1.0, -5.0, 1.0), (2.0, -0.2, 2.0), (2.0, -0.2, 2.0), (2.0, -0.2, 2.0)])
    ind = C.indicators(blk)
    assert ind["up"][0] == 1 and ind["origin"][0, 0].tolist() == [0, 1, 0, 0, 0] and ind["either"][0, 0].tolist() == [0, 1, 0, 0, 1]
    # the dip day makes the low unless enough up days stand before it to lift its low above the first block's
    share = ind["origin"][0, :, 1].mean()
    assert 0.0 < share < 1.0 and ind["origin"][0].sum(axis=1).min() >= 1          # some block always makes the low
    a, b, days = C.weekly({"X": blk}, "origin", 1)
    assert a[0] == 1.0 and b[0] == pytest.approx(share) and days[0].tolist() == [0, 1, 0, 0, 0]


def test_a_down_week_reads_the_high_and_a_flat_week_is_left_out():
    blk = _blocks([(0.2, -1.0, -1.0), (3.0, -0.5, -0.5), (0.2, -2.0, -2.0), (0.2, -2.0, -2.0), (0.2, -2.0, -2.0)])
    ind = C.indicators(blk)
    assert ind["up"][0] == -1 and ind["origin"][0, 0].tolist() == [0, 1, 0, 0, 0]  # Tuesday's high (2.0 over the start) is the week's high
    flat = _blocks([(1, -1, 0)] * 5)
    a, b, _ = C.weekly({"X": flat}, "origin", 1)
    assert np.isnan(a[0]) and np.isnan(b[0])


def test_thursday_needs_the_low_inside_its_0700_1059_window():
    rows = [(0.2, -1.0, -1.0), (0.2, -1.0, -1.0), (0.2, -1.0, -1.0), (0.2, -4.0, -1.0), (2.0, -0.5, 1.0)]     # down week, low on Thursday
    blk = _blocks(rows)
    assert C.indicators(blk)["end_ny"][0, 0, 3] == 1
    blk[0, 3, 4] = -1.5                                                # Thursday's window low is not the day's low: made outside 07:00-10:59
    assert C.indicators(blk)["end_ny"][0, 0, 3] == 0
    blk[0, 2, 4] = np.nan                                              # a session with no window bar: the market-week is left out of H only
    assert np.isnan(C.weekly({"X": blk}, "end_ny", 3)[0][0]) and not np.isnan(C.weekly({"X": blk}, "origin", 1)[0][0])


def test_the_shuffled_share_of_identical_days_is_what_a_walk_of_equal_steps_gives():
    blk = _blocks([(1.0, -0.1, 1.0)] * 5)                               # five equal up days: the low is always the first block's
    ind = C.indicators(blk)
    assert ind["origin"][0, :, 0].mean() == 1.0 and ind["origin"][0, :, 1].mean() == 0.0


def _bars(days, base=3000.0, adj=1000.0):
    idx = pd.date_range(days[0] + " 18:00", days[1] + " 16:14", freq="1min", tz=FH.NY)
    mod = np.asarray(idx.hour * 60 + idx.minute)
    idx = idx[((mod >= 1080) | (mod <= 974)) & (idx.dayofweek != 5)]
    idx = idx[~((idx.dayofweek == 4) & (np.asarray(idx.hour * 60 + idx.minute) >= 1080))]
    px = np.full(len(idx), base)
    return pd.DataFrame({"open": px, "high": px + 0.25, "low": px - 0.25, "close": px, "adj": adj}, index=idx)


def test_weeks_are_five_full_sessions_and_blocks_are_differences_from_the_close_before():
    df = _bars(("2019-03-03", "2019-03-15"))
    tue = df.index.tz_localize(None).normalize() == pd.Timestamp("2019-03-12")
    reg = (np.asarray(df.index.hour * 60 + df.index.minute) >= 600)
    df = df[~(tue & reg)]                                               # the second week's Tuesday stops at 10:00: not a full session
    S = C.fut_sessions("late", {s: df for s in FH.SYMS})
    mondays, blocks = C.weeks(S, C.MIN_REG)
    # the first session (Monday 2019-03-04) has no close before it, so the first week cannot start; the second week is thin
    assert len(mondays) == 0
    df = _bars(("2019-02-28", "2019-03-08"))
    S = C.fut_sessions("late", {s: df for s in FH.SYMS})
    mondays, blocks = C.weeks(S, C.MIN_REG)
    assert [str(pd.Timestamp(m).date()) for m in mondays] == ["2019-03-04"]
    assert blocks["ES"].shape == (1, 5, 5) and blocks["ES"][0, :, 0].tolist() == [0.25] * 5 and blocks["ES"][0, :, 2].tolist() == [0.0] * 5


def test_the_two_fomc_windows_are_1400_to_1429_and_1430_to_1514_in_bp_of_the_traded_price():
    df = _bars(("2019-03-19", "2019-03-20"))
    t = lambda hm: pd.Timestamp("2019-03-20 " + hm, tz=FH.NY)          # noqa: E731
    df.loc[t("14:00"):t("14:29"), ["open", "high", "low", "close"]] += np.linspace(0, 10, 30)[:, None]
    df.loc[t("14:30"):, ["open", "high", "low", "close"]] += 10.0
    df.loc[t("14:31"):t("15:14"), ["close"]] -= 4.0
    df.loc[t("14:00"), "open"] = 3000.0
    tw = C.two_windows({s: df for s in FH.SYMS})
    r = tw.loc[np.datetime64("2019-03-20")]
    assert r["w1"] == pytest.approx(10.0 / 2000.0 * 1e4) and r["w2"] == pytest.approx(-4.0 / 2010.0 * 1e4)


def test_the_claim_dates_are_the_press_conference_days():
    claim, every = C.fomc_dates()
    assert len(claim) == 35 and pd.Timestamp("2013-03-20") in claim and pd.Timestamp("2013-05-01") not in claim
    assert pd.Timestamp("2020-03-15") not in claim and set(claim) <= set(every)
