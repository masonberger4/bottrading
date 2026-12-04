"""Profit lane O1, part C1: what it costs to trade liquid names at the open and at the close (PREREG_O1.md, C1).

    python3 runs/profit/sip_cost.py close5    # the last 5-minute bar of the session for BIG names, 2019-21 (resumable)
    python3 runs/profit/sip_cost.py m1        # gap between the opening print and the first five minutes, unsigned and
                                              # signed by the week-reversal rule's trades (X1's names and book loop)
    python3 runs/profit/sip_cost.py m2        # quoted half-spread at 09:31, 09:35 and 15:50 on the pre-registered sample

A measurement for a parked lead: no strategy row, no registry row. Window 2019-01-01..2021-12-31 only.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sip_api as A  # noqa: E402
import sip_data as SD  # noqa: E402
import sip_orb as SO  # noqa: E402

RAW, WORK, NS = SD.RAW, SD.WORK, SO.NS
OUT = HERE / "results"
C_FIRST, C_LAST = "2019-01-01", "2021-12-31"
CLOSE5 = RAW / "close5_2019_2021.parquet"
QUOTES = RAW / "c1_quotes_sample.parquet"
BIG = 50e6
SEED = 20261203
GROUPS = ((50e6, 100e6, "$50-100M"), (100e6, 250e6, "$100-250M"), (250e6, np.inf, "above $250M"))


def big_table() -> pd.DataFrame:
    """Long table (date, symbol, adv) of this lane's BIG name-days in 2019-21, with the daily open and close."""
    inp = SO.daily_inputs()
    m = (inp["adv"] >= BIG) & ((inp["days"] >= C_FIRST) & (inp["days"] <= C_LAST))[:, None]
    adv = inp["adv"].where(m).stack().rename("adv").reset_index()
    adv.columns = ["date", "symbol", "adv"]
    adv = adv.dropna(subset=["adv"])                              # pandas 3 keeps the empty cells when stacking
    d = SD.load_daily()[["date", "symbol", "open", "close"]]
    t = adv.merge(d, on=["date", "symbol"], how="left")
    t["date"] = t["date"].dt.strftime("%Y-%m-%d")
    return t


def _close5_day(args):
    day, syms, close = args
    f = WORK / "close5b" / f"{day}.parquet"
    if f.exists():
        return day, 0
    s0 = SO.utc_ns(day, close) - 300 * NS
    rows = []
    for i in range(0, len(syms), 400):
        rows += [(s, r["o"], r["c"], r["v"], r["vw"]) for s, r in
                 A.pages("bars", syms[i:i + 400], SO.iso(day, s0), SO.iso(day, s0 + 299 * NS), timeframe="5Min",
                         adjustment="raw") if SO.tns(r["t"]) == s0]
    df = pd.DataFrame(rows, columns=["symbol", "o", "c", "v", "vw"])
    df.insert(0, "date", day)
    tmp = f.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    tmp.rename(f)
    return day, len(df)


def close5():
    (WORK / "close5b").mkdir(parents=True, exist_ok=True)
    t = big_table()
    close = SO.calendar().set_index("date")["close"].to_dict()
    jobs = [(day, sorted(g["symbol"]), close[day]) for day, g in t.groupby("date")]
    with ThreadPoolExecutor(4) as ex:
        for k, (day, got) in enumerate(ex.map(_close5_day, jobs)):
            if k % 100 == 0:
                print(f"{day} ({k + 1}/{len(jobs)})", flush=True)
    df = pd.concat([pd.read_parquet(f) for f in sorted((WORK / "close5b").glob("*.parquet"))], ignore_index=True)
    df.to_parquet(CLOSE5, index=False)
    print("wrote", CLOSE5, len(df), "rows")


def _q(x: pd.Series) -> dict:
    a = x.abs()
    return dict(n=int(len(x)), mean_signed_bp=round(float(x.mean()), 3), mean_abs_bp=round(float(a.mean()), 2),
                median_abs_bp=round(float(a.median()), 2), p90_abs_bp=round(float(a.quantile(0.9)), 2))


