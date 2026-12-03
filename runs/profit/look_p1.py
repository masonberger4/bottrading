"""Profit lane, LOOK 4 OF 5: the registered rows of PREREG_P1.md (rule frozen at dc5a992) on 2014-01-01..2018-12-31.
Approved by the coordinator 2026-12-03 18:59 UTC. Written and pushed BEFORE it is run; it is run ONCE.

    python3 runs/profit/look_p1.py      # prints the rows for 2014-18 and writes results/look_p1_result.json

PASS RULE FOR THE LOOK (the coordinator's approval, written before the run): P has a positive mean with t >= 1 on
2014-18, and S2 is positive alone. Secondary line (the coordinator's request): the plain half-and-half mix of S1 and S2,
each divided by its own standard deviation over 2014-18.

How the frozen rule is applied to 2014-18 (decided here, before the run):
- 2014-18 follows 2010-13 without a break, so warm-ups use the days before: S1's 14 tradable days and its 14 daily
  returns come from late 2013; the scaling of P ("its own previous 126 scored days") runs over 2010-09..2018 as one
  stretch. So no day of 2014-18 is dropped as warm-up, and every statistic printed is of days dated 2014-18 only.
- S1's bars: 2014-15 from the Databento files chained exactly as `fut_hist._chain` does (its first lines, repeated here
  because `_chain` returns CHOOSE years only), 2016-18 from the engine's fixed-roll files. Costs `fut_hist.cost_bp`.
  CHECK before anything of 2014-18 is computed: S1 rebuilt on this path for 2010-09..2013 must equal the registered
  daily returns in results/p1_daily.csv after their warm-up.
- S2 / S3: the same functions on the same close files, rows dated 2014-18.
- Nothing dated 2014-18 is written except the result rows (no daily file).
"""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "loop"))
import daily_data as DD  # noqa: E402
import fut_hist as FH  # noqa: E402
import portfolio as PF  # noqa: E402
import s1_noise as S1  # noqa: E402
import s2_tsmom as S2  # noqa: E402

A, Z = pd.Timestamp("2014-01-01"), pd.Timestamp("2019-01-01")
KEEP = ["open", "high", "low", "close", "volume", "adj"]


def bars_2010_18(sym: str) -> pd.DataFrame:
    """Back-adjusted 1-minute bars with adj, 2010-09-01 .. 2018-12-31 (the first lines of `fut_hist._chain`, then the engine)."""
    v0 = FH._read_dbn(FH.SRC / "fut_2010-15" / f"{sym}_ohlcv1m_2010-09_2015.dbn.zst")
    run = v0.instrument_id.ne(v0.instrument_id.shift()).cumsum()
    last = pd.Series(np.asarray(FH.session_date(v0.index)), index=v0.index).groupby(run.values).max()
    v0["exp"] = run.map({k: next(e for e in FH.EXP if e >= v) for k, v in last.items()}).values
    files = sorted(glob.glob(str(FH.SRC / "roll_next_2010-15" / f"{sym}*.dbn.zst")))
    assert len(files) == 22
    nx = []
    for f in files:
        d = FH._read_dbn(f)
        key = pd.Series(list(zip(d.symbol.astype(str), d.index.year)))
        d["exp"] = key.map({k: FH.sym_exp(*k) for k in set(key)}).values
        nx.append(d)
    pool = pd.concat([v0[FH.COLS], pd.concat(nx)[FH.COLS]])
    pool.index = pd.DatetimeIndex(pool.index).tz_convert(FH.NY)
    pool = pool[~pool.set_index("instrument_id", append=True).index.duplicated(keep="first")].sort_index()
    sd = FH.session_date(pool.index)
    us = sd.unique()
    want = sd.map(dict(zip(us, FH.target(us))))
    out = pool[pool.exp.values == np.asarray(want)]
    assert out.index.is_unique and out.index.is_monotonic_increasing
    df = FH.adjust_last_common(out[["open", "high", "low", "close", "volume", "instrument_id"]], pool)
    import pyarrow.parquet as pq
    first = pq.ParquetFile(FH.ENGINE / f"{sym}_1min_dbmeta.parquet").read_row_group(0).slice(0, 1).to_pandas()
    adj0 = float(first["adj"].iloc[0])
    assert int(df.instrument_id.iloc[-1]) == int(first["instrument_id"].iloc[0])
    for c in ("open", "high", "low", "close", "adj"):
        df[c] = df[c] + adj0
    flt = [("ts_event", ">=", pd.Timestamp("2016-01-01", tz=FH.NY)), ("ts_event", "<", pd.Timestamp("2019-01-01", tz=FH.NY))]
    e = pd.read_parquet(FH.ENGINE / f"{sym}_1min_db.parquet", filters=flt)
    m = pd.read_parquet(FH.ENGINE / f"{sym}_1min_dbmeta.parquet", filters=flt)
    assert e.index.equals(m.index)
    e = e.join(m)
    df = df[df.index < e.index[0]]
    out = pd.concat([df[KEEP], e[KEEP]])
    assert out.index.is_unique and out.index.is_monotonic_increasing
    return out


def s1_all(sized: bool, cost_mult: float, mats: dict) -> pd.DataFrame:
    per = {}
    for s, m in mats.items():
        per[s] = S1.simulate(m, FH.cost_bp(s, m["open"][:, 0]), sized, cost_mult)
    net = pd.concat({s: x["net"] for s, x in per.items()}, axis=1)
    out = pd.DataFrame({"net": net.mean(axis=1), "gross": pd.concat({s: x["gross"] for s, x in per.items()}, axis=1).mean(axis=1)})
    for s in mats:
        out[f"net_{s}"] = net[s]
    return out


