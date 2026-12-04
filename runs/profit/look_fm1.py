"""Profit lane FM1, THE LANE'S OWN LOOKS (approved by the coordinator 2026-12-04 00:36 UTC; written and pushed at
5f57465 BEFORE they were run; RUN ONCE on 2026-12-04: FM-D FAILED, FM-C PASSED, FM-A2 FAILED; do not run again;
outside the project's five holdout looks):

  Look 1: FM-D (Connors RSI(2) on SPY) on 2014-01-01..2018-12-31. These years are after the 2008 book.
  Look 2: FM-C (TQQQ For The Long Term) and FM-A2 (QQQ dip-buy with the 300-day exit) on 2023-01-01 to the last bar
          on disk. These are the years after FM-C was posted (2022); FM-A2 was posted 2024-05-20, so its row
          "after the post" (2024-05-21 on) is printed beside its whole-window row.

    python3 runs/profit/look_fm1.py --dry      # plumbing on random returns; prints, writes nothing
    python3 runs/profit/look_fm1.py --check    # rebuilds the CHOOSE rows and compares with results/fm1_daily_etf.csv; no sealed number
    python3 runs/profit/look_fm1.py            # THE LOOKS: check first, then the rows; writes results/look_fm1_result.json

The rules are frozen as scored in PREREG_FM1.md (d07683a, code e118f53, result 850e451): same funds, thresholds, fills at
the signal close, costs (2 bp a side SPY, QQQ, TLT; 5 bp the 3x funds; 10 bp UVXY), bill rate, Wilder RSI.

PASS LINES (written before the run), after costs, daily statistics:
  FM-D on 2014-18:  mean above zero with t >= 1, and alpha over holding SPY above zero.
  FM-C on 2023 on:  mean above zero with t >= 1, still above zero at twice the costs, and alpha over holding TQQQ above zero.
  FM-A2 on 2023 on: mean above zero with t >= 1, and alpha over holding QQQ above zero.
A pass earns a forward paper book of that rule, priced for a small account; it is still not a confirmed result (the
counted bar is 4.14 and these rules were picked because their posts looked good). A fail closes that rule as posted.

What is known before the run and cannot be un-known: on CHOOSE years FM-D made Sharpe 0.73 (0.46 after the book, alpha
t 0.62), FM-C 2.29 (t 5.72; a day late 2.66), FM-A2 0.75 (0.34 in 2019-22). Composer's own page claims about 62% a
year for FM-C from 2023-01-24 at Sharpe about 1.1 with a 57% drawdown. Stocks rose strongly in 2023 and 2024 (public).
Power: FM-D at Sharpe 0.45 on 5 years, t about 1.0, about 50% to clear t >= 1. FM-C at 1.0 on 3.9 years, t about 2,
about 84%. FM-A2 at 0.4 on 3.9 years, t about 0.8, about 42%: a miss there would be weak evidence.

Conditions of the coordinator's ruling, kept here: only daily Yahoo bars of the funds these rules trade are read; only
FM-D, FM-C and FM-A2 rows are computed and reported; no trend, month-end, intraday or other P / S1 / S2 / S4 statistic
is formed on 2023 on; no futures file and no minute file is opened; P, S2 and S4 stay frozen.

How the frozen rules meet the windows (decided here): positions run continuously from each fund's first bar, as in
the registered run, so a trade open on the first day of a window is kept; only returns dated inside the window are
scored. Nothing dated in a look window is written except the result rows (no daily file). Look rows are not counted
(ids FK0001 on). For a small account each row also prints the plain annual return, volatility and deepest drawdown
of the rule held without leverage (bill interest earned on idle cash).
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fm_rules as R  # noqa: E402
import forum_data as FD  # noqa: E402
import portfolio as PF  # noqa: E402
import portfolio_fm1 as PM  # noqa: E402

OUT = HERE / "results"
REG = HERE / "registry.csv"
LOOK_D = ("2014-01-01", "2019-01-01")
LOOK_CA = ("2023-01-01", "2100-01-01")
A2_POSTED = "2024-05-21"


def window(a: str, z: str):
    return lambda s: s[(s.index >= pd.Timestamp(a)) & (s.index < pd.Timestamp(z))]


def plain(net: pd.Series, cash: pd.Series) -> dict:
    """The rule held without leverage in a cash account: compound return, volatility and deepest drawdown, percent."""
    tot = net + cash.reindex(net.index).ffill().fillna(0.0)
    eq = (1 + tot).cumprod()
    yrs = len(tot) / 252.0
    return dict(years=round(yrs, 2), cagr_pct=round(float((eq.iloc[-1] ** (1 / yrs) - 1) * 100), 1),
                vol_pct=round(float(tot.std(ddof=1) * np.sqrt(252) * 100), 1),
                max_drawdown_pct=round(float((eq / eq.cummax() - 1).min() * 100), 1),
                by_year_pct={str(y): round(float(((1 + v).prod() - 1) * 100), 1) for y, v in tot.groupby(tot.index.year)})


def look_row(name: str, sc: dict, bench: pd.DataFrame, cash: pd.Series, need_2x: bool, judged: bool = True) -> dict:
    x, x2 = sc["x1"]["net"], sc["x2"]["net"]
    r = dict(name=name, **PF.stats(x))
    r["t_2x"], r["t_day_late"] = PF.stats(x2)["t"], PF.stats(sc["late"]["net"])["t"]
    al = PM.ols_alpha(x, bench)
    r.update(alpha_t=al["alpha_t"], alpha_yr_pct=al["alpha_yr_pct"], betas=al["betas"])
    r["share_of_days_held"] = round(float((sc["x1"]["exposure"] > 0).mean()), 3)
    r["plain_account"] = plain(x, cash)
    r["first_day"], r["last_day"] = str(x.index[0].date()), str(x.index[-1].date())
    if judged:
        ok = x.mean() > 0 and r["t"] >= 1 and al["alpha_yr_pct"] > 0 and (x2.mean() > 0 or not need_2x)
        r["verdict"] = "LOOK PASSED" if ok else "LOOK FAILED: closed as posted"
    return r


def build(dry: bool):
    rng = np.random.default_rng(11)
    cash = FD.cash_all()

    def rets(tickers):
        r = FD.total_returns(tickers)
        if dry:
            r = pd.DataFrame(rng.normal(0.0, 0.01, r.shape), index=r.index, columns=r.columns).where(r.notna())
        return r

    excess = lambda r: r.sub(cash.reindex(r.index).ffill().fillna(0.0), axis=0)   # noqa: E731
    qr, sr = rets(("QQQ",)), rets(("SPY",))
    wa = pd.DataFrame({"QQQ": R.pos_a(FD.bars("QQQ"), 300)})
    wd = pd.DataFrame({"SPY": R.pos_d(FD.bars("SPY")["close"])})
    wc = R.weights_from_choice(R.ftlt(FD.closes(FD.FM_C)))
    cr = rets(tuple(wc.columns) + (("TQQQ",) if "TQQQ" not in wc.columns else ()))
    return dict(cash=cash, A2=(wa, qr, excess(qr)), D=(wd, sr, excess(sr)), C=(wc, cr, excess(cr[["TQQQ"]])))


def check(b) -> None:
    """The CHOOSE rows rebuilt on this module's path must equal the registered daily file, day for day."""
    ref = pd.read_csv(OUT / "fm1_daily_etf.csv", index_col=0, parse_dates=True)
    for key, col, start in (("A2", "FM-A2", None), ("C", "FM-C", None), ("D", "FM-D", "1994-01-01")):
        w, r, _ = b[key]
        x = PM.etf_rule(w, r, b["cash"], start=start)["x1"]["net"]
        y = ref[col].dropna()
        assert len(x) == len(y) and np.allclose(x.to_numpy(), y.to_numpy(), atol=1e-12), f"{col} does not rebuild"
        print(f"check {col}: {len(x)} CHOOSE days rebuilt exactly")


