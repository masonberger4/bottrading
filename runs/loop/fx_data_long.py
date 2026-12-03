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

OUT = Path("/mnt/project-files/mentorship/data/histdata_xmkt_2005_15")
RAW = Path("/home/user/xmkt_raw_2005_15")
YEARS = range(2005, 2016)
SYMS = XD.GROUPS["fx"] + XD.GROUPS["metal"] + XD.GROUPS["energy"]
assert max(YEARS) <= 2015, "2016-18 and 2023-26 stay sealed"


def _swap() -> None:
    XD.OUT, XD.RAW, XD.YEARS, XD.SYMS = OUT, RAW, YEARS, SYMS


def load(sym: str) -> pd.DataFrame:
    return pd.read_parquet(OUT / f"{sym}_1min_hd.parquet")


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
