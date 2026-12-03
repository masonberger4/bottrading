"""Improvement loop, cross-market check (design log D48): H0188's situation, "the previous day's low / high was taken,
trade back to the other side of the previous day's range", on markets other than ES / NQ / YM.

    python3 runs/loop/xmkt.py                  # every market in xmkt_data.SYMS, about a minute each; prints counts only
    python3 runs/loop/xmkt.py ES NQ YM         # the same code on the futures files (code check against table `pdrange`)

The rule is `pdrange.py`'s `chk` event, unchanged: since the session start price has traded beyond the previous day's
low (high) without having opened beyond it, and the previous day's high (low) is 0.5 to 6 R from the entry. Entries at the
open of every half-hour bar 02:00-15:30 New York while that holds; `first` = 1 for the first of the day and side.
Stop 1 R away, target the other side of the previous day's range, flat at the 15:59 bar. `chk_pl` = the placebo with the
day BEFORE the previous day. ctrl = 1 is the mirrored trade (same entry, opposite side, same stop and R target).

Two stop sizes (`stopv`):
- fix: 0.20% of price, the literal ES rule.
- vol: K_VOL times the market's mean daily range (high - low over close) of the 20 sessions before, so the stop is the
  same share of a normal day as 0.20% is on ES / NQ / YM. K_VOL is fixed from the futures files' 2019-22 ranges alone.
Other markets: the session starts 17:00 New York (the FX / CFD rollover; the futures use 18:00), and a previous day
with fewer than half the market's usual bars (a holiday) is not used as a level.
Costs: COST_PCT of price per round trip, as R of the stop (column `cost`). HistData prices are bid quotes.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import xmkt_data as XD  # noqa: E402

OUT = E.OUT.parent / "xmkt"
RR_MIN, RR_MAX, FIX = 0.5, 6.0, 0.0020
K_VOL = 0.1528              # 0.20% / 1.3086% = the pooled median over ES, NQ, YM of the 20-session mean daily range in 2019-22 (`--kvol`)
FUT = ("ES", "NQ", "YM")
# round-trip cost in % of price, written before any score: about one tick of the matching future plus fees, rounded up
COST_PCT = {"EURUSD": 0.008, "GBPUSD": 0.008, "USDJPY": 0.008, "AUDUSD": 0.010, "USDCAD": 0.010, "USDCHF": 0.010, "NZDUSD": 0.015,
            "XAUUSD": 0.010, "XAGUSD": 0.035, "WTIUSD": 0.025, "BCOUSD": 0.030,
            "GRXEUR": 0.008, "UKXGBP": 0.012, "JPXJPY": 0.025, "FRXEUR": 0.012, "HKXHKD": 0.010, "AUXAUD": 0.020, "ETXEUR": 0.030}
GROUP = {s: g for g, ss in XD.GROUPS.items() for s in ss}
COLS = ["zid", "ctrl", "type", "stopv", "dir", "ts", "date", "mod", "entry", "stop_pct", "rr", "r", "cost", "first"]


def load(sym: str) -> pd.DataFrame:
    return E.load(sym) if sym in FUT else pd.read_parquet(XD.OUT / f"{sym}_1min_hd.parquet")


def sessions(idx: pd.DatetimeIndex, start_hour: int) -> np.ndarray:
    return (idx + pd.Timedelta(hours=24 - start_hour)).tz_localize(None).normalize().values.astype("datetime64[D]")


def daily_range(sym: str):
    """Per session: (dates, range % of close, bar count)."""
    df1 = load(sym)
    td = sessions(df1.index, 18 if sym in FUT else 17)
    g = df1.groupby(td)
    return g["high"].max(), g["low"].min(), g["close"].last(), g.size()


def kvol() -> float:
    meds = []
    for s in FUT:
        hi, lo, cl, _ = daily_range(s)
        v = ((hi - lo) / cl * 100).rolling(20).mean().shift(1)
        meds.append(v[(v.index >= np.datetime64("2019-01-01")) & (v.index <= np.datetime64("2022-12-31"))])
    m = float(pd.concat(meds).median())
    print(f"pooled median 20-session mean daily range 2019-22: {m:.4f}%  ->  K_VOL = {0.20 / m:.4f}")
    return 0.20 / m


def build(sym: str) -> pd.DataFrame:
    t0 = time.time()
    fut = sym in FUT
    df1 = load(sym)
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    td = sessions(idx, 18 if fut else 17)
    n1 = len(idx)
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(n1), -1)).groupby(cal).transform("max").to_numpy()
    cost_pct = (2 * E.SIDE_USD / E.PT_USD[sym]) if fut else None            # futures: points; others: % of price
    days, starts = np.unique(td, return_index=True)
    ends = np.append(starts[1:], n1)
    nbar = ends - starts
    ok_day = np.ones(len(days), bool) if fut else nbar >= 0.5 * np.median(nbar)
    rng = np.array([(h[a:b].max() - l[a:b].min()) / c[b - 1] for a, b in zip(starts, ends)])
    vol20 = pd.Series(np.where(ok_day, rng, np.nan)).rolling(20, min_periods=10).mean().shift(1).to_numpy()
    rows, zid = [], 0

    def emit(typ, e, d, entry, target, first, j):
        nonlocal zid
        fl = int(flat_of_day[e])
        if fl <= e:
            return False
        done = False
        for sv, pct in (("fix", FIX), ("vol", K_VOL * vol20[j])):
            if not pct == pct:
                continue
            risk = pct * entry
            rr = (target - entry) * d / risk
            if not (RR_MIN <= rr <= RR_MAX):
                continue
            zid += 1
            cost = (cost_pct / risk) if fut else (COST_PCT[sym] / 100 / pct)
            for ctrl, dd in ((0, d), (1, -d)):
                r = E.simulate(h, l, c, e, fl, entry, entry - dd * risk, dd, rr=rr)[0]
                rows.append((zid, ctrl, typ, sv, dd, idx[e], td[e], int(mod[e]), entry, pct * 100, rr, r, cost, first[sv]))
            first[sv] = 0
            done = True
        return done

    for j in range(2, len(days)):
        a, b = int(starts[j]), int(ends[j])
        for tag, p in (("", j - 1), ("_pl", j - 2)):
            if not ok_day[p]:
                continue
            pa, pb_ = int(starts[p]), int(ends[p])
            hi_lv, lo_lv = h[pa:pb_].max(), l[pa:pb_].min()
            for d, level, target in ((1, lo_lv, hi_lv), (-1, hi_lv, lo_lv)):
                thru = (l[a:b] < level) if d > 0 else (h[a:b] > level)
                if not thru.any() or (o[a] - level) * d <= 0:
                    continue
                s = a + int(np.argmax(thru))
                first = {"fix": 1, "vol": 1}
                for e in range(s + 1, b):
                    if mod[e] % 30 == 0 and E.T_OPEN <= mod[e] <= E.T_LAST:
                        emit("chk" + tag, e, d, o[e], target, first, j)
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev.insert(1, "group", "fut" if fut else GROUP[sym])
    ev["date"] = pd.to_datetime(ev["date"])
    real = ev[(ev["ctrl"] == 0) & (ev["type"] == "chk")]
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; sessions {len(days)} ({int(ok_day.sum())} usable); real chk rows by stop:",
          real.groupby("stopv").size().to_dict(), "days with a trade:", real.groupby("stopv")["date"].nunique().to_dict(),
          "median stop %:", real.groupby("stopv")["stop_pct"].median().round(3).to_dict(), flush=True)
    return ev


if __name__ == "__main__":
    if "--kvol" in sys.argv:
        kvol()
        sys.exit()
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or XD.SYMS):
        if s not in FUT and not (XD.OUT / f"{s}_1min_hd.parquet").exists():
            print(s, "no data file, skipped", flush=True)
            continue
        build(s).to_parquet(OUT / f"events_{s}.parquet")
