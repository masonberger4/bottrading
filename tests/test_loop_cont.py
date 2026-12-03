"""The continuation base's table (runs/loop/cont.py, D70)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import cont as C  # noqa: E402


def _candles(rows):
    a = np.asarray(rows, float)
    return a[:, 0], a[:, 1], a[:, 2], a[:, 3], np.arange(len(a))


def _flat(n):
    return [(100, 101, 99, 100)] * n


def test_displacement_close_through_a_swing_high_is_one_event():
    rows = _flat(21) + [(100, 105, 99.5, 100.5), (100, 101, 99, 100), (100, 108, 99.9, 107.5)]
    co, ch, cl, cc, cs = _candles(rows)
    out = C.breaks(co, ch, cl, cc, cs, 10)
    assert out == [(23, 1, 105.0, True)]


def test_a_run_that_closes_back_is_no_trade_and_kills_the_level():
    rows = _flat(21) + [(100, 105, 99.5, 100.5), (100, 101, 99, 100), (100, 106, 99.9, 104), (104, 108, 103.5, 107.5)]
    co, ch, cl, cc, cs = _candles(rows)
    assert C.breaks(co, ch, cl, cc, cs, 10) == []


def test_small_close_through_is_plain_and_old_levels_expire():
    rows = _flat(21) + [(100, 105, 99.5, 100.5), (100, 101, 99, 100), (103, 105.5, 96, 105.2)]
    co, ch, cl, cc, cs = _candles(rows)
    assert C.breaks(co, ch, cl, cc, cs, 10) == [(23, 1, 105.0, False)]
    assert C.breaks(co, ch, cl, cc, cs * 20, 10) == []


def _market(seed=3, days=70):
    idx = pd.date_range("2019-01-01 17:00", periods=days * 1440, freq="1min", tz="America/New_York")
    idx = idx[idx.dayofweek < 5]
    rng = np.random.default_rng(seed)
    c = 1.1 * np.exp(np.cumsum(rng.normal(0, 0.00012, len(idx))))
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.00003, "low": np.minimum(o, c) * 0.99997, "close": c}, index=idx)


def test_finished_trades_do_not_change_when_later_bars_are_cut_off():
    df = _market()
    full = C.build("EURUSD", (df, None))
    real = full[full["ctrl"] == 0]
    assert len(real) > 20 and set(real["tf"]) == {"240m", "D"}
    cut = len(df) * 2 // 3
    part = C.build("EURUSD", (df.iloc[:cut], None))
    part = part[part["ctrl"] == 0]
    pos = pd.Series(np.arange(len(df)), index=df.index)
    done = real[(pos.reindex(real["ts"]).to_numpy() + real["bars"].to_numpy() < cut - 1) & (real["exit"] != 0)]
    assert len(done) > 5
    key = ["tf", "type", "dir", "ts"]
    m = done.merge(part, on=key, suffixes=("", "_p"))
    assert len(m) == len(done)
    assert np.allclose(m["r"], m["r_p"]) and np.allclose(m["entry"], m["entry_p"]) and np.allclose(m["stop_pct"], m["stop_pct_p"])


def test_control_is_same_side_same_month_same_market():
    full = C.build("EURUSD", (_market(), None))
    real = full[full["ctrl"] == 0].set_index("zid")
    ctl = full[full["ctrl"] > 0]
    assert len(ctl) == C.N_CTRL * len(real)
    assert (ctl["dir"].to_numpy() == real.loc[ctl["zid"], "dir"].to_numpy()).all()
    assert (ctl["month"].to_numpy() == real.loc[ctl["zid"], "month"].to_numpy()).all()
    assert ctl["mod"].between(120, 930).all() and real["mod"].between(120, 930).all()
