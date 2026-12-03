"""Improvement loop: ICT's scale-out exit on the OTE tables already built (cycle 33, D57; OTE Pattern Recognition review,
docs/model_reviews/ote_pattern_recognition.md section 4, proposal P2). No new events: every row of the `ote` and `oter`
tables keeps its fill and its stop and gets two more outcomes, written NEXT TO the table as exits_{SYM}.parquet (the
event and context files are not touched, so old rows re-score exactly).

    python3 runs/loop/scaleout.py            # adds exits_{SYM}.parquet to .../loop/ote and .../loop/oter
    python3 runs/loop/scaleout.py --power    # counts and standard errors only, no mean of any outcome

Definitions ("our interpretation" where ICT leaves judgment; fixed before any score):
- the leg: origin and end as the table has them (`top`, `bottom`, the real row's `dir`); H = its height.
- entry and first stop: unchanged (limit at the level, stop one tick beyond the origin). R is always on that first risk.
- targets: a quarter of the position off at each of the -0.5, -1, -1.5 and -2 projections of the leg, i.e. the leg's
  end plus 0.5 H, 1 H, 1.5 H, 2 H (ICT: "half, one, one and a half and two standard deviations", all out at -2).
  The leg's own end is NOT a target (ICT: an optional first bite only). His 15-pip minimum for the first partial is a
  forex number and is not applied to index futures. No rounding of targets, no liquidity override.
- stop steps, two readings of V1 43:06 "reducing your risk on your stop to about mid point of the range":
  `r_i`: after the first partial the stop goes to the middle of the LEG (50%). For a 61.8% fill that is 0.118 H better
         than the entry, so the later step "to the entry after the second partial" can only loosen it and is not taken
         (a stop never moves back).
  `r_j`: after the first partial the stop goes HALFWAY between the entry and the first stop (risk halved), after the
         second partial to the entry.
- order inside a 1m bar: the stop that was live when the bar opened is checked first (a bar that touches it and a
  target is a stop). A target hit moves the stop from the NEXT bar. No target can fill on the entry bar. Several
  targets can fill in one bar. Stops fill at the stop price.
- time exit: what is left is closed at the table's own flat bar (15:59 of the entry day for `ote` 15m / 60m and `oter`
  on / am / as / lo / pd). Swing rows (`ote` 240m / D, `oter` pw) get no r_i / r_j (NaN).
- costs: the table's `cost_a` (every contract is bought once and sold once whichever target takes it off).
- control rows (ctrl = 1): the mirrored trade with the same distances, as in the tables.
- `x_i`, `x_j`: number of partials taken (0 to 4).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

ROOT = E.OUT.parent
TABLES = {"ote": ("15m", "60m"), "oter": ("on", "am", "as", "lo", "pd")}
PROJ = (0.5, 1.0, 1.5, 2.0)


def sim_scale(h, l, c, e: int, end: int, entry: float, d: int, risk: float, tg, steps):
    """Scale-out trade from 1m bar e to the flat bar `end`. `tg`: favourable distances from the entry of the equal
    partials, rising. `steps[k]`: where the stop sits after partial k + 1, as a favourable distance from the entry
    (negative = still at risk); the stop only ever moves in the trade's favour. Returns (R before costs, partials taken,
    bars held)."""
    if d > 0:
        fav, adv = h[e:end + 1] - entry, l[e:end + 1] - entry
    else:
        fav, adv = entry - l[e:end + 1], entry - h[e:end + 1]
    fav = fav.copy()
    fav[0] = -np.inf                                   # no target on the entry bar
    q = 1.0 / len(tg)
    stop, k, r, i, n = -risk, 0, 0.0, 0, len(fav)
    while True:
        s_hit, t_hit = adv[i:] <= stop, fav[i:] >= tg[k]
        si = int(np.argmax(s_hit)) if s_hit.any() else -1
        ti = int(np.argmax(t_hit)) if t_hit.any() else -1
        if si >= 0 and (ti < 0 or si <= ti):
            return r + (len(tg) - k) * q * stop / risk, k, i + si
        if ti < 0:
            return r + (len(tg) - k) * q * (c[end] - entry) * d / risk, k, n - 1
        j = i + ti
        while k < len(tg) and fav[j] >= tg[k]:
            r += q * tg[k] / risk
            if k < len(steps):
                stop = max(stop, steps[k])
            k += 1
        if k == len(tg):
            return r, k, j
        i = j + 1
        if i >= n:
            return r + (len(tg) - k) * q * (c[end] - entry) * d / risk, k, n - 1


def rescore(sym: str, table: str) -> pd.DataFrame:
    ev = pd.read_parquet(ROOT / table / f"events_{sym}.parquet")
    df1 = E.load(sym)
    idx = df1.index
    h, l, c = (df1[k].to_numpy(float) for k in ("high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(len(idx)), -1)).groupby(cal).transform("max").to_numpy()
    pos = idx.get_indexer(pd.DatetimeIndex(ev["ts"]))
    assert (pos >= 0).all(), f"{table} {sym}: a fill time is not in the 1m data"
    tick = E.TICK[sym]
    out = np.full((len(ev), 4), np.nan)
    day = ev["tf"].isin(TABLES[table]).to_numpy()
    dirs, ctrl, top, bot, ent = (ev[k].to_numpy() for k in ("dir", "ctrl", "top", "bottom", "entry"))
    for n in np.flatnonzero(day):
        dd = int(dirs[n])
        d = -dd if ctrl[n] else dd                     # the real leg's direction
        org, ext = (bot[n], top[n]) if d > 0 else (top[n], bot[n])
        H = top[n] - bot[n]
        entry = float(ent[n])
        risk = (entry - (org - d * tick)) * d
        to_end = (ext - entry) * d
        tg = [to_end + p * H for p in PROJ]
        mid = ((org + ext) / 2 - entry) * d            # the leg's 50%, as a favourable distance from the entry
        e = int(pos[n])
        end = int(flat_of_day[e])
        ri, xi, _ = sim_scale(h, l, c, e, end, entry, dd, risk, tg, (mid,))
        rj, xj, _ = sim_scale(h, l, c, e, end, entry, dd, risk, tg, (-risk / 2, 0.0))
        out[n] = (ri, xi, rj, xj)
    return pd.DataFrame(out, columns=["r_i", "x_i", "r_j", "x_j"], index=ev.index)


def power() -> None:
    """Counts and the day-clustered standard error of each outcome on 2019-22 real rows. No mean of any outcome."""
    for table, tfs in TABLES.items():
        ev = pd.concat([pd.concat([pd.read_parquet(ROOT / table / f"events_{s}.parquet"), pd.read_parquet(ROOT / table / f"exits_{s}.parquet")],
                                  axis=1) for s in ("ES", "NQ", "YM")], ignore_index=True)
        ev = ev[(ev["ctrl"] == 0) & (ev["type"] == "f618") & (ev["date"] >= "2019-01-01") & (ev["date"] <= "2022-12-31")]
        for tf in tfs:
            x = ev[ev["tf"] == tf]
            for col in ("r_a", "r_i", "r_j"):
                s = x.groupby("date")[col].sum()
                se = float(np.sqrt(((s - s.mean()) ** 2).sum()) / len(x)) if len(x) else float("nan")
                print(f"{table} {tf} f618 {col}: events {len(x)}, days {len(s)}, standard error {se:.3f} R, "
                      f"an edge of 0.05 R gives t {0.05 / se:.1f}")


if __name__ == "__main__":
    if "--power" in sys.argv:
        power()
    else:
        for table in TABLES:
            for s in ("ES", "NQ", "YM"):
                x = rescore(s, table)
                x.to_parquet(ROOT / table / f"exits_{s}.parquet")
                print(f"{table} {s}: {int(x['r_i'].notna().sum())} of {len(x)} rows re-scored", flush=True)
