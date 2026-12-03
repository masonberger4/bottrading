"""Improvement loop: ICT's Core Content index morning model in his order (cycle 38, D60;
docs/model_reviews/core_content.md M6 steps a-i and proposal 1). Bias first, then a three-index divergence scouted
05:00-09:30, then from 09:30 to 10:30 the first trade into an array that existed before 09:30, exit by time of day.
No new array detection: the entries are rows of the array table (events.py), re-traded with time exits.
One row per market, day and side. Written to .../loop/ccam/events_{SYM}.parquet; `enrich.py --folder .../loop/ccam`
adds the context columns. Only 2019-22 is built.

    python3 runs/loop/ccam.py                 # under a minute
    python3 runs/loop/ccam.py --power         # counts, costs and standard errors only, no mean of any outcome
    python3 runs/loop/ccam.py --lookahead     # 30 sampled days: bars from 09:30 mirrored, the day's flags must not change

Definitions (long side; shorts mirrored; "our interpretation" wherever ICT leaves judgment; fixed before any score):
- entry (step e): the FIRST real row of the array table that day and side with a touch from 09:30 to 10:29, of a 5m,
  15m or 60m fair value gap, order block (the down-close candle) or breaker that was known before 09:30
  (age_min > minutes since 09:30) and not already traded into when it became known (`pre` False). Ties at one minute:
  the higher timeframe, then fvg, ob, breaker. That row only CHOOSES the array and its near edge. The fill (D46,
  reviewer part 4): the first 1m bar from the touch bar on, before 10:30, that trades a tick THROUGH the near edge, at
  the edge, or at that bar's open if it opens beyond it. No such bar = no row. `touch_ts` = the table's touch bar,
  `fill_wait` = 1m bars from the touch to the fill. Every outcome is simulated from the fill bar.
- divergence (step c), read at 09:30 from bars before it: for each of ES, NQ, YM, L0 = its lowest low from 18:00 the
  evening before to 04:59, and "took" = its lowest low from 05:00 to 09:29 is at least a tick under L0. Bullish
  divergence = one or two of the three took their low and the rest did not (a market with no bars in either window
  that day makes the day undefined: n_took = -1). `n_took` = how many took (on the trade's side: lows for a long, highs
  for a short); `smt` = 1 when n_took is 1 or 2; `held` = 1 when THIS market did not take its low.
- bias (step a), from complete candles only: `b_d` = +1 when the previous session's close is above the close three
  sessions before it, -1 below (sessions from 18:00), times the trade's side. `b_4h` = the close of the 02:00-06:00
  4-hour candle against the close of the 4-hour candle 24 hours earlier, times the side. `bias` = 1 when both are +1.
  This is a plain stand-in for his "daily, then 4h order flow"; the six day profiles are not modelled.
- stop: ICT gives none. `r_c` / `r_d` / `r_b` use the loop's 0.20% of price. `r_a` uses one tick under this market's
  session low so far (18:00 to the bar before the fill), no row when that is not below the entry.
- exits (step i, "rely on time of day"): `r_c` = flat at the 10:59 close, no target. `r_d` = flat at the 10:29 close.
  `r_a` = flat at the 10:59 close. `r_b` = stop 0.20%, 2R, flat 15:59, from the same fill (kept so the loop's controls run).
  The entry bar can stop out.
- costs: $5 a side as R of the trade's risk (cost_b for r_b / r_c / r_d, cost_a for r_a).
- control (ctrl = 1): the mirrored trade (same entry, opposite side, same stop distance); this is also ICT-review
  placebo 2, "the same divergence with a coin-flip side". Placebo 1 = the same entry with no divergence (smt == 0).
Not modelled: the buy stop above the down-close candle's high and the turtle-soup entry under the swept low (step f),
London's stop run as a precondition, the PM session, volume.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "ccam"
SYMS = ("ES", "NQ", "YM")
TFS, TYPES = ["60m", "15m", "5m"], ["fvg", "ob", "breaker"]
T0, T1, X_D, X_C = 570, 630, 629, 659
YEARS = ("2018-12-01", "2022-12-31")
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120",
        "r_c", "r_d", "atype", "smt", "n_took", "held", "b_d", "b_4h", "bias", "touch_ts", "fill_wait"]


def frame(sym: str) -> pd.DataFrame:
    d = E.load(sym)
    return d[(d.index >= pd.Timestamp(YEARS[0], tz=d.index.tz)) & (d.index < pd.Timestamp(YEARS[1], tz=d.index.tz) + pd.Timedelta(days=1))]


def day_flags(frames: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Per market, indexed by trading date: took_lo / took_hi (bars before 09:30 only), n_lo / n_hi over the three
    markets, d_sign (previous close against three sessions before) and h4_sign (02:00-06:00 candle against 24h before)."""
    out = {}
    for s, d in frames.items():
        idx = d.index
        mod = (idx.hour * 60 + idx.minute).to_numpy()
        td = E.trade_date(idx)
        cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
        early = (cal < td) | (mod < 300)                    # 18:00 the evening before to 04:59
        win = (cal == td) & (mod >= 300) & (mod < T0)       # 05:00 to 09:29
        lo, hi = d["low"].to_numpy(float), d["high"].to_numpy(float)
        g = pd.DataFrame({"td": td, "l0": np.where(early, lo, np.nan), "h0": np.where(early, hi, np.nan),
                          "lw": np.where(win, lo, np.nan), "hw": np.where(win, hi, np.nan)}).groupby("td")
        f = pd.DataFrame({"l0": g["l0"].min(), "h0": g["h0"].max(), "lw": g["lw"].min(), "hw": g["hw"].max()})
        ok = f.notna().all(axis=1)
        f["took_lo"] = np.where(ok, f["lw"] <= f["l0"] - E.TICK[s], np.nan)
        f["took_hi"] = np.where(ok, f["hw"] >= f["h0"] + E.TICK[s], np.nan)
        close = d["close"].groupby(td).last()
        f["d_sign"] = np.sign(close.shift(1) - close.shift(4)).reindex(f.index)
        b4 = E.bars(d, 240)
        c4 = b4["close"]
        s4 = np.sign(c4 - c4.shift(6))
        at6 = s4[(b4.index.hour == 2)]                      # the 02:00-06:00 candle, complete at 06:00
        f["h4_sign"] = pd.Series(at6.to_numpy(), index=at6.index.tz_localize(None).normalize().values.astype("datetime64[D]")).reindex(f.index)
        out[s] = f
    lo_all = pd.concat([out[s]["took_lo"].rename(s) for s in frames], axis=1)
    hi_all = pd.concat([out[s]["took_hi"].rename(s) for s in frames], axis=1)
    n_lo = lo_all.sum(axis=1).where(lo_all.notna().all(axis=1), -1)
    n_hi = hi_all.sum(axis=1).where(hi_all.notna().all(axis=1), -1)
    for s in frames:
        out[s]["n_lo"], out[s]["n_hi"] = n_lo.reindex(out[s].index).fillna(-1), n_hi.reindex(out[s].index).fillna(-1)
    return out


