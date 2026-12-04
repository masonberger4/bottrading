"""Profit lane O1: build the stocks-in-play opening range breakout of PREREG_O1.md from Alpaca SIP data.

    python3 runs/profit/sip_orb.py open5      # the 09:30 5-minute bar of every name that may be eligible (resumable)
    python3 runs/profit/sip_orb.py picks      # the day's twenty picks (no return is computed here)
    python3 runs/profit/sip_orb.py min1       # 1-minute bars of the picks (resumable)
    python3 runs/profit/sip_orb.py ticks 1    # stage 1: trades and quotes around every trigger, every third day
    python3 runs/profit/sip_orb.py ticks 2    # stage 2: the other days (only if stage 1 is not futile)

Everything here stops at 2021-12-31 (SEAL_FROM): the loaders refuse a later date. Definitions are the pre-registration's.
"""
from __future__ import annotations

import gzip
import json
import pickle
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sip_api as A  # noqa: E402
import sip_data as SD  # noqa: E402

RAW, WORK = SD.RAW, SD.WORK
SEAL_FROM = pd.Timestamp("2022-01-01")
FIRST_DAY, LAST_DAY = "2016-01-04", "2021-12-31"
NY = ZoneInfo("America/New_York")
OPEN5 = RAW / "open5_2016_2021.parquet"
PICKS = RAW / "o1_picks_2016_2021.parquet"
MIN1 = RAW / "o1_min1_2016_2021.parquet"
CAL = RAW / "calendar_2016_2021.csv"
TRADES = RAW / "o1_tick_trades.parquet"
TOPN, LOOK = 20, 14
BAD = set("CGHILMNPQRTUVWZ479")                   # conditions that cannot set the last sale (PREREG_O1)
NS = 10 ** 9
LAT = {"q100": NS // 10, "q1s": NS}
COMM = 0.0035


# ---------------------------------------------------------------------------------------------- calendar and daily
def calendar() -> pd.DataFrame:
    """Trading days 2016-21 with the session close in New York time (Alpaca's calendar; read-only)."""
    if not CAL.exists():
        k, s = A._keys()
        req = urllib.request.Request(f"https://paper-api.alpaca.markets/v2/calendar?start={FIRST_DAY}&end={LAST_DAY}",
                                     headers={"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s})
        rows = json.load(urllib.request.urlopen(req, timeout=120))
        pd.DataFrame([{"date": r["date"], "open": r["open"], "close": r["close"]} for r in rows]).to_csv(CAL, index=False)
    c = pd.read_csv(CAL, dtype=str)
    c = c[(c["date"] >= FIRST_DAY) & (c["date"] <= LAST_DAY)].reset_index(drop=True)
    c["n"] = np.arange(len(c))                                             # 2016-01-04 = 0
    return c


def utc_ns(day: str, hhmm: str) -> int:
    """Nanoseconds since UTC midnight of `day` for a New York wall-clock time."""
    t = datetime.fromisoformat(f"{day}T{hhmm}:00").replace(tzinfo=NY).astimezone(timezone.utc)
    return ((t.hour * 60 + t.minute) * 60 + t.second) * NS


def iso(day: str, ns: int) -> str:
    s, f = divmod(int(ns), NS)
    return f"{day}T{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}.{f:09d}Z"


def tns(s: str) -> int:
    frac = s[20:-1] if len(s) > 20 else ""
    return ((int(s[11:13]) * 60 + int(s[14:16])) * 60 + int(s[17:19])) * NS + (int(frac.ljust(9, "0")[:9]) if frac else 0)


def daily_inputs():
    """Wide frames (days x symbols) of the day's inputs, on the share basis of the day itself."""
    d = SD.load_daily()
    assert d["date"].max() < SEAL_FROM, "sealed dates in the daily file"
    days = pd.DatetimeIndex(pd.to_datetime(calendar()["date"]))
    f = (d["close"] / d["close_split"]).where(d["close_split"] > 0, 1.0).fillna(1.0)
    d["F"] = np.where((f - 1.0).abs() < 1e-3, 1.0, f)

    def wide(col):
        return d.pivot(index="date", columns="symbol", values=col).reindex(days)

    F = wide("F")
    hi, lo, cl, vol = wide("high") / F, wide("low") / F, wide("close") / F, wide("volume") * F
    pc = cl.shift(1)
    tr = np.maximum(hi - lo, np.maximum((hi - pc).abs().fillna(0), (lo - pc).abs().fillna(0)))
    atr = tr.rolling(LOOK, min_periods=LOOK).mean().shift(1) * F
    avgvol = vol.rolling(LOOK, min_periods=LOOK).mean().shift(1) / F
    dollar = (wide("close") * wide("volume"))
    adv = dollar.rolling(63, min_periods=42).median().where(dollar.notna())
    return dict(days=days, F=F, atr=atr, avgvol=avgvol, open=wide("open"), close=wide("close"), adv=adv)


def need_sets(inp) -> dict[str, list[str]]:
    """Names whose 09:30 bar is fetched on each day: daily-eligible on any of the next 15 days, plus BIG in 2019-21."""
    e = (inp["avgvol"] >= 1e6) & (inp["atr"] > 0.5) & (inp["open"] > 4.5)
    fwd = e.iloc[::-1].rolling(LOOK + 1, min_periods=1).max().iloc[::-1].astype(bool)
    big = (inp["adv"] >= 50e6) & (inp["days"] >= pd.Timestamp("2019-01-01"))[:, None]
    m = fwd | big
    cols = np.array(m.columns)
    return {str(day.date()): list(cols[row]) for day, row in zip(m.index, m.to_numpy())}


# ---------------------------------------------------------------------------------------------- downloads
def _open5_day(args):
    day, syms = args
    f = WORK / "open5" / f"{day}.parquet"
    if f.exists() or not syms:
        return day, 0
    s0 = utc_ns(day, "09:30")
    rows = []
    for i in range(0, len(syms), 2000):
        rows += [(s, r["o"], r["h"], r["l"], r["c"], r["v"], r["n"], r["vw"]) for s, r in
                 A.pages("bars", syms[i:i + 2000], iso(day, s0), iso(day, s0 + 299 * NS), timeframe="5Min",
                         adjustment="raw") if tns(r["t"]) == s0]
    df = pd.DataFrame(rows, columns=["symbol", "o", "h", "l", "c", "v", "n", "vw"])
    df.insert(0, "date", day)
    tmp = f.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    tmp.rename(f)
    return day, len(df)


def open5():
    (WORK / "open5").mkdir(parents=True, exist_ok=True)
    need = need_sets(daily_inputs())
    jobs = sorted(need.items())
    n = 0
    with ThreadPoolExecutor(8) as ex:
        for k, (day, got) in enumerate(ex.map(_open5_day, jobs)):
            n += got
            if k % 100 == 0:
                print(f"{day} ({k + 1}/{len(jobs)}) new rows {n}", flush=True)
    df = pd.concat([pd.read_parquet(f) for f in sorted((WORK / "open5").glob("*.parquet"))], ignore_index=True)
    df.to_parquet(OPEN5, index=False)
    print("wrote", OPEN5, len(df), "rows")


def picks():
    """The pre-registered selection. Reads the opening 5-minute bar only: no price after 09:35 is touched."""
    inp = daily_inputs()
    o5 = pd.read_parquet(OPEN5)
    o5["date"] = pd.to_datetime(o5["date"])
    assert o5["date"].max() < SEAL_FROM
    days = inp["days"]

    def wide(col):
        return o5.pivot(index="date", columns="symbol", values=col).reindex(index=days, columns=inp["F"].columns)

    F = inp["F"]
    orv = wide("v")
    base = (orv.fillna(0.0) * F.ffill().fillna(1.0)).rolling(LOOK, min_periods=LOOK).mean().shift(1) / F
    relvol = orv / base.where(base > 0)
    o, h, l, c = wide("o"), wide("h"), wide("l"), wide("c")
    elig = (o > 5.0) & (inp["avgvol"] >= 1e6) & (inp["atr"] > 0.5) & (relvol >= 1.0)
    out = []
    cols = np.array(F.columns)
    for i, day in enumerate(days):
        m = elig.iloc[i].to_numpy()
        if not m.any():
            continue
        t = pd.DataFrame({"symbol": cols[m], "relvol": relvol.iloc[i].to_numpy()[m], "o": o.iloc[i].to_numpy()[m],
                          "h": h.iloc[i].to_numpy()[m], "l": l.iloc[i].to_numpy()[m], "c": c.iloc[i].to_numpy()[m],
                          "atr": inp["atr"].iloc[i].to_numpy()[m], "avgvol": inp["avgvol"].iloc[i].to_numpy()[m],
                          "orvol": orv.iloc[i].to_numpy()[m]})
        t = t.sort_values(["relvol", "symbol"], ascending=[False, True]).head(TOPN).reset_index(drop=True)
        t.insert(0, "rank", np.arange(1, len(t) + 1))
        t.insert(0, "n_eligible", int(m.sum()))
        t.insert(0, "date", str(day.date()))
        out.append(t)
    p = pd.concat(out, ignore_index=True)
    p["side"] = np.sign(p["c"] - p["o"]).astype(int)
    p["level"] = np.where(p["side"] > 0, p["h"], p["l"])
    p["R"] = np.maximum(0.01, (0.10 * p["atr"]).round(2))
    p["w"] = np.minimum(1.0, (p["atr"] / p["level"]) / 0.025)
    p.to_parquet(PICKS, index=False)
    print("wrote", PICKS, len(p), "picks on", p["date"].nunique(), "days;", int((p["side"] == 0).sum()), "doji;",
          "eligible a day (median)", int(p.groupby("date")["n_eligible"].first().median()))


def _min1_day(args):
    day, syms, close = args
    f = WORK / "min1" / f"{day}.parquet"
    if f.exists():
        return day, 0
    rows = [(s, tns(r["t"]), r["o"], r["h"], r["l"], r["c"], r["v"]) for s, r in
            A.pages("bars", syms, iso(day, utc_ns(day, "09:30")), iso(day, utc_ns(day, close) - 1), timeframe="1Min",
                    adjustment="raw")]
    df = pd.DataFrame(rows, columns=["symbol", "t", "o", "h", "l", "c", "v"])
    df.insert(0, "date", day)
    tmp = f.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    tmp.rename(f)
    return day, len(df)


def min1():
    (WORK / "min1").mkdir(parents=True, exist_ok=True)
    p = pd.read_parquet(PICKS)
    p = p[p["side"] != 0]
    close = calendar().set_index("date")["close"].to_dict()
    jobs = [(day, sorted(g["symbol"]), close[day]) for day, g in p.groupby("date")]
    n = 0
    with ThreadPoolExecutor(8) as ex:
        for k, (day, got) in enumerate(ex.map(_min1_day, jobs)):
            n += got
            if k % 100 == 0:
                print(f"{day} ({k + 1}/{len(jobs)}) new rows {n}", flush=True)
    df = pd.concat([pd.read_parquet(f) for f in sorted((WORK / "min1").glob("*.parquet"))], ignore_index=True)
    df.to_parquet(MIN1, index=False)
    print("wrote", MIN1, len(df), "rows")


# ---------------------------------------------------------------------------------------------- the two bar rows
def bar_trades() -> pd.DataFrame:
    """Rows 1 and 2: fills at the level from 1-minute bars; kind (stop from the next minute) and harsh ordering."""
    p = pd.read_parquet(PICKS)
    p = p[p["side"] != 0]
    m = pd.read_parquet(MIN1)
    cal = calendar().set_index("date")
    dclose = SD.load_daily().assign(date=lambda x: x["date"].dt.strftime("%Y-%m-%d")).set_index(["date", "symbol"])["close"]
    out = []
    for (day, sym), b in m.groupby(["date", "symbol"], sort=False):
        pk = p[(p["date"] == day) & (p["symbol"] == sym)]
        if pk.empty:
            continue
        pk = pk.iloc[0]
        b = b.sort_values("t")
        t0, tc = utc_ns(day, "09:35"), utc_ns(day, cal.loc[day, "close"])
        b = b[(b["t"] >= t0) & (b["t"] < tc)]
        side, lvl, R = int(pk["side"]), float(pk["level"]), float(pk["R"])
        hi, lo, tt = b["h"].to_numpy(), b["l"].to_numpy(), b["t"].to_numpy()
        reach = (hi >= lvl) if side > 0 else (lo <= lvl)
        reach &= tt < tc - 60 * NS
        rec = dict(date=day, symbol=sym, side=side, w=float(pk["w"]), R=R, rank=int(pk["rank"]), entered=bool(reach.any()))
        if reach.any():
            i = int(np.argmax(reach))
            stop = lvl - side * R
            hit = (lo <= stop) if side > 0 else (hi >= stop)
            close = float(dclose.get((day, sym), b["c"].iloc[-1]))
            for name, first in (("kind", i + 1), ("harsh", i)):
                h = hit.copy()
                h[:first] = False
                stopped = bool(h.any())
                exit_px = stop if stopped else close
                rec[f"stopped_{name}"] = stopped
                rec[f"r_{name}"] = side * (exit_px - lvl) / R - 2 * COMM / R
        out.append(rec)
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------------------------- ticks
class DayTicks:
    """Trades by minute and quotes around instants for one day, fetched on demand and kept in a pickle."""

    def __init__(self, day: str):
        self.day, self.f = day, WORK / "ticks" / f"{day}.pkl.gz"
        self.tr, self.qu, self.calls = {}, {}, 0
        if self.f.exists():
            with gzip.open(self.f, "rb") as fh:
                self.tr, self.qu = pickle.load(fh)

    def save(self):
        self.f.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.f.with_suffix(".tmp")
        with gzip.open(tmp, "wb") as fh:
            pickle.dump((self.tr, self.qu), fh)
        tmp.rename(self.f)

    def trades(self, sym: str, m: int):
        """Counted trades of the minute starting at m: arrays (t, price)."""
        k = (sym, m)
        if k not in self.tr:
            self.calls += 1
            rows = [(tns(r["t"]), r["p"]) for _, r in A.pages("trades", [sym], iso(self.day, m), iso(self.day, m + 60 * NS - 1))
                    if not (BAD & set("".join(r.get("c") or [])))]
            self.tr[k] = (np.array([r[0] for r in rows], dtype=np.int64), np.array([r[1] for r in rows], dtype=float))
        return self.tr[k]

    def quote(self, sym: str, t: int, a: int):
        """The best bid and offer in force at instant a (t <= a <= t + 1 s): (bid, ask) or None."""
        k = (sym, t)
        if k not in self.qu:
            self.calls += 1
            rows = [(tns(r["t"]), r["bp"], r["ap"]) for _, r in
                    A.pages("quotes", [sym], iso(self.day, t - 2 * NS), iso(self.day, t + NS), sort="desc")
                    if r["bp"] > 0 and r["ap"] >= r["bp"]]
            if not any(r[0] <= t for r in rows):                              # nothing in the two seconds before
                self.calls += 1
                j = A.get("/quotes", {"symbols": sym, "start": iso(self.day, utc_ns(self.day, "09:30")),
                                      "end": iso(self.day, t), "limit": 50, "feed": "sip", "sort": "desc"})
                rows += [(tns(r["t"]), r["bp"], r["ap"]) for r in (j.get("quotes") or {}).get(sym, [])
                         if r["bp"] > 0 and r["ap"] >= r["bp"]][:1]
            self.qu[k] = rows
        for tq, bp, ap in self.qu[k]:
            if tq <= a:
                return bp, ap
        return None


def _trigger(T: DayTicks, sym, bars, from_ns, last_ns, level, up: bool):
    """First counted trade at or after from_ns, before last_ns, at or through the level: (time, price) or None."""
    bt, bh, bl = bars
    lo = np.searchsorted(bt, from_ns - from_ns % (60 * NS))
    for i in range(lo, len(bt)):
        if bt[i] >= last_ns:
            break
        if (bh[i] >= level) if up else (bl[i] <= level):
            t, p = T.trades(sym, int(bt[i]))
            ok = (t >= from_ns) & (t < last_ns) & ((p >= level) if up else (p <= level))
            if ok.any():
                j = int(np.argmax(ok))
                return int(t[j]), float(p[j])
    return None


def sim_pick(T: DayTicks, pk, bars, tclose: int, dclose: float) -> dict:
    """One pick under the three fill models (level, quote + 100 ms, quote + 1 s)."""
    sym, side, lvl, R = pk["symbol"], int(pk["side"]), float(pk["level"]), float(pk["R"])
    t0 = utc_ns(T.day, "09:35")
    rec = dict(date=T.day, symbol=sym, side=side, level=lvl, R=R, w=float(pk["w"]), rank=int(pk["rank"]),
               relvol=float(pk["relvol"]), entered=False)
    trig = _trigger(T, sym, bars, t0, tclose - 60 * NS, lvl, side > 0)
    if trig is None:
        return rec
    te, _ = trig
    rec.update(entered=True, t_entry=te)
    q0 = T.quote(sym, te, te)
    if q0:
        rec.update(bid0=q0[0], ask0=q0[1])
    for model in ("level", "q100", "q1s"):
        if model == "level":
            tin, pin = te + 1, lvl                                             # the stop is live after the trigger trade
        else:
            tin = te + LAT[model]
            q = T.quote(sym, te, tin)
            if q is None:
                rec[f"r_{model}"] = np.nan
                continue
            pin = q[1] if side > 0 else q[0]
        stop = round(pin - side * R, 4)
        st = _trigger(T, sym, bars, tin, tclose, stop, side < 0)
        if st is None:
            pout, kind = dclose, "close"
        elif model == "level":
            pout, kind = stop, "stop"
        else:
            ts = st[0]
            q = T.quote(sym, ts, ts + LAT[model])
            if q is None:
                pout, kind = st[1], "stop_trade"
            else:
                pout, kind = (q[0] if side > 0 else q[1]), "stop"
        rec[f"in_{model}"], rec[f"out_{model}"], rec[f"kind_{model}"] = pin, pout, kind
        rec[f"g_{model}"] = side * (pout - pin) / R                           # before commission
    return rec


def _tick_day(args):
    day, pk, mb, tclose, dclose = args
    f = WORK / "tick_res" / f"{day}.parquet"
    if f.exists():
        return day, 0
    T = DayTicks(day)
    out = []
    for _, r in pk.iterrows():
        b = mb[mb["symbol"] == r["symbol"]].sort_values("t")
        bars = (b["t"].to_numpy(), b["h"].to_numpy(), b["l"].to_numpy())
        out.append(sim_pick(T, r, bars, tclose, float(dclose.get(r["symbol"], b["c"].iloc[-1] if len(b) else np.nan))))
    T.save()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    pd.DataFrame(out).to_parquet(tmp, index=False)
    tmp.rename(f)
    return day, T.calls


def stage_days(stage: int) -> list[str]:
    c = calendar()
    return list(c.loc[(c["n"] % 3 == 0) if stage == 1 else (c["n"] % 3 != 0), "date"])


def ticks(stage: int):
    p = pd.read_parquet(PICKS)
    p = p[p["side"] != 0]
    m = pd.read_parquet(MIN1)
    cal = calendar().set_index("date")
    dc = SD.load_daily().assign(date=lambda x: x["date"].dt.strftime("%Y-%m-%d"))
    dc = {d: g.set_index("symbol")["close"].to_dict() for d, g in dc[dc["date"].isin(set(p["date"]))].groupby("date")}
    mby = {d: g for d, g in m.groupby("date")}
    jobs = [(day, p[p["date"] == day], mby.get(day, m.iloc[:0]), utc_ns(day, cal.loc[day, "close"]), dc.get(day, {}))
            for day in stage_days(stage) if day in set(p["date"])]
    calls = 0
    with ThreadPoolExecutor(8) as ex:
        for k, (day, c) in enumerate(ex.map(_tick_day, jobs)):
            calls += c
            if k % 20 == 0:
                print(f"{day} ({k + 1}/{len(jobs)}) requests {calls}", flush=True)
    done = [pd.read_parquet(WORK / "tick_res" / f"{d}.parquet") for d in stage_days(stage)
            if (WORK / "tick_res" / f"{d}.parquet").exists()]
    df = pd.concat(done, ignore_index=True)
    out = RAW / f"o1_tick_trades_stage{stage}.parquet"
    df.to_parquet(out, index=False)
    print("wrote", out, len(df), "picks,", int(df["entered"].sum()), "entered")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "ticks":
        ticks(int(sys.argv[2]))
    else:
        {"open5": open5, "picks": picks, "min1": min1}[cmd]()
