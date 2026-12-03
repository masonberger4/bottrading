"""scaleout.sim_scale: the scale-out exit of cycle 33 (D57)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import events as E  # noqa: E402
import scaleout as S  # noqa: E402


def _bars(path):
    c = np.array(path, float)
    return c + 0.1, c - 0.1, c


def test_one_target_no_steps_equals_plain_trade():
    rng = np.random.default_rng(3)
    for _ in range(200):
        c = 100 + np.cumsum(rng.normal(0, 0.5, 300))
        h, l = c + rng.random(300) * 0.4, c - rng.random(300) * 0.4
        d = int(rng.choice([-1, 1]))
        entry, risk, rr = float(c[0]), 2.0, 1.5
        a = E.simulate(h, l, c, 0, 299, entry, entry - d * risk, d, rr=rr)
        b = S.sim_scale(h, l, c, 0, 299, entry, d, risk, [rr * risk], ())
        assert abs(a[0] - b[0]) < 1e-9


def test_all_four_targets():
    h, l, c = _bars([100, 101, 103, 105, 107, 109, 111])
    r, k, _ = S.sim_scale(h, l, c, 0, 6, 100.0, 1, 2.0, [2, 4, 6, 8], (0.5,))
    assert k == 4 and abs(r - 0.25 * (1 + 2 + 3 + 4)) < 1e-9


def test_stop_steps_after_first_partial():
    # first partial at +2, then back down: r_i reading stops at +0.5, r_j reading at -1 (half the risk)
    h, l, c = _bars([100, 101, 102.5, 101, 99.5, 98.5, 97])
    ri, ki, _ = S.sim_scale(h, l, c, 0, 6, 100.0, 1, 2.0, [2, 4, 6, 8], (0.5,))
    rj, kj, _ = S.sim_scale(h, l, c, 0, 6, 100.0, 1, 2.0, [2, 4, 6, 8], (-1.0, 0.0))
    assert ki == kj == 1
    assert abs(ri - (0.25 * 1 + 0.75 * 0.25)) < 1e-9
    assert abs(rj - (0.25 * 1 + 0.75 * -0.5)) < 1e-9


def test_stop_first_in_a_bar_and_no_target_on_entry_bar():
    h, l, c = np.array([103.0, 103.0]), np.array([97.0, 97.0]), np.array([100.0, 100.0])
    r, k, n = S.sim_scale(h, l, c, 0, 1, 100.0, 1, 2.0, [2, 4], ())
    assert (r, k, n) == (-1.0, 0, 0)
    h, l, c = np.array([103.0, 100.5, 100.5]), np.array([99.0, 99.5, 99.5]), np.array([100.0, 100.0, 100.2])
    r, k, _ = S.sim_scale(h, l, c, 0, 2, 100.0, 1, 2.0, [2, 4], ())
    assert k == 0 and abs(r - 0.1) < 1e-9


def test_short_side_mirrors():
    h, l, c = _bars([100, 99, 97, 95, 93, 91, 89])
    r, k, _ = S.sim_scale(h, l, c, 0, 6, 100.0, -1, 2.0, [2, 4, 6, 8], (0.5,))
    assert k == 4 and abs(r - 2.5) < 1e-9


def test_no_look_ahead_bars_after_exit_do_not_matter():
    rng = np.random.default_rng(5)
    c = 100 + np.cumsum(rng.normal(0, 0.5, 400))
    h, l = c + 0.3, c - 0.3
    r, k, n = S.sim_scale(h, l, c, 10, 200, float(c[10]), 1, 1.0, [1, 2, 3, 4], (0.2,))
    h2, l2, c2 = h.copy(), l.copy(), c.copy()
    h2[201:], l2[201:], c2[201:] = h2[201:] + 50, l2[201:] + 50, c2[201:] + 50
    assert S.sim_scale(h2, l2, c2, 10, 200, float(c[10]), 1, 1.0, [1, 2, 3, 4], (0.2,)) == (r, k, n)
