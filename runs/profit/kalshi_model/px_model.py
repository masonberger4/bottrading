"""Price model for range contracts on an index or a coin (lane KM, file KM2). Underlying prices only: no Kalshi
price or result is read here.

For a contract that settles on the underlying's price at time T, the model at time t says
    log(S_T / S_t) = sqrt(V(t, T)) x e,   e ~ Student-t(DF) scaled to variance 1, no drift,
with V(t, T) = R_t x (expected variance of the 5-minute bins between t and T). The expected variance of a bin is the
mean squared 5-minute return of the same slot of the day over the trailing PROFILE_DAYS days, ending two days
before (so a horizon that runs into tomorrow still uses nothing from today on). R_t is how hot the market is
running against that profile: the mean of realized / expected variance over three trailing windows.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

BIN = 5                    # minutes
PROFILE_DAYS = 60
DF = 4                     # set on the underlying's own score (see PREREG_KM2.md)


def bins_of(px: pd.DataFrame, session: tuple | None = None) -> pd.DataFrame:
    """5-minute bins from 1-minute closes: end time, log return r, slot of the day, day.
    session = (open, close) as 'HH:MM' New York time for an index; None for a market that never closes.
    For a session, the first bin of a day runs from the open's first minute and overnight moves are left out."""
    s = px.set_index("ts")["close"].astype(float)
    if session:
        loc = s.index.tz_convert("America/New_York")
        day = loc.normalize().tz_localize(None)
        mins = loc.hour * 60 + loc.minute + 1                     # a bar stamped 09:30 ends at 09:31
        o, c = [int(x[:2]) * 60 + int(x[3:]) for x in session]
        ok = (mins > o) & (mins <= c)
        d = pd.DataFrame({"close": s.to_numpy()[ok], "day": day[ok], "end": (mins[ok] - o - 1) // BIN},
                         index=s.index[ok])
        g = d.groupby(["day", "end"])["close"].last().reset_index()
        first = d.groupby("day")["close"].first()
        g["prev"] = g.groupby("day")["close"].shift(1)
        g["prev"] = g["prev"].fillna(g["day"].map(first))
        g["slot"] = g["end"].astype(int)
        g["t_end"] = (pd.DatetimeIndex(g["day"]).tz_localize("America/New_York")
                      + pd.to_timedelta(o + (g["slot"] + 1) * BIN, unit="m")).tz_convert("UTC")
    else:
        c5 = s.resample(f"{BIN}min", label="right", closed="left").last().ffill()   # bars stamped at their start
        g = pd.DataFrame({"t_end": c5.index, "close": c5.to_numpy()})
        g["prev"] = g["close"].shift(1)
        g = g.dropna()
        g["day"] = (g["t_end"] - pd.Timedelta(minutes=BIN)).dt.tz_localize(None).dt.normalize()
        g["slot"] = (((g["t_end"] - pd.Timedelta(minutes=BIN)).dt.hour * 60
                      + (g["t_end"] - pd.Timedelta(minutes=BIN)).dt.minute) // BIN).astype(int)
    g["r2"] = np.log(g["close"] / g["prev"]) ** 2
    return g[["t_end", "day", "slot", "close", "r2"]].reset_index(drop=True)


def add_expected(g: pd.DataFrame) -> pd.DataFrame:
    """e = expected variance of each bin: same slot, trailing PROFILE_DAYS days ending two days before."""
    wide = g.pivot_table(index="day", columns="slot", values="r2", aggfunc="sum")
    prof = wide.rolling(PROFILE_DAYS, min_periods=PROFILE_DAYS // 2).mean().shift(2)
    e = prof.stack().rename("e").reset_index()
    out = g.merge(e, on=["day", "slot"], how="left")
    out["cum_r2"] = out["r2"].cumsum()
    out["cum_e"] = out["e"].fillna(0).cumsum()
    return out


def heat(g: pd.DataFrame, windows: tuple) -> pd.Series:
    """R at each bin end: mean over the windows (in bins) of realized / expected variance. Uses bins up to and
    including that bin only."""
    parts = []
    for w in windows:
        rv = g["cum_r2"] - g["cum_r2"].shift(w)
        ev = g["cum_e"] - g["cum_e"].shift(w)
        parts.append((rv / ev).where(ev > 0))
    return pd.concat(parts, axis=1).mean(axis=1, skipna=False).clip(0.1, 10.0)


def prob_between(s_t, var, lo, hi, df: int = DF):
    """P(lo <= S_T < hi) given S_t and the variance of the log return to T. lo may be 0 and hi inf."""
    sd = np.sqrt(np.asarray(var, dtype=float))
    scale = sd * np.sqrt((df - 2) / df) if df else sd
    dist = stats.t(df) if df else stats.norm()
    with np.errstate(divide="ignore"):
        up = dist.cdf(np.log(np.asarray(hi, dtype=float) / s_t) / scale)
        dn = dist.cdf(np.log(np.maximum(np.asarray(lo, dtype=float), 1e-12) / s_t) / scale)
    return up - dn
