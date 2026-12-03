"""ote_ny2.scan_live (cycle 39, D61) returns the fidelity script's fills for the 61.8% / 08:30-11:00 rows."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "loop"))
sys.path.insert(0, str(ROOT / "runs" / "fidelity"))
import ote_ny2 as N  # noqa: E402


def random_day(seed):
    rng = np.random.default_rng(seed)
    n = 810
    c = 100 + np.cumsum(rng.normal(0, 0.03, n))
    o = np.r_[100.0, c[:-1]]
    h, l = np.maximum(o, c) + rng.random(n) * 0.03, np.minimum(o, c) - rng.random(n) * 0.03
    mod = np.arange(n)
    first = np.arange(0, n, 5)
    h5, l5 = np.maximum.reduceat(h, first), np.minimum.reduceat(l, first)
    o5, c5 = o[first], c[first + 4]
    comp = first + 5
    return h, l, o, mod, o5, h5, l5, c5, comp, float(h[:300].max()), -np.inf, 0.01


def test_same_fills_as_the_fidelity_scan():
    import ote_examples as F
    total = 0
    for seed in range(40):
        day = random_day(seed)
        for need_form in (True, False):
            mine = [g for g in N.scan_live(*day, need_form=need_form) if g[1] == "f618" and g[2] == "ny"]
            theirs = F.scan_live(*day, need_form=need_form)
            assert mine == theirs
            total += len(mine)
    assert total > 20


def test_wide_stop_and_cap_switches_are_in_the_table_spec():
    assert N.VARS["live_w"] == (True, 2, 0.5) and N.VARS["nocap"][1] > 1000 and N.VARS["noform"][0] is False


def test_disp_rows_are_the_fidelity_scan_disp():
    """Cycle 42 (D63): the 'disp' leg rule is the scan the fidelity thread matched to ICT's examples."""
    import ote_examples as F
    total = 0
    for seed in range(40):
        day = random_day(seed)
        mine = [g for g in N.scan_disp(*day) if g[1] == "f618" and g[2] == "ny"]
        assert mine == F.scan_disp(*day)
        total += len(mine)
    assert total > 20 and N.VARS3 == {"disp": (False, 10 ** 6, 0.0)}
