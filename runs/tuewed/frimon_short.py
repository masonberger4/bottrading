"""Mase, 2026-12-23: "What about shorting Friday close to Monday close?" Short one contract from Friday 15:59 to Monday
15:59 New York, no stop, same prices, years and Schwab costs as PREREG.md. Asked after row TW0007 (long, before costs) was
seen, so this is that row turned over and charged costs, not a fresh test.

    python3 runs/tuewed/frimon_short.py
"""
import json

import tuewed as T                                               # puts runs/profit on the path
import daily_data as DD


def main() -> None:
    spy = DD.returns(("SPY",))["SPY"].dropna()
    h, _ = T.es_trades(spy.index[spy.index >= "2010-09-01"])
    h = h[h["hold"] == "Fri-Mon"]
    out = {"bp before costs": T.summary(-h["ret"] * 1e4), "points before costs": T.summary(-h["points"])}
    for c in T.COST:
        usd = -h["points"] * T.POINT[c] - T.COST[c]
        out[c] = {"all": T.summary(usd), **{p: T.summary(T.per(usd, h["exit"], p)) for p in T.PERIODS},
                  "by year": {int(k): round(float(v), 2) for k, v in usd.groupby(h["exit"].dt.year).sum().items()}}
        out[c]["net bp"] = T.summary((-h["ret"] - T.COST[c] / (T.POINT[c] * h["buy"])) * 1e4)
        w = usd.nsmallest(3).index
        out[c]["worst"] = [[f"{e:%Y-%m-%d}", float(usd[i])] for i, e in h.loc[w, "entry"].items()]
        b = usd.nlargest(3).index
        out[c]["best"] = [[f"{e:%Y-%m-%d}", float(usd[i])] for i, e in h.loc[b, "entry"].items()]
    (T.HERE / "results/frimon_short.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
