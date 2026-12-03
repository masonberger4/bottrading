"""ICT's calendar rules as columns (runs/loop/newsday.py, D52)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import newsday as N  # noqa: E402


def _cols(stamps):
    ts = pd.Series(pd.DatetimeIndex(stamps).tz_localize("America/New_York"))
    return N.columns(ts, (ts.dt.hour * 60 + ts.dt.minute).to_numpy())


def test_nfp_week_and_release_clock():
    # NFP on Friday 2022-10-07; CPI on Thursday 2022-10-13 at 08:30
    c = _cols(["2022-10-03 10:00", "2022-10-05 10:59", "2022-10-05 11:00", "2022-10-07 09:40", "2022-10-13 08:00",
               "2022-10-13 09:35", "2022-10-12 10:30", "2022-10-10 10:30"])
    assert list(c["nfp_wk"]) == [1, 1, 1, 1, 0, 0, 0, 0]
    assert list(c["nfp_ok"]) == [1, 1, 0, 0, 0, 0, 0, 0]
    assert c["since_rel"][3] == 70 and c["rel_am"][3] == 1            # 70 minutes after the 08:30 employment report
    assert c["since_rel"][4] == -1 and c["since_rel"][5] == 65        # before / after the 08:30 CPI
    assert c["ict_off"][2] == 1 and c["ict_off"][0] == 0
    assert c["ict_off"][6] == 1                                       # the day before CPI
    assert c["wk_pos"][7] == "pre_mid"                                # Monday; the week's first Destroyer (PPI) is on Wednesday


def test_week_position():
    # week of 2022-11-07: CPI Thursday 11-10 is the first Destroyer -> Monday / Tuesday are 'pre_late'
    c = _cols(["2022-11-07 10:00", "2022-11-08 10:00", "2022-11-09 10:00"])
    assert list(c["wk_pos"]) == ["pre_late", "pre_late", "none"]
    # FOMC decision 2022-09-21 at 14:00: the clock restarts at the decision; the next morning is a stand-aside
    c = _cols(["2022-09-21 14:45", "2022-09-22 10:00", "2022-09-22 12:30"])
    assert c["since_rel"][0] == 45 and list(c["ict_off"][1:]) == [1, 0]
