"""Futures lane, cycle 64 (D88, coordinator's ruling 2026-12-03 08:28 UTC): THE LOADER for the longer choosing period on
true futures, and the fixed-roll build of the ES / NQ / YM 1-minute bars of 2010-09 to 2015 bought from Databento
(GLBX.MDP3 ohlcv-1m, <S>.v.0 plus the next contract's bars 14 days before each quarterly expiry).

Periods (D88):
  CHOOSE  2010-09-01 .. 2013-12-31  and  2019-01-01 .. 2022-12-31   (pooled; a primary must be positive in each alone)
  SEALED  2014-01-01 .. 2018-12-31  and  2023-01-01 on              (2014-15 is a check period: one shared look with
                                                                     2016-18, rule written first, coordinator's approval)

Every later module of this lane loads bars through `load` / `load_full`. They return bars of the CHOOSE years only and
raise `Sealed` for anything else. There is NO function here that returns, writes or prints a bar of a sealed year.

    python3 runs/loop/fut_hist.py build     # OUT/<S>_1min_fr_2010-09_2013.parquet, CHOOSE years only; prints counts and roll dates
    python3 runs/loop/fut_hist.py check     # data-quality checks on the built files (counts, clock, volume; prices only as quality)

Build = runs/roll_fix_2026-11-10/build.py's rule on the new files: every roll is at 18:00 New York on the CME roll date,
the Thursday 8 days before the third-Friday expiry (the session dated expiry-7 onward trades the next contract; a calendar
rule, no lookahead). Difference back-adjusted with `adjust_last_common` (the two contracts' closes of the last minute
before the roll in which both traded: databento_extra.adjust_same_bar without its open-minus-close fallback across the
break), then joined to the engine's file, which starts 2016-01-03 on the March 2016 contract: the
engine's adjustment at its first bar (one number per market, read from the meta file's first row, not a price bar) is
added to every bar, so the December 2015 segment (the same contract) continues into the engine's January 2016 bars.

The chain needs the six 2014 and 2015 rolls to carry the offsets back to 2010-13. `_chain` is the ONLY function that
holds bars of 2014-15 in memory. It returns the CHOOSE-year bars and a `quality` dict that for 2014-15 holds bar counts,
session counts, roll dates and yes / no quality flags only. Nothing of 2014-15 is written to disk.

Prices: `open/high/low/close` are BACK-ADJUSTED (the engine's convention). `adj` is the adjustment, so the TRADED price
is `close - adj` (`traded`). From cycle 64 on R, bp and costs are of the TRADED price (reviewer part 8, condition 3).
"""
from __future__ import annotations

import datetime as dt
import glob
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

NY = "America/New_York"
SRC = Path("/mnt/project-files/mentorship/data/databento")
ENGINE = Path("/mnt/project-files/mentorship/data/fixed_roll_2026-11-10")
OUT = Path("/mnt/project-files/mentorship/data/fixed_roll_2010_13")
SYMS = ("ES", "NQ", "YM")
PT_USD = {"ES": 50.0, "NQ": 20.0, "YM": 5.0}
SIDE_USD = 5.0

CHOOSE = {"early": ("2010-09-01", "2014-01-01"), "late": ("2019-01-01", "2023-01-01")}   # [start, end) New York time
SEALED_TEXT = "2014-01-01 to 2018-12-31 and 2023 onward are sealed (D88)"


class Sealed(Exception):
    """A bar, a date or a period outside the CHOOSE years was asked for."""


def _ts(s: str) -> pd.Timestamp:
    return pd.Timestamp(s, tz=NY)


def in_choose(idx) -> np.ndarray:
    """True for timestamps (or dates) inside a CHOOSE period."""
    d = pd.DatetimeIndex(idx)
    d = d.tz_localize(NY) if d.tz is None else d.tz_convert(NY)
    ok = np.zeros(len(d), dtype=bool)
    for a, z in CHOOSE.values():
        ok |= (d >= _ts(a)) & (d < _ts(z))
    return ok


def guard(df: pd.DataFrame) -> pd.DataFrame:
    """Raise unless every row of `df` is inside the CHOOSE years. Every loader ends with it."""
    if len(df) and not in_choose(df.index).all():
        raise Sealed(SEALED_TEXT)
    return df


