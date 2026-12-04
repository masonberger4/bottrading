"""Profit lane FM1: the five forum strategies of PREREG_FM1.md, word for word.

Pure functions of price frames (tested on synthetic prices). A position decided at the close of day t is held over
day t+1; a change of weight at the close of t is charged on day t+1. `late=1` takes every position one close later.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def rsi(close: pd.Series, n: int) -> pd.Series:
    """Wilder's RSI (smoothing 1/n)."""
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    return 100.0 - 100.0 / (1.0 + up / dn)


def _hold(entry: np.ndarray, exit_: np.ndarray) -> np.ndarray:
    """1 from an entry close until an exit close; exits are checked from the day after entry."""
    pos = np.zeros(len(entry))
    on = False
    for i in range(len(entry)):
        if on:
            if exit_[i]:
                on = False
        elif entry[i]:
            on = True
        pos[i] = 1.0 if on else 0.0
    return pos


def pos_a(b: pd.DataFrame, sma_stop: int | None = None) -> pd.Series:
    """FM-A. b: high, low, close. A1: sma_stop None. A2: sma_stop 300."""
    rng = b["high"] - b["low"]
    band = b["high"].rolling(10).max() - 2.5 * rng.rolling(25).mean()
    ibs = (b["close"] - b["low"]) / rng.where(rng > 0)
    entry = (b["close"] < band) & (ibs < 0.3)
    exit_ = b["close"] > b["high"].shift(1)
    if sma_stop:
        exit_ = exit_ | (b["close"] < b["close"].rolling(sma_stop).mean())
    return pd.Series(_hold(entry.fillna(False).to_numpy(), exit_.fillna(False).to_numpy()), index=b.index)


def pos_d(close: pd.Series) -> pd.Series:
    """FM-D: Connors RSI(2)."""
    entry = (close > close.rolling(200).mean()) & (rsi(close, 2) < 10)
    exit_ = close > close.rolling(5).mean()
    return pd.Series(_hold(entry.fillna(False).to_numpy(), exit_.fillna(False).to_numpy()), index=close.index)


B_SINGLE = ("XLI", "DBB", "IGE", "SHY")
B_PAIRS = (("GLD", "SLV"), ("XLU", "XLI"), ("FXF", "FXA"))


def inout(c: pd.DataFrame) -> pd.DataFrame:
    """FM-B. c: closes of SPY, TLT, IEF and the ten signal funds (rows with every fund present).
    Returns the weights held AFTER the close of each day d, decided from closes up to d-1."""
    c = c.dropna()
    ref = sum(c.shift(k) for k in range(55, 66)) / 11.0
    ret = c / ref - 1.0
    sig = pd.DataFrame({**{t: ret[t] for t in B_SINGLE}, "UUP": -ret["UUP"],
                        **{f"{a}_{b}": -(ret[a] - ret[b]) for a, b in B_PAIRS}})
    s, r = sig.to_numpy(), ret
    ratio = np.column_stack([(r[a] / r[b]).to_numpy() for a, b in B_PAIRS])
    wk = c.index.to_period("W")
    week_end = np.r_[wk[1:] != wk[:-1], False]
    n = len(c)
    held = np.zeros(n)                                             # 1 = SPY, 0 = TLT + IEF
    be_in, outday, wd, dcount, cur = True, 0, 15, 0, 1.0
    for d in range(n):
        j = d - 1                                                  # the last close the port's 10:45 job has
        if j >= 252 - 1:
            win = s[j - 186:j + 1]                                 # 252 closes give 187 returns (the first 65 have none)
            thr = np.nanpercentile(win, 1, axis=0)
            extreme = bool((win[-1] < thr).any())
            rr = ratio[j][np.isfinite(ratio[j])]                   # a zero denominator is ignored, not raised
            wd = int(max(0.5 * wd, 15 * max(1.0, *rr))) if len(rr) else int(max(0.5 * wd, 15))
            wait = min(60, wd)
            if extreme:
                be_in, outday = False, dcount
            if dcount >= outday + wait:
                be_in = True
            dcount += 1
            if not be_in:
                cur = 0.0
            elif week_end[d]:
                cur = 1.0
            held[d] = cur
        else:
            held[d] = np.nan
    w = pd.DataFrame({"SPY": held, "TLT": 0.5 * (1 - held), "IEF": 0.5 * (1 - held)}, index=c.index)
    return w.dropna()


