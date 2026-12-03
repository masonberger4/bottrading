"""Profit lane, ETF flow reversal (PREREG_F1.md): timing, share-split cleaning, eligibility, the sort, the book and
its costs, and the seal, on made-up funds."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
import cef_data as CD  # noqa: E402
import cef_discount as CF  # noqa: E402
import daily_data as DD  # noqa: E402
import flow_rules as FR  # noqa: E402
import portfolio_f1 as P1  # noqa: E402

FUNDS = [f"F{k:02d}" for k in range(10)]


def _cal(start="2009-01-02", n=400):
    return pd.bdate_range(start, periods=n)


def _inputs(cal, growth_per_day=None, px=50.0, dvol=100e6, shares0=10e6):
    g = np.linspace(-0.002, 0.002, len(FUNDS)) if growth_per_day is None else np.asarray(growth_per_day)
    steps = np.arange(len(cal))[:, None]
    shares = pd.DataFrame(shares0 * np.exp(steps * g[None, :]), index=cal, columns=FUNDS)
    nav = pd.DataFrame(px, index=cal, columns=FUNDS)
    c = FR.clean_shares(shares, nav, CD.bad_print)
    return {"shares": c["shares"], "growth": c["growth"], "nav": nav, "px": nav.copy(),
            "dvol": pd.DataFrame(dvol, index=cal, columns=FUNDS), "geared": pd.Series(False, index=FUNDS)}


def test_month_and_week_signal_days():
    cal = _cal("2012-01-03", 60)
    md = FR.period_days(cal, "M")
    assert md.iloc[0]["T"] == pd.Timestamp("2012-01-31") and md.iloc[0]["s"] == pd.Timestamp("2012-01-30")
    wd = FR.period_days(cal, "W")
    assert wd.iloc[0]["T"] == pd.Timestamp("2012-01-06") and wd.iloc[0]["s"] == pd.Timestamp("2012-01-05")
    assert (wd["s"] < wd["T"]).all() and wd["T"].is_monotonic_increasing


def test_a_share_split_is_not_a_flow_and_a_creation_is():
    cal = _cal(n=10)
    shares = pd.DataFrame({"split": [1e6] * 5 + [2e6] * 5, "create": [1e6] * 5 + [2e6] * 5,
                           "spike": [1e6, 1e6, 1e6, 9e6, 1e6, 1e6, 1e6, 1e6, 1e6, 1e6]}, index=cal)
    nav = pd.DataFrame({"split": [40.0] * 5 + [20.0] * 5, "create": [40.0] * 10, "spike": [40.0] * 10}, index=cal)
    c = FR.clean_shares(shares, nav, CD.bad_print)
    assert c["n_split"] == 1 and c["n_bad"] == 1
    g = c["growth"].iloc[-1] - c["growth"].iloc[0]
    assert g["split"] == pytest.approx(0.0) and g["create"] == pytest.approx(np.log(2)) and g["spike"] == pytest.approx(0.0)


def test_signal_table_reads_nothing_after_the_signal_day():
    cal = _cal()
    inp = _inputs(cal)
    s, s_prev = cal[300], cal[279]
    a = FR.signal_table(inp, s, s_prev)
    for k in ("shares", "growth", "nav", "px", "dvol"):
        inp[k] = inp[k].copy()
        inp[k].loc[inp[k].index > s] = 1e9
    b = FR.signal_table(inp, s, s_prev)
    pd.testing.assert_frame_equal(a, b)
    assert len(a) == len(FUNDS)
    assert a["F"].iloc[0] == pytest.approx(np.exp(-0.002 * 21) - 1)


def test_eligibility_price_volume_assets_and_history():
    cal = _cal()
    s, s_prev = cal[300], cal[279]
    assert FR.signal_table(_inputs(cal), s, s_prev)["tight"].all()
    assert not FR.signal_table(_inputs(cal, px=19.0), s, s_prev)["tight"].any()   # one cent is more than 5 bp
    assert not FR.signal_table(_inputs(cal, dvol=24e6), s, s_prev)["tight"].any()
    assert len(FR.signal_table(_inputs(cal, px=19.0), s, s_prev)) == len(FUNDS)   # still in the paper's sample
    assert len(FR.signal_table(_inputs(cal, shares0=0.5e6), s, s_prev)) == 0      # under $50 million of assets
    assert len(FR.signal_table(_inputs(cal), cal[100], cal[79])) == 0          # under 126 days of share counts


def test_legs_long_the_redeemed_short_the_created():
    cal = _cal()
    t = FR.signal_table(_inputs(cal), cal[300], cal[279])
    out, inn = FR.legs(t, 5)
    assert out == ["F00", "F01"] and inn == ["F08", "F09"]
    assert FR.legs(t.iloc[:2], 3) == ([], [])


def test_hold_costs_borrow_and_an_empty_book():
    cal = _cal("2010-01-04", 130)
    md = FR.period_days(cal, "M")
    md["T_next"] = md["T"].shift(-1)
    months = CF.mark_first(md.dropna().iloc[:3])
    ret = pd.DataFrame(0.0, index=cal, columns=FUNDS)
    ret["F00"] = 0.01
    T0, T1, T2 = months["T"]
    targets = {T0: CF.equal(["F00", "F01"]), T1: pd.Series(dtype=float), T2: CF.equal(["F00", "F01"])}
    geared = pd.Series(False, index=FUNDS)
    geared["F01"] = True
    h = P1.hold(targets, months, ret, geared)
    first = h[h.index > T0].iloc[0]
    assert first["cost"] == pytest.approx(1.0 * FR.SIDE) and first["gross"] == pytest.approx(0.005)
    assert first["borrow"] == pytest.approx(0.5 * FR.BORROW + 0.5 * FR.BORROW_GEARED)
    flat = h[(h.index > T1) & (h.index <= T2)]
    assert (flat["gross"] == 0).all() and flat["cost"].iloc[0] == pytest.approx(1.0 * FR.SIDE)   # sold out
    assert h[h.index > T2]["cost"].iloc[0] == pytest.approx(1.0 * FR.SIDE)                        # bought back


def test_long_short_is_redeemed_minus_created_after_costs():
    idx = _cal(n=3)
    ho = pd.DataFrame({"gross": [0.01, 0.0, 0.0], "cost": [0.0005, 0.0, 0.0]}, index=idx)
    hi = pd.DataFrame({"gross": [0.004, 0.0, 0.0], "cost": [0.0005, 0.0, 0.0], "borrow": [0.0252] * 3}, index=idx)
    assert FR.long_short(ho, hi, hi["borrow"], gross=True).iloc[0] == pytest.approx(0.006)
    assert FR.long_short(ho, hi, hi["borrow"]).iloc[0] == pytest.approx(0.006 - 0.001 - 0.0001)
    assert FR.long_short(ho, hi, hi["borrow"], 2.0).iloc[0] == pytest.approx(0.006 - 0.002 - 0.0002)


def test_sealed_dates_cannot_be_scored_and_only_the_data_module_names_the_raw_folder():
    with pytest.raises(DD.Sealed):
        DD.guard(pd.DataFrame({"x": [0.0]}, index=[pd.Timestamp("2015-06-01")]))
    for f in ("flow_rules.py", "portfolio_f1.py"):
        assert "etf_flows" not in (ROOT / "runs" / "profit" / f).read_text()
