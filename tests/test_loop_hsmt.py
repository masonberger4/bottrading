"""The daily-liquidity SMT swing table (runs/loop/hsmt.py, D81)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import hsmt as H  # noqa: E402


def _daily(lows, highs):
    d = pd.date_range("2019-01-01", periods=len(lows), freq="B").values.astype("datetime64[D]")
    dd = pd.DataFrame({"k16": 1, "e": 2, "hi": highs, "lo": lows, "hi16": highs, "lo16": lows}, index=d)
    dd["H5"] = dd["hi"].rolling(H.LOOK).max().shift(1)
    dd["L5"] = dd["lo"].rolling(H.LOOK).min().shift(1)
    dd["rng20"] = 10.0
    dd["took_low"], dd["took_high"] = dd["lo16"] < dd["L5"], dd["hi16"] > dd["H5"]
    return dd


def test_divergence_is_one_or_two_markets_and_confirmation_is_all_three():
    flat = [100.0] * 8
    hi = [110.0] * 8
    one = flat[:6] + [99.0, 100.0]            # takes the five-session low on day 6 only
    both = flat[:6] + [99.0, 98.0]            # day 6 and day 7
    sig = H.signals({"ES": _daily(both, hi), "NQ": _daily(one, hi), "YM": _daily(flat[:7] + [98.0], hi)})
    got = {(str(r.date)[:10], r.type, r.dir) for r in sig.itertuples()}
    days = pd.date_range("2019-01-01", periods=8, freq="B")
    assert (str(days[6])[:10], "smt_d", 1) in got           # ES and NQ took the low, YM did not
    assert (str(days[7])[:10], "smt_d", 1) in got           # ES and YM took a lower low, NQ held
    allthree = flat[:6] + [99.0, 100.0]
    sig = H.signals({s: _daily(allthree, hi) for s in H.SYMS})
    assert list(sig["type"]) == ["conf_d"] and list(sig["dir"]) == [1]


def test_a_day_that_takes_both_sides_is_no_signal():
    lo = [100.0] * 6 + [99.0]
    hi = [110.0] * 6 + [111.0]
    flat_lo, flat_hi = [100.0] * 7, [110.0] * 7
    sig = H.signals({"ES": _daily(lo, flat_hi), "NQ": _daily(flat_lo, hi), "YM": _daily(flat_lo, flat_hi)})
    assert len(sig) == 0
