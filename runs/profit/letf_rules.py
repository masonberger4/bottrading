"""Profit lane, leveraged-fund rebalancing (PREREG_L1.md): the rule as pure functions of tables (tested on made-up
prices). Nothing here reads a file.

Tables are date x stock frames:
  rho      share of a day's volume the stock's geared funds must trade per unit of the stock's return (known before the
           day; letf_data.ratio_panel)
  sig      the stock's move from yesterday's close to the last trade before the decision time
  entry    the first trade at or after the decision time
  close    the official close;  nxt = the next session's official open
  wide     True where the stock's trailing dollar volume is under WIDE_DV (the dearer spread)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

THETA = 0.01             # the pressure line: expected rebalancing trade of at least 1% of a normal day's volume
SLOTS = 5                # at most five positions a day, the highest pressure first; a fifth of the book each
CONTROL_MOVE = 0.03      # the control: a move of at least 3% with pressure under half the line
SPREAD_BP, SPREAD_WIDE_BP = 2.0, 5.0     # half-spread paid on the one market order (the entry at the decision time)
WIDE_DV = 2e9
AUCTION_BP = 1.0         # per side on a closing-auction or opening-auction order
BORROW_BP = 2.0          # one night's borrow on an overnight short


def pick(score: pd.DataFrame, ok: pd.DataFrame, slots: int = SLOTS) -> pd.DataFrame:
    """True for the (at most `slots`) highest scores of each day among the cells where `ok` holds; ties by column."""
    s = score.where(ok)
    rank = s.rank(axis=1, ascending=False, method="first")
    return ok & (rank <= slots)


def events(rho: pd.DataFrame, sig: pd.DataFrame, entry: pd.DataFrame, close: pd.DataFrame, nxt: pd.DataFrame,
           theta: float = THETA, slots: int = SLOTS) -> pd.DataFrame:
    """The pressure events: phi = rho x |sig| >= theta, every price needed present, at most `slots` a day."""
    phi = rho * sig.abs()
    have = entry.notna() & close.notna() & nxt.notna() & sig.notna()
    return pick(phi, (phi >= theta) & have, slots)


def control(rho: pd.DataFrame, sig: pd.DataFrame, entry: pd.DataFrame, close: pd.DataFrame, nxt: pd.DataFrame,
            theta: float = THETA, slots: int = SLOTS, move: float = CONTROL_MOVE) -> pd.DataFrame:
    """Big moves with little forced trading: |sig| >= move and phi < theta / 2 (rho known), largest moves first."""
    phi = rho * sig.abs()
    have = entry.notna() & close.notna() & nxt.notna() & sig.notna() & rho.notna()
    return pick(sig.abs(), (sig.abs() >= move) & (phi < theta / 2) & have, slots)


def legs(ev: pd.DataFrame, sig: pd.DataFrame, entry: pd.DataFrame, close: pd.DataFrame, nxt: pd.DataFrame,
         wide: pd.DataFrame, mult: float = 1.0) -> dict:
    """Per event, in return units of the position: M = with the move from the entry to the close; F = against the
    move from the close to the next open; each before and after costs (costs x mult)."""
    side = np.sign(sig).where(ev)
    m = side * (close / entry - 1.0)
    f = -side * (nxt / close - 1.0)
    spread = pd.DataFrame(np.where(wide, SPREAD_WIDE_BP, SPREAD_BP), index=ev.index, columns=ev.columns)
    cm = (spread + AUCTION_BP) * 1e-4 * mult
    cf = (2 * AUCTION_BP + BORROW_BP * (side > 0)) * 1e-4 * mult            # the fade is short after an up move
    return dict(m_gross=m, f_gross=f, m_net=(m - cm).where(ev), f_net=(f - cf).where(ev))


def daily(x: pd.DataFrame, slots: int = SLOTS) -> pd.Series:
    """The book's daily return: each event is a fifth of the book; idle slots earn nothing; a day with no event is 0."""
    return x.sum(axis=1, min_count=0) / slots
