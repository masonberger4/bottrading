"""Crypto lane C1: checks and description of the rows already scored by score_c1.py (no new rule, no new row).

    python3 runs/profit/crypto/diag_c1.py

(a) the builder's M1 recomputed tranche by tranche in plain pandas; (b) how concentrated M1's profit is;
(c) T1's costs, its result at a US retail fee, drawdown in percent. Writes results/c1_diag.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import score_c1 as S  # noqa: E402
import xmom as X  # noqa: E402


def slow_leg(close: pd.DataFrame, members: pd.DataFrame) -> pd.Series:
    """Gross P&L of the seven-tranche long book, one tranche at a time (independent of xmom.leg_pnl)."""
    px = close.ffill()
    out = pd.Series(0.0, index=close.index)
    for t in range(len(close) - 1):
        coins = members.columns[members.iloc[t].to_numpy()]
        if len(coins) == 0:
            continue
        seg = px.iloc[t:t + X.HOLD + 1][coins]
        value = (seg / seg.iloc[0]).mean(axis=1)               # $1 spread equally, bought and held
        out.iloc[t + 1:t + len(seg)] += value.diff().dropna().to_numpy() / X.HOLD
    return out


def main() -> None:
    close, qv = S.spot_panels()
    uni = X.universe(close, qv)
    days = X.live_days(uni)
    hi, lo = X.legs_xs(close, uni, 14)
    m1 = X.long_short(close, hi, lo, S.C_SPOT)
    slow = (slow_leg(close, hi) - slow_leg(close, lo)).reindex(days)
    g = m1["gross"].reindex(days)
    a = S.at_cost(m1, 1).reindex(days)
    srt = a.sort_values()
    trim = srt.iloc[10:-10].sort_index()
    mo = a.groupby(a.index.to_period("M")).sum()
    eq = a.cumsum()

    n = uni.sum(axis=1)
    up = uni & ((close / close.shift(28) - 1) > 0)
    t1 = X.leg_pnl(close, up, S.C_SPOT, denom=n.where(n > 0, 1))
    bil = S.bills(close.index)
    expo = (up.sum(axis=1) / n.where(n > 0)).fillna(0).rolling(X.HOLD).mean().shift(1)
    t1e = (t1["gross"] - t1["cost"] - bil * expo).reindex(days)
    t1_40 = (t1["gross"] - t1["cost"] * (0.0040 / S.C_SPOT) - bil * expo).reindex(days)
    ctl = X.leg_pnl(close, uni, S.C_SPOT)
    ctle = (ctl["gross"] - ctl["cost"] - bil).reindex(days)
    dd = lambda x: round(float((x.cumsum() - x.cumsum().cummax()).min() * 100), 1)   # noqa: E731
    out = {
        "M1 gross, builder against the slow recomputation: largest absolute difference a day": float((g - slow).abs().max()),
        "M1 net: share of the total from the 10 best days of 1,398": round(float(srt.iloc[-10:].sum() / a.sum()), 2),
        "M1 net without the 10 best AND the 10 worst days": S.stats(trim),
        "M1 net: median day bp, share of days up, months up of months": [round(float(a.median() * 1e4), 1), round(float((a > 0).mean()), 3),
                                                                        int((mo > 0).sum()), int(len(mo))],
        "M1 net: longest stretch under water, days": int((eq < eq.cummax()).astype(int).groupby((eq >= eq.cummax()).cumsum()).sum().max()),
        "T1: percent a year, yearly swing, worst drawdown % (of $1), cost a year %": [S.stats(t1e)["ann_ret_pct"], S.stats(t1e)["ann_vol_pct"], dd(t1e),
                                                                                     round(float(t1["cost"].reindex(days).mean() * 365 * 100), 2)],
        "T1 at 40 bp a side": S.stats(t1_40),
        "T1 at 40 bp a side against the control": S.alpha_t(t1_40, ctle),
        "control: percent a year, yearly swing, worst drawdown %": [S.stats(ctle)["ann_ret_pct"], S.stats(ctle)["ann_vol_pct"], dd(ctle)],
        "T1 and M1 correlation": round(float(t1e.corr(a)), 3),
    }
    print(json.dumps(out, indent=1))
    (HERE / "results" / "c1_diag.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
