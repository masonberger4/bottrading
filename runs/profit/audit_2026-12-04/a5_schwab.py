"""Audit part 5 (after Mase, 2026-12-04 01:07 UTC: "e-mini should be $4.5 round trip. we're on charles schwab"):
S1 at Schwab's costs, commission and spread shown apart, and what size of account can hold E-minis. Description only.

Schwab: $2.25 a contract a side, E-mini and micro alike, plus exchange and regulatory fees (Schwab's futures pages,
read 2026-12-04). Exchange + NFA fees used here: $1.40 a side E-mini, $0.37 micro (from memory; CME's schedule could
not be fetched today). Half the usual spread: ES $6.25 (one tick), NQ and YM $2.50; micros a tenth of that.
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import a1_futures as A
from a1_futures import FH, S1, PF

mats = {s: S1.day_matrix(A.bars(s)) for s in FH.SYMS}
HALF = {"ES": 6.25, "NQ": 2.50, "YM": 2.50}
SC = {"backtest: $5 a side": {s: 5.0 for s in FH.SYMS},
      "Schwab commission only ($4.50 round trip), no fees, no spread": {s: 2.25 for s in FH.SYMS},
      "Schwab commission + exchange fees ($7.30 round trip), no spread": {s: 3.65 for s in FH.SYMS},
      "Schwab E-mini all in: commission + fees + half the spread": {s: 3.65 + HALF[s] for s in FH.SYMS},
      "Schwab micros, commission + fees, no spread (in E-mini terms)": {s: 26.20 for s in FH.SYMS},
      "Schwab micros all in (in E-mini terms)": {s: 26.20 + HALF[s] for s in FH.SYMS}}
PER = {"2010-13": ("2010-09-23", "2014-01-01"), "2014-18": ("2014-01-01", "2019-01-01"), "2019-22": ("2019-01-24", "2023-01-01")}
out = {"S1 Sharpe": {}}
for name, side in SC.items():
    x = pd.concat({s: A.sim(mats[s], s, side[s])["net"] for s in FH.SYMS}, axis=1).mean(axis=1)
    row = {}
    for p, (a, z) in PER.items():
        row[p] = PF.stats(x[(x.index >= a) & (x.index < z)])["sharpe"]
    al = pd.concat([x[(x.index >= a) & (x.index < z)] for a, z in PER.values()]).dropna()
    st = PF.stats(al)
    row["all 12 years"], row["t"], row["$ a year at $1k daily risk"] = st["sharpe"], st["t"], st["usd_year"]
    row["round trip $ ES / NQ / YM"] = [round(2 * side[s], 2) for s in FH.SYMS]
    out["S1 Sharpe"][name] = row
# size: what S1 holds at $1k of daily risk, 2019-22 (prices of those years; the index is higher now)
b = {s: S1.simulate(mats[s], FH.cost_bp(s, mats[s]["open"][:, 0])) for s in FH.SYMS}
x = pd.concat({s: b[s]["net"] for s in FH.SYMS}, axis=1).mean(axis=1)
late = x[x.index >= "2019-01-24"].dropna()
equity = 1000.0 / late.std()                                   # account whose S1 daily standard deviation is $1,000
size = {"account for $1k daily risk in S1 alone (2019-22)": round(float(equity))}
for s in FH.SYMS:
    lev = b[s]["lev"][b[s].index >= "2019-01-24"]
    px = pd.Series(mats[s]["open"][:, 0], index=pd.DatetimeIndex(mats[s]["days"])).reindex(lev.index)
    notional = FH.PT_USD[s] * px
    want = equity / 3.0 * lev / notional                        # E-mini contracts the rule asks for in this market
    size[s] = {"mean leverage": round(float(lev.mean()), 2), "E-mini notional, 2022 median $": round(float(notional[notional.index.year == 2022].median())),
               "E-minis wanted: median / 10th / 90th percentile": [round(float(want.quantile(q)), 2) for q in (0.5, 0.1, 0.9)],
               "account at which the median size is one E-mini $": round(float(equity / want.median()))}
out["size"] = size
(HERE / "a5_result.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
