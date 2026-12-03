"""Profit lane, broad futures (PREREG_BF1.md): signals, rank weights, timing, costs, equal-risk scaling and the seal,
on made-up markets."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
import bf_data as BD  # noqa: E402
import bf_rules as BR  # noqa: E402


def _panel(n=900, k=10, start="2008-01-01", seed=1):
    idx = pd.bdate_range(start, periods=n)
    rng = np.random.default_rng(seed)
    cols = [f"M{i}" for i in range(k)]
    ret = pd.DataFrame(rng.normal(0, 0.01, (n, k)), index=idx, columns=cols)
    roll = pd.DataFrame(False, index=idx, columns=cols)
    return dict(ret=ret, roll=roll), pd.DataFrame(1.0, index=idx, columns=cols)


def test_rank_weights_sum_and_order():
    sig = pd.DataFrame([[1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, np.nan]], columns=list("abcdefghi"))
    w = BR.rank_weights(sig, 8).iloc[0]
    assert w[w > 0].sum() == pytest.approx(1.0) and w[w < 0].sum() == pytest.approx(-1.0)
    assert w["h"] > w["g"] > 0 > w["b"] > w["a"] and w["i"] == 0.0
    assert BR.rank_weights(sig.iloc[:, :7], 8).isna().all().all()            # fewer than 8 signals: no weights


def test_carry_sign_and_months():
    # nearer contract above the farther one = backwardation = positive carry, annualised by the months between them
    c = pd.Series([20240100.0, 20231200.0])
    assert list(BD._months(c)) == [2024 * 12 + 1, 2023 * 12 + 12]
    near, far, yrs = 101.0, 100.0, 1 / 12
    assert (near / far - 1) / yrs == pytest.approx(0.12)


def test_basis_momentum_signal():
    idx = pd.bdate_range("2008-01-01", periods=300)
    lnn = pd.DataFrame({"a": np.full(300, 0.001)}, index=idx)
    lnf = pd.DataFrame({"a": np.full(300, 0.0005)}, index=idx)
    bm = BR.sig_basis_momentum(lnn, lnf)["a"]
    assert bm.iloc[:125].isna().all()
    assert bm.iloc[-1] == pytest.approx(np.exp(0.252) - np.exp(0.126))


def test_timing_costs_and_seal():
    p, cbp = _panel()
    idx = p["ret"].index
    target = pd.DataFrame(0.0, index=idx, columns=p["ret"].columns)
    target["M0"] = 1.0                                                      # always long one unit of M0
    out = BR.run(target, p, cbp, mean=False)
    assert out.index.min() >= pd.Timestamp("2009-01-01")                    # nothing before the warm-up year
    assert BD.in_live(out.index).all()
    # the first live day pays one side on the unit weight at 1 bp, later days pay nothing and earn M0's return
    assert out["cost"].iloc[0] == pytest.approx(1e-4)
    assert out["cost"].iloc[1:].abs().max() == pytest.approx(0.0)
    assert out["gross"].iloc[5] == pytest.approx(p["ret"]["M0"].loc[out.index[5]])
    # a roll day costs two sides on the position
    p["roll"].loc[out.index[10], "M0"] = True
    assert BR.run(target, p, cbp, mean=False)["cost"].loc[out.index[10]] == pytest.approx(2e-4)
    # weights follow the month-end signal with the S2 lag: a signal that flips at a month end earns from the second
    # trading day of the next month
    t2 = target.copy()
    t2.loc[t2.index >= "2009-06-30", "M0"] = -1.0
    o2 = BR.run(t2, p, cbp, mean=False)
    w = o2.attrs["weights"]["M0"]
    july = w["2009-07"]
    assert july.iloc[0] == 1.0 and july.iloc[1] == -1.0 and (july.iloc[1:] == -1.0).all()


def test_sealed_years_have_no_rule_return():
    p, cbp = _panel(n=3200)                                                 # 2008 to 2020
    target = pd.DataFrame(1.0, index=p["ret"].index, columns=p["ret"].columns)
    out = BR.run(target, p, cbp, mean=True)
    assert not ((out.index >= "2014-01-01") & (out.index < "2019-01-01")).any()
    assert (out.index >= "2019-01-01").any()
    with pytest.raises(BD.Sealed):
        BD.guard(pd.Series(1.0, index=pd.bdate_range("2013-12-30", periods=5)))


def test_equal_risk_scaling_uses_only_the_past():
    idx = pd.bdate_range("2009-01-01", periods=400)
    rng = np.random.default_rng(3)
    a = pd.Series(rng.normal(0, 0.01, 400), index=idx)
    b = pd.Series(rng.normal(0, 0.05, 400), index=idx)
    c = BR.combine([a, b])
    assert c.index[0] == idx[60]                                            # 60 days of warm-up, then every day
    a2 = a.copy()
    a2.iloc[-1] = 9.9                                                       # a later value cannot change earlier rows
    assert BR.combine([a2, b]).iloc[:-1].equals(c.iloc[:-1])
    s = BR.scaled(b)
    assert s.dropna().std() == pytest.approx(1.0, abs=0.25)
