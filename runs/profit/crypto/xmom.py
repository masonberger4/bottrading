"""Crypto lane: the builders of PREREG_C1.md (cross-sectional momentum, trend, the hold control).

Everything is a function of two panels (date x coin): `close` and `qv` (dollar volume), plus optional `funding`.
A decision made with the close of day t earns the returns dated t+1 .. t+7 (t+2 .. t+8 for the day-late row).
One seventh of the book is re-formed every day (seven overlapping one-week tranches, each bought and held).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

HIST = 42          # bars of unbroken history a coin needs
VOLWIN = 28        # days of the dollar-volume median and of the peg filter
PEG_SD = 0.005     # a coin whose daily return SD over VOLWIN days is below this is a peg
TOP = 30           # universe: the TOP most traded eligible coins
MIN_N = 20         # the rule is live on days with at least this many eligible coins
HOLD = 7           # days a tranche is held


def panels(df: pd.DataFrame, exclude) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Long table (symbol, date, close, quote_volume) -> close and volume panels on a full calendar.
    A symbol whose bars stop for two days or more and start again is a NEW coin after the gap (name#2, ...)."""
    df = df[~df["symbol"].map(exclude)].sort_values(["symbol", "date"]).copy()
    gap = df.groupby("symbol")["date"].diff().dt.days.fillna(1) > 2
    part = gap.groupby(df["symbol"]).cumsum()
    df["coin"] = np.where(part > 0, df["symbol"] + "#" + (part + 1).astype(str), df["symbol"])
    cal = pd.date_range(df["date"].min(), df["date"].max(), freq="D")
    close = df.pivot(index="date", columns="coin", values="close").reindex(cal)
    qv = df.pivot(index="date", columns="coin", values="quote_volume").reindex(cal)
    return close, qv


def universe(close: pd.DataFrame, qv: pd.DataFrame) -> pd.DataFrame:
    """Boolean panel: coin is in the universe at the close of day t (uses bars up to t only)."""
    ret = close.pct_change(fill_method=None)
    enough = close.notna().rolling(HIST).sum() == HIST
    alive = ret.rolling(VOLWIN).std() >= PEG_SD
    elig = enough & alive
    vol = qv.rolling(VOLWIN).median().where(elig)
    rank = vol.rank(axis=1, ascending=False, method="first")
    live = elig.sum(axis=1) >= MIN_N
    return (rank <= TOP) & elig & live.to_numpy()[:, None]


def legs_xs(close: pd.DataFrame, uni: pd.DataFrame, look: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Top fifth and bottom fifth of the universe by the return of the last `look` days (boolean panels)."""
    sig = (close / close.shift(look) - 1).where(uni)
    n = uni.sum(axis=1)
    k = np.rint(n / 5).to_numpy()[:, None]
    hi = sig.rank(axis=1, ascending=False, method="first") <= k
    lo = sig.rank(axis=1, ascending=True, method="first") <= k
    return hi & uni, lo & uni


def leg_pnl(close: pd.DataFrame, members: pd.DataFrame, cost_side: float, delay: int = 0,
            funding: pd.DataFrame | None = None, denom: pd.Series | None = None) -> pd.DataFrame:
    """Daily P&L of a LONG book of $1 that holds `members` equally in seven overlapping tranches.
    Columns: gross (price), fund (funding PAID by a long; 0 without `funding`), cost. A short book earns -gross + fund - cost.
    `denom`: weight of a member is 1/denom[t] instead of 1/(number of members) (the trend rule: 1/N of the universe)."""
    px = close.ffill()                                        # a coin that stops trading keeps its last price
    P = px.to_numpy()
    M = members.to_numpy()
    F = None if funding is None else funding.reindex(index=close.index, columns=close.columns).fillna(0.0).to_numpy()
    T = len(close)
    gross, fund, cost = np.zeros(T), np.zeros(T), np.zeros(T)
    prev: dict[int, tuple[np.ndarray, np.ndarray]] = {}       # slot -> (coin idx, dollars held now)
    for t in range(T):
        e = t + delay                                         # entry at the close of day e
        if e + 1 >= T:
            break
        idx = np.flatnonzero(M[t])
        slot = t % HOLD
        old_idx, old_val = prev.get(slot, (np.array([], int), np.array([])))
        if len(idx) == 0:
            new_val = np.array([])
        else:
            w = 1.0 / (len(idx) if denom is None else float(denom.iloc[t]))
            new_val = np.full(len(idx), w)
        # trades: new target against what the old tranche of this slot is worth at the close of day e
        tr = dict(zip(old_idx.tolist(), (-old_val).tolist()))
        for i, v in zip(idx.tolist(), new_val.tolist()):
            tr[i] = tr.get(i, 0.0) + v
        cost[e + 1] += cost_side * sum(abs(v) for v in tr.values()) / HOLD
        if len(idx) == 0:
            prev[slot] = (idx, new_val)
            continue
        p0 = P[e, idx]
        last = min(e + HOLD, T - 1)
        rel = P[e:last + 1, idx] / p0                          # value of $1 of each coin
        val = rel * new_val
        gross[e + 1:last + 1] += np.diff(val, axis=0).sum(axis=1) / HOLD
        if F is not None:
            fund[e + 1:last + 1] += (val[:-1] * F[e + 1:last + 1, idx]).sum(axis=1) / HOLD
        prev[slot] = (idx, val[-1] if last == e + HOLD else np.zeros(len(idx)))
    return pd.DataFrame({"gross": gross, "fund": fund, "cost": cost}, index=close.index)


def long_short(close, hi, lo, cost_side, delay=0, funding=None) -> pd.DataFrame:
    a = leg_pnl(close, hi, cost_side, delay, funding)
    b = leg_pnl(close, lo, cost_side, delay, funding)
    out = pd.DataFrame({"long": a["gross"] - a["fund"] - a["cost"], "short": -b["gross"] + b["fund"] - b["cost"],
                        "gross": a["gross"] - b["gross"], "fund": b["fund"] - a["fund"], "cost": a["cost"] + b["cost"]})
    out["net"] = out["long"] + out["short"]
    return out


def live_days(uni: pd.DataFrame, delay: int = 0) -> pd.DatetimeIndex:
    """Scored days: from HOLD days after the first live day (all seven tranches filled), plus the entry delay."""
    live = uni.any(axis=1)
    first = int(np.argmax(live.to_numpy()))
    return uni.index[first + HOLD + delay:]
