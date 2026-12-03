"""The fix-reversal table on the HistData FX pairs (runs/loop/fx_fixrev.py, FX lane DF1)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import fx_fixrev as R  # noqa: E402


def _bars(step):
    """Flat price that moves by `step` (a function of the New York minute of day) each bar."""
    idx = pd.date_range("2018-12-02 17:00", "2019-03-29 16:59", freq="1min", tz="America/New_York")
    sess = (idx + pd.Timedelta(hours=7)).tz_localize(None).normalize()
    idx = idx[sess.dayofweek < 5]
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    c = 1.1 + np.cumsum(step(mod))
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=idx)


def test_windows_follow_local_fix_times_through_daylight_saving():
    w = R.windows(pd.Timestamp("2019-01-15"))                          # winter: Tokyo 14 hours ahead
    assert w["pre_t"] == (pd.Timestamp("2019-01-14 18:00", tz=R.NY), pd.Timestamp("2019-01-14 19:55", tz=R.NY))
    assert w["post_t"][1] == pd.Timestamp("2019-01-15 02:00", tz=R.NY) and w["pre_e"][1] == pd.Timestamp("2019-01-15 08:15", tz=R.NY)
    assert w["post_l"] == (pd.Timestamp("2019-01-15 11:00", tz=R.NY), pd.Timestamp("2019-01-15 16:30", tz=R.NY))
    s = R.windows(pd.Timestamp("2019-07-15"))                          # summer: 13 hours
    assert s["pre_t"][1] == pd.Timestamp("2019-07-14 20:55", tz=R.NY) and s["e_l"] == (pd.Timestamp("2019-07-15 08:15", tz=R.NY), pd.Timestamp("2019-07-15 11:00", tz=R.NY))
    m = R.windows(pd.Timestamp("2019-03-20"))                          # the weeks New York has changed and Europe has not
    assert m["pre_e"] == (pd.Timestamp("2019-03-20 03:00", tz=R.NY), pd.Timestamp("2019-03-20 09:15", tz=R.NY))
    assert m["post_l"][0] == pd.Timestamp("2019-03-20 12:00", tz=R.NY)


def test_sides_entries_and_the_coin_flip_control():
    # the pair falls a little every minute from 02:00 to 08:14 New York and is flat otherwise
    df = _bars(lambda mod: np.where((mod >= 120) & (mod < 495), -2e-7, 0.0))
    ev = R.build("EURUSD", df)
    real = ev[ev["ctrl"] == 0]
    assert set(real["type"]) == set(R.LEGS)
    for typ, usd in R.LEGS.items():
        assert (real.loc[real["type"] == typ, "usd"] == usd).all() and (real.loc[real["type"] == typ, "dir"] == -usd).all()
    jan = real[real["date"] < "2019-03-01"]                            # before the daylight-saving change
    assert (jan.loc[jan["type"] == "pre_t", "mod"] == 1080).all() and (jan.loc[jan["type"] == "pre_e", "mod"] == 120).all()
    assert (jan.loc[jan["type"] == "pre_e", "r"] > 0).all()            # long the dollar while EURUSD falls
    assert np.allclose(jan.loc[jan["type"].isin(["pre_t", "e_l", "post_l"]), "r"], 0, atol=1e-6)
    ctl = ev[ev["ctrl"] == 1].merge(real[["zid", "entry", "ts", "stop_pct", "r", "usd"]], on="zid", suffixes=("", "_real"))
    assert (ctl["ts"] == ctl["ts_real"]).all() and np.allclose(ctl["stop_pct"], ctl["stop_pct_real"])
    same = ctl["usd"] == ctl["usd_real"]
    assert np.allclose(ctl.loc[same, "r"], ctl.loc[same, "r_real"]) and (ctl.loc[~same, "r"] >= -1.0 - 1e-9).all() and 0.3 < (ctl["usd"] == 1).mean() < 0.7
    assert (R.build("USDJPY", df).query("ctrl == 0 and type == 'pre_e'")["dir"] == 1).all()


def test_stop_and_no_look_ahead():
    df = _bars(lambda mod: np.where(mod == 300, -0.02, np.where(mod == 301, 0.02, 0.0)))   # a 2-cent spike down at 05:00
    ev = R.build("USDCAD", df)
    pe = ev[(ev["ctrl"] == 0) & (ev["type"] == "pre_e")]
    assert (pe["r"] <= -1.0).all() and (pe["exit"] == -1).all()        # long the dollar = long USDCAD: stopped
    cut = df[df.index < pd.Timestamp("2019-02-01 17:00", tz=R.NY)]
    a = ev[ev["date"] <= "2019-02-01"].reset_index(drop=True)
    b = R.build("USDCAD", cut)
    b = b[b["date"] <= "2019-02-01"].reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b)
