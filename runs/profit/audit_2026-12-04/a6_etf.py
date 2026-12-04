"""Audit part 6 (coordinator, 2026-12-04 02:04 UTC; round 3 map, cost fixes A and B): S1 at what SPY / QQQ / DIA cost
at Schwab instead of futures, and S2 without Schwab's margin loan. Description only: no registered row, no rule
change, nothing tuned, nothing counted.

What is read: the futures bars the audit already used (2010-09..2022, every year already seen for S1) and the daily ETF
files cut at 2022-12-31. NO ETF minute file is read and nothing dated 2023 or later. So this is S1's own signal and
fills on ES / NQ / YM, priced as if the same trades had been made in the ETF of the same index. What it cannot show:
whether the rule run on the ETFs' own bars (their own volume-weighted price, the 09:30 auction) trades the same.

ETF costs at Schwab (read 2026-12-04): commission $0. What is left is half the quoted spread and the fees on sales.
  * Spread: SPY and QQQ quote one cent wide almost all day; DIA one to two cents. Half of it is paid a side. In bp it
    depends on the share price, taken here as the futures' traded price / 10 (SPY), / 41 (QQQ), / 100 (DIA).
  * Sales: the SEC's fee, $20.60 per million dollars sold since 2026-04-04 (sec.gov fee rate advisory 2026-2); it was
    $5.10 to $23.10 over 2010-22 (from memory), booked here as a flat $22 per million, once a round trip. FINRA's
    trading activity fee (under $0.0002 a share) is under 0.01 bp and is left out.
  * No borrowing cost: every position is closed by 16:00 and margin interest is charged on the overnight debit only.
Leverage: the rule sizes each market at min(4, 2% / 14-day volatility). Since 2026-06-04 (FINRA Regulatory Notice
26-10) there is no $25,000 day-trading minimum; a margin account with $2,000 or more gets intraday buying power
from the maintenance requirement (25% at the exchange minimum = 4 times; a 30% house requirement = 3.33 times;
Schwab's own figure per ETF was not read). Rows at caps 4, 3.33, 2 and 1 show how much the cap matters.

    python3 runs/profit/audit_2026-12-04/a6_etf.py
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "paper_p1"))
import a1_futures as A  # noqa: E402
from a1_futures import FH, LK, PF, S1  # noqa: E402
import daily_data as DD  # noqa: E402
import s2_tsmom as S2  # noqa: E402
import paper_p1 as PP  # noqa: E402

warnings.simplefilter("ignore")
END = pd.Timestamp("2023-01-01")
PER = {"2010-13": ("2010-09-23", "2014-01-01"), "2014-18": ("2014-01-01", "2019-01-01"), "2019-22": ("2019-01-24", "2023-01-01")}
SHARES = PP.ETF_SHARES                                     # futures price / this = the ETF's share price
SEC_BP = PP.ETF_SALE_FEE_BP                                # a round trip (one sale), bp
SCHWAB_LOAN_SPREAD = 0.11825 - 0.0421                      # Schwab under $25,000 is 11.825% with bills at 4.21% (2026-12-03)


def win(x, a, z):
    return x[(x.index >= a) & (x.index < z)].dropna()


def three(x):
    return pd.concat([win(x, *PER[p]) for p in PER])


def line(x) -> dict:
    row = {p: PF.stats(win(x, *PER[p]))["sharpe"] for p in PER}
    st = PF.stats(three(x))
    row.update({"all 12 years": st["sharpe"], "t": st["t"], "$ a year at $1k daily risk": st["usd_year"],
                "% a year on the account": st["ann_ret_pct"], "volatility % a year": st["ann_vol_pct"]})
    return row


def main() -> None:
    mats = {s: S1.day_matrix(A.bars(s)) for s in FH.SYMS}
    px = {s: mats[s]["open"][:, 0] for s in FH.SYMS}
    flat = lambda bp_side: {s: np.full(len(px[s]), 2.0 * bp_side) for s in FH.SYMS}          # noqa: E731
    cents = lambda c, fee: {s: PP.etf_round_trip_bp(s, px[s], c[s], fee) for s in FH.SYMS}   # noqa: E731
    one = {"ES": 1.0, "NQ": 1.0, "YM": 1.0}
    SC = {"backtest: futures at $5 a side": {s: FH.cost_bp(s, px[s]) for s in FH.SYMS},
          "Schwab E-mini all in": {s: FH.cost_bp(s, px[s]) * PP.schwab_side(s, False) / FH.SIDE_USD for s in FH.SYMS},
          "Schwab micros all in": {s: FH.cost_bp(s, px[s]) * PP.schwab_side(s, True) / FH.SIDE_USD for s in FH.SYMS},
          "ETF, 0.1 bp a side (the map's low figure)": flat(0.1),
          "ETF, 0.3 bp a side (the map's high figure)": flat(0.3),
          "ETF, one cent wide, no fee": cents(one, 0.0),
          "ETF ALL IN: one cent wide on SPY and QQQ, two on DIA, plus the SEC fee on sales": cents(PP.ETF_SPREAD_CENTS, SEC_BP),
          "ETF all in, twice the cost": {s: 2 * v for s, v in cents(PP.ETF_SPREAD_CENTS, SEC_BP).items()}}
    out = {"S1 Sharpe": {}, "round trip bp, median by period (ES / NQ / YM)": {}}
    runs = {}
    for name, cb in SC.items():
        per = {s: S1.simulate(mats[s], cb[s]) for s in FH.SYMS}
        runs[name] = per
        out["S1 Sharpe"][name] = line(pd.concat({s: per[s]["net"] for s in FH.SYMS}, axis=1).mean(axis=1))
        d = {}
        for p, (a, z) in PER.items():
            d[p] = [round(float(np.nanmedian(cb[s][(pd.DatetimeIndex(mats[s]["days"]) >= a) & (pd.DatetimeIndex(mats[s]["days"]) < z)])), 2)
                    for s in FH.SYMS]
        out["round trip bp, median by period (ES / NQ / YM)"][name] = d

    # the leverage cap a margin account allows intraday (the rule's own cap is 4 a market)
    key = "ETF ALL IN: one cent wide on SPY and QQQ, two on DIA, plus the SEC fee on sales"
    caps = {}
    for cap in (4.0, 3.33, 2.0, 1.0):
        x = pd.concat({s: runs[key][s]["net"] * np.minimum(runs[key][s]["lev"], cap) / runs[key][s]["lev"] for s in FH.SYMS}, axis=1).mean(axis=1)
        caps[f"cap {cap:g}"] = line(x)
        lev = pd.concat({s: np.minimum(runs[key][s]["lev"], cap) for s in FH.SYMS}, axis=1)
        caps[f"cap {cap:g}"]["mean leverage a market"] = round(float(three(lev.mean(axis=1)).mean()), 2)
        inw = pd.concat([lev[(lev.index >= a) & (lev.index < z)] for a, z in PER.values()])
        caps[f"cap {cap:g}"]["share of market-days at the cap"] = round(float((inw.stack() >= cap - 1e-9).mean()), 3)
    out["S1 in ETFs all in, by leverage cap"] = caps
    # the paper's column: all in, each market capped at PP.ETF_MAX_LEV
    s1_etf = pd.concat({s: runs[key][s]["net"] * np.minimum(runs[key][s]["lev"], PP.ETF_MAX_LEV) / runs[key][s]["lev"]
                        for s in FH.SYMS}, axis=1).mean(axis=1)
    eq = 1000.0 / win(s1_etf, *PER["2019-22"]).std()
    out["account whose S1 daily swing is $1,000 (ETF form, 2019-22)"] = round(float(eq))

    # S2 without Schwab's loan
    cash = S2._cash_all()
    cl = DD.closes(DD.UNIVERSE)
    cl = cl[cl.index < END]
    base = S2.tsmom(cl, cash, DD.SIDE_BP, DD.BORROW_YR)
    w, e = PP.s2_weights(cl, cash)
    f2 = PP.s2_real(w, e, cash, 2.0, 0.0)
    forms = {"registered: about 4 times gross, financed at the bill rate": base["net"],
             "2 times gross, financed at the bill rate (what futures cost to carry; needs whole contracts)": f2["net"] + f2["fin"],
             "2 times gross, bills + 1.5% on the loan (the paper's present real-cost book)": PP.s2_real(w, e, cash)["net"],
             "2 times gross, Schwab's loan under $25,000 (bills + 7.6%, 11.825% today)": PP.s2_real(w, e, cash, 2.0, SCHWAB_LOAN_SPREAD)["net"],
             "UNLEVERED: at most 1 times gross, nothing borrowed": PP.s2_real(w, e, cash, PP.S2_UNLEV_CAP, 0.0)["net"]}
    out["S2 Sharpe"] = {k: line(v) for k, v in forms.items()}
    un = PP.s2_real(w, e, cash, PP.S2_UNLEV_CAP, 0.0)
    out["S2 unlevered"] = {"mean gross": round(float(three(un["lev"]).mean()), 2), "mean scale-down k": round(float(three(un["k"]).mean()), 3),
                           "registered mean gross": round(float(three(base["lev"]).mean()), 2)}

    # P = half each at equal risk, on the registered window and on 2014-18 (as a4_hand_and_p.py does)
    s1s = {n: pd.concat({s: runs[k][s]["net"] for s in FH.SYMS}, axis=1).mean(axis=1) for n, k in
           (("S1 $5 a side", "backtest: futures at $5 a side"), ("S1 Schwab E-minis", "Schwab E-mini all in"),
            ("S1 Schwab micros", "Schwab micros all in"))}
    s1s["S1 in ETFs all in, cap 3.33"] = s1_etf
    s2s = {"S2 registered": forms["registered: about 4 times gross, financed at the bill rate"],
           "S2 2x, bills + 1.5%": forms["2 times gross, bills + 1.5% on the loan (the paper's present real-cost book)"],
           "S2 unlevered": forms["UNLEVERED: at most 1 times gross, nothing borrowed"]}
    res = {}
    for n1, a in s1s.items():
        reg = a[(a.index >= "2010-09-23") & ((a.index < "2014-01-01") | (a.index >= "2019-01-24"))]
        for n2, b in s2s.items():
            if (n1 == "S1 $5 a side") != (n2 == "S2 registered"):
                continue
            ch = PF.combine([reg, b.reindex(reg.index).dropna()])
            lo = pd.concat([LK.scaled_one_stretch(a[(a.index >= "2010-09-23") & (a.index < "2019-01-01")]),
                            LK.scaled_one_stretch(b[(b.index >= "2010-09-01") & (b.index < "2019-01-01")].reindex(a.index).dropna())],
                           axis=1).dropna().mean(axis=1)
            lk = lo[lo.index >= "2014-01-01"]
            st, sl = PF.stats(ch), PF.stats(lk)
            res[f"{n1} + {n2}"] = {"choosing years Sharpe": st["sharpe"], "t": st["t"], "$ a year": st["usd_year"],
                                   "2014-18 Sharpe": sl["sharpe"], "t ": sl["t"], "$ a year ": sl["usd_year"]}
    out["P by assumption"] = res

    # one account, nothing borrowed overnight: S2 unlevered as it is, S1 in ETFs scaled down to S2's risk (the ratio
    # of the two previous-126-day standard deviations, as P does), in % of the account
    b = s2s["S2 unlevered"]
    both = pd.concat([s1_etf, b], axis=1, keys=["s1", "s2"]).dropna()
    acct = {}
    for p, (a, z) in PER.items():
        seg = both[(both.index >= a) & (both.index < z)]
        sd = seg.shift(1).rolling(PF.WIN, min_periods=PF.WIN_MIN).std()
        r = (seg["s2"] + seg["s1"] * sd["s2"] / sd["s1"]).dropna()
        st = PF.stats(r)
        acct[p] = {"Sharpe": st["sharpe"], "% a year over bills": st["ann_ret_pct"], "volatility % a year": st["ann_vol_pct"],
                   "S1 scale (share of its full size), mean": round(float((sd["s2"] / sd["s1"]).mean()), 2),
                   "account whose daily swing is $1,000": round(float(1000.0 / r.std()))}
    out["one account, nothing borrowed: S2 unlevered + S1 in ETFs at the same risk"] = acct
    (HERE / "a6_result.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
