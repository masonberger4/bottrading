"""Profit lane DV1 (dividend calendar price pressure): the panel, the events and the basket series. PREREG_DV1.md.

Everything here works on arrays indexed [trading day, symbol]; nothing reads a date after 2021-12-31 (the price file
ends there and the calendar is asked only for ex-dates up to it).
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

MIN_SYMBOLS_DAY = 3000
MAX_ABS_RET = 0.5
PRICE_FLOOR = 5.0
DV_FLOOR, DV_LIQUID = 5e6, 2e7
DV_WIN, DV_MIN = 63, 40
Y_ALL, Y_HIGH, Y_MAX = 0.001, 0.005, 0.05
SIDE = 0.0003                       # 3 bp a side
MIN_BASKET = 5
BLOCK_AFTER_PAY, BLOCK_BEFORE_EX = 5, 5
SUBS = (("2016-17", "2016-01-01", "2017-12-31"), ("2018-19", "2018-01-01", "2019-12-31"),
        ("2020-21", "2020-01-01", "2021-12-31"))
_IN = re.compile(r"Common Stock|Common Shares|Ordinary Shares", re.I)
_OUT = re.compile(r"Fund|ETF|Trust Preferred|Portfolio|Municipal|Depositary", re.I)


def is_common(name: str) -> bool:
    name = name or ""
    return bool(_IN.search(name)) and not _OUT.search(name)


def panel(daily: pd.DataFrame, min_symbols: int = MIN_SYMBOLS_DAY) -> dict:
    """Wide arrays from the long daily file (symbol, date, open, close, volume, close_split)."""
    n = daily.groupby("date")["symbol"].size()
    days = pd.DatetimeIndex(sorted(n.index[n >= min_symbols]))
    d = daily[daily["date"].isin(days)]
    f = d["close_split"] / d["close"]
    d = d.assign(adj_open=d["open"] * f, dv=d["close"] * d["volume"])
    def wide(col):
        return d.pivot(index="date", columns="symbol", values=col).reindex(days)
    C, O, P, DV = wide("close_split"), wide("adj_open"), wide("close"), wide("dv")
    syms = list(C.columns)
    c, o = C.to_numpy(float), O.to_numpy(float)
    prev = np.vstack([np.full((1, c.shape[1]), np.nan), c[:-1]])
    with np.errstate(divide="ignore", invalid="ignore"):
        r, rn, rd = c / prev - 1, o / prev - 1, c / o - 1
    bad = ~np.isfinite(r) | (np.abs(r) > MAX_ABS_RET)
    r[bad] = np.nan
    rn[bad | ~np.isfinite(rn) | (np.abs(rn) > MAX_ABS_RET)] = np.nan
    rd[bad | ~np.isfinite(rd) | (np.abs(rd) > MAX_ABS_RET)] = np.nan
    med = DV.rolling(DV_WIN, min_periods=DV_MIN).median().to_numpy(float)
    p = P.to_numpy(float)
    with np.errstate(invalid="ignore"):
        elig = (p >= PRICE_FLOOR) & (med >= DV_FLOOR)
        liquid = (p >= PRICE_FLOOR) & (med >= DV_LIQUID)
    return dict(days=days, syms=syms, col={s: k for k, s in enumerate(syms)}, R=r, RN=rn, RD=rd, P=p, C=c, ELIG=elig, LIQ=liquid)


def events(cal: pd.DataFrame, pn: dict) -> pd.DataFrame:
    """One row per (symbol, ex-date) of universe S with its trading-day indexes. No price is read here."""
    c = cal[cal["name"].map(is_common)].copy()
    if "adj" not in c:
        c["adj"] = False                      # True: the amount is split-adjusted to today (second source)
    c["symbol"] = c["symbol"].str.replace("/", ".", regex=False).str.replace("^", ".", regex=False)
    c = c[(c["amount"] > 0) & c["ex_date"].notna() & c["pay_date"].notna() & (c["pay_date"] > c["ex_date"])]
    c = (c.groupby(["symbol", "ex_date"], as_index=False)
          .agg(amount=("amount", "sum"), pay_date=("pay_date", "min"), announce_date=("announce_date", "min"),
               adj=("adj", "max")))
    c["has_bar"] = c["symbol"].isin(pn["col"])
    e = c[c["has_bar"]].copy()
    days = pn["days"]
    e["sym"] = e["symbol"].map(pn["col"]).astype(int)
    e["ex_i"] = days.searchsorted(e["ex_date"].to_numpy())
    e["d0_i"] = days.searchsorted(e["pay_date"].to_numpy())
    n = len(days)
    e = e[(e["ex_i"] < n) & (e["d0_i"] < n) & (e["d0_i"] >= e["ex_i"] + 2)].reset_index(drop=True)
    e.attrs["calendar_symbols"] = int(c["symbol"].nunique())
    e.attrs["calendar_symbols_without_bar"] = int(c.loc[~c["has_bar"], "symbol"].nunique())
    e.attrs["calendar_events_without_bar"] = int((~c["has_bar"]).sum())
    return e


def controls(pn: dict, ev: pd.DataFrame) -> dict:
    """Daily control returns (close to close, night, day) of the payers control and of the all-stock control."""
    nd, ns = pn["R"].shape
    payer = np.zeros(ns, bool)
    payer[ev["sym"].unique()] = True
    block = np.zeros((nd, ns), bool)
    for s, d0, ex in zip(ev["sym"].to_numpy(), ev["d0_i"].to_numpy(), ev["ex_i"].to_numpy()):
        block[d0:min(d0 + BLOCK_AFTER_PAY + 1, nd), s] = True
        block[max(ex - BLOCK_BEFORE_EX, 0):ex + 1, s] = True
    el2 = np.vstack([np.zeros((2, ns), bool), pn["ELIG"][:-2]])          # eligibility two trading days before d
    out = {}
    for name, mask in (("payers", el2 & payer[None, :] & ~block), ("all", el2)):
        for kind in ("R", "RN", "RD"):
            x = np.where(mask, pn[kind], np.nan)
            cnt = np.isfinite(x).sum(axis=1)
            with np.errstate(invalid="ignore"):
                out[(name, kind)] = np.where(cnt > 0, np.nansum(x, axis=1) / np.maximum(cnt, 1), 0.0)
        out[(name, "n")] = np.isfinite(np.where(mask, pn["R"], np.nan)).sum(axis=1)
    return out


def basket(pn: dict, ev: pd.DataFrame, ctl: dict, r0: np.ndarray, r1: np.ndarray, *, kind: str = "R",
           ylo: float = Y_HIGH, yhi: float = np.inf, liquid: bool = False, side: float = 0.0,
           need_announce: bool = False, add_div: bool = False, control: str = "payers") -> dict:
    """Daily excess series of the equal-weighted basket of events held over return days r0..r1 (inclusive).

    Entry is the close of r0-1; the signal day is s = r0-2. Costs: `side` on the entry day and on the exit day.
    """
    R, days = pn[kind], pn["days"]
    nd = len(days)
    sym = ev["sym"].to_numpy()
    s = r0 - 2
    ok = (s >= 0) & (r1 < nd) & (r0 >= 1)
    sc = np.clip(s, 0, nd - 1)
    ok &= (pn["LIQ"] if liquid else pn["ELIG"])[sc, sym]
    adj = ev["adj"].to_numpy(bool)
    with np.errstate(divide="ignore", invalid="ignore"):                 # an adjusted amount over the adjusted close
        y = ev["amount"].to_numpy(float) / np.where(adj, pn["C"][sc, sym], pn["P"][sc, sym])
    ok &= np.isfinite(y) & (y >= ylo) & (y < yhi) & (y <= Y_MAX)
    if need_announce:
        ann = ev["announce_date"].to_numpy("datetime64[ns]")
        ok &= ~np.isnat(ann) & (ann <= days.to_numpy()[sc])
    tot, cnt = np.zeros(nd), np.zeros(nd)
    ev_x = []
    idx = np.flatnonzero(ok)
    hold = int((r1[idx] - r0[idx]).max()) + 1 if len(idx) else 0
    for i in idx:
        a, b = r0[i], r1[i]
        x = R[a:b + 1, sym[i]].copy()
        if not np.isfinite(x).all():
            continue
        if add_div:
            x[0] += ev["amount"].iloc[i] / (pn["C"] if adj[i] else pn["P"])[a - 1, sym[i]]
            if not np.isfinite(x[0]):
                continue
        x[0] -= side
        x[-1] -= side
        tot[a:b + 1] += x
        cnt[a:b + 1] += 1
        ev_x.append(float(x.sum() - ctl[(control, kind)][a:b + 1].sum()))
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = np.where(cnt >= MIN_BASKET, tot / np.maximum(cnt, 1), 0.0)
    ex = np.where(cnt >= MIN_BASKET, mean - ctl[(control, kind)], 0.0)
    return dict(excess=pd.Series(ex, index=days), raw=pd.Series(mean, index=days), n=pd.Series(cnt, index=days),
                events=len(ev_x), event_mean=float(np.mean(ev_x)) if ev_x else float("nan"), hold=hold)
