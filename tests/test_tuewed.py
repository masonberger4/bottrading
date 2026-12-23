"""Mase's Tuesday-to-Wednesday ES hold (runs/tuewed): calendar, early closes and arithmetic on synthetic bars."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs/tuewed"))
import tuewed as T  # noqa: E402


def test_a_holiday_on_either_day_skips_the_trade_and_monday_does_not_matter():
    s = pd.bdate_range("2021-03-01", "2021-03-26")
    s = s.drop(pd.to_datetime(["2021-03-02", "2021-03-10", "2021-03-15"]))    # a Tuesday, a Wednesday, a Monday
    h = T.holds(s)
    assert list(h.loc[h["hold"] == "Tue-Wed", "entry"]) == list(pd.to_datetime(["2021-03-16", "2021-03-23"]))
    f = h[h["hold"] == "Fri-Mon"]
    assert ((f["exit"] - f["entry"]).dt.days == 3).all()


def test_marks_use_1559_and_1259_on_an_early_close():
    full = pd.date_range("2021-03-02 09:30", "2021-03-02 16:10", freq="min", tz="America/New_York")
    half = pd.date_range("2021-03-03 09:30", "2021-03-03 13:14", freq="min", tz="America/New_York")
    i = full.append(half)
    m = T.marks(pd.DataFrame({"open": np.arange(len(i), dtype=float), "instrument_id": 1}, index=i), pd.to_datetime(["2021-03-02", "2021-03-03"]))
    assert m["open"].tolist() == [389.0, len(full) + 209.0] and m["early"].tolist() == [False, True]


def test_a_full_day_with_no_1559_bar_has_no_price():
    i = pd.date_range("2021-03-02 09:30", "2021-03-02 15:00", freq="min", tz="America/New_York")
    m = T.marks(pd.DataFrame({"open": 1.0, "instrument_id": 1}, index=i), pd.to_datetime(["2021-03-02"]))
    assert m["open"].isna().all()


def test_summary_drawdown_counts_a_loss_from_the_start():
    s = T.summary(pd.Series([-5.0, 3.0, -4.0, 10.0]))
    assert s["drawdown"] == -6.0 and s["total"] == 4.0 and s["win"] == 0.5
