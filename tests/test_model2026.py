"""Tests for the 2026 lecture model engine (model2026/). Synthetic bars only: no market data file is opened."""
import datetime as dt

import numpy as np
import pandas as pd
import pytest

from model2026 import cal as calmod
from model2026.arrays import DayArrays
from model2026.config import GATES, Config, study_config
from model2026.data import Bars
from model2026.engine import Engine
from model2026 import report

NY = "America/New_York"


def synth(start="2021-02-01", days=200, seed=7, px0=13000.0) -> pd.DataFrame:
    """Random-walk 1-minute bars on the futures clock (18:00 to 17:00, Sunday evening to Friday), busier at 09:30."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=days * 1440, freq="1min", tz=NY)
    wd, hr = idx.weekday, idx.hour
    keep = ~(hr == 17) & ~((wd == 4) & (hr >= 17)) & ~(wd == 5) & ~((wd == 6) & (hr < 18))
    idx = idx[keep]
    n = len(idx)
    tod = idx.hour * 60 + idx.minute
    vol = np.where((tod >= 570) & (tod < 660), 6.0, np.where((tod >= 420) & (tod < 960), 3.0, 1.2))
    steps = rng.standard_normal((n, 4)) * vol[:, None] / 2
    steps[rng.random(n) < 0.01] *= 5                       # bursts, so gaps with displacement exist
    path = px0 + np.cumsum(steps.ravel()).reshape(n, 4)
    path = np.round(path * 4) / 4
    o = np.concatenate([[px0], path[:-1, -1]])
    h = np.maximum(path.max(1), o)
    l = np.minimum(path.min(1), o)
    return pd.DataFrame({"open": o, "high": h, "low": l, "close": path[:, -1], "adj": 0.0}, index=idx)


@pytest.fixture(scope="module")
def frame():
    return synth()


@pytest.fixture(scope="module")
def study(frame):
    return Engine(Bars(frame), study_config()).run()


# ---------------------------------------------------------------- calendar
def test_calendar_tags():
    C = calmod.Calendar()
    t = C.tags
    assert {"bank_holiday", "post_holiday_monday"} <= t(dt.date(2021, 7, 5))      # 4 July 2021 was a Sunday
    assert "day_after_holiday" in t(dt.date(2021, 7, 6))
    assert {"fomc", "roll_week"} <= t(dt.date(2021, 3, 17)) and "fomc_eve" in t(dt.date(2021, 3, 16))
    assert "cpi" in t(dt.date(2021, 11, 10)) and "heavy_eve" in t(dt.date(2021, 11, 9))
    assert "holy_week" in t(dt.date(2021, 3, 29)) and "ppi" in t(dt.date(2021, 3, 12))
    for d in (dt.date(2015, 5, 1), dt.date(2014, 1, 2), dt.date(2009, 5, 1)):   # no calendar: refuse, never guess
        with pytest.raises(ValueError):
            t(d)


def test_calendar_early_years():
    """2010-13 (data/mentorship/macro_risk_dates_2010_13.csv): spot checks against dates known from the releases."""
    t = calmod.Calendar().tags
    assert "cpi" in t(dt.date(2012, 5, 15)) and "heavy_eve" in t(dt.date(2012, 5, 14))
    assert "cpi" in t(dt.date(2010, 2, 19)) and "cpi" not in t(dt.date(2010, 2, 17))     # the revision date is dropped
    assert "nfp" in t(dt.date(2013, 10, 22))                                             # delayed by the shutdown
    assert "nfp" in t(dt.date(2012, 12, 7)) and "nfp" not in t(dt.date(2012, 12, 12))
    assert "fomc" in t(dt.date(2011, 8, 9)) and "fomc_eve" in t(dt.date(2011, 8, 8))
    assert "roll_week" in t(dt.date(2012, 3, 12)) and "roll_week" in t(dt.date(2012, 3, 16))
    assert "bank_holiday" in t(dt.date(2011, 7, 4)) and "holy_week" in t(dt.date(2013, 3, 25))
    n = {k: sum(1 for d in calmod.Calendar().ev[k] if 2010 <= d.year <= 2013) for k in ("cpi", "ppi", "nfp", "fomc")}
    assert n == {"cpi": 48, "ppi": 48, "nfp": 48, "fomc": 32}


def test_calendar_gates():
    cfg = Config()
    assert calmod.gate_l03(frozenset({"cpi"}), 500, cfg) == (False, "before_print")
    assert calmod.gate_l03(frozenset({"cpi"}), 575, cfg)[0]
    assert not calmod.gate_l03(frozenset({"fomc"}), 600, cfg)[0]
    assert calmod.gate_l03(frozenset({"fomc"}), 600, cfg.with_(fomc_mode="first_hour"))[0]
    assert not calmod.gate_l03(frozenset({"news10"}), 598, cfg)[0] and calmod.gate_l03(frozenset({"news10"}), 610, cfg)[0]
    assert not calmod.gate_l13_calendar(frozenset({"roll_week"}))[0]
    assert not calmod.gate_l16a(frozenset(), 0, cfg)[0] and calmod.gate_l16a(frozenset({"nfp_week"}), 0, cfg)[0]
    assert not calmod.gate_l16a(frozenset({"heavy_eve"}), 2, cfg)[0]


# ---------------------------------------------------------------- arrays
def test_gap_detection():
    #            c0     c1(candle one)  c2 (displacement)  c3
    o = np.array([100.0, 100.0, 99.0, 99.5, 100.0, 104.0, 104.5] + [104.5] * 12)
    h = np.array([100.5, 101.0, 99.8, 100.2, 104.2, 105.0, 105.0] + [105.0] * 12)
    l = np.array([99.5, 99.0, 98.8, 99.2, 99.9, 103.0, 104.0] + [104.0] * 12)
    c = np.array([100.0, 99.2, 99.5, 100.0, 104.0, 104.5, 104.6] + [104.6] * 12)
    cfg = Config(disp_window=3)
    A = DayArrays(o, h, l, c, cfg, 100.0)
    g = [x for x in A.gaps if x.i == 5]
    assert len(g) == 1 and g[0].dir == 1
    assert (g[0].lo, g[0].hi, g[0].c1) == (100.2, 103.0, 99.2)          # candle one's high to candle three's low
    assert g[0].broke and g[0].swing == 101.0                            # closed through the swing high at 101
    assert g[0].near(0.25) == pytest.approx(103.0 - 0.25 * 2.8)


# ---------------------------------------------------------------- data guard
def test_sealed_years_are_refused():
    from runs.loop.fut_hist import Sealed
    with pytest.raises(Sealed):
        Bars(synth(start="2023-03-01", days=5))
    with pytest.raises(Sealed):
        Bars(synth(start="2016-03-01", days=5))


# ---------------------------------------------------------------- engine
def test_runs_and_logs_every_gate(study):
    tr = study.trades
    assert len(tr) >= 20, "the synthetic tape should produce trades in study mode"
    for g in GATES:
        assert f"g_{g}" in tr.columns
    assert set(tr["reason"]) <= {"stop", "be_stop", "target", "target2", "time_test", "flat"}
    assert (tr["t_in"] >= 420).all() and (tr["t_out"] <= Config().flat_time).all()
    assert (tr["d0"] > 0).all() and (tr["n_micros"].between(1, 3)).all()
    assert (((tr["entry"] - tr["stop"]) * tr["side"]) > 0).all()        # never filled on the wrong side of its stop


def test_s5_close_entry_is_a_market_order_at_the_next_open(frame):
    """s5_entry="close": the order goes in on a close back through the open of the candle at the level and fills
    at the next bar's open, one tick worse. Nothing inside a bar is guessed."""
    cfg = study_config().with_(s5_entry="close", setups=("S5",))
    b = Bars(frame)
    tr = Engine(b, cfg).run().trades
    assert len(tr) >= 5
    for r in tr.itertuples():
        d = b.days[b.by_date[r.date]]
        t = b.t[d.i0:d.i1]
        i = d.i0 + int(np.searchsorted(t, r.t_in))
        assert r.t_in > r.t_signal
        assert r.entry == pytest.approx(b.o[i] + r.side * cfg.tick)
        assert (b.c[i - 1] - r.stop) * r.side > 0
    old = Engine(b, study_config().with_(setups=("S5",))).run().trades
    assert not old.equals(tr)


