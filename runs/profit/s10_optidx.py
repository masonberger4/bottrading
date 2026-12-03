"""Profit lane P7: S10, selling index options through Cboe's published benchmark rules, with the stock exposure hedged
out. The rule is PREREG_P7.md, word for word.

`hedged`, `overlay` and `timed` are pure functions of level series and a daily cash rate (tested on synthetic prices).
The `sleeve_*` functions feed them the real Cboe index levels, SPY and the bill rate and keep CHOOSE dates only.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cboe_idx as CI  # noqa: E402
import daily_data as DD  # noqa: E402
import s2_tsmom as S2  # noqa: E402

BETA_WIN, BETA_MIN = 252, 126
OPT_BP_ROLL = 3.0                         # extra cost of one option roll, bp of the index value (commission and slippage)
ROLLS_YR = {"PUT": 12, "PUTY": 12, "WPUT": 52, "BXMD": 12, "CNDR": 24, "BFLY": 24, "PPUT": 12}   # four legs count twice
HEDGE_SIDE_BP = 2.0                       # SPY, a side, on every change of the hedge
BORROW_YR = 0.005                         # on the short SPY value
SWITCH_BP = 3.0                           # the timed rule: one option trade to open or close inside the month


def rolling_beta(r_idx: pd.Series, r_mkt: pd.Series, win: int = BETA_WIN, min_n: int = BETA_MIN) -> pd.Series:
    """Slope of the index's daily return on the market's over the PREVIOUS `win` days (day t uses t-win..t-1)."""
    df = pd.concat([r_idx, r_mkt], axis=1).dropna()
    cov = df.iloc[:, 0].rolling(win, min_periods=min_n).cov(df.iloc[:, 1])
    var = df.iloc[:, 1].rolling(win, min_periods=min_n).var()
    return (cov / var).shift(1)


def hedged(idx: pd.Series, spx: pd.Series, spy: pd.Series, cash: pd.Series, rolls_yr: int,
           cost_mult: float = 1.0, hedge: bool = True) -> pd.DataFrame:
    """Long the option index, short beta x SPY, in excess of cash, after costs.

    idx, spx, spy: closing levels (spy with dividends). beta: `rolling_beta` of the index on the S&P 500 price index.
    Costs a day: the option rolls spread evenly (rolls_yr x OPT_BP_ROLL / 252), HEDGE_SIDE_BP on each change of beta,
    BORROW_YR / 252 on the short value. hedge=False: beta is zero and only the option cost is charged.
    """
    df = pd.concat({"idx": idx, "spx": spx, "spy": spy}, axis=1).dropna()
    r = df.pct_change(fill_method=None)
    c = cash.reindex(df.index).ffill().fillna(0.0)
    beta = rolling_beta(r["idx"], r["spx"]) if hedge else pd.Series(0.0, index=df.index)
    e_idx, e_spy = r["idx"] - c, r["spy"] - c
    gross = e_idx - beta * e_spy
    cost = (rolls_yr * OPT_BP_ROLL / 1e4 / 252.0
            + beta.diff().abs().fillna(0.0) * HEDGE_SIDE_BP / 1e4
            + beta.abs() * BORROW_YR / 252.0) * cost_mult
    out = pd.DataFrame({"net": gross - cost, "gross": gross, "cost": cost, "beta": beta, "e_idx": e_idx, "e_spy": e_spy})
    return out[gross.notna()]


def overlay(pput: pd.Series, spy: pd.Series, rolls_yr: int, cost_mult: float = 1.0) -> pd.DataFrame:
    """The protective-put index minus SPY: what the rolling put alone adds to a stock holding, after the roll cost."""
    df = pd.concat({"idx": pput, "spy": spy}, axis=1).dropna()
    r = df.pct_change(fill_method=None)
    gross = r["idx"] - r["spy"]
    cost = pd.Series(rolls_yr * OPT_BP_ROLL / 1e4 / 252.0 * cost_mult, index=df.index)
    out = pd.DataFrame({"net": gross - cost, "gross": gross, "cost": cost})
    return out[gross.notna()]


def timed(h: pd.DataFrame, vix: pd.Series, vix3m: pd.Series, cost_mult: float = 1.0) -> pd.DataFrame:
    """Hold the hedged position of day t only when the VIX closed BELOW the three-month VIX on day t-1. `h` is the
    output of `hedged` at cost_mult 1. Opening or closing costs SWITCH_BP plus the hedge's side cost on beta."""
    v = pd.concat({"vix": vix, "vix3m": vix3m}, axis=1).dropna()
    sig = (v["vix3m"] > v["vix"]).astype(float).reindex(h.index).shift(1)      # NaN where either index is missing
    w = sig.fillna(0.0)
    sw = w.diff().abs().fillna(0.0)
    cost = (w * h["cost"] + sw * (SWITCH_BP + HEDGE_SIDE_BP * h["beta"].abs().fillna(0.0)) / 1e4) * cost_mult
    gross = w * h["gross"]
    out = pd.DataFrame({"net": gross - cost, "gross": gross, "cost": cost, "w": w, "h_gross": h["gross"]})
    return out[sig.notna().to_numpy()]


# ---- real data -------------------------------------------------------------------------------------------------------

def _inputs(name: str):
    lv = CI.levels((name, "SPX"))
    return lv[name].dropna(), lv["SPX"].dropna(), DD.closes(("SPY",))["SPY"].dropna(), S2._cash_all()


def sleeve_h(name: str, cost_mult: float = 1.0, hedge: bool = True) -> pd.DataFrame:
    idx, spx, spy, cash = _inputs(name)
    out = hedged(idx, spx, spy, cash, ROLLS_YR[name], cost_mult, hedge)
    if hedge:
        out = out[out["beta"].notna()]
    return S2._choose(out)


def sleeve_overlay(cost_mult: float = 1.0) -> pd.DataFrame:
    idx, _, spy, _ = _inputs("PPUT")
    return S2._choose(overlay(idx, spy, ROLLS_YR["PPUT"], cost_mult))


def sleeve_timed(name: str = "PUT", cost_mult: float = 1.0) -> pd.DataFrame:
    idx, spx, spy, cash = _inputs(name)
    h = hedged(idx, spx, spy, cash, ROLLS_YR[name], 1.0)
    h = h[h["beta"].notna()]
    v = CI.levels(("VIX", "VIX3M"))
    return S2._choose(timed(h, v["VIX"], v["VIX3M"], cost_mult))