def periods(period: str = "both") -> list[tuple[str, str]]:
    if period == "both":
        return [CHOOSE["early"], CHOOSE["late"]]
    if period in CHOOSE:
        return [CHOOSE[period]]
    raise Sealed(f"unknown period {period!r}: only 'early', 'late' or 'both'; {SEALED_TEXT}")


def _early_path(sym: str) -> Path:
    return OUT / f"{sym}_1min_fr_2010-09_2013.parquet"


def load_full(sym: str, period: str = "both") -> pd.DataFrame:
    """CHOOSE-year 1-minute bars, New York time: back-adjusted open / high / low / close, volume, adj, instrument_id, roll."""
    if sym not in SYMS:
        raise Sealed(f"unknown market {sym!r}")
    parts = []
    for a, z in periods(period):
        flt = [("ts_event", ">=", _ts(a)), ("ts_event", "<", _ts(z))]
        if (a, z) == CHOOSE["early"]:
            df = pd.read_parquet(_early_path(sym), filters=flt)
        else:
            df = pd.read_parquet(ENGINE / f"{sym}_1min_db.parquet", filters=flt)
            m = pd.read_parquet(ENGINE / f"{sym}_1min_dbmeta.parquet", filters=flt)
            assert df.index.equals(m.index), "engine bars and meta differ"
            df = df.join(m)
        parts.append(df[["open", "high", "low", "close", "volume", "adj", "instrument_id", "roll"]])
    out = pd.concat(parts)
    assert out.index.is_monotonic_increasing and out.index.is_unique
    return guard(out)


def load(sym: str, period: str = "both") -> pd.DataFrame:
    """The engine's layout (`events.load`): back-adjusted open / high / low / close of the CHOOSE years."""
    return load_full(sym, period)[["open", "high", "low", "close"]]


def traded(df: pd.DataFrame) -> pd.DataFrame:
    """Traded (unadjusted) prices from a `load_full` frame."""
    out = df[["open", "high", "low", "close"]].sub(df["adj"], axis=0)
    out["volume"] = df["volume"]
    return guard(out)


def cost_bp(sym: str, traded_price) -> np.ndarray:
    """Round-trip cost in bp of the traded price on that date: 2 x $5 / (point value x traded price)."""
    return 2 * SIDE_USD / (PT_USD[sym] * np.asarray(traded_price, dtype=float)) * 1e4


# ---------------------------------------------------------------------------------------------------------------------
# roll calendar (runs/roll_fix_2026-11-10/build.py)

MC = {"H": 3, "M": 6, "U": 9, "Z": 12}


def third_fri(y: int, m: int) -> dt.date:
    d = dt.date(y, m, 15)
    return d + dt.timedelta((4 - d.weekday()) % 7)


EXP = [third_fri(y, m) for y in range(2010, 2017) for m in (3, 6, 9, 12)]


def session_date(idx: pd.DatetimeIndex) -> pd.Index:
    """CME trading date: bars from 18:00 New York belong to the next date."""
    return pd.Index((idx.tz_convert(NY) + pd.Timedelta(hours=6)).date)


def target(sd) -> list[dt.date]:
    """Session date -> expiry of the contract held: the expiring one until the session dated expiry-7 (a Friday, opening
    Thursday 18:00) starts."""
    return [next(e for e in EXP if d <= e - dt.timedelta(8)) for d in sd]


def sym_exp(sym: str, year: int) -> dt.date:
    """'ESZ0' + the bar's year -> the contract's expiry (the first matching year at or after the bar's year)."""
    m = re.fullmatch(r"[A-Z]{2}([HMUZ])(\d)", sym)
    assert m, sym
    code, yy = m.group(1), int(m.group(2))
    y = next(y for y in range(year - 1, year + 11) if y % 10 == yy and third_fri(y, MC[code]) >= dt.date(year, 1, 1))
    return third_fri(y, MC[code])


def roll_times() -> list[pd.Timestamp]:
    """The 22 roll times of 2010-09 .. 2015-12: 18:00 New York on the Thursday 8 days before each expiry."""
    return [pd.Timestamp(e - dt.timedelta(8), tz=NY) + pd.Timedelta(hours=18) for e in EXP
            if dt.date(2010, 9, 1) <= e <= dt.date(2015, 12, 31)]


