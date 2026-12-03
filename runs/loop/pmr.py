"""Improvement loop: the pre-market range on 08:30 release days, with the news range after a release as its sibling
(cycle 46, D66; docs/model_reviews/charter_trade_executions.md proposal 5 and Part B2 steps b-c; news Part B of
batches/c29_ict_news_days.json "part_b_new_table"). One row per entry, same base columns as events.py (tf = 'pmr').
Written to .../loop/pmr/events_{SYM}.parquet; then `enrich.py --folder .../loop/pmr`. Only 2019-22 is built.

    python3 runs/loop/pmr.py                 # ES NQ YM, under a minute each
    python3 runs/loop/pmr.py --power         # counts, costs and standard errors only, no mean of any outcome

Definitions ("our interpretation" wherever ICT leaves judgment; fixed before any score):
- calendar (mentorship/calendar.py on data/mentorship/macro_risk_dates.csv, every GDP estimate): `rel` = 1 when the day
  has CPI, the employment report, PPI, PCE, retail sales or GDP at 08:30 (ICT te58: "high-impact 8:30 news days");
  `claims` = 1 when rel is 0 and the weekly jobless claims come out at 08:30; `big` = 1 for CPI and the employment report.
  The placebo is rel == 0 and claims == 0: the same rule at the same clock time with no 08:30 release.
- type 'pm' (the model). Range = highest high and lowest low of the 1m bars 07:00-08:29 (te58 ~1:35). From 08:30 to
  08:59 the first 1m bar that trades a tick beyond one side takes it (a bar that takes both sides ends the day). Then
  the first 1m CLOSE back inside the range, by the 09:29 bar: enter at the next open toward the OTHER side ("the
  first move is the fake one", te10, te58 ~10:40). One trade a day. `r_a`: stop one tick beyond the extreme made from
  the taking bar to the close back inside, target the other side of the range (`rr_a` = its distance in R), flat at
  the 15:59 bar. `r_b`: stop 0.20% away, 2R.
- type 'fade' (te58 ~8:46: two projections of the range reached in the 08:50-09:10 macro = potential reversal).
  Levels: low - 2 x height and high + 2 x height. A resting limit against the move at each level from the 08:50 bar
  to the 09:10 bar, filled by the first 1m bar that trades a tick THROUGH it (at the level); a side whose level the
  08:50 bar opens beyond is skipped. One trade a day. `r_a`: stop half a range height beyond the level, target one
  height back (2R; ICT gives neither, both are ours). `r_b`: stop 0.20%, 2R.
- type 'nr' (news Part B, 2026 SMC 105 / 065 / 073: wait 30 minutes, the range around the report, the first side
  taken is the false run). T = 08:30 or 10:00. Range = the 1m bars T to T+29. From T+30 to 11:59 the first 1m bar a
  tick beyond one end, then the first 1m close back inside by 11:59: enter at the next open toward the OTHER end. One
  trade per T. `r_b`: stop 0.20%, 2R. `r_a`: the same 0.20% stop with the far end of the range as the target, only
  when that is 0.5 to 6 R away (else NaN). For T = 10:00, `rel` = 1 when the day has a 09:45 PMI or a 10:00 release
  (ISM, JOLTS, sentiment, PCE when it is at 10:00) and `claims` = 0.
- in the entry bar a stop can be hit but not the target; a later bar that holds both is the stop (events.simulate).
- costs: $5 a side per contract as R of the trade's own risk (cost_a for r_a, cost_b for r_b).
- control (ctrl = 1): the same entry, stop distance and target distance, side by coin flip.
- `height_pct` = the range height as % of price; `sweep_mod` = minute of the taking bar; `wait` = 1m bars from it to
  the close back inside; `rtime` = 510 or 600.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
from mentorship import calendar as C  # noqa: E402

OUT = E.OUT.parent / "pmr"
SYMS = ("ES", "NQ", "YM")
YEARS = ("2019-01-01", "2022-12-31")
GDP = ("gdp_adv", "gdp_2nd", "gdp_3rd", "gdp_other")
PM0, T0, SW_END, IN_END = 420, 510, 540, 570          # range 07:00-08:29; taken 08:30-08:59; close back inside by the 09:29 bar
F0, F1, PROJ = 530, 550, 2.0                          # fade limits live 08:50-09:10
NR_T, NR_LEN, NR_END = (510, 600), 30, 720
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120",
        "rr_a", "rtime", "rel", "claims", "big", "sweep_mod", "wait"]
OUTCOMES = ["risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120"]


def day_cal(d) -> tuple[int, int, int, int]:
    """(rel 08:30, claims, big, rel 10:00) for a calendar date."""
    C.use("csv", gdp_tags=GDP)
    rel = int(510 in C.release_times(d, claims=False, pmi=False))
    claims = int(not rel and C.is_jobless_claims(d))
    big = int(rel and bool(C.events(d) & {"cpi", "jobs"}))
    t = C.release_times(d, claims=False, pmi=True)
    return rel, claims, big, int(585 in t or 600 in t)


def sweep_reclaim(h, l, c, a: int, b: int, end: int, hi: float, lo: float, tick: float):
    """First bar in [a, b) a tick beyond one side of [lo, hi], then the first close back inside before `end`.
    Returns (direction of the trade, taking bar, close-back bar, extreme) or None."""
    up, dn = np.flatnonzero(h[a:b] >= hi + tick), np.flatnonzero(l[a:b] <= lo - tick)
    s_up, s_dn = (int(up[0]) if len(up) else 10 ** 9), (int(dn[0]) if len(dn) else 10 ** 9)
    if min(s_up, s_dn) == 10 ** 9 or s_up == s_dn:
        return None
    d = -1 if s_up < s_dn else 1
    s = a + min(s_up, s_dn)
    back = np.flatnonzero(c[s:end] < hi) if d < 0 else np.flatnonzero(c[s:end] > lo)
    if not len(back):
        return None
    r = s + int(back[0])
    return d, s, r, (h[s:r + 1].max() if d < 0 else l[s:r + 1].min())


def build(sym: str, seed: int = 7) -> pd.DataFrame:
    t0 = time.time()
    df1 = E.load(sym)
    df1 = df1[(df1.index >= pd.Timestamp(YEARS[0], tz=df1.index.tz)) & (df1.index < pd.Timestamp(YEARS[1], tz=df1.index.tz) + pd.Timedelta(days=1))]
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n1 = len(idx)
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    day_i = cal.astype("int64")
    key = day_i * 1440 + mod
    assert (np.diff(key) > 0).all(), "1m bars are not in time order"
    td = E.trade_date(idx)
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(n1), -1)).groupby(cal).transform("max").to_numpy()
    tick, rt_cost = E.TICK[sym], 2 * E.SIDE_USD / E.PT_USD[sym]
    rng = np.random.default_rng(seed)

    def at(day: int, m: int) -> int:
        return int(np.searchsorted(key, day * 1440 + m))

    rows, zid = [], 0
    for day in np.unique(day_i):
        dt = pd.Timestamp(int(day), unit="D").date()
        if dt.weekday() > 4:
            continue
        rel, claims, big, rel10 = day_cal(dt)
        ev = []          # (type, entry bar, dir, entry, stop A, target A or None, top, bottom, rtime, rel, claims, big, sweep_mod, wait)
        a, b0 = at(day, PM0), at(day, T0)
        if b0 - a >= 80 and b0 < n1 and mod[b0] == T0 and at(day, 960) - b0 > 400:
            hi, lo = h[a:b0].max(), l[a:b0].min()
            ht = hi - lo
            sr = sweep_reclaim(h, l, c, b0, at(day, SW_END), at(day, IN_END), hi, lo, tick) if ht > 0 else None
            if sr:
                d, s, r, ext = sr
                ev.append(("pm", r + 1, d, o[r + 1], ext - d * tick, lo if d < 0 else hi, hi, lo, T0, rel, claims, big, int(mod[s]), r - s))
            f0, f1 = at(day, F0), at(day, F1 + 1)
            if ht > 0 and f1 > f0 and mod[f0] == F0:
                up_l, dn_l = hi + PROJ * ht, lo - PROJ * ht
                up = np.flatnonzero(h[f0:f1] >= up_l + tick) if o[f0] < up_l else []
                dn = np.flatnonzero(l[f0:f1] <= dn_l - tick) if o[f0] > dn_l else []
                s_up, s_dn = (int(up[0]) if len(up) else 10 ** 9), (int(dn[0]) if len(dn) else 10 ** 9)
                if min(s_up, s_dn) < 10 ** 9 and s_up != s_dn:
                    d = -1 if s_up < s_dn else 1
                    lvl = up_l if d < 0 else dn_l
                    ev.append(("fade", f0 + min(s_up, s_dn), d, lvl, lvl - d * 0.5 * ht, lvl + d * ht, hi, lo, T0, rel, claims, big,
                               int(mod[f0 + min(s_up, s_dn)]), 0))
        for T in NR_T:
            b0, b1, b2 = at(day, T), at(day, T + NR_LEN), at(day, NR_END)
            if b1 - b0 < NR_LEN - 3 or b0 >= n1 or mod[b0] != T or b2 - b1 < 30:
                continue
            hi, lo = h[b0:b1].max(), l[b0:b1].min()
            sr = sweep_reclaim(h, l, c, b1, b2 - 1, b2 - 1, hi, lo, tick) if hi > lo else None
            if sr:
                d, s, r, ext = sr
                ev.append(("nr", r + 1, d, o[r + 1], None, lo if d < 0 else hi, hi, lo, T, rel if T == T0 else rel10,
                           claims if T == T0 else 0, big if T == T0 else 0, int(mod[s]), r - s))
        for typ, e, d0, entry, stop_a0, tgt_a0, top, bot, T, rl, cl, bg, smod, wait in ev:
            zid += 1
            if e >= n1 or day_i[e] != day:
                continue
            fl = int(flat_of_day[e])
            if fl <= e:
                continue
            risk_b = E.FIX_PCT * entry
            risk_a = risk_b if stop_a0 is None else (entry - stop_a0) * d0
            rr = (tgt_a0 - entry) * d0 / risk_a if risk_a > 0 else np.nan
            ok_a = risk_a > 0 and rr > 0 and (typ != "nr" or 0.5 <= rr <= 6.0)
            coin = int(rng.choice((-1, 1)))
            for ctrl, d in ((0, int(d0)), (1, coin)):
                r_a = x_a = n_a = cost_a = np.nan
                if ok_a:
                    r_a, x_a, n_a = E.simulate(h, l, c, e, fl, entry, entry - d * risk_a, d, rr=rr)
                    cost_a = rt_cost / risk_a
                r_b, x_b, n_b = E.simulate(h, l, c, e, fl, entry, entry - d * risk_b, d)
                f = [(c[min(e + m, fl)] - entry) * d / entry * 100 for m in (30, 60, 120)]
                rows.append((zid, ctrl, typ, "pmr", d, idx[e], td[e], int(mod[e]), top, bot, entry, (top - bot) / entry * 100, int(mod[e]) - T, False,
                             risk_a / entry * 100 if ok_a else np.nan, r_a, x_a, n_a, cost_a, r_b, x_b, n_b, rt_cost / risk_b, *f,
                             rr if ok_a else np.nan, T, rl, cl, bg, smod, wait))
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    real = ev[ev["ctrl"] == 0]
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; real rows by type, rel, claims:", real.groupby(["type", "rel", "claims"]).size().to_dict(), flush=True)
    return ev


def power() -> None:
    def se(x: pd.DataFrame, col: str) -> float:
        x = x[x[col].notna()]
        if not len(x):
            return float("nan")
        net = x[col] - x["cost_a" if col == "r_a" else "cost_b"]
        g = net.groupby(x["date"].values)
        return float(np.sqrt((((g.sum() - net.mean() * g.count()) / len(x)) ** 2).sum()))
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in SYMS], ignore_index=True)
    ev = ev[ev["ctrl"] == 0]
    for name, q in (("pm release", "type == 'pm' and rel == 1"), ("pm no release", "type == 'pm' and rel == 0 and claims == 0"),
                    ("fade release", "type == 'fade' and rel == 1"), ("fade no release", "type == 'fade' and rel == 0 and claims == 0"),
                    ("nr release", "type == 'nr' and (rel == 1 or claims == 1)"), ("nr no release", "type == 'nr' and rel == 0 and claims == 0"),
                    ("nr release, tall", "type == 'nr' and (rel == 1 or claims == 1) and height_pct >= 0.25")):
        x = ev.query(q)
        print(f"{name:<18}: entries {len(x):>5}, dates {x['date'].nunique():>4}, by market {x.groupby('sym').size().to_dict()}, r_a rows {int(x['r_a'].notna().sum())}, "
              f"median rr_a {x['rr_a'].median():.2f}, median cost_a {x['cost_a'].median():.3f} R, cost_b {x['cost_b'].median():.3f} R, "
              f"standard error (R): r_a {se(x, 'r_a'):.3f}, r_b {se(x, 'r_b'):.3f}")


if __name__ == "__main__":
    if "--power" in sys.argv:
        power()
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        for s in SYMS:
            build(s).to_parquet(OUT / f"events_{s}.parquet")
