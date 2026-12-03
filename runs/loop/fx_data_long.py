"""FX lane, decision D83 (coordinator, 2026-12-03 06:56 UTC): the FX lane chooses on 2005-15 plus 2019-22.

Free HistData 1-minute bars for 2005-2015, the 11 lane markets only, in a SEPARATE folder so the 2016-22 tables that
every earlier row was scored on are never rewritten. 2016-18 and 2023-26 are not downloaded here and stay sealed.

    python3 runs/loop/fx_data_long.py download     # zips to RAW (about 5 seconds a file; a year a market may not exist)
    python3 runs/loop/fx_data_long.py build        # one parquet a symbol in OUT, New York time
    python3 runs/loop/fx_data_long.py clock        # week-end and daily-break minute by year, winter against summer

Reuses xmkt_data's downloader and reader with its module constants swapped (same clock treatment: stamps taken as New
York local time; `clock` re-checks that on these years before anything is scored).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import xmkt_data as XD  # noqa: E402

XD_OLD_OUT = XD.OUT
OUT = Path("/mnt/project-files/mentorship/data/histdata_xmkt_2005_15")
RAW = Path("/home/user/xmkt_raw_2005_15")
YEARS = range(2005, 2016)
SYMS = XD.GROUPS["fx"] + XD.GROUPS["metal"] + XD.GROUPS["energy"]
assert max(YEARS) <= 2015, "2016-18 and 2023-26 stay sealed"


def _swap() -> None:
    XD.OUT, XD.RAW, XD.YEARS, XD.SYMS = OUT, RAW, YEARS, SYMS


def load(sym: str) -> pd.DataFrame:
    return pd.read_parquet(OUT / f"{sym}_1min_hd.parquet")


COST_MULT_EARLY = 2.0   # ASSUMPTION, fixed 2026-12-03 before any score: a 2005-15 round trip costs twice xmkt.COST_PCT


def load_choose(sym: str) -> pd.DataFrame:
    """The FX lane's choosing bars under D83: 2005-15 (this folder) plus 2019-22 (the 2016-22 table, cut on load).
    Refuses to return any bar dated 2016-01-01 to 2018-12-31 or from 2023 on."""
    old = pd.read_parquet(XD_OLD_OUT / f"{sym}_1min_hd.parquet")
    old = old[(old.index >= pd.Timestamp("2019-01-01", tz="America/New_York")) & (old.index < pd.Timestamp("2023-01-01", tz="America/New_York"))]
    df = pd.concat([load(sym), old]).sort_index()
    y = df.index.year
    assert not (((y >= 2016) & (y <= 2018)) | (y >= 2023)).any(), "sealed years loaded"
    return df


def in_choose(dates) -> "pd.Series | object":
    d = pd.DatetimeIndex(dates)
    return ((d.year >= 2005) & (d.year <= 2015)) | ((d.year >= 2019) & (d.year <= 2022))


def cost_bp(sym: str, dates) -> "object":
    """Round-trip cost in bp for each trade date: COST_PCT from 2019, COST_MULT_EARLY times it for 2005-15."""
    import numpy as np
    import xmkt as X
    d = pd.DatetimeIndex(dates)
    return X.COST_PCT[sym] * 100 * np.where(d.year <= 2015, COST_MULT_EARLY, 1.0)


def clock() -> None:
    """Last bar of the week and the longest weekday gap's start, by year and half (winter Dec-Feb, summer Jun-Aug)."""
    for sym in SYMS:
        p = OUT / f"{sym}_1min_hd.parquet"
        if not p.exists():
            continue
        df = pd.read_parquet(p)
        idx = df.index
        out = []
        for y in sorted(set(idx.year)):
            row = [str(y)]
            for months in ((12, 1, 2), (6, 7, 8)):
                i = idx[(idx.year == y) & idx.month.isin(months)]
                fri = i[i.dayofweek == 4]
                if len(fri) == 0:
                    row.append("-")
                    continue
                last = pd.Series(fri.hour * 60 + fri.minute, index=fri.normalize()).groupby(level=0).max().median()
                row.append(f"{int(last) // 60:02d}:{int(last) % 60:02d}")
            out.append("/".join(row))
        print(sym, "Friday's last bar, winter/summer:", "  ".join(out), flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "download"
    _swap()
    {"download": lambda: XD.download(RAW), "build": lambda: XD.build(RAW), "clock": clock}[cmd]()