# ---------------------------------------------------------------------------------------------------------------------
# the chain: the only code that touches 2014-15 bars

def adjust_last_common(df: pd.DataFrame, pool: pd.DataFrame, look: int = 60) -> pd.DataFrame:
    """Difference back-adjust at each roll by (new contract's close - old contract's close) in the LAST minute before
    the roll in which BOTH contracts have a bar, looking back at most `look` bars of the old contract. Where that minute is
    the old contract's last bar this is databento_extra.adjust_same_bar (the engine's 2016-26 build). It differs only
    where that function falls back to the new contract's first open minus the old contract's last close, which puts the
    price move of the break between them (45 minutes, or days where the vendor has a hole, as at the June 2014 roll of
    ES and NQ) into the offset. Falls back to that only when no minute of the last `look` has both. Adds `roll`, `adj`,
    `adj_lag` (bars back from the old contract's last bar; -1 = fallback) on the roll bars."""
    df = df.copy()
    roll = df.instrument_id.ne(df.instrument_id.shift()) & df.instrument_id.shift().notna()
    adj = pd.Series(0.0, index=df.index)
    lag = pd.Series(np.nan, index=df.index)
    by = pool.set_index([pool.index, pool.instrument_id.values]).close
    by = by[~by.index.duplicated(keep="last")]
    for t in df.index[roll.values]:
        k = df.index.get_loc(t)
        new, jump, used = df.instrument_id.iloc[k], None, -1
        for back in range(1, look + 1):
            if k - back < 0 or df.instrument_id.iloc[k - back] != df.instrument_id.iloc[k - 1]:
                break
            v = by.get((df.index[k - back], new))
            if v is not None and not pd.isna(v):
                jump, used = float(v) - float(df.close.iloc[k - back]), back - 1
                break
        if jump is None:
            jump = float(df.open.iloc[k] - df.close.iloc[k - 1])
        adj.iloc[:k] += jump
        lag.loc[t] = used
    for c in ("open", "high", "low", "close"):
        df[c] = df[c] + adj
    df["roll"], df["adj"], df["adj_lag"] = roll, adj, lag
    return df


COLS = ["open", "high", "low", "close", "volume", "instrument_id", "exp"]
# The one roll that is not in the session dated expiry-7: the vendor has no ES / NQ bars at all for the sessions dated
# 2014-06-12 and 2014-06-13 (its warned days), so the first bar on the September contract is in the session of 06-16.
# {market: {expected session: session the roll bar is in}}. Any other roll off the calendar stops the build.
ROLL_EXCEPTIONS = {"ES": {"2014-06-13": "2014-06-16"}, "NQ": {"2014-06-13": "2014-06-16"}, "YM": {}}
DEGRADED = ("2014-06-11", "2014-06-12", "2014-06-13")           # Databento's warning (its list was cut short)


def _read_dbn(path) -> pd.DataFrame:
    import databento as db
    df = db.DBNStore.from_file(str(path)).to_df()
    return df[~df.index.duplicated(keep="last")].sort_index()


def _session_counts(df: pd.DataFrame) -> pd.DataFrame:
    """Per session date: bars, regular-session bars (09:30-16:14), first and last minute of the New York day. Counts only."""
    t = df.index.tz_convert(NY)
    mod = np.asarray(t.hour * 60 + t.minute)
    sd = np.asarray(session_date(df.index))
    rth = (mod >= 570) & (mod < 975)
    g = pd.DataFrame({"sd": sd, "rth": rth, "one": 1})
    out = g.groupby("sd").agg(bars=("one", "sum"), rth_bars=("rth", "sum"))
    out["rth_vol"] = pd.Series(np.where(rth, df["volume"].to_numpy(), 0), index=sd).groupby(level=0).sum()
    return out


