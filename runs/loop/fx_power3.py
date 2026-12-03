"""FX lane, cycle F3: POWER SCREEN for four candidate rules on the 11 HistData markets, before any builder.

    python3 runs/loop/fx_power3.py            # prints the screen; writes lane_fx/results/f03_power.csv
    python3 runs/loop/fx_power3.py --long     # D83: 2005-15 plus 2019-22 (sealed years refused on load), period costs;
                                              # writes lane_fx/results/f03_power_long.csv

NO mean and NO sign of any rule is computed here. Each line uses only: the number of trades the rule would take in
2019-22, the root-mean-square size of the window's return (a spread, the same whichever side is taken), our round-trip
cost, and sides drawn by coin flip (seeded) to cluster by date. No signal of any candidate is built.

Standard error of a pooled mean, date clusters: sqrt(sum over dates of (sum of that date's coin-flip-signed returns)^2) / N.
Two sign schemes bound the cross-market correlation a real rule would have:
  indep  : one flip per market-day (markets independent)
  common : one flip per date, applied as "long or short the dollar" to every market (metals and oil as non-dollar
           assets), the most correlated a rule could be.
Power to reach t 2 at a net effect m: P(Z > 2 - m / se). 50% power needs m = 2 se; 80% needs m = 2.84 se.
"""
from __future__ import annotations

import sys
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import xmkt as X  # noqa: E402
import xmkt_data as XD  # noqa: E402
import fx_data_long as FL  # noqa: E402

SYMS = XD.GROUPS["fx"] + XD.GROUPS["metal"] + XD.GROUPS["energy"]
FIRST, LAST = np.datetime64("2019-01-01"), np.datetime64("2022-12-31")
OUT = Path(__file__).resolve().parent / "lane_fx" / "results" / "f03_power.csv"
LONG = False                                   # --long: D83 choosing period 2005-15 plus 2019-22, period costs


def keep(index) -> np.ndarray:
    d = pd.DatetimeIndex(index)
    return np.asarray(FL.in_choose(d)) if LONG else np.asarray((d >= FIRST) & (d <= LAST))


def mean_cost(sym: str, dates) -> float:
    return float(np.mean(FL.cost_bp(sym, dates))) if LONG else X.COST_PCT[sym] * 100


def usd(sym: str) -> int:
    return 1 if sym.startswith("USD") else -1


def power(m: float, se: float) -> float:
    return 0.5 * (1 - erf((2 - m / se) / sqrt(2)))


def window_ret(df: pd.DataFrame, a: str, b: str) -> pd.Series:
    """Per calendar date: open of the first bar at or after a to the close of the last bar before b, in bp."""
    w = df.between_time(a, b, inclusive="left")
    g = w.groupby(w.index.tz_localize(None).normalize())
    r = (g["close"].last() / g["open"].first() - 1) * 1e4
    r = r[(g.size() >= 15)]
    return r[keep(r.index) & (r.index.dayofweek < 5)]


def clustered(rets: dict[str, pd.Series], seed: int = 303) -> tuple[int, float, float, float]:
    """(N, rms bp, se indep, se common) for a set of per-market date-indexed returns, coin-flip sides."""
    rng = np.random.default_rng(seed)
    m = pd.DataFrame(rets)
    n = int(m.notna().sum().sum())
    rms = float(np.sqrt(np.nanmean(m.values ** 2)))
    fi = rng.choice([-1.0, 1.0], size=m.shape)
    fc = rng.choice([-1.0, 1.0], size=(len(m), 1)) * np.array([usd(s) for s in m.columns])[None, :]
    se = [float(np.sqrt((np.nansum(m.values * f, axis=1) ** 2).sum()) / n) for f in (fi, fc)]
    return n, rms, se[0], se[1]


def daily(df: pd.DataFrame) -> pd.DataFrame:
    td = X.sessions(df.index, 17)
    g = df.groupby(td)
    d = pd.DataFrame({"o": g["open"].first(), "h": g["high"].max(), "l": g["low"].min(), "c": g["close"].last(), "n": g.size()})
    d = d[(d.n >= 600) & (pd.DatetimeIndex(d.index).dayofweek < 5)]
    d["ret"] = (d.c / d.c.shift(1) - 1) * 1e4
    d["rng20"] = ((d.h - d.l) / d.c * 1e4).rolling(20).mean().shift(1)
    d["next"] = (d.c.shift(-1) / d.o.shift(-1) - 1) * 1e4          # next session, open to close
    gap = pd.Series(pd.DatetimeIndex(d.index), index=d.index).diff().dt.days
    d.loc[gap > 5, ["ret", "rng20"]] = np.nan                       # no return across the sealed 2016-18 gap
    d.loc[gap.shift(-1) > 5, "next"] = np.nan
    return d


