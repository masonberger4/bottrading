"""Fidelity switches fd2 (docs/fidelity/part8_prereg_2026-12-03.md): sweep_hold_min and sweep_second, the two "wait" gates of the sweep machine.
Both default to the built behaviour; unit tests, the wiring into the scan, and full / truncated runs on the synthetic futures frame."""
import warnings
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from mentorship import backtest as B, fd2 as F, strategy as S
from mentorship.strategy import Params
from test_levels_detectors import BASE, FUT
from test_caption_gap_ld3_review import ENTRY, SYN_P, SYN_WARM, _syn_cache, sd_of, stub_ctx


def test_defaults_keep_built_behaviour():
    p = Params()
    assert p.sweep_hold_min == 0 and p.sweep_second is False
    with pytest.raises(ValueError):
        Params(sweep_hold_min=-1)


def test_holding_counts_bars_from_the_extreme():
    sw = dict(ext=3988.0, ext_i=10)
    p = Params(**BASE, sweep_hold_min=10)
    assert F.holding(sw, 10, p, 1) and F.holding(sw, 19, p, 1)                 # 1m bars: bars 10 to 19 are inside the 10 minutes
    assert not F.holding(sw, 20, p, 1)
    assert F.holding(sw, 11, p, 5) and not F.holding(sw, 12, p, 5)             # 5m bars: two bars
    assert F.holding(sw, 12, replace(p, sweep_hold_min=12), 5)                 # 12 minutes round up to three 5m bars
    assert not F.holding(sw, 13, replace(p, sweep_hold_min=12), 5)
    sw.update(ext=3987.0, ext_i=18)                                            # a new low restarts the count (the reset is _scan_core's)
    assert F.holding(sw, 20, p, 1) and not F.holding(sw, 28, p, 1)


def test_second_gate_drops_the_first_setup_and_passes_only_beyond_its_extreme():
    sd = sd_of([(4000, 4002, 3998, 4001)] * 3)
    o1, o2, o3 = dict(ext=3988.0), dict(ext=3988.0), dict(ext=3985.5)
    assert F.second_gate(sd, "AM", o1) is None                                 # the session's first setup is not sent
    assert F.second_gate(sd, "AM", o2) is None                                 # the same sweep extreme (its gap order after the shift): still the first sweep
    assert F.second_gate(sd, "AM", dict(ext=3990.0)) is None                   # a setup off a higher low did not take the first extreme
    assert F.second_gate(sd, "AM", o3) is o3                                   # a later run took 3988
    assert F.second_gate(sd, "AM", dict(ext=3986.0)) is not None               # beyond the FIRST setup's extreme is the test, once and for all
    assert F.second_gate(sd, "PM", dict(ext=3980.0)) is None                   # each session starts again
    assert F.second_gate(sd, "PM", "order") == "order"                         # not an order dict: left alone
    sh = sd_of([(-4000, -3998, -4002, -4001)] * 3, -1)                         # the short side has its own memory (side space: mirrored prices)
    assert F.second_gate(sh, "AM", dict(ext=-4010.0)) is None and F.second_gate(sh, "AM", dict(ext=-4012.0)) is not None


def test_wired_into_the_scan_and_off_by_default(monkeypatch):
    orders = [dict(ext=3988.0), dict(ext=3988.0), dict(ext=3985.0)]
    monkeypatch.setattr(S, "_scan_core", lambda *a, **k: orders.pop(0))
    ctx = stub_ctx(10)
    p = Params(**BASE)
    sd = S.Side(1, *(np.full(10, 100.0),) * 4, 1)
    assert S._scan(ctx, sd, 5, p, "AM", 0, None, None, None) == dict(ext=3988.0)          # off: the order passes untouched
    orders[:] = [dict(ext=3988.0), dict(ext=3988.0), dict(ext=3985.0)]
    sd = S.Side(1, *(np.full(10, 100.0),) * 4, 1)
    p2 = replace(p, sweep_second=True)
    got = [S._scan(ctx, sd, k, p2, "AM", 0, None, None, None) for k in (5, 6, 7)]
    assert got == [None, None, dict(ext=3985.0)]


SYN_Q = dict(SYN_P, use_bias=False, session_trades=99, mss_on_fvg=True, pool_swings=True, lunch=True, ob_valid="any", min_risk_pts=0.25, draw_lock="off")     # a busy sweep machine


def _run(df, partial=False, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return B.run(df, 5, "ES", Params(**FUT, **{**SYN_Q, **kw}), warmup=SYN_WARM, **(dict(partial_last=True) if partial else {}))


@pytest.mark.parametrize("kw, hits", [(dict(sweep_hold_min=10), ("hold_wait",)), (dict(sweep_second=True), ("second_skip_first", "second_pass"))])
def test_synthetic_run_path_and_no_look_ahead(kw, hits):
    df = _syn_cache("main")
    F.HITS.clear()
    base = _run(df)
    assert not F.HITS                                                          # off: neither gate is reached
    full = _run(df, **kw)
    assert all(F.HITS.get(h, 0) > 0 for h in hits), F.HITS
    assert len(full) >= 1 and not full[ENTRY].reset_index(drop=True).equals(base[ENTRY].reset_index(drop=True))
    for cut_t in list(full.entry_time.iloc[:: max(1, len(full) // 3)])[:3]:   # entries up to a cut match a run that ends two minutes after it
        part = _run(df[df.index <= cut_t + pd.Timedelta(minutes=2)], partial=True, **kw)
        a = full[full.entry_time <= cut_t][ENTRY].reset_index(drop=True)
        b = part[part.entry_time <= cut_t][ENTRY].reset_index(drop=True)
        pd.testing.assert_frame_equal(a, b, check_dtype=False)
