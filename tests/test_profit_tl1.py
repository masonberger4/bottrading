"""Profit lane TL1, the tax-loss rebound in municipal closed-end funds (PREREG_TL1.md): event days, the year's gain,
eligibility, thirds, the held basket, costs and the seal, on made-up funds."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
import tl_rules as TL  # noqa: E402


def _cal(start="2009-01-02", end="2012-03-30"):
    return pd.bdate_range(start, end)


def _inputs(cal, close: pd.DataFrame, dvol=2e6):
    return {"close": close, "px": close, "dvol": pd.DataFrame(dvol, index=cal, columns=close.columns),
            "nav": pd.DataFrame(10.0, index=cal, columns=close.columns),
            "nav_tr": pd.DataFrame(0.0, index=cal, columns=close.columns)}


def test_event_days():
    e = TL.event_days(_cal(), 2011)
    assert e["T"] == pd.Timestamp("2010-12-31") and e["s"] == pd.Timestamp("2010-12-30")
    assert e["E"] == pd.Timestamp("2011-01-31") and e["Y0"] == pd.Timestamp("2009-12-31")
    assert e["E10"] == pd.Timestamp("2011-01-14")                          # bdate calendar: the 10th weekday of January
    early = TL.event_days(_cal(), 2011, early=TL.EARLY)
    assert early["T"] == pd.Timestamp("2010-12-17") and early["s"] == pd.Timestamp("2010-12-16")
    assert TL.event_days(_cal(), 2010) is None                             # no December 2008 in the calendar


def test_seal_refuses_sealed_and_unknown_years():
    assert TL.guard_events([1995, 2013, 2020, 2022]) == [1995, 2013, 2020, 2022]
    for y in (2014, 2019, 2023, 2026, 1994, 2027):
        with pytest.raises(TL.Sealed):
            TL.guard_events([2012, y])
    assert not set(TL.CHOOSE_Y) & set(TL.SEALED_Y)
    assert len(TL.CHOOSE_Y) == 22 and len(TL.SEALED_Y) == 10


def test_muni_names():
    assert TL.is_muni("Nuveen AMT-Free Quality Municipal Income Fund")
    assert TL.is_muni("Nuveen Select Tax-Free Income Portfolio")
    assert TL.is_muni("BlackRock MuniYield Quality Fund, Inc.")
    assert not TL.is_muni("BlackRock Taxable Municipal Bond Trust")
    assert not TL.is_muni("Nuveen Taxable Municipal Income Fund")
    assert not TL.is_muni("Adams Diversified Equity Fund")


def test_gain_is_the_price_change_of_the_year_and_uses_nothing_after_s():
    cal = _cal()
    close = pd.DataFrame({"A": 10.0, "B": 10.0}, index=cal)
    close.loc["2010-01-01":, "A"] = 8.0                                    # A lost 20% in 2010
    e = TL.event_days(cal, 2011)
    t = TL.signal_table(_inputs(cal, close), e["s"], e["Y0"])
    assert t.loc["A", "G"] == pytest.approx(-0.20) and t.loc["B", "G"] == pytest.approx(0.0)
    later = close.copy()
    later.loc[e["T"]:, "A"] = 99.0                                         # the trade day and after cannot change it
    t2 = TL.signal_table(_inputs(cal, later), e["s"], e["Y0"])
    pd.testing.assert_frame_equal(t, t2)


def test_base_close_may_be_at_most_five_days_old():
    cal = _cal()
    e = TL.event_days(cal, 2011)
    close = pd.DataFrame({"A": 10.0, "B": 10.0}, index=cal)
    i = cal.get_loc(e["Y0"])
    close.iloc[i - 3:i + 1, 0] = np.nan                                    # A: last close four days before Y0, used
    close.iloc[i - 6:i + 1, 1] = np.nan                                    # B: nothing in the last five days, out
    t = TL.signal_table(_inputs(cal, close), e["s"], e["Y0"])
    assert list(t.index) == ["A"]


def test_eligibility_price_and_volume_and_cost_tier():
    cal = _cal()
    e = TL.event_days(cal, 2011)
    close = pd.DataFrame({"A": 10.0, "B": 1.5, "C": 10.0, "D": 10.0}, index=cal)
    inp = _inputs(cal, close)
    inp["dvol"]["C"] = 100_000.0                                           # too thin
    inp["dvol"]["D"] = 500_000.0                                           # eligible, wide cost
    t = TL.signal_table(inp, e["s"], e["Y0"])
    assert list(t.index) == ["A", "D"]
    assert t.loc["A", "side"] == TL.SIDE_TIGHT and t.loc["D", "side"] == TL.SIDE_WIDE
    assert TL.cost(t, ["A", "D"]) == pytest.approx(0.0045) and TL.cost(t, ["A", "D"], 2.0) == pytest.approx(0.009)


def test_thirds():
    t = pd.DataFrame({"G": [-0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3]}, index=list("ABCDEFG"))
    lo, hi = TL.thirds(t)
    assert lo == ["A", "B"] and hi == ["F", "G"]
    assert TL.thirds(t.iloc[:2]) == ([], [])


def test_basket_is_bought_at_the_close_of_T_and_left_alone():
    cal = _cal()
    e = TL.event_days(cal, 2011)
    lvl = pd.DataFrame({"A": 10.0, "B": 10.0}, index=cal)
    lvl.loc[:e["T"], "A"] = 5.0                                            # a jump INTO T's close is not earned
    lvl.loc[e["T"], "A"] = 10.0
    lvl.loc[e["E"]:, "A"] = 11.0                                           # +10% by the exit close
    lvl.loc[e["E"] + pd.Timedelta(days=1):, "B"] = 20.0                    # after the exit: not earned
    d = TL.basket_daily(lvl, ["A", "B"], e["T"], e["E"])
    assert d.index[0] > e["T"] and d.index[-1] == e["E"]
    assert TL.total(d) == pytest.approx(0.05)                              # half the money made 10%


def test_discount_capture_needs_a_nav_on_both_days():
    cal = _cal()
    e = TL.event_days(cal, 2011)
    inp = _inputs(cal, pd.DataFrame({"A": 10.0, "B": 10.0}, index=cal))
    inp["nav"].loc[e["E"], "B"] = np.nan
    assert TL.with_nav(inp, ["A", "B"], e["T"], e["E"]) == ["A"]


def test_month_events_skip_december_entries():
    ev = TL.month_events(_cal())
    assert all(m["T"].month != 12 for m in ev)
    assert all(m["s"] < m["T"] < m["E"] for m in ev)
    jan = [m for m in ev if m["T"] == pd.Timestamp("2010-01-29")][0]
    assert jan["E"] == pd.Timestamp("2010-02-26")


def test_event_statistics():
    x = pd.Series([0.02, 0.01, 0.03, -0.01], index=[2001, 2002, 2003, 2004])
    s = TL.event_stats(x)
    assert s["n"] == 4 and s["pos"] == 3 and s["worst_pct"] == -1.0
    assert s["t"] == pytest.approx(round(x.mean() / x.std(ddof=1) * 2, 2))
    assert TL.event_stats(pd.Series([0.01]))["t"] is None


def test_mub_beta_recovers_a_known_beta():
    cal = _cal()
    rng = np.random.default_rng(3)
    m = pd.Series(rng.normal(0, 0.003, len(cal)), index=cal)
    rf = pd.Series(0.0, index=cal)
    inp = {"nav_tr": pd.DataFrame({"A": 1.5 * m, "B": 1.5 * m}, index=cal)}
    s = cal[400]
    assert TL.mub_beta(inp, ["A", "B"], s, m, rf) == pytest.approx(1.5)
    assert np.isnan(TL.mub_beta(inp, ["A", "B"], cal[50], m, rf))          # under 100 days
