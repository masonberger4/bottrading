"""Futures lane, cycle 62 (D86): EQUIVALENCE GATE for the HistData index CFD bars (reviewer's rule, 2026-12-03 07:12 UTC).

Before any 15-minute array rule is read on 2010-15 CFD bars, the same frozen code is run on the CFD bars of 2019-22 and
compared with the futures rows that every ledger row was scored on. If the CFD does not reproduce the futures figure,
the CFD is not a stand-in for array rules and no array rule is scored on 2010-15.

    python3 runs/loop/cfd_gate.py selftest         # the light context and liquidity-target code equal the stored tables (futures)
    python3 runs/loop/cfd_gate.py build overlap    # events.build unchanged, on SPXUSD / NSXUSD 2019-22 (as ES / NQ)
    python3 runs/loop/cfd_gate.py gate             # the comparison below; prints PASS / FAIL per line
    python3 runs/loop/cfd_gate.py build thin       # A5: SPXUSD 2019-22 thinned to the 2012-13 pattern of missing minutes
    python3 runs/loop/cfd_gate.py gate thin        # the same comparison with the thinned SPXUSD table
    python3 runs/loop/cfd_gate.py build early      # 2010-15 tables: ONLY after the gate passes and the reviewer says go

TOLERANCE, written and pushed before `build overlap` or `gate` is run (constants TOL below). Rows: 2019-01-10 to
2022-12-30, real arrays (ctrl == 0), ES against SPXUSD and NQ against NSXUSD. Results before costs.
 A. H0100's query without its release-day layer where noted (the family base H0065: 15m breaker / inversion gap / gap):
    A1 count: CFD rows / futures rows between 0.80 and 1.25, each market.
    A2 same touches: at least 50% of the futures rows have a CFD row of the same market, direction and array type whose
       touch is within 5 minutes, each market; and at least 50% of the CFD rows have such a futures row.
    A3 r_b before costs, H0100 query (news_big == 0), ES + NQ pooled: |CFD - futures| <= 0.015 R.
       The CFD row uses the frozen rule as written: a stop 0.20% of ITS OWN price. The futures file is back-adjusted
       (2019-22 prices 19-24% above the traded price), so the futures stop was about 0.25% of the traded price. A second
       line with the CFD stop set to the same share of the traded price as the futures stop is printed, not gated.
    A4 the random-level control of the CFD rows is printed (the family's futures control made -0.014 R before costs).
 B. H0188's query (tf == '15m' and swept == 1, exit r_l), needed only for the one frozen H0188 check:
    B1 count ratio between 0.80 and 1.25, ES + NQ pooled.   B2 r_l before costs: |CFD - futures| <= 0.04 R.
 Gate = A1, A2 and A3 all hold. If the gate fails, neither the H0100-family row nor the H0188 row is scored on 2010-15.
 The H0188 check also needs B1 and B2.

ADDED on the reviewer's ruling (2026-12-03 07:25 UTC), pushed before `gate` was first run; TOL itself is unchanged:
 A3b the row that will be scored on 2010-15 is the family base (H0065's query, no release-day layer: there is no
     NFP / CPI calendar before 2016), so the gate also needs Q_BASE r_b before costs, ES + NQ, within 0.015 R.
     Gate = A1, A2, A3 and A3b.
 A5  SPXUSD has 356-388 of 390 regular-session bars on a median 2010-15 day; the 2019-22 file is 98.5% complete. So the
     2019-22 SPXUSD bars are THINNED to the early pattern and the gate must hold again (A1, A2, A3, A3b with the thinned
     SPXUSD table and the unthinned NSXUSD table, which is as dense in 2010-15 as in 2019-22). Method, fixed here before
     it runs: for each calendar date of the 2019-22 file, in date order, draw one SPXUSD calendar date of 2012-2013
     (the two sparsest years) with the same day of the week, numpy default_rng(62), uniform; keep only the bars whose
     minute of the day has a bar on the drawn date. Donor dates include the days with under 300 bars. If A5 fails,
     SPXUSD is dropped from every 2010-15 row and the power is redone on NSXUSD alone.
 No day is dropped from any 2010-15 table for its bar count.
 Also before the first run: every gate line leaves out the rows with pre == True (price already inside the array when
 it is known, 4.5% of the base rows), on both sides, because gates.evaluate leaves them out of every ledger row.

What differs by construction and is NOT tuned away: CFD bid quotes with no volume; a price near the cash index; no
bars 16:15-18:00; minutes with no quote are missing (SPXUSD 2010-15 has 356-388 of 390 regular-session bars on a
median day). Context for these tables is the light set only (swept, news_big from the 2016+ calendar): the engine bias
tables, SMT and the dollar columns do not exist for the CFD bars.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import enrich as EN  # noqa: E402
import fut_data_long as FL  # noqa: E402
import targets as T  # noqa: E402

PAIRS = {"ES": "SPXUSD", "NQ": "NSXUSD"}
OUT = Path("/mnt/project-files/mentorship/loop/cfd")
TOL = {"count_lo": 0.80, "count_hi": 1.25, "match_min": 0.50, "match_minutes": 5, "rb_abs": 0.015, "rl_abs": 0.04}
Q_BASE = "type in ('breaker', 'ifvg', 'fvg') and tf == '15m'"
Q_H0100 = Q_BASE + " and news_big == 0"
Q_H0188 = "tf == '15m' and swept == 1"
A, Z = "2019-01-10", "2022-12-30"
PROMOTED = ("breaker", "ifvg", "fvg")


THIN_SEED, THIN_YEARS = 62, (2012, 2013)


def thin(df: pd.DataFrame) -> pd.DataFrame:
    """A5: keep, on each calendar date, only the minutes of the day that have a bar on a drawn 2012-13 SPXUSD date of the
    same weekday."""
    donor = FL.load("SPXUSD")
    donor = donor[donor.index.year.isin(THIN_YEARS)]
    dd = donor.index.tz_localize(None).normalize()
    dmod = (donor.index.hour * 60 + donor.index.minute).to_numpy()
    have = {d: np.isin(np.arange(1440), dmod[(dd == d)]) for d in dd.unique()}
    pool = {w: sorted(d for d in have if d.dayofweek == w) for w in range(7)}
    rng = np.random.default_rng(THIN_SEED)
    td = df.index.tz_localize(None).normalize()
    tmod = (df.index.hour * 60 + df.index.minute).to_numpy()
    keep = np.zeros(len(df), bool)
    for d in td.unique().sort_values():
        m = np.flatnonzero(td == d)
        cand = pool[d.dayofweek]
        if not cand:
            continue
        keep[m] = have[cand[int(rng.integers(len(cand)))]][tmod[m]]
    return df[keep]


def cfd_frame(sym: str, which: str) -> pd.DataFrame:
    df = FL.load(PAIRS[sym]) if which == "early" else FL.load_overlap(PAIRS[sym])
    if which == "thin":
        assert sym == "ES"
        df = thin(df)
    y = df.index.year
    assert not (((y >= 2016) & (y <= 2018)) | (y >= 2023)).any(), "sealed years loaded"
    return df[["open", "high", "low", "close"]]


def light_ctx(df1: pd.DataFrame, ev: pd.DataFrame, calendar: bool) -> pd.DataFrame:
    """swept (enrich.py's own bar features and expression) and, when the calendar covers the dates, news_big."""
    idx = df1.index
    zeros = {s: np.zeros(len(idx), bool) for s in EN.SYMS}
    dxy = pd.Series([], index=pd.DatetimeIndex([], tz=idx.tz), dtype=float)
    ts_ns = EN._ns(idx)
    e = np.searchsorted(ts_ns, EN._ns(ev["ts"]))
    assert (ts_ns[e] == EN._ns(ev["ts"])).all()
    f = EN.bar_features("ES", df1, idx, zeros, zeros, dxy).iloc[e].reset_index(drop=True)
    long = ev["dir"].to_numpy() > 0
    lo_t, hi_t = f["run_lo"].to_numpy() < f["pdl"].to_numpy(), f["run_hi"].to_numpy() > f["pdh"].to_numpy()
    known = ~(np.isnan(f["run_lo"].to_numpy()) | np.isnan(f["pdl"].to_numpy()))
    ctx = pd.DataFrame({"swept": np.where(known, np.where(long, lo_t, hi_t), -1).astype(np.int8)})
    if calendar:
        m = pd.read_csv(EN.MACRO, comment="#")
        m["date"] = pd.to_datetime(m["date"])
        big = set(m.loc[m["tag"].isin(["nfp", "cpi", "fomc", "fomc_unscheduled"]), "date"])
        ctx["news_big"] = pd.DatetimeIndex(f["cal"]).isin(big).astype(np.int8)
    return ctx


def liq_target(df1: pd.DataFrame, ev: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """targets.build's r_l loop, row for row (stop 0.20%, target the previous day's high / low, 0.5 to 6 R away)."""
    idx = df1.index
    h, l, c = (df1[k].to_numpy(float) for k in ("high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(len(idx)), -1)).groupby(cal).transform("max").to_numpy()
    daily = E.bars(df1, 1380)
    pdh = pd.Series(daily["high"].shift(1).to_numpy(), index=pd.to_datetime(daily.index))
    pdl = pd.Series(daily["low"].shift(1).to_numpy(), index=pd.to_datetime(daily.index))
    e_ = idx.get_indexer(pd.DatetimeIndex(ev["ts"]))
    tgt = np.where(ev["dir"].to_numpy() > 0, pdh.reindex(ev["date"]).to_numpy(), pdl.reindex(ev["date"]).to_numpy())
    r_l, rr_l = np.full(len(ev), np.nan), np.full(len(ev), np.nan)
    for i, (e, d, entry, t) in enumerate(zip(e_, ev["dir"].to_numpy(), ev["entry"].to_numpy(float), tgt)):
        if e < 0 or not t == t:
            continue
        risk = E.FIX_PCT * entry
        rr = (t - entry) * d / risk
        fl = int(flat_of_day[e])
        if not (T.RR_MIN <= rr <= T.RR_MAX) or fl <= e:
            continue
        rr_l[i] = rr
        r_l[i] = E.simulate(h, l, c, e, fl, entry, entry - d * risk, int(d), rr=rr)[0]
    return r_l, rr_l


def matched_stop(df1: pd.DataFrame, ev: pd.DataFrame, ratio: pd.Series) -> np.ndarray:
    """r_b again with the stop at 0.20% * (futures price / CFD price that day): the futures stop's share of the traded price."""
    idx = df1.index
    h, l, c = (df1[k].to_numpy(float) for k in ("high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(len(idx)), -1)).groupby(cal).transform("max").to_numpy()
    e_ = idx.get_indexer(pd.DatetimeIndex(ev["ts"]))
    k = ratio.reindex(pd.DatetimeIndex(ev["ts"]).tz_localize(None).normalize()).to_numpy()
    out = np.full(len(ev), np.nan)
    for i, (e, d, entry, kk) in enumerate(zip(e_, ev["dir"].to_numpy(), ev["entry"].to_numpy(float), k)):
        if e < 0 or not kk == kk:
            continue
        risk = E.FIX_PCT * kk * entry
        out[i] = E.simulate(h, l, c, e, int(flat_of_day[e]), entry, entry - d * risk, int(d))[0]
    return out


def build(which: str) -> None:
    assert which in ("overlap", "thin", "early")
    folder = OUT / which
    folder.mkdir(parents=True, exist_ok=True)
    real_load = E.load
    for sym in (["ES"] if which == "thin" else PAIRS):
        df1 = cfd_frame(sym, which)
        E.load = lambda s, _df=df1: _df          # events.build unchanged: only the bars differ
        try:
            ev = E.build(sym)
        finally:
            E.load = real_load
        keep = ev["tf"].isin(["15m"]) & ev["type"].isin(PROMOTED)
        ev = ev[keep].reset_index(drop=True)
        ctx = light_ctx(df1, ev, calendar=(which != "early"))
        ev["r_l"], ev["rr_l"] = liq_target(df1, ev)
        ev.to_parquet(folder / f"events_{sym}.parquet")
        ctx.to_parquet(folder / f"ctx_{sym}.parquet")
        print(f"{sym} ({PAIRS[sym]}, {which}): {len(ev)} 15m promoted rows, {ev['date'].min().date()} to {ev['date'].max().date()}", flush=True)


def selftest() -> None:
    for sym in PAIRS:
        df1 = E.load(sym)
        liq = pd.read_parquet(T.OUT / f"events_{sym}.parquet")
        lctx = pd.read_parquet(T.OUT / f"ctx_{sym}.parquet")
        m = ((liq["tf"] == "15m") & liq["type"].isin(PROMOTED) & (liq["date"] >= "2019-01-01") & (liq["date"] <= "2022-12-31")).to_numpy()
        ev, cx = liq[m].reset_index(drop=True), lctx[m].reset_index(drop=True)
        ctx = light_ctx(df1, ev, calendar=True)
        r_l, _ = liq_target(df1, ev)
        same_r = np.allclose(np.nan_to_num(r_l, nan=-9), np.nan_to_num(ev["r_l"].to_numpy(), nan=-9))
        print(f"{sym}: {len(ev)} rows; swept equal {bool((ctx['swept'].to_numpy() == cx['swept'].to_numpy()).all())}, "
              f"news_big equal {bool((ctx['news_big'].to_numpy() == cx['news_big'].to_numpy()).all())}, r_l equal {same_r}")


def _load(folder: Path, sym: str) -> pd.DataFrame:
    ev = pd.concat([pd.read_parquet(folder / f"events_{sym}.parquet"), pd.read_parquet(folder / f"ctx_{sym}.parquet")], axis=1)
    ev = ev.loc[:, ~ev.columns.duplicated()]
    return ev[(ev["date"] >= A) & (ev["date"] <= Z) & ~ev["pre"]]     # ~pre: gates.evaluate leaves out arrays price is already inside


def gate(which: str = "overlap") -> None:
    ok_gate, ok_b = True, True
    print(f"gate on the {which} tables" + (" (SPXUSD thinned, NSXUSD as built)" if which == "thin" else ""))
    fut, cfd = {}, {}
    for sym in PAIRS:
        fut[sym] = _load(T.OUT, sym)                     # liq table = the same array rows as the arrays table, plus r_l
        fut[sym] = fut[sym][(fut[sym]["tf"] == "15m") & fut[sym]["type"].isin(PROMOTED)]
        cfd[sym] = _load(OUT / (which if sym == "ES" else "overlap"), sym)
        f, c = fut[sym].query(Q_BASE + " and ctrl == 0"), cfd[sym].query(Q_BASE + " and ctrl == 0")
        ratio = len(c) / len(f)
        a1 = TOL["count_lo"] <= ratio <= TOL["count_hi"]
        tol = pd.Timedelta(minutes=TOL["match_minutes"])
        key = ["dir", "type"]
        fs, cs = f.sort_values("ts")[["ts", *key]].copy(), c.sort_values("ts")[["ts", *key]].copy()
        fs["ts"], cs["ts"] = fs["ts"].astype("datetime64[ns, America/New_York]"), cs["ts"].astype("datetime64[ns, America/New_York]")   # one time unit for merge_asof
        cs2, fs2 = cs.assign(ts_c=cs["ts"]), fs.assign(ts_f=fs["ts"])
        mf = pd.merge_asof(fs, cs2, on="ts", by=key, tolerance=tol, direction="nearest")["ts_c"].notna().mean()
        mc = pd.merge_asof(cs, fs2, on="ts", by=key, tolerance=tol, direction="nearest")["ts_f"].notna().mean()
        a2 = mf >= TOL["match_min"] and mc >= TOL["match_min"]
        ok_gate &= a1 and a2
        print(f"{sym}: A1 base rows futures {len(f)}, CFD {len(c)}, ratio {ratio:.3f}: {'PASS' if a1 else 'FAIL'}")
        print(f"{sym}: A2 futures rows with a CFD touch within {TOL['match_minutes']} min {mf:.1%}, CFD rows with a futures touch {mc:.1%}: {'PASS' if a2 else 'FAIL'}")
    F, C = pd.concat(fut.values()), pd.concat(cfd.values())

    def mean(d, q, col, ctrl=0):
        x = d.query(q + f" and ctrl == {ctrl}")[col].dropna()
        return float(x.mean()), len(x)

    (rf, nf), (rc, nc) = mean(F, Q_H0100, "r_b"), mean(C, Q_H0100, "r_b")
    a3 = abs(rc - rf) <= TOL["rb_abs"]
    ok_gate &= a3
    print(f"A3 H0100 query, r_b before costs, ES + NQ: futures {rf:+.4f} R ({nf}), CFD {rc:+.4f} R ({nc}), difference {rc - rf:+.4f}: {'PASS' if a3 else 'FAIL'} (tolerance {TOL['rb_abs']})")
    for sym in PAIRS:
        print(f"   {sym}: futures {mean(fut[sym], Q_H0100, 'r_b')[0]:+.4f}, CFD {mean(cfd[sym], Q_H0100, 'r_b')[0]:+.4f}")
    (rf0, nf0), (rc0, nc0) = mean(F, Q_BASE, "r_b"), mean(C, Q_BASE, "r_b")
    a3b = abs(rc0 - rf0) <= TOL["rb_abs"]
    ok_gate &= a3b
    print(f"A3b base query (H0065), r_b before costs, ES + NQ: futures {rf0:+.4f} R ({nf0}), CFD {rc0:+.4f} R ({nc0}), difference {rc0 - rf0:+.4f}: {'PASS' if a3b else 'FAIL'} (tolerance {TOL['rb_abs']})")
    for sym in PAIRS:
        print(f"   {sym}: futures {mean(fut[sym], Q_BASE, 'r_b')[0]:+.4f}, CFD {mean(cfd[sym], Q_BASE, 'r_b')[0]:+.4f}")
    # not gated: the CFD stop at the futures stop's share of the traded price
    ms = []
    for sym in PAIRS:
        fl = E.load(sym)["close"]
        fl = fl[(fl.index.hour * 60 + fl.index.minute) == 959]
        cframe = cfd_frame(sym, which if sym == "ES" else "overlap")
        cl = cframe["close"]
        cl = cl[(cl.index.hour * 60 + cl.index.minute) == 959]
        k = (pd.Series(fl.to_numpy(), index=fl.index.tz_localize(None).normalize()) / pd.Series(cl.to_numpy(), index=cl.index.tz_localize(None).normalize())).dropna().shift(1)
        c = cfd[sym].query(Q_H0100 + " and ctrl == 0")
        ms.append(matched_stop(cframe, c, k))
    ms = np.concatenate(ms)
    print(f"   not gated, CFD stop at the futures stop's share of the traded price: {np.nanmean(ms):+.4f} R ({int(np.isfinite(ms).sum())})")
    (rfc, _), (rcc, _) = mean(F, Q_BASE, "r_b", 1), mean(C, Q_BASE, "r_b", 1)
    print(f"A4 random-level control of the base query, r_b before costs: futures {rfc:+.4f} R, CFD {rcc:+.4f} R (printed, not gated)")
    (lf, n1), (lc, n2) = mean(F, Q_H0188, "r_l"), mean(C, Q_H0188, "r_l")
    b1 = TOL["count_lo"] <= n2 / n1 <= TOL["count_hi"]
    b2 = abs(lc - lf) <= TOL["rl_abs"]
    ok_b = b1 and b2
    print(f"B1 H0188 query rows with a liquidity target: futures {n1}, CFD {n2}, ratio {n2 / n1:.3f}: {'PASS' if b1 else 'FAIL'}")
    print(f"B2 r_l before costs: futures {lf:+.4f} R, CFD {lc:+.4f} R, difference {lc - lf:+.4f}: {'PASS' if b2 else 'FAIL'} (tolerance {TOL['rl_abs']})")
    (lfc, _), (lcc, _) = mean(F, Q_H0188, "r_l", 1), mean(C, Q_H0188, "r_l", 1)
    print(f"   random-level control r_l: futures {lfc:+.4f} R, CFD {lcc:+.4f} R (printed)")
    print(f"GATE (A1, A2, A3, A3b): {'PASS' if ok_gate else 'FAIL'}.  H0188 extra (B1, B2): {'PASS' if ok_b else 'FAIL'}.")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "build":
        build(sys.argv[2])
    elif cmd == "gate":
        gate(sys.argv[2] if len(sys.argv) > 2 else "overlap")
    else:
        selftest()
