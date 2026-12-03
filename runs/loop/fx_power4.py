"""FX lane, cycle F4 (coordinator, 2026-12-03 07:10 UTC): RE-SCREEN of the rules already scored on the HistData FX /
metal / energy markets, on the longer choosing period of D83 (2005-15 plus 2019-22). A screen, NOT a score: no rule is
built on 2005-15 and no mean or sign of any 2005-15 trade is computed.

    python3 runs/loop/fx_power4.py            # writes lane_fx/results/f04_rescreen.csv and prints the table

Question: would any stored rule have an even chance (50% power, the D72 line) of reaching t 2 on the longer period if
its true size is what its stored 2019-22 result says? Reviewer part 7's rule (2026-12-03 07:09 UTC): quote the stored
2019-22 reading beside any power figure; D83 requirement 3: a pooled primary must also be positive in each period alone.

Inputs:
- the stored result files in runs/loop/results (2019-22, already scored and reviewed; c26 covers 2016-22 and stores its
  2019-22 mean beside it);
- from the bars (through fx_data_long.load_choose, which refuses sealed years): usable sessions a market and period
  (a COUNT) and the median 20-session mean daily range a market and period (a SPREAD). Nothing with a sign.

A line of the table:
- se_long = the stored standard error times sqrt(stored market-days / market-days of the longer period) for the row's
  markets ("indep"), and with dates in place of market-days ("common": every market moves together). R units divide
  each trade by the market's own recent daily range, so the spread of R is taken as the same in both periods.
- cost_late = stored gross R minus stored net R. cost_early = COST_MULT_EARLY (2, accepted by the reviewer) times
  cost_late times (median daily range 2019-22 / median daily range 2005-15): the same % cost over that period's stop.
  The 3x line the reviewer asked for is printed beside it.
- size at the stored reading: 2019-22 net as stored; 2005-15 net = the stored GROSS minus cost_early (the kindest
  assumption that uses no new data: the effect before costs did not decay); pooled by market-days.
- need50 / need80 = the pooled net R that gives 50% / 80% power for t 2 (2.0 and 2.84 common-se).
- power = P(t >= 2) at the pooled size, normal approximation, on the common se.
"""
from __future__ import annotations

import csv
import json
import sys
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fx_data_long as FL  # noqa: E402
import xmkt as X  # noqa: E402
import xmkt_data as XD  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "lane_fx" / "results" / "f04_rescreen.csv"
ALL11 = XD.GROUPS["fx"] + XD.GROUPS["metal"] + XD.GROUPS["energy"]
SIX = ["AUDUSD", "EURUSD", "GBPUSD", "USDCAD", "USDJPY", "WTIUSD"]
FX7 = XD.GROUPS["fx"]
# (label, kind, result file, row index, markets, years the stored se covers)
ROWS = [
    ("previous day's range: one side run, trade to the other (c26, H0188 form)", "ICT-concept", "c26_xmkt", 0, ALL11, 7),
    ("New York OTE in ICT's order, 61.8% limit (c36)", "ICT model", "c36_ote_ny_xmkt", 0, SIX, 4),
    ("New York OTE on a displacement leg (c43, the fidelity-gate rule)", "ICT model", "c43_ote_disp_xmkt", 0, SIX, 4),
    ("displacement close through a 240m / daily swing level, with it (c50)", "ICT-concept", "c50_cont_xmkt", 0, ALL11, 4),
    ("the same, daily candles only (c50 secondary)", "ICT-concept", "c50_cont_xmkt", 2, ALL11, 4),
    ("Asian range: fade the first London run (c54)", "ICT-concept", "c54_fxside", 0, ALL11, 4),
    ("Asian range: London ran one side, toward the other from 05:00 (c54)", "ICT-concept", "c54_fxside", 2, ALL11, 4),
    ("Asian range: the same from 08:30 New York (c54)", "ICT-concept", "c54_fxside", 3, ALL11, 4),
    ("weekly draw: one side run by Tuesday's close, toward the other (c55)", "ICT-concept", "c55_wkdraw", 0, ALL11, 4),
    ("weekly draw read at Monday's close (c55 secondary)", "ICT-concept", "c55_wkdraw", 2, ALL11, 4),
    ("12-month trend sign as the weekly side (c57)", "ICT-concept", "c57_trend", 0, ALL11, 4),
    ("dollar reversal around the fixes, four windows (F1)", "ICT-concept", "f01_fixrev", 0, FX7, 4),
    ("the same, Tokyo fix windows only (F1 secondary)", "ICT-concept", "f01_fixrev", 2, FX7, 4),
]


def phi(z: float) -> float:
    return 0.5 * (1 + erf(z / sqrt(2)))


