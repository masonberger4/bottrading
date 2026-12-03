"""The Asian-range raid table on the HistData markets (runs/loop/fxside.py, D75)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import fxside as F  # noqa: E402


def _bars():
    idx = pd.date_range("2019-01-01 17:00", "2019-03-29 16:59", freq="1min", tz="America/New_York")
    idx = idx[idx.dayofweek < 5]
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    c = np.full(len(idx), 1.1000)
    c[(mod >= 1200)] = 1.1000 + 0.0005 * np.sin(np.arange((mod >= 1200).sum()) / 7.0)      # an Asian range 1.0995-1.1005
    c[(mod >= 180) & (mod < 200)] = 1.1010                                                  # London runs the high at 03:00
    c[(mod >= 200) & (mod < 1020)] = 1.0998                                                 # then the day trades back inside the range
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=idx)


def test_raid_of_the_asian_high_is_faded_after_the_raid_bar_and_sides_use_only_earlier_bars():
    ev = F.build("EURUSD", _bars())
    real = ev[ev["ctrl"] == 0]
    fade = real[real["type"] == "ldn_fade"]
    assert len(fade) > 20 and (fade["dir"] == -1).all() and (fade["mod"] == 181).all()      # the bar after the 03:00 raid
    assert np.allclose(fade["entry"], 1.1010) and (fade["r"] > 0).all()
    assert (real[real["type"] == "ldn_end"]["mod"] == 300).all() and (real[real["type"] == "ny_side"]["mod"] == 510).all()
    assert (real[real["type"].isin(["ldn_end", "ny_side"])]["dir"] == -1).all()
    ctl = ev[ev["ctrl"] == 1].merge(real[["zid", "entry", "ts"]], on="zid", suffixes=("", "_real"))
    assert (ctl["entry"] == ctl["entry_real"]).all() and (ctl["ts"] == ctl["ts_real"]).all()
    assert set(ctl["dir"]) == {-1, 1}


def test_no_trade_when_the_first_run_is_before_london():
    df = _bars()
    mod = (df.index.hour * 60 + df.index.minute).to_numpy()
    df.loc[mod == 30, ["high", "close"]] = 1.1020                                           # the high is run at 00:30
    ev = F.build("EURUSD", df)
    assert not (ev["type"] == "ldn_fade").any()
