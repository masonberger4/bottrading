"""Cycle 66 power lines (`runs/loop/fut_power4.py`): the per-session table reads only bars 18:00-16:14 and only bars before
each entry for the levels that fix a side."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import fut_hist as FH  # noqa: E402
import fut_power4 as P4  # noqa: E402


def _frame():
    idx = pd.date_range("2019-03-07 18:00", "2019-03-08 17:30", freq="1min", tz=FH.NY)      # Thursday evening to Friday
    mod = np.asarray(idx.hour * 60 + idx.minute)
    idx = idx[(mod >= 1080) | (mod <= 1049)]
    n = len(idx)
    px = 100.0 + np.arange(n) * 0.01
    df = pd.DataFrame({"open": px, "high": px + 0.005, "low": px - 0.005, "close": px, "volume": 1, "adj": 20.0,
                       "instrument_id": 1, "roll": False}, index=idx)
    df.index.name = "ts_event"
    return df


def test_day_table_levels_stop_before_each_entry(monkeypatch):
    df = _frame()
    monkeypatch.setattr(FH, "load_full", lambda sym, period="both": df)
    t = P4.day_table("ES", "late")
    assert list(t.index) == [pd.Timestamp("2019-03-08")]
    r = t.iloc[0]
    at = lambda hhmm: df.loc[pd.Timestamp(f"2019-03-08 {hhmm}", tz=FH.NY)]   # noqa: E731
    assert r["mod_first"] == 1080 and r["o_first"] == df["open"].iloc[0]
    assert r["c_1329"] == at("13:29")["close"] and r["hi_1329"] == at("13:29")["high"]     # nothing from 13:30 on
    assert r["o_1330"] == at("13:30")["open"] and r["mod_1330"] == 810
    assert r["o_0930"] == at("09:30")["open"] and r["hi_on"] == at("09:29")["high"]
    assert r["lo_on"] == df.loc[pd.Timestamp("2019-03-07 20:00", tz=FH.NY)]["low"]         # 20:00, not 18:00
    assert r["c_1559"] == at("15:59")["close"] and r["hi_1559"] == at("15:59")["high"]
    assert r["c_last"] == at("16:14")["close"] and r["hi_full"] == at("16:14")["high"]      # the 16:30-17:29 hour is not read
    assert r["mod_reg_last"] == 959


def test_a_changed_future_does_not_change_the_side_inputs(monkeypatch):
    df = _frame()
    monkeypatch.setattr(FH, "load_full", lambda sym, period="both": df)
    a = P4.day_table("ES", "late").iloc[0]
    df2 = df.copy()
    late = df2.index >= pd.Timestamp("2019-03-08 13:30", tz=FH.NY)
    df2.loc[late, ["open", "high", "low", "close"]] += 50.0
    df2.loc[df2.index[late][0], "open"] = df.loc[df.index[late][0], "open"]                # the entry bar's open is the entry
    monkeypatch.setattr(FH, "load_full", lambda sym, period="both": df2)
    b = P4.day_table("ES", "late").iloc[0]
    for k in ("hi_1329", "lo_1329", "c_1329", "o_1330", "o_0930", "hi_on", "lo_on", "o_first"):
        assert a[k] == b[k]
    assert a["c_1559"] != b["c_1559"]
