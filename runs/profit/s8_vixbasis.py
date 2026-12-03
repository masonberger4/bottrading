"""Profit lane P4: S8, the VIX futures basis (Simon and Campasano 2014, "The VIX Futures Basis: Evidence and Trading
Strategies", Journal of Derivatives; the April 2013 version was read in full). The rule is PREREG_P4.md, word for word.

`front_table`, `hedge_betas` and `simulate` are pure functions of a price panel, settlement dates, the VIX and the
stock return (tested on synthetic data); they return rows for every date they are given. `sleeve_s8` feeds them the
real data and keeps CHOOSE dates only.

    python3 runs/profit/s8_vixbasis.py checks     # the hedge regression on the paper's own years against the paper's
                                                  # coefficients, and counts of trades; no profit or loss is computed
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daily_data as DD  # noqa: E402
import s2_tsmom as S2  # noqa: E402
import vx_data as VX  # noqa: E402

MIN_TTS = 10                       # the front contract has at least 10 business days to settlement
ENTER, EXIT = 0.10, 0.05           # daily roll, VIX futures points
MAX_HOLD = 9                       # business days
MULT = 1000.0                      # dollars a VIX futures point
VX_SIDE = 50.0 + 1.50              # dollars a side a contract: half of a 0.10 spread plus brokerage (the paper's costs)
HEDGE_SIDE_BP = 2.0                # the hedge is SPY at the lane's cost
REG_START = pd.Timestamp("2006-01-01")
REG_MIN = 250                      # the paper starts trading after one year of regression data


def front_table(px: pd.DataFrame, exp: pd.Series) -> pd.DataFrame:
    """For each date: the nearest contract with at least MIN_TTS trading days to settlement and a price, its price,
    and its days to settlement (trading days after the date up to and including the settlement date)."""
    cal = px.index
    order = np.argsort(exp.to_numpy())
    cols, e = px.columns[order], exp.to_numpy()[order]
    pos = np.searchsorted(cal, e, side="left")                  # index of the settlement date in the calendar
    v = px[cols].to_numpy()
    k_out, f_out, t_out = np.full(len(cal), -1), np.full(len(cal), np.nan), np.full(len(cal), np.nan)
    for i in range(len(cal)):
        for k in range(len(cols)):
            tts = pos[k] - i
            if tts >= MIN_TTS and not np.isnan(v[i, k]):
                k_out[i], f_out[i], t_out[i] = k, v[i, k], tts
                break
    return pd.DataFrame({"k": k_out, "f": f_out, "tts": t_out}, index=cal), cols, pos


def hedge_betas(ft: pd.DataFrame, px_sorted: np.ndarray, spret_pct: pd.Series) -> pd.DataFrame:
    """Equation 3, re-estimated every day on data from REG_START to the day itself (an entry at the close of day t
    uses the row of day t-1): change of the front contract's price = b0 + b1 x stock return (%) + b2 x stock return x
    days to settlement. The change of day t is of the contract that was front on day t-1."""
    k, tts = ft["k"].to_numpy(), ft["tts"].to_numpy()
    n = len(ft)
    y, x1, x2 = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    r = spret_pct.reindex(ft.index).to_numpy()
    for i in range(1, n):
        if k[i - 1] >= 0:
            y[i] = px_sorted[i, k[i - 1]] - px_sorted[i - 1, k[i - 1]]
            x1[i], x2[i] = r[i], r[i] * tts[i - 1]
    ok = ~(np.isnan(y) | np.isnan(x1)) & (ft.index >= REG_START)
    out = np.full((n, 4), np.nan)
    XtX, Xty, m = np.zeros((3, 3)), np.zeros(3), 0
    for i in range(n):
        if ok[i]:
            x = np.array([1.0, x1[i], x2[i]])
            XtX += np.outer(x, x)
            Xty += x * y[i]
            m += 1
        if m >= REG_MIN:
            out[i, :3] = np.linalg.solve(XtX, Xty)
        out[i, 3] = m
    return pd.DataFrame(out, index=ft.index, columns=["b0", "b1", "b2", "nobs"]).assign(y=y, x1=x1, x2=x2)


def simulate(px: pd.DataFrame, exp: pd.Series, vix: pd.Series, spret: pd.Series, hedged: bool = True,
             sides: str = "both", late: int = 0, cost_mult: float = 1.0, borrow_yr: float = DD.BORROW_YR) -> pd.DataFrame:
    """Daily dollars of one VIX futures contract traded by the rule, with the stock hedge. `late` = 1 fills every
    entry and exit at the next day's settlement. Returns one row a date: net, gross, cost, position, and trade marks."""
    ft, cols, pos = front_table(px, exp)
    v = px[cols].to_numpy()
    cal = px.index
    vx = vix.reindex(cal).to_numpy()
    r = spret.reindex(cal).to_numpy()
    bet = hedge_betas(ft, v, spret * 100.0)
    b1, b2 = bet["b1"].to_numpy(), bet["b2"].to_numpy()
    n = len(cal)
    gross, cost, q_out, entry, exit_ = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    q, k, e_i, H = 0, -1, -1, 0.0                               # side, contract, entry day, hedge dollars
    pend = None                                                 # a decision waiting for a late fill: ("in", side) or ("out",)
    for i in range(1, n):
        if q != 0:                                              # the position held from yesterday earns today
            dv = v[i, k] - v[i - 1, k]
            if np.isnan(dv):
                dv = 0.0
            gross[i] += q * dv * MULT + (H * r[i] if not np.isnan(r[i]) else 0.0)
            if H < 0:
                cost[i] += -H * borrow_yr / 252 * cost_mult
            q_out[i] = q
        # fills decided yesterday (late mode)
        if pend is not None:
            if pend[0] == "out" and q != 0:
                cost[i] += (VX_SIDE + abs(H) * HEDGE_SIDE_BP / 1e4) * cost_mult
                exit_[i] = q
                q, H = 0, 0.0
            elif pend[0] == "in" and q == 0 and ft["k"].iat[i] >= 0:
                q, k, e_i = pend[1], int(ft["k"].iat[i]), i
                H = _hedge(q, b1[i - 1], b2[i - 1], pos[k] - i) if hedged else 0.0
                cost[i] += (VX_SIDE + abs(H) * HEDGE_SIDE_BP / 1e4) * cost_mult
                entry[i] = q
            pend = None
            continue                                            # no new decision on a fill day
        if np.isnan(vx[i]):
            continue
        if q != 0:                                              # exit rule on the held contract
            tts = pos[k] - i
            roll = (v[i, k] - vx[i]) / tts if tts > 0 and not np.isnan(v[i, k]) else 0.0
            out = (q < 0 and roll < EXIT) or (q > 0 and roll > -EXIT) or (i - e_i >= MAX_HOLD) or tts <= 1
            if out:
                if late:
                    pend = ("out",)
                else:
                    cost[i] += (VX_SIDE + abs(H) * HEDGE_SIDE_BP / 1e4) * cost_mult
                    exit_[i] = q
                    q, H = 0, 0.0
        elif ft["k"].iat[i] >= 0 and not np.isnan(b1[i - 1]):   # entry rule on the front contract
            roll = (ft["f"].iat[i] - vx[i]) / ft["tts"].iat[i]
            side = -1 if roll > ENTER else (1 if roll < -ENTER else 0)
            if (side == -1 and sides == "long") or (side == 1 and sides == "short"):
                side = 0
            if side != 0:
                if late:
                    pend = ("in", side)
                else:
                    q, k, e_i = side, int(ft["k"].iat[i]), i
                    H = _hedge(q, b1[i - 1], b2[i - 1], ft["tts"].iat[i]) if hedged else 0.0
                    cost[i] += (VX_SIDE + abs(H) * HEDGE_SIDE_BP / 1e4) * cost_mult
                    entry[i] = q
    out = pd.DataFrame({"net": gross - cost, "gross": gross, "cost": cost, "q": q_out, "entry": entry, "exit": exit_},
                       index=cal)
    return out[bet["b1"].shift(1).notna().to_numpy()]


