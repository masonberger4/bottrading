"""Profit lane MF1, BROKER FIT (2026-12-04, after Mase named his brokers: Schwab, and a Roth IRA at Vanguard): the
registered rule on the funds each broker lets a small account trade without a fee, scored once.

    python3 runs/profit/mf1_broker_fit.py --dry     # random returns; prints, writes nothing
    python3 runs/profit/mf1_broker_fit.py           # THE RUN: prints, writes results/mf1_broker_fit.json and the registry

AFTER THE FACT, AND SAID SO: both windows have been seen for the full list (judged years: PASS; 2014-18: LOOK PASSED),
so these rows are NOT a test and cannot pass or fail anything. They answer one question: what did the form Mase can
actually place make, so the paper books have a number to be measured against. The fund lists are fixed by the brokers'
fee classes read on 2026-12-04 (`mf1_schwab_funds.csv`, from Schwab's public fund pages), not by any return.

Books (written and pushed before the run):
- SCHWAB: R21, hold more than 90 days, no re-purchase for 30, on the registered funds that are in Schwab's Mutual Fund
  OneSource (no load, no transaction fee) with a retail minimum, no fund redemption fee shown, open to new buyers.
  Hold 90 because Schwab charges $49.95 on a OneSource fund sold 90 days or less after purchase.
- VANGUARD (the Roth IRA): R21, hold more than 30 days, no re-purchase for 30 (Vanguard's own rule is only the 30-day
  re-purchase block), on Vanguard's own four registered funds (VWEHX high-yield; VWAHX, VWLTX, VWITX municipal).
Rows (counted): MF0025 Schwab book and MF0026 Vanguard book on 2010-13 + 2019-22; look rows ML0007, ML0008 the same on
2014-18 (that window is already spent for these funds; look rows are not counted). Statistics as in the lane: monthly
Sharpe, Newey-West t with 20 lags, percent a year over bills, alpha over holding the same funds.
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
import look_mf1 as LK  # noqa: E402
import mf_data as MD  # noqa: E402
import portfolio as PF  # noqa: E402
import portfolio_mf1 as PM  # noqa: E402

OUT = HERE / "results"
REG = HERE / "registry.csv"
TABLE = HERE / "mf1_schwab_funds.csv"
VANGUARD = ("VWEHX", "VWAHX", "VWLTX", "VWITX")
CLOSED = ("PRHYX",)                       # closed to new investors (T. Rowe Price's own page, 2026-12-03)
BAD_DATA = ("LBHYX",)                     # Yahoo's payouts wrong (the review)
FEE_UNCLEAR = ("PAXHX",)                  # 2% fund redemption fee, window not read
JUDGED, LOOK = (PM.J1, PM.J2), LK.LOOK


def schwab_list() -> list:
    t = pd.read_csv(TABLE).set_index("sym")
    ok = t["onesource"].astype(bool) & (t["fund_redemption_fee"] == "0.00%") & (t["min_basic_usd"] <= 3000)
    return [s for s in t.index[ok] if s not in CLOSED + BAD_DATA + FEE_UNCLEAR]


BOOKS = {"SCHWAB": dict(key="R21_H90", name="MF1 broker fit: R21, hold 90 / block 30, Schwab OneSource funds", funds=schwab_list),
         "VANGUARD": dict(key="R21_H30", name="MF1 broker fit: R21, hold 30 / block 30, Vanguard's own four funds", funds=lambda: list(VANGUARD))}


def score(x: pd.Series, held: pd.Series) -> dict:
    x = x.dropna()
    st = PF.stats(x)
    m = PM.monthly(x)
    sd_m = float(m.std(ddof=1) / np.sqrt(21))
    usd = x / sd_m * 1000.0
    eq = usd.cumsum()
    return dict(**st, t_nw20=round(PF.nw_t(x.to_numpy(), PM.NW), 2), sharpe_monthly=PM.msharpe(x),
                usd_year_honest=round(float(usd.sum() / st["years"])), dd_honest=round(float((eq - eq.cummax().clip(lower=0)).min())),
                capital_for_1k_honest=round(1000.0 / sd_m), alpha_over_holding=PM.alpha_nw(x, held.rename("held").to_frame()),
                held_pct_a_year=round(float(held.dropna().mean() * 252 * 100), 2),
                by_year_pct={int(y): round(float(v.sum() * 100), 2) for y, v in x.groupby(x.index.year)})


def main() -> None:
    dry = "--dry" in sys.argv
    funds, ret, rf, etf = LK.inputs(dry)
    res = {}
    for b, spec in BOOKS.items():
        syms = spec["funds"]()
        f = funds.loc[syms]
        by_group = f.groupby("group").size().to_dict()
        for label, spans in (("judged", JUDGED), ("look", LOOK)):
            s = LK.series(f, ret[syms], rf, etf, spans)
            res[b, label] = dict(book=b, window=label, name=spec["name"], funds=len(syms), by_group=by_group,
                                 **score(s[spec["key"]], s["held"]))
    pd.set_option("display.width", 250)
    df = pd.DataFrame([{k: v for k, v in r.items() if k not in ("by_year_pct", "alpha_over_holding", "by_group")} |
                       dict(alpha_yr=r["alpha_over_holding"]["alpha_yr_pct"], alpha_t=r["alpha_over_holding"]["alpha_t_nw"]) for r in res.values()])
    print(("DRY RUN ON RANDOM RETURNS (nothing written)\n" if dry else "") +
          df[["book", "window", "funds", "days", "sharpe_monthly", "t_nw20", "ann_ret_pct", "held_pct_a_year", "alpha_yr", "alpha_t",
              "usd_year_honest", "dd_honest", "capital_for_1k_honest"]].to_string())
    for r in res.values():
        print(r["book"], r["window"], r["by_group"], r["by_year_pct"])
    if dry:
        return
    (OUT / "mf1_broker_fit.json").write_text(json.dumps([r for r in res.values()], indent=1, default=str))
    if "MF0025" not in REG.read_text():
        with REG.open("a", newline="") as fh:
            w = csv.writer(fh)
            for rid, (b, label) in (("MF0025", ("SCHWAB", "judged")), ("MF0026", ("VANGUARD", "judged")),
                                    ("ML0007", ("SCHWAB", "look")), ("ML0008", ("VANGUARD", "look"))):
                r = res[b, label]
                w.writerow([rid, "2026-12-04", "MF1 broker fit (after the fact)",
                            f"{r['name']} ({r['funds']} funds) [survivors only; AFTER THE FACT, not a test; monthly Sharpe {r['sharpe_monthly']}]",
                            "2010-13 + 2019-22" if label == "judged" else "2014-18 (already spent)", r["days"], r["sharpe"], r["t"], r["t_nw20"],
                            "", "", "", r["usd_year"], r["usd_total"], r["dd"], "no", "reported" if label == "judged" else "look, reported"])


if __name__ == "__main__":
    main()
