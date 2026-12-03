"""Profit lane P5: the turn-of-the-month days are the last day and the first three, and costs are charged on each change."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
import daily_data as DD  # noqa: E402
import s9_tom as S9  # noqa: E402


def _close(n=300, seed=4):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2011-01-03", periods=n)
    return pd.Series(100 * np.cumprod(1 + rng.normal(0.0004, 0.01, n)), index=idx)


def test_turn_days_are_the_last_day_and_the_first_three():
    idx = pd.bdate_range("2011-01-03", "2011-04-29")
    hold = pd.Series(S9.turn_days(idx), index=idx)
    feb = hold["2011-02"]
    assert list(feb.index[feb].strftime("%d")) == ["01", "02", "03", "28"]
    assert hold["2011-03"].sum() == 4 and not hold["2011-03-04"] and hold["2011-03-31"]


def test_returns_and_costs():
    c = _close()
    cash = pd.Series(0.0001, index=c.index)
    out, oth = S9.turn(c, cash), S9.turn(c, cash, other_days=True)
    hold = pd.Series(S9.turn_days(c.index), index=c.index).reindex(out.index)
    e = c.pct_change() - 0.0001
    assert np.allclose(out["gross"][hold], e.reindex(out.index)[hold]) and (out["gross"][~hold] == 0).all()
    assert np.allclose(out["gross"] + oth["gross"], e.reindex(out.index))        # the two groups of days are all the days
    assert np.allclose(out["net"], out["gross"] - out["cost"])
    ch = out["w"].diff().abs().fillna(0.0)
    assert np.allclose(out["cost"], ch * 2.0 / 1e4) and ch.sum() >= 2 * 12
    assert np.allclose(S9.turn(c, cash, cost_mult=2.0)["cost"], 2 * out["cost"])


def test_sleeve_keeps_the_seal():
    df = S9.sleeve_s9()
    assert DD.in_choose(df.index).all() and len(df) > 5000