def _hedge(q: int, b1: float, b2: float, tts: float) -> float:
    """Dollars of stock that offset the fitted move of the futures position for a 1% stock move (equation 4):
    a short futures position (q = -1) is hedged by a short stock position, a long one by a long stock position."""
    return -q * (b1 + b2 * tts) * MULT * 100.0


def trades(df: pd.DataFrame) -> pd.DataFrame:
    """One row a closed trade: side, entry date, exit date, days held, net dollars (the sum of the daily net from the
    entry day, which carries the entry cost, to the exit day; an entry never falls on an exit day)."""
    rows, cur, last = [], None, None
    for d, r in df.iterrows():
        if last is not None and (d - last).days > 10:           # a break in the dates (a sealed period): drop an open trade
            cur = None
        last = d
        if r["entry"] != 0:
            cur = {"side": int(r["entry"]), "entry": d, "net": 0.0, "days": -1}
        if cur is not None:
            cur["net"] += r["net"]
            cur["days"] += 1
            if r["exit"] != 0:
                cur["exit"] = d
                rows.append(cur)
                cur = None
    return pd.DataFrame(rows)


def _inputs():
    px, exp = VX.panel()
    c = DD.closes(("^VIX", "SPY"))
    return px, exp, c["^VIX"], c["SPY"].pct_change()


