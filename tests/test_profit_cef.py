"""Profit lane, closed-end fund discounts (PREREG_CEF.md): timing, eligibility, signals, the drifting book and its
costs, the hedge, and the seal, on made-up funds."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
import cef_data as CD  # noqa: E402
import cef_discount as CF  # noqa: E402
import daily_data as DD  # noqa: E402


def _cal(start="2009-01-02", n=700):
    return pd.bdate_range(start, periods=n)


def _inputs(cal, funds=("AAA", "BBB", "CCC", "DDD", "EEE"), d=(-0.20, -0.10, -0.05, 0.0, 0.05), dvol=2e6):
    nav = pd.DataFrame(10.0, index=cal, columns=list(funds))
    dd_ = pd.DataFrame(np.tile(d, (len(cal), 1)), index=cal, columns=list(funds))
    wob = pd.DataFrame(0.002 * np.sin(np.arange(len(cal)))[:, None] * np.ones(len(funds)), index=cal, columns=list(funds))
    dd_ = dd_ + wob                                                       # every fund's discount moves a little
    px = nav * (1 + dd_)
    return {"px": px, "nav": nav, "d": dd_, "dvol": pd.DataFrame(dvol, index=cal, columns=list(funds)),
            "nav_tr": pd.DataFrame(0.0, index=cal, columns=list(funds))}


def test_signal_day_is_the_second_to_last_trading_day_and_trade_day_the_last():
    md = CF.month_days(_cal("2012-01-03", 60))
    jan = md.iloc[0]
    assert jan["T"] == pd.Timestamp("2012-01-31") and jan["s"] == pd.Timestamp("2012-01-30")
    assert (md["s"] < md["T"]).all()


def test_split_adjustment_is_taken_back_out():
    cal = _cal(n=6)
    split = pd.DataFrame({"A": [0, 0, 0, 2.0, 0, 0]}, index=cal)
    f = CD.future_split_factor(split)
    assert f["A"].tolist() == [2.0, 2.0, 2.0, 1.0, 1.0, 1.0]              # Yahoo halved the closes before the split day
    adj = pd.DataFrame({"A": [5.0, 5.0, 5.0, 5.0, 5.0, 5.0]}, index=cal)
    assert (adj * f)["A"].tolist() == [10.0, 10.0, 10.0, 5.0, 5.0, 5.0]


def test_a_one_day_spike_is_a_bad_print_and_a_lasting_move_is_not():
    cal = _cal(n=8)
    x = pd.DataFrame({"spike": [10, 10, 10, 20, 10, 10, 10, 10], "dip": [10, 10, 5, 10, 10, 10, 10, 10],
                      "move": [10, 10, 10, 20, 20, 20, 20, 20]}, index=cal, dtype=float)
    b = CD.bad_print(x)
    assert b["spike"].tolist() == [False, False, False, True, False, False, False, False]
    assert b["dip"].sum() == 1 and b["dip"].iloc[2]
    assert not b["move"].any()


def test_signal_table_reads_nothing_after_the_signal_day():
    cal = _cal()
    inp = _inputs(cal)
    s = cal[400]
    a = CF.signal_table(inp, s)
    inp2 = {k: v.copy() for k, v in inp.items()}
    for k in ("px", "nav", "d", "dvol"):
        inp2[k].loc[cal[401]:] = 999.0
    pd.testing.assert_frame_equal(a, CF.signal_table(inp2, s))


def test_eligibility_rules():
    cal = _cal()
    inp = _inputs(cal)
    s = cal[400]
    assert CF.signal_table(inp, s).index.tolist() == ["AAA", "BBB", "CCC", "DDD", "EEE"]
    assert CF.signal_table(inp, cal[251]).empty                           # under 252 earlier days
    assert len(CF.signal_table(inp, cal[252])) == 5
    thin = {k: v.copy() for k, v in inp.items()}
    thin["dvol"]["AAA"] = 150_000.0                                       # under $200,000 a day
    thin["d"].loc[s, "BBB"] = -0.6                                        # outside +-50%
    thin["px"]["CCC"] = 1.5                                               # under $2
    thin["d"].loc[s, "DDD"] = np.nan                                      # no price or NAV on the signal day
    assert CF.signal_table(thin, s).index.tolist() == ["EEE"]
    wide = {k: v.copy() for k, v in inp.items()}
    wide["dvol"]["AAA"] = 500_000.0
    t = CF.signal_table(wide, s)
    assert t.loc["AAA", "side"] == CF.SIDE_WIDE and t.loc["BBB", "side"] == CF.SIDE_TIGHT


def test_level_and_own_history_signals_point_the_right_way():
    cal = _cal()
    inp = _inputs(cal)
    s = cal[400]
    inp["d"].loc[s, "EEE"] = -0.02                                        # usually +5%: cheap against its own history
    t = CF.signal_table(inp, s)
    assert t["L"].idxmax() == "AAA"                                       # widest discount
    assert t["Z"].idxmax() == "EEE"
    win = inp["d"]["EEE"].iloc[400 - 252:400]
    assert t.loc["EEE", "Z"] == pytest.approx(-(-0.02 - win.mean()) / win.std(ddof=1))
    assert t["C"].between(0, 1).all()
    q5, q1 = CF.fifths(t, "L")
    assert q5 == ["AAA"] and q1 == ["DDD"]                                # DDD (about 0%) is now the richest
    assert CF.top(t, "L", 2) == ["BBB", "AAA"]


def test_only_months_held_wholly_in_choosing_years_are_scored():
    cal = pd.bdate_range("2013-09-02", "2019-04-30")
    m = CF.mark_first(CF.scored_months(CF.month_days(cal), DD.in_choose))
    spans = list(zip(m["T"].dt.strftime("%Y-%m"), m["T_next"].dt.strftime("%Y-%m")))
    assert spans == [("2013-09", "2013-10"), ("2013-10", "2013-11"), ("2013-11", "2013-12"),
                     ("2018-12", "2019-01"), ("2019-01", "2019-02"), ("2019-02", "2019-03"), ("2019-03", "2019-04")]
    assert m["first"].tolist() == [True, False, False, True, False, False, False]


def _months(cal):
    return CF.mark_first(CF.scored_months(CF.month_days(cal), DD.in_choose))


def test_the_book_drifts_inside_the_month_and_pays_for_every_change_of_weight():
    cal = pd.bdate_range("2012-01-02", "2012-03-30")
    m = _months(cal)
    T0, T1 = m["T"].iloc[0], m["T"].iloc[1]
    ret = pd.DataFrame(0.0, index=cal, columns=["A", "B"])
    d1, d2 = cal[cal > T0][0], cal[cal > T0][1]
    ret.loc[d1, "A"] = 0.10
    ret.loc[d2, "A"] = 0.10
    targets = {T: pd.Series({"A": 0.5, "B": 0.5}) for T in m["T"]}
    sides = {T: pd.Series({"A": 0.003, "B": 0.006}) for T in m["T"]}
    h = CF.hold(targets, sides, m, ret)
    assert h.index[0] == d1                                               # returns count from the day after the trade
    assert h.loc[d1, "gross"] == pytest.approx(0.05)
    assert h.loc[d2, "gross"] == pytest.approx(0.55 / 1.05 * 0.10)        # A is 0.55 of 1.05 after day one
    assert h.loc[d1, "cost"] == pytest.approx(0.5 * 0.003 + 0.5 * 0.006)  # entry from flat
    wa = 0.605 / 1.105                                                    # drifted weight of A at the next trade
    d_next = cal[cal > T1][0]
    assert h.loc[d_next, "cost"] == pytest.approx((wa - 0.5) * 0.003 + (wa - 0.5) * 0.006)
    assert h["cost"].drop([d1, d_next]).eq(0).all()


def test_a_fund_that_leaves_the_book_is_sold_at_its_cost():
    cal = pd.bdate_range("2012-01-02", "2012-03-30")
    m = _months(cal)
    ret = pd.DataFrame(0.0, index=cal, columns=["A", "B"])
    targets = {m["T"].iloc[0]: pd.Series({"A": 1.0}), m["T"].iloc[1]: pd.Series({"B": 1.0})}
    sides = {m["T"].iloc[0]: pd.Series({"A": 0.003}), m["T"].iloc[1]: pd.Series({"B": 0.003})}   # A unknown at the second trade
    h = CF.hold(targets, sides, m, ret)
    d_next = cal[cal > m["T"].iloc[1]][0]
    assert h.loc[d_next, "cost"] == pytest.approx(1.0 * CF.SIDE_WIDE + 1.0 * 0.003)


def test_betas_are_recovered_and_an_etf_without_a_full_window_is_left_out():
    cal = _cal(n=300)
    rng = np.random.default_rng(1)
    x = pd.DataFrame(rng.normal(0, 0.01, (300, 3)), index=cal, columns=["SPY", "IEF", "HYG"])
    rf = pd.Series(0.0001, index=cal)
    nav_tr = pd.DataFrame({"A": 0.8 * x["SPY"] + 0.3 * x["IEF"] + rf, "B": 0.4 * x["SPY"] + 0.7 * x["IEF"] + rf})
    b = CF.betas(["A", "B"], cal[250], nav_tr, x, rf)
    assert b["SPY"] == pytest.approx(0.6) and b["IEF"] == pytest.approx(0.5) and abs(b["HYG"]) < 1e-9
    x2 = x.copy()
    x2.loc[cal[200], "HYG"] = np.nan
    b2 = CF.betas(["A", "B"], cal[250], nav_tr, x2, rf)
    assert b2["HYG"] == 0.0 and b2["SPY"] == pytest.approx(0.6)
    x3 = x.copy()
    x3.loc[cal[251]:] = 5.0                                               # nothing after the signal day is read
    pd.testing.assert_series_equal(b, CF.betas(["A", "B"], cal[250], nav_tr, x3, rf))


def test_hedged_return_takes_out_the_etfs_bills_costs_and_borrow():
    cal = pd.bdate_range("2012-01-02", "2012-03-30")
    m = _months(cal)
    rng = np.random.default_rng(2)
    x = pd.DataFrame(rng.normal(0, 0.01, (len(cal), 2)), index=cal, columns=["SPY", "IEF"])
    rf = pd.Series(0.0001, index=cal)
    ret = pd.DataFrame({"A": 0.7 * x["SPY"] - 0.2 * x["IEF"] + rf})        # a fund that IS its hedge plus bills
    targets = {T: pd.Series({"A": 1.0}) for T in m["T"]}
    sides = {T: pd.Series({"A": 0.003}) for T in m["T"]}
    h = CF.hold(targets, sides, m, ret)
    beta = {T: pd.Series({"SPY": 0.7, "IEF": -0.2}) for T in m["T"]}
    r = CF.hedged(h, beta, m, x, rf)
    d1 = h.index[0]
    borrow = CF.HEDGE_BORROW / 252 * 0.7                                  # only the short side pays borrow
    assert r.loc[d1] == pytest.approx(-0.003 - CF.HEDGE_SIDE * 0.9 - borrow)
    assert np.allclose(r.drop(d1), -borrow)
    r2 = CF.hedged(h, beta, m, x, rf, 2.0)
    assert r2.loc[d1] == pytest.approx(2 * r.loc[d1])


def test_long_short_pays_both_legs_and_the_borrow():
    idx = _cal(n=3)
    h5 = pd.DataFrame({"gross": [0.01, 0.0, 0.0], "cost": [0.003, 0.0, 0.0]}, index=idx)
    h1 = pd.DataFrame({"gross": [0.004, 0.0, 0.0], "cost": [0.006, 0.0, 0.0]}, index=idx)
    assert CF.long_short(h5, h1, gross=True).iloc[0] == pytest.approx(0.006)
    assert CF.long_short(h5, h1).iloc[0] == pytest.approx(0.006 - 0.009 - 0.03 / 252)
    assert CF.long_short(h5, h1, 2.0).iloc[1] == pytest.approx(-2 * 0.03 / 252)


def test_fund_returns_are_only_those_of_choosing_days_and_skip_bad_prints():
    cal = pd.bdate_range("2013-12-20", "2014-01-10")
    px = pd.DataFrame({"A": np.linspace(10, 11, len(cal))}, index=cal)
    px.loc[cal[3], "A"] = 30.0                                            # a bad print in December
    p = {"px": px, "px_adj": px.copy(), "split": px * 0.0}
    r = CD.returns(p)
    assert r.index.max() <= pd.Timestamp("2013-12-31")
    assert r.loc[cal[3], "A"] == 0.0                                      # the bad day earns nothing
    assert r.loc[cal[4], "A"] == pytest.approx(px.loc[cal[4], "A"] / px.loc[cal[2], "A"] - 1)
    with pytest.raises(DD.Sealed):
        DD.guard(px)


def test_spread_estimate_finds_a_known_bounce():
    rng = np.random.default_rng(3)
    n, s = 20000, 0.01
    mid = np.exp(np.cumsum(rng.normal(0, 0.001, n)))
    close = mid * (1 + s / 2 * rng.choice([-1, 1], n))                    # the close bounces between bid and ask
    idx = pd.bdate_range("2000-01-03", periods=n)
    f = lambda v: pd.DataFrame({"A": v}, index=idx)
    est = CF.spread_ar(f(close), f(mid * 1.0005), f(mid / 1.0005))["A"]
    assert est == pytest.approx(s, rel=0.15)
