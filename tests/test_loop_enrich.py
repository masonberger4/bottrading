"""Improvement loop context columns (runs/loop/enrich.py): nothing may use the touch bar or later."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import enrich as R  # noqa: E402


def _frames(n=400):
    idx = pd.date_range("2021-03-01 18:00", periods=n, freq="1min", tz="America/New_York")
    base = np.full(n, 100.0)
    out = {}
    for s in R.SYMS:
        f = pd.DataFrame({"open": base, "high": base + 1, "low": base - 1, "close": base}, index=idx)
        out[s] = f
    return idx, out


def test_smt_needs_one_market_to_make_the_low_and_one_to_hold():
    idx, fr = _frames()
    fr["ES"].iloc[200, fr["ES"].columns.get_loc("low")] = 90.0          # ES alone makes a new session low at bar 200
    grid, lo, hi = R.new_extremes(fr, n=60)
    f = R.bar_features("NQ", fr["NQ"], grid, lo, hi, pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="America/New_York")))
    smt = f["smt_bull"].to_numpy()
    assert not smt[:201].any(), "the low at bar 200 must not be visible at or before bar 200"
    assert smt[201:261].all() and not smt[262:].any(), "visible for the 60 minutes after it, then gone"
    assert not f["self_lo"].to_numpy().any() and not f["smt_bear"].to_numpy().any()
    fr["NQ"].iloc[200, 2] = 90.0
    fr["YM"].iloc[200, 2] = 90.0                                         # all three make it: no divergence
    grid, lo, hi = R.new_extremes(fr, n=60)
    assert not (np.vstack([lo[s] for s in R.SYMS]).any(0) & ~np.vstack([lo[s] for s in R.SYMS]).all(0)).any()


def test_session_extremes_exclude_the_touch_bar():
    idx, fr = _frames()
    fr["ES"].iloc[50, 2] = 80.0
    grid, lo, hi = R.new_extremes(fr)
    f = R.bar_features("ES", fr["ES"], grid, lo, hi, pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="America/New_York")))
    assert f["run_lo"].iloc[50] == 99.0 and f["run_lo"].iloc[51] == 80.0


def test_fresh_60_minute_low_is_seen_only_after_it_happens():
    idx, fr = _frames()
    fr["ES"].iloc[200, 2] = 90.0
    grid, lo, hi = R.new_extremes(fr)
    f = R.bar_features("ES", fr["ES"], grid, lo, hi, pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="America/New_York")))
    lsw = f["lsw_lo"].to_numpy()
    assert not lsw[:201].any() and lsw[201:206].all() and not lsw[206:].any()
    assert not f["lsw_hi"].to_numpy().any() and not f["brk_lo"].to_numpy()[:201].any()