def _chain(sym: str) -> tuple[pd.DataFrame, dict]:
    """Build the fixed-roll back-adjusted series of 2010-09 .. 2015 and return (CHOOSE-year bars, quality).

    `quality` for 2014-15: bar and session counts, roll dates, yes / no flags. No price, return or spread of those years
    leaves this function."""
    v0 = _read_dbn(SRC / "fut_2010-15" / f"{sym}_ohlcv1m_2010-09_2015.dbn.zst")
    run = v0.instrument_id.ne(v0.instrument_id.shift()).cumsum()
    last = pd.Series(np.asarray(session_date(v0.index)), index=v0.index).groupby(run.values).max()
    v0["exp"] = run.map({k: next(e for e in EXP if e >= v) for k, v in last.items()}).values
    files = sorted(glob.glob(str(SRC / "roll_next_2010-15" / f"{sym}*.dbn.zst")))
    assert len(files) == 22, (sym, len(files))
    nx = []
    for f in files:
        d = _read_dbn(f)
        key = pd.Series(list(zip(d.symbol.astype(str), d.index.year)))
        d["exp"] = key.map({k: sym_exp(*k) for k in set(key)}).values
        nx.append(d)
    nxt = pd.concat(nx)
    pool = pd.concat([v0[COLS], nxt[COLS]])
    pool.index = pd.DatetimeIndex(pool.index).tz_convert(NY)
    pool = pool[~pool.set_index("instrument_id", append=True).index.duplicated(keep="first")].sort_index()
    # the v.0 tag is by run of instrument_id: a flip-flop run would give one contract two expiries
    assert pool.groupby("instrument_id")["exp"].nunique().max() == 1, f"{sym}: an instrument_id carries two expiries"
    assert pool.groupby("exp")["instrument_id"].nunique().max() == 1, f"{sym}: an expiry carries two instrument_ids"
    sd = session_date(pool.index)
    us = sd.unique()
    want = sd.map(dict(zip(us, target(us))))
    out = pool[pool.exp.values == np.asarray(want)]
    assert out.index.is_unique and out.index.is_monotonic_increasing
    df = adjust_last_common(out[["open", "high", "low", "close", "volume", "instrument_id"]], pool)

    # join to the engine's January 2016 start: its first bar is on the March 2016 contract, the same one this series ends on
    import pyarrow.parquet as pq
    first = pq.ParquetFile(ENGINE / f"{sym}_1min_dbmeta.parquet").read_row_group(0).slice(0, 1).to_pandas()
    adj0, iid0 = float(first["adj"].iloc[0]), int(first["instrument_id"].iloc[0])
    assert first.index[0] >= _ts("2016-01-03") and first.index[0] < _ts("2016-01-05")
    for c in ("open", "high", "low", "close", "adj"):
        df[c] = df[c] + adj0
    q: dict = {"sym": sym, "engine_adj_2016_start": adj0, "engine_first_contract": iid0,
               "last_contract_here": int(df.instrument_id.iloc[-1]), "same_contract_at_join": int(df.instrument_id.iloc[-1]) == iid0}

    # quality: counts, roll dates and flags (all years); prices only inside flags
    rolls = df.index[df.roll.values]
    q["rolls"] = [str(t) for t in rolls]
    q["rolls_expected"] = [str(t) for t in roll_times()]
    # a roll is on the calendar when its first bar belongs to the session dated expiry-7 (the first bar can be 18:01 or 18:02)
    q["roll_sessions"] = [str(d) for d in session_date(rolls)]
    q["roll_sessions_expected"] = [str((t + pd.Timedelta(hours=6)).date()) for t in roll_times()]
    assert q["same_contract_at_join"], f"{sym}: the series does not end on the engine's first contract"
    assert len(rolls) == len(roll_times()) == 22, f"{sym}: {len(rolls)} rolls"
    off = {b: a for a, b in zip(q["roll_sessions"], q["roll_sessions_expected"]) if a != b}
    assert off == ROLL_EXCEPTIONS[sym], f"{sym}: rolls off the calendar {off}"
    assert all(b >= "2014-01-01" for b in off), f"{sym}: a CHOOSE-year roll is off the calendar {off}"
    q["contracts"] = int(df.instrument_id.nunique())
    q["bars_by_year"] = df.groupby(df.index.year).size().to_dict()
    q["v0_bars"], q["next_bars"], q["series_bars"] = len(v0), len(nxt), len(df)
    sc = _session_counts(df)
    sc.index = pd.to_datetime(sc.index)
    sc = sc[sc.index.dayofweek < 5]
    q["sessions_by_year"] = sc.groupby(sc.index.year).size().to_dict()
    q["median_bars_per_session_by_year"] = sc.groupby(sc.index.year)["bars"].median().to_dict()
    q["median_rth_bars_by_year"] = sc.groupby(sc.index.year)["rth_bars"].median().to_dict()
    full = sc[sc.rth_bars >= 300]
    q["sessions_under_300_rth_bars_by_year"] = (sc.rth_bars < 300).groupby(sc.index.year).sum().to_dict()
    # each roll: was the same-minute spread there (no fallback), is the offset within 2 ticks of the last hour's median
    # spread, and the regular-session volume of the last session before / first session after the roll against normal
    tick = 1.0 if sym == "YM" else 0.25
    by = pool.set_index([pool.index, pool.instrument_id.values]).close
    by = by[~by.index.duplicated(keep="last")]
    rq = []
    for t in rolls:
        k = df.index.get_loc(t)
        t0, new, old = df.index[k - 1], df.instrument_id.iloc[k], df.instrument_id.iloc[k - 1]
        same_bar = (t0, new) in by.index
        hour = df.index[max(0, k - 60):k]
        sp = [by.get((x, new)) - by.get((x, old)) for x in hour if (x, new) in by.index and (x, old) in by.index]
        used = float(df.adj.iloc[k - 1] - df.adj.iloc[k])
        off = abs(used - float(np.median(sp))) / tick if sp else np.nan
        d_roll = (t + pd.Timedelta(hours=6)).normalize().tz_localize(None)
        before, after = full[full.index < d_roll], full[full.index >= d_roll]
        norm = before["rth_vol"].iloc[-21:-1].median() if len(before) > 21 else np.nan
        rec = {"roll": str(t), "weekday": t.day_name(), "same_bar_spread": bool(same_bar), "offset_from_bars_back": int(df.adj_lag.iloc[k]),
               "minutes_with_both_in_last_hour": len(sp), "offset_within_2_ticks_of_hour_median": bool(off <= 2) if sp else False,
               "last_session_before_rth_vol_ratio": round(float(before["rth_vol"].iloc[-1] / norm), 2) if len(before) > 21 else None,
               "first_session_after_rth_vol_ratio": round(float(after["rth_vol"].iloc[0] / norm), 2) if len(before) > 21 and len(after) else None}
        # share of the two contracts' regular-session volume that the held (expiring) contract had in the last session before the roll
        d0 = session_date(df.index[k - 1:k])[0]
        w = pool[(pool.index > t - pd.Timedelta(hours=30)) & (pool.index < t)]
        w = w[np.asarray(session_date(w.index)) == d0]
        wm = np.asarray(w.index.hour * 60 + w.index.minute)
        w = w[(wm >= 570) & (wm < 975)]
        vo, vn = float(w.volume[w.instrument_id.values == old].sum()), float(w.volume[w.instrument_id.values == new].sum())
        rec["held_share_of_volume_last_session_before"] = round(vo / (vo + vn), 2) if vo + vn else None
        if t < _ts("2014-01-01"):
            rec["offset_minus_hour_median_ticks"] = round(float(off), 2) if sp else None    # CHOOSE years only
        rq.append(rec)
    q["roll_quality"] = rq
    # the degraded days and their neighbours: counts against the year's median (2014 is sealed: counts only)
    near = sc[(sc.index >= "2014-06-02") & (sc.index <= "2014-06-24")]
    q["degraded_2014_06"] = {str(d.date()): {"bars": int(r.bars), "rth_bars": int(r.rth_bars), "warned": str(d.date()) in DEGRADED}
                             for d, r in near.iterrows()}
    # bars a session by source and contract in the pool around the June 2014 roll (counts only): where a session is missing
    src = pd.concat([v0[["exp"]].assign(src="v0"), nxt[["exp"]].assign(src="next")])
    src["sd"] = np.asarray(session_date(src.index))
    w = src[(src.sd >= dt.date(2014, 6, 9)) & (src.sd <= dt.date(2014, 6, 18))]
    q["pool_bars_2014_06"] = {f"{a} {b} exp {c}": int(n) for (a, b, c), n in w.groupby(["sd", "src", "exp"]).size().items()}
    q["session_dates"] = [str(d.date()) for d in sc.index]
    # weekdays with no bar at all: listed for the CHOOSE years, counted for 2014-15
    nobar = pd.bdate_range(sc.index[0], sc.index[-1]).difference(sc.index)
    q["weekdays_without_bars_choose"] = [str(d.date()) for d in nobar if d.year <= 2013]
    q["weekdays_without_bars_2014_15"] = int((nobar.year >= 2014).sum())
    short = sc[(sc.rth_bars < 300) & (sc.index.year <= 2013)]
    q["sessions_under_300_rth_bars_choose"] = {str(d.date()): int(n) for d, n in short["rth_bars"].items()}
    q["median_2014"] = {"bars": float(sc[sc.index.year == 2014]["bars"].median()), "rth_bars": float(sc[sc.index.year == 2014]["rth_bars"].median())}
    q["bad_ohlc_bars_by_year"] = ((df.high < df[["open", "close"]].max(axis=1)) | (df.low > df[["open", "close"]].min(axis=1))
                                  | (df[["open", "high", "low", "close"]].sub(df.adj, axis=0) <= 0).any(axis=1)).groupby(df.index.year).sum().to_dict()

    keep = df[in_choose(df.index)]
    assert keep.index.max() < _ts("2014-01-01")
    return guard(keep[["open", "high", "low", "close", "volume", "adj", "instrument_id", "roll"]].copy()), q


