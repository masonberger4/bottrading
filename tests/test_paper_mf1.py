"""Paper test of the bond-fund sleeve MF1: evening-by-evening orders equal the registered rule, the brokers' rules hold,
the ledger holds no estimate and only grows."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "paper_p1"))
import paper_mf1 as MF  # noqa: E402

NY = "America/New_York"
CAL = MF.PP.nyse_days(pd.Timestamp("2025-06-02"), pd.Timestamp("2026-06-30"))
FUNDS = pd.DataFrame({"group": ["HY", "HY", "LOAN", "MUNI", "MUNI", "EM"], "no_load": True},
                     index=pd.Index(["A", "B", "C", "D", "E", "F"], name="sym"))
RF = pd.Series(0.00015, index=CAL)
FIRST = pd.Timestamp("2026-01-05")                              # the first evening of the test


def _data(income: bool, seed=0):
    """Slow-moving NAVs (so the signal flips a few times a year); with `income`, a dividend on each month's last day."""
    rng = np.random.default_rng(seed)
    nav, div = {}, {}
    for k, s in enumerate(FUNDS.index):
        drift = np.sin(np.arange(len(CAL)) / (18 + 5 * k)) * 0.0012
        nav[s] = 10 * np.cumprod(1 + drift + rng.normal(0, 0.0008, len(CAL)))
        d = np.zeros(len(CAL))
        if income:
            last = np.r_[CAL.to_period("M")[1:] != CAL.to_period("M")[:-1], True]
            d[last] = 0.004 * nav[s][last]
        div[s] = d
    return pd.DataFrame(nav, index=CAL), pd.DataFrame(div, index=CAL)


def _evenings(store, nav, div, days, skip=(), H=30):
    for d in days:
        if d in skip:
            continue
        MF.evening(store, nav[:d], div[:d], RF, FUNDS, d.tz_localize(NY) + pd.Timedelta(hours=18, minutes=40), H)


@pytest.fixture
def no_payouts(monkeypatch):
    """The synthetic funds without income pay nothing, which the data check would refuse."""
    monkeypatch.setattr(MF, "YIELD_MIN", -1.0)


@pytest.mark.parametrize("H", [30, 90])
def test_evening_orders_equal_the_registered_rule(tmp_path, no_payouts, H):
    nav, div = _data(income=False)
    days = CAL[(CAL >= FIRST) & (CAL <= "2026-06-26")]
    _evenings(tmp_path, nav, div, days, H=H)
    orders, runs = MF.read_orders(tmp_path), MF.read_runs(tmp_path)
    assert len(runs) == len(days) and (orders["action"] == "SELL").sum() >= (3 if H == 30 else 1)
    assert (orders["fill_date"] > orders["decided_on"]).all()   # decided on NAVs to the day before the fill
    assert runs["fill_date"].iloc[0] == CAL[CAL > FIRST][0]
    ret, _ = MF.MT.returns_frame(nav, div)
    first = runs["fill_date"].min()
    want = MF.MT.wants(ret, RF, MF.L)
    pos, _ = MF.MT.positions(want, MF.MT.live(ret), ((str(first.date()), "2100-01-01"),), H, 30)
    mine = MF.positions_from(orders, ret.index, ret.columns)
    span = (ret.index >= first) & (ret.index <= days[-1])
    assert (pos[span] == mine[span]).all().all()
    c = MF.check_broker_rules(orders, H)
    assert c["sales"] >= (3 if H == 30 else 1) and c["median_days_held"] > H
    assert H == 30 or c["inside_90"] == 0                       # the hold-90 book never sells inside 90 days
    fr = MF.frames(nav[:days[-1]], div[:days[-1]], days[-1])
    assert MF.tracking(tmp_path, fr, RF, H)["differ"] == 0


