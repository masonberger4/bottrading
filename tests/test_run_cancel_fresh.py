"""run_cancel_fresh (2026-12-03): "ran to target without us" (D11 run_cancel "t1") only counts a rung the leg had not
traded yet when the order was armed. Found when the 2022 Mentorship preset (ob_entry "post_mss") made almost no trades:
an FVG order placed after the structure shift usually has its first rung (an HTF speed bump) inside the leg that has
already displaced, and the old test dropped it on the bar after it was armed. Unit tests of strategy._run_target and a
hand-made day through run_day (scenario B of test_review_fixes, with a first rung put inside the leg)."""
from types import SimpleNamespace

import numpy as np
import pytest

import test_entries_stops as T
from mentorship import strategy as S
from test_review_fixes import B_ROWS, day, history, run

H = np.array([100.0, 99.0, 101.0, 104.0, 103.0, 102.0])       # sweep extreme at bar 1, armed at bar 3: the leg's high is 104


def _p(**kw):
    return SimpleNamespace(**{"run_cancel": "t1", "run_cancel_fresh": True, "run_cancel_spent": "last", "tick": 0.25, **kw})


def _o(t1, levels):
    return dict(t1=t1, levels=levels, ext_i=1, i=3)


def test_run_target_skips_rungs_the_leg_already_traded():
    sd = SimpleNamespace(h=H)
    assert S._run_target(sd, _o(103.25, [103.25, 108.25]), _p()) == 108.25       # 103.25 is under the leg high: the next rung
    assert S._run_target(sd, _o(104.0, [104.0, 106.0, 108.25]), _p()) == 106.0    # AT the high counts as traded
    assert S._run_target(sd, _o(105.0, [105.0, 108.25]), _p()) == 105.0           # a rung above the leg: unchanged
    assert S._run_target(sd, _o(102.0, [102.0, 103.0]), _p()) == 103.0            # every rung traded: the last rung, as before
    assert S._run_target(sd, _o(102.0, [102.0, 103.0]), _p(run_cancel_spent="high")) == 104.25      # fidelity part 7 switch: only a print above the leg's high (104.0) drops it
    assert S._run_target(sd, _o(103.25, [103.25, 108.25]), _p(run_cancel_spent="high")) == 108.25   # a fresh rung exists: unchanged
    assert S._run_target(sd, _o(103.25, [103.25, 108.25]), _p(run_cancel_fresh=False)) == 103.25      # the old test
    assert S._run_target(sd, _o(103.25, [103.25, 108.25]), _p(run_cancel="last")) == 108.25
    assert S._run_target(sd, _o(103.25, [103.25, 104.5, 108.25]), _p(run_cancel="last")) == 108.25


def test_run_target_reads_only_bars_up_to_the_arming_bar():
    o = _o(105.0, [105.0, 108.25])
    a = S._run_target(SimpleNamespace(h=H), o, _p())
    h2 = H.copy()
    h2[4:] = 200.0                                                                # bars after the order was armed
    assert S._run_target(SimpleNamespace(h=h2), o, _p()) == a == 105.0


def test_default_and_old_switch():
    assert S.Params().run_cancel_fresh is True and S.Params(run_cancel_fresh=False).run_cancel == "t1"
    assert S.Params().run_cancel_spent == "last"
    with pytest.raises(ValueError):
        S.Params(run_cancel_spent="off")


# Scenario B up to the MSS (close 101.5 at 10:05), then the 10:10 bar displaces to 104.0 and leaves the FVG 100.0-101.3:
# the order (entry 101.3) is armed at 10:10 under a leg that has already traded 104. 10:15 stays above the entry,
# 10:20 trades back into the gap, 10:25 runs to the previous day's high.
ROWS = B_ROWS[:8] + [(101.5, 104.0, 101.3, 103.8), (103.8, 104.2, 103.5, 104.0), (104.0, 104.1, 100.2, 100.9),
                     (100.9, 108.5, 100.8, 108.4)]


def _scen(monkeypatch, bump, **kw):
    fo0 = S._finish_order

    def fo(*a, **k):
        o = fo0(*a, **k)
        if o is not None and bump is not None:                # a first rung at `bump` (the engine's HTF speed bumps need a confluence table)
            o["t1"], o["levels"] = bump, [bump] + list(o["levels"])
            o["level_kinds"] = ["bump"] + list(o.get("level_kinds") or ["pool"] * (len(o["levels"]) - 1))
        return o
    monkeypatch.setattr(S, "_finish_order", fo)
    tr, *_ = run(day(ROWS), history(), T.Params(**{**T.B_POST, **kw}), {})
    return tr


def test_post_mss_order_with_first_rung_inside_the_leg_survives(monkeypatch):
    tr = _scen(monkeypatch, 103.25)                           # 103.25 < the leg's 104.0 when the order is armed
    assert len(tr) == 1 and tr[0].entry == 101.3 and str(tr[0].entry_time)[11:16] == "10:20"
    assert [e[3] for e in tr[0].exits][0] == "t1" and tr[0].exits[0][1] == 103.25
    assert _scen(monkeypatch, 103.25, run_cancel_fresh=False) == []          # the old test: dropped at 10:15 (high 104.2 >= 103.25, no fill)


def test_a_rung_above_the_leg_still_cancels(monkeypatch):
    # first rung 104.15: above the leg's 104.0 at the arming bar, reached by 10:15 (high 104.2) with no fill - a real run without us
    assert _scen(monkeypatch, 104.15) == []
    assert len(_scen(monkeypatch, 104.15, run_cancel="off")) == 1
