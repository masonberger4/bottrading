"""The futures loader of the longer choosing period (runs/loop/fut_hist.py, D88): what it refuses, and the roll calendar.
Synthetic frames only: no data file is read here."""
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import fut_hist as FH  # noqa: E402

NY = "America/New_York"


def _frame(stamps):
    idx = pd.DatetimeIndex(stamps).tz_localize(NY)
    n = len(idx)
    return pd.DataFrame({"open": np.full(n, 1100.0), "high": 1101.0, "low": 1099.0, "close": 1100.5, "volume": 10,
                         "adj": 100.0, "instrument_id": 1, "roll": False}, index=idx)


def test_in_choose_edges():
    s = ["2010-08-31 23:59", "2010-09-01 00:00", "2013-12-31 23:59", "2014-01-01 00:00", "2015-06-01 10:00", "2016-01-04 09:30",
         "2018-12-31 23:59", "2019-01-01 00:00", "2022-12-31 23:59", "2023-01-01 00:00", "2026-10-01 10:00"]
    got = FH.in_choose(pd.DatetimeIndex(s).tz_localize(NY)).tolist()
    assert got == [False, True, True, False, False, False, False, True, True, False, False]
    # naive dates are read as New York dates
    assert FH.in_choose(pd.to_datetime(["2013-12-31", "2014-01-01"])).tolist() == [True, False]


@pytest.mark.parametrize("stamp", ["2014-01-02 10:00", "2015-12-31 10:00", "2016-06-01 10:00", "2018-06-01 10:00", "2023-01-03 10:00",
                                   "2026-06-01 10:00", "2010-08-31 10:00"])
def test_guard_refuses_any_sealed_bar(stamp):
    ok = _frame(["2011-03-01 10:00", "2020-03-02 10:00"])
    assert FH.guard(ok) is ok
    with pytest.raises(FH.Sealed):
        FH.guard(_frame(["2011-03-01 10:00", stamp]))


@pytest.mark.parametrize("period", ["2014", "2014-15", "extra", "holdout", "all", "2016-18", "sealed", ""])
def test_periods_refuses_everything_but_the_choose_names(period):
    with pytest.raises(FH.Sealed):
        FH.periods(period)
    assert FH.periods("both") == [("2010-09-01", "2014-01-01"), ("2019-01-01", "2023-01-01")]
    assert FH.periods("early") == [("2010-09-01", "2014-01-01")] and FH.periods("late") == [("2019-01-01", "2023-01-01")]


def test_load_filters_a_file_that_holds_sealed_years(tmp_path, monkeypatch):
    """Even if the engine's file (2016-26) is behind it, load_full returns 2019-22 only; an early file that held 2014 would
    come back cut at 2013."""
    early = _frame(["2010-09-01 09:30", "2013-12-31 15:59", "2014-01-02 09:30", "2015-06-01 09:30"])
    late = _frame(["2016-01-04 09:30", "2018-12-31 15:59", "2019-01-02 09:30", "2022-12-30 15:59", "2023-01-03 09:30"])
    for df in (early, late):
        df.index.name = "ts_event"
    monkeypatch.setattr(FH, "OUT", tmp_path)
    monkeypatch.setattr(FH, "ENGINE", tmp_path)
    early.to_parquet(tmp_path / "ES_1min_fr_2010-09_2013.parquet")
    late[["open", "high", "low", "close", "volume"]].to_parquet(tmp_path / "ES_1min_db.parquet")
    late[["adj", "instrument_id", "roll"]].to_parquet(tmp_path / "ES_1min_dbmeta.parquet")
    got = FH.load_full("ES")
    assert [str(t)[:10] for t in got.index] == ["2010-09-01", "2013-12-31", "2019-01-02", "2022-12-30"]
    assert list(FH.load("ES", "late").columns) == ["open", "high", "low", "close"] and len(FH.load("ES", "late")) == 2
    assert len(FH.load("ES", "early")) == 2
    tr = FH.traded(got)
    assert tr["close"].tolist() == [1000.5] * 4
    with pytest.raises(FH.Sealed):
        FH.load("ES", "extra")
    with pytest.raises(FH.Sealed):
        FH.load("CL")
    with pytest.raises(FH.Sealed):
        FH.traded(late)


def test_no_public_function_reaches_the_sealed_years():
    """The module's source names the sealed raw files in `_chain` only."""
    src = Path(FH.__file__).read_text()
    body = src.split("def _chain(")[1].split("\ndef build(")[0]
    rest = src.replace(body, "")
    assert rest.count('"fut_2010-15"') == 0 and rest.count('"roll_next_2010-15"') == 0
    assert "to_parquet" not in body                      # the chain writes nothing; build writes the guarded frame only


def test_roll_calendar():
    assert FH.third_fri(2010, 9) == dt.date(2010, 9, 17) and FH.third_fri(2015, 12) == dt.date(2015, 12, 18)
    r = FH.roll_times()
    assert len(r) == 22 and str(r[0]) == "2010-09-09 18:00:00-04:00" and str(r[-1]) == "2015-12-10 18:00:00-05:00"
    assert all(t.day_name() == "Thursday" for t in r)
    # the session dated expiry-7 (Friday) is the first on the next contract
    assert FH.target([dt.date(2010, 9, 9), dt.date(2010, 9, 10)]) == [dt.date(2010, 9, 17), dt.date(2010, 12, 17)]
    idx = pd.DatetimeIndex(["2010-09-09 17:59", "2010-09-09 18:00"]).tz_localize(NY)
    assert list(FH.session_date(idx)) == [dt.date(2010, 9, 9), dt.date(2010, 9, 10)]
    assert FH.sym_exp("ESZ0", 2010) == dt.date(2010, 12, 17) and FH.sym_exp("NQH6", 2015) == dt.date(2016, 3, 18)
    assert FH.sym_exp("YMH1", 2010) == dt.date(2011, 3, 18)


def test_cost_is_of_the_traded_price():
    assert FH.cost_bp("ES", [1250.0])[0] == pytest.approx(1.6)          # $10 / ($50 x 1,250)
    assert FH.cost_bp("NQ", [2000.0])[0] == pytest.approx(2.5)
    assert FH.cost_bp("YM", [12500.0])[0] == pytest.approx(1.6)
