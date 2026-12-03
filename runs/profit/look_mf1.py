"""Profit lane MF1, THE LANE'S OWN LOOK AT 2014-18 (pushed at 4784255 before approval and before the run; approved by the
coordinator 2026-12-03 22:44 UTC; RUN ONCE: LOOK PASSED; do not run again): the
registered rule of PREREG_MF1.md (frozen at effc0b6, code at 7d7e8bb, result at 8174391) on 2014-01-01..2018-12-31.
It needs the coordinator's approval before the real run; it is outside the project's five holdout looks (a new lane's
own sealed window). Written and pushed BEFORE it is run; it is run ONCE.

    python3 runs/profit/look_mf1.py --dry      # plumbing on random returns; prints, writes nothing
    python3 runs/profit/look_mf1.py --check    # rebuilds the judged years and compares with results/mf1_daily.csv; no 2014-18 number
    python3 runs/profit/look_mf1.py            # THE LOOK (after approval): prints the rows, writes results/look_mf1_result.json

PASS RULE FOR THE LOOK (written before the run), on 2014-18, honest statistics as in the lane (Newey-West, 20 lags):
  (1) the judged row (R21, hold 30 / re-buy block 30, all 97 funds) has a positive mean over bills with t >= 1;
  (2) its alpha over holding the same funds (same-day regression) is positive with t >= 1;
  (3) its mean is above the mean of the same rule on the four ETFs at traded prices, after costs.
A pass earns: a forward paper test of the rule on the no-load funds and the broker question for Mase; 2023 on stays
sealed for one last check before any money. A fail closes the family: nothing else is tried on these funds.

What is known before the run and cannot be un-known: on the judged years the row made monthly Sharpe 1.05 (NW t 3.03),
alpha over holding 2.82% a year (t 2.81), 2.79% a year more than the ETF form (t 4.14); S2 made nothing in 2014-18
(0.04 in look 4), and 2015 and 2018 were poor years for credit. Power: if the alpha is half its judged size
(about 1.4% a year on about 2.8% of leftover risk), t over five years is about 1.1 and the chance of clearing (2) is
about 55%; at the full size about 90%.

How the frozen rule is applied to 2014-18 (decided here, before the run):
- As every open period did, 2014-18 starts flat with clean clocks on its first day and ends flat. Signals use NAVs up
  to the day before, as always (the last days of 2013 are signal input).
- CHECK before any 2014-18 return is formed: the rows rebuilt on this module's path for the judged years must equal
  results/mf1_daily.csv on every day (`--check`, also run first inside the look).
- Rows looked at (ids ML0001-ML0006; look rows are not counted): held; R21 no hold rule; R21 hold 30 / block 30 [THE
  LOOK'S ROW]; R21 hold 90 / block 30; the look's row on the 27 no-load funds; the ETF-traded comparison.
- Nothing dated 2014-18 is written except the result rows (no daily file). 2023 on stays sealed.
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
import daily_data as DD  # noqa: E402
import mf_data as MD  # noqa: E402
import mf_trend as MT  # noqa: E402
import portfolio as PF  # noqa: E402
import portfolio_mf1 as PM  # noqa: E402

OUT = HERE / "results"
REG = HERE / "registry.csv"
LOOK = (("2014-01-01", "2019-01-01"),)
WINDOW = "2014-18 (the lane's own look)"
KEYS = (("held", "MF1 Held: the basket of funds, always in"),
        ("R21_norule", "MF1 R21, no hold rule (not allowed to a retail account)"),
        ("R21_H30", "MF1 R21, hold 30 / re-buy block 30 [THE LOOK'S ROW]"),
        ("R21_H90", "MF1 R21, hold 90 / block 30"),
        ("R21_H30_noload", "MF1 R21, hold 30 / block 30, the 27 no-load funds only"),
        ("ETF_traded", "MF1 the E21 rule on the four ETFs at traded prices, after costs"))


def inputs(dry: bool):
    p = MD.panel()
    rf = (DD.closes((DD.CASH,))[DD.CASH] / 100.0 / 252.0).shift(1)
    etfs = sorted(set(MD.ETF.values()))
    if dry:
        rng = np.random.default_rng(5)
        cal = p["nav"].index[p["nav"].index >= MT.START]
        mask = p["nav"].reindex(cal).ffill().notna().to_numpy()
        ret = pd.DataFrame(np.where(mask, rng.normal(0.0002, 0.003, mask.shape), np.nan), index=cal, columns=p["nav"].columns)
        etf = pd.DataFrame(rng.normal(0.0002, 0.004, (len(cal), len(etfs))), index=cal, columns=etfs)
    else:
        ret, _ = MT.returns_frame(p["nav"], p["div"])
        etf = DD.closes(tuple(etfs)).pct_change(fill_method=None)
    return p["funds"], ret, rf, etf


def series(funds, ret, rf, etf, spans) -> pd.DataFrame:
    PM.SPANS = spans
    s = PM.build(ret, rf, etf, funds)["series"]
    return s[MD.in_spans(s.index, spans)]


def check(funds, ret, rf, etf) -> float:
    """Largest absolute difference between the judged-year rows rebuilt here and the registered daily file."""
    s = series(funds, ret, rf, etf, (PM.EA, PM.EB, PM.J1, PM.J2))
    reg = pd.read_csv(OUT / "mf1_daily.csv", index_col=0, parse_dates=True)
    cols = [k for k, _ in KEYS]
    a, b = s[cols].reindex(reg.index), reg[cols]
    assert a.notna().equals(b.notna())
    return float((a - b).abs().max().max())


def main() -> None:
    dry, only_check = "--dry" in sys.argv, "--check" in sys.argv
    funds, ret, rf, etf = inputs(dry)
    if not dry:
        d = check(funds, ret, rf, etf)
        print(f"integrity: largest difference from results/mf1_daily.csv on the open years = {d:.2e}")
        assert d < 1e-12
        if only_check:
            return
    s = series(funds, ret, rf, etf, LOOK)
    PM.JUDGED = LOOK
    rows = []
    for k, name in KEYS:
        x = s[k].dropna()
        st = PF.stats(x)
        m = PM.monthly(x)
        sd_m = float(m.std(ddof=1) / np.sqrt(21))
        usd = x / sd_m * 1000.0
        eq = usd.cumsum()
        rows.append(dict(key=k, name=name, **st, t_nw20=round(PF.nw_t(x.to_numpy(), PM.NW), 2), sharpe_monthly=PM.msharpe(x),
                         usd_year_honest=round(float(usd.sum() / st["years"])), dd_honest=round(float((eq - eq.cummax().clip(lower=0)).min())),
                         by_year_pct={int(y): round(float(v.sum() * 100), 2) for y, v in x.groupby(x.index.year)}))
    R = {r["key"]: r for r in rows}
    al = {k: PM.alpha_nw(s[k], s["held"].rename("held").to_frame()) for k in ("R21_norule", "R21_H30", "R21_H90", "R21_H30_noload")}
    diff = (s["R21_H30"] - s["ETF_traded"]).dropna()
    vs_etf = dict(mean_diff_yr_pct=round(float(diff.mean() * 252 * 100), 2), t_nw=round(PF.nw_t(diff.to_numpy(), PM.NW), 2))
    checks = {"1_positive_with_nw_t_at_least_1": bool(R["R21_H30"]["ann_ret_pct"] > 0 and R["R21_H30"]["t_nw20"] >= 1),
              "2_alpha_over_holding_positive_with_t_at_least_1": bool(al["R21_H30"]["alpha_yr_pct"] > 0 and al["R21_H30"]["alpha_t_nw"] >= 1),
              "3_above_the_etf_form": bool(diff.mean() > 0)}
    verdict = "LOOK PASSED" if all(checks.values()) else "LOOK FAILED"
    pd.set_option("display.width", 250)
    print(("DRY RUN ON RANDOM RETURNS (nothing written)\n" if dry else "") +
          pd.DataFrame(rows)[["name", "days", "sharpe", "sharpe_monthly", "t", "t_nw20", "ann_ret_pct", "ann_vol_pct", "usd_year_honest",
                              "dd_honest"]].to_string())
    print(json.dumps(dict(verdict=verdict, checks=checks, alpha_over_holding=al, rule_minus_etf_traded=vs_etf), indent=1))
    if dry:
        return
    (OUT / "look_mf1_result.json").write_text(json.dumps(dict(window=WINDOW, verdict=verdict, checks=checks, rows=rows,
                                                             alpha_over_holding=al, rule_minus_etf_traded=vs_etf), indent=1, default=str))
    if "ML0001" not in REG.read_text():
        with REG.open("a", newline="") as f:
            w = csv.writer(f)
            for i, r in enumerate(rows):
                w.writerow([f"ML{i + 1:04d}", "2026-12-03", "MF1 (effc0b6), look module", f"{r['name']} [survivors only; monthly Sharpe {r['sharpe_monthly']}]",
                            WINDOW, r["days"], r["sharpe"], r["t"], r["t_nw20"], "", "", "", r["usd_year"], r["usd_total"], r["dd"], "no",
                            (verdict + ", reported") if r["key"] == "R21_H30" else "look, reported"])


if __name__ == "__main__":
    main()