def build(sym: str, frames: dict[str, pd.DataFrame], flags: dict[str, pd.DataFrame]) -> pd.DataFrame:
    t0 = time.time()
    df1 = frames[sym]
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    td = E.trade_date(idx)
    pos_at = lambda m: pd.Series(np.where(mod <= m, np.arange(len(idx)), -1)).groupby(cal).transform("max").to_numpy()   # noqa: E731
    flat_d, flat_c = pos_at(X_D), pos_at(X_C)
    _, sess_start = np.unique(td, return_index=True)
    start_of = sess_start[np.searchsorted(np.unique(td), td)]
    tick, rt_pts = E.TICK[sym], 2 * E.SIDE_USD / E.PT_USD[sym]
    ar = pd.read_parquet(E.OUT / f"events_{sym}.parquet")
    ar = ar[(ar["ctrl"] == 0) & (ar["date"] >= "2019-01-01") & (ar["date"] <= "2022-12-31") & ar["tf"].isin(TFS) & ar["type"].isin(TYPES)
            & (ar["mod"] >= T0) & (ar["mod"] < T1) & (ar["age_min"] > ar["mod"] - T0) & ~ar["pre"]].copy()
    ar["k_tf"], ar["k_ty"] = ar["tf"].map({t: i for i, t in enumerate(TFS)}), ar["type"].map({t: i for i, t in enumerate(TYPES)})
    ar = ar.sort_values(["ts", "k_tf", "k_ty"]).groupby(["date", "dir"], sort=True).head(1)
    f = flags[sym]
    rows, zid = [], 0
    for a in ar.itertuples():
        zid += 1
        e0 = int(idx.searchsorted(a.ts))
        d = int(a.dir)
        edge = float(a.top if d > 0 else a.bottom)
        day = np.datetime64(a.date, "D")
        if idx[e0] != a.ts or day not in f.index:
            continue
        e = e0
        while e < len(idx) and cal[e] == cal[e0] and mod[e] < T1 and not ((l[e] <= edge - tick) if d > 0 else (h[e] >= edge + tick)):
            e += 1
        if e >= len(idx) or cal[e] != cal[e0] or mod[e] >= T1 or flat_c[e] <= e:
            continue
        entry = min(edge, o[e]) if d > 0 else max(edge, o[e])
        fl = f.loc[day]
        n_took = int(fl["n_lo"] if d > 0 else fl["n_hi"])
        took = fl["took_lo"] if d > 0 else fl["took_hi"]
        b_d = int(d * fl["d_sign"]) if fl["d_sign"] == fl["d_sign"] else 0
        b_4h = int(d * fl["h4_sign"]) if fl["h4_sign"] == fl["h4_sign"] else 0
        s0 = int(start_of[e])
        ext = l[s0:e].min() if d > 0 else h[s0:e].max()
        risk_a = (entry - ext) * d + tick
        risk_b = E.FIX_PCT * entry
        fd, fc = int(flat_d[e]), int(flat_c[e])
        for ctrl, dd in ((0, d), (1, -d)):
            r_c, _, _ = E.simulate(h, l, c, e, fc, entry, entry - dd * risk_b, dd, rr=1e9)
            r_d = E.simulate(h, l, c, e, fd, entry, entry - dd * risk_b, dd, rr=1e9)[0] if fd > e else np.nan
            if (entry - ext) * d > 0:
                r_a, x_a, n_a = E.simulate(h, l, c, e, fc, entry, entry - dd * risk_a, dd, rr=1e9)
                cost_a = rt_pts / risk_a
            else:
                r_a, x_a, n_a, cost_a = np.nan, np.nan, np.nan, np.nan
            r_b, x_b, n_b = E.simulate(h, l, c, e, int(pos_at_flat[e]), entry, entry - dd * risk_b, dd)
            fwd = [(c[min(e + m, fc)] - entry) * dd / entry * 100 for m in (30, 60, 120)]
            rows.append((zid, ctrl, "am", a.tf, dd, idx[e], a.date, int(mod[e]), a.top, a.bottom, entry, a.height_pct, a.age_min, False,
                         risk_a / entry * 100, r_a, x_a, n_a, cost_a, r_b, x_b, n_b, rt_pts / risk_b, *fwd, r_c, r_d, a.type,
                         int(n_took in (1, 2)), n_took, int(took == 0) if took == took else 0, b_d, b_4h, int(b_d > 0 and b_4h > 0), a.ts, e - e0))
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = "am"
    print(f"{sym}: {len(ev)} rows, {time.time() - t0:.0f}s", flush=True)
    return ev


