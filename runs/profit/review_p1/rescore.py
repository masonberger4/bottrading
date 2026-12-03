"""Independent re-score of PREREG_P1.md (frozen at dc5a992) and of look 4 of 5 (2014-18), for the review thread
"Re-check the profitable pair's results" (2026-12-03).

Written from the pre-registration's text, NOT from s1_noise.py / s2_tsmom.py / portfolio.py. The only things taken from
the lane's own code are the bar files (fut_hist's built parquet files and, for 2014-15, look_p1.bars_2010_18, which is
the data chain, not a rule) and the cost formula's constants ($5 a side, point values).

NOTHING dated 2023-01-01 or later is read: every loader here cuts at 2023-01-01 before a number is computed.
2014-18 was already spent by look 4; this file re-computes that look's rows for checking and prints no daily number of it.

    python3 runs/profit/review_p1/rescore.py            # prints both tables beside the registered rows

Where the text leaves a choice open the choice is a named switch in OPT, so each can be flipped to see whether a
registered number depends on it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PROFIT = HERE.parent
NY = "America/New_York"
ENGINE = Path("/mnt/project-files/mentorship/data/fixed_roll_2026-11-10")
EARLY = Path("/mnt/project-files/mentorship/data/fixed_roll_2010_13")
YAHOO = Path("/mnt/project-files/mentorship/data/yahoo_daily/raw")
END = pd.Timestamp("2023-01-01")                      # hard stop: nothing at or after this is ever loaded
SYMS = ("ES", "NQ", "YM")
PT_USD = {"ES": 50.0, "NQ": 20.0, "YM": 5.0}
UNIVERSE = ("SPY QQQ IWM EFA EEM VNQ TLT IEF LQD HYG TIP EMB GLD SLV USO DBC DBA DBB UUP FXE FXY FXB FXA FXC").split()
TIGHT = "SPY QQQ IWM EFA EEM TLT IEF GLD LQD HYG".split()
DEC = np.arange(29, 360, 30)                          # bars 09:59, 10:29, ..., 15:29 (minute index from 09:30)

OPT = dict(
    prev_close_any_session=True,     # previous close from the previous session with regular bars (True) or previous TRADABLE day
    daily_ret_tradable_only=False,   # s14's daily returns over every session (False) or tradable days only
    s14_ddof=1,
    cost_price="open",               # traded price "that day": the 09:30 open
    ewm_adjust=True,
    borrow_days=252,
    s3_var_ddof=1,
    min_bars=380,                    # the tradable-day threshold (a sensitivity switch; the registered value is 380)
)


# ----------------------------------------------------------------------------------------------------------------------
# bars

def _cols(df):
    return df[["open", "high", "low", "close", "volume", "adj"]]


def bars_choose(sym: str, period: str) -> pd.DataFrame:
    if period == "early":
        a, z = pd.Timestamp("2010-09-01", tz=NY), pd.Timestamp("2014-01-01", tz=NY)
        df = pd.read_parquet(EARLY / f"{sym}_1min_fr_2010-09_2013.parquet")
        df = df[(df.index >= a) & (df.index < z)]
    else:
        a, z = pd.Timestamp("2019-01-01", tz=NY), pd.Timestamp("2023-01-01", tz=NY)
        flt = [("ts_event", ">=", a), ("ts_event", "<", z)]
        df = pd.read_parquet(ENGINE / f"{sym}_1min_db.parquet", filters=flt)
        m = pd.read_parquet(ENGINE / f"{sym}_1min_dbmeta.parquet", filters=flt)
        assert df.index.equals(m.index)
        df = df.join(m)
    assert df.index.max() < pd.Timestamp("2023-01-01", tz=NY)
    return _cols(df)


def bars_2010_18(sym: str) -> pd.DataFrame:
    sys.path.insert(0, str(PROFIT))
    sys.path.insert(0, str(PROFIT.parent / "loop"))
    import look_p1
    df = look_p1.bars_2010_18(sym)
    assert df.index.max() < pd.Timestamp("2019-01-01", tz=NY)
    return _cols(df)


def day_frames(df: pd.DataFrame) -> dict:
    """Regular-session (09:30..15:59) matrices of TRADED prices, one row a session date that has any regular bar."""
    idx = df.index.tz_convert(NY)
    mod = np.asarray(idx.hour * 60 + idx.minute)
    k = (mod >= 570) & (mod < 960)
    d = df[k]
    date = pd.DatetimeIndex(idx[k].tz_localize(None).normalize())
    m = mod[k] - 570
    days = pd.DatetimeIndex(sorted(set(date)))
    row = days.get_indexer(date)
    out = {}
    for c in ("open", "high", "low", "close", "volume", "adj"):
        a = np.full((len(days), 390), np.nan)
        a[row, m] = d[c].to_numpy(dtype=float)
        out[c] = a
    have = ~np.isnan(out["close"])
    n = have.sum(axis=1)
    tradable = (n >= OPT["min_bars"]) & have[:, 0]
    # last regular close of the session, back-adjusted (as stored) and the adjustment of the session
    last = np.array([np.flatnonzero(h)[-1] for h in have])
    ar = np.arange(len(days))
    close_ba = out["close"][ar, last]
    adj_day = np.array([out["adj"][i, np.flatnonzero(have[i])[0]] for i in ar])
    adj_const = np.array([np.nanmax(out["adj"][i]) == np.nanmin(out["adj"][i]) for i in ar])
    # traded prices, missing minutes carry the last close forward with zero volume
    tr = {c: out[c] - out["adj"] for c in ("open", "high", "low", "close")}
    cl = pd.DataFrame(tr["close"]).ffill(axis=1).to_numpy()
    for c in ("open", "high", "low"):
        tr[c] = np.where(have, tr[c], cl)
    tr["close"] = cl
    vol = np.where(have, out["volume"], 0.0)
    return dict(days=days, tradable=tradable, n=n, close_ba=close_ba, adj=adj_day, adj_const=adj_const, vol=vol, **tr)


# ----------------------------------------------------------------------------------------------------------------------
# S1

def s1_market(sym: str, F: dict, cost_mult: float = 1.0) -> pd.DataFrame:
    """Daily rows for one market over one unbroken stretch: gross and net at leverage 1 and sized, fills, leverage."""
    days, trd = F["days"], F["tradable"]
    o, h, l, c, v = F["open"], F["high"], F["low"], F["close"], F["vol"]
    nd = len(days)
    # previous close in today's contract terms: previous back-adjusted close minus today's adjustment
    if OPT["prev_close_any_session"]:
        prev_ba = np.r_[np.nan, F["close_ba"][:-1]]
    else:
        s = pd.Series(np.where(trd, F["close_ba"], np.nan)).ffill().shift(1)
        prev_ba = s.to_numpy()
    prev_close = prev_ba - F["adj"]
    close_tr = F["close_ba"] - F["adj"]
    # daily returns (regular close to close) for s14
    dret = close_tr / prev_close - 1.0
    if OPT["daily_ret_tradable_only"]:
        t_idx = np.flatnonzero(trd)
        cb = F["close_ba"][t_idx]
        dr = np.full(nd, np.nan)
        dr[t_idx[1:]] = (cb[1:] - F["adj"][t_idx[1:]]) / (cb[:-1] - F["adj"][t_idx[1:]]) - 1.0
        dret_s = pd.Series(dr).dropna()
    else:
        dret_s = pd.Series(dret).dropna()
    s14 = dret_s.rolling(14).std(ddof=OPT["s14_ddof"]).shift(1).reindex(range(nd))
    if OPT["daily_ret_tradable_only"]:
        s14 = s14.ffill()
    s14 = s14.to_numpy()
    move = np.abs(c / o[:, [0]] - 1.0)
    tp = (h + l + c) / 3.0
    cv = np.cumsum(v, axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        vwap = np.cumsum(tp * v, axis=1) / cv
    t_idx = np.flatnonzero(trd)
    rows = []
    for j, i in enumerate(t_idx):
        if j < 14:
            continue                                                     # the first 14 tradable days are warm-up
        sig = move[t_idx[j - 14:j]].mean(axis=0)
        ref_hi, ref_lo = max(o[i, 0], prev_close[i]), min(o[i, 0], prev_close[i])
        ub, lb = ref_hi * (1 + sig), ref_lo * (1 - sig)
        pos, entry, gross, fills = 0, np.nan, 0.0, 0
        for k in DEC:
            p = c[i, k]
            hi, lo = max(ub[k], vwap[i, k]), min(lb[k], vwap[i, k])
            if pos == 0:
                new = 1 if p > hi else (-1 if p < lo else 0)
            elif pos == 1:
                new = -1 if p < lo else (0 if p < hi else 1)
            else:
                new = 1 if p > hi else (0 if p > lo else -1)
            if new != pos:
                px = o[i, k + 1]
                if pos != 0:
                    gross += pos * (px / entry - 1.0)
                    fills += 1
                if new != 0:
                    entry = px
                    fills += 1
                pos = new
        if pos != 0:
            gross += pos * (c[i, 389] / entry - 1.0)
            fills += 1
        ref = {"open": o[i, 0], "close": c[i, 389]}[OPT["cost_price"]]
        rt = 2 * 5.0 / (PT_USD[sym] * ref)                               # $10 a round trip as a fraction of the traded price
        net1 = gross - fills * rt / 2.0 * cost_mult
        lev = min(4.0, 0.02 / s14[i]) if np.isfinite(s14[i]) and s14[i] > 0 else np.nan
        rows.append((days[i], gross, net1, fills, lev))
    out = pd.DataFrame(rows, columns=["date", "gross1", "net1", "fills", "lev"]).set_index("date")
    out["gross"], out["net"] = out["gross1"] * out["lev"], out["net1"] * out["lev"]
    return out


def s1_stretch(frames: dict, cost_mult: float = 1.0) -> dict:
    per = {s: s1_market(s, F, cost_mult) for s, F in frames.items()}
    res = {"per": per}
    for col in ("net", "net1", "gross", "gross1"):
        res[col] = pd.concat({s: x[col] for s, x in per.items()}, axis=1).mean(axis=1)
    return res


# ----------------------------------------------------------------------------------------------------------------------
# S2 / S3 (daily ETFs). Closes of sealed years are read as signal input, as the pre-registration allows; nothing from 2023 on.

def _yahoo(t: str) -> pd.Series:
    s = pd.read_csv(YAHOO / f"{t.replace('^', '_')}.csv", index_col=0, parse_dates=True)["adjclose"].dropna()
    s = s[s.index < END]
    assert s.index.is_monotonic_increasing and s.index.is_unique
    return s


def etf_data():
    cl = pd.concat({t: _yahoo(t) for t in UNIVERSE}, axis=1)
    r = cl.pct_change(fill_method=None)
    irx = _yahoo("^IRX") / 100.0 / 252.0
    rf = irx.reindex(cl.index.union(irx.index)).ffill().shift(1).reindex(cl.index)       # the day before
    return cl, r, rf


def month_marks(index: pd.DatetimeIndex):
    ym = index.year * 12 + index.month
    last = np.r_[ym[1:] != ym[:-1], True]                # last trading day of a month (the final row counts as one)
    first = np.r_[True, ym[1:] != ym[:-1]]
    return last, first


def s2(r, rf, long_only=False, cost_mult=1.0) -> pd.DataFrame:
    ex = r.sub(rf, axis=0)
    idx = ex.index
    last, first = month_marks(idx)
    side_bp = pd.Series({t: (2.0 if t in TIGHT else 5.0) for t in ex.columns})
    net, gross, lev = {}, {}, {}
    for t in ex.columns:
        e = ex[t].dropna()
        e = e.reindex(idx[idx >= e.index[0]])              # no interior holes are expected
        assert e.notna().all(), t
        lt, ft = month_marks(e.index)
        mom = e.rolling(252, min_periods=252).sum()
        vol = np.sqrt(252.0) * e.ewm(com=60, adjust=OPT["ewm_adjust"]).std()
        w_sig = (np.sign(mom) * 0.40 / vol)
        if long_only:
            w_sig = w_sig.clip(lower=0.0)
        w_sig = w_sig[lt]                                   # decided on the last trading day of the month
        # put on at the close of the first trading day of the next month: held over the returns of the days after it
        w = pd.Series(np.nan, index=e.index)
        fdays = e.index[ft]
        for d_sig, wv in w_sig.items():
            nxt = fdays[fdays > d_sig]
            if len(nxt) and not np.isnan(wv):
                w[nxt[0]] = wv
        held = w.ffill().shift(1)                           # weight over day d's return = weight set at an earlier close
        started = w.ffill().notna()
        chg = w.ffill().diff().abs()
        first_on = w.ffill().notna() & ~w.ffill().shift(1).notna()
        chg[first_on] = w.ffill()[first_on].abs()
        cost = chg.fillna(0.0) * side_bp[t] / 1e4 * cost_mult
        borrow = held.clip(upper=0.0).abs() * 0.005 / OPT["borrow_days"] * cost_mult
        g = held * e
        n = g - borrow.fillna(0.0) - cost                   # the trade's cost is charged on the day of the trade
        keep = started                                      # has a weight (from the trade day on)
        g, n = g.where(held.notna(), 0.0), n.where(held.notna(), -cost)
        gross[t], net[t], lev[t] = g[keep], n[keep], held.abs()[keep]
    G, N, L = pd.DataFrame(gross), pd.DataFrame(net), pd.DataFrame(lev)
    return pd.DataFrame({"gross": G.mean(axis=1), "net": N.mean(axis=1), "lev": L.sum(axis=1), "n": N.notna().sum(axis=1)})


def s3(r, rf, cap=None, cost_mult=1.0) -> pd.DataFrame:
    x = r["SPY"].dropna()
    e = x - rf.reindex(x.index)
    ym = x.index.year * 12 + x.index.month
    var = x.groupby(ym).var(ddof=OPT["s3_var_ddof"])
    cnt = x.groupby(ym).count()
    _, first = month_marks(x.index)
    w = pd.Series(np.nan, index=x.index)
    for d in x.index[first]:
        k = d.year * 12 + d.month - 1
        if k in var.index and cnt[k] >= 15:
            wv = 0.01 ** 2 / var[k]
            w[d] = min(wv, cap) if cap else wv
    wf = w.ffill()
    held = wf.shift(1)
    chg = wf.diff().abs()
    first_on = wf.notna() & ~wf.shift(1).notna()
    chg[first_on] = wf[first_on].abs()
    cost = chg.fillna(0.0) * 2.0 / 1e4 * cost_mult
    net = (held * e).where(held.notna(), 0.0) - cost
    return pd.DataFrame({"net": net[wf.notna()], "mkt": e[wf.notna()]})


# ----------------------------------------------------------------------------------------------------------------------
# statistics

def nw_t(x: np.ndarray, lags: int = 5) -> float:
    x = np.asarray(x, dtype=float)
    n = len(x)
    d = x - x.mean()
    v = (d @ d) / n
    for k in range(1, lags + 1):
        v += 2 * (1 - k / (lags + 1)) * (d[k:] @ d[:-k]) / n
    return float(x.mean() / np.sqrt(v / n))


def stats(x: pd.Series) -> dict:
    x = x.dropna()
    n, sd = len(x), x.std(ddof=1)
    usd = x / sd * 1000.0
    eq = usd.cumsum()
    dd = float((eq - np.maximum(eq.cummax(), 0.0)).min())
    return dict(days=n, sharpe=round(float(x.mean() / sd * np.sqrt(252)), 3), t=round(float(x.mean() / sd * np.sqrt(n)), 2),
                t_nw=round(nw_t(x.to_numpy()), 2), usd_year=round(float(usd.sum() / (n / 252.0))), usd_total=round(float(usd.sum())),
                dd=round(dd))


def scale(x: pd.Series) -> pd.Series:
    """Divide by the standard deviation of the series' own previous 126 scored days (at least 60, yesterday and earlier)."""
    x = x.dropna()
    return x / x.shift(1).rolling(126, min_periods=60).std()


