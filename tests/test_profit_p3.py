"""Profit lane P3: the rebalancing signals use only the past, reset as written, and the positions and costs are the rule."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
import daily_data as DD  # noqa: E402
import s7_rebal as S7  # noqa: E402


def _prices(n=400, seed=1):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2011-01-03", periods=n)
    s = pd.Series(100 * np.cumprod(1 + rng.normal(0.0004, 0.011, n)), index=idx)
    b = pd.Series(100 * np.cumprod(1 + rng.normal(0.0001, 0.004, n)), index=idx)
    return s, b


def test_signals_use_only_the_past():
    s, b = _prices()
    base = S7.signals(s, b)
    s2 = s.copy()
    s2.iloc[250:] *= 1.07
    moved = S7.signals(s2, b)
    assert np.allclose(base.iloc[1:250], moved.iloc[1:250])
    assert not np.allclose(base.iloc[250:], moved.iloc[250:])


def test_calendar_resets_after_the_last_day_and_drifts_otherwise():
    s, b = _prices()
    sig = S7.signals(s, b)
    left, since = S7.month_pos(sig.index)
    assert np.allclose(sig["cal"][since == 0].dropna(), 0.0)          # zero at the close of a month's first day
    i = int(np.where(since == 7)[0][2])                               # a mid-month day: one day of drift
    w0 = S7.TARGET + sig["cal"].iloc[i - 1]
    rs, rb = s.pct_change().iloc[i], b.pct_change().iloc[i]
    assert np.isclose(sig["cal"].iloc[i], S7._drift(w0, rs, rb) - S7.TARGET)
    assert np.isclose(S7._drift(0.6, 0.10, 0.0) - 0.6, 0.0226, atol=2e-4)   # the paper's example: +10% gives about +2.26%


def test_threshold_ranges(monkeypatch):
    s, b = _prices()
    monkeypatch.setattr(S7, "DELTAS", (0.0,))
    assert np.allclose(S7.signals(s, b)["thr"].dropna(), 0.0)         # range 0: set back every day
    monkeypatch.setattr(S7, "DELTAS", (1.0,))
    never = S7.signals(s, b)["thr"]                                   # a range never reached: pure drift
    rel = (s / s.iloc[0]) / (b / b.iloc[0])
    assert np.allclose(never.iloc[1:], (0.6 * rel / (0.6 * rel + 0.4) - 0.6).iloc[1:])
    monkeypatch.setattr(S7, "DELTAS", (0.005,))
    one = S7.signals(s, b)["thr"]
    hit = np.where(one.abs().to_numpy()[:-1] >= 0.005)[0]
    assert len(hit) > 5 and np.allclose(one.to_numpy()[hit + 1], 0.0)  # the day after a breach the weight is 60%


def test_weights_follow_section_4():
    s, b = _prices()
    sig = S7.signals(s, b)
    w = S7.weights(sig).dropna()
    left, since = S7.month_pos(sig.index)
    left, since = pd.Series(left, index=sig.index).reindex(w.index), pd.Series(since, index=sig.index).reindex(w.index)
    week, first = left < 5, since == 0
    assert (w["w_cal"][~week & ~first] == 0).all()
    assert np.allclose(w["w_cal"][week], np.sign(-sig["cal"].reindex(w.index)[week]))
    assert np.allclose(w["w_cal"][first & (w.index > w.index[6])],
                       np.sign(sig["cal"].shift(4).reindex(w.index)[first & (w.index > w.index[6])]))
    assert np.allclose(w["w_thr"], -sig["thr"].reindex(w.index) / 0.015)
    assert np.allclose(w["w"], 0.5 * (w["w_thr"] + w["w_cal"]))
    p = S7.weights(sig, shift_days=10).dropna()
    on = p["w_cal"] != 0
    assert on.any() and (left[on.reindex(left.index, fill_value=False)] >= 9).all()   # the placebo never trades a month-end


def test_returns_lag_and_costs():
    s, b = _prices()
    out = S7.front_run(s, b)
    x = s.pct_change() - b.pct_change()
    w = S7.weights(S7.signals(s, b))["w"]
    d = out.index[40]
    prev = out.index[39]
    assert np.isclose(out.loc[d, "gross"], w.loc[prev] * x.loc[d])     # yesterday's weight earns today
    assert np.allclose(out["net"], out["gross"] - out["cost"])
    turn = out["w"].fillna(0).diff().abs().fillna(0.0)
    assert np.allclose(out["cost"].iloc[1:], (4.0 * turn / 1e4 + out["w"].abs() * DD.BORROW_YR / 252).iloc[1:])
    two = S7.front_run(s, b, cost_mult=2.0)
    assert np.allclose(two["cost"], 2 * out["cost"]) and np.allclose(two["gross"], out["gross"])
    late = S7.front_run(s, b, lag=2)
    assert np.isclose(late.loc[d, "gross"], w.loc[out.index[38]] * x.loc[d])


def test_sleeve_keeps_the_seal():
    df = S7.sleeve_s7()
    assert DD.in_choose(df.index).all() and len(df) > 3000
