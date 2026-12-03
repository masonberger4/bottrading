"""Profit lane P6: Cboe's free daily histories of its option-strategy benchmark indexes and of the VIX family.

    python3 runs/profit/cboe_idx.py download     # about a minute; prints row counts and dates only
    python3 runs/profit/cboe_idx.py check

Source: https://cdn.cboe.com/api/global/us_indices/daily_prices/<NAME>_History.csv (free, no login; curl needs -L).
Raw files: /mnt/project-files/mentorship/data/cboe_idx/raw/. This is the only module that names that folder.

The strategy indexes are total-return indexes of a rule Cboe publishes (methodology PDFs on cdn.cboe.com). What matters
for a test: the option is deemed SOLD at the volume-weighted TRADED price of 11:30-12:00 New York on the roll day and
settles at the special opening quotation, so the index is not marked at a mid it could not trade at; and every value
before an index's launch date is Cboe's back-calculation (PUT launched 2007, the 2015 family (PUTY, BXMD, CNDR, BFLY,
CMBO, RXM, CLLZ) in 2015 with history from 1986).

`levels` returns every date (SIGNAL INPUT ONLY: a hedge ratio may read a sealed year). `returns` returns daily returns
of CHOOSE dates only and raises on anything else, exactly as `daily_data.returns` does.
"""
from __future__ import annotations

import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daily_data as DD  # noqa: E402

RAW = Path("/mnt/project-files/mentorship/data/cboe_idx/raw")
URL = "https://cdn.cboe.com/api/global/us_indices/daily_prices/{name}_History.csv"
STRATEGY = ("PUT", "PUTY", "WPUT", "BXM", "BXMD", "BXY", "CNDR", "BFLY", "PPUT", "CLLZ", "CMBO", "RXM")
VOL = ("VIX", "VIX3M", "VIX9D", "VIX6M", "VVIX", "SKEW")
OTHER = ("SPX",)
PUT_DAILY_FROM = pd.Timestamp("2007-01-03")       # the PUT file holds seven stray rows before this day; daily after it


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


def download(names=STRATEGY + VOL + OTHER) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for n in names:
        b = _get(URL.format(name=n))
        if not b or not b.startswith(b"DATE"):
            print(f"{n:6s} not served")
            continue
        (RAW / f"{n}.csv").write_bytes(b)
        s = _raw(n)
        print(f"{n:6s} rows {len(s):6d}  {s.index[0].date()} .. {s.index[-1].date()}")       # counts and dates only
        time.sleep(0.3)


def _raw(name: str) -> pd.Series:
    df = pd.read_csv(RAW / f"{name}.csv")
    df.columns = [c.strip().upper() for c in df.columns]
    col = "CLOSE" if "CLOSE" in df.columns else df.columns[1]
    s = pd.Series(pd.to_numeric(df[col], errors="coerce").to_numpy(), index=pd.to_datetime(df["DATE"]), name=name)
    s = s[~s.index.duplicated(keep="last")].sort_index().dropna()
    s = s[s > 0]
    if name == "PUT":
        s = s[s.index >= PUT_DAILY_FROM]
    return s


def levels(names) -> pd.DataFrame:
    """Closing levels of every date: SIGNAL INPUT ONLY."""
    return pd.concat({n: _raw(n) for n in names}, axis=1)


def returns(names) -> pd.DataFrame:
    """Daily returns (close to close, each index on its own dates), CHOOSE dates only."""
    r = pd.concat({n: _raw(n).pct_change() for n in names}, axis=1)
    return DD.guard(r[DD.in_choose(r.index)])


def check() -> None:
    for n in STRATEGY + VOL + OTHER:
        p = RAW / f"{n}.csv"
        if not p.exists():
            print(f"{n:6s} missing")
            continue
        s = _raw(n)
        gaps = int((s.index.to_series().diff().dt.days > 5).sum())
        print(f"{n:6s} rows {len(s):6d}  {s.index[0].date()} .. {s.index[-1].date()}  gaps over 5 days: {gaps}")


if __name__ == "__main__":
    {"download": download, "check": check}[sys.argv[1] if len(sys.argv) > 1 else "check"]()