def test_broker_rules_are_enforced():
    def log(rows):
        return pd.DataFrame([dict(sym="A", action=a, fill_date=pd.Timestamp(d)) for a, d in rows])
    MF.check_broker_rules(log([("BUY", "2026-01-05"), ("SELL", "2026-02-05"), ("BUY", "2026-03-09")]))
    with pytest.raises(RuntimeError, match="holding rule"):     # a sale 30 days after the purchase is a round trip
        MF.check_broker_rules(log([("BUY", "2026-01-05"), ("SELL", "2026-02-04")]))
    with pytest.raises(RuntimeError, match="re-purchase rule"):
        MF.check_broker_rules(log([("BUY", "2026-01-05"), ("SELL", "2026-02-10"), ("BUY", "2026-03-12")]))
    with pytest.raises(RuntimeError):
        MF.check_broker_rules(log([("BUY", "2026-01-05"), ("BUY", "2026-03-12")]))
    ok60 = log([("BUY", "2026-01-05"), ("SELL", "2026-03-06")])                 # 60 days: fine at hold 30, not at hold 90
    MF.check_broker_rules(ok60)
    with pytest.raises(RuntimeError, match="holding rule"):
        MF.check_broker_rules(ok60, 90)


def test_the_two_books_and_the_payout_check(tmp_path):
    funds = MF.fund_list()
    h30 = funds[~funds.index.isin(MF.VARIANTS["h30"]["drop"])]
    h90 = funds[~funds.index.isin(MF.VARIANTS["h90"]["drop"])]
    assert len(funds) == 27 and len(h30) == 23 and len(h90) == 26 and set(h30.index) < set(h90.index)
    for s in ("NHFIX", "PAXHX", "USHYX", "PRHYX", "LBHYX"):                     # fee, unconfirmed, closed, bad data
        assert s not in h30.index
    assert "PRHYX" not in h90.index and "LBHYX" not in h90.index and "NHFIX" in h90.index
    assert (MF.VARIANTS["h30"]["H"], MF.VARIANTS["h90"]["H"]) == (30, 90)
    nav, div = _data(income=True)
    t = pd.Timestamp("2026-03-20")
    assert not MF.frames(nav[:t], div[:t], t)["refused"]                        # 4.8% a year: fine
    big = div.copy()
    big["B"] *= 5                                                               # payouts five times too large (the LBHYX case)
    none = div.copy()
    none["E"] = 0.0
    assert MF.frames(nav[:t], big[:t], t)["refused"] == ["B"] and MF.frames(nav[:t], none[:t], t)["refused"] == ["E"]
    text = MF.evening(tmp_path, nav[:t], big[:t], RF, FUNDS, t.tz_localize(NY) + pd.Timedelta(hours=18, minutes=40))
    assert "Refused by the data check tonight" in text and "B" not in set(MF.read_orders(tmp_path)["sym"])


def test_one_run_a_fill_date_and_no_run_no_orders(tmp_path, no_payouts):
    nav, div = _data(income=False)
    days = CAL[(CAL >= FIRST) & (CAL <= "2026-03-31")]
    skipped = days[10]
    _evenings(tmp_path, nav, div, days, skip=(skipped,))
    runs = MF.read_runs(tmp_path)
    missed_fill = CAL[CAL > skipped][0]
    assert missed_fill not in set(runs["fill_date"]) and missed_fill not in set(MF.read_orders(tmp_path)["fill_date"])
    n = len(MF.read_orders(tmp_path))
    d = days[-1]
    MF.evening(tmp_path, nav[:d], div[:d], RF, FUNDS, d.tz_localize(NY) + pd.Timedelta(hours=21))   # a second run the same evening
    assert len(MF.read_runs(tmp_path)) == len(runs) and len(MF.read_orders(tmp_path)) == n
    with pytest.raises(RuntimeError, match="look ahead"):       # a NAV dated on the fill date must stop the run
        nxt = CAL[CAL > d][0]
        fresh = tmp_path / "fresh"
        fresh.mkdir()
        MF.write_orders(fresh, MF.frames(nav[:nxt], div[:nxt], nxt), RF, nxt.tz_localize(NY) + pd.Timedelta(hours=10))


