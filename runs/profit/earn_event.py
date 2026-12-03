"""Profit lane E1: the earnings-event builder (PREREG_E1.md). Events, ranks, positions and legs.

Everything here works on integer day positions of SPY's trading calendar. Prices come from `earn_prices.panel()`
(signal input only); the only numbers that leave this module as returns are daily leg returns of CHOOSE days, and
`portfolio_e1.py` passes them through `earn_prices.returns_guard`.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

import earn_prices as EP

SMALL_LO, SMALL_HI = 0.5e6, 10e6
MIN_LEG = 10
LN3 = float(np.log(3.0))
COST_EDGES = (2e6, 10e6, 50e6)                 # ADV below 2M 50 bp, 2-10M 25 bp, 10-50M 10 bp, above 5 bp (per side)
COST_BP = (50.0, 25.0, 10.0, 5.0)
HEDGE_SIDE_BP, HEDGE_BORROW_YR = 2.0, 0.005


def side_cost(adv) -> np.ndarray:
    return np.asarray(COST_BP)[np.searchsorted(COST_EDGES, np.asarray(adv, float), side="right")] / 1e4


@dataclass
class Market:
    days: pd.DatetimeIndex          # SPY's trading days
    syms: np.ndarray
    adj: np.ndarray                 # adjusted close, forward-filled after the first bar (days x symbols, float64)
    has: np.ndarray                 # a real bar exists that day
    ret: np.ndarray                 # close-to-close return (0 on a day without a bar)
    ret_open: np.ndarray            # open-to-close return of the same day
    dvol: np.ndarray                # close x volume (nan without a bar)
    equity: np.ndarray              # Yahoo type EQUITY, per symbol
    choose: np.ndarray              # per day
    block_end: np.ndarray           # per day: position of the last day of its CHOOSE block (-1 if sealed)

    def col(self, s: str) -> int:
        return int(np.searchsorted(self.syms, s))


def market(panel: pd.DataFrame | None = None) -> Market:
    p = EP.panel() if panel is None else panel
    days = pd.DatetimeIndex(sorted(p.loc[p["symbol"] == "SPY", "date"].unique()))
    p = p[p["date"].isin(days)]
    syms = np.array(sorted(p["symbol"].unique()))
    si = np.searchsorted(syms, p["symbol"].to_numpy())
    di = np.searchsorted(days.values, p["date"].to_numpy())
    shape = (len(days), len(syms))

    def wide(c):
        m = np.full(shape, np.nan)
        m[di, si] = p[c].to_numpy(float)
        return m

    adj_raw, close, opn, vol = wide("adjclose"), wide("close"), wide("open"), wide("volume")
    has = np.isfinite(adj_raw) & np.isfinite(close) & (close > 0)
    adj_raw[~has] = np.nan
    adj = pd.DataFrame(adj_raw).ffill().to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = adj[1:] / adj[:-1] - 1.0
        ret = np.vstack([np.full((1, shape[1]), np.nan), ret])
        ret[~np.isfinite(ret)] = 0.0
        open_adj = opn * adj_raw / close
        ret_open = adj_raw / open_adj - 1.0
        ret_open[~np.isfinite(ret_open)] = 0.0
        dvol = close * vol
    dvol[~has] = np.nan
    typ = p.drop_duplicates("symbol").set_index("symbol")["type"].reindex(syms)
    choose = EP.in_choose(days)
    block_end = np.full(len(days), -1)
    last = -1
    for i in range(len(days) - 1, -1, -1):
        if choose[i]:
            if last < 0:
                last = i
            block_end[i] = last
        else:
            last = -1
    return Market(days, syms, adj, has, ret, ret_open, dvol, (typ == "EQUITY").to_numpy(), choose, block_end)


def events(cal: pd.DataFrame, m: Market) -> pd.DataFrame:
    """Eligible events with ADV, EAR, SURP and their fifths. `scored` = D0+2 inside a CHOOSE period."""
    c = cal[cal["symbol"].isin(m.syms)].sort_values(["symbol", "date"]).copy()
    gap = c.groupby("symbol")["date"].diff().dt.days
    c = c[gap.isna() | (gap > 30)]
    c["s"] = np.searchsorted(m.syms, c["symbol"].to_numpy())
    c["d0"] = np.searchsorted(m.days.values, c["date"].to_numpy())
    # the same symbol's next announcement (any calendar row that survived the 30-day rule), as a day position
    c["next_d0"] = c.groupby("symbol")["d0"].shift(-1)
    n = len(m.days)
    c = c[(c["d0"] >= 62) & (c["d0"] + 2 < n) & m.equity[c["s"].to_numpy()]]
    s, d0 = c["s"].to_numpy(), c["d0"].to_numpy()
    ok = m.has[d0 - 1, s] & m.has[d0, s] & m.has[d0 + 1, s] & m.has[d0 + 2, s]
    bars = np.zeros(len(c), int)
    adv = np.full(len(c), np.nan)
    for k in range(len(c)):
        w = m.dvol[d0[k] - 61:d0[k] - 1, s[k]]
        good = np.isfinite(w)
        bars[k] = good.sum()
        if bars[k] >= 55:
            adv[k] = np.median(w[good])
    iwm = m.col("IWM")
    ear = m.adj[d0 + 1, s] / m.adj[d0 - 1, s] - 1.0 - (m.adj[d0 + 1, iwm] / m.adj[d0 - 1, iwm] - 1.0)
    c["adv"], c["ear"] = adv, ear
    c = c[ok & (bars >= 55) & np.isfinite(adv) & (adv >= SMALL_LO) & np.isfinite(ear)].copy()
    c["group"] = np.where(c["adv"] < SMALL_HI, "SMALL", "BIG")
    c["surp"] = c["surprise"].where(c["noOfEsts"] >= 1)
    c["q"] = m.days[c["d0"].to_numpy()].to_period("Q")
    c["ear5"] = fifths(c, "ear")
    c["surp5"] = fifths(c, "surp")
    c["comp"] = c["ear5"] + c["surp5"]
    c["scored"] = m.choose[c["d0"].to_numpy() + 2]
    return c.reset_index(drop=True)


def fifths(c: pd.DataFrame, col: str, min_prev: int = 50) -> pd.Series:
    """1..5 with breakpoints from the previous calendar quarter of the same size group; nan if that quarter is thin."""
    out = pd.Series(np.nan, index=c.index)
    for (g, q), idx in c.groupby(["group", "q"]).groups.items():
        prev = c.loc[(c["group"] == g) & (c["q"] == q - 1), col].dropna().to_numpy()
        if len(prev) < min_prev:
            continue
        bps = np.quantile(prev, [0.2, 0.4, 0.6, 0.8])
        x = c.loc[idx, col]
        r = pd.Series(np.searchsorted(bps, x.to_numpy(), side="left") + 1.0, index=idx)
        out.loc[idx] = r.where(x.notna())
    return out


@dataclass
class Leg:
    ret: np.ndarray        # daily leg return before costs (nan when out)
    cost: np.ndarray       # daily cost as a fraction of the leg's value (entries and exits of that day)
    count: np.ndarray      # open positions
    n_pos: int
    n_filtered: int
    big_day: float         # the largest single position-day return (description)
    ev_ret: np.ndarray     # per position: its total return over the days held
    ev_iwm: np.ndarray     # per position: IWM over the same days (entry-day open to exit close; premium: closes)
    ev_d0: np.ndarray


def leg(ev: pd.DataFrame, m: Market, first: int, last: int, open_entry: bool = True, use_filter: bool = True) -> Leg:
    """Buy-and-hold $1 a position. first/last are offsets from D0: (2, 60) drift, (2, 6) short, (-1, 1) premium.

    open_entry: bought at the open of D0+first (its first return is open-to-close). Otherwise bought at the close of
    the day before (the premium rows). The position ends at the earliest of: D0+last, two days before the symbol's
    next announcement, the symbol's last bar, the last day of the CHOOSE block of its entry day.
    """
    n = len(m.days)
    num, den, cnt, cost = np.zeros(n), np.zeros(n), np.zeros(n, int), np.zeros(n)
    iwm = m.col("IWM")
    last_bar = np.array([np.max(np.nonzero(m.has[:, j])[0]) if m.has[:, j].any() else -1 for j in range(len(m.syms))])
    n_pos = n_f = 0
    big = 0.0
    ev_ret, ev_iwm, ev_d0 = [], [], []
    for s, d0, nxt, adv in zip(ev["s"].to_numpy(), ev["d0"].to_numpy(), ev["next_d0"].to_numpy(), ev["adv"].to_numpy()):
        e = d0 + first
        if e >= n or not m.choose[e]:
            continue
        x = min(d0 + last, m.block_end[e], last_bar[s])
        if open_entry and np.isfinite(nxt):
            x = min(x, int(nxt) - 2)
        if x < e:
            continue
        r = m.ret[e:x + 1, s].copy()
        if open_entry:
            r[0] = m.ret_open[e, s]
        if use_filter:
            chk = np.concatenate([m.ret[d0 - 1:d0 + 2, s], r]) if open_entry else r
            if np.any(np.abs(np.log1p(np.maximum(chk, -0.999999))) > LN3):
                n_f += 1
                continue
        v = np.cumprod(1.0 + r)
        prev = np.concatenate([[1.0], v[:-1]])
        num[e:x + 1] += prev * r
        den[e:x + 1] += prev
        cnt[e:x + 1] += 1
        c = side_cost(adv)
        cost[e] += c
        cost[x] += c * v[-1]
        n_pos += 1
        big = max(big, float(np.max(np.abs(r))))
        ev_ret.append(v[-1] - 1.0)
        b = m.ret[e:x + 1, iwm].copy()
        if open_entry:
            b[0] = m.ret_open[e, iwm]
        ev_iwm.append(float(np.prod(1.0 + b) - 1.0))
        ev_d0.append(d0)
    inn = cnt >= MIN_LEG
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = np.where(inn, num / den, np.nan)
        cst = np.where(inn, cost / den, 0.0)
    return Leg(ret, cst, cnt, n_pos, n_f, big, np.array(ev_ret), np.array(ev_iwm), np.array(ev_d0))


def spread(long: Leg, short: Leg, m: Market) -> pd.Series:
    """TOP minus BOTTOM on days both legs are in, 0 otherwise; CHOOSE days only."""
    both = np.isfinite(long.ret) & np.isfinite(short.ret)
    x = np.where(both, long.ret - short.ret, 0.0)
    return pd.Series(x[m.choose], index=m.days[m.choose])


def hedged(long: Leg, m: Market, hedge: str, mult: float = 1.0, costs: bool = True) -> pd.Series:
    """The leg minus the hedge ETF, after the leg's costs and the hedge's (mult = 2 for twice the costs)."""
    inn = np.isfinite(long.ret)
    h = m.ret[:, m.col(hedge)]
    x = np.where(inn, long.ret - h, 0.0)
    if costs:
        switch = np.abs(np.diff(np.concatenate([[0], inn.astype(int)])))
        hc = inn * HEDGE_BORROW_YR / 252.0 + switch * HEDGE_SIDE_BP / 1e4
        x = x - mult * (long.cost + hc)
    return pd.Series(x[m.choose], index=m.days[m.choose])