def build() -> None:
    import json
    OUT.mkdir(parents=True, exist_ok=True)
    allq = {}
    for sym in SYMS:
        keep, q = _chain(sym)
        keep.to_parquet(_early_path(sym))
        allq[sym] = q
        print(f"{sym}: wrote {len(keep)} bars {keep.index[0]} -> {keep.index[-1]}; series bars by year {q['bars_by_year']}", flush=True)
        print(f"   v.0 bars {q['v0_bars']}, next-contract bars {q['next_bars']}; rolls {len(q['rolls'])} (expected {len(q['rolls_expected'])}), "
              f"not in the session dated expiry-7: {[a for a, b in zip(q['roll_sessions'], q['roll_sessions_expected']) if a != b]}; contracts {q['contracts']}; same contract at the 2016 join: {q['same_contract_at_join']}")
        for r in q["roll_quality"]:
            print("   ", r)
        print(f"   sessions by year {q['sessions_by_year']}; median bars a session {q['median_bars_per_session_by_year']}; "
              f"median regular-session bars {q['median_rth_bars_by_year']}; sessions under 300 regular bars {q['sessions_under_300_rth_bars_by_year']}")
        print(f"   weekdays with no bar, 2010-13: {q['weekdays_without_bars_choose']}; 2014-15: {q['weekdays_without_bars_2014_15']} (count only)")
        print(f"   sessions under 300 regular bars, 2010-13 (date: regular bars): {q['sessions_under_300_rth_bars_choose']}")
        print(f"   pool bars a session around the June 2014 roll (session source contract: bars): {q['pool_bars_2014_06']}")
        print(f"   bars with an impossible OHLC or a price <= 0, by year: {q['bad_ohlc_bars_by_year']}")
        print(f"   June 2014 (Databento warned 11 / 12 / 13), bars a session; the year's median {q['median_2014']}:")
        for d, r in q["degraded_2014_06"].items():
            print(f"      {d} bars {r['bars']} regular {r['rth_bars']}{'  <- warned' if r['warned'] else ''}")
    every = sorted(set().union(*[set(allq[s]["session_dates"]) for s in SYMS]))
    for sym in SYMS:
        miss = [d for d in every if d not in set(allq[sym]["session_dates"])]
        print(f"{sym}: weekday sessions another market has and this one lacks ({len(miss)}): {miss}")
    (OUT / "build_quality.json").write_text(json.dumps(allq, indent=1, default=str))