pos_at_flat = None


def _prep(frames):
    """The 15:59 flat bar of each 1m bar's calendar day, per market (for the control's r_b)."""
    out = {}
    for s, d in frames.items():
        mod = (d.index.hour * 60 + d.index.minute).to_numpy()
        cal = d.index.tz_localize(None).normalize().values.astype("datetime64[D]")
        out[s] = pd.Series(np.where(mod <= E.T_FLAT, np.arange(len(d)), -1)).groupby(cal).transform("max").to_numpy()
    return out


def power() -> None:
    def se(x: pd.DataFrame, col: str) -> float:
        x = x[x[col].notna()]
        net = x[col] - x["cost_a" if col == "r_a" else "cost_b"]
        g = net.groupby(x["date"].values)
        infl = (g.sum() - net.mean() * g.count()) / len(x)
        return float(np.sqrt((infl ** 2).sum()))
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in SYMS], ignore_index=True)
    ev = ev[ev["ctrl"] == 0]
    print("entries", len(ev), "by n_took", ev["n_took"].value_counts().sort_index().to_dict(), "bias", ev["bias"].value_counts().to_dict(),
          "array", ev.groupby(["tf", "atype"]).size().to_dict())
    for name, q in (("model: bias and divergence", "bias == 1 and smt == 1"), ("model, ES only", "bias == 1 and smt == 1 and sym == 'ES'"),
                    ("no divergence, bias", "bias == 1 and smt == 0"), ("divergence, no bias", "bias == 0 and smt == 1"), ("all", "dir != 0")):
        x = ev.query(q)
        print(f"{name:<28}: entries {len(x):>5}, dates {x['date'].nunique():>4}, by market {x.groupby('sym').size().to_dict()}, r_a rows {int(x['r_a'].notna().sum())}, "
              f"median cost_b {x['cost_b'].median():.3f} R, median cost_a {x['cost_a'].median():.3f} R, standard error (R): r_c {se(x, 'r_c'):.3f}, r_d {se(x, 'r_d'):.3f}, r_a {se(x, 'r_a'):.3f}, r_b {se(x, 'r_b'):.3f}")


def lookahead(n: int = 30) -> None:
    frames = {s: frame(s) for s in SYMS}
    base = day_flags(frames)
    days = np.random.default_rng(2).choice(base["ES"].index[(base["ES"].index >= np.datetime64("2019-01-10"))], n, replace=False)
    bad = 0
    for D in days:
        alt = {}
        for s, d in frames.items():
            mod = (d.index.hour * 60 + d.index.minute).to_numpy()
            cal = d.index.tz_localize(None).normalize().values.astype("datetime64[D]")
            m = (cal == D) & (mod >= T0)
            x = d.copy()
            if m.any():
                ref = float(d["close"].to_numpy()[np.flatnonzero(m)[0] - 1])
                for a, b in (("open", "open"), ("close", "close"), ("high", "low"), ("low", "high")):
                    x.loc[m, a] = 2 * ref - d.loc[m, b].to_numpy()
            alt[s] = x
        new = day_flags(alt)
        ok = all(base[s].loc[[D]].equals(new[s].loc[[D]]) for s in SYMS)
        bad += not ok
        print(D, "OK" if ok else "DIFF", flush=True)
    print("bad", bad)


if __name__ == "__main__":
    if "--power" in sys.argv:
        power()
    elif "--lookahead" in sys.argv:
        lookahead()
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        fr = {s: frame(s) for s in SYMS}
        flat_all = _prep(fr)
        fl = day_flags(fr)
        for s in SYMS:
            pos_at_flat = flat_all[s]
            build(s, fr, fl).to_parquet(OUT / f"events_{s}.parquet")
