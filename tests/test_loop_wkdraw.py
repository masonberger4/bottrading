"""The weekly-draw table on the HistData markets (runs/loop/wkdraw.py, D76)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import wkdraw as W  # noqa: E402


def _bars():
    idx = pd.date_range("2018-12-02 17:00", "2019-03-29 16:59", freq="1min", tz="America/New_York")
    sess = (idx + pd.Timedelta(hours=7)).tz_localize(None).normalize()
    idx, sess = idx[sess.dayofweek < 5], sess[sess.dayofweek < 5]
    wd = sess.dayofweek.to_numpy()
    c = np.full(len(idx), 1.1000) + 0.0010 * np.sin(np.arange(len(idx)) / 300.0)           # last week's range 1.0990-1.1010
    wk = ((sess - sess[0]).days // 7).to_numpy()
    c[wd == 0] = 1.0980 - 0.0001 * wk[wd == 0]                                             # each Monday runs last week's low
    c[wd == 1] = 1.0995
    c[wd == 2] = 1.1000
    c[wd >= 3] = 1.1005                                                                    # the week ends higher, under last week's high
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=idx)


def test_low_run_by_tuesday_is_a_long_on_wednesday_toward_last_weeks_high():
    ev = W.build("EURUSD", _bars())
    real = ev[(ev["ctrl"] == 0) & (ev["type"] == "wk_tue")]
    assert len(real) >= 8 and (real["dir"] == 1).all() and (real["mod"] == 120).all()
    assert (real["ts"].dt.dayofweek == 2).all() and (real["level"] > real["entry"]).all() and (real["r"] > 0).all()
    mon = ev[(ev["ctrl"] == 0) & (ev["type"] == "wk_mon")]
    assert (mon["ts"].dt.dayofweek == 1).all() and (mon["dir"] == 1).all()
    ctl = ev[ev["ctrl"] == 1].merge(ev[ev["ctrl"] == 0][["zid", "entry", "ts", "rr"]], on="zid", suffixes=("", "_real"))
    assert (ctl["ts"] == ctl["ts_real"]).all() and np.allclose(ctl["rr"], ctl["rr_real"])
