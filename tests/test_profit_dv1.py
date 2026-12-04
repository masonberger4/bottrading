"""Profit lane DV1: plumbing tests on synthetic data (a planted pay-date edge is recovered, the placebo is not)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "profit"))
import dv_rules as DV  # noqa: E402

NS, ND, PLANT = 60, 330, 0.0020


def make(seed=1, plant=PLANT, cheap=None, noise=0.002):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2016-01-04", periods=ND)
    syms = [f"S{k:02d}" for k in range(NS)]
    cal, rets = [], rng.normal(0, noise, (ND, NS))
    for k, s in enumerate(syms):
        for j in range(4):
            d0 = 80 + (k % 6) * 7 + 63 * j
            if d0 + 12 >= ND:
                continue
            rets[d0, k] += plant
            cal.append(dict(symbol=s, name=f"{s} Corp. Common Stock", ex_date=days[d0 - 10], pay_date=days[d0],
                            record_date=days[d0 - 9], announce_date=days[d0 - 25], amount=0.30, annual=1.2))
    px = 30.0 * np.cumprod(1 + rets, axis=0)
    if cheap is not None:
        px[:, cheap] = px[:, cheap] / px[0, cheap] * 3.0
    rows = [dict(symbol=s, date=d, open=px[i, k] * 0.999, close=px[i, k], volume=1e6, close_split=px[i, k])
            for k, s in enumerate(syms) for i, d in enumerate(days)]
    return pd.DataFrame(rows), pd.DataFrame(cal)


def run(daily, cal, **kw):
    pn = DV.panel(daily, min_symbols=10)
    ev = DV.events(cal, pn)
    ctl = DV.controls(pn, ev)
    d0 = ev["d0_i"].to_numpy()
    shift = kw.pop("shift", 0)
    return pn, ev, DV.basket(pn, ev, ctl, d0 + shift, d0 + shift, **kw)


def test_planted_edge_is_recovered_and_placebo_is_flat():
    daily, cal = make()
    _, ev, b = run(daily, cal)
    on = b["n"] >= DV.MIN_BASKET
    assert on.sum() >= 15 and b["events"] == len(ev)
    assert abs(b["excess"][on].mean() - PLANT) < 0.0005
    _, _, p = run(daily, cal, shift=10)
    assert abs(p["excess"][p["n"] >= DV.MIN_BASKET].mean()) < 0.0005


def test_costs_are_three_bp_a_side():
    daily, cal = make()
    _, _, b = run(daily, cal)
    _, _, c = run(daily, cal, side=DV.SIDE)
    assert abs((b["event_mean"] - c["event_mean"]) - 2 * DV.SIDE) < 1e-9


def test_no_edge_gives_nothing():
    daily, cal = make(plant=0.0)
    _, _, b = run(daily, cal)
    assert abs(b["excess"][b["n"] >= DV.MIN_BASKET].mean()) < 0.0005


def test_price_floor_is_applied_on_the_signal_day():
    daily, cal = make(cheap=0)
    pn, ev, b = run(daily, cal)
    assert b["events"] == len(ev) - (ev["sym"] == pn["col"]["S00"]).sum()


def test_yield_lines():
    daily, cal = make()
    _, _, low = run(daily, cal, ylo=DV.Y_ALL, yhi=DV.Y_HIGH)          # 0.30 / 30 = 1%: HIGH, not LOW
    assert low["events"] == 0
    cal2 = cal.assign(amount=3.0)                                     # 10%: a special, dropped
    _, _, sp = run(daily, cal2)
    assert sp["events"] == 0


def test_future_prices_do_not_change_the_past():
    daily, cal = make()
    _, _, a = run(daily, cal)
    cut = daily["date"].sort_values().unique()[200]
    d2 = daily.copy()
    m = d2["date"] > cut
    d2.loc[m, ["open", "close", "close_split"]] *= 1.37
    _, _, b = run(d2, cal)
    k = a["excess"].index <= cut
    assert np.allclose(a["excess"][k], b["excess"][k])


def test_small_basket_days_are_flat():
    daily, cal = make()
    few = cal[cal["symbol"].isin(["S00", "S06", "S12"])]
    _, _, b = run(daily, few)
    assert (b["excess"] == 0).all() and b["events"] > 0


def test_universe_and_event_rules():
    assert DV.is_common("AMERISAFE, Inc. Common Stock")
    assert not DV.is_common("Nuveen Municipal Value Fund, Inc. Common Stock")
    assert not DV.is_common("iShares Core S&P 500 ETF")
    assert not DV.is_common("Alibaba Group Holding Limited American Depositary Shares")
    daily, cal = make()
    pn = DV.panel(daily, min_symbols=10)
    dup = pd.concat([cal, cal.iloc[:1]])
    ev = DV.events(dup, pn)
    assert len(ev) == len(cal) and abs(ev["amount"].max() - 0.60) < 1e-12
    close = cal.assign(pay_date=cal["ex_date"] + pd.Timedelta(days=1))
    assert len(DV.events(close, pn)) == 0


def test_ex_day_row_adds_the_dividend():
    daily, cal = make(plant=0.0, noise=0.0)
    pn = DV.panel(daily, min_symbols=10)
    ev = DV.events(cal, pn)
    ctl = DV.controls(pn, ev)
    ex = ev["ex_i"].to_numpy()
    b = DV.basket(pn, ev, ctl, ex, ex, need_announce=True, add_div=True)
    assert abs(b["event_mean"] - 0.01) < 1e-6


def test_adjusted_amounts_use_the_adjusted_close():
    daily, cal = make()
    daily["close"] = daily["close"] * 4.0                       # a later 4-for-1 split: raw prices were 4x
    daily["open"] = daily["open"] * 4.0
    pn = DV.panel(daily, min_symbols=10)
    ev = DV.events(cal.assign(adj=True), pn)                    # 0.30 over the adjusted 30: still 1%, HIGH
    ctl = DV.controls(pn, ev)
    d0 = ev["d0_i"].to_numpy()
    assert DV.basket(pn, ev, ctl, d0, d0)["events"] == len(ev)
    ev2 = DV.events(cal, pn)                                    # as-paid 0.30 over the raw 120: 0.25%, not HIGH
    assert DV.basket(pn, ev2, DV.controls(pn, ev2), ev2["d0_i"].to_numpy(), ev2["d0_i"].to_numpy())["events"] == 0
