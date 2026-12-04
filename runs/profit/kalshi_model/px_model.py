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
DF = 6                     # index proxies; set on the underlying's own score (see PREREG_KM2.md)
DF_COIN = 2.5              # bitcoin: its standardized moves have heavier shoulders than t(3)
SCALE_DAYS, SCALE_MIN = 250, 60          # walk-forward scale: trailing days of standardized moves, minimum to trade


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
                      + pd.to_timedelta((o + (g["slot"] + 1) * BIN).to_numpy(), unit="m")).tz_convert("UTC")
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


def heat(g: pd.DataFrame, windows: tuple, geo: bool = False) -> pd.Series:
    """R at each bin end: mean (geometric if geo) over the windows (in bins) of realized / expected variance.
    Uses bins up to and including that bin only."""
    parts = []
    for w in windows:
        rv = g["cum_r2"] - g["cum_r2"].shift(w)
        ev = g["cum_e"] - g["cum_e"].shift(w)
        parts.append((rv / ev).where(ev > 0))
    p = pd.concat(parts, axis=1)
    if geo:
        return np.exp(np.log(p.clip(lower=1e-3)).mean(axis=1, skipna=False)).clip(0.05, 20.0)
    return p.mean(axis=1, skipna=False).clip(0.1, 10.0)


def _t_scale(df: float = DF) -> float:
    """|t(df)| has this median; the walk-forward scale is matched to it."""
    return float(stats.t(df).ppf(0.75))


class Model:
    """Variance model of one underlying, built once from its 1-minute closes.

    session = ('09:30', '16:00') for an index proxy (SPY, QQQ), None for a coin.
    windows = trailing windows (in 5-minute bins) of the heat ratio R.
    horizons = bins ahead used to measure the walk-forward scale (for a session: None = to that day's close).
    ratio = per-day multiplier from the proxy to the settlement index, known before the day (None = 1).
    basis_var = per-day variance of the proxy-to-index error in logs, from earlier days only (None = 0)."""

    def __init__(self, px: pd.DataFrame, session=None, windows=(78, 390), horizons=None, skip_days=(),
                 ratio: pd.Series | None = None, basis_var: pd.Series | None = None, df: float = DF,
                 geo: bool = False):
        self.session, self.df = session, df
        g = bins_of(px, session)
        g = g[~g["day"].isin(skip_days)].reset_index(drop=True)
        g = add_expected(g)
        g["R"] = heat(g, windows, geo)
        self.g = g
        self.t_end = g["t_end"].to_numpy(dtype="datetime64[ns]") if g["t_end"].dt.tz is None else \
            g["t_end"].dt.tz_convert("UTC").dt.tz_localize(None).to_numpy(dtype="datetime64[ns]")
        self.px_t = (px["ts"].dt.tz_convert("UTC").dt.tz_localize(None) + pd.Timedelta(minutes=1)).to_numpy(
            dtype="datetime64[ns]")                                   # when each 1-minute bar is complete
        self.px_c = px["close"].to_numpy(dtype=float)
        self.ratio, self.basis_var = ratio, basis_var
        self._scale(horizons)

    def _scale(self, horizons) -> None:
        """s = trailing median of |move / sqrt(V)| over the last SCALE_DAYS days, days before D only."""
        g = self.g
        if self.session:
            last = g.groupby("day").agg(close_T=("close", "last"), cum_T=("cum_e", "last"), n=("slot", "size"))
            x = g.join(last, on="day")
            x = x[(x["n"] == x["n"].max()) & x["e"].notna() & x["R"].notna() & x["slot"].isin([2, 11, 23, 35, 47, 59, 71])]
            z = np.log(x["close_T"] / x["close"]) / np.sqrt(x["R"] * (x["cum_T"] - x["cum_e"]))
            day_done = x["day"]                                       # known once that day has closed
        else:
            parts = []
            for h in horizons:
                v = g["R"] * (g["cum_e"].shift(-h) - g["cum_e"])
                zz = np.log(g["close"].shift(-h) / g["close"]) / np.sqrt(v)
                ok = (g["slot"] % 12 == 0) & g["e"].notna() & g["R"].notna()
                done = (g["t_end"].shift(-h) - pd.Timedelta(minutes=BIN)).dt.tz_localize(None).dt.normalize()
                parts.append(pd.DataFrame({"z": zz[ok], "day": done[ok]}))
            x = pd.concat(parts).dropna()
            z, day_done = x["z"], x["day"]
        zs = pd.DataFrame({"a": z.abs().to_numpy(), "day": pd.to_datetime(day_done.to_numpy())}).dropna()
        zs = zs[np.isfinite(zs["a"])]
        by = zs.groupby("day")["a"].apply(list)
        days = pd.DatetimeIndex(sorted(set(self.g["day"])))
        out, pool = {}, []
        j = 0
        idx = list(by.index)
        for d in days:                                                # scale for day d uses days strictly before d
            while j < len(idx) and idx[j] < d:
                pool.append(by.iloc[j])
                j += 1
            recent = pool[-SCALE_DAYS:]
            vals = [v for lst in recent for v in lst]
            out[d] = float(np.median(vals)) if len(recent) >= SCALE_MIN else np.nan
        self.scale = pd.Series(out)

    def at(self, ts, expiry) -> pd.DataFrame:
        """For trades at times ts on contracts expiring at `expiry` (UTC, naive or aware): the underlying's price in
        index terms and the t-scale of the log move to expiry. Rows the model cannot price come back NaN."""
        ts = pd.to_datetime(pd.Series(ts), utc=True).dt.tz_localize(None).to_numpy(dtype="datetime64[ns]")
        ex = pd.to_datetime(pd.Series(expiry), utc=True).dt.tz_localize(None).to_numpy(dtype="datetime64[ns]")
        g = self.g
        n = len(g)
        i = np.searchsorted(self.px_t, ts, side="right") - 1         # last complete 1-minute bar
        price = np.where(i >= 0, self.px_c[np.clip(i, 0, None)], np.nan)
        stale = np.where(i >= 0, (ts - self.px_t[np.clip(i, 0, None)]) / np.timedelta64(1, "m"), np.inf)
        b = np.searchsorted(self.t_end, ts, side="right") - 1         # last complete 5-minute bin
        bc = np.clip(b, 0, n - 1)
        cum = g["cum_e"].to_numpy()
        e = g["e"].to_numpy()
        nxt = np.clip(bc + 1, 0, n - 1)
        frac = np.clip((ts - self.t_end[bc]) / np.timedelta64(BIN, "m"), 0, 1)
        cum_t = cum[bc] + frac * np.where(nxt > bc, np.nan_to_num(e[nxt]), 0.0)
        k = np.searchsorted(self.t_end, ex, side="left")              # the bin that ends at the expiry
        kc = np.clip(k, 0, n - 1)
        exact = (k < n) & (self.t_end[kc] == ex)
        var = g["R"].to_numpy()[bc] * (cum[kc] - cum_t)
        day = g["day"].to_numpy()[bc]
        same = (g["day"].to_numpy()[kc] == day) if self.session else np.ones(len(ts), dtype=bool)
        s = self.scale.reindex(pd.DatetimeIndex(day)).to_numpy()
        ok = (b >= 0) & exact & same & (stale <= 3) & (var > 0) & np.isfinite(s) & (ex > ts) & (nxt > bc) & \
            ((self.t_end[nxt] - self.t_end[bc]) == np.timedelta64(BIN, "m")) if self.session else \
            (b >= 0) & exact & (stale <= 3) & (var > 0) & np.isfinite(s) & (ex > ts)
        ratio = self.ratio.reindex(pd.DatetimeIndex(day)).to_numpy() if self.ratio is not None else 1.0
        bv = self.basis_var.reindex(pd.DatetimeIndex(day)).to_numpy() if self.basis_var is not None else 0.0
        scale2 = var * (s / _t_scale(self.df)) ** 2 + bv * max(self.df - 2, 0) / self.df
        out = pd.DataFrame({"s_t": price * ratio, "scale": np.sqrt(scale2)})
        out[~ok] = np.nan
        return out


