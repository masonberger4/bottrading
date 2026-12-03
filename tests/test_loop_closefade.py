"""The close-location fade table (runs/loop/closefade.py, D77): the exact mirror of side.py's pd_close."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import closefade as CF  # noqa: E402
import side as S  # noqa: E402
from test_loop_side import _bars  # noqa: E402


def test_fade_is_the_mirror_of_pd_close_on_the_same_days_and_side_py_is_left_as_it_was():
    df = _bars()
    with_it = S.build("ES", df)
    fade = CF.build("ES", df)
    assert S.sides.__module__ == "side"
    a = with_it[(with_it["ctrl"] == 0) & (with_it["type"] == "pd_close")].set_index("date")
    b = fade[(fade["ctrl"] == 0) & (fade["type"] == "pd_close_fade")].set_index("date")
    assert len(a) > 5 and list(a.index) == list(b.index)
    assert (a["dir"] == -b["dir"]).all() and (a["entry"] == b["entry"]).all() and (b["mod"] == 570).all()
    assert set(fade["type"]) == {"pd_close_fade", "pd2_close_fade"}