def test_income_estimate_and_late_navs(tmp_path):
    nav, div = _data(income=True)
    t = pd.Timestamp("2026-03-20")                              # mid-month: March's dividend is not posted yet
    fr = MF.frames(nav[:t], div[:t], t)
    full, _ = MF.MT.returns_frame(nav, div)                     # with hindsight
    assert set(fr["kind"]) == {"accrual"}
    gap_est = (fr["live"].loc[t] - full.loc[t]).abs().max()
    gap_none = (fr["final"].loc[t] - full.loc[t]).abs().max()
    assert gap_est < 0.25 * gap_none                            # the estimate recovers most of the day's accrued income
    assert t not in MF.final_days(fr, t) and pd.Timestamp("2026-02-27") in MF.final_days(fr, t)
    late = nav[:t].copy()
    late.loc[t, "A"] = np.nan                                   # A's NAV of today is not out yet
    fr2 = MF.frames(late, div[:t], t)
    assert fr2["late"] == ["A"] and not fr2["missing"] and np.isfinite(fr2["live"].loc[t, "A"])
    none = nav[:CAL[CAL < t][-1]]                               # no fund has today's NAV: the evening still knows the date
    text = MF.evening(tmp_path, none, div[:t], RF, FUNDS, t.tz_localize(NY) + pd.Timedelta(hours=18, minutes=40))
    assert "NOT OUT YET (6 of 6 late)" in text and not len(MF.read_runs(tmp_path))      # it waits, and writes nothing
    nxt = CAL[CAL > t][0]
    text = MF.evening(tmp_path, none, div[:t], RF, FUNDS, nxt.tz_localize(NY) + pd.Timedelta(hours=8, minutes=30))
    assert "Late NAVs at that run: 6" in text and len(MF.read_runs(tmp_path)) == 1     # the morning run decides on what is known
    drop = div.copy() * 0
    assert MF.estimate(nav["A"], drop["A"], CAL).equals(drop["A"])


def test_ledger_has_no_estimate_and_only_grows(tmp_path):
    nav, div = _data(income=True)
    days = CAL[(CAL >= FIRST) & (CAL <= "2026-04-15")]
    _evenings(tmp_path, nav, div, days[:-20])
    a = pd.read_csv(tmp_path / "mf1_daily.csv", parse_dates=["date"])
    assert a["date"].max() <= pd.Timestamp("2026-02-27")        # March days wait for March's dividend
    _evenings(tmp_path, nav, div, days[-20:])
    b = pd.read_csv(tmp_path / "mf1_daily.csv", parse_dates=["date"])
    pd.testing.assert_frame_equal(b.iloc[:len(a)], a)
    assert b["date"].max() == pd.Timestamp("2026-03-31") and b["date"].is_monotonic_increasing and b["date"].is_unique
    first = MF.read_runs(tmp_path)["fill_date"].min()
    assert b["date"].min() == CAL[CAL > first][0]               # the day after the first fill is the first that earns
    ret, _ = MF.MT.returns_frame(nav, div)                      # the registered return, with hindsight
    reg = MF.book(MF.read_orders(tmp_path), ret, RF, FUNDS)
    assert np.allclose(b.set_index("date")["ALL"], reg.loc[b["date"], "ALL"])
    assert np.allclose(b["usd"], b["ALL"] * MF.CAPITAL_1K)


def test_no_broker_code():
    for f in ("paper_mf1.py", "run_all.py"):
        text = (ROOT / "runs" / "paper_p1" / f).read_text().lower()
        for word in ("schwab_broker", "place_order", "submit("):
            assert word not in text


