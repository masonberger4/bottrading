"""Profit lane P6: the 7-year note built from a yield curve earns carry on a flat curve and loses duration x the
yield change on a shift; holes earn nothing; S4's rule is applied unchanged; the seal holds."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
import daily_data as DD  # noqa: E402
import s4_long as SL  # noqa: E402
import s4_s6 as S46  # noqa: E402


def _idx(n=260):
    return pd.bdate_range("1975-01-02", periods=n)


def test_svensson_is_nelson_siegel_without_the_second_hump_and_adds_it_with():
    idx = _idx(3)
    p = pd.DataFrame({"BETA0": 6.0, "BETA1": -2.0, "BETA2": 1.5, "BETA3": 0.0, "TAU1": 2.0, "TAU2": -999.99}, index=idx)
    x = 7.0 / 2.0
    ns = 6.0 - 2.0 * (1 - np.exp(-x)) / x + 1.5 * ((1 - np.exp(-x)) / x - np.exp(-x))
    assert np.allclose(SL.svensson(7.0, p), ns)
    q = p.assign(BETA3=0.8, TAU2=10.0)
    x2 = 7.0 / 10.0
    assert np.allclose(SL.svensson(7.0, q), ns + 0.8 * ((1 - np.exp(-x2)) / x2 - np.exp(-x2)))
    assert np.allclose(SL.svensson(pd.Series(7.0, index=idx), q), SL.svensson(7.0, q))


@pytest.mark.parametrize("comp", ["cc", "annual"])
def test_zero_note_earns_carry_on_a_flat_curve_and_loses_duration_on_a_shift(comp):
    idx = _idx()
    y = pd.Series(5.0, index=idx)
    r = SL.zero_returns(y, y, comp)
    days = SL._dt(idx)
    carry = np.exp(0.05 * days / 365) - 1 if comp == "cc" else 1.05 ** (days / 365) - 1
    assert np.isnan(r.iloc[0]) and np.allclose(r.iloc[1:], carry.iloc[1:])
    y2 = y.copy()
    y2.iloc[100:] += 0.01                                         # one basis point up on day 100, for good
    r2 = SL.zero_returns(y2, y2, comp)
    dur = 7.0 if comp == "cc" else 7.0 / 1.05
    assert r2.iloc[100] - r.iloc[100] == pytest.approx(-dur * 1e-4, rel=0.02)
    assert np.allclose(r2.drop(idx[100]).iloc[1:], r.drop(idx[100]).iloc[1:], atol=1e-6)   # only the carry differs after


def test_aged_yield_slides_down_the_line_between_the_two_maturities():
    idx = _idx(5)
    hi, lo = pd.Series(6.0, index=idx), pd.Series(5.0, index=idx)
    a = SL.aged(hi, lo, 1.0)
    assert a.iloc[1] == pytest.approx(6.0 - 1 / 365) and a.iloc[2] == pytest.approx(6.0 - (idx[2] - idx[1]).days / 365)


def test_par_note_earns_carry_on_a_flat_curve_and_loses_duration_on_a_shift():
    idx = _idx()
    y = pd.Series(6.0, index=idx)
    r = SL.par_returns(y, y)
    days = SL._dt(idx)
    assert np.allclose(r.iloc[1:], (1.03 ** (2 * days / 365) - 1).iloc[1:], atol=1e-9)
    y2 = y.copy()
    y2.iloc[100:] += 0.01
    r2 = SL.par_returns(y2, y2)
    c, v = 0.03, 1 / 1.03
    mod = sum(k / 2 * c * v ** k for k in range(1, 15)) + 7 * v ** 14     # Macaulay, years
    assert r2.iloc[100] - r.iloc[100] == pytest.approx(-mod / 1.03 * 1e-4, rel=0.02)


def test_a_hole_earns_nothing_and_the_index_is_flat_over_it():
    idx = _idx(30).delete(range(10, 18))                         # eight business days missing: a 14-day hole
    y = pd.Series(5.0, index=idx)
    r = SL.zero_returns(y, y)
    assert np.isnan(r.iloc[10]) and r.iloc[11] > 0
    close = SL.as_close(r)
    assert close.iloc[10] == close.iloc[9] and close.iloc[0] == 1.0


def test_the_rule_is_s4s_month_end_on_the_notes_index():
    idx = _idx()
    rng = np.random.default_rng(6)
    r = pd.Series(rng.normal(0.0002, 0.004, len(idx)), index=idx)
    cash = pd.Series(0.0001, index=idx)
    out = S46.month_end(SL.as_close(r), cash)
    hold = pd.Series(S46.last_days(idx), index=idx).reindex(out.index)
    assert np.allclose(out["gross"][hold], (r - 0.0001).reindex(out.index)[hold])
    assert (out["gross"][~hold] == 0).all() and hold.groupby(out.index.to_period("M")).sum().max() == 3


def test_sleeves_keep_choose_dates_only_and_only_the_loader_names_the_raw_folder(monkeypatch):
    idx = pd.bdate_range("2012-01-02", "2019-12-31")
    rng = np.random.default_rng(7)
    monkeypatch.setattr(SL, "note_returns", lambda m: pd.Series(rng.normal(0, 0.004, len(idx)), index=idx))
    monkeypatch.setattr(SL, "cash", lambda m, i: pd.Series(0.0, index=i))
    out = SL.sleeve("US")
    assert DD.in_choose(out.index).all() and out.index.max().year == 2019 and (out.index.year != 2016).all()
    assert SL.sleeve("US", end="2012-12-31").index.max() <= pd.Timestamp("2012-12-31")
    for p in (ROOT / "runs" / "profit").glob("*.py"):
        if p.name != "curve_data.py":
            assert "long_hist" not in p.read_text(), p.name
