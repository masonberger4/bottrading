"""Paper book of the forum rule FM-C: the 15:50 decision is the frozen tree on the 15:50 prices, the ledger is the frozen
scoring of the decision log, and both only grow."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "paper_p1"))
import paper_fmc as FC  # noqa: E402

NY = "America/New_York"
CAL = FC.PP.nyse_days(pd.Timestamp("2025-01-02"), pd.Timestamp("2026-06-30"))
T0 = pd.Timestamp("2026-03-02")                                 # the test's START


def _closes(seed=0):
    rng = np.random.default_rng(seed)
    out = {}
    for k, t in enumerate(FC.FUNDS):
        drift = np.sin(np.arange(len(CAL)) / (25 + 7 * k)) * 0.004
        out[t] = 50 * np.cumprod(1 + drift + rng.normal(0, 0.012, len(CAL)))
    return pd.DataFrame(out, index=CAL)


def _minutes(close, days, noise=0.0, seed=1, half=()):
    """1-minute bars of each fund whose price before the close is the close times (1 + noise)."""
    rng = np.random.default_rng(seed)
    bars = {}
    for t in FC.FUNDS:
        parts = []
        for d in days:
            n = 210 if d in half else 390
            idx = pd.date_range(d + pd.Timedelta("09:30:00"), periods=n, freq="1min", tz=NY)
            px = close.at[d, t] * (1 + rng.normal(0, noise, n))
            parts.append(pd.Series(px, index=idx))
        bars[t] = pd.concat(parts)
    return bars


@pytest.fixture
def start(monkeypatch):
    monkeypatch.setattr(FC, "START", T0)


def _evening(store, close, d, noise=0.0, half=()):
    now = d.tz_localize(NY) + pd.Timedelta(hours=20, minutes=23)
    snaps = FC.update_snaps(store, now, _minutes(close, [d], noise, half=half))
    dec = FC.write_decisions(store, close[:d], snaps, now)
    ret = close[:d].pct_change(fill_method=None)
    return dec, FC.add_days(store, dec, ret, pd.Series(0.0001, index=CAL), now), now


def test_the_1550_price_is_the_last_bar_before_it():
    d = CAL[-1]
    idx = pd.date_range(d + pd.Timedelta("09:30:00"), periods=391, freq="1min", tz=NY)
    b = pd.Series(np.arange(391.0), index=idx)
    assert FC.snap_of_day(b, False) == (379.0, "15:49")         # not the 15:50 bar, which ends at 15:51
    b.iloc[370:380] = np.nan                                    # no trade 15:40 to 15:49: the last one before
    assert FC.snap_of_day(b, False) == (369.0, "15:39")
    b.iloc[360:370] = np.nan                                    # nothing since 15:30: no price
    assert FC.snap_of_day(b, False) is None
    assert FC.snap_of_day(b, True) == (199.0, "12:49")          # a half day: ten minutes before the 13:00 close


def test_decision_is_the_frozen_tree_on_the_1550_prices(tmp_path, start):
    close = _closes()
    days = CAL[(CAL >= T0) & (CAL <= "2026-05-29")]
    for d in days:
        dec, led, now = _evening(tmp_path, close, d)
    hind = FC.FR.ftlt(close).reindex(days)
    assert len(dec) == len(days) and (dec["fund"].to_numpy() == hind.to_numpy()).all()      # same prices, same tree
    assert dec["fund"].nunique() >= 2
    snap = close.loc[days[5]] * 1.2                             # other prices at 15:50, another row for the tree
    one = FC.decide_day(close, days[5], snap)
    c = close[:days[5]].copy()
    c.loc[days[5]] = snap
    assert one["fund"] == FC.FR.ftlt(c).iloc[-1] and one["tqqq"] == snap["TQQQ"]
    assert FC.decide_day(close, days[5], snap * 1.3) is None    # more than 20% from the day's close: refused
    assert FC.decide_day(close, days[5], snap.drop("TLT")) is None
    before = FC.update_snaps(tmp_path, now + pd.Timedelta(hours=1), _minutes(close * 1.01, days[-3:]))
    assert len(before) == 8 * len(days) and np.isclose(before["price"].iloc[-1], close.loc[days[-1]].iloc[-1])   # the first reading stands
    text = FC.report(tmp_path, led, dec, close[:days[-1]], before, now)
    assert "differs from the one the actual close gives on 0 day(s)" in text and "JUDGED ON ALPHA" in text


def test_ledger_is_the_frozen_score_and_only_grows(tmp_path, start):
    close = _closes()
    days = CAL[(CAL >= T0) & (CAL <= "2026-04-30")]
    cash = pd.Series(0.0001, index=CAL)
    for d in days[:-10]:
        dec, a, _ = _evening(tmp_path, close, d)
    assert a["date"].min() == days[1] and a["date"].max() == days[-11]          # the first decision earns the next day
    for d in days[-10:]:
        dec, b, _ = _evening(tmp_path, close, d)
    pd.testing.assert_frame_equal(b.iloc[:len(a)], a)
    w = FC.FR.weights_from_choice(dec.set_index("date")["fund"]).reindex(columns=list(FC.FUNDS), fill_value=0.0)
    sc = FC.FR.score(w, close.pct_change(fill_method=None), cash, FC.FD.SIDE_BP)
    assert np.allclose(b.set_index("date")["net"], sc["net"].reindex(b["date"]))
    assert b["cost"].iloc[0] == pytest.approx(FC.FD.SIDE_BP[dec["fund"].iloc[0]] / 1e4)     # day one: one side to buy in
    held = dec.set_index("date")["fund"].shift(1).reindex(b["date"])
    assert (b["held"].to_numpy() == held.to_numpy()).all()
    assert np.allclose(b["bench"], close["TQQQ"].pct_change().reindex(b["date"]) - 0.0001)


def test_a_missed_day_keeps_the_fund_and_is_not_filled_in_later(tmp_path, start):
    close = _closes()
    days = CAL[(CAL >= T0) & (CAL <= "2026-03-31")]
    miss = days[6]
    for d in days:
        if d != miss:
            dec, led, now = _evening(tmp_path, close, d)
    assert miss not in set(dec["date"]) and len(dec) == len(days) - 1
    after = led.set_index("date").at[days[7], "held"]
    assert after == dec.set_index("date").at[days[5], "fund"]                   # the fund held stood
    snaps = FC.update_snaps(tmp_path, now + pd.Timedelta(hours=1), _minutes(close, [miss]))
    again = FC.write_decisions(tmp_path, close, snaps, now + pd.Timedelta(hours=1))
    assert miss not in set(again["date"])                                       # too late: its day is already scored


def test_no_decision_before_start_or_before_1550(tmp_path, start):
    close = _closes()
    early = CAL[CAL < T0][-1]
    now = early.tz_localize(NY) + pd.Timedelta(hours=20)
    assert not len(FC.update_snaps(tmp_path, now, _minutes(close, [early])))
    assert not len(FC.update_snaps(tmp_path, T0.tz_localize(NY) + pd.Timedelta(hours=15, minutes=40), _minutes(close, [T0])))
    half = FC.update_snaps(tmp_path, T0.tz_localize(NY) + pd.Timedelta(hours=13), _minutes(close, [T0], half=(T0,)))
    assert len(half) == 8 and set(half["bar"]) == {"12:49"}
    assert "No decision yet" in FC.report(tmp_path, pd.DataFrame(), FC.read_decisions(tmp_path), close, half, now)


def test_no_broker_code():
    text = (ROOT / "runs" / "paper_p1" / "paper_fmc.py").read_text().lower()
    for word in ("schwab", "place_order", "submit("):
        assert word not in text
