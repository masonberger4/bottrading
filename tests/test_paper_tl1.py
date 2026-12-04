"""Paper record of TL1: the basket is the lane's losers from the closes to s, written once; the record is the lane's
basket return with the written costs; the event is the lane's formula; all only grow."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "paper_p1"))
import paper_tl1 as TP  # noqa: E402

NY = "America/New_York"
TL = TP.TL
EV = TP.days()
CAL = TP.PP.nyse_days(pd.Timestamp("2025-10-01"), pd.Timestamp("2027-02-05"))
FUNDS = [f"F{i:02d}" for i in range(24)]


def _data(seed=0):
    rng = np.random.default_rng(seed)
    r = pd.DataFrame(rng.normal(0, 0.006, (len(CAL), len(FUNDS))) + np.linspace(-0.0008, 0.0008, len(FUNDS)), index=CAL, columns=FUNDS)
    close = 12 * (1 + r).cumprod()
    dvol = pd.DataFrame(np.tile(np.linspace(3e5, 3e6, len(FUNDS)), (len(CAL), 1)), index=CAL, columns=FUNDS)
    dvol["F00"] = 1e5                                           # too thin: never eligible
    nav = close * 1.05
    nav_tr = nav.pct_change(fill_method=None)
    inp = dict(close=close, px=close, dvol=dvol, nav=nav, nav_tr=nav_tr, d=close / nav - 1)
    return dict(inp=inp, adj=close.copy(), navl=(1 + nav_tr.fillna(0.0)).cumprod(), rf=pd.Series(0.00015, index=CAL))


def _upto(d, day):
    cut = lambda v: v.loc[:day] if isinstance(v, (pd.DataFrame, pd.Series)) else v     # noqa: E731
    return dict(inp={k: cut(v) for k, v in d["inp"].items()}, adj=cut(d["adj"]), navl=cut(d["navl"]), rf=d["rf"])


def _evening(day):
    return day.tz_localize(NY) + pd.Timedelta(hours=20, minutes=23)


def test_event_days():
    assert [str(EV[k].date()) for k in ("Y0", "s", "T", "E")] == ["2025-12-31", "2026-12-30", "2026-12-31", "2027-01-29"]


def test_basket_is_the_lanes_losers_written_once(tmp_path):
    d = _data()
    s = EV["s"]
    before = CAL[CAL < s][-1]
    assert not len(TP.form(tmp_path, _upto(d, before)["inp"], EV, _evening(before)))            # not before s
    assert not len(TP.form(tmp_path, _upto(d, s)["inp"], EV, s.tz_localize(NY) + pd.Timedelta(hours=15)))   # not before its close
    b = TP.form(tmp_path, _upto(d, s)["inp"], EV, _evening(s))
    t = TL.signal_table(d["inp"], s, EV["Y0"])
    losers, winners = TL.thirds(t)
    g = TP.groups(b)
    assert g["LOSERS"] == sorted(losers) and g["WINNERS"] == sorted(winners) and len(losers) == len(t) // 3 and "F00" not in g["ALL"]
    assert not b["late"].any() and TP.side(b, losers) == pytest.approx(TL.cost(t, losers))
    later = _data(seed=5)                                       # other prices afterwards: the list stands
    again = TP.form(tmp_path, later["inp"], EV, _evening(EV["T"]))
    assert list(again["ticker"]) == list(b["ticker"]) and list(again["written_at"]) == list(b["written_at"])


def test_a_late_basket_uses_the_same_closes_and_none_after_the_deadline(tmp_path):
    d = _data()
    late_day = CAL[CAL > EV["T"]][0]
    changed = _upto(d, late_day)
    changed["inp"]["close"].loc[EV["T"]:] *= 3                  # nothing dated after s may matter
    b = TP.form(tmp_path, changed["inp"], EV, _evening(late_day))
    assert b["late"].all() and TP.groups(b)["LOSERS"] == sorted(TL.thirds(TL.signal_table(d["inp"], EV["s"], EV["Y0"]))[0])
    other = tmp_path / "x"
    other.mkdir()
    too_late = CAL[CAL > TP.DROP_AFTER][0]
    assert not len(TP.form(other, d["inp"], EV, _evening(too_late)))
    assert "NO EVENT" in TP.report(EV, pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), _evening(too_late))


def test_record_and_event_are_the_lanes_formula(tmp_path):
    d = _data()
    T, E = EV["T"], EV["E"]
    b = TP.form(tmp_path, _upto(d, EV["s"])["inp"], EV, _evening(EV["s"]))
    hold = CAL[(CAL > T) & (CAL <= E)]
    assert not len(TP.add_days(tmp_path, b, _upto(d, T), EV, _evening(T)))                       # bought at T: no day yet
    for day in hold[:5]:
        a = TP.add_days(tmp_path, b, _upto(d, day), EV, _evening(day))
        assert not len(TP.close_event(tmp_path, b, a, _upto(d, day), EV, _evening(day)))
    for day in hold[5:]:
        led = TP.add_days(tmp_path, b, _upto(d, day), EV, _evening(day))
    pd.testing.assert_frame_equal(led.iloc[:len(a)], a)
    assert list(led["date"]) == list(hold)
    L = TP.groups(b)["LOSERS"]
    reg = TL.basket_daily(d["adj"], L, T, E)
    cl = TL.cost(TL.signal_table(d["inp"], EV["s"], EV["Y0"]), L)
    assert np.allclose(led["losers"], reg) and led["cost"].iloc[0] == pytest.approx(cl) and led["cost"].iloc[-1] == pytest.approx(cl)
    assert (led["cost"].iloc[1:-1] == 0).all() and np.allclose(led["net"], led["losers"] - led["bills"] - led["cost"])
    ev = TP.close_event(tmp_path, b, led, d, EV, _evening(E)).iloc[0]
    assert ev["net"] == pytest.approx(TL.total(reg) - 0.00015 * len(hold) - 2 * cl)
    assert ev["usd_per_10k"] == pytest.approx(ev["net"] * 10_000) and ev["net_2x_costs"] == pytest.approx(ev["net"] - 2 * cl)
    Ln = TL.with_nav(d["inp"], L, T, E)
    assert ev["discount_capture"] == pytest.approx(TL.total(TL.basket_daily(d["adj"], Ln, T, E)) - TL.total(TL.basket_daily(d["navl"], Ln, T, E)) - 2 * cl)
    once = TP.close_event(tmp_path, b, led, _data(seed=9), EV, _evening(E) + pd.Timedelta(days=1))
    assert once["net"].iloc[0] == pytest.approx(ev["net"])      # written once
    text = TP.report(EV, b, led, once, _evening(E))
    assert "EVENT CLOSED" in text and "not part of P" in text


def test_waiting_before_the_window_reads_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(TP, "use_store", lambda s: (_ for _ in ()).throw(AssertionError("no data before the window")))
    text = TP.run_all(tmp_path, pd.Timestamp("2026-12-04 20:23", tz=NY))
    assert "Waiting" in text and "2026-12-30" in text and "2027-01-29" in text and not (tmp_path / "basket.csv").exists()


def test_no_broker_code():
    text = (ROOT / "runs" / "paper_p1" / "paper_tl1.py").read_text().lower()
    for word in ("schwab", "place_order", "submit("):
        assert word not in text
