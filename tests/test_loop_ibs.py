"""The low-close table (runs/loop/ibs.py, D84)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import ibs as IB  # noqa: E402


def _bars(skip=(), early=()):
    """Weekday sessions 09:00-16:10 plus a 20:00-20:10 evening. Odd days fall all day (close at the low), even days rise.
    Every night adds 5 points from 16:10 to the next 09:00."""
    days = pd.bdate_range("2018-11-26", "2019-02-15")
    parts, px = [], 3000.0
    for i, d in enumerate(days):
        if d in skip:
            continue
        last = 13 * 60 if d in early else 16 * 60 + 10
        mins = np.arange(9 * 60, last + 1)
        step = (-1.0 if i % 2 else 1.0) * 20.0 / 420
        c = px + step * (mins - 9 * 60 + 1)
        o = np.r_[px, c[:-1]]
        idx = pd.DatetimeIndex([d + pd.Timedelta(minutes=int(m)) for m in mins]).tz_localize("America/New_York")
        parts.append(pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=idx))
        px = c[-1] + 5.0
    return pd.concat(parts)


def test_low_close_days_are_taken_long_at_1550_and_held_to_the_next_1549_close():
    df = _bars()
    out = IB.build({s: df for s in IB.SYMS})["ES"]
    lo = out[out["type"] == "ibs_lo"]
    real, ctl = lo[lo["ctrl"] == 0], lo[lo["ctrl"] == 1]
    assert len(real) > 5 and len(ctl) > 5 and set(real["date"]).isdisjoint(set(ctl["date"]))
    assert (real["height_pct"] < 20).all() and (ctl["height_pct"] >= 20).all()
    assert (real["mod"] == 950).all() and (real["dir"] == 1).all() and real["date"].min() >= pd.Timestamp("2019-01-01")
    r = real.iloc[0]
    e = df.index.get_loc(r["ts"])
    nxt = df.index[(df.index.normalize() > r["ts"].normalize()) & (df.index.hour * 60 + df.index.minute == 949)][0]
    risk = r["risk_a_pct"] / 100 * r["entry"]
    assert r["entry"] == df["open"].iloc[e]
    assert r["r_a"] == pytest.approx((df["close"].loc[nxt] - r["entry"]) / risk)
    k9 = df.index[(df.index.normalize() > r["ts"].normalize()) & (df.index.hour * 60 + df.index.minute == 570)][0]
    assert r["r_c"] == pytest.approx((df["open"].loc[k9] - r["entry"]) / risk) and r["r_c"] > 0     # the night adds 5 points
    assert r["r_d"] == pytest.approx(r["r_a"] - r["r_c"]) and r["cost_a"] == pytest.approx(10.0 / 50.0 / risk)


def test_an_early_close_is_not_a_signal_date_and_the_trade_before_it_stays_on():
    early = pd.Timestamp("2019-01-16")
    df = _bars(early=(early,))
    out = IB.build({s: df for s in IB.SYMS})["ES"]
    assert early not in set(out["date"])
    before = out[out["date"] == pd.Timestamp("2019-01-15")]
    assert len(before) == 2 and (before["age_min"] == 2).all()                      # held to 2019-01-17's 15:49 close
    assert (out[out["date"] == pd.Timestamp("2019-01-14")]["age_min"] == 1).all()


def test_no_bar_after_1549_moves_the_signal():
    df = _bars()
    base = IB.build({s: df for s in IB.SYMS})["ES"]
    df2 = df.copy()
    late = (df2.index.hour * 60 + df2.index.minute) >= 950
    df2.loc[late, ["open", "high", "low", "close"]] += 3.0
    alt = IB.build({s: df2 for s in IB.SYMS})["ES"]
    assert (base["height_pct"].to_numpy() == alt["height_pct"].to_numpy()).all() and (base["ctrl"].to_numpy() == alt["ctrl"].to_numpy()).all()
