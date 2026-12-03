"""Profit lane P7: the hedge uses only earlier days, removes the stock exposure, and the costs are what the note says."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
import cboe_idx as CI  # noqa: E402
import daily_data as DD  # noqa: E402
import s10_optidx as S10  # noqa: E402


def _world(n=900, beta=0.6, alpha=0.0002, seed=7):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2003-01-01", periods=n)
    rm = rng.normal(0.0003, 0.01, n)
    ri = alpha + beta * rm + rng.normal(0, 0.003, n)
    spx = pd.Series(100 * np.cumprod(1 + rm), index=idx)
    opt = pd.Series(100 * np.cumprod(1 + ri), index=idx)
    return opt, spx, spx.copy(), pd.Series(0.0, index=idx)


def test_beta_uses_only_earlier_days():
    opt, spx, _, _ = _world()
    ri, rm = opt.pct_change(), spx.pct_change()
    b = S10.rolling_beta(ri, rm)
    ri2 = ri.copy()
    ri2.iloc[500:] = 0.5                                              # change day 500 on
    b2 = S10.rolling_beta(ri2, rm)
    d = ri.index[500]
    assert np.allclose(b.loc[:d].dropna(), b2.loc[:d].dropna())      # the beta of day 500 does not see day 500
    assert not np.isclose(b.loc[ri.index[501]], b2.loc[ri.index[501]])
    assert b.iloc[:S10.BETA_MIN].isna().all() and abs(b.iloc[-1] - 0.6) < 0.05


def test_hedge_removes_the_stock_exposure_and_keeps_alpha():
    opt, spx, spy, cash = _world()
    h = S10.hedged(opt, spx, spy, cash, 12)
    h = h[h["beta"].notna()]
    assert abs(np.corrcoef(h["gross"], h["e_spy"])[0, 1]) < 0.08
    assert abs(h["gross"].mean() - 0.0002) < 0.0003
    un = S10.hedged(opt, spx, spy, cash, 12, hedge=False)
    assert np.allclose(un["gross"], un["e_idx"]) and np.allclose(un["cost"], 12 * 3.0 / 1e4 / 252)


def test_costs():
    opt, spx, spy, cash = _world()
    h = S10.hedged(opt, spx, spy, cash, 12)
    h2 = S10.hedged(opt, spx, spy, cash, 12, cost_mult=2.0)
    k = h["beta"].notna()
    want = 12 * 3.0 / 1e4 / 252 + h["beta"].diff().abs().fillna(0.0) * 2.0 / 1e4 + h["beta"].abs() * 0.005 / 252
    assert np.allclose(h["cost"][k], want[k]) and np.allclose(h2["cost"][k], 2 * h["cost"][k])
    assert np.allclose(h["net"][k], (h["gross"] - h["cost"])[k])
    o = S10.overlay(opt, spy, 12)
    assert np.allclose(o["gross"], (opt.pct_change() - spy.pct_change()).dropna())


def test_timed_holds_the_day_after_the_vix_is_below_the_three_month_vix():
    opt, spx, spy, cash = _world()
    h = S10.hedged(opt, spx, spy, cash, 12)
    h = h[h["beta"].notna()]
    vix = pd.Series(20.0, index=opt.index)
    v3 = pd.Series(22.0, index=opt.index)
    v3.iloc[400:450] = 18.0                                           # backwardation on days 400..449
    v3.iloc[:300] = np.nan                                            # no three-month index yet
    t = S10.timed(h, vix, v3)
    assert t.index[0] == opt.index[301]                               # first day with a signal from the day before
    flat = t["w"] == 0
    assert list(t.index[flat]) == list(opt.index[401:451])            # flat the day AFTER each backwardation close
    assert np.allclose(t["gross"][~flat], h["gross"].reindex(t.index)[~flat]) and (t["gross"][flat] == 0).all()
    sw = t["w"].diff().abs().fillna(0.0)
    assert sw.sum() == 2 and (t["cost"][sw > 0] > 3.0 / 1e4).all()


def test_loader_refuses_sealed_years(tmp_path, monkeypatch):
    idx = pd.bdate_range("2013-12-20", "2014-01-10")
    pd.DataFrame({"DATE": idx.strftime("%m/%d/%Y"), "PUTY": np.linspace(100, 110, len(idx))}).to_csv(
        tmp_path / "PUTY.csv", index=False)
    monkeypatch.setattr(CI, "RAW", tmp_path)
    r = CI.returns(("PUTY",))
    assert r.index.max() == pd.Timestamp("2013-12-31") and len(CI.levels(("PUTY",))) == len(idx)
    with pytest.raises(DD.Sealed):
        DD.guard(CI.levels(("PUTY",)).pct_change())
