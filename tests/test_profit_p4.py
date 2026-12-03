"""Profit lane P4: the VIX futures basis rule picks the written contract, enters, exits, hedges and charges as written."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
import daily_data as DD  # noqa: E402
import s8_vixbasis as S8  # noqa: E402


def _world(n=700, seed=2, basis=2.0):
    """A stock, a VIX that moves against it, and monthly futures priced at VIX + basis x (days to settlement / 20)."""
    rng = np.random.default_rng(seed)
    cal = pd.bdate_range("2006-01-02", periods=n)
    r = pd.Series(rng.normal(0.0003, 0.01, n), index=cal)
    vix = pd.Series(20 + np.cumsum(-60 * r.to_numpy() + rng.normal(0, 0.15, n)), index=cal).clip(lower=9)
    exps = cal[19::21]
    px = {}
    for e in exps:
        i_e = cal.get_loc(e)
        tts = i_e - np.arange(n)
        f = (vix + basis * tts / 20.0).where((tts >= 0) & (tts <= 120))
        px[e.strftime("%Y-%m-%d")] = f
    px = pd.DataFrame(px)
    return px, pd.Series({c: e for c, e in zip(px.columns, exps)}), vix, r


def test_front_contract_and_days_to_settlement():
    px, exp, vix, r = _world()
    ft, cols, pos = S8.front_table(px, exp)
    i = 300
    k = int(ft["k"].iat[i])
    assert ft["tts"].iat[i] == pos[k] - i >= S8.MIN_TTS
    assert k == 0 or pos[k - 1] - i < S8.MIN_TTS                       # the contract before it is too close
    assert np.isclose(ft["f"].iat[i], px[cols[k]].iat[i])
    assert (ft["tts"][ft["k"] >= 0] >= S8.MIN_TTS).all() and (ft["tts"][ft["k"] >= 0] <= 31).all()


def test_contango_goes_short_and_the_rule_exits():
    px, exp, vix, r = _world(basis=3.0)                                # roll = 3 / 20 = 0.15 a day: above the entry line
    sim = S8.simulate(px, exp, vix, r)
    tr = S8.trades(sim)
    assert len(tr) > 10 and (tr["side"] == -1).all()
    assert (tr["days"] <= S8.MAX_HOLD).all() and (tr["days"] == S8.MAX_HOLD).mean() > 0.9   # nothing else ends them
    assert not ((sim["entry"] != 0) & (sim["exit"] != 0)).any()        # a new trade starts on a later day than an exit
    assert S8.simulate(px, exp, vix, r, sides="long")["entry"].abs().sum() == 0
    flat = S8.simulate(*_world(basis=1.6)[:2], vix, r)                 # roll 0.08: between the exit and entry lines
    assert flat["entry"].abs().sum() == 0
    back = S8.simulate(*_world(basis=-3.0)[:2], vix, r)
    assert (S8.trades(back)["side"] == 1).all()


def test_profit_hedge_and_costs():
    px, exp, vix, r = _world(basis=3.0)
    sim = S8.simulate(px, exp, vix, r)
    un = S8.simulate(px, exp, vix, r, hedged=False)
    assert (sim["entry"] == un["entry"]).all()
    ft, cols, pos = S8.front_table(px, exp)
    d = sim.index[sim["entry"] != 0][3]
    i = px.index.get_loc(d)
    k = int(ft["k"].iat[i])
    nxt = px.index[i + 1]
    dv = px[cols[k]].iat[i + 1] - px[cols[k]].iat[i]
    assert np.isclose(un.loc[nxt, "gross"], -dv * 1000.0)              # short one contract, $1,000 a point
    assert np.isclose(un.loc[d, "cost"], S8.VX_SIDE)
    H = (sim.loc[nxt, "gross"] - un.loc[nxt, "gross"]) / r.loc[nxt]
    assert H < 0                                                       # a short futures position is hedged by short stock
    bet = S8.hedge_betas(ft, px[cols].to_numpy(), r * 100.0)
    assert np.isclose(H, (bet["b1"].iat[i - 1] + bet["b2"].iat[i - 1] * ft["tts"].iat[i]) * 100000.0)
    assert np.isclose(sim.loc[d, "cost"], S8.VX_SIDE + abs(H) * 2.0 / 1e4)
    two = S8.simulate(px, exp, vix, r, cost_mult=2.0)
    assert np.allclose(two["cost"], 2 * sim["cost"]) and np.allclose(two["gross"], sim["gross"])
    tr = S8.trades(sim)
    assert np.isclose(tr["net"].sum(), sim.loc[:tr["exit"].iloc[-1], "net"].sum())


def test_uses_only_the_past_and_late_fills():
    px, exp, vix, r = _world(basis=3.0)
    base = S8.simulate(px, exp, vix, r)
    px2 = px.copy()
    px2.iloc[500:] += 5.0
    moved = S8.simulate(px2, exp, vix, r)
    cut = px.index[499]
    assert np.allclose(base.loc[:cut, "net"], moved.loc[:cut, "net"])
    late = S8.simulate(px, exp, vix, r, late=1)
    e0, e1 = base.index[base["entry"] != 0][0], late.index[late["entry"] != 0][0]
    assert px.index.get_loc(e1) == px.index.get_loc(e0) + 1


def test_sleeve_keeps_the_seal():
    df = S8.sleeve_s8()
    assert DD.in_choose(df.index).all() and len(df) > 2000
