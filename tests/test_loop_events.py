"""Improvement loop event table (runs/loop/events.py): the plain trade and the bounded inversion detector."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import events as E  # noqa: E402
from mentorship import levels as L  # noqa: E402


def test_simulate_target_stop_time_and_entry_bar():
    h = np.array([101.0, 102.0, 105.0, 104.0])
    l = np.array([99.5, 100.0, 101.0, 103.0])
    c = np.array([100.5, 101.5, 104.0, 103.5])
    assert E.simulate(h, l, c, 0, 3, 100.0, 99.0, 1) == (2.0, 1, 1)             # target 102 in bar 1
    assert E.simulate(h, l, c, 0, 3, 100.0, 99.6, 1)[:2] == (-1.0, -1)          # the entry bar trades through the stop
    r, x, n = E.simulate(h, l, c, 0, 3, 100.0, 95.0, 1)                         # neither: flat at the last close
    assert x == 0 and n == 3 and r == (103.5 - 100.0) / 5.0
    hh = np.array([100.5, 104.0])
    ll = np.array([100.0, 98.0])
    assert E.simulate(hh, ll, np.array([100.2, 99.0]), 0, 1, 100.0, 99.0, 1)[:2] == (-1.0, -1)   # stop and target in one bar: the stop
    assert E.simulate(-ll, -hh, -np.array([100.2, 99.0]), 0, 1, -100.0, -99.0, -1)[:2] == (-1.0, -1)   # the short mirror


def test_bounded_inversions_match_the_engine_inside_the_window():
    rng = np.random.default_rng(3)
    c = 100 + np.cumsum(rng.normal(0, 1, 600))
    o = np.r_[c[0], c[:-1]]
    h, l = np.maximum(o, c) + rng.random(600) * 0.3, np.minimum(o, c) - rng.random(600) * 0.3
    full = {(z.kind, z.i, z.src) for z in L.inversion_fvgs(h, l, c)}
    mine = {(z.kind, z.i, z.src) for z in E.ifvgs_bounded(h, l, c, L.fvgs(h, l), life=600)}
    assert mine == full and len(full) > 5
    short = {(z.kind, z.i, z.src) for z in E.ifvgs_bounded(h, l, c, L.fvgs(h, l), life=20)}
    assert short <= full


def _walk(days=12, seed=5, base=1300.0):
    """1-minute bars 00:00-16:59 New York on `days` weekdays, a quarter-point random walk around `base`."""
    import pandas as pd
    rng = np.random.default_rng(seed)
    parts, px = [], base
    for d in pd.bdate_range("2011-03-01", periods=days):
        n = 17 * 60
        c = px + np.cumsum(rng.choice([-0.5, -0.25, 0.0, 0.25, 0.5], n))
        o = np.r_[px, c[:-1]]
        hi = np.maximum(o, c) + rng.choice([0.0, 0.25, 0.5], n)
        lo = np.minimum(o, c) - rng.choice([0.0, 0.25, 0.5], n)
        idx = pd.date_range(d, periods=n, freq="1min", tz="America/New_York")
        parts.append(pd.DataFrame({"open": o, "high": hi, "low": lo, "close": c}, index=idx))
        px = c[-1]
    return pd.concat(parts)


def test_build_takes_percents_of_the_traded_price_when_the_frame_carries_adj(monkeypatch):
    """D89: a frame shifted up by 10,000 points with adj = 10,000 gives the same events as the unshifted frame (levels move
    by 10,000, every percent, R and cost is the same). The same shifted frame WITHOUT adj does not."""
    import pandas as pd
    a = _walk()
    b = a + 10_000.0
    b["adj"] = 10_000.0
    out = {}
    for name, df in (("plain", a), ("adj", b), ("shifted_no_adj", b[["open", "high", "low", "close"]])):
        monkeypatch.setattr(E, "load", lambda s, _df=df: _df)
        out[name] = E.build("ES")
    p, q, w = out["plain"], out["adj"], out["shifted_no_adj"]
    assert len(p) > 200 and len(p) == len(q)
    same = ["zid", "ctrl", "type", "tf", "dir", "date", "mod", "age_min", "pre", "exit_a", "bars_a", "exit_b", "bars_b", "session"]
    pd.testing.assert_frame_equal(p[same], q[same])
    assert (p["ts"] == q["ts"]).all()
    for col in ("r_a", "r_b", "cost_a", "cost_b", "height_pct", "risk_a_pct", "f30", "f60", "f120"):
        np.testing.assert_allclose(p[col].to_numpy(float), q[col].to_numpy(float), rtol=1e-9, atol=1e-9, equal_nan=True, err_msg=col)
    for col in ("top", "bottom", "entry"):
        np.testing.assert_allclose(p[col].to_numpy(float) + 10_000.0, q[col].to_numpy(float), rtol=0, atol=1e-6, err_msg=col)
    # the fixed stop of the traded convention is 0.20% of about 1,300, i.e. cost_b about $10 / ($50 x 2.6 points)
    assert abs(float(q["cost_b"].median()) - 0.2 / (0.002 * 1300.0)) < 0.01
    # teeth: without adj the stop is 0.20% of 11,300, so costs in R are far smaller and the outcomes differ
    assert float(w["cost_b"].median()) < 0.2 * float(q["cost_b"].median())
    assert len(w) != len(p) or not np.allclose(w["r_b"].to_numpy(float), p["r_b"].to_numpy(float), equal_nan=True)
