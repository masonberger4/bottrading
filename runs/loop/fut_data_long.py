"""Futures lane, decision D85 (coordinator, 2026-12-03 07:10 UTC): D83 extends to this lane. It may choose on 2010-15
plus 2019-22; 2016-18 and 2023-26 stay sealed and the look budget is unchanged.

Free HistData 1-minute bars of the US index CFDs: SPXUSD (S&P 500), NSXUSD (Nasdaq 100) and UDXUSD (the DOLLAR index,
not the Dow: HistData has no Dow series, so YM has no early counterpart). Bid quotes, no volume. These are CFD quotes,
NOT futures: no roll, a price near the cash index (below the future by the carry), a broker's own session and spread.

    python3 runs/loop/fut_data_long.py download   # 2010-15 for the three symbols; 2019-22 of SPX / NSX for `compare` only
    python3 runs/loop/fut_data_long.py build      # OUT/<SYM>_1min_hd.parquet (2010-15) and OUT/overlap/<SYM>_1min_hd.parquet (2019-22)
    python3 runs/loop/fut_data_long.py clock      # session edges by year, winter against summer (is the stamp New York time?)
    python3 runs/loop/fut_data_long.py compare    # CFD against our ES / NQ futures bars on 2019-22: is the CFD a usable stand-in?

2016-18 and 2023 on are never downloaded here; `load_choose` refuses them.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import xmkt_data as XD  # noqa: E402

OUT = Path("/mnt/project-files/mentorship/data/histdata_index_2010_15")
OVER = OUT / "overlap"
RAW = Path("/home/user/idx_raw")
EARLY = range(2010, 2016)
LATE = range(2019, 2023)
SYMS = ["SPXUSD", "NSXUSD", "UDXUSD"]
FUT = {"SPXUSD": "ES", "NSXUSD": "NQ"}
assert max(EARLY) <= 2015 and min(LATE) >= 2019 and max(LATE) <= 2022, "2016-18 and 2023-26 stay sealed"

COST_MULT_EARLY = 2.0   # ASSUMPTION, fixed 2026-12-03 before any score: a 2010-15 round trip costs twice the futures bp cost


def download() -> None:
    XD.OUT, XD.RAW, XD.YEARS, XD.SYMS = OUT, RAW, EARLY, SYMS
    XD.download(RAW)
    XD.YEARS, XD.SYMS = LATE, list(FUT)
    XD.download(RAW)


def build() -> None:
    XD.OUT, XD.RAW, XD.YEARS, XD.SYMS = OUT, RAW, EARLY, SYMS
    XD.build(RAW)
    XD.OUT, XD.YEARS, XD.SYMS = OVER, LATE, list(FUT)
    XD.build(RAW)


def load(sym: str) -> pd.DataFrame:
    """2010-15 CFD bars, New York time."""
    df = pd.read_parquet(OUT / f"{sym}_1min_hd.parquet")
    assert df.index.year.max() <= 2015, "sealed years loaded"
    return df


def load_overlap(sym: str) -> pd.DataFrame:
    """2019-22 CFD bars: for `compare` only. Rules on 2019-22 are scored on the futures bars, never on these."""
    df = pd.read_parquet(OVER / f"{sym}_1min_hd.parquet")
    y = df.index.year
    assert y.min() >= 2019 and y.max() <= 2022, "sealed years loaded"
    return df


def in_choose(dates) -> np.ndarray:
    d = pd.DatetimeIndex(dates)
    return ((d.year >= 2010) & (d.year <= 2015)) | ((d.year >= 2019) & (d.year <= 2022))


def _edges(df: pd.DataFrame) -> list[str]:
    """By year, winter (Dec-Feb) / summer (Jun-Aug): median first and last bar of Tue-Thu and the start of the longest gap."""
    idx = df.index
    out = []
    for y in sorted(set(idx.year)):
        row = [str(y)]
        for months in ((12, 1, 2), (6, 7, 8)):
            i = idx[(idx.year == y) & idx.month.isin(months) & idx.dayofweek.isin([1, 2, 3])]
            if len(i) == 0:
                row.append("-")
                continue
            s = pd.Series(i.hour * 60 + i.minute, index=i.tz_localize(None).normalize())
            gap_start = []
            for _, v in s.groupby(level=0):
                a = v.to_numpy()
                if len(a) > 2:
                    k = int(np.argmax(np.diff(a)))
                    gap_start.append((a[k], a[k + 1]))
            g0 = int(np.median([g[0] for g in gap_start]))
            g1 = int(np.median([g[1] for g in gap_start]))
            n = int(s.groupby(level=0).size().median())
            row.append(f"bars {n}, break {g0 // 60:02d}:{g0 % 60:02d}->{g1 // 60:02d}:{g1 % 60:02d}")
        out.append(" | ".join(row))
    return out


def clock() -> None:
    for sym in SYMS:
        print(sym, "2010-15  (year | winter | summer)")
        for line in _edges(load(sym)):
            print("   ", line)
        if sym in FUT:
            print(sym, "2019-22")
            for line in _edges(load_overlap(sym)):
                print("   ", line)


def compare() -> None:
    """CFD against the futures bars, 2019-22, regular session 09:30-15:59 New York. No rule return is computed."""
    import events as E
    for sym, fut in FUT.items():
        c = load_overlap(sym)
        f = E.load(fut)
        f = f[(f.index >= pd.Timestamp("2019-01-01", tz=f.index.tz)) & (f.index < pd.Timestamp("2023-01-01", tz=f.index.tz))]
        f.index = f.index.tz_convert("America/New_York")

        def rth(df):
            mod = df.index.hour * 60 + df.index.minute
            return df[(mod >= 570) & (mod <= 959)]
        c, f = rth(c), rth(f)
        both = c.index.intersection(f.index)
        print(f"{sym} vs {fut}: CFD RTH bars {len(c)}, futures {len(f)}, shared {len(both)} ({len(both) / len(f):.1%} of futures)")
        cc, ff = c.loc[both], f.loc[both]
        basis = (cc["close"] / ff["close"] - 1) * 1e4
        print(f"   basis CFD/future - 1, bp: median {basis.median():.1f}, 5%..95% {basis.quantile(.05):.1f}..{basis.quantile(.95):.1f}")
        for lag in (-1, 0, 1):
            # 1m return correlation with the CFD stamp shifted by `lag` minutes (a clock check on the minute scale)
            r1 = np.log(cc["close"]).diff()
            r2 = np.log(ff["close"]).diff().shift(lag)
            ok = r1.notna() & r2.notna() & (r1.abs() < 0.01) & (r2.abs() < 0.01)
            print(f"   1m return correlation, futures shifted {lag:+d} min: {np.corrcoef(r1[ok], r2[ok])[0, 1]:.3f}")
        for hours in (-1, 1):
            cs = c.copy()
            cs.index = cs.index + pd.Timedelta(hours=hours)
            b2 = cs.index.intersection(f.index)
            r1 = np.log(cs.loc[b2, "close"]).diff()
            r2 = np.log(f.loc[b2, "close"]).diff()
            ok = r1.notna() & r2.notna() & (r1.abs() < 0.01) & (r2.abs() < 0.01)
            print(f"   CFD stamps moved {hours:+d} h: 1m return correlation {np.corrcoef(r1[ok], r2[ok])[0, 1]:.3f}")
        d_c, d_f = cc.index.tz_localize(None).normalize(), ff.index.tz_localize(None).normalize()
        gc, gf = cc.groupby(d_c), ff.groupby(d_f)
        day = pd.DataFrame({"c_hi": gc["high"].max(), "c_lo": gc["low"].min(), "c_cl": gc["close"].last(), "c_op": gc["open"].first(),
                            "f_hi": gf["high"].max(), "f_lo": gf["low"].min(), "f_cl": gf["close"].last(), "f_op": gf["open"].first(),
                            "n": gc["close"].count()})
        day = day[day["n"] >= 370]
        rng = ((day["c_hi"] - day["c_lo"]) / day["c_cl"]) / ((day["f_hi"] - day["f_lo"]) / day["f_cl"])
        r_c, r_f = day["c_cl"] / day["c_op"] - 1, day["f_cl"] / day["f_op"] - 1
        ibs_c = (day["c_cl"] - day["c_lo"]) / (day["c_hi"] - day["c_lo"])
        ibs_f = (day["f_cl"] - day["f_lo"]) / (day["f_hi"] - day["f_lo"])
        cc_c, cc_f = day["c_cl"].pct_change(), day["f_cl"].pct_change()
        print(f"   days {len(day)}: session range ratio CFD/future median {rng.median():.3f} (5%..95% {rng.quantile(.05):.3f}..{rng.quantile(.95):.3f})")
        print(f"   open-to-close return: correlation {r_c.corr(r_f):.4f}, mean abs difference {((r_c - r_f).abs().mean() * 1e4):.2f} bp")
        print(f"   close-to-close return: correlation {cc_c.corr(cc_f):.4f}, mean abs difference {((cc_c - cc_f).abs().mean() * 1e4):.2f} bp")
        print(f"   IBS: correlation {ibs_c.corr(ibs_f):.4f}; same side of 0.20 on {((ibs_c < .2) == (ibs_f < .2)).mean():.1%} of days, of 0.80 on {((ibs_c > .8) == (ibs_f > .8)).mean():.1%}")
        # 15-minute bars: same bar high / low within 1 bp?
        def m15(df):
            return df.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
        a, b = m15(cc), m15(ff)
        k = a.index.intersection(b.index)
        up_c, up_f = a.loc[k, "close"] > a.loc[k, "open"], b.loc[k, "close"] > b.loc[k, "open"]
        rr = ((a.loc[k, "high"] - a.loc[k, "low"]) / a.loc[k, "close"]) / ((b.loc[k, "high"] - b.loc[k, "low"]) / b.loc[k, "close"]).replace(0, np.nan)
        print(f"   15m bars {len(k)}: same candle colour {(up_c == up_f).mean():.1%}; range ratio median {rr.median():.3f}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "download"
    {"download": download, "build": build, "clock": clock, "compare": compare}[cmd]()
