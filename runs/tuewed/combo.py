"""Mase, 2026-12-23: "What about shorting Friday to Monday close, and going long Tuesday to Wednesday close and Thursday to
Friday close?" One contract a hold, 15:59 to 15:59 New York, no stop, same years and Schwab costs as PREREG.md. The three
legs were picked after their own results had been seen, so on 2010-13 and 2019-22 this is a description, not a test. SPY
1993-02..2010-08 is the only stretch here that did not suggest the mix.

Contract rolls (Thursday 18:00) fall inside 30 Thursday-Friday holds. They are kept here: the change in the back-adjusted
price is the held contract's own change to within the overnight move of the spread.

    python3 runs/tuewed/combo.py
"""
import json

import numpy as np
import pandas as pd
import tuewed as T                                               # puts runs/loop and runs/profit on the path
import daily_data as DD
import fut_hist as FH

LEGS = {"Fri-Mon": -1, "Tue-Wed": 1, "Thu-Fri": 1}


def main() -> None:
    spy = DD.returns(("SPY",))["SPY"].dropna()
    sessions = spy.index[spy.index >= "2010-09-01"]
    full = FH.load_full("ES")
    adj, raw = T.marks(full, sessions)["open"], T.marks(FH.traded(full).join(full["instrument_id"]), sessions)["open"]
    h = T.holds(sessions)
    every = (h["exit"].map(adj) - h["entry"].map(adj)).groupby(h["exit"].dt.year).sum()
    h = h[h["hold"].isin(LEGS)].reset_index(drop=True)
    h["side"] = h["hold"].map(LEGS)
    h["points"] = h["side"] * (h["exit"].map(adj) - h["entry"].map(adj))
    assert h["points"].notna().all()
    out = {"bp before costs": T.summary(h["points"] / h["entry"].map(raw) * 1e4), "legs": h["hold"].value_counts().to_dict()}
    for c in T.COST:
        usd = h["points"] * T.POINT[c] - T.COST[c]
        h[f"usd_{c}"] = usd
        out[c] = {"all": T.summary(usd), **{p: T.summary(T.per(usd, h["exit"], p)) for p in T.PERIODS},
                  "by leg": {n: T.summary(g) for n, g in usd.groupby(h["hold"])},
                  "by leg and period": {f"{n} {p}": T.summary(T.per(g, h.loc[g.index, "exit"], p)) for n, g in usd.groupby(h["hold"]) for p in T.PERIODS},
                  "by year": usd.groupby(h["exit"].dt.year).sum().round(2).to_dict(),
                  "best": [[str(h.entry[i].date()), h.hold[i], usd[i]] for i in usd.nlargest(3).index],
                  "net bp": T.summary((h["points"] - T.COST[c] / T.POINT[c]) / h["entry"].map(raw) * 1e4)}
    out["long one ES over every one-session hold, points by year"] = every.round(2).to_dict()

    ex = (spy - DD.cash_daily().reindex(spy.index))[lambda s: s.index < "2010-09-01"].dropna()
    k = T.holds(ex.index)
    k = k[k["hold"].isin(LEGS)]
    r = k["exit"].map(ex) * k["hold"].map(LEGS) * 1e4
    out["SPY 1993-2010 bp before costs"] = T.summary(r)
    out["SPY 1993-2010 by leg"] = {n: T.summary(g) for n, g in r.groupby(k["hold"])}
    (T.HERE / "results/combo.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    h.to_csv(T.HERE / "results/combo_trades.csv", index=False, float_format="%.6g")

    def show(k, v):
        print(f"{k:28s} n {v['n']:4d} mean {v['mean']:8.2f} t {v['t']:5.2f} win {v['win']:.3f} total {v['total']:10.0f} worst {v['worst']:8.0f} dd {v['drawdown']:9.0f}")
    show("bp gross", out["bp before costs"])
    for c in T.COST:
        for key in ("all", *T.PERIODS, "net bp"):
            show(f"{c} {key}", out[c][key])
        for g in ("by leg", "by leg and period"):
            for n, v in out[c][g].items():
                show(f"{c} {n}", v)
        print(c, out[c]["by year"], out[c]["best"])
    show("SPY 93-10", out["SPY 1993-2010 bp before costs"])
    for n, v in out["SPY 1993-2010 by leg"].items():
        show("SPY " + n, v)
    print("always long, points", out["long one ES over every one-session hold, points by year"], np.round(every.sum(), 2))


if __name__ == "__main__":
    main()
