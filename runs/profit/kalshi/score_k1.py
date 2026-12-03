"""Scores PREREG_K1.md (Kalshi favorites as a maker). Run ONCE on the real results; do not run again to choose.

    python -m runs.profit.kalshi.score_k1 shards          # tape -> 16 shards by ticker (no outcome is read)
    python -m runs.profit.kalshi.score_k1 positions       # shards -> one row per (market, band): orders and fills
    python -m runs.profit.kalshi.score_k1 counts          # position counts only (no outcome is read)
    python -m runs.profit.kalshi.score_k1 dry             # the whole scorer on coin-flip outcomes (a null check)
    python -m runs.profit.kalshi.score_k1 score           # THE RUN: joins real results, writes rows and registry

Everything up to `score` works from the tape alone. Results enter only in `load_outcomes`.
"""
from __future__ import annotations

import json
import sys
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

from runs.profit.kalshi import kalshi_data as K

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
import os
_DEV = os.environ.get("KALSHI_DEV", "")          # dev runs (mechanics on part of the tape) keep their own files
SHARDS = K.RAW.parent / ("shards" + _DEV)
POS = K.RAW.parent / f"positions{_DEV}.parquet"
NSH = 16
EPS = 1e-9
TAPE_END = pd.Timestamp("2025-12-31T23:59:59.999999Z")
HALF_B = pd.Timestamp("2025-05-01T00:00:00Z")
MAKER_FEE_FROM = pd.Timestamp("2025-04-01T00:00:00Z")
ORDER_USD = 1000.0

# band name -> (low, high, low inclusive, high inclusive); "lead" is PREREG_K1 section 4
BANDS = {
    "lead": (0.80, 0.97, True, True),
    "b50": (0.50, 0.80, True, False),
    "b80": (0.80, 0.90, True, False),
    "b90": (0.90, 0.97, True, True),
    "b97": (0.97, 1.00, False, False),
}
CATS = {
    "Sports": "Sports", "Crypto": "Crypto", "Financials": "Financials+Commodities",
    "Commodities": "Financials+Commodities", "Economics": "Economics", "Climate and Weather": "Weather",
    "Politics": "Politics+Elections", "Elections": "Politics+Elections", "Entertainment": "Entertainment+Mentions",
    "Mentions": "Entertainment+Mentions", "Social": "Entertainment+Mentions", "Culture": "Entertainment+Mentions",
}
OLD_SERIES = {"NASDAQ100": "Financials", "INX": "Financials"}      # by name; fixed before any outcome was read
CAT_ORDER = ["Sports", "Crypto", "Financials+Commodities", "Economics", "Weather", "Politics+Elections",
             "Entertainment+Mentions", "Other"]


# ---------------------------------------------------------------- tape -> shards
def build_shards() -> None:
    """One pass over the daily files; rows go to shard crc32(ticker) % NSH, a file per day and shard.
    Resumable: a day is marked done after its shard files are written."""
    days = K.tape_days()
    if _DEV:
        days = [p for p in days if p.name[:7] <= os.environ.get("KALSHI_DEV_TO", "2023-06")]
    (SHARDS / "done").mkdir(parents=True, exist_ok=True)
    n = 0
    for p in days:
        mark = SHARDS / "done" / (p.stem + ".ok")
        if mark.exists():
            continue
        df = pd.read_parquet(p)
        if len(df):
            df = df[~df["block"] & (df["ts"] <= TAPE_END)]
            cats = np.asarray(df["ticker"].cat.categories if hasattr(df["ticker"], "cat") else [])
            if len(cats):
                keep = ~np.char.startswith(cats.astype(str), "KXMVE")
                sh_of_cat = np.array([zlib.crc32(c.encode()) % NSH for c in cats])
                codes = df["ticker"].cat.codes.to_numpy()
                df = df.assign(ticker=df["ticker"].astype(str))
                ok = keep[codes]
                sh = sh_of_cat[codes]
                for k in range(NSH):
                    sub = df.loc[ok & (sh == k), ["ticker", "ts", "yes_price", "count", "taker_yes"]]
                    if len(sub):
                        d = SHARDS / f"{k:02d}"
                        d.mkdir(parents=True, exist_ok=True)
                        sub.to_parquet(d / f"{p.stem}.parquet", index=False)
                n += int(ok.sum())
        mark.write_text("ok")
        if p.stem.endswith("-01"):
            print(p.stem, "trades kept so far this run:", n, flush=True)


