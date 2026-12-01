"""Stop-side guard in the books that fill outside the main loop (2026-12-01; found in the 2026-11-30 switch screen:
two Venom trades in 2023-26 were filled at an open beyond their own stop). Venom, Ma Deuce and the Silver Bullet
book now cancel such a fill like the main loop does since PR #98; fill_stop_guard=False keeps the old behaviour.
Also: study._bias_cache takes dict-valued table switches (tf_lookback), which used to fail as an unhashable key."""
import warnings

import numpy as np
import pandas as pd
import pytest

from mentorship import venom as V, cards_rules
from mentorship.strategy import Params
from test_venom import LONG, PRE, _ctx
import test_silver_bullet as SB

D = pd.Timestamp("2026-06-23").date()
GAP = LONG + [(99.0, 99.2, 98.0, 98.5)]          # after the signal the next bar opens at 99.0: through the 101.4 limit AND under the 99.5 stop


def _venom(monkeypatch, **kw):
    from mentorship import strategy as S
    monkeypatch.setattr(S, "blocked", lambda *a, **k: None)
    return V.run_venom(_ctx(PRE, list(GAP)), Params(es_pt=1.0, lot=1, cost_per_share=0.0, **kw), D, "ES", {})


def test_venom_fill_past_the_stop_is_cancelled(monkeypatch):
    old = _venom(monkeypatch, fill_stop_guard=False)
    assert len(old) == 1 and old[0].entry == pytest.approx(99.0) and old[0].entry < old[0].stop      # the old behaviour: a long filled under its own stop
    n0 = cards_rules.FIRED.get("venom_x_fill_past_stop", 0) if hasattr(cards_rules, "FIRED") else None
    assert _venom(monkeypatch) == []                                                                  # guard on (default): not a trade
    if n0 is not None:
        assert cards_rules.FIRED.get("venom_x_fill_past_stop", 0) == n0 + 1


def test_venom_normal_fill_is_unchanged(monkeypatch):
    from mentorship import strategy as S
    monkeypatch.setattr(S, "blocked", lambda *a, **k: None)
    rows = LONG + [(102.8, 103.0, 101.2, 101.6), (101.6, 106.0, 101.5, 105.8), (105.8, 110.5, 105.5, 110.2)]
    run = lambda **kw: V.run_venom(_ctx(PRE, list(rows)), Params(es_pt=1.0, lot=1, cost_per_share=0.0, **kw), D, "ES", {})
    a, b = run(), run(fill_stop_guard=False)
    assert len(a) == len(b) == 1 and (a[0].entry, a[0].stop, a[0].exits) == (b[0].entry, b[0].stop, b[0].exits) and a[0].entry > a[0].stop


def test_silver_bullet_fill_past_the_stop_is_cancelled():
    rows = list(SB.ROWS)
    rows[9] = (98.9, 99.0, 98.7, 98.8)           # the 10:15 retrace bar opens at 98.9: through the 101.7 limit and under the 98.95 stop
    old = SB.one(blocks=[("09:30", rows)], p=SB.P(fill_stop_guard=False))
    assert any(t.entry <= t.stop for t in old)                                   # the old behaviour
    new = SB.one(blocks=[("09:30", rows)], p=SB.P())
    assert all(t.entry > t.stop for t in new)
    base = SB.one()                                                              # the untouched base day still trades
    assert len(base) == 1 and base[0].entry == 101.7


def test_ma_deuce_never_fills_past_its_stop_on_real_bars():
    from mentorship import backtest as B
    try:
        es = B.load("ES", 1, source="databento")
    except Exception:
        pytest.skip("no ES 1m data")
    from test_entries_stops import FUT
    df = es[(es.index >= "2022-01-10") & (es.index < "2022-02-25")]
    kw = dict(FUT, sb_model=False, am=(0, 0), pm=(0, 0), pre_0700=True, pre_0900=True, post_news=True, ma_deuce=True, leg_pd=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        on, off = (B.run(df, 1, "ES", Params(**kw, fill_stop_guard=g), confluence=False) for g in (True, False))
    sgn = lambda t: np.where(t.side == "long", 1, -1)
    assert len(on) >= 1 and (sgn(on) * (on.entry - on.stop) > 0).all()           # every trade has its stop on the loss side
    good = off[sgn(off) * (off.entry - off.stop) > 0]
    assert len(on) >= len(good)                                                  # the guard only removes wrong-side fills


def test_bias_cache_takes_a_dict_switch(tmp_path, monkeypatch):
    from mentorship import study, backtest as B, htf
    assert study._hashable({"b": [1, 2], "a": {"x": 1}}) == (("a", (("x", 1),)), ("b", (1, 2)))
    idx = pd.date_range("2026-01-02 09:30", periods=3, freq="5min", tz="America/New_York")
    raw = pd.DataFrame(dict(open=1.0, high=2.0, low=0.5, close=1.5, volume=1.0), index=idx)
    meta = pd.DataFrame(dict(adj=[0.0, 0.0, 0.0]), index=idx)
    built = []

    def fake_table(df, **kw):
        built.append(kw.get("tf_lookback"))
        return pd.DataFrame({"px": [1.0]}, index=[pd.Timestamp("2026-01-02")])

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(study, "SRC", "databento")
    monkeypatch.setattr(study, "SYMS", ("ES", "NQ", "YM"))
    monkeypatch.setattr(study, "_BX_TABLES", {})
    monkeypatch.setattr(B, "load_meta", lambda *a, **k: meta)
    monkeypatch.setattr(B, "load_raw", lambda *a, **k: raw)
    monkeypatch.setattr(B, "load", lambda *a, **k: raw)
    monkeypatch.setattr(htf, "table", fake_table)
    lb = {"D": 252, "4h": 63, "1h": 15, "15m": 4}
    kw = B.table_kw(Params(tf_lookback=lb))
    assert kw["tf_lookback"] == lb
    study._bias_cache(5, kw=kw)                                                  # used to raise TypeError: unhashable type: 'dict'
    study._bias_cache(5, kw=B.table_kw(Params(tf_lookback=dict(reversed(list(lb.items()))))))   # the same dict in another order: the same table
    study._bias_cache(5, kw=B.table_kw(Params(tf_lookback={"D": 126})))          # another lookback: its own table
    study._bias_cache(5, kw=B.table_kw(Params()))                                # the default: its own table
    assert built == [lb, {"D": 126}, None]
    names = sorted(f.name for f in (tmp_path / "runs" / "mentorship").glob("*.pkl"))
    assert len(names) == 3 and all("{" not in n and ":" not in n and "'" not in n for n in names)   # one file each, safe names