def rebuilt_trades():
    """Signed dollars traded per dollar of a leg by X1's week-reversal BIG book with the hold rule, 2019-21.

    The weights loop is `xs_build.run_book`'s (trade at the open of f+1; old weights drifted to that open against
    equal new weights); nothing is scored. Returns (m, ENT, EXI): days x symbols, + buys / - sells.
    """
    import earn_data as ED
    import xs_build as XB
    import xs_data as XD
    m = XB.market(XD.panel(), XD.sectors(), ED.calendar())
    x = XB.reversal_signal(m, 5)
    K, S = 5, len(m.syms)
    b0, b1 = m.blocks[-1]
    lastd = int(np.searchsorted(m.days.values, np.datetime64(C_LAST), side="right")) - 1
    ENT, EXI = np.zeros((lastd + 1 - b0 + 1, S), dtype=np.float32), np.zeros((lastd + 1 - b0 + 1, S), dtype=np.float32)
    empty = np.array([], dtype=int)

    def select(f, held_l, held_s, hold_end):
        ok = m.group(f, BIG, np.inf) & np.isfinite(x[f])
        ok &= ~((m.cb[f] - m.cb[f - K] > 0) | (m.cb[hold_end] - m.cb[f] > 0))
        cand = np.nonzero(ok)[0]
        lose, win = XB.fifths(cand, x[f, cand])
        if len(cand):
            med = np.median(x[f, cand])
            keep_l = held_l[ok[held_l] & (x[f, held_l] < med)] if len(held_l) else held_l
            keep_s = held_s[ok[held_s] & (x[f, held_s] > med)] if len(held_s) else held_s
            lose, win = np.union1d(keep_l, lose), np.union1d(keep_s, win)
        return lose, win

    for h in range(K):
        forms = np.arange(b0 - 1 + h, b1, K)
        prev = [(empty, np.array([])), (empty, np.array([]))]
        for j, f in enumerate(forms):
            t0 = f + 1
            if t0 > b1 or t0 > lastd:
                break
            nxt = forms[j + 1] if j + 1 < len(forms) and forms[j + 1] + 1 <= b1 else None
            last_cc = b1 if nxt is None else nxt
            hold_end = b1 if nxt is None else nxt + 1
            sel = select(f, prev[0][0], prev[1][0], hold_end)
            for k in (0, 1):
                idx_old, w_old = prev[k]
                if len(idx_old):
                    g = 1.0 + m.r_on[t0, idx_old]
                    w_old = w_old * g / (w_old @ g)
                idx = sel[k] if len(sel[k]) >= XB.MIN_BOOK else empty
                a, b = np.zeros(S), np.zeros(S)
                if len(idx):
                    a[idx] = 1.0 / len(idx)
                if len(idx_old):
                    b[idx_old] = w_old
                d = (a - b) / K
                sgn = 1.0 if k == 0 else -1.0                       # the short leg sells to open and buys to close
                ENT[t0 - b0] += (sgn * np.maximum(d, 0)).astype(np.float32)
                EXI[t0 - b0] += (sgn * np.minimum(d, 0)).astype(np.float32)
                if len(idx):
                    R = m.r[t0:last_cc + 1, idx].copy()
                    R[0] = m.r_oc[t0, idx]
                    v = np.cumprod(1.0 + R, axis=0) / len(idx)
                    prev[k] = (idx, v[-1] / v[-1].sum())
                else:
                    prev[k] = (empty, np.array([]))
    return m, b0, ENT, EXI


