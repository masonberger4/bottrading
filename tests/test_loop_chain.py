"""Loop chain table (D55): the order rules of the exit and of the chain itself."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import chain as K  # noqa: E402


def _arr(bars):
    o, h, l, c = (np.array(x, float) for x in zip(*bars))
    return h, l, o, c


def test_stop_goes_before_target_and_steps():
    # short from 100, stop 102, target 96. bar 1 touches both the stop and the target: the stop goes first
    H, L, O, C = _arr([(100, 100.5, 99.5, 100), (100, 102, 96, 99)])
    assert K.sim_steps(H, L, O, C, 0, 1, 100.0, 102.0, 96.0) == (-1.0, -1)
    # bar 1 reaches halfway (98) and the old stop in the same bar: still the full stop
    H, L, O, C = _arr([(100, 100.5, 99.5, 100), (100, 102, 98, 99)])
    assert K.sim_steps(H, L, O, C, 0, 1, 100.0, 102.0, 96.0) == (-1.0, -1)
    # halfway in bar 1, then the cut stop (101.5) in bar 2: -0.75 R; without steps the trade is still open
    H, L, O, C = _arr([(100, 100.5, 99.5, 100), (100, 100, 98, 98.5), (98.5, 101.6, 98.5, 101)])
    assert K.sim_steps(H, L, O, C, 0, 2, 100.0, 102.0, 96.0) == (-0.75, -2)
    assert K.sim_steps(H, L, O, C, 0, 2, 100.0, 102.0, 96.0, steps=False) == (-0.5, 0)
    # 75% (97) in bar 1, back to the entry in bar 2: break-even
    H, L, O, C = _arr([(100, 100.5, 99.5, 100), (100, 100, 97, 97.5), (97.5, 100.1, 97.5, 100)])
    assert K.sim_steps(H, L, O, C, 0, 2, 100.0, 102.0, 96.0) == (0.0, -2)
    # the entry bar can stop out but cannot reach the target
    H, L, O, C = _arr([(100, 100.5, 95, 96), (96, 97, 95.5, 96.5)])
    assert K.sim_steps(H, L, O, C, 0, 1, 100.0, 102.0, 96.0)[1] == 1


def test_chain_needs_the_run_then_the_break_then_the_gap():
    # flat, a swing low at bar 3 (99), run of the level 101 at bar 6, break of 99 with a wide candle at bar 8 leaving a gap, return at bar 10
    bars = [(100, 100.4, 99.8, 100)] * 2 + [(100, 100.2, 99.5, 99.6), (99.6, 99.9, 99.0, 99.8), (99.8, 100.5, 99.7, 100.4),
            (100.4, 100.9, 100.3, 100.8), (100.8, 101.5, 100.7, 101.2), (101.2, 101.3, 100.6, 100.7), (100.7, 100.7, 98.0, 98.2),
            (98.2, 100.2, 98.0, 100.0), (100.0, 100.5, 99.5, 99.6), (99.6, 99.7, 99.0, 99.2)]
    H, L, O, C = _arr(bars)
    n = len(H)
    rngm = np.full(n, 0.5)
    sl = np.flatnonzero((L[1:-1] < L[:-2]) & (L[1:-1] < L[2:])) + 1
    conf = np.full(n, -1)
    conf[sl + 1] = sl
    last_sl = np.maximum.accumulate(conf)
    res = K.run_chain(H, L, O, rngm, last_sl, 5, n, n, 101.0, 0.25)
    # gap between the low of bar 7 (100.6) and the high of bar 9 (100.2), known after bar 9; its near edge 100.2 is in the premium half of 101.5 .. 98.0
    assert (res["s"], res["m"], res["f"], res["entry"]) == (6, 6, 10, 100.2)
    assert K.run_chain(H, L, O, rngm, last_sl, 5, n, n, 102.0, 0.25) is None                 # the level is never run: no chain
    assert "dead" in K.run_chain(H, L, O, np.full(n, 5.0), last_sl, 5, n, n, 101.0, 0.25)   # the same break without displacement
    assert "dead" in K.run_chain(H, L, O, rngm, last_sl, 5, n, 10, 101.0, 0.25)             # the order is pulled before bar 10: no fill


def test_no_fill_before_the_break():
    # run of 101 at bar 6 (high 101.5); bars 6-8 leave a gap (low of 6 = 100.9, high of 8 = 100.5) BEFORE the swing low 99 breaks;
    # bar 9 trades back into that gap, the break only comes at bar 10: the early gap is used up, there is no fill at bar 9
    bars = [(100, 100.4, 99.8, 100)] * 2 + [(100, 100.2, 99.5, 99.6), (99.6, 99.9, 99.0, 99.8), (99.8, 100.5, 99.7, 100.4),
            (100.4, 100.9, 100.3, 100.8), (100.8, 101.5, 100.9, 101.2), (101.2, 101.2, 99.6, 99.8), (99.8, 100.5, 99.5, 100.4),
            (100.4, 100.9, 100.2, 100.3), (100.3, 100.3, 98.0, 98.2), (98.2, 98.4, 97.9, 98.0), (98.0, 100.95, 97.9, 100.9)]
    H, L, O, C = _arr(bars)
    n = len(H)
    sl = np.flatnonzero((L[1:-1] < L[:-2]) & (L[1:-1] < L[2:])) + 1
    conf = np.full(n, -1)
    conf[sl + 1] = sl
    res = K.run_chain(H, L, O, np.full(n, 0.5), np.maximum.accumulate(conf), 5, n, n, 101.0, 0.25)
    assert res.get("f") != 9                    # never a fill before the breaking bar
    assert "dead" in res or res["f"] > 10