# ---------------------------------------------------------------- shards -> positions
def _first_true(flag: np.ndarray, code: np.ndarray, ncode: int) -> np.ndarray:
    """Index of the first True of flag within each code (rows sorted by code, then time); -1 if none."""
    idx = np.flatnonzero(flag)
    out = np.full(ncode, -1, dtype=np.int64)
    if len(idx):
        c = code[idx]
        first = np.r_[True, c[1:] != c[:-1]]
        out[c[first]] = idx[first]
    return out


def positions_of_shard(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (market, band) with an order: when, side, price, and when each fill model fills it."""
    df = df.sort_values(["ticker", "ts"], kind="stable").reset_index(drop=True)
    cat = df["ticker"].astype("category")
    code = cat.cat.codes.to_numpy()
    names = np.asarray(cat.cat.categories)
    n, nc = len(df), len(names)
    yes = df["yes_price"].to_numpy()
    cnt = df["count"].to_numpy()
    ty = df["taker_yes"].to_numpy()
    ts = df["ts"].to_numpy()
    mprice = np.where(ty, 1.0 - yes, yes)            # the price the resting side paid
    m_is_yes = ~ty                                   # the resting side bought YES when the taker bought NO
    idx = np.arange(n)
    last = np.r_[code[1:] != code[:-1], True]        # last trade of each market
    last_yes = np.full(nc, np.nan)
    last_yes[code[last]] = yes[last]
    first_ts = np.full(nc, np.datetime64("NaT", "ns"), dtype=ts.dtype)
    fst = np.r_[True, code[1:] != code[:-1]]
    first_ts[code[fst]] = ts[fst]
    ntr = np.bincount(code, minlength=nc)
    out = []
    for band, (lo, hi, lo_in, hi_in) in BANDS.items():
        inb = (mprice >= lo - EPS if lo_in else mprice > lo + EPS) & (mprice <= hi + EPS if hi_in else mprice < hi - EPS)
        i1 = _first_true(inb, code, nc)
        has = i1 >= 0
        if not has.any():
            continue
        p1 = np.where(has, mprice[np.maximum(i1, 0)], np.nan)
        s_yes = np.where(has, m_is_yes[np.maximum(i1, 0)], False)
        # per-row view of the market's order
        r_i1, r_p1, r_sy = i1[code], p1[code], s_yes[code]
        after = (r_i1 >= 0) & (idx > r_i1)
        sprice = np.where(r_sy, yes, 1.0 - yes)      # price of OUR side at every trade
        through = after & (sprice < r_p1 - EPS)
        ix = _first_true(through, code, nc)
        # contracts resting orders on our side took at exactly our price / at our price or lower, from the first trade
        ours = (r_i1 >= 0) & (idx >= r_i1) & (m_is_yes == r_sy)
        at_lvl = ours & (np.abs(mprice - r_p1) < EPS)
        at_or_thr = ours & (mprice <= r_p1 + EPS)
        c_lvl = np.where(at_lvl, cnt, 0.0)
        cum = np.cumsum(c_lvl)
        start = np.zeros(nc)
        start[code[fst]] = (cum - c_lvl)[fst]
        cum_mkt = cum - start[code]                  # cumulative within the market
        need = 10.0 * ORDER_USD / r_p1
        vflag = (r_i1 >= 0) & (idx >= r_i1) & ((cum_mkt >= need) | through)
        iv = _first_true(vflag, code, nc)
        cap_lvl = np.bincount(code, weights=c_lvl, minlength=nc)
        cap_thr = np.bincount(code, weights=np.where(at_or_thr, cnt, 0.0), minlength=nc)
        # all resting fills in the band (row 17), by side
        w = np.where(inb, cnt, 0.0)
        a_c_yes = np.bincount(code, weights=w * m_is_yes, minlength=nc)
        a_c_no = np.bincount(code, weights=w * ~m_is_yes, minlength=nc)
        a_cost = np.bincount(code, weights=w * mprice, minlength=nc)
        a_pq = np.bincount(code, weights=w * mprice * (1 - mprice), minlength=nc)
        k = np.flatnonzero(has)
        nat = np.datetime64("NaT", "ns")
        out.append(pd.DataFrame({
            "ticker": names[k], "band": band, "side_yes": s_yes[k], "price": p1[k],
            "t_touch": ts[i1[k]],
            "t_through": np.where(ix[k] >= 0, ts[np.maximum(ix[k], 0)], nat),
            "t_queue": np.where(iv[k] >= 0, ts[np.maximum(iv[k], 0)], nat),
            "cap_level": cap_lvl[k], "cap_through": cap_thr[k],
            "all_c_yes": a_c_yes[k], "all_c_no": a_c_no[k], "all_cost": a_cost[k], "all_pq": a_pq[k],
            "last_yes": last_yes[k], "first_trade": first_ts[k], "n_trades": ntr[k],
        }))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def build_positions() -> None:
    frames = []
    for k in range(NSH):
        files = sorted((SHARDS / f"{k:02d}").glob("*.parquet"))
        if not files:
            continue
        df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
        pos = positions_of_shard(df)
        frames.append(pos)
        print(f"shard {k:02d}: {len(df)} trades, {df['ticker'].nunique()} markets, {len(pos)} orders", flush=True)
    pos = pd.concat(frames, ignore_index=True)
    for c in ("t_touch", "t_through", "t_queue", "first_trade"):
        pos[c] = pd.to_datetime(pos[c], utc=True)
    pos.to_parquet(POS, index=False)
    print("orders:", len(pos), "markets:", pos["ticker"].nunique())


# ---------------------------------------------------------------- series: category and fees
def series_table() -> pd.DataFrame:
    ser = json.loads((K.RAW / "series.json").read_text())["series"]
    s = pd.DataFrame([{"series": x["ticker"], "category": x.get("category") or "", "fee_type": x.get("fee_type"),
                       "fee_mult": x.get("fee_multiplier")} for x in ser]).drop_duplicates("series")
    return s.set_index("series")


def maker_fee_rate(series: pd.Series, when: pd.Series) -> np.ndarray:
    """Maker fee per contract divided by p(1-p), for each (series, fill time). PREREG_K1 section 4:
    today's fee type applies from 2025-04-01; where the API's fee-change history (from 2025-10) shows the first
    change switching maker fees ON, none is charged before it; where it shows them switched OFF, they are
    charged from 2025-04-01 until then."""
    st = series_table()
    typ = series.map(st["fee_type"]).fillna("quadratic").astype(str)
    mult = pd.to_numeric(series.map(st["fee_mult"]), errors="coerce").fillna(1.0).to_numpy()
    mk_now = typ.str.contains("maker").to_numpy()
    start = np.full(len(series), MAKER_FEE_FROM.value, dtype="int64")
    end = np.full(len(series), np.iinfo("int64").max, dtype="int64")
    ch = pd.DataFrame(json.loads((K.RAW / "series_fee_changes.json").read_text()))
    ever = mk_now.copy()
    if len(ch):
        ch["ts"] = pd.to_datetime(ch["scheduled_ts"], utc=True, format="ISO8601").astype("int64")
        ch["mk"] = ch["fee_type"].str.contains("maker")
        first = ch.sort_values("ts").groupby("series_ticker").first()
        s_on = series.map(first[first["mk"]]["ts"]).to_numpy(dtype="float64")
        s_off = series.map(first[~first["mk"]]["ts"]).to_numpy(dtype="float64")
        on = ~np.isnan(s_on)
        start[on] = s_on[on].astype("int64")
        off = ~np.isnan(s_off) & ~mk_now
        end[off] = s_off[off].astype("int64")
        ever = ever | on | off
    w = pd.to_datetime(when, utc=True).astype("int64").to_numpy()
    charged = ever & (w >= start) & (w < end)
    return np.where(charged, 0.0175 * mult, 0.0)


# ---------------------------------------------------------------- outcomes (the only place results are read)
def load_outcomes(dry: bool) -> pd.DataFrame:
    """ticker -> YES value (1, 0 or the settlement value), close time, event. Sealed and unsettled markets get
    NaN here and are valued at their last traded price by the caller. dry=True never touches a result."""
    m = K.load_markets()
    m = m[~m["status"].isin(["not_in_archive", "no_record"])].copy()
    yes_val = pd.Series(np.nan, index=m.index)
    if not dry:
        r = m["result"]
        yes_val = np.where(r == "yes", 1.0, np.where(r == "no", 0.0, np.nan))
        sv = m["settle_value"]
        yes_val = pd.Series(np.where(np.isnan(yes_val) & sv.notna() & ~m["sealed"], sv, yes_val), index=m.index)
        yes_val[m["sealed"]] = np.nan
    return pd.DataFrame({"ticker": m["ticker"], "yes_val": np.asarray(yes_val, dtype=float), "close_time": m["close_time"],
                         "open_time": m["open_time"], "event": m["event_ticker"], "sealed": m["sealed"],
                         "sched_close": m["expected_expiration_time"]}).drop_duplicates("ticker")


def prepare(dry: bool) -> pd.DataFrame:
    pos = pd.read_parquet(POS)
    o = load_outcomes(dry)
    pos = pos.merge(o, on="ticker", how="left")
    pos["series"] = pos["ticker"].str.split("-").str[0]
    st = series_table()
    cat = pos["series"].map(st["category"])
    for pre, c in OLD_SERIES.items():             # retired series that the series list no longer carries
        cat = cat.where(cat.notna() | ~pos["series"].str.startswith(pre), c)
    pos["cat_raw"] = cat.fillna("(not listed)")
    pos["cat"] = cat.map(CATS).fillna("Other")
    pos["no_record"] = pos["close_time"].isna() & pos["sealed"].isna()
    if dry:                                       # fair coin at the entry price: every row should come out near zero
        h = np.array([zlib.crc32((t + b).encode()) for t, b in zip(pos["ticker"], pos["band"])]) / 2 ** 32
        p_yes = np.where(pos["side_yes"], pos["price"], 1 - pos["price"])
        pos["yes_val"] = (h < p_yes).astype(float)
        pos["marked"] = False
    else:
        pos["marked"] = pos["yes_val"].isna()
        pos["yes_val"] = pos["yes_val"].fillna(pos["last_yes"])     # open at the tape's end: last traded price
    pos["payoff"] = np.where(pos["side_yes"], pos["yes_val"], 1 - pos["yes_val"])
    ct = pos["close_time"].where(pos["close_time"] <= TAPE_END, TAPE_END).fillna(TAPE_END)
    pos["book_time"] = ct
    pos["close_day"] = ct.dt.floor("D")
    pos["event"] = pos["event"].fillna(pos["ticker"])
    return pos


# ---------------------------------------------------------------- statistics
def cl_t(r: np.ndarray, cl: np.ndarray):
    n = len(r)
    if n < 2:
        return np.nan, np.nan, 0
    mu = r.mean()
    s = pd.Series(r - mu).groupby(cl).sum().to_numpy()
    c = len(s)
    if c < 2:
        return mu, np.nan, c
    se = np.sqrt((s ** 2).sum() * c / (c - 1)) / n
    return mu, mu / se, c


def stats(d: pd.DataFrame, fill_col: str, price_add: float = 0.0, fee_all: bool = False) -> dict:
    """d: orders of one band; fill_col: the time column of the fill model."""
    d = d[d[fill_col].notna()].copy()
    if price_add:
        d = d[d["price"] + price_add <= 0.99 + EPS]
    if not len(d):
        return {"n": 0}
    p = d["price"].to_numpy() + price_add
    rate = np.full(len(d), 0.0175) if fee_all else maker_fee_rate(d["series"], d[fill_col])
    fee = rate * p * (1 - p)
    r = (d["payoff"].to_numpy() - p - fee) / p
    mu, t, ncl = cl_t(r, d["close_day"].to_numpy())
    _, t_ev, nev = cl_t(r, d["event"].to_numpy())
    entry_day = d[fill_col].dt.floor("D")
    w = ORDER_USD / entry_day.map(entry_day.value_counts()).to_numpy()
    pnl = pd.Series(w * r).groupby(d["close_day"].to_numpy()).sum()
    days = pd.date_range(entry_day.min(), TAPE_END.floor("D"), freq="D")
    daily = pnl.reindex(days, fill_value=0.0)
    cum = daily.cumsum()
    dd = float((cum - cum.cummax().clip(lower=0)).min())
    sd = daily.std()
    held = (d["book_time"] - d[fill_col]).dt.total_seconds().to_numpy() / 86400
    held = np.maximum(held, 0)
    cap_avg = float((w * held).sum() / len(days))
    ev = pd.concat([pd.Series(w, index=entry_day.to_numpy()), pd.Series(-w, index=d["close_day"].to_numpy())])
    cap_peak = float(ev.groupby(level=0).sum().sort_index().cumsum().max())
    half_a = (d[fill_col] < HALF_B).to_numpy()
    need = ORDER_USD / p
    return {
        "n": int(len(d)), "close_days": int(ncl), "events": int(nev),
        "mean_ret_pct": 100 * mu, "t": t, "t_event": t_ev,
        "win_rate": float((d["payoff"] > 0.5).mean()), "avg_price": float(p.mean()),
        "cents_per_contract": float(100 * (d["payoff"].to_numpy() - p - fee).mean()),
        "fee_cents": float(100 * fee.mean()),
        "mean_A_pct": 100 * r[half_a].mean() if half_a.any() else np.nan, "n_A": int(half_a.sum()),
        "t_A": cl_t(r[half_a], d["close_day"].to_numpy()[half_a])[1],
        "mean_B_pct": 100 * r[~half_a].mean() if (~half_a).any() else np.nan, "n_B": int((~half_a).sum()),
        "t_B": cl_t(r[~half_a], d["close_day"].to_numpy()[~half_a])[1],
        "days": int(len(days)), "usd_year": float(daily.mean() * 365), "usd_total": float(daily.sum()),
        "dd": dd, "sharpe": float(daily.mean() / sd * np.sqrt(365)) if sd > 0 else np.nan,
        "t_daily": float(daily.mean() / sd * np.sqrt(len(days))) if sd > 0 else np.nan,
        "cap_avg": cap_avg, "cap_peak": cap_peak, "days_held_avg": float(held.mean()),
        "days_held_median": float(np.median(held)),
        "usd_year_per_cap": float(daily.mean() * 365 / cap_avg) if cap_avg > 0 else np.nan,
        "share_marked": float(d["marked"].mean()), "share_no_record": float(d["no_record"].mean()),
        "cap_1000_share": float((d["cap_through"].to_numpy() >= need).mean()),
        "cap_100_share": float((d["cap_through"].to_numpy() >= need / 10).mean()),
        "per_day": float(len(d) / len(days)),
        "window": f"{entry_day.min().date()}..{TAPE_END.date()}",
    }


def all_fills_stats(d: pd.DataFrame) -> dict:
    """Row 17: every resting fill in the lead band, contract-weighted inside a market, one unit per market."""
    d = d[d["all_cost"] > 0].copy()
    rate = maker_fee_rate(d["series"], d["t_touch"])
    pay = d["all_c_yes"] * d["yes_val"] + d["all_c_no"] * (1 - d["yes_val"])
    fee = rate * d["all_pq"]
    r = ((pay - d["all_cost"] - fee) / d["all_cost"]).to_numpy()
    c = (d["all_c_yes"] + d["all_c_no"]).to_numpy()
    mu, t, ncl = cl_t(r, d["close_day"].to_numpy())
    _, t_ev, nev = cl_t(r, d["event"].to_numpy())
    cents = 100 * (pay - d["all_cost"] - fee).sum() / c.sum()
    return {"n": int(len(d)), "close_days": int(ncl), "events": int(nev), "mean_ret_pct": 100 * mu, "t": t,
            "t_event": t_ev, "cents_per_contract_pooled": float(cents), "contracts": float(c.sum()),
            "usd_cost": float(d["all_cost"].sum())}


FILLS = {"X": "t_through", "T": "t_touch", "V": "t_queue"}


def rows(pos: pd.DataFrame) -> list:
    lead = pos[pos["band"] == "lead"]
    out = []

    def add(name, d, fill, **kw):
        s = stats(d, FILLS[fill], **kw)
        s["name"] = name
        out.append(s)

    add("X traded through, 0.80-0.97 (LEAD)", lead, "X")
    add("T touch, 0.80-0.97", lead, "T")
    add("V queue of ten, 0.80-0.97", lead, "V")
    add("T1 touch one cent worse, 0.80-0.97", lead, "T", price_add=0.01)
    add("X, our side NO", lead[~lead["side_yes"]], "X")
    add("X, our side YES", lead[lead["side_yes"]], "X")
    add("T, our side NO", lead[~lead["side_yes"]], "T")
    add("T, our side YES", lead[lead["side_yes"]], "T")
    for b, lab in (("b50", "0.50-0.799"), ("b80", "0.80-0.899"), ("b90", "0.90-0.97"), ("b97", "above 0.97")):
        d = pos[pos["band"] == b]
        add(f"X, band {lab}", d, "X")
        add(f"T, band {lab}", d, "T")
    s = all_fills_stats(lead)
    s["name"] = "All resting fills 0.80-0.97, contract-weighted per market"
    out.append(s)
    for c in CAT_ORDER:
        d = lead[lead["cat"] == c]
        add(f"X, {c}", d, "X")
        add(f"T, {c}", d, "T")
    return out


def describe(pos: pd.DataFrame) -> dict:
    """Printed beside the rows (PREREG_K1 section 6): not rows."""
    lead = pos[pos["band"] == "lead"].copy()
    desc = {}
    for f in ("X", "T"):
        col = FILLS[f]
        d = lead[lead[col].notna()].copy()
        d["year"] = d[col].dt.year
        desc[f"{f} by year"] = {int(y): {k: v for k, v in stats(g, col).items() if k in ("n", "mean_ret_pct", "t", "usd_total")}
                                for y, g in d.groupby("year")}
        life = (d["sched_close"].fillna(d["book_time"]) - d["open_time"].fillna(d["first_trade"])).dt.total_seconds() / 3600
        for lab, g in (("open under 24h", d[life < 24]), ("open 24h or more", d[life >= 24])):
            desc[f"{f} {lab}"] = {k: v for k, v in stats(g, col).items() if k in ("n", "mean_ret_pct", "t", "mean_A_pct", "mean_B_pct")}
        ttc = (d["book_time"] - d[col]).dt.total_seconds() / 3600
        for lab, g in (("entry under 1h before close", d[ttc < 1]), ("1h to 24h", d[(ttc >= 1) & (ttc < 24)]),
                       ("1 to 7 days", d[(ttc >= 24) & (ttc < 168)]), ("over 7 days", d[ttc >= 168])):
            desc[f"{f} {lab}"] = {k: v for k, v in stats(g, col).items() if k in ("n", "mean_ret_pct", "t")}
        mf = maker_fee_rate(d["series"], d[col]) > 0
        for lab, g in (("series with maker fee", d[mf]), ("series without", d[~mf])):
            desc[f"{f} {lab}"] = {k: v for k, v in stats(g, col).items() if k in ("n", "mean_ret_pct", "t")}
        desc[f"{f} maker fee on every series"] = {k: v for k, v in stats(lead, col, fee_all=True).items()
                                                  if k in ("n", "mean_ret_pct", "t", "mean_A_pct", "mean_B_pct", "usd_year")}
    return desc


def counts() -> None:
    pos = pd.read_parquet(POS)
    print("markets on tape with an order in any band:", pos["ticker"].nunique())
    for b, d in pos.groupby("band"):
        print(f"{b:5s} orders {len(d):8d}  traded through {d['t_through'].notna().sum():8d}  queue {d['t_queue'].notna().sum():8d}"
              f"  entry days {d['t_touch'].dt.floor('D').nunique()}  half B {int((d['t_touch'] >= HALF_B).sum())}")


def run(dry: bool) -> None:
    pos = prepare(dry)
    rs = rows(pos)
    desc = describe(pos)
    OUT.mkdir(exist_ok=True)
    tag = "dry" if dry else "k1"
    pd.DataFrame(rs).to_csv(OUT / f"{tag}_rows.csv", index=False)
    (OUT / f"{tag}_result.json").write_text(json.dumps({"rows": rs, "description": desc}, indent=1, default=float))
    pd.set_option("display.width", 250)
    cols = ["name", "n", "close_days", "mean_ret_pct", "t", "t_event", "mean_A_pct", "mean_B_pct", "cents_per_contract",
            "win_rate", "avg_price", "usd_year", "dd", "sharpe", "cap_avg"]
    print(pd.DataFrame(rs).reindex(columns=cols).round(3).to_string())
    print(json.dumps(desc, indent=1, default=float)[:6000])


def write_registry(prereg_commit: str = "5ccdbc5") -> None:
    """Appends the scored rows to runs/profit/registry.csv with ids KF0001 onward (once; refuses a second time).
    For KF rows: t = t of the mean position return clustered by close day; t_nw = t of the daily dollar series."""
    import csv
    reg = HERE.parent / "registry.csv"
    old = list(csv.reader(reg.open()))
    if any(r and r[0].startswith("KF") for r in old):
        raise SystemExit("KF rows are already in the registry")
    rs = json.loads((OUT / "k1_result.json").read_text())["rows"]
    with reg.open("a", newline="") as f:
        w = csv.writer(f)
        for i, r in enumerate(rs, 1):
            g = lambda k, nd=3: "" if r.get(k) is None or r.get(k) != r.get(k) else round(float(r[k]), nd)
            w.writerow([f"KF{i:04d}", "2026-12-03", f"K1 ({prereg_commit})", "Kalshi: " + r["name"]
                        + f" (n {r.get('n', 0)}, mean {g('mean_ret_pct')}% a position)",
                        r.get("window", "2021-07..2025-12-31"), r.get("days", ""), g("sharpe"), g("t", 2), g("t_daily", 2),
                        "", "", "", g("usd_year", 0), g("usd_total", 0), g("dd", 0), "no", "reported"])
    print("registry rows added:", len(rs))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "shards":
        build_shards()
    elif cmd == "positions":
        build_positions()
    elif cmd == "counts":
        counts()
    elif cmd == "dry":
        run(True)
    elif cmd == "score":
        run(False)
    elif cmd == "registry":
        write_registry()
    else:
        print(__doc__)
