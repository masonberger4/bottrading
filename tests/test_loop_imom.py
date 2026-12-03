"""The intraday-momentum table (runs/loop/imom.py, D79)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import imom as IM  # noqa: E402


def _bars():
    idx = pd.date_range("2019-01-07 09:00", "2019-01-18 16:10", freq="1min", tz="America/New_York")
    idx = idx[(idx.dayofweek < 5) & (idx.hour * 60 + idx.minute >= 540) & (idx.hour * 60 + idx.minute <= 970)]
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    day = (idx.normalize() - idx.normalize()[0]).days.to_numpy()
    up = np.where(day % 2 == 0, 1.0, -1.0)                                   # even days open up and keep going, odd days down
    c = 3000.0 + up * (2.0 + (mod - 540) * 0.01)
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + 0.05, "low": np.minimum(o, c) - 0.05, "close": c}, index=idx)


def test_side_is_the_sign_of_yesterdays_close_to_ten_and_both_windows_trade_it():
    ev = IM.build("ES", _bars())
    real = ev[ev["ctrl"] == 0]
    last, mid = real[real["type"] == "im_last"], real[real["type"] == "im_mid"]
    assert len(last) == len(mid) >= 7 and (last["mod"] == 930).all() and (mid["mod"] == 810).all()
    want = np.where((last["date"] - pd.Timestamp("2019-01-07")).dt.days % 2 == 0, 1, -1)
    assert (last["dir"].to_numpy() == want).all() and (mid["dir"].to_numpy() == want).all()
    assert (last["r_a"] > 0).all() and (last["bars_a"] == 29).all() and last["date"].min() > pd.Timestamp("2019-01-07")
    ctl = ev[ev["ctrl"] == 1].merge(real[["zid", "ts", "entry"]], on="zid", suffixes=("", "_real"))
    assert (ctl["ts"] == ctl["ts_real"]).all() and (ctl["entry"] == ctl["entry_real"]).all()


def test_no_bar_after_ten_moves_the_side():
    df = _bars()
    base = IM.build("ES", df)
    mod = (df.index.hour * 60 + df.index.minute).to_numpy()
    df2 = df.copy()
    df2.loc[(mod >= 600) & (mod < 959), ["open", "high", "low", "close"]] += 7.0
    alt = IM.build("ES", df2)
    assert (base[base["ctrl"] == 0]["dir"].to_numpy() == alt[alt["ctrl"] == 0]["dir"].to_numpy()).all()
