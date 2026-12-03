"""Cycle 65 (runs/loop/arr_hist.py, D90): rule 5 on the frame, the builder's need for adj, the verdict. No data file is read."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import arr_hist as AH  # noqa: E402

NY = "America/New_York"


def _f(stamps):
    idx = pd.DatetimeIndex(stamps).tz_localize(NY)
    return pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "adj": 0.0}, index=idx)


def test_rule5_keeps_1800_to_1614_and_drops_holiday_sessions():
    got = AH.rule5(_f(["2011-07-01 16:14", "2011-07-01 16:15", "2011-07-01 17:29", "2011-07-01 17:59",    # Friday evening hours
                       "2011-07-03 18:00", "2011-07-04 10:00", "2011-07-04 16:00",                          # the session of July 4
                       "2011-07-04 18:00", "2011-07-05 09:30",                                              # the session of July 5
                       "2012-12-24 12:59", "2012-12-24 18:00", "2012-12-25 09:30", "2012-12-25 18:00"]))    # Christmas
    assert [str(t)[:16] for t in got.index] == ["2011-07-01 16:14", "2011-07-04 18:00", "2011-07-05 09:30", "2012-12-24 12:59", "2012-12-25 18:00"]


def test_builder_refuses_a_frame_without_adj():
    with pytest.raises(AssertionError):
        AH.build_from("ES", _f(["2011-07-01 10:00"]).drop(columns="adj"))


def _row(gap_mk, t_mk, gap_mm, t_mm, r_net=-0.05, t=-3.0, r_2x=-0.1):
    return {"gap_mk": gap_mk, "t_vs_ctrl_mk": t_mk, "gap_mm": gap_mm, "t_vs_ctrl_mm": t_mm, "r_net": r_net, "t": t, "r_2x": r_2x}


def _out(primary, mk=(0.03, 0.03, 0.03), halves=(0.03, 0.03)):
    sub = {s: _row(g, 2.0, g, 2.0) for s, g in zip(("ES", "NQ", "YM"), mk)}
    sub.update({h: _row(g, 2.0, g, 2.0) for h, g in zip(AH.HALVES, halves)})
    sub.update({s: _row(0.03, 2.0, 0.03, 2.0) for s in AH.SIDES})
    return {"primary": primary, "sub": sub}


def test_verdict_lines():
    assert AH.RULE == {"t_ctl_min": 2.0, "gap_min": 0.0235, "mkts_min": 2, "t_fail_below": 1.0, "t_min": 2.0}
    v = AH.verdict(_out(_row(0.04, 3.0, 0.03, 2.5)), AH.RULE)
    assert v["concept"] == "HOLDS" and v["tradeable"] is False                      # holds as a signal, loses after costs
    assert AH.verdict(_out(_row(0.04, 3.0, 0.02, 2.5)), AH.RULE)["concept"].startswith("INCONCLUSIVE")      # under the size line
    assert AH.verdict(_out(_row(0.04, 3.0, 0.03, 1.9)), AH.RULE)["concept"].startswith("INCONCLUSIVE")      # matched t under 2
    assert AH.verdict(_out(_row(0.04, 3.0, 0.03, 2.5), mk=(0.03, -0.01, -0.01)), AH.RULE)["concept"].startswith("INCONCLUSIVE")
    assert AH.verdict(_out(_row(0.04, 3.0, 0.03, 2.5), mk=(0.03, 0.01, -0.01)), AH.RULE)["concept"] == "HOLDS"   # 2 of 3 markets
    assert AH.verdict(_out(_row(0.04, 3.0, 0.03, 2.5), halves=(0.03, -0.001)), AH.RULE)["concept"].startswith("INCONCLUSIVE")
    assert AH.verdict(_out(_row(-0.001, 3.0, 0.03, 2.5)), AH.RULE)["concept"] == "DOES NOT HOLD"
    assert AH.verdict(_out(_row(0.01, 0.9, 0.03, 2.5)), AH.RULE)["concept"] == "DOES NOT HOLD"
    assert AH.verdict(_out(_row(0.04, 3.0, 0.03, 2.5, r_net=0.05, t=2.5, r_2x=0.01),
                           mk=(0.03, 0.03, 0.03)), AH.RULE)["tradeable"] is False       # the markets' net R is negative in _row
