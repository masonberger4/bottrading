"""The multi-day simulator and the swing table (runs/loop/swing.py, D51)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import swing as S  # noqa: E402


def _bars(closes, opens=None):
    c = np.asarray(closes, float)
    o = np.r_[c[0], c[:-1]] if opens is None else np.asarray(opens, float)
    return o, np.maximum(o, c) + 0.25, np.minimum(o, c) - 0.25, c


def test_stop_inside_a_bar_is_minus_one():
    o, h, l, c = _bars([100, 100, 99, 97, 96])
    assert S.sim_multi(o, h, l, c, 0, 4, 100.0, 98.0, 104.0, 1) == (-1.0, -1, 3, 0)


def test_gap_through_the_stop_fills_at_the_open():
    o, h, l, c = _bars([100, 100, 95, 95], opens=[100, 100, 95, 95])
    r, code, n, gap = S.sim_multi(o, h, l, c, 0, 3, 100.0, 98.0, 104.0, 1)
    assert (code, n, gap) == (-1, 2, 1) and r == pytest.approx(-2.5)
    r, code, n, gap = S.sim_multi(200 - o, 200 - l, 200 - h, 200 - c, 0, 3, 100.0, 102.0, 96.0, -1)   # mirrored short
    assert (code, gap) == (-1, 1) and r == pytest.approx(-2.5)


def test_gap_through_the_target_gives_no_windfall():
    o, h, l, c = _bars([100, 100, 110, 110], opens=[100, 100, 110, 110])
    assert S.sim_multi(o, h, l, c, 0, 3, 100.0, 98.0, 104.0, 1) == (2.0, 1, 2, 0)


def test_time_exit_and_entry_bar_rule():
    o, h, l, c = _bars([100, 101, 101.5])
    r, code, n, _ = S.sim_multi(o, h, l, c, 0, 2, 100.0, 98.0, 104.0, 1)
    assert (code, n) == (0, 2) and r == pytest.approx(0.75)
    o, h, l, c = _bars([100, 100])
    h[0], l[0] = 105.0, 97.0                                  # the entry bar holds both: the stop counts, not the target
    assert S.sim_multi(o, h, l, c, 0, 1, 100.0, 98.0, 104.0, 1)[:2] == (-1.0, -1)


def test_a_touch_without_a_trade_through_is_no_fill():
    lows = np.array([101.0, 100.0, 100.0, 99.75, 99.0])
    assert S.fill_bar(lows[:3], 100.0, 1, 0.25) == -1                   # touched twice, never traded through
    assert S.fill_bar(lows, 100.0, 1, 0.25) == 3
    highs = np.array([99.0, 100.0, 100.25])
    assert S.fill_bar(-highs[:2], 100.0, -1, 0.25) == -1 and S.fill_bar(-highs, 100.0, -1, 0.25) == 2


def _fake(days=70, seed=3):
    """A random walk on the futures clock (18:00 to 16:59 New York, weekdays), with one roll and a constant adjustment."""
    rng = np.random.default_rng(seed)
    idx = []
    for d in pd.bdate_range("2021-01-04", periods=days):
        start = (d - pd.Timedelta(days=1)).tz_localize("America/New_York") + pd.Timedelta(hours=18)
        idx.append(pd.date_range(start, periods=1380, freq="1min"))
    idx = idx[0].append(idx[1:])
    c = 4000 + np.cumsum(rng.normal(0, 1.2, len(idx)))
    o = np.r_[c[0], c[:-1]]
    df = pd.DataFrame({"open": o, "high": np.maximum(o, c) + rng.random(len(idx)), "low": np.minimum(o, c) - rng.random(len(idx)),
                       "close": c}, index=idx)
    meta = pd.DataFrame({"adj": 500.0, "roll": False}, index=idx)
    meta.iloc[1380 * 30, meta.columns.get_loc("roll")] = True
    return df, meta


def test_table_rules_and_no_lookahead():
    df, meta = _fake()
    ev = S.build("ES", df, meta)
    assert len(ev) and set(ev["fam"]) == {"ote", "irl"}
    assert (ev["risk_a_pct"] >= 100 * S.FLOOR - 1e-9).all()                    # no stop under 0.5% of the traded price
    assert ev["rr_a"].between(S.RR_MIN, S.RR_MAX).all() and ev["mod"].between(120, 930).all()
    assert (ev.loc[ev["gap"] == 1, "r_a"] < -1).all() and (ev["r_a"] >= -1).sum() > 0
    real, ctrl = ev[ev["ctrl"] == 0], ev[ev["ctrl"] == 1]
    assert len(real) == len(ctrl) and (real["dir"].to_numpy() == -ctrl["dir"].to_numpy()).all()
    usd = ev["cost_a"] * ev["risk_a_pct"] / 100 * (ev["entry"] - 500.0) * 50          # round trips paid, in dollars
    assert (ev["rolls"] > 0).any() and np.allclose(usd, 10.0 * (1 + ev["rolls"]))
    # a trade that is over before the cut is the same when the data ends at the cut
    cut = 1380 * 50
    ev2 = S.build("ES", df.iloc[:cut], meta.iloc[:cut])
    key = ["fam", "type", "tf", "ts", "ctrl", "dir"]
    over = df.index.get_indexer(ev["ts"]) + np.maximum(ev["bars_a"], ev["bars_b"]) < cut - 1380 * 2
    done = ev[over & (ev["exit_a"] != 0) & (ev["exit_b"] != 0) & ~ev["type"].str.endswith("_pl")]      # placebos draw random numbers
    m = done.merge(ev2, on=key, suffixes=("", "_2"))
    assert len(m) > 20 and len(m) == len(done)
    for col in ("entry", "r_a", "r_b", "rr_a", "risk_a_pct"):
        assert np.allclose(m[col], m[col + "_2"])
