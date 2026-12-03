"""Profit lane P1: score the pre-registered rows of PREREG_P1.md once and write the registry and the result files.

    python3 runs/profit/portfolio.py            # prints the table, writes runs/profit/results/p1_*.{json,csv}

Rows: S1, S1 fixed size, S2, S2 long-or-flat, S3, S3 capped, P (the judged row: S1 + S2 at equal risk), P3.
Every statistic is on daily returns (the day is the cluster). Dollars: a row is scaled so one day's standard deviation
is $1,000.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import daily_data as DD  # noqa: E402
import s1_noise as S1  # noqa: E402
import s2_tsmom as S2  # noqa: E402

OUT = HERE / "results"
EARLY_END, LATE_START = pd.Timestamp("2014-01-01"), pd.Timestamp("2019-01-01")
BAR = 4.14
WIN, WIN_MIN = 126, 60


def nw_t(x: np.ndarray, lags: int = 5) -> float:
    x = np.asarray(x, float)
    n = len(x)
    d = x - x.mean()
    v = (d @ d) / n
    for k in range(1, lags + 1):
        v += 2 * (1 - k / (lags + 1)) * (d[k:] @ d[:-k]) / n
    return float(x.mean() / np.sqrt(v / n))


def stats(x: pd.Series) -> dict:
    x = x.dropna()
    n, mu, sd = len(x), x.mean(), x.std(ddof=1)
    usd = x / sd * 1000.0
    eq = usd.cumsum()
    yrs = n / 252.0
    return dict(days=int(n), years=round(yrs, 2), sharpe=round(float(mu / sd * np.sqrt(252)), 3),
                t=round(float(mu / sd * np.sqrt(n)), 2), t_nw=round(nw_t(x.to_numpy()), 2),
                usd_total=round(float(usd.sum())), usd_year=round(float(usd.sum() / yrs)),
                dd=round(float((eq - eq.cummax().clip(lower=0)).min())),
                ann_ret_pct=round(float(mu * 252 * 100), 2), ann_vol_pct=round(float(sd * np.sqrt(252) * 100), 2))


def split(x: pd.Series) -> tuple[pd.Series, pd.Series]:
    return x[x.index < EARLY_END], x[x.index >= LATE_START]


def scaled(x: pd.Series) -> pd.Series:
    """x / standard deviation of its own previous 126 scored days (at least 60), inside each CHOOSE period."""
    parts = []
    for seg in split(x.dropna()):
        parts.append(seg / seg.shift(1).rolling(WIN, min_periods=WIN_MIN).std())
    return pd.concat(parts)


def combine(sleeves: list[pd.Series]) -> pd.Series:
    df = pd.concat([scaled(s) for s in sleeves], axis=1).dropna()
    return df.mean(axis=1)


def row(name: str, x: pd.Series, x2: pd.Series | None = None, judged: bool = False) -> dict:
    a, z = split(x.dropna())
    r = dict(name=name, **stats(x))
    r["sharpe_2010_13"], r["t_2010_13"] = stats(a)["sharpe"], stats(a)["t"]
    r["sharpe_2019_22"], r["t_2019_22"] = stats(z)["sharpe"], stats(z)["t"]
    if x2 is not None:
        r["t_2x"] = stats(x2)["t"]
    if judged:
        ok = r["t"] >= 2 and a.mean() > 0 and z.mean() > 0 and r.get("t_2x", -1) > 0
        r["verdict"] = "PASS (ask for the 2014-18 look)" if ok else "not confirmed"
        r["counted_bar"] = f"t {r['t']} against {BAR}"
    return r


def alpha_t(y: pd.Series, m: pd.Series) -> dict:
    df = pd.concat([y, m], axis=1).dropna()
    X = np.c_[np.ones(len(df)), df.iloc[:, 1]]
    b, *_ = np.linalg.lstsq(X, df.iloc[:, 0], rcond=None)
    res = df.iloc[:, 0] - X @ b
    se = np.sqrt(res.var(ddof=2) * np.linalg.inv(X.T @ X)[0, 0])
    return dict(beta=round(float(b[1]), 3), alpha_yr_pct=round(float(b[0] * 252 * 100), 2), alpha_t=round(float(b[0] / se), 2))


def main() -> None:
    OUT.mkdir(exist_ok=True)
    s1, s1f, s1x2 = S1.sleeve(True), S1.sleeve(False), S1.sleeve(True, 2.0)
    s2, s2l, s2x2 = S2.sleeve_s2(), S2.sleeve_s2(long_only=True), S2.sleeve_s2(cost_mult=2.0)
    s3, s3c, s3x2 = S2.sleeve_s3(), S2.sleeve_s3(cap=2.0), S2.sleeve_s3(cost_mult=2.0)
    win = s1.index                                                # the D88 window, as S1's scored days
    on = lambda x: x.reindex(win).dropna()                        # noqa: E731
    P, P2 = combine([s1["net"], on(s2["net"])]), combine([s1x2["net"], on(s2x2["net"])])
    P3, P32 = combine([s1["net"], on(s2["net"]), on(s3["net"])]), combine([s1x2["net"], on(s2x2["net"]), on(s3x2["net"])])
    rows = [
        row("S1 intraday momentum, sized (ES+NQ+YM)", s1["net"], s1x2["net"]),
        row("S1 fixed size", s1f["net"]),
        row("S2 trend, 24 ETFs (D88 window)", on(s2["net"]), on(s2x2["net"])),
        row("S2 long-or-flat (D88 window)", on(s2l["net"])),
        row("S3 vol-managed SPY (D88 window)", on(s3["net"]), on(s3x2["net"])),
        row("S3 capped at 2 (D88 window)", on(s3c["net"])),
        row("P = S1 + S2 equal risk  [JUDGED]", P, P2, judged=True),
        row("P3 = S1 + S2 + S3", P3, P32),
    ]
    extra = {
        "S1 by market": {s: stats(s1[f"net_{s}"]) for s in ("ES", "NQ", "YM")},
        "S1 gross (before costs)": stats(s1["gross"]),
        "S1 fills a market-day": round(float(s1["fills"].sum() / s1["n"].sum()), 2),
        "S1 mean leverage": None,
        "S2 own window (all CHOOSE days it has)": row("S2 own window", s2["net"], s2x2["net"]),
        "S2 gross": stats(on(s2["gross"])),
        "S2 mean gross leverage": round(float(s2["lev"].mean()), 2),
        "S3 own window": row("S3 own window", s3["net"]),
        "S3 against holding SPY (own window)": alpha_t(s3["net"], s3["mkt"]),
        "SPY excess return (D88 window)": stats(on(s3["mkt"])),
        "P against SPY": alpha_t(P, s3["mkt"]),
        "correlation S1, S2 (D88 window)": round(float(pd.concat([s1["net"], on(s2["net"])], axis=1).dropna().corr().iloc[0, 1]), 3),
        "P by year ($ at $1k risk a day)": {str(y): round(float(v)) for y, v in
                                            (P / P.std(ddof=1) * 1000).groupby(P.index.year).sum().items()},
    }
    cols = ["name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe_2010_13", "sharpe_2019_22", "usd_year", "usd_total", "dd", "verdict"]
    tab = pd.DataFrame(rows).reindex(columns=cols)
    pd.set_option("display.width", 250)
    print(tab.to_string(index=False))
    print(json.dumps(extra, indent=1, default=str))
    tab.to_csv(OUT / "p1_rows.csv", index=False)
    (OUT / "p1_result.json").write_text(json.dumps({"rows": rows, "extra": extra}, indent=1, default=str))
    pd.DataFrame({"S1": s1["net"], "S2": on(s2["net"]), "S3": on(s3["net"]), "P": P, "P3": P3}).to_csv(OUT / "p1_daily.csv")


if __name__ == "__main__":
    main()
