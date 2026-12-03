"""Profit lane P2, part A: S1L = S1 (PREREG_P1.md) filled through a resting limit order (PREREG_P2.md, section A).

The signal is S1's, line for line (`s1_noise.simulate`); only the fill changes. `limit_fill` is pure (tested).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "loop"))
import fut_hist as FH  # noqa: E402
import s1_noise as S1  # noqa: E402

TICK = {"ES": 0.25, "NQ": 0.25, "YM": 1.0}
REST = 5                                      # the order rests for the next 5 one-minute bars
MAKER_RATIO = 2.5 / FH.SIDE_USD               # a maker fill pays $2.50 a side, a taker fill $5
EPS = 1e-6


def limit_fill(b: int, p: float, o: np.ndarray, h: np.ndarray, l: np.ndarray, k: int, tick: float) -> tuple[float, str]:
    """Order in direction `b` (+1 buy, -1 sell) at limit `p`, decided at the close of bar `k` of one session.
    Returns (fill price, kind): 'mkt' = the next bar opens a tick or more better (S1's own fill), 'maker' = a trade at
    least one tick through `p` within the next REST bars (filled at `p`), 'chase' = neither (open of bar k+REST+1)."""
    if b * (o[k + 1] - p) <= -tick + EPS:
        return float(o[k + 1]), "mkt"
    for j in range(k + 1, k + 1 + REST):
        if (b == 1 and l[j] <= p - tick + EPS) or (b == -1 and h[j] >= p + tick - EPS):
            return float(p), "maker"
    return float(o[k + 1 + REST]), "chase"


def simulate(m: dict, cost_bp: np.ndarray, tick: float, sized: bool = True, cost_mult: float = 1.0,
             all_taker: bool = False) -> pd.DataFrame:
    """As `s1_noise.simulate`, with the fill of section A. Extra columns: taker and maker costs (the maker cost as if
    it were paid at the taker price, `maker_full`, for the break-even), order counts by kind, price given up (bp)."""
    days, ok = m["days"], m["ok"]
    o, h, l, c, v = m["open"], m["high"], m["low"], m["close"], m["vol"]
    op = o[:, 0]
    move = np.abs(c / op[:, None] - 1.0)
    la = m["last_adj"]
    dret = np.r_[np.nan, np.diff(la)] / np.r_[np.nan, (la - m["adj"])[:-1]]
    ratio = 1.0 if all_taker else MAKER_RATIO
    rows = []
    idx_ok = np.flatnonzero(ok)
    for j, i in enumerate(idx_ok):
        if j < S1.LOOK:
            continue
        hist = idx_ok[j - S1.LOOK:j]
        sig = move[hist].mean(axis=0)
        r14 = dret[i - S1.LOOK:i]
        if not np.isfinite(r14).all():
            continue
        lev = min(S1.MAX_LEV, S1.TARGET / r14.std(ddof=1)) if sized else 1.0
        ub = max(op[i], m["prev"][i]) * (1 + sig)
        lb = min(op[i], m["prev"][i]) * (1 - sig)
        tp = (h[i] + l[i] + c[i]) / 3.0
        cv = np.cumsum(v[i])
        vwap = np.where(cv > 0, np.cumsum(tp * v[i]) / np.where(cv > 0, cv, 1), c[i])
        pos, entry, gross = 0, np.nan, 0.0
        tk_sides, mk_sides = 0, 0
        n = {"mkt": 0, "maker": 0, "chase": 0}
        slip = {"mkt": 0.0, "chase": 0.0}
        for k in S1.CHECKS:
            p = c[i, k]
            up, dn = max(ub[k], vwap[k]), min(lb[k], vwap[k])
            want = pos
            if pos == 0:
                want = 1 if p > up else (-1 if p < dn else 0)
            elif pos == 1 and p < up:
                want = -1 if p < dn else 0
            elif pos == -1 and p > dn:
                want = 1 if p > up else 0
            if want != pos:
                b = 1 if want > pos else -1
                px, kind = limit_fill(b, p, o[i], h[i], l[i], k, tick)
                sides = int(pos != 0) + int(want != 0)
                if pos != 0:
                    gross += pos * (px / entry - 1.0)
                if want != 0:
                    entry = px
                n[kind] += 1
                if kind == "maker":
                    mk_sides += sides
                else:
                    tk_sides += sides
                    slip[kind] += b * (px / p - 1.0) * 1e4
                pos = want
        if pos != 0:
            gross += pos * (c[i, S1.N_MIN - 1] / entry - 1.0)
            tk_sides += 1
        side = 0.5 * cost_bp[i] / 1e4 * cost_mult
        taker, maker_full = tk_sides * side, mk_sides * side
        net = gross - taker - ratio * maker_full
        rows.append((days[i], lev * net, lev * gross, lev * taker, lev * maker_full, tk_sides + mk_sides, lev,
                     n["mkt"], n["maker"], n["chase"], slip["mkt"], slip["chase"]))
    out = pd.DataFrame(rows, columns=["date", "net", "gross", "taker", "maker_full", "fills", "lev", "n_mkt", "n_maker",
                                      "n_chase", "slip_mkt_bp", "slip_chase_bp"]).set_index("date")
    out.index = pd.DatetimeIndex(out.index)
    return out


def market(sym: str, sized: bool = True, cost_mult: float = 1.0, all_taker: bool = False) -> pd.DataFrame:
    parts = []
    for per in ("early", "late"):
        m = S1.day_matrix(FH.load_full(sym, per))
        parts.append(simulate(m, FH.cost_bp(sym, m["open"][:, 0]), TICK[sym], sized, cost_mult, all_taker))
    return FH.guard(pd.concat(parts))


def sleeve(sized: bool = True, cost_mult: float = 1.0, all_taker: bool = False) -> pd.DataFrame:
    """Means over the markets tradable that day (net, gross, taker, maker_full); sums of the counts."""
    per = {s: market(s, sized, cost_mult, all_taker) for s in FH.SYMS}
    cat = lambda k: pd.concat({s: x[k] for s, x in per.items()}, axis=1)   # noqa: E731
    out = pd.DataFrame({k: cat(k).mean(axis=1) for k in ("net", "gross", "taker", "maker_full")})
    for k in ("fills", "n_mkt", "n_maker", "n_chase", "slip_mkt_bp", "slip_chase_bp"):
        out[k] = cat(k).sum(axis=1)
    out["n"] = cat("net").notna().sum(axis=1)
    return out
