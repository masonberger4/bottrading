"""Profit lane MF1 (PREREG_MF1.md): the builder for the trend rule on stale-priced bond mutual funds traded at NAV.

Pure functions of NAV, distribution and return frames (tested on synthetic series in tests/test_profit_mf1.py):
  fund_return   one fund's daily total return from its NAVs and distributions (drop funds, accrual funds, specials)
  wants         the signal: excess total return of the last L days ending t-1 is above zero
  positions     the hold rule H / B per fund, long or flat, each open period starting and ending flat
  book          group and basket returns: position decided on d-1 x excess return of d

TIMING: an order placed before 16:00 on day t is filled at NAV(t), published that evening. `wants` therefore uses
returns up to t-1, `positions` is the holding after the fill at NAV(t), and `book` pays it from t+1.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

LIVE_DAYS, BAD, DROP_RATIO, SPECIAL_X, SPECIAL_DAYS, ACCRUE_DAYS = 64, 0.05, 0.5, 2.5, 10, 31
START = "1999-01-01"                                   # calendar start (signal input before 2000)


def clean_nav(x: pd.Series) -> tuple[pd.Series, int]:
    """Remove a NAV that differs from the NAV before AND after by more than 5% in the same direction."""
    x = x.dropna()
    a, b = x / x.shift(1) - 1, x / x.shift(-1) - 1
    bad = ((a > BAD) & (b > BAD)) | ((a < -BAD) & (b < -BAD))
    return x[~bad], int(bad.sum())


def fund_return(nav: pd.Series, div: pd.Series, cal: pd.DatetimeIndex) -> tuple[pd.Series, str, int, int]:
    """Daily total return on `cal` (NaN outside the fund's life), its kind ('drop' / 'accrual'), the number of
    special distributions and of bad prints removed."""
    x, n_bad = clean_nav(nav)
    life = cal[(cal >= x.index[0]) & (cal <= x.index[-1])]
    n = x.reindex(life).ffill().to_numpy()
    d = div.reindex(life).fillna(0.0).to_numpy()
    dn = np.r_[np.nan, np.diff(n)]
    ev = np.flatnonzero(d > 0)
    ev = ev[ev > 0]
    kind = "drop" if len(ev) and np.median(-dn[ev] / d[ev]) >= DROP_RATIO else "accrual"
    lump, acc, n_special = np.zeros(len(life)), np.zeros(len(life)), 0
    if kind == "drop":
        lump[ev] = d[ev]
    else:
        amts, prev_reg, prev_date = [], None, None
        for i in ev:
            amt = d[i]
            special = (len(amts) >= 3 and amt > SPECIAL_X * np.median(amts[-12:])) or \
                      (prev_date is not None and (life[i] - prev_date).days <= SPECIAL_DAYS)
            if special:
                lump[i] += amt
                n_special += 1
            else:
                lo = int(np.searchsorted(life, life[i] - pd.Timedelta(days=ACCRUE_DAYS), side="right"))
                start = min(max(prev_reg + 1 if prev_reg is not None else 0, lo, 1), i)
                acc[start:i + 1] += amt / (i - start + 1)
                prev_reg = i
            amts.append(amt)
            prev_date = life[i]
    ret = (dn + lump + acc) / np.r_[np.nan, n[:-1]]
    return pd.Series(ret, index=life).reindex(cal), kind, n_special, n_bad


def returns_frame(nav: pd.DataFrame, div: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    cal = nav.index[nav.index >= START]
    out, info = {}, []
    for s in nav.columns:
        r, kind, n_sp, n_bad = fund_return(nav[s], div[s], cal)
        out[s] = r
        info.append(dict(sym=s, kind=kind, specials=n_sp, bad_prints=n_bad))
    return pd.concat(out, axis=1), pd.DataFrame(info).set_index("sym")


def momentum(ret: pd.DataFrame, rf: pd.Series, L: int) -> pd.DataFrame:
    """Log excess total return of the L days ending on each date (NaN until L returns exist)."""
    le = np.log1p(ret).sub(np.log1p(rf.reindex(ret.index).ffill().fillna(0.0)), axis=0)
    return le.rolling(L, min_periods=L).sum()


def wants(ret: pd.DataFrame, rf: pd.Series, L: int, lag: int = 1) -> pd.DataFrame:
    """True on day t when the signal of day t-lag is above zero (lag 1 = the last NAV known before 16:00 on t)."""
    return momentum(ret, rf, L).shift(lag) > 0


def live(ret: pd.DataFrame) -> pd.DataFrame:
    """A fund may be bought on day t once it has LIVE_DAYS returns up to t-1."""
    return ret.notna().cumsum().shift(1) >= LIVE_DAYS


def positions(want: pd.DataFrame, lv: pd.DataFrame, spans, H: int, B: int, always: bool = False):
    """Holding after the fill at NAV(t), per fund, and the list of round trips (fund, buy index, sell index, signal
    sale?). Flat and wanted and live and more than B days since the last sale: buy. Long and not wanted and more
    than H days since the purchase: sell. Each span starts flat with clean clocks and ends flat.
    `always`: the held benchmark (in whenever live)."""
    cal = want.index
    day = cal.to_numpy().astype("datetime64[D]").astype(np.int64)
    w, v = want.to_numpy(bool), lv.to_numpy(bool)
    pos = np.zeros(w.shape, dtype=np.int8)
    trips = []
    for a, z in spans:
        idx = np.flatnonzero((cal >= pd.Timestamp(a)) & (cal < pd.Timestamp(z)))
        if len(idx) < 2:
            continue
        for j in range(w.shape[1]):
            if always:
                pos[idx, j] = v[idx, j]
                pos[idx[-1], j] = 0
                continue
            long, lb, ls, bi = False, 0, None, 0
            for i in idx:
                if not long:
                    if w[i, j] and v[i, j] and (ls is None or day[i] - ls > B):
                        long, lb, bi = True, day[i], i
                elif (not w[i, j]) and day[i] - lb > H:
                    long, ls = False, day[i]
                    trips.append((j, bi, i, True))
                pos[i, j] = long
            if long:
                trips.append((j, bi, idx[-1], False))
            pos[idx[-1], j] = 0
    return pd.DataFrame(pos, index=cal, columns=want.columns), trips


def book(pos: pd.DataFrame, lv: pd.DataFrame, exc: pd.DataFrame, groups: dict, charge: pd.DataFrame | None = None) -> pd.DataFrame:
    """Daily excess return of each group and of the basket. Group = mean over the funds live at the decision (d-1)
    of position(d-1) x excess(d), less `charge`(d) (a cost booked on the day of the trade). Basket = mean of the
    groups with a live fund. Days on which no fund was live are NaN."""
    p, v = pos.shift(1).fillna(0), lv.shift(1).fillna(False).astype(bool)
    pnl = p * exc.fillna(0.0)
    if charge is not None:
        pnl = pnl - charge
    out = {}
    for g, cols in groups.items():
        n = v[cols].sum(axis=1)
        out[g] = pnl[cols].sum(axis=1) / n.where(n > 0)
    out = pd.DataFrame(out)
    out["ALL"] = out[list(groups)].mean(axis=1)
    return out


def fee_frame(trips: list, cal: pd.DatetimeIndex, cols, fee: float, inside_days: int) -> pd.DataFrame:
    """`fee` on the day of every signal sale made `inside_days` calendar days or less after its purchase."""
    f = pd.DataFrame(0.0, index=cal, columns=cols)
    day = cal.to_numpy().astype("datetime64[D]").astype(np.int64)
    for j, bi, si, signal in trips:
        if signal and day[si] - day[bi] <= inside_days:
            f.iat[si, j] += fee
    return f


def cost_frame(pos: pd.DataFrame, side_bp: dict) -> pd.DataFrame:
    """ETF trades: bp a side on every change of position, booked on the day of the trade (entries, exits and the
    forced exit at the end of a span)."""
    bp = pd.Series(side_bp).reindex(pos.columns)
    return pos.astype(float).diff().abs().fillna(0.0) * bp / 1e4


def trip_stats(trips: list, pos: pd.DataFrame, lv: pd.DataFrame, spans) -> dict:
    cal = pos.index
    ok = np.zeros(len(cal), bool)
    for a, z in spans:
        ok |= (cal >= pd.Timestamp(a)) & (cal < pd.Timestamp(z))
    fund_years = float(lv[ok].to_numpy().sum()) / 252.0
    n = sum(1 for j, bi, si, sig in trips if ok[bi])
    day = cal.to_numpy().astype("datetime64[D]").astype(np.int64)
    held = [day[si] - day[bi] for j, bi, si, sig in trips if ok[bi] and sig]
    return dict(round_trips_a_fund_year=round(n / fund_years, 2) if fund_years else None,
                share_of_days_invested=round(float(pos[ok].to_numpy().sum() / max(lv[ok].to_numpy().sum(), 1)), 3),
                median_days_held=int(np.median(held)) if held else None,
                sales_inside_90_days_pct=round(100 * float(np.mean(np.array(held) <= 90)), 1) if held else None)
