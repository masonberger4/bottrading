"""Profit lane P2: the limit fill is the written rule, the month-end and carry weights use only the past, costs are charged."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
sys.path.insert(0, str(ROOT / "runs" / "loop"))
import s1_limit as S1L  # noqa: E402
import s1_noise as S1  # noqa: E402
import s4_s6 as S46  # noqa: E402
from test_profit_p1 import _bars  # noqa: E402


def _flat(n=12, px=100.0):
    return np.full(n, px), np.full(n, px), np.full(n, px)


def test_limit_fill_three_cases():
    o, h, l = _flat()
    # a touch of the price is not a fill; nothing trades through for 5 bars: chased at the open of the 6th bar
    o[7] = 100.75
    assert S1L.limit_fill(1, 100.0, o, h, l, 1, 0.25) == (100.75, "chase")
    # a trade one tick through the limit in the 5th bar: filled at the limit
    l[6] = 99.75
    assert S1L.limit_fill(1, 100.0, o, h, l, 1, 0.25) == (100.0, "maker")
    # the 6th bar does not count
    l[6], l[7] = 100.0, 99.0
    assert S1L.limit_fill(1, 100.0, o, h, l, 1, 0.25)[1] == "chase"
    # the next bar opens a tick better: marketable, S1's own fill at that open
    o[2] = 99.75
    assert S1L.limit_fill(1, 100.0, o, h, l, 1, 0.25) == (99.75, "mkt")
    # sells mirror
    o, h, l = _flat()
    h[3] = 100.25
    assert S1L.limit_fill(-1, 100.0, o, h, l, 1, 0.25) == (100.0, "maker")
    h[3] = 100.24
    assert S1L.limit_fill(-1, 100.0, o, h, l, 1, 0.25)[1] == "chase"


def test_s1l_same_signal_and_costs():
    df = _bars(n_days=40, seed=3, drift_day=30, drift=0.03)
    m = S1.day_matrix(df)
    cb = np.full(len(m["days"]), 1.0)
    base = S1.simulate(m, cb, sized=False)
    lim = S1L.simulate(m, cb, 0.25, sized=False)
    assert lim.index.equals(base.index)
    assert (lim["fills"] == base["fills"]).all()                    # the same decisions, so the same number of sides
    day = lim.index[lim["fills"] > 0][0]
    r = lim.loc[day]
    assert np.isclose(r["net"], r["gross"] - r["taker"] - S1L.MAKER_RATIO * r["maker_full"])
    allt = S1L.simulate(m, cb, 0.25, sized=False, all_taker=True)
    assert np.allclose(allt["gross"], lim["gross"])
    assert np.allclose(allt["net"], lim["gross"] - lim["taker"] - lim["maker_full"])
    assert np.isclose((lim["taker"] + lim["maker_full"]).sum(), base["cost"].sum())
    # a huge tick means nothing ever trades through or opens better: every order is chased
    far = S1L.simulate(m, cb, 1e6, sized=False)
    assert far["n_maker"].sum() == 0 and far["n_mkt"].sum() == 0 and far["n_chase"].sum() > 0


def _daily(n=300, seed=0, cols=("A",)):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2011-01-03", periods=n)
    return pd.DataFrame(100 * np.cumprod(1 + rng.normal(0, 0.005, (n, len(cols))), axis=0), index=idx, columns=list(cols))


def test_month_end_holds_only_the_last_three_days():
    c = _daily()["A"]
    cash = pd.Series(0.0, index=c.index)
    out = S46.month_end(c, cash, side_bp=2.0)
    per = out["w"].groupby(out.index.to_period("M")).sum()
    assert (per.iloc[1:-1] == 3).all()
    feb = out.loc["2011-02"]
    assert list(feb["w"].iloc[-3:]) == [1.0, 1.0, 1.0] and feb["w"].iloc[:-3].sum() == 0
    r = c.pct_change()
    assert np.isclose(feb["gross"].sum(), r.loc["2011-02"].iloc[-3:].sum())
    assert np.isclose(out.loc["2011-02":"2011-03", "cost"].sum(), 2 * 2 * 2.0 / 1e4)      # two months, two sides each
    ctl = S46.month_end(c, cash, other_days=True)
    assert ((out["w"] + ctl["w"]) == 1).all()


def test_carry_weights_rank_lag_and_ties():
    cols = ("A", "B", "C", "D", "E", "F")
    c = _daily(cols=cols)
    area = {t: t for t in cols}
    days = pd.date_range("2010-12-01", "2012-06-30", freq="D")
    rates = pd.DataFrame({"A": 0.0, "B": 1.0, "C": 2.0, "D": 3.0, "E": 4.0, "F": 5.0, "US": 1.0}, index=days)
    t = S46.carry_target(rates[list(cols)])
    assert np.allclose(t.iloc[0], (np.arange(1, 7) - 3.5) * 2 / 9)
    tie = rates[list(cols)].copy()
    tie["B"] = 0.0
    tt = S46.carry_target(tie).iloc[0]
    assert np.isclose(tt["A"], tt["B"]) and np.isclose(tt.sum(), 0) and np.isclose(tt.abs().sum(), 2)
    # a rate change on the last trading day of May is not known that day (the day before is used): June keeps the old weights
    r2 = rates.copy()
    r2.loc["2011-05-31":, "A"] = 9.0
    a, b = S46.carry(c, rates, area), S46.carry(c, r2, area)
    assert np.allclose(a.loc[:"2011-07-01", "net"], b.loc[:"2011-07-01", "net"])
    assert not np.allclose(a.loc["2011-07-05":"2011-07-29", "net"], b.loc["2011-07-05":"2011-07-29", "net"])
    # the weights decided at the end of January earn from the second trading day of February
    assert a.index[0] == c.loc["2011-02"].index[1]
    w0 = (np.arange(1, 7) - 3.5) * 2 / 9
    d = c.loc["2011-02"].index[5]
    assert np.isclose(a.loc[d, "gross"], (c.pct_change().loc[d] * w0).sum())
    assert np.isclose(a.loc[a.index[0], "cost"], 2 * 5.0 / 1e4 + 1.0 * 0.005 / 252)       # gross 2 put on, one unit short


def test_dollar_side_follows_the_rate_gap():
    cols = ("A", "B", "C", "D", "E", "F")
    c = _daily(cols=cols, seed=2)
    area = {t: t for t in cols}
    days = pd.date_range("2010-12-01", "2012-06-30", freq="D")
    rates = pd.DataFrame({t: 2.0 for t in cols} | {"US": 1.0}, index=days)
    rates.loc["2011-06-15":, "US"] = 3.0
    cash = pd.Series(0.0, index=c.index)
    out = S46.dollar(c, rates, area, cash)
    assert np.allclose(out.loc["2011-02-02":"2011-07-01", "side"], 1.0)
    assert np.allclose(out.loc["2011-07-05":, "side"], -1.0)
    d = c.loc["2011-08"].index[3]
    assert np.isclose(out.loc[d, "gross"], -c.pct_change().loc[d].mean())
