"""Profit lane L1 (leveraged-fund rebalancing on single stocks): the rule on made-up tables, the fund-name parser,
and the seal. No real price is read."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "profit"))
import letf_data as LD  # noqa: E402
import letf_rules as LR  # noqa: E402

IDX = pd.to_datetime(["2024-03-01", "2024-03-04"])


def frame(rows, cols=("A", "B", "C")):
    return pd.DataFrame(rows, index=IDX[:len(rows)], columns=list(cols), dtype=float)


def test_gear_is_l_times_l_minus_one():
    assert LD.gear(2.0) == 2.0 and LD.gear(-1.0) == 2.0 and LD.gear(-2.0) == 6.0 and LD.gear(3.0) == 6.0


def test_parse_names():
    listed = {"TSLA", "NVDA", "COIN", "BE", "T"}
    assert LD.parse("TSLL", "Direxion Shares ETF Trust Direxion Daily TSLA Bull 2X ETF", listed) == ("TSLA", 2.0)
    assert LD.parse("TSLS", "Direxion Shares ETF Trust Direxion Daily TSLA Bear 1X ETF", listed) == ("TSLA", -1.0)
    assert LD.parse("NVDS", "Investment Managers Series Trust II Tradr 1.5X Short NVDA Daily ETF", listed) == ("NVDA", -1.5)
    assert LD.parse("COIA", "ProShares Ultra COIN", listed) == ("COIN", 2.0)
    assert LD.parse("TSLZ2", "ProShares UltraShort TSLA", listed) == ("TSLA", -2.0)
    assert LD.parse("TSLT", "T-REX 2X Long Tesla Daily Target ETF", listed) == ("TSLA", 2.0)      # by hand
    assert LD.parse("MSTU", "T-Rex 2X Long COIN Daily Target ETF", listed) == ("COIN", 2.0)       # the T of T-Rex is not AT&T
    assert LD.parse("SOXL", "Direxion Daily Semiconductor Bull 3X Shares", listed) is None        # an index fund
    assert LD.parse("TSLY", "YieldMax TSLA Option Income Strategy ETF", listed) is None


def test_events_line_and_slots():
    rho = frame([[0.5, 0.5, 0.01], [0.5, 0.5, 0.5]])
    sig = frame([[0.02, -0.004, 0.10], [0.03, 0.05, -0.04]])
    one = frame([[1, 1, 1], [1, 1, 1]])
    ev = LR.events(rho, sig, one, one, one, theta=0.005, slots=2)
    assert ev.loc[IDX[0]].tolist() == [True, False, False]          # 1.0%, 0.2%, 0.1% of volume against a 0.5% line
    assert ev.loc[IDX[1]].tolist() == [False, True, True]           # three clear the line; the two largest are kept
    gone = one.copy()
    gone.iloc[1, 1] = np.nan                                        # no next open: not an event, the next one steps in
    assert LR.events(rho, sig, one, one, gone, theta=0.005, slots=2).loc[IDX[1]].tolist() == [True, False, True]


def test_control_is_big_move_low_pressure():
    rho = frame([[0.5, 0.01, 0.01]])
    sig = frame([[0.05, 0.05, 0.01]])
    one = frame([[1, 1, 1]])
    assert LR.control(rho, sig, one, one, one, theta=0.005).iloc[0].tolist() == [False, True, False]


def test_legs_signs_and_costs():
    ev = frame([[1, 1, 0]]).astype(bool)
    sig = frame([[0.04, -0.04, 0.04]])
    entry, close, nxt = frame([[100, 100, 100]]), frame([[101, 101, 101]]), frame([[100.5, 100.5, 100.5]])
    wide = frame([[0, 1, 0]]).astype(bool)
    lg = LR.legs(ev, sig, entry, close, nxt, wide)
    assert lg["m_gross"].iloc[0, 0] == pytest.approx(0.01) and lg["m_gross"].iloc[0, 1] == pytest.approx(-0.01)
    back = 100.5 / 101 - 1
    assert lg["f_gross"].iloc[0, 0] == pytest.approx(-back) and lg["f_gross"].iloc[0, 1] == pytest.approx(back)
    assert np.isnan(lg["m_gross"].iloc[0, 2]) and np.isnan(lg["f_net"].iloc[0, 2])
    assert lg["m_net"].iloc[0, 0] == pytest.approx(0.01 - 3e-4)     # 2 bp spread + 1 bp closing auction
    assert lg["m_net"].iloc[0, 1] == pytest.approx(-0.01 - 6e-4)    # the wide name: 5 bp + 1 bp
    assert lg["f_net"].iloc[0, 0] == pytest.approx(-back - 4e-4)    # two auctions + a night's borrow (short after an up move)
    assert lg["f_net"].iloc[0, 1] == pytest.approx(back - 2e-4)     # long overnight: no borrow
    twice = LR.legs(ev, sig, entry, close, nxt, wide, mult=2.0)
    assert twice["m_net"].iloc[0, 0] == pytest.approx(0.01 - 6e-4)
    assert LR.daily(lg["m_gross"]).iloc[0] == pytest.approx(0.0)    # +1% and -1%, a fifth of the book each


def test_daily_is_a_fifth_per_event_and_zero_when_idle():
    x = frame([[0.01, np.nan, np.nan], [np.nan, np.nan, np.nan]])
    d = LR.daily(x)
    assert d.iloc[0] == pytest.approx(0.002) and d.iloc[1] == 0.0


def test_guard_refuses_sealed_dates():
    ok = pd.DataFrame({"x": [1.0]}, index=pd.to_datetime(["2025-12-31"]))
    assert LD.guard(ok) is ok
    with pytest.raises(LD.Sealed):
        LD.guard(pd.DataFrame({"x": [1.0]}, index=pd.to_datetime(["2026-01-02"])))


def test_trailing_uses_only_earlier_days():
    cal = pd.bdate_range("2024-01-01", periods=10)
    x = pd.Series(np.arange(10.0), index=cal)
    t = LD.trailing(x, cal)
    assert t.iloc[:5].isna().all() and t.iloc[5] == 2.0 and t.iloc[9] == 4.0    # median of days 0..4, then 0..8
