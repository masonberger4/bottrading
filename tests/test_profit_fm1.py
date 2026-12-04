"""Profit lane FM1: the forum rules do what PREREG_FM1.md says (synthetic prices only)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
import fm_rules as R  # noqa: E402


def _bars(n=900, seed=3):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2005-01-03", periods=n)
    c = 100 * np.cumprod(1 + rng.normal(0.0003, 0.012, n))
    h, lo = c * (1 + rng.uniform(0, 0.01, n)), c * (1 - rng.uniform(0, 0.01, n))
    return pd.DataFrame({"high": h, "low": lo, "close": c}, index=idx)


def test_rsi_bounds_and_direction():
    up = pd.Series(np.arange(1.0, 40.0))
    assert R.rsi(up, 2).iloc[-1] == 100.0
    r = R.rsi(_bars()["close"], 10).dropna()
    assert r.between(0, 100).all()


def test_fm_a_entries_and_exits():
    b = _bars()
    pos = R.pos_a(b)
    rng = b["high"] - b["low"]
    band = b["high"].rolling(10).max() - 2.5 * rng.rolling(25).mean()
    entry = (b["close"] < band) & ((b["close"] - b["low"]) / rng < 0.3)
    exit_ = b["close"] > b["high"].shift(1)
    starts = (pos == 1) & (pos.shift(1, fill_value=0) == 0)
    ends = (pos == 0) & (pos.shift(1, fill_value=0) == 1)
    assert starts.sum() > 3 and entry[starts].all() and exit_[ends].all()
    held_through = (pos == 1) & (pos.shift(1, fill_value=0) == 1)
    assert not exit_[held_through].any()                           # a held day never had an exit signal
    assert (R.pos_a(b, 300) <= pos).all() or R.pos_a(b, 300).sum() <= pos.sum()


def test_fm_d_needs_the_200_day_average():
    c = _bars()["close"]
    pos = R.pos_d(c)
    assert pos.iloc[:199].sum() == 0
    starts = (pos == 1) & (pos.shift(1, fill_value=0) == 0)
    assert ((c > c.rolling(200).mean()) & (R.rsi(c, 2) < 10))[starts].all()


def test_score_charges_each_change_and_lags_the_position():
    idx = pd.bdate_range("2012-01-02", periods=6)
    w = pd.DataFrame({"A": [0, 1, 1, 0, 0, 0.0], "B": [0, 0, 0, 1, 1, 0.0]}, index=idx)
    ret = pd.DataFrame({"A": 0.01, "B": 0.02}, index=idx)
    out = R.score(w, ret, pd.Series(0.0, index=idx), {"A": 2.0, "B": 5.0})
    assert np.allclose(out["gross"].to_numpy(), [0, 0.01, 0.01, 0.02, 0.02])
    assert np.allclose(out["cost"].to_numpy() * 1e4, [0, 2, 0, 7, 0])
    late = R.score(w, ret, pd.Series(0.0, index=idx), {"A": 2.0, "B": 5.0}, late=1)
    assert np.allclose(late["gross"].to_numpy(), [0, 0.01, 0.01, 0.02])
    assert np.allclose(R.score(w, ret, pd.Series(0.0, index=idx), {"A": 2.0, "B": 5.0}, 2.0)["cost"], 2 * out["cost"])


def test_inout_goes_out_on_an_extreme_and_waits():
    rng = np.random.default_rng(1)
    idx = pd.bdate_range("2008-01-01", periods=700)
    cols = ("SPY", "TLT", "IEF") + R.B_SINGLE + ("UUP", "GLD", "SLV", "XLU", "FXF", "FXA")
    c = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0.0002, 0.004, (700, len(cols))), axis=0), index=idx, columns=cols)
    c.iloc[500:, c.columns.get_loc("DBB")] *= 0.6                  # metals crash on day 500
    w = R.inout(c)
    assert np.allclose(w.sum(axis=1), 1.0) and set(np.unique(w["SPY"])) <= {0.0, 1.0}
    assert w["SPY"].loc[idx[501]] == 0.0 and w["SPY"].loc[idx[501]:idx[515]].sum() == 0   # out the day after, 15 days at least
    back = w["SPY"].loc[idx[501]:]
    first_in = back.index[back == 1][0]
    assert first_in.dayofweek == 4                                 # back in only on a week's last trading day


def test_ftlt_tree_branches():
    idx = pd.bdate_range("2010-01-04", periods=400)
    flat = pd.Series(100.0, index=idx)
    up = pd.Series(np.linspace(100, 300, 400), index=idx)
    dn = pd.Series(np.linspace(300, 100, 400), index=idx)
    c = pd.DataFrame({"SPY": up, "TQQQ": up, "SPXL": up, "UVXY": flat, "TECL": flat, "UPRO": flat, "SQQQ": dn, "TLT": flat})
    assert R.ftlt(c).iloc[-1] == "UVXY"                            # bull and RSI(TQQQ) above 79
    c2 = c.assign(SPY=dn, TQQQ=dn, SPXL=dn, SQQQ=up)
    assert R.ftlt(c2).iloc[-1] == "TECL"                           # bear and RSI(TQQQ) below 31


def test_gap_trade_returns_and_sizing():
    d = pd.DataFrame({
        "symbol": ["A"] * 3 + ["B"] * 3,
        "date": pd.to_datetime(["2016-01-04", "2016-01-05", "2016-01-06"] * 2),
        "open": [2.0, 4.0, 3.0, 10.0, 10.0, 16.0], "high": [2.1, 4.4, 3.1, 10.1, 10.2, 21.0],
        "low": [1.9, 3.0, 2.9, 9.9, 9.9, 15.0], "close": [2.0, 3.2, 3.0, 10.0, 10.0, 20.0],
        "volume": [10**7] * 6, "vwap": [2.0, 3.5, 3.0, 10.0, 10.0, 18.0], "close_split": [2.0, 3.2, 3.0, 10.0, 10.0, 20.0]})
    g = R.gap_table(d)
    tr = R.gap_trades(g, "day")
    assert list(tr["symbol"]) == ["A", "B"] and np.allclose(tr["gap"], [1.0, 0.6])
    a, b = tr.iloc[0], tr.iloc[1]
    assert not a["stopped"] and np.isclose(a["ret"], (4.0 * 0.99 - 3.2 * 1.01) / 4.0 - 0.01)
    assert b["stopped"] and np.isclose(b["ret"], (16.0 * 0.99 - 16.0 * 1.3 * 1.02) / 16.0 - 0.01)
    days = pd.DatetimeIndex(sorted(d["date"].unique()))
    x = R.gap_daily(tr, days)
    assert np.allclose(x.to_numpy(), [0.0, 0.05 * a["ret"], 0.05 * b["ret"]])
    assert len(R.gap_trades(g, "prior")) == 0                      # fewer than 10 prior bars: no liquidity reading
