"""Forecast model for the daily high (lane KM). Weather data only: no Kalshi price or result is read here.

For city c and climate day D (local standard date) the point forecast at time t is the National Blend station
text (NBS) from the latest run that was AVAILABLE at t (run time + LAG_H) and was issued before the day began.
A run's forecast of the day's high is the larger of its stated daytime maximum and its 3-hourly temperatures inside
the climate day (so a high at midnight is seen). The distribution around the point is fitted walk-forward on the
city's own past errors against the climate report for the same run hour (see `dist_params`), never on anything
dated on or after D-1. GFS and NAM station guidance are loaded only for the comparison printed by `compare`.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from . import wx_data as wd

SOURCE = "NBS"
LAG_H = {"GFS": 5, "NAM": 4, "NBS": 3}       # hours after the run time before a run is used (cautious round figure)
RUN_KEYS = (7, 13, 19, 1)                     # NBS run hours (UTC) that can price day D: 07, 13, 19Z of D-1; 01Z of D
SD_DAYS, MIN_N = 365, 45                      # trailing window (calendar days) and the minimum errors to trade
XND_POWER = 0.5                               # spread scales with (run's own spread / its trailing mean) ** this
T_DF = 8                                      # degrees of freedom of the error's Student-t (0 = normal)
# These four were chosen on the weather score alone (log score of the reported degree, 2021-10..2025, NY, CHI, MIA):
# no bias correction (it raised the error), 365 days over 90 and 180, t(8) over normal, t(5), t(12), power 0.5
# over 0 and 1. No Kalshi price or result existed in the container when they were chosen. See PREREG_KM1.md.


def guidance(city: str, model: str = SOURCE) -> pd.DataFrame:
    """One row per run and target day: runtime, avail, day, g (that run's forecast high), xnd (NBS spread)."""
    off = wd.CITIES[city][1]
    m = wd.load_mos(city, model)
    for c in ("tmp", "n_x", "xnd"):
        m[c] = pd.to_numeric(m[c], errors="coerce")
        m.loc[m[c].abs() > 150, c] = np.nan             # 999 is the archive's missing code
    # stated daytime maximum: the max/min group at 00Z belongs to the local day that is ending
    nx = m[(m["ftime"].dt.hour == 0) & m["n_x"].notna()].copy()
    nx["day"] = nx["ftime"].dt.normalize() - pd.Timedelta(days=1)
    nx = nx[["runtime", "day", "n_x", "xnd"]]
    # 3-hourly temperatures inside the climate day [D + off, D + 1 day + off] (both ends)
    h = m[m["tmp"].notna()][["runtime", "ftime", "tmp"]].copy()
    loc = h["ftime"] - pd.Timedelta(hours=off)
    a = h.assign(day=loc.dt.normalize())
    b = h[loc.dt.hour == 0].assign(day=loc.dt.normalize() - pd.Timedelta(days=1))   # midnight also ends the day before
    hh = pd.concat([a, b]).groupby(["runtime", "day"])["tmp"].agg(["max", "count"]).reset_index()
    g = nx.merge(hh, on=["runtime", "day"], how="left")
    start = g["day"] + pd.Timedelta(hours=off)
    g = g[(g["runtime"] < start) & (g["day"] <= pd.Timestamp(wd.LAST))].copy()   # issued before the day; 2026 sealed
    g["g"] = np.where(g["count"] >= 8, np.fmax(g["n_x"], g["max"]), g["n_x"])
    g["avail"] = g["runtime"] + pd.Timedelta(hours=LAG_H[model])
    return g[["runtime", "avail", "day", "g", "xnd"]].sort_values(["day", "runtime"]).reset_index(drop=True)


def run_table(city: str, model: str = SOURCE) -> pd.DataFrame:
    """Runs that can price day D: issued within 24 hours before the 01Z run of D. key = run hour (UTC).
    Adds the reported high and the error e = high - g."""
    g = guidance(city, model)
    lead = (g["day"] + pd.Timedelta(hours=1) - g["runtime"]) / pd.Timedelta(hours=1)
    g = g[(lead >= 0) & (lead < 24)].copy()
    g["key"] = g["runtime"].dt.hour
    cli = wd.load_cli()
    cli = cli[cli["city"] == city].set_index("day")["high"]
    g["high"] = g["day"].map(cli)
    g["e"] = g["high"] - g["g"]
    g["city"] = city
    return g


def dist_params(rt: pd.DataFrame, sd_days: int = SD_DAYS, power: float = XND_POWER) -> pd.DataFrame:
    """Walk-forward spread per run hour: root mean square error of target days up to D-2 (the report for D-1 is
    not final while D's market trades on D-1), scaled by this run's own spread against its trailing mean."""
    out = []
    for k, d in rt.groupby("key"):
        d = d.sort_values("day").drop_duplicates("day", keep="last")
        x = d.set_index("day")
        full = x.reindex(pd.date_range(x.index.min(), x.index.max()))
        rms = np.sqrt((full["e"] ** 2).shift(2).rolling(sd_days, min_periods=MIN_N).mean())
        xm = full["xnd"].shift(2).rolling(sd_days, min_periods=MIN_N).mean()
        base = d["day"].map(rms)
        ratio = (d["xnd"] / d["day"].map(xm)).clip(0.25, 4.0) ** power
        out.append(d.assign(sd=base * ratio.fillna(1.0)))
    return pd.concat(out, ignore_index=True)


def prob_between(mu, sd, lo, hi, df: int = T_DF):
    """P(lo <= reported high <= hi) for whole-degree reports; lo may be -inf and hi +inf.
    The error is Student-t(df) scaled to standard deviation sd (normal if df is 0)."""
    sd = np.asarray(sd, dtype=float)
    scale = sd * np.sqrt((df - 2) / df) if df else sd
    dist = stats.t(df) if df else stats.norm()
    up = dist.cdf((np.asarray(hi, dtype=float) + 0.5 - mu) / scale)
    dn = dist.cdf((np.asarray(lo, dtype=float) - 0.5 - mu) / scale)
    return up - dn


def model_table(city: str) -> pd.DataFrame:
    """Everything the pricing needs, per (day, run): avail, mu (= the run's forecast, no bias term), sd."""
    p = dist_params(run_table(city))
    p["mu"] = p["g"]
    return p.dropna(subset=["mu", "sd"])[["city", "day", "key", "runtime", "avail", "mu", "sd", "xnd", "high"]]


def score(p: pd.DataFrame, df: int = T_DF) -> dict:
    """Weather-only score of a model table: mean log score of the reported whole degree and interval coverage."""
    p = p.dropna(subset=["high"])
    scale = p["sd"] * np.sqrt((df - 2) / df) if df else p["sd"]
    dist = stats.t(df) if df else stats.norm()
    hi, lo = dist.cdf((p["high"] + .5 - p["mu"]) / scale), dist.cdf((p["high"] - .5 - p["mu"]) / scale)
    u = 0.5 * (hi + lo)
    return {"n": len(p), "mae": float((p["high"] - p["mu"]).abs().mean()), "sd": float(p["sd"].mean()),
            "logscore": float(np.log(np.clip(hi - lo, 1e-6, 1)).mean()),
            "cov50": float(((u > .25) & (u < .75)).mean()), "cov80": float(((u > .1) & (u < .9)).mean()),
            "cov90": float(((u > .05) & (u < .95)).mean()), "cov98": float(((u > .01) & (u < .99)).mean())}


def compare() -> None:
    """Printed for the note: error of each source, and the model's weather score by city, run hour and year."""
    rows = []
    for c in wd.CITIES:
        for src in ("NBS", "GFS", "NAM"):
            try:
                r = run_table(c, src)
            except ValueError:
                continue
            r = r[r["day"] >= "2021-08-01"]
            rows.append({"city": c, "source": src, "n": len(r), "mae": r["e"].abs().mean(), "bias": r["e"].mean()})
    print(pd.DataFrame(rows).pivot(index="city", columns="source", values="mae").round(2).to_string())
    p = pd.concat([model_table(c) for c in wd.CITIES])
    p = p[p["day"] >= "2021-08-01"]
    print(pd.DataFrame({c: score(g) for c, g in p.groupby("city")}).T.round(3).to_string())
    print(pd.DataFrame({k: score(g) for k, g in p.groupby("key")}).T.round(3).to_string())
    print(pd.DataFrame({y: score(g) for y, g in p.groupby(p["day"].dt.year)}).T.round(3).to_string())
    print("all", {k: round(v, 3) for k, v in score(p).items()})


if __name__ == "__main__":
    compare()