def prob_range(s_t, scale, lo, hi, df: float = DF):
    """P(lo <= S_T <= hi) for a log move that is Student-t(df) times `scale`. lo may be 0 and hi inf."""
    dist = stats.t(df)
    with np.errstate(divide="ignore", invalid="ignore"):
        up = dist.cdf(np.log(np.asarray(hi, dtype=float) / s_t) / scale)
        dn = dist.cdf(np.log(np.maximum(np.asarray(lo, dtype=float), 1e-12) / s_t) / scale)
    return up - dn


def index_model(etf: str, idx: str) -> Model:
    """SPY -> S&P 500 or QQQ -> Nasdaq-100. The multiplier for day D is yesterday's index close over yesterday's
    last regular ETF minute, less today's ETF dividend; the error of that multiplier at the close is measured on
    earlier days (trailing 250) and added to the variance."""
    from . import px_data as pd_
    m = pd_.load_minutes(etf)
    loc = m["ts"].dt.tz_convert("America/New_York")
    day = loc.dt.normalize().dt.tz_localize(None)
    mins = loc.dt.hour * 60 + loc.dt.minute
    reg = (mins >= 570) & (mins < 960) & ~day.isin(pd_.EARLY_CLOSE)
    last = m[reg].groupby(day[reg])["close"].last()
    i, e = pd_.load_yahoo(idx).set_index("day"), pd_.load_yahoo(etf).set_index("day")
    d = pd.DataFrame({"idx": i["close"], "etf": last, "div": e["div"]}).dropna()
    ratio = d["idx"].shift(1) / (d["etf"].shift(1) - d["div"])
    err = np.log(ratio * d["etf"] / d["idx"])
    bvar = (err ** 2).shift(1).rolling(250, min_periods=60).mean()
    return Model(m[reg.to_numpy()].reset_index(drop=True), ("09:30", "16:00"), (78, 390), None, pd_.EARLY_CLOSE,
                 ratio, bvar)


def coin_model(product: str = "BTC-USD") -> Model:
    from . import px_data as pd_
    return Model(pd_.load_coinbase(product)[["ts", "close"]], None, (12, 72, 288, 2016), (12, 48, 144),
                 df=DF_COIN, geo=True)
