"""Tests of the crypto builders on made-up prices (no market data).  pytest runs/profit/crypto/test_xmom.py"""
import numpy as np
import pandas as pd

import xmom as X


def make(T=200, N=40, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2020-01-01", periods=T, freq="D")
    r = rng.normal(0, 0.04, (T, N))
    close = pd.DataFrame(100 * np.exp(np.cumsum(r, axis=0)), index=idx, columns=[f"C{i}USDT" for i in range(N)])
    qv = pd.DataFrame(rng.uniform(1e6, 1e8, (T, N)), index=idx, columns=close.columns)
    return close, qv


def test_universe_and_legs_sizes():
    close, qv = make()
    uni = X.universe(close, qv)
    assert not uni.iloc[:X.HIST - 1].any().any()
    assert (uni.iloc[X.HIST:].sum(axis=1) == X.TOP).all()
    hi, lo = X.legs_xs(close, uni, 14)
    assert (hi.iloc[X.HIST:].sum(axis=1) == 6).all() and (lo.iloc[X.HIST:].sum(axis=1) == 6).all()
    assert not (hi & lo).any().any()


def test_no_lookahead():
    close, qv = make()
    c2 = close.copy()
    c2.iloc[150:] *= np.random.default_rng(1).uniform(0.5, 2.0, c2.iloc[150:].shape)
    u1, u2 = X.universe(close, qv), X.universe(c2, qv)
    h1, _ = X.legs_xs(close, u1, 14)
    h2, _ = X.legs_xs(c2, u2, 14)
    assert h1.iloc[:150].equals(h2.iloc[:150])
    a = X.long_short(close, *X.legs_xs(close, u1, 14), 0.0)["net"]
    b = X.long_short(c2, *X.legs_xs(c2, u2, 14), 0.0)["net"]
    assert np.allclose(a.iloc[:150], b.iloc[:150])           # returns dated before the change do not move


def test_hold_all_matches_equal_weight_and_costs():
    close, qv = make(T=120, N=10)
    members = pd.DataFrame(True, index=close.index, columns=close.columns)
    members.iloc[:20] = False
    p = X.leg_pnl(close, members, 0.0)
    # one tranche formed at t holds 1/N of each coin for seven days: check day 21 by hand (one live tranche)
    t = 20
    by_hand = (close.iloc[t + 1] / close.iloc[t] - 1).mean() / X.HOLD
    assert np.isclose(p["gross"].iloc[t + 1], by_hand)
    c = X.leg_pnl(close, members, 0.001)
    assert np.isclose(c["cost"].iloc[t + 1], 0.001 * 1.0 / X.HOLD)     # the first tranche buys $1/7
    assert (c["cost"].iloc[t + 2:] >= 0).all() and c["cost"].iloc[60] < 0.001 * 0.5 / X.HOLD  # later: only the drift is traded
    late = X.leg_pnl(close, members, 0.0, delay=1)
    assert late["gross"].iloc[t + 1] == 0 and late["gross"].iloc[t + 2] != 0


def test_winners_beat_losers_when_trend_persists():
    T, N = 300, 40
    idx = pd.date_range("2020-01-01", periods=T, freq="D")
    drift = np.linspace(-0.01, 0.01, N)
    rng = np.random.default_rng(3)
    close = pd.DataFrame(100 * np.exp(np.cumsum(drift + rng.normal(0, 0.01, (T, N)), axis=0)), index=idx,
                         columns=[f"C{i}USDT" for i in range(N)])
    qv = pd.DataFrame(1e7, index=idx, columns=close.columns)
    uni = X.universe(close, qv)
    ls = X.long_short(close, *X.legs_xs(close, uni, 14), 0.0015)
    assert ls["net"].loc[X.live_days(uni)].mean() > 0
    assert (ls["cost"] >= 0).all()


def test_gap_makes_a_new_coin_and_funding_sign():
    idx = pd.date_range("2020-01-01", periods=10, freq="D")
    df = pd.DataFrame({"symbol": "AUSDT", "date": idx, "close": 1.0, "quote_volume": 1.0}).drop(index=[4, 5, 6])
    close, _ = X.panels(df, lambda s: False)
    assert list(close.columns) == ["AUSDT", "AUSDT#2"]
    close, qv = make(T=60, N=5)
    members = pd.DataFrame(True, index=close.index, columns=close.columns)
    f = pd.DataFrame(0.001, index=close.index, columns=close.columns)
    p = X.leg_pnl(close, members, 0.0, funding=f)
    assert p["fund"].iloc[30] > 0                             # a long pays positive funding