def sub(x, a, z):
    return x[(x.index >= pd.Timestamp(a)) & (x.index < pd.Timestamp(z))]


PERIODS = {"early": ("2010-09-01", "2014-01-01"), "late": ("2019-01-01", "2023-01-01")}


def main() -> None:
    out = {}
    cl, r, rf = etf_data()
    S2, S2L, S2X = s2(r, rf), s2(r, rf, long_only=True), s2(r, rf, cost_mult=2.0)
    S3, S3C, S3X = s3(r, rf), s3(r, rf, cap=2.0), s3(r, rf, cost_mult=2.0)

    # ---- the registered score: each CHOOSE period its own stretch, warm-up inside the period
    ser = {k: [] for k in ("S1", "S1f", "S1x2", "S2", "S2l", "S2x2", "S3", "S3c", "S3x2", "P", "Px2", "P3", "P3x2", "S1g", "plain")}
    info = {}
    for per, (a, z) in PERIODS.items():
        fr = {s: day_frames(bars_choose(s, per)) for s in SYMS}
        for s, F in fr.items():
            info[f"{per} {s}"] = dict(sessions=int(len(F["days"])), tradable=int(F["tradable"].sum()),
                                      adj_constant_in_session=bool(F["adj_const"].all()), first=str(F["days"][0].date()))
        a1, a2 = s1_stretch(fr), s1_stretch(fr, 2.0)
        s1, s1f, s1x = a1["net"].dropna(), a1["net1"].reindex(a1["net"].dropna().index), a2["net"].dropna()
        info[f"{per} fills a market-day"] = round(float(np.mean([x["fills"].mean() for x in a1["per"].values()])), 2)
        info[f"{per} mean leverage"] = round(float(np.mean([x["lev"].mean() for x in a1["per"].values()])), 2)
        al = lambda x: sub(x, a, z).reindex(s1.index)                                    # noqa: E731
        parts = dict(S1=s1, S1f=s1f, S1x2=s1x, S1g=a1["gross"].reindex(s1.index), S2=al(S2["net"]), S2l=al(S2L["net"]), S2x2=al(S2X["net"]),
                     S3=al(S3["net"]), S3c=al(S3C["net"]), S3x2=al(S3X["net"]))
        comb = lambda *xs: pd.concat([scale(x) for x in xs], axis=1).dropna().mean(axis=1)   # noqa: E731
        parts["P"], parts["Px2"] = comb(parts["S1"], parts["S2"]), comb(parts["S1x2"], parts["S2x2"])
        parts["P3"], parts["P3x2"] = comb(parts["S1"], parts["S2"], parts["S3"]), comb(parts["S1x2"], parts["S2x2"], parts["S3x2"])
        for k, x in parts.items():
            ser[k].append(x)
    ser = {k: pd.concat(v) for k, v in ser.items() if v}
    a, b = ser["S1"], ser["S2"]
    ser["plain"] = pd.concat([a / a.std(ddof=1), b / b.std(ddof=1)], axis=1).dropna().mean(axis=1)

    def reg_row(name, k, k2=None):
        x = ser[k]
        row = dict(name=name, **stats(x))
        if k2:
            row["t_2x"] = stats(ser[k2])["t"]
        row["sharpe_2010_13"] = stats(sub(x, "2010-01-01", "2014-01-01"))["sharpe"]
        row["sharpe_2019_22"] = stats(sub(x, "2019-01-01", "2023-01-01"))["sharpe"]
        return row
    out["choose"] = [reg_row("S1 sized", "S1", "S1x2"), reg_row("S1 fixed", "S1f"), reg_row("S2", "S2", "S2x2"), reg_row("S2 long-or-flat", "S2l"),
                     reg_row("S3", "S3", "S3x2"), reg_row("S3 capped", "S3c"), reg_row("P", "P", "Px2"), reg_row("P3", "P3", "P3x2"),
                     reg_row("S1 gross", "S1g"), reg_row("plain mix", "plain")]
    out["info"] = info
    pd.DataFrame({k: ser[k] for k in ("S1", "S1f", "S2", "S3", "P", "P3")}).to_csv(HERE / "review_daily_choose.csv")

    # ---- the look: 2010-09..2018 one stretch, statistics of days dated 2014-18 only
    if "--no-look" not in sys.argv:
        fr = {s: day_frames(bars_2010_18(s)) for s in SYMS}
        a1, a2 = s1_stretch(fr), s1_stretch(fr, 2.0)
        s1 = a1["net"].dropna()
        al = lambda x: sub(x, "2010-09-01", "2019-01-01").reindex(s1.index)              # noqa: E731
        L = dict(S1=s1, S1f=a1["net1"].reindex(s1.index), S1x2=a2["net"].dropna(), S1g=a1["gross"].reindex(s1.index), S2=al(S2["net"]),
                 S2l=al(S2L["net"]), S2x2=al(S2X["net"]), S3=al(S3["net"]), S3c=al(S3C["net"]), S3x2=al(S3X["net"]), S2g=al(S2["gross"]))
        comb = lambda *xs: pd.concat([scale(x) for x in xs], axis=1).dropna().mean(axis=1)   # noqa: E731
        L["P"], L["Px2"] = comb(L["S1"], L["S2"]), comb(L["S1x2"], L["S2x2"])
        L["P3"] = comb(L["S1"], L["S2"], L["S3"])
        lk = lambda x: sub(x, "2014-01-01", "2019-01-01").dropna()                       # noqa: E731
        a, b = lk(L["S1"]), lk(L["S2"])
        L["plain"] = pd.concat([a / a.std(ddof=1), b / b.std(ddof=1)], axis=1).dropna().mean(axis=1)

        def look_row(name, k, k2=None):
            x = lk(L[k])
            row = dict(name=name, **stats(x))
            if k2:
                row["t_2x"] = stats(lk(L[k2]))["t"]
            row["by_year_usd"] = {str(y): round(float(v)) for y, v in (x / x.std(ddof=1) * 1000).groupby(x.index.year).sum().items()}
            return row
        out["look"] = [look_row("S1 sized", "S1", "S1x2"), look_row("S1 fixed", "S1f"), look_row("S2", "S2", "S2x2"),
                       look_row("S2 long-or-flat", "S2l"), look_row("S3", "S3", "S3x2"), look_row("S3 capped", "S3c"),
                       look_row("P", "P", "Px2"), look_row("P3", "P3"), look_row("plain mix", "plain"), look_row("S1 gross", "S1g"),
                       look_row("S2 gross", "S2g")]
        out["look_info"] = {s: dict(tradable_2014_18=int(lk(a1["per"][s]["net"]).count())) for s in SYMS}
        # the look path's 2010-13 against the choose path's 2010-13 (same rule, two bar paths)
        e = ser["S1"][ser["S1"].index < "2014-01-01"]
        d = (L["S1"].reindex(e.index) - e).abs()
        out["look_info"]["look path equals choose path on 2010-13"] = dict(days=int(len(e)), max_abs_diff=float(d.max()), missing=int(d.isna().sum()))

    tag = "_".join(a for a in sys.argv[1:] if a.startswith("tag=")).replace("tag=", "") or "base"
    (HERE / f"review_result_{tag}.json").write_text(json.dumps({"opt": OPT, **out}, indent=1, default=str))
    cols = ["name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe_2010_13", "sharpe_2019_22", "usd_year", "usd_total", "dd"]
    pd.set_option("display.width", 250)
    print(pd.DataFrame(out["choose"]).reindex(columns=cols).to_string(index=False))
    print(json.dumps(info, indent=0))
    if "look" in out:
        print(pd.DataFrame(out["look"]).reindex(columns=[c for c in cols if "sharpe_20" not in c] + ["by_year_usd"]).to_string(index=False))
        print(json.dumps(out["look_info"], indent=0))


if __name__ == "__main__":
    for a in sys.argv[1:]:
        if a.startswith("opt:"):
            k, v = a[4:].split("=")
            OPT[k] = type(OPT[k])(v) if not isinstance(OPT[k], bool) else v == "True"
    main()
