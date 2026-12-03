"""Cycle 66 (`runs/loop/tgif.py`): the TGIF session hold. The side and the date are fixed from bars before the entry; every
percent is of the traded price; the early close comes from the calendar."""
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import fut_hist as FH  # noqa: E402
import gates as G  # noqa: E402
import tgif as T  # noqa: E402

ADJ = 1000.0


def _week(start="2019-03-03 18:00", end="2019-03-08 16:14", step=0.01, after=0.0, base=3000.0):
    """One week of 1m bars 18:00-16:14, rising `step` a minute up to Friday 13:29; from 13:30 Friday the price moves `after`
    in a straight line to 15:59."""
    idx = pd.date_range(start, end, freq="1min", tz=FH.NY)
    mod = np.asarray(idx.hour * 60 + idx.minute)
    idx = idx[(mod >= 1080) | (mod <= 974)]
    px = base + np.arange(len(idx)) * step
    fri = pd.Timestamp(end[:10] + " 13:30", tz=FH.NY)
    late = np.asarray(idx >= fri)
    k = np.flatnonzero(late)
    px[late] = px[k[0] - 1] + after * (np.arange(len(k)) + 1) / len(k)
    df = pd.DataFrame({"open": px, "high": px + 0.001, "low": px - 0.001, "close": px, "adj": ADJ}, index=idx)
    df.loc[idx[k[0]], "open"] = px[k[0] - 1]                       # the entry bar opens where 13:29 closed
    return df


def _bars(**kw):
    return {s: _week(**kw) for s in FH.SYMS}


def _real(out, typ="tgif", sym="ES"):
    x = out[sym]
    return x[(x["type"] == typ) & (x["ctrl"] == 0)]


@pytest.mark.parametrize("d, want", [("2019-11-29", True), ("2012-11-23", True), ("2020-12-24", True), ("2019-07-03", True),
                                     ("2021-07-02", False), ("2019-03-08", False), ("2020-11-27", True), ("2022-12-23", False)])
def test_early_close_is_a_calendar_rule(d, want):
    assert T.early_close(dt.date.fromisoformat(d)) is want


def test_a_week_at_its_high_is_sold_at_1330_and_every_percent_is_of_the_traded_price():
    bars = _bars(after=-5.0)
    out = T.build("late", bars, quiet=True)
    r = _real(out)
    assert len(r) == 1
    r = r.iloc[0]
    assert r["dir"] == -1 and r["mod"] == 810 and r["date"] == pd.Timestamp("2019-03-08")
    traded = r["entry"] - ADJ
    risk = 0.005 * traded                                          # 0.50% of what was paid, not of the adjusted price
    fall = r["entry"] - bars["ES"].loc[pd.Timestamp("2019-03-08 15:59", tz=FH.NY), "close"]     # flat at the 15:59 close
    assert fall > 3 and r["r_a"] == pytest.approx(fall / risk, rel=1e-9) and r["exit_a"] == 0
    assert r["cost_a"] == pytest.approx(10.0 / (50.0 * risk), rel=1e-9)
    assert r["risk_a_pct"] == 0.5 and r["top"] > r["entry"] - 0.01 and r["bottom"] == pytest.approx(3000.0 - 0.001)
    assert _real(out, sym="NQ").iloc[0]["cost_a"] == pytest.approx(10.0 / (20.0 * risk), rel=1e-9)


def test_the_stop_is_half_a_percent_of_the_traded_entry():
    out = T.build("late", _bars(after=+12.0), quiet=True)          # 0.5% of about 2,075 traded is about 10.4 points
    r = _real(out).iloc[0]
    assert r["r_a"] == pytest.approx(-1.0, abs=1e-3) and r["exit_a"] == -1 and r["r_c"] < -1.0   # a bar that opens beyond the stop fills at its open


def test_nothing_after_the_entry_changes_the_date_the_side_or_the_levels():
    a, b = T.build("late", _bars(after=-5.0), quiet=True), T.build("late", _bars(after=+40.0), quiet=True)
    for s in FH.SYMS:
        for k in ("zid", "ctrl", "type", "dir", "ts", "date", "top", "bottom", "entry", "height_pct", "pos", "cost_a"):
            assert a[s][k].equals(b[s][k]), k
        assert not a[s]["r_a"].equals(b[s]["r_a"])


def test_the_placebo_is_the_same_rule_on_thursday():
    out = T.build("late", _bars(after=-5.0), quiet=True)
    r = _real(out, "tgif_thu")
    assert len(r) == 1 and r.iloc[0]["date"] == pd.Timestamp("2019-03-07") and r.iloc[0]["dir"] == -1 and r.iloc[0]["mod"] == 810


def test_the_friday_after_thanksgiving_is_out_by_the_calendar_even_with_a_full_session_of_bars():
    out = T.build("late", _bars(start="2019-11-24 18:00", end="2019-11-29 16:14", after=-5.0), quiet=True)
    assert len(_real(out)) == 0                                     # Thursday is a holiday, Friday an early close


def test_a_week_in_the_middle_of_its_range_is_not_traded():
    bars = _bars(after=-5.0)
    for s in bars:                                                  # a spike on Monday puts Friday 13:29 in the middle of the range
        i = bars[s].index[600]
        bars[s].loc[i, "high"] = bars[s]["close"].max() * 1.02
    assert len(_real(T.build("late", bars, quiet=True))) == 0


def test_the_d88_span_is_one_range_over_both_choose_periods():
    assert G.CHOOSE_D88 == ("2010-09-01", "2022-12-31") and G.PERIODS["discovery"] == ("2019-01-01", "2022-12-31")
