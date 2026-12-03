"""Profit lane P4: daily history of VIX futures from Cboe's public files (free; standing rule 4), and THE LOADER.

    python3 runs/profit/vx_data.py download     # one raw file per monthly contract (every year, sealed years included)
    python3 runs/profit/vx_data.py check        # counts and dates only; no price is printed

Sources: contracts settling up to 2013 from the archive (`CFE_<month code><yy>_VX.csv`), later ones from the product
list (`VX_<settlement date>.csv`, monthly contracts only). The VIX itself is Yahoo's ^VIX (`daily_data`).

The seal is the lane's (see `daily_data`): raw files hold every year; `panel()` returns settlement prices of every
date AS SIGNAL AND HEDGE INPUT ONLY. A module that uses it must keep CHOOSE dates only for anything it prints, saves or
scores (`s8_vixbasis.sleeve_s8` does, through `daily_data.guard`). Only this module names the raw folder.
"""
from __future__ import annotations

import io
import json
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path("/mnt/project-files/mentorship/data/cboe_vx/raw")
LIST_URL = "https://www.cboe.com/us/futures/market_statistics/historical_data/product/list/VX/"
NEW_URL = "https://cdn.cboe.com/"
OLD_URL = "https://cdn.cboe.com/resources/futures/archive/volume-and-price/CFE_{code}{yy:02d}_VX.csv"
CODES = "FGHJKMNQUVXZ"
RESCALE = pd.Timestamp("2007-03-26")                            # before this day the contract was quoted at 10 x the VIX
NEW_FROM = 2014                                                 # contracts settling from this year come from the product list


def _get(url: str) -> bytes | None:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for k in range(4):
        try:
            return urllib.request.urlopen(req, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None
            if k == 3:
                raise
        except Exception:
            if k == 3:
                raise
        time.sleep(2 ** (k + 1))
    return None


def download() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    n_old = n_new = 0
    for yy in range(4, NEW_FROM - 2000):
        for m, code in enumerate(CODES, start=1):
            b = _get(OLD_URL.format(code=code, yy=yy))
            if b:
                (RAW / f"old_{2000 + yy}-{m:02d}.csv").write_bytes(b)
                n_old += 1
            time.sleep(0.2)
    lst = json.loads(_get(LIST_URL))
    for year, items in lst.items():
        if int(year) < NEW_FROM:
            continue
        for it in items:
            if it.get("duration_type") != "M" or it.get("futures_root") != "VX":
                continue
            b = _get(NEW_URL + it["path"])
            if b:
                (RAW / f"new_{it['expire_date']}.csv").write_bytes(b)
                n_new += 1
            time.sleep(0.2)
    print(f"contracts saved: archive {n_old}, product list {n_new}")                 # counts only


def _read(p: Path) -> pd.Series:
    """One contract's daily settlement price (the close where no settlement price is given), in VIX points."""
    text = p.read_text(errors="replace")
    start = text.find("Trade Date")
    lines = text[start:].splitlines()
    names = [c.strip() for c in lines[0].split(",")]
    i_s, i_c = names.index("Settle"), names.index("Close")
    rows = [ln.split(",") for ln in lines[1:] if ln.count(",") >= i_s]     # a few archive lines carry a trailing comma
    num = lambda v: pd.to_numeric(pd.Series(v), errors="coerce")           # noqa: E731
    s = num([r[i_s] for r in rows]).where(lambda x: x > 0)
    s = s.fillna(num([r[i_c] for r in rows]).where(lambda x: x > 0))
    s.index = pd.to_datetime([r[0] for r in rows], errors="coerce")
    s = s[s.index.notna()].dropna()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    return s.where(s.index >= RESCALE, s / 10.0)


def panel() -> tuple[pd.DataFrame, pd.Series]:
    """(settlement prices: dates x contract, the contract named by its settlement date; settlement date per contract).
    SIGNAL AND HEDGE INPUT ONLY (see the module docstring)."""
    cols, exp = {}, {}
    for p in sorted(RAW.glob("*.csv")):
        s = _read(p)
        if s.empty:
            continue
        if p.name.startswith("new_"):
            e = pd.Timestamp(p.stem[4:])
        else:
            e = s.index[-1]                                      # an expired archive file ends on its settlement day
        key = e.strftime("%Y-%m")
        if key in cols:
            continue                                             # one file a contract month (archive first)
        cols[key], exp[key] = s[s.index <= e], e
    px = pd.concat(cols, axis=1).sort_index()
    return px, pd.Series(exp).reindex(px.columns)


def check() -> None:
    px, exp = panel()
    n = px.notna().sum(axis=1)
    print(f"contracts {px.shape[1]}, first settlement {exp.min().date()}, last {exp.max().date()}")
    print(f"dates {len(px)}, first {px.index[0].date()}, last {px.index[-1].date()}, "
          f"dates with fewer than 2 contracts priced {(n < 2).sum()}")
    gaps = exp.sort_values().diff().dt.days.dropna()
    print(f"days between settlements: min {int(gaps.min())}, max {int(gaps.max())}; "
          f"settlements on a Wednesday {int((exp.dt.dayofweek == 2).sum())} of {len(exp)}")


if __name__ == "__main__":
    {"download": download, "check": check}[sys.argv[1]]()
