"""Improvement loop, step 2: context columns for the event table (docs/improvement_loop_design_2026-12-02.md, section 3 B / B2).

A separate step keyed on the event rows: it reads events_{SYM}.parquet and writes ctx_{SYM}.parquet with the SAME row order,
so the base table is never rebuilt. `load_events` in stage2.py joins the two side by side.

    python3 runs/loop/enrich.py ES        # about 2 minutes a market

Every column uses only what is known before the touch bar (bars up to the minute before it, and the entry price, which is
the array's edge). Columns ending in a trade-side meaning are ALIGNED with the event's direction: 1 = the reading favours
the trade, 0 = it does not, -1 = not known at that time (for example the 08:30 open before 08:30).

Definitions (all "our interpretation" where ICT leaves judgment):
- mid_disc / o830_disc / wk_disc: a long below (a short above) the midnight / 08:30 / weekly open.
- pd_pos, pd20_pos: where the entry sits in the previous day's / last 20 days' range (0 = low, 1 = high);
  pd_disc / pd20_disc: a long in the lower half, a short in the upper half.
- swept / swept_opp: the previous day's low (for a long; high for a short) was already traded through this session
  before the touch / the same for the side the trade aims at.
- on_swept: the same for the overnight (18:00-09:30) low / high, touches from 09:30 only. asia_swept: the 20:00-00:00 range.
- smt_al: in the 60 minutes before the touch one of ES / NQ / YM made a new session low (session from 18:00) and another
  did not (bullish; highs for bearish). 1 = in the trade's direction, -1 = against, 0 = none. smt_self = 1 when this market
  is the one that held.
- dxy_al: the dollar index moved against the trade's market over the last 60 minutes (down for a long) = 1, with it = -1.
  dxy_div = 1 when this market made a new session extreme against the trade in the last 60 minutes and the dollar did not
  make the matching opposite extreme. Spot DXY 1m, 2019-2025 only; -1 / 0 outside those years (dxy_ok = 0).
- lsw60: in the 5 minutes before the touch price made a new 60-minute low (for a long; high for a short), measured against
  the 60 bars before those 5. ext60_15: the adverse extreme of the last 60 minutes is at most 15 minutes old (the
  entry-minute study's ext60_age <= 15). brk60_10: in the 10 minutes before the touch price broke the favourable
  60-minute extreme (a breakout in the trade's direction). on_swept_opp: the overnight extreme on the target side is taken.
- news_big: NFP, CPI or FOMC day. news_any: any release in data/mentorship/macro_risk_dates.csv.
- b_<col>: the engine bias column (built at the 09:30 cut) times the direction, touches from 09:30 only, else 0.
- nest60 / nest240 / nestD: the entry price sits inside a live 60m / 240m / daily array of the same side (gap, inversion gap,
  order block, breaker or volume imbalance; live = known, inside its life, and its far edge not yet traded through).
  Computed for 5m and 15m rows only, 0 elsewhere.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import events as E  # noqa: E402

BIAS = Path("/mnt/project-files/mentorship/runs/bias_direction_2026-11-16")
DXY = Path("/mnt/project-files/mentorship/data/dxy/spot_dxy_1m_close_2019-2025_NYtime.csv.gz")
MACRO = E.ROOT / "data" / "mentorship" / "macro_risk_dates.csv"
SYMS = ("ES", "NQ", "YM")
BIAS_COLS = ["react", "draw", "pd", "combo", "draw_ord", "bc_D", "bc_W", "flip", "pd20", "iof", "combo2", "wk_bias", "ob_mt",
             "mwd", "wk_dir", "nwog_bias", "draw_pd", "qs_trend"]
SMT_N = 60
NEST_TYPES = ("fvg", "ifvg", "ob", "breaker", "vi")
NEST_TFS = {"60m": "nest60", "240m": "nest240", "D": "nestD"}


def _ns(idx) -> np.ndarray:
    return pd.DatetimeIndex(idx).tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]").astype("int64")


def _prev(x: pd.Series, key: np.ndarray) -> np.ndarray:
    """The value at the bar before, inside the same group (NaN on a group's first bar)."""
    return x.groupby(key).shift(1).to_numpy()


def new_extremes(frames: dict[str, pd.DataFrame], n: int = SMT_N) -> tuple[pd.DatetimeIndex, dict, dict]:
    """On the union 1m grid: for each market, did the session low (high) at the bar before t undercut (exceed) the session
    low (high) n bars earlier in the same session? Returns (grid, new_low[sym], new_high[sym]) as bool arrays."""
    grid = frames[SYMS[0]].index
    for s in SYMS[1:]:
        grid = grid.union(frames[s].index)
    key = E.trade_date(grid)
    lo, hi = {}, {}
    for s in SYMS:
        f = frames[s].reindex(grid)
        rl = f["low"].groupby(key).cummin()
        rh = f["high"].groupby(key).cummax()
        a_l, b_l = rl.groupby(key).shift(1), rl.groupby(key).shift(1 + n)
        a_h, b_h = rh.groupby(key).shift(1), rh.groupby(key).shift(1 + n)
        lo[s] = (a_l < b_l).to_numpy()
        hi[s] = (a_h > b_h).to_numpy()
    return grid, lo, hi


def load_dxy() -> pd.Series:
    d = pd.read_csv(DXY)
    ts = pd.to_datetime(d["ts_ny"]).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
    s = pd.Series(d["dxy_spot_close"].to_numpy(float), index=pd.DatetimeIndex(ts))
    s = s[s.index.notna()]
    return s[~s.index.duplicated()].sort_index()


def bar_features(sym: str, df1: pd.DataFrame, grid, new_lo, new_hi, dxy: pd.Series) -> pd.DataFrame:
    """One row per 1m bar of `sym`: everything a touch AT that bar may know (nothing from the bar itself but its time)."""
    idx = df1.index
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    td = E.trade_date(idx)
    o, h, l = df1["open"], df1["high"], df1["low"]
    out = pd.DataFrame(index=idx)
    # opens
    first_mod = pd.Series(mod, index=idx).groupby(cal).transform("first").to_numpy()
    out["mid_open"] = np.where(first_mod < 120, o.groupby(cal).transform("first").to_numpy(), np.nan)
    late = mod >= 510
    o830 = o.where(late).groupby(cal).transform("first").to_numpy()
    out["o830"] = np.where(late, o830, np.nan)
    wk = pd.DatetimeIndex(td).to_period("W-FRI").astype(str).to_numpy()
    out["wk_open"] = o.groupby(wk).transform("first").to_numpy()
    # previous day and 20-day range (trading days from 18:00)
    daily = df1.groupby(td).agg(high=("high", "max"), low=("low", "min"))
    for name, ser in (("pdh", daily["high"].shift(1)), ("pdl", daily["low"].shift(1)),
                      ("hi20", daily["high"].shift(1).rolling(20).max()), ("lo20", daily["low"].shift(1).rolling(20).min())):
        out[name] = ser.reindex(td).to_numpy()
    # session extremes before this bar
    out["run_hi"] = _prev(h.groupby(td).cummax(), td)
    out["run_lo"] = _prev(l.groupby(td).cummin(), td)
    night = (mod >= 1080) | (mod < 570)
    out["onh"] = h.where(night).groupby(td).transform("max").to_numpy()
    out["onl"] = l.where(night).groupby(td).transform("min").to_numpy()
    rth = (mod >= 570) & (mod < 1080)
    out["rth_hi"] = np.where(rth, _prev(h.where(rth).groupby(td).cummax(), td), np.nan)
    out["rth_lo"] = np.where(rth, _prev(l.where(rth).groupby(td).cummin(), td), np.nan)
    asia = mod >= 1200
    out["asia_h"] = h.where(asia).groupby(td).transform("max").to_numpy()
    out["asia_l"] = l.where(asia).groupby(td).transform("min").to_numpy()
    day = mod < 1080
    out["day_hi"] = np.where(day, _prev(h.where(day).groupby(td).cummax(), td), np.nan)
    out["day_lo"] = np.where(day, _prev(l.where(day).groupby(td).cummin(), td), np.nan)
    # SMT: this market's and the group's new session extremes in the last SMT_N minutes
    pos = grid.get_indexer(idx)
    lows = np.vstack([new_lo[s][pos] for s in SYMS])
    highs = np.vstack([new_hi[s][pos] for s in SYMS])
    out["smt_bull"] = lows.any(0) & ~lows.all(0)
    out["smt_bear"] = highs.any(0) & ~highs.all(0)
    out["self_lo"] = new_lo[sym][pos]
    out["self_hi"] = new_hi[sym][pos]
    # DXY on this market's grid (last quote carried at most 5 minutes), read at the bar before
    dx = dxy.reindex(idx.union(dxy.index)).ffill(limit=5).reindex(idx)
    out["dxy_chg"] = (dx.shift(1) - dx.shift(1 + SMT_N)).to_numpy()
    rl, rh = dx.groupby(td).cummin(), dx.groupby(td).cummax()
    out["dxy_new_lo"] = (rl.groupby(td).shift(1) < rl.groupby(td).shift(1 + SMT_N)).to_numpy()
    out["dxy_new_hi"] = (rh.groupby(td).shift(1) > rh.groupby(td).shift(1 + SMT_N)).to_numpy()
    out["dxy_ok"] = out["dxy_chg"].notna().to_numpy()
    # fresh 60-minute extremes just before the touch (entry-minute study, runs/ict_entry_minute_2026-12-02): bars t-5..t-1
    # against the 60 bars before them; the last 15 bars against the 45 before; and a break the other way in bars t-10..t-1
    out["lsw_lo"] = (l.rolling(5).min().shift(1) < l.rolling(60).min().shift(6)).to_numpy()
    out["lsw_hi"] = (h.rolling(5).max().shift(1) > h.rolling(60).max().shift(6)).to_numpy()
    out["ext15_lo"] = (l.rolling(15).min().shift(1) <= l.rolling(45).min().shift(16)).to_numpy()
    out["ext15_hi"] = (h.rolling(15).max().shift(1) >= h.rolling(45).max().shift(16)).to_numpy()
    out["brk_hi"] = (h.rolling(10).max().shift(1) > h.rolling(60).max().shift(11)).to_numpy()
    out["brk_lo"] = (l.rolling(10).min().shift(1) < l.rolling(60).min().shift(11)).to_numpy()
    out["mod"] = mod
    out["cal"] = cal
    return out


def htf_zones(df1: pd.DataFrame, ts_ns: np.ndarray, tf: str):
    """Live windows of the higher-timeframe arrays: (kind, top, bottom, first 1m index known, first 1m index dead)."""
    mins, life = E.TFS[tf]
    b = E.bars(df1, mins)
    ends = _ns(b["end"]) if getattr(b["end"].dt, "tz", None) is not None else b["end"].values.astype("datetime64[ns]").astype("int64")
    h, l = df1["high"].to_numpy(float), df1["low"].to_numpy(float)
    n, out = len(h), []
    for typ, z in E.detect(b, tf):
        if typ not in NEST_TYPES:
            continue
        k0 = int(np.searchsorted(ts_ns, ends[z.i]))
        if k0 >= n:
            continue
        end = min(n, k0 + life)
        dead = (l[k0:end] < z.bottom) if z.kind == "bull" else (h[k0:end] > z.top)
        k1 = k0 + int(np.argmax(dead)) if dead.any() else end
        out.append((1 if z.kind == "bull" else -1, float(z.top), float(z.bottom), k0, k1))
    return out


def nesting(ev: pd.DataFrame, e: np.ndarray, df1: pd.DataFrame, ts_ns: np.ndarray) -> dict[str, np.ndarray]:
    use = np.flatnonzero(ev["tf"].isin(["5m", "15m"]).to_numpy())
    order = use[np.argsort(e[use], kind="stable")]
    es, px, d = e[order], ev["entry"].to_numpy(float)[order], ev["dir"].to_numpy()[order]
    res = {}
    for tf, col in NEST_TFS.items():
        flag = np.zeros(len(order), bool)
        for kind, top, bot, k0, k1 in htf_zones(df1, ts_ns, tf):
            a, b = np.searchsorted(es, k0, "left"), np.searchsorted(es, k1, "left")   # touches from k0, before the zone dies
            if a < b:
                flag[a:b] |= (d[a:b] == kind) & (px[a:b] >= bot) & (px[a:b] <= top)
        full = np.zeros(len(ev), np.int8)
        full[order] = flag
        res[col] = full
    return res


def enrich(sym: str, folder: Path = E.OUT, frames=None) -> pd.DataFrame:
    t0 = time.time()
    frames = frames or {s: E.load(s) for s in SYMS}
    df1 = frames[sym]
    ev = pd.read_parquet(folder / f"events_{sym}.parquet", columns=["tf", "dir", "ts", "entry", "mod"])
    ts_ns = _ns(df1.index)
    e = np.searchsorted(ts_ns, _ns(ev["ts"]))
    assert (ts_ns[e] == _ns(ev["ts"])).all(), "event times must be 1m bar times"
    grid, new_lo, new_hi = new_extremes(frames)
    f = bar_features(sym, df1, grid, new_lo, new_hi, load_dxy()).iloc[e].reset_index(drop=True)
    print(f"{sym}: bar features {time.time() - t0:.0f}s", flush=True)
    d, p, mod = ev["dir"].to_numpy(), ev["entry"].to_numpy(float), ev["mod"].to_numpy()
    long = d > 0
    ctx = pd.DataFrame(index=ev.index)

    def side(level: np.ndarray) -> np.ndarray:           # 1 = the trade is on the cheap side of `level`, -1 = level unknown
        return np.where(np.isnan(level), -1, ((p - level) * d < 0)).astype(np.int8)

    def taken(lo_run, lo_lvl, hi_run, hi_lvl, want_long: np.ndarray) -> np.ndarray:
        """1 when the low side (for a long) / high side (for a short) was traded through before the touch."""
        lo_t, hi_t = f[lo_run].to_numpy() < f[lo_lvl].to_numpy(), f[hi_run].to_numpy() > f[hi_lvl].to_numpy()
        known = ~(np.isnan(f[lo_run].to_numpy()) | np.isnan(f[lo_lvl].to_numpy()))
        return np.where(known, np.where(want_long, lo_t, hi_t), -1).astype(np.int8)

    ctx["mid_disc"], ctx["o830_disc"], ctx["wk_disc"] = side(f["mid_open"].to_numpy()), side(f["o830"].to_numpy()), side(f["wk_open"].to_numpy())
    for pos_col, disc, lo, hi in (("pd_pos", "pd_disc", "pdl", "pdh"), ("pd20_pos", "pd20_disc", "lo20", "hi20")):
        rng = (f[hi] - f[lo]).to_numpy()
        pos = np.where(rng > 0, (p - f[lo].to_numpy()) / np.where(rng > 0, rng, 1.0), np.nan)
        ctx[pos_col] = pos.astype(np.float32)
        ctx[disc] = np.where(np.isnan(pos), -1, np.where(long, pos < 0.5, pos > 0.5)).astype(np.int8)
    ctx["swept"] = taken("run_lo", "pdl", "run_hi", "pdh", long)
    ctx["swept_opp"] = taken("run_lo", "pdl", "run_hi", "pdh", ~long)
    ctx["on_swept"] = taken("rth_lo", "onl", "rth_hi", "onh", long)
    ctx["asia_swept"] = taken("day_lo", "asia_l", "day_hi", "asia_h", long)
    ctx["on_swept_opp"] = taken("rth_lo", "onl", "rth_hi", "onh", ~long)
    ctx["lsw60"] = np.where(long, f["lsw_lo"].to_numpy(), f["lsw_hi"].to_numpy()).astype(np.int8)
    ctx["ext60_15"] = np.where(long, f["ext15_lo"].to_numpy(), f["ext15_hi"].to_numpy()).astype(np.int8)
    ctx["brk60_10"] = np.where(long, f["brk_hi"].to_numpy(), f["brk_lo"].to_numpy()).astype(np.int8)
    bull, bear = f["smt_bull"].to_numpy(), f["smt_bear"].to_numpy()
    ctx["smt_al"] = (np.where(long, bull, bear).astype(np.int8) - np.where(long, bear, bull).astype(np.int8))
    ctx["smt_self"] = np.where(long, bull & ~f["self_lo"].to_numpy(), bear & ~f["self_hi"].to_numpy()).astype(np.int8)
    chg, ok = f["dxy_chg"].to_numpy(), f["dxy_ok"].to_numpy()
    ctx["dxy_ok"] = ok.astype(np.int8)
    ctx["dxy_al"] = np.where(ok, -np.sign(chg) * d, 0).astype(np.int8)
    ctx["dxy_div"] = (ok & np.where(long, f["self_lo"].to_numpy() & ~f["dxy_new_hi"].to_numpy(),
                                    f["self_hi"].to_numpy() & ~f["dxy_new_lo"].to_numpy())).astype(np.int8)
    cal = pd.DatetimeIndex(f["cal"])
    ctx["dow"] = cal.dayofweek.to_numpy().astype(np.int8)
    m = pd.read_csv(MACRO, comment="#")
    m["date"] = pd.to_datetime(m["date"])
    big = set(m.loc[m["tag"].isin(["nfp", "cpi", "fomc", "fomc_unscheduled"]), "date"])
    anyr = set(m.loc[m["time_et"].notna(), "date"])
    ctx["news_big"] = cal.isin(big).astype(np.int8)
    ctx["news_any"] = cal.isin(anyr).astype(np.int8)
    tab = pd.read_pickle(BIAS / f"table_{sym}.pkl")[BIAS_COLS]
    tab.index = pd.to_datetime(tab.index)
    b = tab.reindex(cal).to_numpy(float)
    b = np.where(np.isnan(b) | (mod < 570)[:, None], 0.0, b) * d[:, None]
    for j, c in enumerate(BIAS_COLS):
        ctx[f"b_{c}"] = b[:, j].astype(np.int8)
    for col, v in nesting(ev, e, df1, ts_ns).items():
        ctx[col] = v
    ctx["nest_any"] = (ctx[list(NEST_TFS.values())].sum(axis=1) > 0).astype(np.int8)
    print(f"{sym}: {len(ctx)} rows, {ctx.shape[1]} context columns, {time.time() - t0:.0f}s", flush=True)
    return ctx


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("syms", nargs="*", default=list(SYMS))
    ap.add_argument("--folder", default=str(E.OUT))
    a = ap.parse_args()
    frames = {s: E.load(s) for s in SYMS}
    for s in a.syms:
        enrich(s, Path(a.folder), frames).to_parquet(Path(a.folder) / f"ctx_{s}.parquet")
