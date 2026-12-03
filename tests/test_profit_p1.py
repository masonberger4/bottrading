"""Profit lane P1: the loaders keep the seal, the signals do not look ahead, a planted edge is found, noise is flat."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
sys.path.insert(0, str(ROOT / "runs" / "loop"))
import daily_data as DD  # noqa: E402
import s1_noise as S1  # noqa: E402
import s2_tsmom as S2  # noqa: E402
import portfolio as PF  # noqa: E402


def _bars(n_days=40, seed=0, drift_day=None, drift=0.0):
    """Synthetic 1-minute regular-session bars; `drift_day` gets a steady move of `drift` over the session."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2019-03-04", periods=n_days)
    rows, px = [], 3000.0
    for i, d in enumerate(days):
        t = pd.date_range(d + pd.Timedelta("09:30:00"), periods=390, freq="1min", tz="America/New_York")
        step = rng.normal(0, 0.0003, 390) + (drift / 390 if i == drift_day else 0.0)
        c = px * np.cumprod(1 + step)
        o = np.r_[px, c[:-1]]
        rows.append(pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c,
                                  "adj": 100.0, "volume": 100.0}, index=t))
        px = c[-1]
    df = pd.concat(rows)
    df[["open", "high", "low", "close"]] += 100.0               # stored back-adjusted, traded = stored - adj
    return df


def test_guard_refuses_sealed_dates():
    ok = pd.DataFrame({"x": [1.0]}, index=pd.DatetimeIndex(["2012-05-01"]))
    DD.guard(ok)
    for d in ("2014-01-02", "2016-06-01", "2018-12-31", "2023-01-03"):
        with pytest.raises(DD.Sealed):
            DD.guard(pd.DataFrame({"x": [1.0]}, index=pd.DatetimeIndex([d])))


def test_only_the_loader_names_the_raw_folder():
    for p in (ROOT / "runs" / "profit").glob("*.py"):
        if p.name != "daily_data.py":
            assert "yahoo_daily" not in p.read_text(), p.name


def test_s1_trend_day_is_traded_long_and_costs_are_charged():
    m = S1.day_matrix(_bars(drift_day=30, drift=0.03))
    cost = np.full(len(m["days"]), 1.0)
    out = S1.simulate(m, cost, sized=False)
    day = out.loc[pd.Timestamp(m["days"][30])]
    assert day["gross"] > 0.01 and day["fills"] >= 2
    assert day["net"] == pytest.approx(day["gross"] - day["fills"] * 0.5e-4)
    assert len(out) == 40 - 1 - S1.LOOK                          # the first day has no previous close, then 14 warm-up days


def test_s1_no_lookahead():
    """Changing bars after a day's 12:00 leaves every earlier day, and that day's fills before 12:00, unchanged."""
    a = _bars(seed=1)
    b = a.copy()
    cut = a.index[-1].normalize() + pd.Timedelta("12:00:00")
    late = b.index >= cut
    b.loc[late, ["open", "high", "low", "close"]] *= 1.05
    ra = S1.simulate(S1.day_matrix(a), np.ones(40), sized=True)
    rb = S1.simulate(S1.day_matrix(b), np.ones(40), sized=True)
    pd.testing.assert_frame_equal(ra.iloc[:-1], rb.iloc[:-1])
    assert ra["lev"].iloc[-1] == rb["lev"].iloc[-1]


def test_s1_noise_is_flat_before_costs():
    tot = []
    for seed in range(6):
        out = S1.simulate(S1.day_matrix(_bars(n_days=120, seed=10 + seed)), np.zeros(120), sized=False)
        tot.append(out["gross"])
    x = pd.concat(tot)
    assert abs(x.mean() / x.std() * np.sqrt(len(x))) < 3


def _closes(n=900, seed=0, drift=(0.0008, -0.0008, 0.0)):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2005-01-03", periods=n)
    return pd.DataFrame({f"A{i}": 100 * np.cumprod(1 + rng.normal(d, 0.01, n)) for i, d in enumerate(drift)}, index=idx)


def test_s2_side_lag_and_no_lookahead():
    c = _closes()
    cash = pd.Series(0.0, index=c.index)
    bp = {k: 0.0 for k in c}
    out = S2.tsmom(c, cash, bp, 0.0)
    assert out["gross"].mean() > 0                               # trending series: long the riser, short the faller
    c2 = c.copy()
    c2.iloc[700:] *= np.linspace(1, 3, 200)[:, None]             # change the future
    out2 = S2.tsmom(c2, cash, bp, 0.0)
    first_new_month = c.index[700].to_period("M")
    same = out.index[out.index.to_period("M") < first_new_month]
    pd.testing.assert_series_equal(out.loc[same, "gross"], out2.loc[same, "gross"])
    # a weight decided at a month end earns nothing on the first trading day of the next month
    w = S2._held(pd.DataFrame({"x": np.arange(len(c), dtype=float)}, index=c.index))["x"]
    first = S2._month_first(c.index)
    i = np.flatnonzero(first)[5]
    assert w.iloc[i + 1] == i - 1 and w.iloc[i] != i - 1         # the decision of row i-1 starts earning at row i+1


def test_s3_weight_uses_only_the_finished_month():
    c = _closes(drift=(0.0003,))["A0"]
    cash = pd.Series(0.0, index=c.index)
    a = S2.volman(c, cash, 0.0)
    c2 = c.copy()
    c2.iloc[500:] *= 1.5
    b = S2.volman(c2, cash, 0.0)
    k = c.index[500].to_period("M")
    same = a.index[a.index.to_period("M") < k]
    pd.testing.assert_series_equal(a.loc[same, "w"], b.loc[same, "w"])


def test_scaling_uses_yesterday_and_earlier():
    x = pd.Series(np.random.default_rng(0).normal(0, 1, 300), index=pd.bdate_range("2011-01-03", periods=300))
    y = x.copy()
    y.iloc[200] = 50.0
    a, b = PF.scaled(x), PF.scaled(y)
    assert a.iloc[:200].equals(b.iloc[:200]) and a.iloc[200] * 50.0 == pytest.approx(b.iloc[200] * x.iloc[200])
    assert a.iloc[:60].isna().all()
