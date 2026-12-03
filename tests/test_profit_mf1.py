"""Profit lane MF1: the builder's pure functions on synthetic series (no real NAV is read)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "profit"))
import mf_trend as MT  # noqa: E402

CAL = pd.bdate_range("2010-01-04", periods=400)
SPAN = (("2010-01-01", "2012-01-01"),)


def test_accrual_fund_spreads_the_monthly_dividend():
    nav = pd.Series(10.0, index=CAL)
    div = pd.Series(0.0, index=CAL)
    pay = list(range(20, 400, 21))
    div.iloc[pay] = 0.05
    r, kind, n_sp, n_bad = MT.fund_return(nav, div, CAL)
    assert kind == "accrual" and n_sp == 0 and n_bad == 0
    assert abs(r.iloc[21:42].sum() - 0.005) < 1e-12                 # one month's dividend, spread over its 21 days
    assert r.iloc[21:42].max() - r.iloc[21:42].min() < 1e-12


def test_drop_fund_adds_the_distribution_on_its_date():
    nav = pd.Series(10.0, index=CAL)
    div = pd.Series(0.0, index=CAL)
    for i in range(60, 400, 63):
        nav.iloc[i:] -= 0.1
        div.iloc[i] = 0.1
    r, kind, *_ = MT.fund_return(nav, div, CAL)
    assert kind == "drop" and abs(r.dropna()).max() < 1e-12


def test_special_distribution_is_not_spread():
    nav = pd.Series(10.0, index=CAL)
    div = pd.Series(0.0, index=CAL)
    div.iloc[list(range(20, 400, 21))] = 0.05
    div.iloc[230] = 0.50                                            # a capital gain: ten times the usual
    nav.iloc[230:] -= 0.50
    r, kind, n_sp, _ = MT.fund_return(nav, div, CAL)
    assert kind == "accrual" and n_sp == 1 and abs(r.iloc[230] - 0.05 / 21 / 10) < 1e-4


def test_bad_print_is_removed():
    nav = pd.Series(10.0, index=CAL)
    nav.iloc[100] = 11.0
    x, n = MT.clean_nav(nav)
    assert n == 1 and CAL[100] not in x.index


def test_no_look_ahead_and_hold_rule():
    ret = pd.DataFrame({"A": np.zeros(len(CAL))}, index=CAL)
    k = 150
    ret.iloc[k, 0] = 0.05                                           # NAV(k) jumps; published the evening of day k
    rf = pd.Series(0.0, index=CAL)
    w = MT.wants(ret, rf, 5)
    assert not w.iloc[k, 0] and w.iloc[k + 1:k + 6, 0].all() and not w.iloc[k + 6, 0]
    lv = MT.live(ret)
    pos, trips = MT.positions(w, lv, SPAN, 30, 30)
    assert pos.iloc[k, 0] == 0 and pos.iloc[k + 1, 0] == 1          # bought at NAV(k+1), the first order after the jump is known
    bk = MT.book(pos, lv, ret, {"G": ["A"]})
    assert bk["ALL"].iloc[k] == 0 and bk["ALL"].iloc[k + 1] == 0    # the jump itself is never earned
    j, bi, si, sig = trips[0]
    assert sig and (CAL[si] - CAL[bi]).days > 30                    # signal off after five days, sold only after 30
    assert pos.iloc[si, 0] == 0 and pos.iloc[si - 1, 0] == 1
    pos0, trips0 = MT.positions(w, lv, SPAN, 0, 0)
    assert trips0[0][2] - trips0[0][1] == 5


def test_rebuy_block():
    ret = pd.DataFrame({"A": np.zeros(len(CAL))}, index=CAL)
    ret.iloc[100, 0], ret.iloc[130, 0] = 0.05, 0.05                 # second signal a week after the first sale
    rf = pd.Series(0.0, index=CAL)
    w, lv = MT.wants(ret, rf, 5), MT.live(ret)
    _, t30 = MT.positions(w, lv, SPAN, 30, 30)
    _, t0 = MT.positions(w, lv, SPAN, 30, 0)
    assert len(t0) == 2 and len(t30) == 1                           # the block keeps the fund out of the second signal
    fee = MT.fee_frame(t30, CAL, ["A"], 0.01, 90)
    assert abs(fee.to_numpy().sum() - 0.01) < 1e-12