def test_accounting(study):
    tr, cfg = study.trades, study.cfg
    cm = 2 * (cfg.comm_side + cfg.fee_side_micro) / cfg.usd_pt_micro
    assert np.allclose(tr["R_gross"] - tr["R_micro"], cm / tr["d0"])
    st = tr[tr["reason"] == "stop"]
    assert (st["R_gross"] <= -1.0).all()                                 # a stop never costs less than 1R
    one = tr[tr["t2"].isna()]
    assert np.allclose(one["R_gross"], (one["exit"] - one["entry"]) * one["side"] / one["d0"])
    assert study.days["R_micro"].sum() == pytest.approx(tr["R_micro"].sum())


def test_strict_mode_enforces_every_gate(frame):
    res = Engine(Bars(frame), Config()).run()
    tr = res.trades
    for g in GATES:
        if g == "L04_side" or not len(tr):
            continue
        assert tr[f"g_{g}"].all(), g
    if len(tr):
        need = tr["setup"].isin(["S1", "S5", "S11"])
        assert tr.loc[need, "g_L04_side"].all()
    assert len(tr) <= len(Engine(Bars(frame), study_config()).run().trades)


def test_no_lookahead(frame, study):
    """Cutting the tape at 10:17 on a day must not change anything the engine did before that minute."""
    cut_day = study.days["date"].iloc[len(study.days) // 2]
    cut = pd.Timestamp(cut_day, tz=NY) + pd.Timedelta(hours=10, minutes=17)
    part = Engine(Bars(frame[frame.index <= cut]), study_config()).run()
    cols = ["date", "t", "setup", "side", "placed", "blocked_by"]
    full_s = study.signals[(study.signals["date"] < cut_day) | ((study.signals["date"] == cut_day) & (study.signals["t"] < 617))]
    part_s = part.signals[(part.signals["date"] < cut_day) | ((part.signals["date"] == cut_day) & (part.signals["t"] < 617))]
    pd.testing.assert_frame_equal(full_s[cols].reset_index(drop=True), part_s[cols].reset_index(drop=True))
    full_t = study.trades[study.trades["date"] < cut_day].reset_index(drop=True)
    part_t = part.trades[part.trades["date"] < cut_day].reset_index(drop=True)
    pd.testing.assert_frame_equal(full_t, part_t)


def test_deterministic(frame, study):
    again = Engine(Bars(frame), study_config()).run()
    pd.testing.assert_frame_equal(again.trades, study.trades)


# ---------------------------------------------------------------- report
def test_cluster_t_and_loss_study(study):
    y = np.array([1.0, -1.0, 1.0, -1.0, 2.0, -2.0, 0.5, -0.5])
    x = np.array([1, 0, 1, 0, 1, 0, 1, 0])
    g = np.array(list("aabbccdd"))
    diff, t = report.cluster_t(y, x, g)
    assert diff == pytest.approx(2.25) and t > 2
    ls = report.loss_study(study.trades, min_n=5)
    assert {"cut", "n", "mean_R", "mean_R_rest", "t", "share_of_losses"} <= set(ls.columns)
    s = report.summary(study)
    assert s["trades"] == len(study.trades) and "t_R_micro" in s
