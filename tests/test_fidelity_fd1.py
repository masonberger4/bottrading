"""Fidelity switches fd1 (docs/fidelity/part3_2026-12-03.md section 1e): continuation_entry, reentry_after_exit, release_entry.
All default to the built behaviour; unit tests on a small synthetic frame plus the wiring into the scan and the trade close."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from mentorship import fd1 as F, strategy as S
from mentorship.strategy import Params
from test_levels_detectors import BASE
from test_caption_gap_ld3_review import capture, sd_of, stub_ctx

# a low at 3988 (bar 0), the shift at bar 1, then two up gaps: bars 1-3 leave 4000.0-4002.0 (complete at bar 3, traded into at bar 4),
# bars 5-7 leave 4008.0-4010.0 (complete at bar 7)
ROWS = [(3992, 3995, 3988, 3994), (3994, 4000, 3993, 3999), (3999, 4004, 3998, 4003), (4003, 4007, 4002, 4006),
        (4006, 4007, 4001, 4005), (4005, 4008, 4004, 4007), (4007, 4012, 4006, 4011), (4011, 4014, 4010, 4013),
        (4013, 4015, 4011, 4014)]
SW = dict(name="pdl", level=3990.0, ext=3988.0, ext_i=0, smt=None, smt2=None)


def test_defaults_keep_built_behaviour():
    p = Params()
    assert p.continuation_entry is False and p.reentry_after_exit == 0 and p.release_entry is False
    assert not F.any_on(p)
    with pytest.raises(ValueError):
        Params(reentry_after_exit=-1)


def test_continuation_arms_each_new_gap_after_the_first_shift(monkeypatch):
    got = capture(monkeypatch)
    p = Params(**BASE, continuation_entry=True)
    ctx, sd = stub_ctx(len(ROWS)), sd_of(ROWS)
    assert {(float(g.bottom), float(g.top), g.i) for g in sd.gaps} >= {(4000.0, 4002.0, 3), (4008.0, 4010.0, 7)}
    assert F.cont_order(ctx, sd, 3, p, "AM", 1.0) is None                      # no shift noted yet: nothing without a sweep and shift first
    F.note_shift(sd, SW, "AM", 1)
    assert F.cont_order(ctx, sd, 3, p, "AM", 1.0) == "order"                   # the first gap after the shift, at the bar that completes it
    a, k = got[0]
    assert a[6] == 4002.0 and a[7] == pytest.approx(3993.0 - p.pad)            # a limit at the near edge, the stop under the gap's three candles
    assert a[5]["key"] == "fd1_continuation" and a[5]["ext"] == 3988.0 and a[10]["entry_kind"] == "continuation" and k["skip_leg_pd"]
    assert F.cont_order(ctx, sd, 4, p, "AM", 1.0) is None                      # one order per gap
    assert F.cont_order(ctx, sd, 6, p, "AM", 1.0) is None                      # no new gap
    assert F.cont_order(ctx, sd, 7, p, "AM", 1.0) == "order" and got[1][0][6] == 4010.0      # the next new gap arms with no new sweep
    # a gap already traded into is not armed late
    sd2 = sd_of(ROWS)
    F.note_shift(sd2, SW, "AM", 1)
    assert F.cont_order(ctx, sd2, 5, p, "AM", 1.0) is None
    # another session has no shift
    sd3 = sd_of(ROWS)
    F.note_shift(sd3, SW, "AM", 1)
    assert F.cont_order(ctx, sd3, 7, p, "PM", 1.0) is None


def test_continuation_ends_at_the_draw_and_at_the_low(monkeypatch):
    capture(monkeypatch)
    p = Params(**BASE, continuation_entry=True)
    ctx = stub_ctx(len(ROWS))
    sd = sd_of(ROWS)
    F.note_shift(sd, SW, "AM", 1)
    F.note_order(sd, "AM", dict(levels=[4005.0, 4012.0], fvg_i=3))            # the first order after the shift: its final target is the draw
    assert F.cont_order(ctx, sd, 5, p, "AM", 1.0) is None                      # its own gap is not armed again
    assert F.cont_order(ctx, sd, 7, p, "AM", 1.0) is None                      # 4012 traded at bar 6: the draw is met
    assert F._notes(sd)["AM"]["dead"]
    low = list(ROWS)
    low[5] = (4005, 4008, 3987, 4007)                                          # the shift's low is traded through
    sd = sd_of(low)
    F.note_shift(sd, SW, "AM", 1)
    assert F.cont_order(ctx, sd, 7, p, "AM", 1.0) is None and F._notes(sd)["AM"]["dead"]
    F.note_shift(sd, dict(SW, ext=3987.0, ext_i=5), "AM", 6)                   # a new shift after the idea died is noted again
    assert F._notes(sd)["AM"]["broke"] == 6 and not F._notes(sd)["AM"].get("dead")


def test_reentry_after_exit(monkeypatch):
    got = capture(monkeypatch)
    p = Params(**BASE, reentry_after_exit=1)
    ctx, sd = stub_ctx(len(ROWS)), sd_of(ROWS)
    tr = SimpleNamespace(side="long", session="AM")
    done, state = {"AM": True}, {}
    F.after_close(ctx, tr, done, "AM", state, p, 4)
    assert done["AM"] is False and ctx._fd1_re["AM"] == dict(sign=1, i=4)
    assert F.cont_order(ctx, sd_of([(-o, -l, -h, -c) for o, h, l, c in ROWS], -1), 7, p, "AM", 1.0) is None      # the same side only
    assert F.cont_order(ctx, sd, 6, p, "AM", 1.0) is None                      # the gap of bar 3 is older than the exit
    assert F.cont_order(ctx, sd, 7, p, "AM", 1.0) == "order"                   # the next gap completed after the exit bar
    assert got[0][0][6] == 4010.0 and got[0][0][10]["entry_kind"] == "reentry"
    assert "AM" not in ctx._fd1_re                                             # one order per re-entry
    done["AM"] = True
    F.after_close(ctx, tr, done, "AM", state, p, 8)
    assert done["AM"] is True                                                  # N = 1: no second re-open
    done2 = {"AM": True}
    F.after_close(ctx, tr, done2, "AM", {"day_done": True}, p, 4)
    assert done2["AM"] is True                                                 # not past a day stop
    F.after_close(ctx, tr, done2, "AM", {}, replace(p, reentry_after_exit=0), 4)
    assert done2["AM"] is True                                                 # off


def test_release_entry(monkeypatch):
    got = capture(monkeypatch)
    monkeypatch.setattr(S, "events", lambda d: {"jobs"})
    p = Params(**BASE, release_entry=True)
    rows = [(4000, 4002, 3998, 4001)] * 6 + [(4001, 4003, 3990, 4002), (4002, 4004, 4001, 4003)]
    ctx, sd = stub_ctx(len(rows)), sd_of(rows)
    ctx.t = np.array([480 + 5 * k for k in range(len(rows))])                  # bar 6 opens at 08:30
    assert F.release_order(ctx, sd, 5, p, "AM", 1.0) is None                   # not the release bar
    assert F.release_order(ctx, sd, 6, p, "AM", 1.0) == "order"
    a, _ = got[0]
    assert a[6] == 4002.0 and a[7] == pytest.approx(3990.0 - p.pad) and a[10]["entry_kind"] == "release"
    assert F.release_order(ctx, sd, 6, p, "AM", 1.0) is None                   # once per release
    held = list(rows)
    held[6] = (4001, 4003, 3999, 4002)                                         # no pool run
    assert F.release_order(ctx, sd_of(held), 6, p, "AM", 1.0) is None
    monkeypatch.setattr(S, "events", lambda d: set())
    assert F.release_order(ctx, sd_of(rows), 6, p, "AM", 1.0) is None          # not a release day


def test_wired_into_the_scan_and_off_by_default(monkeypatch):
    calls = []
    monkeypatch.setattr(F, "extra", lambda *a, **k: calls.append(1) or "order")
    monkeypatch.setattr(S, "_scan_core", lambda *a, **k: None)
    ctx = stub_ctx(10)
    sd = S.Side(1, *(np.full(10, 100.0),) * 4, 1)
    p = Params(**BASE)
    assert S._scan(ctx, sd, 5, p, "AM", 0, None, None, None) is None and not calls
    for kw in (dict(continuation_entry=True), dict(reentry_after_exit=2), dict(release_entry=True)):
        calls.clear()
        assert S._scan(ctx, sd, 5, replace(p, **kw), "AM", 0, None, None, None) == "order" and calls


def test_fd1_stop_ext_puts_the_gap_order_stop_under_the_leg_extreme(monkeypatch):
    """Part 5: fd1_stop="ext" = one pad under the swept low the shift came from (never tighter than the gap stop); "gap" is the default."""
    assert Params().fd1_stop == "gap"
    with pytest.raises(ValueError):
        Params(fd1_stop="mid")
    got = capture(monkeypatch)
    p = Params(**BASE, continuation_entry=True, fd1_stop="ext")
    ctx, sd = stub_ctx(len(ROWS)), sd_of(ROWS)
    F.note_shift(sd, SW, "AM", 1)
    assert F.cont_order(ctx, sd, 3, p, "AM", 1.0) == "order"
    a, _ = got[0]
    assert a[6] == 4002.0 and a[7] == pytest.approx(3988.0 - p.pad)            # same entry, the stop under the leg's extreme (3988), not the gap's candles (3993)


def test_fd1_draw_off_keeps_the_continuation_past_the_first_orders_last_rung(monkeypatch):
    """Part 7: fd1_draw="off" = the first order's final target does not end the idea (the low the shift came from still does); "order" is the default."""
    assert Params().fd1_draw == "order"
    with pytest.raises(ValueError):
        Params(fd1_draw="lock")
    capture(monkeypatch)
    p = Params(**BASE, continuation_entry=True, fd1_draw="off")
    ctx, sd = stub_ctx(len(ROWS)), sd_of(ROWS)
    F.note_shift(sd, SW, "AM", 1)
    F.note_order(sd, "AM", dict(levels=[4005.0, 4012.0], fvg_i=3))
    assert F.cont_order(ctx, sd, 7, p, "AM", 1.0) == "order"                   # 4012 traded at bar 6 and the next gap still arms
    assert not F._notes(sd)["AM"].get("dead")
    low = list(ROWS)
    low[5] = (4005, 4008, 3987, 4007)
    sd = sd_of(low)
    F.note_shift(sd, SW, "AM", 1)
    assert F.cont_order(ctx, sd, 7, p, "AM", 1.0) is None and F._notes(sd)["AM"]["dead"]      # the shift's low traded through ends it as before


def test_reentry_until_fill_arms_each_newer_gap(monkeypatch):
    """Part 7: with reentry_until_fill the re-entry is not spent by its first order; the next close clears it."""
    assert Params().reentry_until_fill is False
    capture(monkeypatch)
    tr = SimpleNamespace(session="AM", side="long")
    for until in (False, True):
        p = Params(**BASE, reentry_after_exit=2, reentry_until_fill=until)
        ctx, sd = stub_ctx(len(ROWS)), sd_of(ROWS)
        done, state = {"AM": True}, {}
        F.after_close(ctx, tr, done, "AM", state, p, 1)
        assert F.cont_order(ctx, sd, 3, p, "AM", 1.0) == "order"               # the gap completed at bar 3
        assert F.cont_order(ctx, sd, 7, p, "AM", 1.0) == ("order" if until else None)      # the gap completed at bar 7 arms again only with the switch
        if until:
            F.after_close(ctx, tr, done, "AM", state, p, 8)                    # the trade it filled closed: a fresh re-entry from bar 8, the old one gone
            assert ctx._fd1_re["AM"]["i"] == 8
            F.after_close(ctx, tr, done, "AM", state, p, 8)                    # the count is spent: no re-entry left behind
            assert "AM" not in ctx._fd1_re
