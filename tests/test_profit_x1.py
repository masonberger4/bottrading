"""Profit lane X1: the cross-section builder. Books are buy-and-hold between formations, costs are charged on the
dollars traded, the reversal signal is sector-relative with earnings days left out, and no sealed day leaves."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
import earn_prices as EP  # noqa: E402
import xs_build as XB  # noqa: E402


def _panel(n_stocks=120, start="2009-03-02", end="2010-06-30", seed=5, vol=5e7):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, end)
    parts = []
    for k, s in enumerate(["SPY", "IWM"] + [f"S{j:03d}" for j in range(n_stocks)]):
        c = 20 * np.cumprod(1 + rng.normal(0.0003, 0.02, len(idx)))
        o = np.r_[c[0], c[:-1]] * (1 + rng.normal(0, 0.005, len(idx)))
        parts.append(pd.DataFrame({"symbol": s, "date": idx, "open": o, "high": c, "low": c, "close": c, "adjclose": c,
                                   "volume": vol, "type": "ETF" if k < 2 else "EQUITY"}))
    return pd.concat(parts, ignore_index=True)


def _sectors(panel, n=3):
    syms = sorted(s for s in panel["symbol"].unique() if s.startswith("S") and s != "SPY")
    return pd.Series({s: f"sec{i % n}" for i, s in enumerate(syms)})


def _mkt(**kw):
    p = _panel(**kw)
    return XB.market(p, _sectors(p)), p


def test_cost_follows_adv():
    assert list(XB.side_cost([np.nan, 0.6e6, 2e6, 9.9e6, 10e6, 49e6, 50e6, 1e9]) * 1e4) == [50, 50, 25, 25, 10, 10, 5, 5]


def test_market_returns_split_into_overnight_and_intraday_and_a_bad_open_is_the_previous_close():
    p = _panel(n_stocks=30)
    k = p.index[(p["symbol"] == "S003")][50]
    p.loc[k, "open"] = 0.0
    m = XB.market(p, _sectors(p))
    np.testing.assert_allclose(((1 + m.r_on) * (1 + m.r_oc))[1:], (1 + m.r)[1:], rtol=1e-12)   # row 0: a first bar
    s = m.col("S003")
    assert m.r_on[50, s] == 0.0 and m.r_oc[50, s] == pytest.approx(m.r[50, s])
    assert m.blocks[0][0] == int(np.searchsorted(m.days.values, np.datetime64("2010-01-01")))   # bdate_range keeps the holiday
    assert len(m.blocks) == 1 and m.blocks[0][1] == len(m.days) - 1


def test_reversal_signal_is_sector_relative_and_leaves_out_earnings_days():
    p = _panel()
    sec = _sectors(p)
    cal = pd.DataFrame({"date": [pd.Timestamp("2010-02-10")], "symbol": ["S007"]})
    m = XB.market(p, sec, cal)
    x = XB.reversal_signal(m, 5)
    d = int(np.searchsorted(m.days.values, np.datetime64("2010-02-12")))
    s = m.col("S010")
    mates = [m.col(t) for t in sec.index[sec == sec["S010"]]]
    want = sum(m.r[t, s] - m.r[t, mates].mean() for t in range(d - 4, d + 1))
    assert x[d, s] == pytest.approx(want)
    s7 = m.col("S007")
    mates7 = [m.col(t) for t in sec.index[sec == sec["S007"]]]
    d0 = int(np.searchsorted(m.days.values, np.datetime64("2010-02-10")))
    want7 = sum(m.r[t, s7] - m.r[t, mates7].mean() for t in range(d - 4, d + 1) if abs(t - d0) > 1)
    assert x[d, s7] == pytest.approx(want7)
    xp = XB.reversal_signal(m, 5, plain=True)
    assert xp[d, s] == pytest.approx(np.prod(1 + m.r[d - 4:d + 1, s]) - 1)


def test_book_traded_at_the_close_is_buy_and_hold_and_pays_for_what_it_trades(monkeypatch):
    monkeypatch.setattr(XB, "MIN_BOOK", 1)
    m, _ = _mkt(n_stocks=30)
    b0, b1 = m.blocks[0]
    a, b, c = m.col("S001"), m.col("S002"), m.col("S003")
    forms = np.array([b0 - 1, b0 + 2])

    def select(f, hl, hs, t0, hold_end):
        return (np.array([a, b]) if f == b0 - 1 else np.array([b, c])), np.array([c])

    end = b0 + 5
    lg, sh = XB.run_book(m, forms, end, "close", select)
    v = np.cumprod(1 + m.r[b0:b0 + 3, [a, b]], axis=0) * 0.5
    assert lg.ret[b0] == pytest.approx(v[0].sum() - 1)
    assert lg.ret[b0 + 2] == pytest.approx(v[2].sum() / v[1].sum() - 1)
    w = v[2] / v[2].sum()                                     # drifted weights when the book re-forms
    assert lg.cost[b0] == pytest.approx(5e-4)                 # the whole book is bought at 5 bp
    assert lg.cost[b0 + 3] == pytest.approx((w[0] + abs(0.5 - w[1]) + 0.5) * 5e-4)
    assert lg.turn[b0 + 3] == pytest.approx(w[0] + abs(0.5 - w[1]) + 0.5)
    assert lg.ret[b0 + 3] == pytest.approx(m.r[b0 + 3, [b, c]].mean())
    assert lg.cost[end] == pytest.approx(5e-4)                # sold at the block's last close
    assert np.isnan(lg.ret[b0 - 1]) and np.isnan(lg.ret[end + 1])
    assert sh.cost[b0 + 3] == pytest.approx(abs(1 - 1.0) * 5e-4)   # the short book keeps its one name


def test_book_traded_at_the_open_gives_the_old_names_the_night_and_the_new_names_the_day(monkeypatch):
    monkeypatch.setattr(XB, "MIN_BOOK", 1)
    m, _ = _mkt(n_stocks=30)
    b0, _ = m.blocks[0]
    a, b = m.col("S001"), m.col("S002")
    forms = np.array([b0 - 1, b0 + 1])

    def select(f, hl, hs, t0, hold_end):
        return (np.array([a]) if f == b0 - 1 else np.array([b])), np.array([b])

    lg, _ = XB.run_book(m, forms, b0 + 4, "open", select)
    assert lg.ret[b0] == pytest.approx(m.r_oc[b0, a])
    assert lg.ret[b0 + 1] == pytest.approx(m.r[b0 + 1, a])
    assert lg.ret[b0 + 2] == pytest.approx((1 + m.r_on[b0 + 2, a]) * (1 + m.r_oc[b0 + 2, b]) - 1)
    assert lg.cost[b0 + 2] == pytest.approx(2 * 5e-4)


def test_rows_hold_scored_days_only_and_the_hold_rule_trades_less():
    m, _ = _mkt()
    x = XB.reversal_signal(m, 5)
    plain = XB.reversal(m, x, 5, XB.BIG_ADV, np.inf)
    held = XB.reversal(m, x, 5, XB.BIG_ADV, np.inf, hold_rule=True)
    for row in (plain, held):
        EP.returns_guard(row.gross)
        assert row.gross.index.min() >= pd.Timestamp("2010-01-01")
        assert np.isfinite(row.gross).all() and np.isfinite(row.cost).all()
    assert plain.names == pytest.approx(24.0)                 # a fifth of 120
    assert held.turn.mean() < plain.turn.mean()
    assert plain.cost.mean() > 0 and plain.net(2.0).mean() < plain.net().mean() < plain.gross.mean()
    grp = XB.reversal(m, x, 5, XB.BIG_ADV, np.inf, whole_group=True)
    assert abs(grp.gross).max() < 1e-12


def test_reversal_finds_a_planted_reversal_and_seasonality_a_planted_season():
    p = _panel(seed=11)
    rng = np.random.default_rng(1)
    idx = pd.bdate_range("2009-03-02", "2010-06-30")
    parts = []
    for s, g in p.groupby("symbol", sort=False):
        g = g.copy()
        if s.startswith("S") and s != "SPY":
            e = rng.normal(0, 0.02, len(idx))
            r = e - 0.5 * np.r_[0, e[:-1]]                    # yesterday's move half reverses today
            c = 20 * np.cumprod(1 + r)
            g["close"] = g["adjclose"] = g["high"] = g["low"] = c
            g["open"] = np.r_[c[0], c[:-1]]
        parts.append(g)
    p2 = pd.concat(parts, ignore_index=True)
    m = XB.market(p2, _sectors(p2))
    x = XB.reversal_signal(m, 5)
    row = XB.reversal(m, x, 5, XB.BIG_ADV, np.inf)
    assert row.gross.mean() / row.gross.std() * np.sqrt(len(row.gross)) > 3


def test_weekday_and_overnight_rows_run_and_cost_what_they_trade():
    m, _ = _mkt()
    wd = XB.season_weekday(m, min_obs=20)
    assert wd.names == pytest.approx(24.0) and wd.turn.mean() > 1.0
    on = XB.overnight(m)
    live = on.turn > 0
    assert live.any() and np.allclose(on.cost[live], 4 * 5e-4 + XB.BORROW_YR / 252)
    EP.returns_guard(wd.gross)
    EP.returns_guard(on.gross)
    d = on.gross.index[live][3]
    i = int(np.searchsorted(m.days.values, np.datetime64(d)))
    assert abs(on.long[d]) <= np.abs(m.r_on[i]).max()


def test_month_seasonality_needs_five_years_and_ranks_on_the_same_calendar_month():
    p = _panel(n_stocks=110, start="2003-01-02", end="2010-06-30", seed=2)
    m = XB.market(p, _sectors(p))
    sm = XB.season_month(m)
    assert sm.names == pytest.approx(22.0)
    EP.returns_guard(sm.gross)
    assert sm.turn.mean() > 0
    short = _panel(n_stocks=110, start="2007-01-02", end="2010-06-30", seed=2)
    m2 = XB.market(short, _sectors(short))
    assert XB.season_month(m2).names == 0.0                  # under five same-month years: no book
