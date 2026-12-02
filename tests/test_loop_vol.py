"""Volatility regime columns (runs/loop/vol.py): nothing from the entry's own day or later may leak into its flags."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import vol as V  # noqa: E402


def _daily(n=400, seed=3):
    rng = np.random.default_rng(seed)
    close = 4000 + rng.normal(0, 20, n).cumsum()
    width = rng.uniform(10, 60, n)
    return pd.DataFrame({"high": close + width / 2, "low": close - width / 2, "close": close}, index=pd.bdate_range("2018-01-01", periods=n))


def test_flags_use_only_earlier_sessions():
    d = _daily()
    a = V.regime_by_day(d)
    d2 = d.copy()
    d2.iloc[300:, :2] += np.array([500.0, -500.0])          # blow up the range from session 300 on
    b = V.regime_by_day(d2)
    pd.testing.assert_frame_equal(a.iloc[:301], b.iloc[:301])   # session 300's own flags are unchanged
    assert b["atr20_hi"].iloc[301] == 1 and b["atr20_top"].iloc[320] == 1


def test_short_history_is_blank_and_values_are_right():
    d = _daily()
    a = V.regime_by_day(d)
    assert a["atr20_hi"].iloc[:V.ATR_N + V.HIST_N].isna().all() and a["atr20_hi"].iloc[V.ATR_N + V.HIST_N + 1:].notna().all()
    rng = (d["high"] - d["low"]) / d["close"] * 100
    i = 350
    atr = [rng.iloc[j - 20:j].mean() for j in range(i - 252, i + 1)]
    assert np.isclose(a["atr20_pct"].iloc[i], atr[-1])
    assert a["atr20_hi"].iloc[i] == float(atr[-1] > np.median(atr[:-1]))
    assert np.isclose(a["atr20_rank"].iloc[i], np.mean(np.array(atr[:-1]) < atr[-1]))


def test_vix_is_the_close_before_the_trading_day(tmp_path):
    p = tmp_path / "vix.csv"
    p.write_text("DATE,OPEN,HIGH,LOW,CLOSE\n01/03/2020,1,1,1,14\n01/06/2020,1,1,1,25\n01/07/2020,1,1,1,13\n")
    out = V.vix_prev(pd.Series(pd.to_datetime(["2020-01-07", "2020-01-06", "2020-01-03", "2020-01-08"])), p)
    assert out[0] == 25 and out[1] == 14 and np.isnan(out[2]) and out[3] == 13
