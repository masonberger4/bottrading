import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import lasthr as P  # noqa: E402

O = np.array([10.0, 10.25, 10.0, 10.5, 10.5, 10.25, 9.25, 9.5, 11.4, 11.0])
H = np.array([10.5, 10.5, 10.75, 11.0, 10.75, 10.25, 9.75, 11.5, 11.6, 11.2])
L = np.array([9.75, 9.5, 9.75, 10.25, 10.0, 9.0, 9.25, 9.5, 10.5, 10.0])
C = np.array([10.25, 10.0, 10.5, 10.5, 10.25, 9.25, 9.5, 11.4, 11.0, 10.5])


def test_sweep_shift_and_gap_long():
    # swing low 9.50 at bar 1 is taken at bar 5, bar 7 trades through the swing high 11.00 of bar 3, bars 6-8 leave a gap
    sb = P.setup_b(O, H, L, C, 0, 4, 10, 0.25)
    assert (sb["d"], sb["s"], sb["lb"], sb["m"], sb["zone"]) == (1, 5, 5, 7, "fvg")
    assert (sb["lvl"], sb["stop"], sb["live"], sb["mk"]) == (10.5, 8.75, 9, 9)       # limit at the gap's top, rests from the second bar after the shift bar


def test_short_is_the_mirror_and_side_filter():
    sb = P.setup_b(-O, -L, -H, -C, 0, 4, 10, 0.25)
    assert (sb["d"], sb["s"], sb["m"], sb["lvl"], sb["stop"]) == (-1, 5, 7, -10.5, -8.75)
    sb = P.setup_b(O, H, L, C, 0, 4, 10, 0.25, side=-1)                            # shorts only: bar 7 takes the 11.00 high, no shift follows
    assert (sb["d"], sb["s"], sb["m"]) == (-1, 7, None)


def test_no_shift_inside_the_window_is_no_setup():
    sb = P.setup_b(O, H, L, C, 0, 4, 7, 0.25)
    assert sb["m"] is None