def m1():
    f = OUT / "o1_c1_m1.json"
    t = big_table()
    o5 = pd.read_parquet(SO.OPEN5)[["date", "symbol", "o", "vw"]].rename(columns={"o": "o5", "vw": "vw5"})
    t = t.merge(o5, on=["date", "symbol"], how="left")
    c5 = pd.read_parquet(CLOSE5)[["date", "symbol", "vw"]].rename(columns={"vw": "vwc"})
    t = t.merge(c5, on=["date", "symbol"], how="left")
    t["gap_open"] = (t["vw5"] - t["open"]) / t["open"] * 1e4
    t["gap_close"] = (t["close"] - t["vwc"]) / t["vwc"] * 1e4
    res = dict(window="2019-01..2021-12", big_name_days=int(len(t)), no_open_bar=int(t["vw5"].isna().sum()),
               open_bar_differs_from_daily_open_pct=round(float(((t["o5"] / t["open"] - 1).abs() > 1e-4).mean() * 100), 2),
               unsigned=dict(open=_q(t["gap_open"].dropna()), close=_q(t["gap_close"].dropna())), by_adv={})
    for lo, hi, name in GROUPS:
        g = t[(t["adv"] >= lo) & (t["adv"] < hi)]
        res["by_adv"][name] = dict(open=_q(g["gap_open"].dropna()), close=_q(g["gap_close"].dropna()))
    # signed by the reversal rule's trades
    m, b0, ENT, EXI = rebuilt_trades()
    import xs_data as XD
    days = m.days[b0:b0 + len(ENT)].strftime("%Y-%m-%d")
    ya = XD.panel()
    ya = ya[(ya["date"] >= C_FIRST) & (ya["date"] <= C_LAST)][["symbol", "date", "open", "close"]]
    ya["date"] = ya["date"].dt.strftime("%Y-%m-%d")
    ya["symbol"] = ya["symbol"].str.replace("-", ".", regex=False)
    ya = ya.rename(columns={"open": "y_open", "close": "y_close"})
    al = SD.load_daily()
    al = al[(al["date"] >= C_FIRST) & (al["date"] <= C_LAST)][["symbol", "date", "open", "close"]]
    al["date"] = al["date"].dt.strftime("%Y-%m-%d")
    px = al.merge(pd.read_parquet(SO.OPEN5)[["date", "symbol", "vw"]], on=["date", "symbol"], how="left").merge(
        ya, on=["date", "symbol"], how="left")
    syms = pd.Series(m.syms).str.replace("-", ".", regex=False).to_numpy()
    rows = []
    for name, D in (("entries", ENT), ("exits", EXI), ("all", ENT + EXI)):
        di, si = np.nonzero(D)
        tr = pd.DataFrame({"date": days[di], "symbol": syms[si], "d": D[di, si].astype(float)})
        tr = tr[(tr["date"] >= C_FIRST) & (tr["date"] <= C_LAST)].merge(px, on=["date", "symbol"], how="left")
        ok = tr.dropna(subset=["vw", "open"])
        wgt = ok["d"].abs()
        ga = (ok["vw"] - ok["open"]) / ok["open"] * 1e4
        yo = ok["y_open"] * ok["close"] / ok["y_close"]              # Yahoo's open on Alpaca's raw basis
        gy = (ok["vw"] - yo) / yo * 1e4
        gya = (ok["open"] - yo) / yo * 1e4
        oky = gy.notna() & (gy.abs() < 2000)
        rows.append(dict(trades=name, name_days=int(len(tr)), matched=int(len(ok)),
                         dollars_traded_per_day_pct_of_leg=round(float(tr["d"].abs().sum() / len(set(tr["date"])) * 100), 1),
                         cost_bp_vs_alpaca_open=round(float((np.sign(ok["d"]) * ga * wgt).sum() / wgt.sum()), 3),
                         cost_bp_vs_yahoo_open=round(float((np.sign(ok["d"]) * gy * wgt)[oky].sum() / wgt[oky].sum()), 3),
                         alpaca_open_minus_yahoo_open_signed_bp=round(
                             float((np.sign(ok["d"]) * gya * wgt)[oky].sum() / wgt[oky].sum()), 3),
                         yahoo_open_differs_over_1bp_pct=round(float((gya[oky].abs() > 1).mean() * 100), 1),
                         abs_gap_bp_mean=round(float((ga.abs() * wgt).sum() / wgt.sum()), 2)))
        if name == "all":
            # day-clustered standard error of the signed cost
            ok = ok.assign(num=np.sign(ok["d"]) * ga * wgt, den=wgt)
            byd = ok.groupby("date")[["num", "den"]].sum()
            c = byd["num"] / byd["den"]
            rows[-1]["cost_vs_alpaca_open_daily_mean_bp"] = round(float(c.mean()), 3)
            rows[-1]["cost_vs_alpaca_open_daily_se_bp"] = round(float(c.std(ddof=1) / np.sqrt(len(c))), 3)
            rows[-1]["by_year"] = {y: round(float(v), 3) for y, v in c.groupby(c.index.str[:4]).mean().items()}
    res["signed_by_week_reversal_big_hold"] = rows
    OUT.mkdir(exist_ok=True)
    f.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def sample() -> pd.DataFrame:
    """The pre-registered M2 sample: every 18th trading day of 2019-21, 100 BIG names a day, seeded."""
    t = big_table()
    cal = SO.calendar()
    cal = cal[(cal["date"] >= C_FIRST) & (cal["date"] <= C_LAST)].reset_index(drop=True)
    rng = np.random.default_rng(SEED)
    out = []
    for i in range(0, len(cal), 18):
        day = cal.loc[i, "date"]
        g = t[t["date"] == day].sort_values("symbol")
        pick = rng.choice(len(g), size=min(100, len(g)), replace=False)
        s = g.iloc[np.sort(pick)].copy()
        s["sess_close"] = cal.loc[i, "close"]
        out.append(s)
    return pd.concat(out, ignore_index=True)


