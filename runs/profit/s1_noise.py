"""Profit lane S1: intraday momentum outside the noise area (Zarattini, Aziz, Barbon 2024) on ES / NQ / YM.
The rule is PREREG_P1.md, section S1, word for word. Bars only through `fut_hist` (CHOOSE years).

`day_matrix` and `simulate` are pure (tested on synthetic bars); `sleeve` loads and returns daily net returns.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "loop"))
import fut_hist as FH  # noqa: E402

N_MIN = 390                                   # 09:30 .. 15:59
CHECKS = tuple(range(29, 360, 30))            # bars 09:59, 10:29, ..., 15:29: closes at 10:00 .. 15:30
LOOK = 14
MIN_BARS = 380
TARGET, MAX_LEV = 0.02, 4.0


def day_matrix(df: pd.DataFrame) -> dict:
    """`df`: 1-minute bars with open/high/low/close (back-adjusted), adj, volume, New York index.
    Returns per-session arrays of TRADED prices on the 390-minute grid, with the previous close and the tradable flag."""
    t = df.index
    mod = np.asarray(t.hour * 60 + t.minute) - 570
    reg = (mod >= 0) & (mod < N_MIN)
    d = df[reg]
    mod = mod[reg]
    dates = np.asarray(d.index.tz_localize(None).normalize().values, dtype="datetime64[D]")
    days, inv = np.unique(dates, return_inverse=True)
    nd = len(days)
    out = {k: np.full((nd, N_MIN), np.nan) for k in ("open", "high", "low", "close")}
    vol = np.zeros((nd, N_MIN))
    adj = d["adj"].to_numpy(float)
    for k in out:
        out[k][inv, mod] = d[k].to_numpy(float) - adj
    vol[inv, mod] = d["volume"].to_numpy(float)
    n_bars = np.isfinite(out["close"]).sum(axis=1)
    has_open = np.isfinite(out["open"][:, 0])
    day_adj = np.full(nd, np.nan)
    day_adj[inv] = adj                                             # constant inside a regular session
    # carry the last close forward over missing minutes
    c = pd.DataFrame(out["close"]).ffill(axis=1).to_numpy()
    for k in ("open", "high", "low"):
        out[k] = np.where(np.isfinite(out[k]), out[k], c)
    out["close"] = c
    last = np.array([c[i, np.isfinite(c[i])][-1] if np.isfinite(c[i]).any() else np.nan for i in range(nd)])
    last_adj = last + day_adj                                      # back-adjusted last close
    prev = np.r_[np.nan, last_adj[:-1]] - day_adj                  # previous close in today's traded terms
    ok = (n_bars >= MIN_BARS) & has_open & np.isfinite(prev)
    return dict(days=days, vol=vol, prev=prev, ok=ok, last_adj=last_adj, adj=day_adj, **out)


def simulate(m: dict, cost_bp: np.ndarray, sized: bool = True, cost_mult: float = 1.0) -> pd.DataFrame:
    """Daily net and gross returns of one market (as a fraction of equity), one row per scored day."""
    days, ok = m["days"], m["ok"]
    o, h, l, c, v = m["open"], m["high"], m["low"], m["close"], m["vol"]
    op = o[:, 0]
    move = np.abs(c / op[:, None] - 1.0)
    # daily close-to-close returns for the sizing: back-adjusted difference over the traded close
    la = m["last_adj"]
    dret = np.r_[np.nan, np.diff(la)] / np.r_[np.nan, (la - m["adj"])[:-1]]
    rows = []
    idx_ok = np.flatnonzero(ok)
    for j, i in enumerate(idx_ok):
        if j < LOOK:
            continue
        hist = idx_ok[j - LOOK:j]
        sig = move[hist].mean(axis=0)
        r14 = dret[i - LOOK:i]                                       # the 14 sessions before today
        if not np.isfinite(r14).all():
            continue
        lev = min(MAX_LEV, TARGET / r14.std(ddof=1)) if sized else 1.0
        ub = max(op[i], m["prev"][i]) * (1 + sig)
        lb = min(op[i], m["prev"][i]) * (1 - sig)
        tp = (h[i] + l[i] + c[i]) / 3.0
        cv = np.cumsum(v[i])
        vwap = np.where(cv > 0, np.cumsum(tp * v[i]) / np.where(cv > 0, cv, 1), c[i])
        pos, entry, gross, fills = 0, np.nan, 0.0, 0
        for k in CHECKS:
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
                px = o[i, k + 1]
                if pos != 0:
                    gross += pos * (px / entry - 1.0)
                    fills += 1
                if want != 0:
                    entry = px
                    fills += 1
                pos = want
        if pos != 0:
            gross += pos * (c[i, N_MIN - 1] / entry - 1.0)
            fills += 1
        cost = fills * 0.5 * cost_bp[i] / 1e4 * cost_mult
        rows.append((days[i], lev * (gross - cost), lev * gross, lev * cost, fills, lev))
    out = pd.DataFrame(rows, columns=["date", "net", "gross", "cost", "fills", "lev"]).set_index("date")
    out.index = pd.DatetimeIndex(out.index)
    return out


def market(sym: str, sized: bool = True, cost_mult: float = 1.0) -> pd.DataFrame:
    parts = []
    for per in ("early", "late"):                                    # warm-up inside each CHOOSE period
        m = day_matrix(FH.load_full(sym, per))
        parts.append(simulate(m, FH.cost_bp(sym, m["open"][:, 0]), sized, cost_mult))
    return FH.guard(pd.concat(parts))


def sleeve(sized: bool = True, cost_mult: float = 1.0) -> pd.DataFrame:
    """Columns net, gross, cost (mean over the markets tradable that day), fills (sum), n (markets)."""
    per = {s: market(s, sized, cost_mult) for s in FH.SYMS}
    net = pd.concat({s: x["net"] for s, x in per.items()}, axis=1)
    out = pd.DataFrame({"net": net.mean(axis=1),
                        "gross": pd.concat({s: x["gross"] for s, x in per.items()}, axis=1).mean(axis=1),
                        "cost": pd.concat({s: x["cost"] for s, x in per.items()}, axis=1).mean(axis=1),
                        "fills": pd.concat({s: x["fills"] for s, x in per.items()}, axis=1).sum(axis=1),
                        "n": net.notna().sum(axis=1)})
    for s in FH.SYMS:
        out[f"net_{s}"] = net[s]
    return out