def _edges(df: pd.DataFrame) -> list[str]:
    """By year, winter (Dec-Feb) / summer (Jun-Aug), Tue-Thu: bars a day, the longest break and the busiest minute by volume."""
    idx = df.index
    out = []
    for y in sorted(set(idx.year)):
        row = [str(y)]
        for months in ((12, 1, 2), (6, 7, 8)):
            k = (idx.year == y) & idx.month.isin(months) & idx.dayofweek.isin([1, 2, 3])
            i = idx[k]
            if len(i) == 0:
                row.append("-")
                continue
            mod = np.asarray(i.hour * 60 + i.minute)
            s = pd.Series(mod, index=i.tz_localize(None).normalize())
            gaps = []
            for _, v in s.groupby(level=0):
                a = v.to_numpy()
                if len(a) > 2:
                    j = int(np.argmax(np.diff(a)))
                    gaps.append((a[j], a[j + 1]))
            g0, g1 = int(np.median([g[0] for g in gaps])), int(np.median([g[1] for g in gaps]))
            vol = pd.Series(df["volume"].to_numpy()[k], index=mod).groupby(level=0).median()
            top = sorted(int(x) for x in vol.nlargest(3).index)
            n = int(s.groupby(level=0).size().median())
            row.append(f"bars {n}, break {g0 // 60:02d}:{g0 % 60:02d}->{g1 // 60:02d}:{g1 % 60:02d}, busiest minutes "
                       + ", ".join(f"{m // 60:02d}:{m % 60:02d}" for m in top))
        out.append(" | ".join(row))
    return out