def scaled_one_stretch(x: pd.Series) -> pd.Series:
    x = x.dropna()
    return x / x.shift(1).rolling(PF.WIN, min_periods=PF.WIN_MIN).std()


def look(x: pd.Series) -> pd.Series:
    return x[(x.index >= A) & (x.index < Z)].dropna()


def row(name: str, x: pd.Series, x2: pd.Series | None = None) -> dict:
    x = look(x)
    r = dict(name=name, **PF.stats(x))
    if x2 is not None:
        r["t_2x"] = PF.stats(look(x2))["t"]
    r["by_year_usd"] = {str(y): round(float(v)) for y, v in (x / x.std(ddof=1) * 1000).groupby(x.index.year).sum().items()}
    return r


def main() -> None:
    mats = {s: S1.day_matrix(bars_2010_18(s)) for s in FH.SYMS}
    s1, s1f, s1x2 = s1_all(True, 1.0, mats), s1_all(False, 1.0, mats), s1_all(True, 2.0, mats)
    # integrity: this path reproduces the registered S1 of 2010-13 (the registered series starts after its own warm-up)
    reg = pd.read_csv(HERE / "results" / "p1_daily.csv", index_col=0, parse_dates=True)["S1"].dropna()
    reg = reg[reg.index < A]
    mine = s1["net"].reindex(reg.index)
    assert mine.notna().all() and np.allclose(mine.to_numpy(), reg.to_numpy(), rtol=0, atol=1e-10), "S1 path differs from the registered run"
    print(f"integrity: S1 on this path equals the registered run on {len(reg)} days of 2010-13")

    cash = S2._cash_all()
    cl = DD.closes(DD.UNIVERSE)
    spy = DD.closes(("SPY",))["SPY"]
    s2 = S2.tsmom(cl, cash, DD.SIDE_BP, DD.BORROW_YR)
    s2l = S2.tsmom(cl, cash, DD.SIDE_BP, DD.BORROW_YR, long_only=True)
    s2x2 = S2.tsmom(cl, cash, DD.SIDE_BP, DD.BORROW_YR, cost_mult=2.0)
    s3 = S2.volman(spy, cash, DD.SIDE_BP["SPY"])
    s3c = S2.volman(spy, cash, DD.SIDE_BP["SPY"], cap=2.0)
    s3x2 = S2.volman(spy, cash, DD.SIDE_BP["SPY"], cost_mult=2.0)
    span = lambda x: x[(x.index >= pd.Timestamp("2010-09-01")) & (x.index < Z)].reindex(s1.index).dropna()   # noqa: E731

    def comb(parts):
        return pd.concat([scaled_one_stretch(p) for p in parts], axis=1).dropna().mean(axis=1)

    P, P2 = comb([s1["net"], span(s2["net"])]), comb([s1x2["net"], span(s2x2["net"])])
    P3 = comb([s1["net"], span(s2["net"]), span(s3["net"])])
    a, b = look(s1["net"]), look(span(s2["net"]))
    both = pd.concat([a / a.std(ddof=1), b / b.std(ddof=1)], axis=1).dropna().mean(axis=1)
    rows = [row("S1 intraday momentum, sized (ES+NQ+YM)", s1["net"], s1x2["net"]), row("S1 fixed size", s1f["net"]),
            row("S2 trend, 24 ETFs", span(s2["net"]), span(s2x2["net"])), row("S2 long-or-flat", span(s2l["net"])),
            row("S3 vol-managed SPY", span(s3["net"]), span(s3x2["net"])), row("S3 capped at 2", span(s3c["net"])),
            row("P = S1 + S2 equal risk  [JUDGED]", P, P2), row("P3 = S1 + S2 + S3", P3),
            row("secondary: plain half-and-half mix of S1 and S2", both)]
    p, s2r = rows[6], rows[2]
    ok = p["t"] >= 1 and p["usd_total"] > 0 and s2r["usd_total"] > 0
    verdict = "LOOK PASSED" if ok else "LOOK FAILED"
    extra = {"verdict": verdict, "rule": "P positive with t >= 1 on 2014-18 and S2 positive alone",
             "S1 by market": {s: PF.stats(look(s1[f"net_{s}"])) for s in FH.SYMS}, "S1 gross": PF.stats(look(s1["gross"])),
             "S2 gross": PF.stats(look(span(s2["gross"]))), "SPY excess": PF.stats(look(span(s3["mkt"]))),
             "S3 against holding SPY": PF.alpha_t(look(span(s3["net"])), look(span(s3["mkt"]))),
             "P against SPY": PF.alpha_t(look(P), look(span(s3["mkt"]))),
             "correlation S1, S2": round(float(pd.concat([a, b], axis=1).dropna().corr().iloc[0, 1]), 3),
             "tradable S1 days": {s: int(look(s1[f"net_{s}"]).count()) for s in FH.SYMS}}
    cols = ["name", "days", "sharpe", "t", "t_nw", "t_2x", "usd_year", "usd_total", "dd"]
    pd.set_option("display.width", 250)
    print(pd.DataFrame(rows).reindex(columns=cols).to_string(index=False))
    print(verdict)
    print(json.dumps(extra, indent=1, default=str))
    print(json.dumps({r["name"]: r["by_year_usd"] for r in rows}, indent=1))
    (HERE / "results" / "look_p1_result.json").write_text(json.dumps({"rows": rows, "extra": extra}, indent=1, default=str))


if __name__ == "__main__":
    main()