def main() -> None:
    global LONG, OUT
    LONG = "--long" in sys.argv
    if LONG:
        OUT = OUT.with_name("f03_power_long.csv")
    bars = {s: (FL.load_choose(s) if LONG else X.load(s)) for s in SYMS}
    rows = []

    def line(cand, n, rms, se_i, se_c, c, pub_gross, note):
        net = pub_gross - c if pub_gross == pub_gross else float("nan")
        rows.append(dict(candidate=cand, trades=n, rms_bp=round(rms, 2), cost_bp=round(c, 2), se_indep_bp=round(se_i, 3),
                         se_common_bp=round(se_c, 3), need50_net_bp=round(2 * se_c, 2), need80_net_bp=round(2.84 * se_c, 2),
                         published_gross_bp=pub_gross, published_net_bp=round(net, 2) if net == net else "",
                         power_indep=round(power(net, se_i), 3) if net == net else "",
                         power_common=round(power(net, se_c), 3) if net == net else "", note=note))

    # 1. intraday momentum, last half hour 15:30-15:59, one trade a market-day
    lh = {s: window_ret(bars[s], "15:30", "16:00") for s in SYMS}
    for name, group, pub in (("1 intraday momentum, 7 FX", XD.GROUPS["fx"], 0.36),
                             ("1 intraday momentum, gold silver oil", XD.GROUPS["metal"] + XD.GROUPS["energy"], 1.72),
                             ("1 intraday momentum, gold only", ["XAUUSD"], 1.72),
                             ("1 intraday momentum, all 11", SYMS, None)):
        sub = {s: lh[s] for s in group}
        n, rms, si, sc = clustered(sub)
        c = float(np.average([mean_cost(s, sub[s].dropna().index) for s in group], weights=[sub[s].notna().sum() for s in group]))
        if pub is None:                                             # trade-weighted mix of the two published sizes
            w = {s: sub[s].notna().sum() for s in group}
            pub = round(sum(w[s] * (0.36 if s in XD.GROUPS["fx"] else 1.72) for s in group) / sum(w.values()), 2)
        line(name, n, rms, si, sc, c, pub, "Baltussen et al. 2021 table 6: currencies 0.9% a year, commodities 4.3% a year, before costs")

    # 2. large daily move, trade the next session open to close
    dl = {s: daily(bars[s]) for s in SYMS}
    for k in (0.75, 1.0):
        sub = {}
        for s in SYMS:
            d = dl[s]
            ev = d[(d.ret.abs() > k * d.rng20) & d.next.notna()]
            ev = ev[keep(ev.index)]
            sub[s] = ev.next
        n, rms, si, sc = clustered(sub)
        c = float(np.average([mean_cost(s, sub[s].index) for s in SYMS], weights=[len(sub[s]) for s in SYMS]))
        line(f"2 after a daily move over {k} mean daily ranges, next day, all 11", n, rms, si, sc, c, float("nan"),
             "no published net size found for a sign")

    # 3. oil around the weekly inventory release (Wednesdays 10:30 as the count; holiday weeks shift a day)
    for name, a, b in (("3 oil, inventory half hour 10:30-10:59 Wed", "10:30", "11:00"), ("3 oil, inventory day 10:30-14:29 Wed", "10:30", "14:30")):
        sub = {}
        for s in XD.GROUPS["energy"]:
            r = window_ret(bars[s], a, b)
            sub[s] = r[r.index.dayofweek == 2]
        n, rms, si, sc = clustered(sub)
        line(name, n, rms, si, sc, float(np.mean([mean_cost(s, sub[s].index) for s in XD.GROUPS["energy"]])), float("nan"), "no candle-only sign rule with a published size")

    # 5. local trading hours (Breedon and Ranaldo 2013, table 2), only on the longer period. NOT TO BE BUILT: reviewer
    #    part 7 ruled it already read on 2019-22 by cycle F1's windows (see lane_fx/note_fx.md).
    if LONG:
        for a, b, pub in (("02:00", "08:00", {"EURUSD": 8.4, "GBPUSD": 7.1, "USDCHF": 9.5}), ("08:00", "16:00", {"EURUSD": 10.0, "GBPUSD": 9.2, "USDCHF": 8.8})):
            sub = {s: window_ret(bars[s], a, b) for s in pub}
            n, rms, si, sc = clustered(sub)
            c = float(np.mean([mean_cost(s, sub[s].index) for s in pub]))
            line(f"5 local trading hours, EURUSD GBPUSD USDCHF, {a}-{b}", n, rms, si, sc, c, round(float(np.mean(list(pub.values()))) / 250 * 100, 2),
                 "Breedon and Ranaldo 2013 table 2, mid quotes 1997-2007; RULED OUT: already read on 2019-22 by F1 (about 0.6 bp before costs)")

    # 4. gold / silver ratio, one position a day (long one, short the other: two round trips when it turns)
    g, s = dl["XAUUSD"], dl["XAGUSD"]
    j = g.join(s, lsuffix="_g", rsuffix="_s", how="inner")
    r = (j.ret_g - j.ret_s).dropna()
    r = r[keep(r.index)]
    n, rms = len(r), float(np.sqrt((r ** 2).mean()))
    se = rms / sqrt(n)
    rows.append(dict(candidate="4 gold / silver ratio, daily position", trades=n, rms_bp=round(rms, 2), cost_bp=round(mean_cost("XAUUSD", r.index) + mean_cost("XAGUSD", r.index), 2),
                     se_indep_bp=round(se, 3), se_common_bp=round(se, 3), need50_net_bp=round(2 * se, 2), need80_net_bp=round(2.84 * se, 2),
                     published_gross_bp=float("nan"), published_net_bp="", power_indep="", power_common="",
                     note=f"needs a net Sharpe of {2 * se / rms * sqrt(252):.2f} a year for 50% power, {2.84 * se / rms * sqrt(252):.2f} for 80%"))

    t = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT, index=False)
    with pd.option_context("display.width", 250, "display.max_colwidth", 60):
        print(t.drop(columns=["note"]).to_string(index=False))
    print("\nper market, last half hour 15:30-15:59: days, rms bp, cost bp, se bp (alone)")
    for sname in SYMS:
        x = lh[sname]
        print(f"  {sname}: {len(x)}  {np.sqrt((x ** 2).mean()):.2f}  {mean_cost(sname, x.index):.2f}  {np.sqrt((x ** 2).mean() / len(x)):.3f}")


if __name__ == "__main__":
    main()