def check() -> None:
    """Data quality of what `load_full` returns (CHOOSE years only): the clock by year, the two periods side by side."""
    for sym in SYMS:
        df = load_full(sym)
        print(f"{sym}: bars {len(df)}; by year {df.groupby(df.index.year).size().to_dict()}")
        print("   clock (year | winter | summer):")
        for line in _edges(df):
            print("     ", line)
        mod = np.asarray(df.index.hour * 60 + df.index.minute)
        day = df.index.tz_localize(None).normalize()
        wk = np.asarray(df.index.dayofweek)
        n_days = pd.Series(day[(mod >= 570) & (mod < 960)]).groupby(df.index.year[(mod >= 570) & (mod < 960)]).nunique()
        print("   share of regular-session days with at least one bar in each stretch of the New York day, by year:")
        for name, a, z, days_ok in (("18:00-23:59 (Sun-Thu)", 1080, 1440, (6, 0, 1, 2, 3)), ("00:00-09:29", 0, 570, (0, 1, 2, 3, 4)),
                                    ("09:30-16:14", 570, 975, (0, 1, 2, 3, 4)), ("16:15-16:29", 975, 990, (0, 1, 2, 3, 4)),
                                    ("16:30-16:59", 990, 1020, (0, 1, 2, 3, 4)), ("17:00-17:14", 1020, 1035, (0, 1, 2, 3, 4)),
                                    ("17:15-17:29", 1035, 1050, (0, 1, 2, 3, 4)), ("17:30-17:59", 1050, 1080, (0, 1, 2, 3, 4))):
            k = (mod >= a) & (mod < z) & np.isin(wk, days_ok)
            got = pd.Series(day[k]).groupby(df.index.year[k]).nunique().reindex(n_days.index).fillna(0)
            print(f"      {name}: " + ", ".join(f"{y} {v:.0%}" for y, v in (got / n_days).items()))
        tr = traded(df)
        r = tr["close"].pct_change()
        same = df["instrument_id"].eq(df["instrument_id"].shift())
        gap = pd.Series(df.index, index=df.index).diff() <= pd.Timedelta(minutes=5)
        big = (r.abs() > 0.02) & same & gap
        print(f"   1-minute moves over 2% inside a contract and a 5-minute gap, by year: {big.groupby(df.index.year).sum().to_dict()}")
        ra = df["close"].diff()
        jump = (ra.abs() / tr["close"] > 0.01) & df["roll"]
        print(f"   roll bars with a back-adjusted move over 1%: {int(jump.sum())} of {int(df['roll'].sum())}")
        price = tr["close"].groupby(df.index.year).median().round(0).to_dict()
        cost = pd.Series(cost_bp(sym, tr["close"]), index=df.index).groupby(df.index.year).median().round(2).to_dict()
        print(f"   traded price, yearly median {price}; adjustment, yearly median {df['adj'].groupby(df.index.year).median().round(1).to_dict()}")
        print(f"   round-trip cost in bp of the traded price, yearly median {cost}")
    try:
        load("ES", "2014")
    except Sealed as e:
        print("refusal check: load('ES', '2014') ->", e)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"build": build, "check": check}[cmd]()
