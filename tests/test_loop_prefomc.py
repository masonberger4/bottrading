"""The pre-FOMC table (runs/loop/prefomc.py, D86)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import prefomc as PF  # noqa: E402


def _bars(early_close=()):
    """Weekday sessions 09:00-16:10. Price rises 10 points from 14:00 to the next 12:25 before even days, falls before odd."""
    days = pd.bdate_range("2018-11-05", "2019-03-15")
    parts, px = [], 3000.0
    for i, d in enumerate(days):
        last = 13 * 60 if d in early_close else 16 * 60 + 10
        mins = np.arange(9 * 60, last + 1)
        step = (1.0 if i % 2 else -1.0) * 10.0 / 420
        c = px + step * (mins - 9 * 60 + 1)
        o = np.r_[px, c[:-1]]
        idx = pd.DatetimeIndex([d + pd.Timedelta(minutes=int(m)) for m in mins]).tz_localize("America/New_York")
        parts.append(pd.DataFrame({"open": o, "high": np.maximum(o, c) + 3.0, "low": np.minimum(o, c) - 3.0, "close": c}, index=idx))
        px = c[-1] + 2.0
    return pd.concat(parts)


def test_the_trade_runs_from_the_1400_open_to_the_next_1225_close_and_controls_are_the_other_dates():
    df = _bars()
    fomc = [pd.Timestamp("2019-01-30"), pd.Timestamp("2019-03-06")]
    out = PF.build("late", {s: df for s in PF.SYMS}, fomc=fomc, eves=[])["ES"]
    pre = out[out["type"] == "pre"]
    real, ctl = pre[pre["ctrl"] == 0], pre[pre["ctrl"] == 1]
    assert sorted(real["date"]) == fomc and len(ctl) > 20 and set(real["date"]).isdisjoint(set(ctl["date"]))
    assert out["date"].min() >= pd.Timestamp("2019-01-01") and (out["dir"] == 1).all()
    r = real.iloc[0]
    assert r["ts"] == pd.Timestamp("2019-01-29 14:00", tz="America/New_York") and r["entry"] == df["open"].loc[r["ts"]]
    risk = r["risk_a_pct"] / 100 * r["entry"]
    assert r["r_c"] == pytest.approx((df["close"].loc[pd.Timestamp("2019-01-30 12:25", tz="America/New_York")] - r["entry"]) / risk)
    assert r["cost_a"] == pytest.approx(10.0 / 50.0 / risk)
    rng = (df["high"] - df["low"]).groupby(df.index.normalize()).max()            # not the session range: only checks the 20-session mean is in use
    assert risk > 0 and rng.max() < risk * 10
    plc = out[(out["type"] == "pre_m5") & (out["ctrl"] == 0)]
    assert sorted(plc["date"]) == [pd.Timestamp("2019-01-23"), pd.Timestamp("2019-02-27")]


def test_a_session_before_with_no_bar_from_1400_gives_no_trade_and_early_rows_carry_the_bp_cost():
    df = _bars(early_close=[pd.Timestamp("2019-01-29")])
    out = PF.build("late", {s: df for s in PF.SYMS}, fomc=[pd.Timestamp("2019-01-30")], eves=[])["ES"]
    assert pd.Timestamp("2019-01-30") not in set(out["date"])
    df2 = _bars()
    df2.index = df2.index - pd.DateOffset(years=8)
    d = df2.index.tz_localize(None).normalize().unique()[40]
    ev = PF.build("early", {"ES": df2, "NQ": df2}, fomc=[d])["ES"]
    r = ev[(ev["type"] == "pre") & (ev["ctrl"] == 0)].iloc[0]
    assert r["date"] == d and r["cost_a"] == pytest.approx(PF.FUT_BP["ES"] / 1e4 * r["entry"] / (r["risk_a_pct"] / 100 * r["entry"]))