def sleeve_s8(hedged: bool = True, sides: str = "both", late: int = 0, cost_mult: float = 1.0) -> pd.DataFrame:
    px, exp, vix, spret = _inputs()
    return S2._choose(simulate(px, exp, vix, spret, hedged, sides, late, cost_mult))


def checks() -> None:
    """(1) Equation 3 on 2006-2011 against the paper's printed estimates. (2) Counts of trades on CHOOSE dates.
    Nothing here is a profit or loss."""
    px, exp, vix, spret = _inputs()
    ft, cols, pos = front_table(px, exp)
    bet = hedge_betas(ft, px[cols].to_numpy(), spret * 100.0)
    d = bet[(bet.index >= "2006-01-01") & (bet.index <= "2011-12-31")].dropna(subset=["y", "x1"])
    X = np.c_[np.ones(len(d)), d["x1"], d["x2"]]
    b, *_ = np.linalg.lstsq(X, d["y"], rcond=None)
    res = d["y"] - X @ b
    print(f"equation 3, 2006-2011: b0 {b[0]:.3f}  b1 {b[1]:.3f}  b2 {b[2]:.4f}  R2 {1 - res.var() / d['y'].var():.2f}  "
          f"nobs {len(d)}   [paper: -.018, -.717, .011, .45, 1511]")
    sim = S2._choose(simulate(px, exp, vix, spret))
    for name, part in (("2007-2011 (the paper's trading years)", sim[(sim.index >= "2007-01-01") & (sim.index <= "2011-12-31")]),
                       ("D88 window", sim[sim.index >= "2010-09-01"])):
        ent = part["entry"]
        held = (part["q"] != 0).sum()
        nt = int((ent != 0).sum())
        print(f"{name}: days {len(part)}, short entries {int((ent < 0).sum())}, long entries {int((ent > 0).sum())}, "
              f"days in a trade {int(held)}, mean days held {held / max(nt, 1):.1f}   [paper 2007-2011: 62 short, 40 long, 6.4 days]")
    roll = ((ft["f"] - vix.reindex(ft.index)) / ft["tts"])
    roll = roll[DD.in_choose(roll.index) & (roll.index >= "2010-09-01")].dropna()
    print(f"D88 window: share of days with the daily roll above {ENTER} {float((roll > ENTER).mean()):.3f}, "
          f"below -{ENTER} {float((roll < -ENTER).mean()):.3f}")


if __name__ == "__main__":
    {"checks": checks}[sys.argv[1]]()