def ftlt(c: pd.DataFrame) -> pd.Series:
    """FM-C. c: closes of SPY, TQQQ, SPXL, UVXY, TECL, UPRO, SQQQ, TLT. Returns the fund held after each close."""
    own = lambda t: c[t].dropna()                                  # noqa: E731  each fund's own history
    r10 = {t: rsi(own(t), 10) for t in ("TQQQ", "SPXL", "SPY", "SQQQ", "TLT")}
    sma200 = own("SPY").rolling(200).mean()
    tq20 = own("TQQQ").rolling(20).mean()
    c = c.dropna()                                                 # trade only once every fund is listed
    r10 = {t: v.reindex(c.index) for t, v in r10.items()}
    sma200, tq20 = sma200.reindex(c.index), tq20.reindex(c.index)
    bull = c["SPY"] > sma200
    below20 = c["TQQQ"] < tq20
    out = []
    for i in range(len(c)):
        g = lambda t: r10[t].iloc[i]                               # noqa: E731
        if not np.isfinite(sma200.iloc[i]):
            out.append(None)
        elif bull.iloc[i]:
            out.append("UVXY" if g("TQQQ") > 79 else "UVXY" if g("SPXL") > 80 else "TQQQ")
        elif g("TQQQ") < 31:
            out.append("TECL")
        elif g("SPY") < 30:
            out.append("UPRO")
        elif below20.iloc[i]:
            out.append("SQQQ" if g("SQQQ") > g("TLT") else "TLT")
        else:
            out.append("SQQQ" if g("SQQQ") < 31 else "TQQQ")
    s = pd.Series(out, index=c.index)
    return s[s.notna()]


def weights_from_choice(choice: pd.Series) -> pd.DataFrame:
    return pd.get_dummies(choice).astype(float)


def score(w: pd.DataFrame, ret: pd.DataFrame, cash: pd.Series, side_bp: dict, cost_mult: float = 1.0,
          late: int = 0) -> pd.DataFrame:
    """w: weights held after each close. Day d earns w[d-1] x (ret[d] - cash[d]) and pays for |w[d-1] - w[d-2]|."""
    w = w.shift(late) if late else w
    held = w.shift(1)
    r = ret.reindex(index=w.index, columns=w.columns)
    cs = cash.reindex(w.index).ffill().fillna(0.0)
    gross = (held * r.sub(cs, axis=0)).sum(axis=1, min_count=1)
    bp = pd.Series({t: side_bp[t] for t in w.columns})
    cost = (held.diff().abs().fillna(held.abs()) * bp).sum(axis=1) / 1e4 * cost_mult
    out = pd.DataFrame({"net": gross - cost, "gross": gross, "cost": cost, "exposure": held.abs().sum(axis=1)})
    return out[gross.notna()]


# ---------------------------------------------------------------- FM-E: shorting small-cap gap-ups at the open
GAP_MIN, GAP_MAX, MIN_OPEN, STOP = 0.50, 5.00, 1.00, 0.30
SLIP_IN, SLIP_CLOSE, SLIP_STOP, BORROW = 0.01, 0.01, 0.02, 0.01
E1_DAY_USD, E2_PRIOR_USD = 2_000_000.0, 200_000.0
PER_TRADE, MAX_FULL = 0.05, 20


def gap_table(d: pd.DataFrame) -> pd.DataFrame:
    """d: symbol, date, open, high, low, close, volume, vwap, close_split, sorted by symbol and date.
    Adds the prior close in today's shares, the gap, and the two liquidity measures."""
    d = d.sort_values(["symbol", "date"]).reset_index(drop=True)
    g = d.groupby("symbol", sort=False)
    f = d["close"] / d["close_split"]
    prior = g["close_split"].shift(1) * f
    recent = (d["date"] - g["date"].shift(1)).dt.days <= 5
    d["gap"] = (d["open"] / prior - 1.0).where(recent & (prior > 0))
    usd = d["volume"] * d["vwap"]
    d["usd_day"] = usd
    d["usd_lag"] = usd.groupby(d["symbol"], sort=False).shift(1)
    d["usd_prior20"] = d.groupby("symbol", sort=False)["usd_lag"].rolling(20, min_periods=10).mean() \
        .reset_index(level=0, drop=True)
    return d


def gap_trades(d: pd.DataFrame, liquidity: str, cost_mult: float = 1.0) -> pd.DataFrame:
    """The trades of FM-E1 (liquidity 'day') or FM-E2 ('prior') from a `gap_table` frame."""
    liq = d["usd_day"] >= E1_DAY_USD if liquidity == "day" else d["usd_prior20"] >= E2_PRIOR_USD
    ev = d[(d["gap"] >= GAP_MIN) & (d["gap"] <= GAP_MAX) & (d["open"] >= MIN_OPEN) & liq].copy()
    stop = ev["open"] * (1 + STOP)
    stopped = ev["high"] >= stop
    entry = ev["open"] * (1 - SLIP_IN * cost_mult)
    cover = np.where(stopped, stop * (1 + SLIP_STOP * cost_mult), ev["close"] * (1 + SLIP_CLOSE * cost_mult))
    ev["stopped"] = stopped
    ev["ret"] = (entry - cover) / ev["open"] - BORROW * cost_mult
    ev["ret_gross"] = (ev["open"] - np.where(stopped, stop, ev["close"])) / ev["open"]
    return ev


def gap_daily(tr: pd.DataFrame, days: pd.DatetimeIndex, col: str = "ret") -> pd.Series:
    """5% of equity a trade; with more than 20 trades in a day each gets 1/n. Days without a trade score 0."""
    n = tr.groupby("date")[col].transform("size")
    wgt = np.minimum(PER_TRADE, 1.0 / n)
    return (tr[col] * wgt).groupby(tr["date"]).sum().reindex(days).fillna(0.0)
