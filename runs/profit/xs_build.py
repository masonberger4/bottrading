"""Profit lane X1: the builder for the single-stock cross-section screen (PREREG_X1.md). Market matrices, the
signals, and the book engine.

Everything works on integer day positions of SPY's trading calendar. Prices come from `xs_data.panel()` (signal input
only); the only numbers that leave this module as returns are daily leg returns of days inside a scored block, and
`portfolio_x1.py` passes them through `earn_prices.returns_guard`.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

import earn_prices as EP

LN3 = float(np.log(3.0))
BIG_ADV, MID_ADV = 50e6, 10e6
MIN_BOOK = 20
MIN_SECTOR = 10
BORROW_YR = 0.005
COST_EDGES = (2e6, 10e6, 50e6)                 # ADV below 2M 50 bp, 2-10M 25 bp, 10-50M 10 bp, above 5 bp (per side)
COST_BP = (50.0, 25.0, 10.0, 5.0)
START = pd.Timestamp("2010-01-01")
ADV_FROM = pd.Timestamp("2009-06-01")          # ADV is only needed from shortly before the first scored block


def side_cost(adv) -> np.ndarray:
    a = np.nan_to_num(np.asarray(adv, float), nan=0.0)
    return np.asarray(COST_BP)[np.searchsorted(COST_EDGES, a, side="right")] / 1e4


@dataclass
class Mkt:
    days: pd.DatetimeIndex
    syms: np.ndarray
    has: np.ndarray        # a real bar that day (days x symbols)
    r: np.ndarray          # close-to-close return, 0 without a bar
    r_on: np.ndarray       # previous close to open
    r_oc: np.ndarray       # open to close
    logc: np.ndarray       # cumulative sum of log(1 + r) down the days
    cb: np.ndarray         # cumulative count of bad-tick days (any of r, r_on, r_oc beyond ln 3)
    hc: np.ndarray         # cumulative count of bars
    adv: np.ndarray        # median close x volume over 63 days ending that day (nan when not defined)
    equity: np.ndarray     # per symbol
    sector: np.ndarray     # per symbol: integer code, -1 when unknown
    ann: np.ndarray        # within one trading day of the symbol's own earnings date
    blocks: list           # [(first day position, last day position)] of the scored blocks

    def col(self, s: str) -> int:
        return int(np.searchsorted(self.syms, s))

    def group(self, d: int, lo: float, hi: float = np.inf) -> np.ndarray:
        a = self.adv[d]
        with np.errstate(invalid="ignore"):
            return self.equity & self.has[d] & (a >= lo) & (a < hi)


def market(panel: pd.DataFrame, sectors: pd.Series, cal: pd.DataFrame | None = None) -> Mkt:
    p = panel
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

    adj, close, opn = wide("adjclose"), wide("close"), wide("open")
    has = np.isfinite(adj) & np.isfinite(close) & (close > 0) & (adj > 0)
    adj[~has] = np.nan
    dvol = close * wide("volume")
    dvol[~has] = np.nan
    adjf = pd.DataFrame(adj).ffill().to_numpy()
    prev = np.vstack([np.full((1, shape[1]), np.nan), adjf[:-1]])
    with np.errstate(invalid="ignore", divide="ignore"):
        open_adj = opn * adj / close
        bad_open = ~(np.isfinite(open_adj) & (open_adj > 0))
        open_adj = np.where(bad_open, prev, open_adj)            # PREREG fault 2: a bad open becomes the previous close
        r = np.where(has, adj / prev - 1.0, 0.0)
        r_on = np.where(has, open_adj / prev - 1.0, 0.0)
        r_oc = np.where(has, adj / open_adj - 1.0, 0.0)
    for x in (r, r_on, r_oc):
        x[~np.isfinite(x)] = 0.0
    del adj, close, opn, adjf, prev, open_adj

    def lg(x):
        return np.abs(np.log1p(np.maximum(x, -0.999999)))

    bad = (lg(r) > LN3) | (lg(r_on) > LN3) | (lg(r_oc) > LN3)
    cb = np.cumsum(bad, axis=0, dtype=np.int32)
    hc = np.cumsum(has, axis=0, dtype=np.int32)
    logc = np.cumsum(np.log1p(np.maximum(r, -0.999999)), axis=0)
    a0 = max(0, int(np.searchsorted(days.values, np.datetime64(ADV_FROM))) - 63)
    adv = np.full(shape, np.nan, dtype=np.float32)
    adv[a0:] = pd.DataFrame(dvol[a0:]).rolling(63, min_periods=42).median().to_numpy()
    adv[~has] = np.nan
    del dvol
    typ = p.drop_duplicates("symbol").set_index("symbol")["type"].reindex(syms)
    sec = sectors.reindex(syms).fillna("")
    names = sorted(set(sec) - {""})
    code = sec.map({n: k for k, n in enumerate(names)}).fillna(-1).astype(int).to_numpy()
    ann = np.zeros(shape, dtype=bool)
    if cal is not None and len(cal):
        c = cal[cal["symbol"].isin(syms)]
        s = np.searchsorted(syms, c["symbol"].to_numpy())
        d0 = np.searchsorted(days.values, c["date"].to_numpy())
        for k in (-1, 0, 1):
            d = d0 + k
            ok = (d >= 0) & (d < shape[0])
            ann[d[ok], s[ok]] = True
    ch = EP.in_choose(days) & (days >= START)
    blocks, i = [], 0
    while i < len(days):
        if ch[i]:
            j = i
            while j + 1 < len(days) and ch[j + 1]:
                j += 1
            blocks.append((i, j))
            i = j + 1
        else:
            i += 1
    return Mkt(days, syms, has, r, r_on, r_oc, logc, cb, hc, adv, (typ == "EQUITY").to_numpy(), code, ann, blocks)


# ---------------------------------------------------------------- signals

def reversal_signal(m: Mkt, K: int, plain: bool = False) -> np.ndarray:
    """x[d, s] at the close of d (nan when not defined). plain: the stock's own K-day return. Otherwise the K-day sum
    of (r minus the equal-weighted mean r of the LIQ names of its sector that day), earnings-window days left out."""
    n, S = m.has.shape
    x = np.full((n, S), np.nan)
    full = np.zeros((n, S), dtype=bool)
    full[K:] = (m.hc[K:] - m.hc[:-K] == K) & m.has[:-K]
    if plain:
        x[K:] = np.expm1(m.logc[K:] - m.logc[:-K])
        x[~full] = np.nan
        return x
    resid = np.zeros((n, S))
    valid = np.zeros((n, S), dtype=bool)
    nsec = int(m.sector.max()) + 1
    first = int(np.argmax(np.isfinite(m.adv).any(axis=1)))
    for d in range(first, n):
        liq = m.group(d, MID_ADV) & (m.sector >= 0)
        if not liq.any():
            continue
        cnt = np.bincount(m.sector[liq], minlength=nsec)
        tot = np.bincount(m.sector[liq], weights=m.r[d, liq], minlength=nsec)
        good = cnt >= MIN_SECTOR
        mean = np.where(good, tot / np.maximum(cnt, 1), 0.0)
        ok = m.has[d] & (m.sector >= 0)
        ok[ok] = good[m.sector[ok]]
        valid[d] = ok
        resid[d, ok] = m.r[d, ok] - mean[m.sector[ok]]
    resid[m.ann] = 0.0
    c = np.cumsum(resid, axis=0)
    v = np.cumsum(valid, axis=0, dtype=np.int32)
    x[K:] = c[K:] - c[:-K]
    allv = np.zeros((n, S), dtype=bool)
    allv[K:] = v[K:] - v[:-K] == K
    x[~(full & allv)] = np.nan
    return x


def month_ends(m: Mkt) -> np.ndarray:
    """Day positions of the last trading day of every month."""
    ym = m.days.year * 12 + m.days.month
    return np.nonzero(np.r_[ym[1:] != ym[:-1], True])[0]


def fifths(cand: np.ndarray, sig: np.ndarray):
    """(bottom fifth, top fifth) of the candidates by signal; empty when the fifth is empty."""
    k = len(cand) // 5
    if k < 1:
        e = np.array([], dtype=int)
        return e, e
    o = np.argsort(sig, kind="stable")
    return cand[o[:k]], cand[o[-k:]]


# ---------------------------------------------------------------- the book engine

@dataclass
class Leg:
    ret: np.ndarray        # daily return (nan before the book is live)
    cost: np.ndarray       # daily cost, fraction of the book
    turn: np.ndarray       # dollars traded per dollar of book that day
    names: np.ndarray      # names held at each formation (nan when none)


def run_book(m: Mkt, forms, end: int, trade: str, select):
    """One book. forms: signal days (close of f). trade 'open': traded at the open of f+1; 'close': at the close of
    f. Held to the next trade or to the close of `end`. select(f, held_long, held_short, t0, hold_end) -> (long,
    short) index arrays. Returns (long Leg, short Leg) over all days (nan / 0 outside)."""
    n = len(m.days)
    S = len(m.syms)
    legs = [Leg(np.full(n, np.nan), np.zeros(n), np.zeros(n), np.full(len(forms), np.nan)) for _ in range(2)]
    prev = [(np.array([], dtype=int), np.array([])) for _ in range(2)]
    empty = np.array([], dtype=int)
    for j, f in enumerate(forms):
        t0 = f + 1
        if t0 > end:
            break
        nxt = forms[j + 1] if j + 1 < len(forms) and forms[j + 1] + 1 <= end else None
        last_cc = end if nxt is None else nxt                       # last day the new holdings earn a full day
        hold_end = end if nxt is None else (nxt + 1 if trade == "open" else nxt)
        sel = select(f, prev[0][0], prev[1][0], t0, hold_end)
        c_f = side_cost(m.adv[f])
        for k in (0, 1):
            L = legs[k]
            idx_old, w_old = prev[k]
            on = 0.0
            if trade == "open" and len(idx_old):
                g = 1.0 + m.r_on[t0, idx_old]
                on = float(w_old @ g) - 1.0
                w_old = w_old * g / (w_old @ g)
            idx = sel[k] if len(sel[k]) >= MIN_BOOK else empty
            a, b = np.zeros(S), np.zeros(S)
            if len(idx):
                a[idx] = 1.0 / len(idx)
            if len(idx_old):
                b[idx_old] = w_old
            tr = np.abs(a - b)
            L.cost[t0] += float(tr @ c_f)
            L.turn[t0] += float(tr.sum())
            if len(idx):
                L.names[j] = len(idx)
                R = m.r[t0:last_cc + 1, idx].copy()
                if trade == "open":
                    R[0] = m.r_oc[t0, idx]
                v = np.cumprod(1.0 + R, axis=0) / len(idx)
                tot = v.sum(axis=1)
                day = tot / np.r_[1.0, tot[:-1]] - 1.0
                day[0] = (1.0 + on) * (1.0 + day[0]) - 1.0
                L.ret[t0:last_cc + 1] = day
                prev[k] = (idx, v[-1] / tot[-1])
                if nxt is None:                                     # the block ends: everything is sold at the close
                    L.cost[end] += float(prev[k][1] @ c_f[idx])
                    L.turn[end] += 1.0
            else:
                L.ret[t0:last_cc + 1] = 0.0
                L.ret[t0] = on
                prev[k] = (empty, np.array([]))
    return legs[0], legs[1]


@dataclass
class Row:
    gross: pd.Series       # long minus short, scored days
    cost: pd.Series        # daily costs of both legs plus the borrow
    turn: pd.Series        # dollars traded per dollar of one leg, both legs added
    long: pd.Series
    short: pd.Series
    names: float           # average names per leg and formation
    dropped: int           # name-formations left out by the bad-tick guard

    def net(self, mult: float = 1.0) -> pd.Series:
        return self.gross - mult * self.cost


def combine(m: Mkt, books: list) -> Row:
    """Average the live books of each leg (books: [(long Leg, short Leg)]); scored days only."""
    idx = np.concatenate([np.arange(a, b + 1) for a, b in m.blocks])

    def avg(k, f):
        x = np.vstack([getattr(b[k], f) for b in books])[:, idx]
        if f == "ret":
            live = np.isfinite(x)
            return np.where(live.any(axis=0), np.nansum(x, axis=0) / np.maximum(live.sum(axis=0), 1), 0.0)
        live = np.isfinite(np.vstack([b[k].ret for b in books])[:, idx])
        return np.where(live.any(axis=0), (x * live).sum(axis=0) / np.maximum(live.sum(axis=0), 1), 0.0)

    di = m.days[idx]
    lr, sr = avg(0, "ret"), avg(1, "ret")
    both_live = np.isfinite(np.vstack([b[0].ret for b in books])[:, idx]).any(axis=0)
    cost = avg(0, "cost") + avg(1, "cost") + both_live * BORROW_YR / 252.0
    turn = avg(0, "turn") + avg(1, "turn")
    nm = np.concatenate([b[k].names for b in books for k in (0, 1)])
    return Row(pd.Series(lr - sr, index=di), pd.Series(cost, index=di), pd.Series(turn, index=di),
               pd.Series(lr, index=di), pd.Series(sr, index=di),
               float(np.nanmean(nm)) if np.isfinite(nm).any() else 0.0, 0)


# ---------------------------------------------------------------- the strategies

def reversal(m: Mkt, x: np.ndarray, K: int, lo: float, hi: float, hold_rule: bool = False, guard: bool = True,
             whole_group: bool = False) -> Row:
    """Long the bottom fifth of x, short the top fifth, traded at the next open, H = K books in turn."""
    dropped = [0]

    def select(f, held_l, held_s, t0, hold_end):
        ok = m.group(f, lo, hi) & np.isfinite(x[f])
        if guard:
            bad = (m.cb[f] - m.cb[f - K] > 0) | (m.cb[hold_end] - m.cb[f] > 0)
            dropped[0] += int((ok & bad).sum())
            ok &= ~bad
        cand = np.nonzero(ok)[0]
        if whole_group:
            return cand, cand
        lose, win = fifths(cand, x[f, cand])
        if hold_rule and len(cand):
            med = np.median(x[f, cand])
            keep_l = held_l[ok[held_l] & (x[f, held_l] < med)] if len(held_l) else held_l
            keep_s = held_s[ok[held_s] & (x[f, held_s] > med)] if len(held_s) else held_s
            lose, win = np.union1d(keep_l, lose), np.union1d(keep_s, win)
        return lose, win

    books = []
    for b0, b1 in m.blocks:
        for h in range(K):
            forms = np.arange(b0 - 1 + h, b1, K)
            if len(forms):
                books.append((b0, b1, run_book(m, forms, b1, "open", select)))
    out = combine_blocks(m, books)
    out.dropped = dropped[0]
    return out


def combine_blocks(m: Mkt, books: list) -> Row:
    """Books of different blocks never overlap in time, so averaging the live ones is the same as per block."""
    return combine(m, [b[2] for b in books])


def season_month(m: Mkt, lo: float = MID_ADV, guard: bool = True, whole_group: bool = False) -> Row:
    """Top fifth minus bottom fifth by the mean same-calendar-month return of up to the 20 latest years (5 at least)."""
    me = month_ends(m)
    pos = {int(d): i for i, d in enumerate(me)}
    lc = m.logc[me]
    mret = np.full(lc.shape, np.nan)
    mret[1:] = np.expm1(lc[1:] - lc[:-1])
    mret[1:][~(m.has[me[1:]] & m.has[me[:-1]])] = np.nan
    mbad = np.zeros(lc.shape, dtype=bool)
    mbad[1:] = m.cb[me[1:]] - m.cb[me[:-1]] > 0
    dropped = [0]

    def select(f, held_l, held_s, t0, hold_end):
        i = pos[int(f)]                                   # the month that ends at f; the target month is i + 1
        lags = [i + 1 - 12 * k for k in range(1, 21) if i + 1 - 12 * k >= 1]
        if not lags:
            e = np.array([], dtype=int)
            return e, e
        v = mret[lags]
        cnt = np.isfinite(v).sum(axis=0)
        with np.errstate(invalid="ignore"):
            sig = np.where(cnt >= 5, np.nansum(v, axis=0) / np.maximum(cnt, 1), np.nan)
        ok = m.group(f, lo) & np.isfinite(sig)
        if guard:
            bad = (mbad[lags] & np.isfinite(v)).any(axis=0) | (m.cb[hold_end] - m.cb[f] > 0)
            dropped[0] += int((ok & bad).sum())
            ok &= ~bad
        cand = np.nonzero(ok)[0]
        if whole_group:
            return cand, cand
        bot, top = fifths(cand, sig[cand])
        return top, bot

    books = []
    for b0, b1 in m.blocks:
        forms = np.array([d for d in me if b0 - 1 <= d < b1])
        books.append((b0, b1, run_book(m, forms, b1, "close", select)))
    out = combine_blocks(m, books)
    out.dropped = dropped[0]
    return out


def season_weekday(m: Mkt, lo: float = BIG_ADV, guard: bool = True, whole_group: bool = False,
                   window: int = 1000, min_obs: int = 100) -> Row:
    """Top fifth minus bottom fifth by the mean return on the same weekday over the prior `window` such days."""
    wd = m.days.dayofweek.to_numpy()
    sig, sbad = {}, {}
    need = set()
    for b0, b1 in m.blocks:
        need.update(range(b0 - 1, b1))
    for w in range(5):
        pw = np.nonzero(wd == w)[0]
        if not len(pw):
            continue
        cr = np.cumsum(np.where(m.has[pw], m.r[pw], 0.0), axis=0)
        cn = np.cumsum(m.has[pw], axis=0, dtype=np.int32)
        bd = np.zeros((len(pw), len(m.syms)), dtype=bool)
        bd[0] = m.cb[pw[0]] > 0
        bd[1:] = (m.cb[pw[1:]] - m.cb[pw[1:] - 1]) > 0
        cbw = np.cumsum(bd, axis=0, dtype=np.int32)
        for f in need:
            if f + 1 >= len(wd) or wd[f + 1] != w:
                continue
            p = int(np.searchsorted(pw, f, side="right")) - 1      # the latest day of that weekday on or before f
            if p < 0:
                continue
            q = p - window
            s = cr[p] - (cr[q] if q >= 0 else 0.0)
            c = cn[p] - (cn[q] if q >= 0 else 0)
            b = cbw[p] - (cbw[q] if q >= 0 else 0)
            with np.errstate(invalid="ignore", divide="ignore"):
                sig[f] = np.where(c >= min_obs, s / np.maximum(c, 1), np.nan)
            sbad[f] = b > 0
    dropped = [0]

    def select(f, held_l, held_s, t0, hold_end):
        e = np.array([], dtype=int)
        if int(f) not in sig:
            return e, e
        sg = sig[int(f)]
        ok = m.group(f, lo) & np.isfinite(sg)
        if guard:
            bad = sbad[int(f)] | (m.cb[hold_end] - m.cb[f] > 0)
            dropped[0] += int((ok & bad).sum())
            ok &= ~bad
        cand = np.nonzero(ok)[0]
        if whole_group:
            return cand, cand
        bot, top = fifths(cand, sg[cand])
        return top, bot

    books = []
    for b0, b1 in m.blocks:
        books.append((b0, b1, run_book(m, np.arange(b0 - 1, b1), b1, "close", select)))
    out = combine_blocks(m, books)
    out.dropped = dropped[0]
    return out


def overnight(m: Mkt, lo: float = BIG_ADV, guard: bool = True, whole_group: bool = False) -> Row:
    """Top fifth minus bottom fifth by last month's overnight return, held overnight only through the month: bought
    at each close, sold at the next open, equal dollars each night. Two full sides of cost a night on each leg."""
    me = month_ends(m)
    n = len(m.days)
    lr, sr = np.full(n, np.nan), np.full(n, np.nan)
    cost, turn = np.zeros(n), np.zeros(n)
    names, dropped = [], 0
    lon = np.cumsum(np.log1p(np.maximum(m.r_on, -0.999999)), axis=0)
    for b0, b1 in m.blocks:
        for i in range(1, len(me)):
            f = int(me[i])
            if not (b0 - 1 <= f < b1):
                continue
            p = int(me[i - 1])
            stop = min(int(me[i + 1]) if i + 1 < len(me) else b1, b1)
            sig = np.expm1(lon[f] - lon[p])
            ok = m.group(f, lo) & (m.hc[f] - m.hc[p] >= 15)
            if guard:
                bad = (m.cb[f] - m.cb[p] > 0) | (m.cb[stop] - m.cb[f] > 0)
                dropped += int((ok & bad).sum())
                ok &= ~bad
            cand = np.nonzero(ok)[0]
            if whole_group:
                top = bot = cand
            else:
                bot, top = fifths(cand, sig[cand])
            d = np.arange(f + 1, stop + 1)
            if len(top) < MIN_BOOK or len(bot) < MIN_BOOK:
                lr[d], sr[d] = 0.0, 0.0
                continue
            names.append(len(top))
            c_f = side_cost(m.adv[f])
            lr[d] = m.r_on[d][:, top].mean(axis=1)
            sr[d] = m.r_on[d][:, bot].mean(axis=1)
            cost[d] = 2.0 * (c_f[top].mean() + c_f[bot].mean()) + BORROW_YR / 252.0
            turn[d] = 4.0
    idx = np.concatenate([np.arange(a, b + 1) for a, b in m.blocks])
    di = m.days[idx]
    z = lambda a: np.nan_to_num(a[idx], nan=0.0)                    # noqa: E731
    return Row(pd.Series(z(lr) - z(sr), index=di), pd.Series(cost[idx], index=di), pd.Series(turn[idx], index=di),
               pd.Series(z(lr), index=di), pd.Series(z(sr), index=di), float(np.mean(names)) if names else 0.0, dropped)
