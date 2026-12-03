"""Cycle 67 (`runs/loop/orgh.py`): the opening range gap half by 10:00. The date, the side and the levels are fixed at the
09:30 open; every percent is of the traded price; the settlement is the last full session's close at or before 16:14."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import fut_hist as FH  # noqa: E402
import fut_power5 as P5  # noqa: E402
import orgh as O  # noqa: E402
import tgif as TG  # noqa: E402

ADJ = 1000.0


def _frame(gap=10.0, step=0.0, start="2019-03-04 18:00", end="2019-03-06 16:14", day="2019-03-06", base=3000.0, spike=None):
    """1m bars 18:00-16:14, flat at `base` (traded base - ADJ) until `day` 09:30, which opens `gap` higher; from then the
    close moves `step` a minute. spike = (minutes after 09:30, high add, low add)."""
    idx = pd.date_range(start, end, freq="1min", tz=FH.NY)
    mod = np.asarray(idx.hour * 60 + idx.minute)
    idx = idx[(mod >= 1080) | (mod <= 974)]
    px = np.full(len(idx), base)
    k = np.flatnonzero(np.asarray(idx >= pd.Timestamp(day + " 09:30", tz=FH.NY)))
    px[k] = base + gap + step * (np.arange(len(k)) + 1)
    df = pd.DataFrame({"open": px, "high": px + 0.001, "low": px - 0.001, "close": px, "adj": ADJ}, index=idx)
    df.loc[idx[k[0]], "open"] = base + gap                           # the 09:30 bar opens at the gap
    df.loc[idx[k[1:]], "open"] = px[k[:-1]]
    if spike:
        i = idx[k[spike[0]]]
        df.loc[i, "high"] += spike[1]
        df.loc[i, "low"] -= spike[2]
    return df


def _bars(**kw):
    return {s: _frame(**kw) for s in FH.SYMS}


def _real(out, typ="org_half", sym="ES", ctrl=0):
    x = out[sym]
    return x[(x["type"] == typ) & (x["ctrl"] == ctrl)]


def test_a_premium_gap_is_sold_at_the_0930_open_to_mid_gap_and_every_percent_is_of_the_traded_price():
    out = O.build("late", _bars(gap=10.0, step=-0.5), quiet=True)     # 10 points = 0.50% of 2,010 traded (0.33% of the adjusted price)
    r = _real(out)
    assert len(r) == 1
    r = r.iloc[0]
    traded = 3010.0 - ADJ
    risk = 0.005 * traded
    assert r["dir"] == -1 and r["mod"] == 570 and r["date"] == pd.Timestamp("2019-03-06") and r["entry"] == 3010.0
    assert r["exit_a"] == 1 and r["r_a"] == pytest.approx(5.0 / risk, rel=1e-9)           # out at mid-gap, 5 points lower
    assert r["bars_a"] == 9                                                              # the 09:39 bar closes 5 lower
    assert r["cost_a"] == pytest.approx(10.0 / (50.0 * risk), rel=1e-9) and r["risk_a_pct"] == 0.5
    assert r["height_pct"] == pytest.approx(10.0 / traded * 100) and r["top"] == 3010.0 and r["bottom"] == 3000.0
    assert _real(out, sym="NQ").iloc[0]["cost_a"] == pytest.approx(10.0 / (20.0 * risk), rel=1e-9)


def test_the_size_filter_is_a_percent_of_the_traded_open_not_of_the_adjusted_one():
    out = O.build("late", _bars(gap=-4.5, step=0.0), quiet=True)      # 4.5 / 1,995.5 = 0.2255% traded; 0.15% of the adjusted price
    assert len(_real(out)) == 1 and _real(out).iloc[0]["dir"] == 1 and len(_real(out, "org_small")) == 0
    out = O.build("late", _bars(gap=-3.0, step=0.0), quiet=True)      # 0.15% traded: the placebo's size
    assert len(_real(out)) == 0 and len(_real(out, "org_small")) == 1
    out = O.build("late", _bars(gap=-0.5, step=0.0), quiet=True)      # 0.025%: neither
    assert len(_real(out)) == 0 and len(_real(out, "org_small")) == 0


def test_without_mid_gap_the_trade_is_flat_at_the_0959_close():
    bars = _bars(gap=10.0, step=+0.1)
    r = _real(O.build("late", bars, quiet=True)).iloc[0]
    c = bars["ES"].loc[pd.Timestamp("2019-03-06 09:59", tz=FH.NY), "close"]
    assert r["exit_a"] == 0 and r["bars_a"] == 29 and r["r_a"] == pytest.approx(-(c - 3010.0) / (0.005 * 2010.0), rel=1e-9)
    assert r["r_c"] == pytest.approx(r["r_a"]) and r["r_b"] == pytest.approx(r["r_a"])


def test_the_entry_bar_can_fill_the_target_and_the_stop_goes_first_in_a_shared_bar():
    r = _real(O.build("late", _bars(gap=10.0, step=0.0, spike=(0, 0.0, 6.0)), quiet=True)).iloc[0]
    assert r["exit_a"] == 1 and r["bars_a"] == 0                                         # the 09:30 bar's low reaches mid-gap
    r = _real(O.build("late", _bars(gap=10.0, step=0.0, spike=(3, 11.0, 6.0)), quiet=True)).iloc[0]
    assert r["exit_a"] == -1 and r["r_a"] == pytest.approx(-1.0) and r["bars_a"] == 3    # 0.5% of 2,010 = 10.05 points


def test_nothing_after_the_entry_changes_the_date_the_side_or_the_levels():
    a, b = O.build("late", _bars(gap=10.0, step=-0.5), quiet=True), O.build("late", _bars(gap=10.0, step=+2.0), quiet=True)
    for s in FH.SYMS:
        for k in ("zid", "ctrl", "type", "dir", "ts", "date", "top", "bottom", "entry", "height_pct", "gap_pct", "cost_a"):
            assert a[s][k].equals(b[s][k]), k
        assert not a[s]["r_a"].equals(b[s]["r_a"])


def test_the_settlement_is_the_last_full_session_before_the_entry_day():
    # Friday 2019-03-01 is full; Monday's gap is against Friday's close. A thin Tuesday (no bars after 10:30) is not a session.
    bars = _bars(gap=10.0, step=0.0, start="2019-02-28 18:00", end="2019-03-06 16:14", day="2019-03-04")
    for s in bars:
        df = bars[s]
        mod = np.asarray(df.index.hour * 60 + df.index.minute)
        thin = (df.index.date == pd.Timestamp("2019-03-05").date()) & (mod > 630) & (mod <= 974)
        df = df[~thin].copy()
        tue = np.asarray(df.index >= pd.Timestamp("2019-03-05 09:30", tz=FH.NY))
        df.loc[tue, ["open", "high", "low", "close"]] += 20.0        # Tuesday opens 20 higher and price stays there
        bars[s] = df
    out = O.build("late", bars, quiet=True)
    r = _real(out)
    assert list(r["date"]) == [pd.Timestamp("2019-03-04"), pd.Timestamp("2019-03-05"), pd.Timestamp("2019-03-06")]
    assert list(r["bottom"]) == [3000.0, 3010.0, 3010.0] and list(r["top"]) == [3010.0, 3030.0, 3030.0]   # Wednesday reads Monday's close:
    #                                                                 had the thin Tuesday counted, Wednesday's gap would be zero
    assert list(r["dir"]) == [-1, -1, -1]


def test_the_control_takes_the_mirror_on_tails_one_flip_a_date():
    bars = _bars(gap=10.0, step=-0.5)
    out = O.build("late", bars, quiet=True)
    c = pd.concat([_real(out, sym=s, ctrl=1) for s in FH.SYMS])
    assert len(c) == 3 and c["dir"].nunique() == 1 and c["zid"].nunique() == 1
    if c["dir"].iloc[0] == 1:                                         # the mirror: long from a premium gap, target 5 above the open
        assert (c["exit_a"] == 0).all() and (c["r_a"] < 0).all()
    else:
        assert c["r_a"].tolist() == pytest.approx(_real(out)["r_a"].tolist() * 3)


def test_the_power_file_and_the_builder_agree_on_the_rule():
    bars = _bars(gap=10.0, step=-0.5)
    out = O.build("late", bars, quiet=True)
    cand, note = P5.candidates("late", bars)
    sims = P5.both_sides(cand, note)
    assert len(cand) == 3 and (cand["side"] == -1).all() and cand["gap_pct"].iloc[0] == pytest.approx(_real(out).iloc[0]["height_pct"])
    risk = 0.005 * 2010.0
    assert sims["x_t"].iloc[0] == pytest.approx(_real(out).iloc[0]["r_a"] * risk / 2010.0 * 1e4) and sims["code_t"].iloc[0] == 1
    p = TG._prep(bars["ES"])
    for d in (1, -1):
        for tgt in (2.0, 50.0):
            a = P5.sim(p["o"], p["h"], p["l"], p["c"], 1000, 1400, p["o"][1000], p["o"][1000] - d * 8.0, p["o"][1000] + d * tgt, d)
            b = O.sim(p["o"], p["h"], p["l"], p["c"], 1000, 1400, p["o"][1000], p["o"][1000] - d * 8.0, p["o"][1000] + d * tgt, d)
            assert a == b[:2]


def test_the_spare_columns_carry_the_mirror_and_the_ticks_beyond_the_target():
    r = _real(O.build("late", _bars(gap=10.0, step=-0.2), quiet=True)).iloc[0]            # falls 0.2 a minute: the mirror never fills
    assert r["exit_a"] == 1 and r["f30"] == 0 and r["f60"] == pytest.approx(-(0.2 * 30) / (0.005 * 2010.0), rel=1e-6)
    assert r["f120"] == pytest.approx(0.001 / 0.25, abs=1e-6)                             # the fill bar's low is 0.001 under mid-gap
    r = _real(O.build("late", _bars(gap=10.0, step=-0.5), quiet=True)).iloc[0]            # falls 15 by 10:00: the mirror is stopped
    assert r["f30"] == -1 and r["f60"] == pytest.approx(-1.0)
    r = _real(O.build("late", _bars(gap=10.0, step=+0.3), quiet=True)).iloc[0]            # rises 9: the mirror fills at +5, the trade does not
    assert r["exit_a"] == 0 and r["f30"] == 1 and r["f60"] == pytest.approx(5.0 / (0.005 * 2010.0)) and r["f120"] == -1.0
    r = _real(O.build("late", _bars(gap=10.0, step=0.0, spike=(2, 0.0, 6.0)), quiet=True), sym="YM").iloc[0]
    assert r["exit_a"] == 1 and r["f120"] == pytest.approx(1.001)                         # YM's tick is 1 point
