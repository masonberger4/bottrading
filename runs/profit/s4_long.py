"""Profit lane P6: S4 (month-end Treasuries) on long free histories. The rule is S4's, unchanged (`s4_s6.month_end`:
weight 1 on the last 3 trading days of each month, flat otherwise, 2 bp a side); only the instrument is new: a
constant-maturity 7-year government note built from a daily yield curve. PREREG_P6.md, word for word.

Pure functions (tested on synthetic curves): `svensson`, `zero_returns`, `par_returns`, `as_close`.
`sleeve(market, ...)` feeds them the real curves and keeps CHOOSE dates only.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import curve_data as CD  # noqa: E402
import daily_data as DD  # noqa: E402
import s4_s6 as S46  # noqa: E402

N = 7.0                 # maturity of the note, years
MAX_GAP = 7             # a day whose previous curve is more than 7 calendar days old earns nothing (a hole, not a return)
YEAR = 365.0
MARKETS = ("US", "UK", "DE", "JP")
START = {"US": "1961-06-14", "UK": "1979-01-01", "DE": "1999-01-01", "JP": "1974-09-24"}
CASH_AREA = {"UK": "GB", "DE": "XM", "JP": "JP"}


def svensson(n, p: pd.DataFrame) -> pd.Series:
    """Zero-coupon yield (percent, continuously compounded) at maturity n (a number or a Series of years) from the
    Fed file's parameters. Where BETA3 is zero or missing the curve is Nelson-Siegel (the file before 1980)."""
    n = pd.Series(n, index=p.index) if np.ndim(n) else n
    x1 = n / p["TAU1"]
    f1 = (1 - np.exp(-x1)) / x1
    y = p["BETA0"] + p["BETA1"] * f1 + p["BETA2"] * (f1 - np.exp(-x1))
    b3 = p["BETA3"].fillna(0.0)
    ok = (b3 != 0) & (p["TAU2"] > 0)
    x2 = n / p["TAU2"].where(ok, 1.0)
    return y + (b3 * ((1 - np.exp(-x2)) / x2 - np.exp(-x2))).where(ok, 0.0)


def _dt(idx: pd.DatetimeIndex) -> pd.Series:
    """Calendar days since the previous row."""
    return pd.Series(idx, index=idx).diff().dt.days


def _clean(r: pd.Series, dt: pd.Series) -> pd.Series:
    return r.where(dt <= MAX_GAP)


def zero_returns(y_n: pd.Series, y_aged: pd.Series, comp: str = "cc", n: float = N) -> pd.Series:
    """Daily return of buying an n-year zero-coupon note at yesterday's n-year yield and selling it today, aged by
    the calendar days between, at today's yield for its new maturity (`y_aged`, already at maturity n - days / 365).
    Yields in percent; comp 'cc' (continuous) or 'annual'."""
    dt = _dt(y_n.index)
    m = n - dt / YEAR
    if comp == "cc":
        buy, sell = np.exp(-n * y_n.shift(1) / 100.0), np.exp(-m * y_aged / 100.0)
    else:
        buy, sell = (1 + y_n.shift(1) / 100.0) ** (-n), (1 + y_aged / 100.0) ** (-m)
    return _clean(sell / buy - 1.0, dt)


def aged(y_hi: pd.Series, y_lo: pd.Series, gap: float) -> pd.Series:
    """Today's yield at maturity n - days / 365, on the straight line between the n-year yield (`y_hi`) and the yield
    `gap` years shorter (`y_lo`)."""
    return y_hi - (_dt(y_hi.index) / YEAR / gap) * (y_hi - y_lo)


def par_returns(y_hi: pd.Series, y_lo: pd.Series, n: float = N, gap: float = 1.0) -> pd.Series:
    """Daily return of buying at par a note with half-yearly coupons equal to yesterday's n-year par yield, and
    selling it today (dirty price) at today's yield for its aged maturity. Yields in percent, half-yearly compounding."""
    dt = _dt(y_hi.index)
    m = (n - dt / YEAR).to_numpy()
    y = (aged(y_hi, y_lo, gap) / 100.0).to_numpy()
    c = (y_hi.shift(1) / 100.0).to_numpy()
    price = (1 + y / 2) ** (-2 * m)
    for k in range(int(2 * n)):                                   # coupons at m, m - 0.5, ..., those still to come
        t = m - k / 2
        price = price + np.where(t > 0, c / 2 * (1 + y / 2) ** (-2 * t), 0.0)
    return _clean(pd.Series(price - 1.0, index=y_hi.index), dt)


def as_close(r: pd.Series) -> pd.Series:
    """A total-return index from daily returns, so that `s4_s6.month_end` can be used unchanged. A missing return
    (the first row, a hole) is a flat day."""
    return (1 + r.fillna(0.0)).cumprod()


def note_returns(market: str) -> pd.Series:
    """Daily total return of the 7-year note, every date (inputs for the rule; not to be printed for sealed years)."""
    if market == "US":
        g = CD.gsw()
        return zero_returns(g["SVENY07"], svensson(N - _dt(g.index) / YEAR, g), "cc")
    if market == "UK":
        u = CD.uk()
        return zero_returns(u["y7"], aged(u["y7"], u["y65"], 0.5), "cc")
    if market == "DE":
        d = CD.de()
        return zero_returns(d["y7"], aged(d["y7"], d["y6"], 1.0), "annual")
    j = CD.jp()
    return par_returns(j["y7"], j["y6"])


def cash(market: str, idx: pd.DatetimeIndex) -> pd.Series:
    """The cost of money for the day ending on each date, as a simple rate. US: the one-month bill a trading day
    (Ken French's RF). Abroad: yesterday's central bank policy rate x calendar days / 365."""
    if market == "US":
        return CD.us_rf().reindex(idx, method="ffill").fillna(0.0)
    p = DD.policy_rates()[CASH_AREA[market]]
    prev = p.reindex(idx.shift(-1, freq="D"), method="ffill").to_numpy()
    return pd.Series(np.nan_to_num(prev) / 100.0 * _dt(idx).fillna(0.0).to_numpy() / YEAR, index=idx)


def sleeve(market: str, start: str | None = None, end: str | None = None, cost_mult: float = 1.0,
           other_days: bool = False) -> pd.DataFrame:
    """S4 on the market's 7-year note, CHOOSE dates of [start, end] only. The month's last 3 trading days are found
    on the curve's own calendar (every date of the file), before the window is cut."""
    r = note_returns(market)
    r = r[r.index >= pd.Timestamp(START[market])]
    c = cash(market, r.index).where(r.notna(), 0.0)                # a hole earns nothing and costs nothing
    out = S46.month_end(as_close(r), c, S46.IEF_SIDE_BP, cost_mult, other_days)
    out = out[DD.in_choose(out.index)]
    if start:
        out = out[out.index >= pd.Timestamp(start)]
    if end:
        out = out[out.index <= pd.Timestamp(end)]
    return DD.guard(out)