def main(dry: bool = False, only_check: bool = False) -> None:
    b = build(dry)
    if not dry:
        check(b)
    if only_check:
        return
    cash = b["cash"]
    kd, kc = window(*LOOK_D), window(*LOOK_CA)
    d = PM.etf_rule(*b["D"][:2], cash, keep=kd)
    c = PM.etf_rule(*b["C"][:2], cash, keep=kc)
    a = PM.etf_rule(*b["A2"][:2], cash, keep=kc)
    a_post = {k: v[v.index >= pd.Timestamp(A2_POSTED)] for k, v in a.items()}
    rows = [
        look_row("FM-D Connors RSI(2) on SPY, 2014-18  [LOOK 1]", d, b["D"][2], cash, need_2x=False),
        look_row("FM-C TQQQ For The Long Term, 2023 on  [LOOK 2]", c, b["C"][2], cash, need_2x=True),
        look_row("FM-A2 QQQ dip-buy with the 300-day exit, 2023 on  [LOOK 2]", a, b["A2"][2], cash, need_2x=False),
        look_row("FM-A2 after it was posted (2024-05-21 on)", a_post, b["A2"][2], cash, need_2x=False, judged=False),
    ]
    choice = R.ftlt(FD.closes(FD.FM_C))
    extra = {"FM-C share of days in each fund, 2023 on": kc(choice).value_counts(normalize=True).round(3).to_dict(),
             "FM-C by year ($ at $1k risk a day)": PM.usd_year(c["x1"]["net"]),
             "FM-A2 by year ($ at $1k risk a day)": PM.usd_year(a["x1"]["net"]),
             "FM-D by year ($ at $1k risk a day)": PM.usd_year(d["x1"]["net"])}
    cols = ["name", "days", "sharpe", "t", "t_nw", "t_2x", "t_day_late", "alpha_t", "alpha_yr_pct", "usd_year", "dd",
            "share_of_days_held", "verdict"]
    pd.set_option("display.width", 300)
    pd.set_option("display.max_colwidth", 70)
    print(("DRY RUN (random returns)\n" if dry else "") + pd.DataFrame(rows).reindex(columns=cols).to_string(index=False))
    print(json.dumps({"plain": {r["name"]: r["plain_account"] for r in rows}, "windows": {r["name"]: [r["first_day"], r["last_day"]] for r in rows},
                      "extra": extra}, indent=1, default=str))
    if dry:
        return
    (OUT / "look_fm1_result.json").write_text(json.dumps({"rows": rows, "extra": extra}, indent=1, default=str))
    if "FK0001" not in REG.read_text():
        with REG.open("a", newline="") as f:
            w = csv.writer(f)
            for k, r in enumerate(rows):
                w.writerow([f"FK{1 + k:04d}", "2026-12-04", "FM1 look (lane's own)", r["name"], f"{r['first_day']}..{r['last_day']}",
                            r["days"], r["sharpe"], r["t"], r["t_nw"], r["t_2x"], "", "", r["usd_year"], r["usd_total"], r["dd"],
                            "look row (not counted)", r.get("verdict", "reported")])


if __name__ == "__main__":
    main(dry="--dry" in sys.argv, only_check="--check" in sys.argv)
