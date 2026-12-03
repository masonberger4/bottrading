"""The held-to-the-close table of the 15m promoted arrays (runs/loop/wide.py, D82)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import events as E  # noqa: E402
import wide as W  # noqa: E402


def _bars(drift):
    idx = pd.date_range("2019-01-07 02:00", "2019-01-07 16:10", freq="1min", tz="America/New_York")
    c = 3000.0 + drift * np.arange(len(idx))
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=idx)


def _rows(df, minutes, dirs, pre=None, year="2019"):
    ts = [df.index[m] for m in minutes]
    entry = np.array([df["open"].iloc[m] for m in minutes])
    n = len(ts)
    ev = pd.DataFrame({"sym": "ES", "zid": np.arange(n), "ctrl": 0, "type": "fvg", "tf": "15m", "dir": dirs, "ts": ts,
                       "date": pd.Timestamp(f"{year}-01-07"), "entry": entry, "pre": pre or [False] * n,
                       "cost_b": 10.0 / 50.0 / (E.FIX_PCT * entry)})
    h, l, c = (df[k].to_numpy(float) for k in ("high", "low", "close"))
    fl = int(np.flatnonzero((df.index.hour * 60 + df.index.minute) == E.T_FLAT)[0])
    ev["r_b"] = [E.simulate(h, l, c, m, fl, e, e - d * E.FIX_PCT * e, d)[0] for m, e, d in zip(minutes, entry, dirs)]
    return ev, pd.DataFrame({"news_big": [0] * n})


def test_wide_trade_has_no_target_a_half_percent_stop_and_is_flat_at_1559():
    df = _bars(0.05)                                                  # rises 0.05 a minute: 42 points by 15:59
    ev, ctx = _rows(df, [60, 300], [1, -1])
    out, ctx2 = W.make("ES", df, ev, ctx)
    long_, short = out.iloc[0], out.iloc[1]
    close = df["close"].iloc[839]
    assert long_["exit_a"] == 0 and long_["bars_a"] == 839 - 60
    assert long_["r_a"] == pytest.approx((close - long_["entry"]) / (0.005 * long_["entry"]))
    assert long_["r_a"] > 2.0                                         # past where the 2R target of r_b would have ended it
    assert short["r_a"] == -1.0 and short["exit_a"] == -1             # 15 points against a short is the 0.50% stop
    assert out["cost_a"].to_numpy() == pytest.approx(out["cost_b"].to_numpy() * 0.4)
    assert (out["r_b"] == ev["r_b"]).all() and (out["risk_a_pct"] == 0.5).all()


def test_first_is_the_earliest_touch_that_is_not_pre_and_other_years_are_dropped():
    df = _bars(0.01)
    ev, ctx = _rows(df, [200, 90, 90, 400], [1, 1, -1, 1], pre=[False, True, False, False])
    _, ctx2 = W.make("ES", df, ev, ctx)
    assert ctx2["first"].tolist() == [0, 0, 1, 0]
    ev18, ctx18 = _rows(df, [200], [1], year="2018")
    out18, _ = W.make("ES", df, ev18, ctx18)
    assert len(out18) == 0


def test_build_refuses_when_the_walk_does_not_reproduce_r_b():
    df = _bars(0.05)
    ev, ctx = _rows(df, [60], [1])
    ev["r_b"] = ev["r_b"] + 0.5
    with pytest.raises(AssertionError):
        W.make("ES", df, ev, ctx)
