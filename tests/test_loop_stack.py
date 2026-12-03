"""Stack-grid table (runs/loop/stack.py): limit fills need a tick through, and nothing reads the touch bar or later."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import stack as S  # noqa: E402


def _flat(n=400, px=100.0):
    o = np.full(n, px)
    return o, o + 0.25, o - 0.25


def test_a_touch_without_a_trade_through_is_not_a_fill():
    o, h, l = _flat(px=101.0)
    l[50] = 100.0                                                    # touches the top of a 99-100 bullish array, no more
    assert S.limit_fill(o, h, l, 50, 300, 100.0, 1, 0.25) == (-1, S.np.nan) or S.limit_fill(o, h, l, 50, 300, 100.0, 1, 0.25)[0] == -1
    assert "tap" not in S.entries(o, h, l, 50, 300, 1, 100.0, 99.0, np.nan, np.nan, 0.25)
    l[60] = 99.75                                                    # a tick through: filled at the level
    assert S.entries(o, h, l, 50, 300, 1, 100.0, 99.0, np.nan, np.nan, 0.25)["tap"] == (60, 100.0)
    l[70] = 99.0                                                     # through the midpoint (99.5) by more than a tick
    got = S.entries(o, h, l, 50, 300, 1, 100.0, 99.0, np.nan, np.nan, 0.25)
    assert got["ce"] == (70, 99.5) and "ote" not in got


def test_short_side_and_gap_open_fill_at_the_open():
    o, h, l = _flat(px=99.0)
    h[40] = 100.0
    assert S.limit_fill(o, h, l, 40, 300, 100.0, -1, 0.25)[0] == -1
    o[45], h[45] = 100.5, 100.75                                     # opens beyond the level: filled at the open
    assert S.limit_fill(o, h, l, 40, 300, 100.0, -1, 0.25) == (45, 100.5)


def test_no_fill_after_the_last_bar():
    o, h, l = _flat(px=101.0)
    l[310] = 99.0
    assert S.limit_fill(o, h, l, 50, 300, 100.0, 1, 0.25)[0] == -1


def test_leg_reads_only_bars_before_the_touch():
    rng = np.random.default_rng(1)
    h = 100 + rng.random(600).cumsum() * 0.01 + 0.5
    l = h - 1.0
    k0, e = 300, 340
    a = S.leg(h, l, k0, e, 1, 5)
    h2, l2 = h.copy(), l.copy()
    h2[e:] += 50.0
    l2[e:] -= 50.0
    assert S.leg(h2, l2, k0, e, 1, 5) == a and S.leg(h2, l2, k0, e, -1, 5) == S.leg(h, l, k0, e, -1, 5)
    lo = l[k0 - 100:k0].min()
    assert a[0] == lo and a[1] == h[k0 - 100 + int(np.argmin(l[k0 - 100:k0])):e].max()


def test_ote_entry_sits_inside_the_array_and_the_zone():
    o, h, l = _flat(n=400, px=110.0)
    # leg 100 -> 110: zone 61.8% = 103.82, 78.6% = 102.14. Array 103-105 overlaps: limit at 103.82
    l[200] = 103.0
    got = S.entries(o, h, l, 150, 300, 1, 105.0, 103.0, 100.0, 110.0, 0.25)
    assert abs(got["ote"][1] - 103.82) < 1e-9 and got["ote"][0] == 200
    # array 106-108 is above the zone: no OTE entry
    assert "ote" not in S.entries(o, h, l, 150, 300, 1, 108.0, 106.0, 100.0, 110.0, 0.25)
