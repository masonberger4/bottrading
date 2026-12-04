"""Profit lane E1: the earnings-event builder. Positions are bought at the open of D0+2 and held without rebalancing,
ranks use the previous quarter's breakpoints, costs follow ADV, and no sealed day leaves the builder."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
import earn_event as EE  # noqa: E402
import earn_prices as EP  # noqa: E402


def _panel(n_stocks=30, start="2010-06-01", end="2011-12-30", seed=3):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, end)
    parts = []
    for k, s in enumerate(["SPY", "IWM"] + [f"S{j:02d}" for j in range(n_stocks)]):
        c = 20 * np.cumprod(1 + rng.normal(0.0003, 0.01, len(idx)))
        o = c * (1 + rng.normal(0, 0.002, len(idx)))
        parts.append(pd.DataFrame({"symbol": s, "date": idx, "open": o, "high": c, "low": c, "close": c, "adjclose": c,
                                   "volume": 100000.0 * (1 + k), "type": "ETF" if k < 2 else "EQUITY"}))
    return pd.concat(parts, ignore_index=True)


def _cal(panel, dates):
    syms = [s for s in panel["symbol"].unique() if s.startswith("S") and s != "SPY"]
    rows = [dict(date=pd.Timestamp(d), symbol=s, surprise=float(i - len(syms) / 2), noOfEsts=3.0)
            for d in dates for i, s in enumerate(syms)]
    return pd.DataFrame(rows)


def test_cost_follows_adv():
    assert list(EE.side_cost([0.6e6, 2e6, 9.9e6, 10e6, 49e6, 50e6, 1e9]) * 1e4) == [50, 25, 25, 10, 10, 5, 5]


def test_leg_is_buy_and_hold_from_the_open_and_ends_before_the_next_announcement():
    p = _panel()
    m = EE.market(p)
    ev = EE.events(_cal(p, ["2010-10-05", "2011-01-04", "2011-04-05"]), m)
    assert set(ev["group"]) <= {"SMALL", "BIG"} and ev["scored"].all()
    one = ev[(ev["symbol"] == "S05") & (ev["date"] == "2011-01-04")]
    lg = EE.leg(pd.concat([one] * 10), m, 2, 60)                        # ten copies so the leg is "in"
    s, d0, nxt = int(one["s"].iloc[0]), int(one["d0"].iloc[0]), int(one["next_d0"].iloc[0])
    e, x = d0 + 2, min(d0 + 60, nxt - 2)
    assert np.isfinite(lg.ret[e:x + 1]).all() and np.isnan(lg.ret[e - 1]) and np.isnan(lg.ret[x + 1])
    c = m.adj[:, s]
    sub = p[p["symbol"] == "S05"].set_index("date")
    assert lg.ret[e] == pytest.approx(c[e] / sub["open"].iloc[e] - 1)   # the first day is open to close
    assert lg.ret[e + 1] == pytest.approx(c[e + 1] / c[e] - 1)
    assert lg.ev_ret[0] == pytest.approx(c[x] / sub["open"].iloc[e] - 1)
    cs = float(EE.side_cost(one["adv"].iloc[0]))
    assert lg.cost[e] == pytest.approx(cs)                               # per $ of the leg at the entry
    assert lg.cost[x] == pytest.approx(cs * c[x] / c[x - 1])             # exit: on the value sold


def test_leg_with_fewer_than_ten_names_is_out_and_a_spread_is_flat_then():
    p = _panel()
    m = EE.market(p)
    ev = EE.events(_cal(p, ["2010-10-05", "2011-01-04"]), m)
    a = EE.leg(ev[ev["symbol"] < "S09"], m, 2, 60)
    b = EE.leg(ev[ev["symbol"] >= "S09"], m, 2, 60)
    assert np.isnan(a.ret).all() and np.isfinite(b.ret).any()
    assert (EE.spread(a, b, m) == 0).all()


def test_fifths_use_the_previous_quarter_only():
    q = pd.PeriodIndex(["2010Q4"] * 100 + ["2011Q1"] * 100, freq="Q")
    c = pd.DataFrame({"group": "SMALL", "q": q, "v": np.r_[np.arange(100.0), np.arange(100.0) * 1000]})
    f = EE.fifths(c, "v")
    assert f[:100].isna().all()                                         # no earlier quarter
    assert (f[100:] == np.r_[[1.0] * 1, [5.0] * 99]).all()              # judged against 2010Q4's breakpoints


def test_no_sealed_day_leaves_the_builder():
    p = _panel(start="2013-06-03", end="2014-06-30")
    m = EE.market(p)
    ev = EE.events(_cal(p, ["2013-10-08", "2013-12-17", "2014-02-04"]), m)
    lg = EE.leg(ev, m, 2, 60)
    sealed = ~m.choose
    assert np.isnan(lg.ret[sealed]).all() and (lg.count[sealed] == 0).all()
    x = EE.hedged(lg, m, "IWM")
    assert x.index.max() < pd.Timestamp("2014-01-01")
    EP.returns_guard(x)
    with pytest.raises(EP.Sealed):
        EP.returns_guard(pd.Series(0.0, index=pd.bdate_range("2013-12-30", "2014-01-03")))


def test_only_the_loader_names_the_raw_folder():
    for f in ("earn_event.py", "portfolio_e1.py"):
        assert "yahoo_stocks" not in (ROOT / "runs" / "profit" / f).read_text()
