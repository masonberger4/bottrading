"""Profit lane P3: S7, trading ahead of stock and bond rebalancers (Harvey, Mazzoleni, Melone 2025, "The Unintended
Consequences of Rebalancing", NBER working paper 33554, section 4 and appendix B). The rule is PREREG_P3.md, word for word.

`signals`, `weights` and `front_run` are pure functions of two close series (tested on synthetic prices); they return
rows for every date they are given. `sleeve_s7` feeds them the real closes of SPY and IEF and keeps CHOOSE dates only.

    python3 runs/profit/s7_rebal.py signal_stats     # the signals' own summary statistics on CHOOSE dates (no return of
                                                     # the strategy is computed): the check against the paper's Table C.1
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daily_data as DD  # noqa: E402
import s2_tsmom as S2  # noqa: E402

TARGET = 0.60
DELTAS = tuple(round(0.001 * k, 4) for k in range(26))           # 0%, 0.1%, ..., 2.5% (the paper's equation 2)
THR_SCALE = 0.015                                                # the paper: minus the Threshold signal / 1.5%
WEEK4 = 5                                                        # "the last week (i.e., 5 days) of any month"
REV_LAG = 4                                                      # first business day: the sign of the signal 4 days before
SIDE_BP = 2.0                                                    # SPY and IEF, a side (the lane's cost for both)


def _drift(w: float, rs: float, rb: float) -> float:
    a = w * (1.0 + rs)
    return a / (a + (1.0 - w) * (1.0 + rb))


def month_pos(idx: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray]:
    """(days left in the month after this one, days since the month's first trading day), in trading days."""
    s = pd.Series(np.arange(len(idx)), index=idx)
    g = s.groupby(idx.to_period("M"))
    return g.transform(lambda x: x.max() - x).to_numpy(), g.transform(lambda x: x - x.min()).to_numpy()


def signals(stock: pd.Series, bond: pd.Series) -> pd.DataFrame:
    """The paper's two signals at the close of each day: the equity weight of a drifting 60/40 portfolio minus 60%.
    Threshold (B.1): for each delta the weight of day t+1 is 60% when the weight of day t was at least delta away from
    60%, else it drifts with day t+1's returns; the signal is the mean over the 26 deltas. Calendar (B.2): the weight
    of day t+1 is 60% when day t is the last trading day of a month, else it drifts. Uses returns up to the day only."""
    df = pd.concat({"s": stock, "b": bond}, axis=1).dropna()
    rs, rb = df["s"].pct_change().to_numpy(), df["b"].pct_change().to_numpy()
    left, _ = month_pos(df.index)
    n = len(df)
    wt = np.full((n, len(DELTAS)), TARGET)
    wc = np.full(n, TARGET)
    for i in range(1, n):
        for k, d in enumerate(DELTAS):
            prev = wt[i - 1, k]
            wt[i, k] = TARGET if abs(prev - TARGET) >= d else _drift(prev, rs[i], rb[i])
        wc[i] = TARGET if left[i - 1] == 0 else _drift(wc[i - 1], rs[i], rb[i])
    out = pd.DataFrame({"thr": wt.mean(axis=1) - TARGET, "cal": wc - TARGET}, index=df.index)
    out.iloc[0] = np.nan
    return out


def weights(sig: pd.DataFrame, shift_days: int = 0) -> pd.DataFrame:
    """The strategy's weight on (stock - bond), decided at the close of day t for day t+1's return (section 4):
    w = mean of  -thr / 1.5%  and the modified Calendar signal, which is sign(-cal) on the last 5 trading days of a
    month, sign(cal of 4 trading days before) on the first trading day of a month, and 0 on every other day.
    `shift_days` moves the Calendar windows that many trading days EARLIER in the month (the placebo)."""
    left, since = month_pos(sig.index)
    cal = sig["cal"]
    if shift_days == 0:
        in_week = left < WEEK4
        first = since == 0
    else:
        in_week = (left >= shift_days) & (left < shift_days + WEEK4)
        first = left == shift_days - 1
    c = pd.Series(0.0, index=sig.index)
    c[in_week] = np.sign(-cal[in_week])
    c[first] = np.sign(cal.shift(REV_LAG)[first])
    a = -sig["thr"] / THR_SCALE
    out = pd.DataFrame({"w_thr": a, "w_cal": c.where(cal.notna()), "w": 0.5 * (a + c)})
    return out.where(sig["thr"].notna() & cal.notna())


def front_run(stock: pd.Series, bond: pd.Series, part: str = "w", lag: int = 1, shift_days: int = 0,
              side_bp: float = SIDE_BP, borrow_yr: float = DD.BORROW_YR, cost_mult: float = 1.0) -> pd.DataFrame:
    """Daily return of weight x (stock return - bond return). The weight decided at the close of day t earns day
    t+lag (lag 1 = the paper's timing). Costs: `side_bp` a side on each of the two ETFs for every change of weight,
    and the short leg pays `borrow_yr` a year. A change of weight before day d is charged on day d."""
    df = pd.concat({"s": stock, "b": bond}, axis=1).dropna()
    x = df["s"].pct_change() - df["b"].pct_change()
    w = weights(signals(df["s"], df["b"]), shift_days)[part].shift(lag)
    gross = w * x
    w0 = w.fillna(0.0)
    cost = (2.0 * w0.diff().abs().fillna(0.0) * side_bp / 1e4 + w0.abs() * borrow_yr / 252) * cost_mult
    out = pd.DataFrame({"net": gross - cost, "gross": gross, "cost": cost, "w": w, "x": x,
                        "turn": w0.diff().abs().fillna(0.0)})
    return out[w.notna() & x.notna()]


def sleeve_s7(part: str = "w", lag: int = 1, shift_days: int = 0, cost_mult: float = 1.0) -> pd.DataFrame:
    c = DD.closes(("SPY", "IEF"))
    return S2._choose(front_run(c["SPY"], c["IEF"], part, lag, shift_days, cost_mult=cost_mult))


def signal_stats() -> None:
    """Summary statistics of the two signals on CHOOSE dates, in the layout of the paper's Table C.1 (mean x 252,
    standard deviation x sqrt(252), first autocorrelation, skewness, excess kurtosis). No return of the strategy."""
    c = DD.closes(("SPY", "IEF"))
    sig = signals(c["SPY"], c["IEF"])
    sig = sig[DD.in_choose(sig.index)].dropna()
    for k in ("thr", "cal"):
        x = sig[k]
        print(f"{k}: days {len(x)}  mean x252 {x.mean() * 252:.2f}  sd x sqrt252 {x.std() * np.sqrt(252):.3f}  "
              f"AR1 {x.autocorr():.2f}  skew {x.skew():.2f}  excess kurtosis {x.kurt():.2f}")
    w = weights(sig)
    print(f"share of days with a Calendar position {float((w['w_cal'] != 0).mean()):.3f}; "
          f"sd of -thr/1.5% {w['w_thr'].std():.3f}; mean {w['w_thr'].mean():.3f}; "
          f"mean daily change of weight {w['w'].diff().abs().mean():.3f}")


if __name__ == "__main__":
    {"signal_stats": signal_stats}[sys.argv[1]]()