def line(net_late: float, gross: float, se: float, md_stored: float, md_early: float, md_late: float,
         d_stored: float, d_long: float, vol_ratio: float, mult: float = FL.COST_MULT_EARLY) -> dict:
    """The power line of one stored row. md_* = market-days, d_* = dates, vol_ratio = daily range late / early."""
    cost_late = gross - net_late
    cost_early = mult * cost_late * vol_ratio
    net_early = gross - cost_early
    w = md_early / (md_early + md_late)
    pooled = w * net_early + (1 - w) * net_late
    se_i = se * sqrt(md_stored / (md_early + md_late))
    se_c = se * sqrt(d_stored / d_long)
    return dict(cost_late=cost_late, cost_early=cost_early, net_early_if_gross_holds=net_early, pooled=pooled, se_indep=se_i,
                se_common=se_c, need50=2.0 * se_c, need80=2.84 * se_c, power=phi(pooled / se_c - 2.0))


def counts() -> pd.DataFrame:
    """Per market and period: usable sessions (count) and the median 20-session mean daily range in % (spread)."""
    out = []
    for sym in ALL11:
        df = FL.load_choose(sym)
        td = X.sessions(df.index, 17)
        g = df.groupby(td)
        hi, lo, cl, n = g["high"].max(), g["low"].min(), g["close"].last(), g.size()
        ok = (n >= 0.5 * n.median()) & (pd.DatetimeIndex(n.index).dayofweek < 5)
        vol = ((hi - lo) / cl * 100).where(ok).rolling(20, min_periods=10).mean().shift(1)
        yr = pd.DatetimeIndex(n.index).year
        for name, m in (("early", yr <= 2015), ("late", yr >= 2019)):
            out.append(dict(sym=sym, period=name, sessions=int((ok & m).sum()), dates=set(n.index[ok & m]), vol=float(vol[m].median())))
        print(f"{sym}: sessions 2005-15 {out[-2]['sessions']}, 2019-22 {out[-1]['sessions']}; median daily range % {out[-2]['vol']:.3f} / {out[-1]['vol']:.3f}", flush=True)
    return pd.DataFrame(out)


def main() -> None:
    ct = counts()
    table = []
    for label, kind, f, i, mk, years in ROWS:
        r = json.loads((HERE / "results" / f"{f}_result.json").read_text())["rows"][i]
        c = ct[ct["sym"].isin(mk)]
        e, la = c[c["period"] == "early"], c[c["period"] == "late"]
        md_e, md_l = e["sessions"].sum(), la["sessions"].sum()
        d_e, d_l = len(set().union(*e["dates"])), len(set().union(*la["dates"]))
        # c26 alone was scored on 2016-22 (split after 2018), so its stored "r_2019_22" is the 2019-22 mean; its gross and
        # se are its 2016-22 figures. c36 / c43 were scored on 2019-22 with split_year 2020: their "r_2019_22" key is
        # the mean of 2021-22 only, so r_net is the 2019-22 figure there (reviewer part 8, 2026-12-03).
        net_late = r["r_2019_22"] if years == 7 else r["r_net"]
        k = years / 4                                          # c26's se covers 2016-22: seven years of the same markets
        ln = line(net_late, r["r_gross"], r["se"], k * md_l, md_e, md_l, k * d_l, d_e + d_l, float(la["vol"].median() / e["vol"].median()))
        l3 = line(net_late, r["r_gross"], r["se"], k * md_l, md_e, md_l, k * d_l, d_e + d_l, float(la["vol"].median() / e["vol"].median()), mult=3.0)
        table.append(dict(rule=label, kind=kind, markets=len(mk), trades_2019_22=round(r["trades"] / k), trades_long_est=round(r["trades"] / k * (md_e + md_l) / md_l),
                          stored_net_2019_22=round(net_late, 4), stored_t=r["t"], stored_gross=round(r["r_gross"], 4),
                          cost_late=round(ln["cost_late"], 4), cost_early_2x=round(ln["cost_early"], 4), net_2005_15_if_gross_holds=round(ln["net_early_if_gross_holds"], 4),
                          net_2005_15_at_3x=round(l3["net_early_if_gross_holds"], 4), pooled_size=round(ln["pooled"], 4),
                          se_long_indep=round(ln["se_indep"], 4), se_long_common=round(ln["se_common"], 4), need50=round(ln["need50"], 4), need80=round(ln["need80"], 4),
                          power=round(ln["power"], 3), positive_2019_22_alone="yes" if net_late > 0 else "NO", beats_its_control_2019_22=_ctl(r)))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)
    for t in table:
        print(f"{t['rule'][:66]:66s} net {t['stored_net_2019_22']:+.3f} (t {t['stored_t']:+.2f}) gross {t['stored_gross']:+.3f} | 2005-15 if gross holds {t['net_2005_15_if_gross_holds']:+.3f} "
              f"| pooled {t['pooled_size']:+.3f} se {t['se_long_common']:.4f} need50 {t['need50']:.3f} | power {t['power']:.1%} | 2019-22 alone {t['positive_2019_22_alone']}")
    print("wrote", OUT)


def _ctl(r: dict) -> str:
    for k in ("t_vs_ctl", "t_vs_mirror"):
        if r.get(k) is not None:
            return f"t {r[k]:+.2f}"
    return ""


if __name__ == "__main__":
    main()