def _quote_at(args):
    day, sym, label, t = args
    for back in (60, 1800):
        j = A.get("/quotes", {"symbols": sym, "start": SO.iso(day, t - back * NS), "end": SO.iso(day, t), "limit": 1,
                              "feed": "sip", "sort": "desc"})
        q = (j.get("quotes") or {}).get(sym, [])
        if q:
            return day, sym, label, q[0]["bp"], q[0]["ap"], (t - SO.tns(q[0]["t"])) / NS
    return day, sym, label, np.nan, np.nan, np.nan


def m2():
    s = sample()
    if not QUOTES.exists():
        jobs = []
        for _, r in s.iterrows():
            tc = SO.utc_ns(r["date"], r["sess_close"])
            jobs += [(r["date"], r["symbol"], "09:31", SO.utc_ns(r["date"], "09:31")),
                     (r["date"], r["symbol"], "09:35", SO.utc_ns(r["date"], "09:35")),
                     (r["date"], r["symbol"], "10 min before the close", tc - 600 * NS)]
        rows = []
        with ThreadPoolExecutor(8) as ex:
            for k, got in enumerate(ex.map(_quote_at, jobs)):
                rows.append(got)
                if k % 1000 == 0:
                    print(f"quote {k + 1}/{len(jobs)}", flush=True)
        pd.DataFrame(rows, columns=["date", "symbol", "time", "bid", "ask", "age_s"]).to_parquet(QUOTES, index=False)
    q = pd.read_parquet(QUOTES).merge(s[["date", "symbol", "adv"]], on=["date", "symbol"])
    q = q[(q["bid"] > 0) & (q["ask"] >= q["bid"])]
    q["half_bp"] = (q["ask"] - q["bid"]) / (q["ask"] + q["bid"]) * 1e4

    def d(x):
        return dict(n=int(len(x)), mean_bp=round(float(x.mean()), 2), median_bp=round(float(x.median()), 2),
                    p90_bp=round(float(x.quantile(0.9)), 2))

    res = dict(sample_days=int(s["date"].nunique()), name_days=int(len(s)),
               half_spread={t: d(g["half_bp"]) for t, g in q.groupby("time")},
               by_adv={name: {t: d(g["half_bp"]) for t, g in q[(q["adv"] >= lo) & (q["adv"] < hi)].groupby("time")}
                       for lo, hi, name in GROUPS})
    OUT.mkdir(exist_ok=True)
    (OUT / "o1_c1_m2.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"close5": close5, "m1": m1, "m2": m2}[sys.argv[1]]()
