"""The direction-rule table (runs/loop/side.py, D73)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import side as S  # noqa: E402


def _bars(days=45, seed=9):
    idx = pd.date_range("2019-01-01 18:00", periods=days * 1440, freq="1min", tz="America/New_York")
    idx = idx[(idx.hour != 17) & (idx.dayofweek < 5)]
    c = 3000 + np.cumsum(np.random.default_rng(seed).normal(0, 0.6, len(idx)))
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + 0.25, "low": np.minimum(o, c) - 0.25, "close": c}, index=idx)


def test_side_is_fixed_before_0930_and_unchanged_when_later_bars_are_cut():
    df = _bars()
    full = S.build("ES", df)
    real = full[full["ctrl"] == 0]
    assert set(real["type"]) >= {"pd_untaken", "pd2_untaken", "org_fill", "d3", "pd20_disc"} and (real["mod"] == 570).all()
    day = real["date"].unique()[len(real["date"].unique()) // 2]
    ts = real[real["date"] == day]["ts"].iloc[0]
    part = S.build("ES", df[df.index <= ts + pd.Timedelta(hours=7)])            # that day to 16:30, nothing later
    a = real[real["date"] <= day].set_index(["date", "type"])[["dir", "entry", "r_a", "r_b"]]
    b = part[part["ctrl"] == 0].set_index(["date", "type"])[["dir", "entry", "r_a", "r_b"]]
    assert a.index.equals(b.index) and np.allclose(a.to_numpy(), b.to_numpy())
    only = df[df.index <= ts]                                                    # nothing after the 09:30 bar: no flat bar, no trade
    b2 = S.build("ES", only)
    assert day not in set(b2["date"])


def test_rules_on_a_hand_made_session():
    n = 1000
    mod = np.r_[np.arange(1080, 1440), np.arange(0, n - 360)]
    o = np.full(n, 100.0); h = o + 0.1; l = o - 0.1; c = o.copy()
    e = int(np.flatnonzero(mod == 570)[0])
    l[int(np.flatnonzero(mod == 150)[0])] = 97.5                                # London runs under Asia's low and yesterday's low
    out = S.sides(o, h, l, c, mod, 0, e, (103.0, 98.0, 102.5), (104.0, 96.0, 100.0), 110.0, 96.0, 101.0, 102.5, 101.0)
    assert out["pd_untaken"][0] == 1 and "pd2_untaken" not in out and "pd_near" not in out
    assert out["asia_raid"][0] == 1 and out["org_fill"][0] == 1 and out["d3"][0] == 1
    assert out["pd20_disc"][0] == 1 and out["pd_close"][0] == 1
