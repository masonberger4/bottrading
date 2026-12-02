"""Improvement loop event table (runs/loop/events.py): the plain trade and the bounded inversion detector."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import events as E  # noqa: E402
from mentorship import levels as L  # noqa: E402


def test_simulate_target_stop_time_and_entry_bar():
    h = np.array([101.0, 102.0, 105.0, 104.0])
    l = np.array([99.5, 100.0, 101.0, 103.0])
    c = np.array([100.5, 101.5, 104.0, 103.5])
    assert E.simulate(h, l, c, 0, 3, 100.0, 99.0, 1) == (2.0, 1, 1)             # target 102 in bar 1
    assert E.simulate(h, l, c, 0, 3, 100.0, 99.6, 1)[:2] == (-1.0, -1)          # the entry bar trades through the stop
    r, x, n = E.simulate(h, l, c, 0, 3, 100.0, 95.0, 1)                         # neither: flat at the last close
    assert x == 0 and n == 3 and r == (103.5 - 100.0) / 5.0
    hh = np.array([100.5, 104.0])
    ll = np.array([100.0, 98.0])
    assert E.simulate(hh, ll, np.array([100.2, 99.0]), 0, 1, 100.0, 99.0, 1)[:2] == (-1.0, -1)   # stop and target in one bar: the stop
    assert E.simulate(-ll, -hh, -np.array([100.2, 99.0]), 0, 1, -100.0, -99.0, -1)[:2] == (-1.0, -1)   # the short mirror


def test_bounded_inversions_match_the_engine_inside_the_window():
    rng = np.random.default_rng(3)
    c = 100 + np.cumsum(rng.normal(0, 1, 600))
    o = np.r_[c[0], c[:-1]]
    h, l = np.maximum(o, c) + rng.random(600) * 0.3, np.minimum(o, c) - rng.random(600) * 0.3
    full = {(z.kind, z.i, z.src) for z in L.inversion_fvgs(h, l, c)}
    mine = {(z.kind, z.i, z.src) for z in E.ifvgs_bounded(h, l, c, L.fvgs(h, l), life=600)}
    assert mine == full and len(full) > 5
    short = {(z.kind, z.i, z.src) for z in E.ifvgs_bounded(h, l, c, L.fvgs(h, l), life=20)}
    assert short <= full
