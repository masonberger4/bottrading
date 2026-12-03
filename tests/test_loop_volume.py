"""Improvement loop volume columns (runs/loop/volume.py): nothing may use the event's bar or anything after it."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import volume as V  # noqa: E402


def _bars(days=30, seed=3):
    """`days` weekday sessions of 18:00-16:59 1m bars with random volume."""
    parts = [pd.date_range(d + pd.Timedelta(hours=18), periods=1380, freq="1min", tz="America/New_York")
             for d in pd.bdate_range("2021-03-01", periods=days)]
    idx = parts[0].append(parts[1:])
    return idx, np.random.default_rng(seed).integers(50, 500, len(idx)).astype(float)


def test_no_column_reads_the_event_bar_or_later():
    idx, vol = _bars()
    k = 26 * 1380 + 700                                             # a bar in the middle of day 27
    a = V.features(idx, vol)
    v2 = vol.copy()
    v2[k:] *= 7.0
    b = V.features(idx, v2)
    pd.testing.assert_frame_equal(a.iloc[:k + 1], b.iloc[:k + 1])
    assert not np.allclose(a["rv5"].to_numpy()[k + 1:k + 6], b["rv5"].to_numpy()[k + 1:k + 6], equal_nan=True)


def test_base_is_the_median_of_the_days_before():
    idx, vol = _bars()
    vol[:] = 100.0
    day = 25 * 1380
    vol[day:day + 1380] = 300.0                                     # one day at three times normal
    f = V.features(idx, vol)
    assert np.isnan(f["rv5"].to_numpy()[:V.BASE_MIN * 1380]).all(), "no reading before 10 earlier days exist"
    assert np.allclose(f["rv5"].to_numpy()[day + 5:day + 1380], 3.0)
    assert np.allclose(f["rv_day"].to_numpy()[day + 1:day + 1380], 3.0)
    assert np.allclose(f["rv5"].to_numpy()[day + 1380 + 5:day + 2 * 1380], 1.0), "one heavy day does not move the median"
    assert np.allclose(f["rv5_prev"].to_numpy()[day + 1380 + 5:day + 2 * 1380], 3.0), "the placebo is yesterday's reading"


def test_climax_dry_up_and_divergence():
    idx, vol = _bars()
    vol[:] = 100.0
    k = 22 * 1380 + 600
    vol[k] = 900.0
    f = V.features(idx, vol)
    assert np.isclose(f["vmax5"].to_numpy()[k], 1.0) and np.allclose(f["vmax5"].to_numpy()[k + 1:k + 6], 9.0)
    assert np.isclose(f["vmax5"].to_numpy()[k + 6], 1.0)
    vol[k] = 100.0
    vol[k - 15:k] = 50.0                                            # the 15 bars before k trade at half volume
    f = V.features(idx, vol)
    assert np.isclose(f["rv15_45"].to_numpy()[k], 0.5) and np.isclose(f["rv5"].to_numpy()[k], 0.5)
    assert np.isclose(f["vdry"].to_numpy()[k], 0.5 / ((45 * 100 + 15 * 50) / 6000))


def test_cross_market_ratio_uses_the_same_minute():
    idx, vol = _bars()
    vol[:] = 100.0
    fr = {s: pd.DataFrame({"volume": vol.copy()}, index=idx) for s in V.SYMS}
    k = 22 * 1380 + 600
    fr["ES"].iloc[k - 15:k, 0] = 200.0
    out = V.all_features(fr)
    assert np.isclose(out["ES"]["rv_x"].to_numpy()[k], 2.0)
    assert np.isclose(out["NQ"]["rv_x"].to_numpy()[k], 1.0 / 1.5)
    assert np.isclose(out["ES"]["rv_x"].to_numpy()[k - 15], 1.0)
    assert list(out["ES"].columns) == V.VCOLS
