"""lrb.sim and lrb.scan: the Charter "level, run, body close" event of cycle 37 (D59)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import lrb as B  # noqa: E402


def arr(*x):
    return np.array(x, float)


def test_sim_half_at_each_target():
    h, l, c = arr(100.5, 101.2, 102.5), arr(99.8, 100.4, 101.0), arr(100.4, 101.0, 102.0)
    r, k, _ = B.sim(h, l, c, 0, 2, 100.0, 1, 1.0, [1.0, 2.0], 0.5, True)
    assert (r, k) == (1.5, 2)


def test_sim_stop_first_and_no_target_on_entry_bar():
    h, l, c = arr(101.5, 101.5), arr(99.0, 100.2), arr(100.5, 101.2)
    assert B.sim(h, l, c, 0, 1, 100.0, 1, 1.0, [1.0], 0.5, True)[0] == -1.0
    h, l, c = arr(101.5, 100.6), arr(99.6, 100.2), arr(100.5, 100.4)
    r, k, _ = B.sim(h, l, c, 0, 1, 100.0, 1, 1.0, [1.0], 0.5, False)
    assert k == 0 and abs(r - 0.4) < 1e-9


def test_sim_abort_on_close_under_ce_and_mirror():
    h, l, c = arr(100.3, 100.2), arr(99.3, 99.2), arr(99.4, 99.9)
    assert abs(B.sim(h, l, c, 0, 1, 100.0, 1, 1.0, [1.0], 0.5, True)[0] + 0.6) < 1e-9
    assert abs(B.sim(h, l, c, 0, 1, 100.0, 1, 1.0, [1.0], 0.5, False)[0] + 0.1) < 1e-9
    assert abs(B.sim(-l, -h, -c, 0, 1, -100.0, -1, 1.0, [1.0], 0.5, True)[0] + 0.6) < 1e-9


def test_scan_trigger_after_the_raid_candle_closes():
    # 5m candles: 0 flat, 1 swing low 99, 2 higher (confirms it), 3 raids 99 to 98 and closes 98.8, 4 holds above the CE
    c5 = [(100, 100.5, 99.8, 100), (100, 100.2, 99.0, 99.9), (99.9, 100.8, 99.5, 100.6), (100.6, 100.7, 98.0, 98.8), (98.8, 99.4, 98.6, 99.3)]
    o, h, l, c = [], [], [], []
    for op, hi, lo, cl in c5:
        for i in range(5):
            o.append(op if i == 0 else cl), h.append(hi if i == 2 else max(op, cl)), l.append(lo if i == 2 else min(op, cl)), c.append(cl)
    o5, h5, l5, cc = (np.array([x[i] for x in c5], float) for i in range(4))
    mod = np.arange(430, 455)
    got = B.scan(np.array(o), np.array(h), np.array(l), np.array(c), mod, 0, 25, np.array([5, 10, 15, 20, 25]), o5, l5, cc, h5,
                 np.repeat(np.arange(5), 5), 0.25)
    mk = [g for g in got if g["type"] == "mkt"]
    assert len(mk) == 1 and mk[0]["t"] == 20 and mk[0]["e"] == 21 and mk[0]["low"] == 98.0 and mk[0]["ce"] == 98.4
    assert [g["e"] for g in got if g["type"] == "two"] == [22]