def test_the_broker_books(tmp_path, no_payouts):
    """Schwab: hold 90 on the OneSource funds (the same list the broker-fit row scored). Vanguard Roth: hold 30 on
    Vanguard's own four. A book with two of the four groups runs, and its basket is the mean of the groups it has."""
    sys.path.insert(0, str(ROOT / "runs" / "profit"))
    import mf1_broker_fit as BF
    books = MF.book_funds()
    assert list(books) == ["h30", "h90", "schwab", "vanguard"] and len(books["h30"]) == 23 and len(books["h90"]) == 26
    sch, van = books["schwab"], books["vanguard"]
    assert sorted(sch.index) == sorted(BF.schwab_list()) and len(sch) == 63
    assert sch["group"].value_counts().to_dict() == {"HY": 27, "MUNI": 17, "LOAN": 14, "EM": 5}
    assert not set(sch.index) & {"PRHYX", "LBHYX", "PAXHX", "VWEHX", "FAGIX"}       # closed, bad data, 2% fee, transaction-fee funds
    assert tuple(van.index) == MF.VANGUARD == BF.VANGUARD and set(van["group"]) == {"HY", "MUNI"}
    assert (MF.VARIANTS["schwab"]["H"], MF.VARIANTS["vanguard"]["H"]) == (90, 30)
    two = FUNDS.loc[["A", "D", "E"]]                                                # one high-yield, two municipal
    nav, div = _data(income=False)
    days = CAL[(CAL >= FIRST) & (CAL <= pd.Timestamp("2026-06-12"))]
    for d in days:
        text = MF.evening(tmp_path, nav[two.index][:d], div[two.index][:d], RF, two,
                          d.tz_localize(NY) + pd.Timedelta(hours=18, minutes=40), 30, 0.0234, "x", "Vanguard Roth")
    led = pd.read_csv(tmp_path / "mf1_daily.csv")
    assert "### Vanguard Roth (3 funds)" in text and len(led) > 60
    assert led["LOAN"].isna().all() and led["EM"].isna().all() and led["ALL"].notna().all()
    assert np.allclose(led["ALL"], led[["HY", "MUNI"]].mean(axis=1))
    MF.check_broker_rules(MF.read_orders(tmp_path), 30)


def test_the_evening_quote_fills_the_day_the_history_lacks(tmp_path, monkeypatch):
    days = MF.PP.nyse_days(pd.Timestamp("2026-11-02"), pd.Timestamp("2026-12-03"))
    hist = pd.DataFrame({"close": 10.0, "adjclose": 10.0, "div": 0.0, "split": 0.0}, index=days[:-1].rename("date"))
    monkeypatch.setattr(MF.MD, "_chart", lambda s: ({}, hist.copy()))
    monkeypatch.setattr(MF.MD, "SLEEP", 0)
    now = pd.Timestamp("2026-12-03 20:23", tz=NY)
    quote = {"A": (days[-1], 10.05, 0.0),                       # tonight's NAV: added
             "B": (days[-2], 10.0, 0.0),                        # the quote is yesterday's: nothing to add
             "C": None,                                         # no quote
             "D": (pd.Timestamp("2026-12-04"), 9.0, 0.0)}       # a date after today: refused
    monkeypatch.setattr(MF, "quote_nav", lambda s: quote[s])
    assert MF.download(tmp_path, list(quote), now) == []
    nav, div = MF.load(tmp_path, list(quote))
    assert nav.index[-1] == days[-1] and nav.loc[days[-1], "A"] == 10.05 and nav.loc[days[-1], ["B", "C", "D"]].isna().all()
    q = pd.read_csv(tmp_path / "raw" / "_quotes.csv")
    assert list(q["sym"]) == ["A"] and "1 so far, 0 of the 0 checked" in MF.quote_check(tmp_path, now)
    hist2 = pd.concat([hist, pd.DataFrame({"close": 10.2, "adjclose": 10.2, "div": 0.0, "split": 0.0}, index=days[-1:])])
    monkeypatch.setattr(MF.MD, "_chart", lambda s: ({}, hist2.copy()))          # later the history has the day, another NAV
    monkeypatch.setattr(MF, "quote_nav", lambda s: (days[-1], 10.05, 0.0))
    MF.download(tmp_path, ["A"], now + pd.Timedelta(days=1))
    assert MF.load(tmp_path, ["A"])[0].loc[days[-1], "A"] == 10.2               # the history wins once it has the day
    assert "1 of the 1 checked" in MF.quote_check(tmp_path, pd.Timestamp.now(tz=NY) + pd.Timedelta(days=1))
