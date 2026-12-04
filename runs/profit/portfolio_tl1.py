"""Profit lane TL1, the tax-loss rebound in municipal closed-end funds: score the twelve pre-registered rows of
PREREG_TL1.md ONCE.

    python3 runs/profit/portfolio_tl1.py --dry     # plumbing check on random prices; prints, writes nothing
    python3 runs/profit/portfolio_tl1.py           # THE RUN: prints the table, writes results/tl1_* and the registry

Do not run again to choose. Every result is an exploratory screen on SURVIVORS (funds listed today). Only CHOOSE
events (January 1995-2013 and 2020-22) are built; the sealed events (2014-19, 2023-26) raise.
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
import cef_data as CD  # noqa: E402
import daily_data as DD  # noqa: E402
import portfolio as PF  # noqa: E402
import tl_rules as TL  # noqa: E402

OUT = HERE / "results"
PREREG = "TL1 (cf1c605)"
LABEL = "EXPLORATORY SCREEN ON SURVIVORS (funds listed today)"
NAMES = ["M ALL, before costs, over bills (replication)",
         "M ALL, after costs, over bills",
         "M LOSERS, after costs, over bills (JUDGED)",
         "M LOSERS, discount capture (price minus own NAV), after costs",
         "M LOSERS minus M WINNERS, before costs",
         "M LOSERS hedged with MUB, after costs",
         "Early entry (ten trading days earlier): M LOSERS, after costs, over bills",
         "Early exit (10th trading day of January): M LOSERS, after costs, over bills",
         "X LOSERS (taxable and stock funds), discount capture, after costs",
         "X LOSERS minus X WINNERS, before costs",
         "Control, the other eleven months: M 12-month losers, discount capture, after costs (unit: month)",
         "Down years only (median M fund fell): M LOSERS, after costs, over bills"]


def load(dry: bool) -> dict:
    p = CD.panel()
    inp = CD.inputs(p)
    cal = inp["close"].index
    bad = CD.bad_print(p["px"] * CD.future_split_factor(p["split"]))
    adj = p["px_adj"].mask(bad).ffill()
    navl = (1 + inp["nav_tr"].fillna(0.0)).cumprod().where(inp["nav"].ffill().notna())
    rf = (DD.closes((DD.CASH,))[DD.CASH] / 100.0 / 252.0).shift(1).reindex(cal).ffill()
    mub = DD.closes(("MUB",))["MUB"].reindex(cal)
    if dry:                                                                # random prices: nothing real can show
        rng = np.random.default_rng(11)
        shape = adj.shape

        def walk(mask):
            w = pd.DataFrame(10.0 * np.exp(np.cumsum(rng.normal(0.0, 0.01, shape), axis=0)), index=cal, columns=adj.columns)
            return w.where(mask)
        fake = walk(adj.notna())
        adj, navl = fake, walk(navl.notna())
        inp = dict(inp, close=fake.where(inp["close"].notna()), px=fake.where(inp["px"].notna()),
                   nav_tr=pd.DataFrame(rng.normal(0.0, 0.003, shape), index=cal, columns=adj.columns).where(inp["nav_tr"].notna()),
                   d=pd.DataFrame(rng.normal(-0.05, 0.03, shape), index=cal, columns=adj.columns).where(inp["d"].notna()))
        mub = pd.Series(100.0 * np.exp(np.cumsum(rng.normal(0.0, 0.003, len(cal)))), index=cal).where(mub.notna())
    ok = DD.in_choose(cal)                                                 # levels of CHOOSE dates only from here on
    mub_r = mub.pct_change(fill_method=None)
    names = pd.read_csv(CD.FUNDS).set_index("ticker")["px_name"]
    M = sorted(t for t in adj.columns if TL.is_muni(names[t]))
    X = sorted(t for t in adj.columns if t not in M)
    return dict(inp=inp, cal=cal, adj=adj[ok], navl=navl[ok], rf=rf, mub_r=mub_r, mub_x=mub_r - rf, M=M, X=X)


def cut(inp: dict, cols: list) -> dict:
    return {k: (v[cols] if isinstance(v, pd.DataFrame) else v) for k, v in inp.items()}


def daily_net(g: pd.Series, side: float) -> pd.Series:
    """A hold's daily series with one side of costs on its first day and one on its last."""
    x = g.copy()
    if len(x):
        x.iloc[0] -= side
        x.iloc[-1] -= side
    return x


def build(d: dict) -> dict:
    cal, adj, navl, rf = d["cal"], d["adj"], d["navl"], d["rf"]
    inpM, inpX = cut(d["inp"], d["M"]), cut(d["inp"], d["X"])
    ev = {k: {} for k in range(1, 13)}                                     # row -> {Y: net event return}
    ev2 = {}                                                               # row 3 at twice the costs
    dly = {k: [] for k in range(1, 13)}
    desc, skipped = [], []
    for y in TL.guard_events(TL.CHOOSE_Y):
        e = TL.event_days(cal, y)
        if e is None:
            skipped.append((y, "calendar"))
            continue
        t = TL.signal_table(inpM, e["s"], e["Y0"])
        if len(t) < TL.MIN_FUNDS:
            skipped.append((y, f"{len(t)} eligible"))
            continue
        A, (L, W) = list(t.index), TL.thirds(t)
        T, E = e["T"], e["E"]
        rfd = rf.loc[T:E].iloc[1:]
        rfs = float(rfd.sum())
        bA, bL, bW = (TL.basket_daily(adj, n, T, E) for n in (A, L, W))
        cA, cL = TL.cost(t, A), TL.cost(t, L)
        ev[1][y], ev[2][y] = TL.total(bA) - rfs, TL.total(bA) - rfs - 2 * cA
        ev[3][y], ev2[y] = TL.total(bL) - rfs - 2 * cL, TL.total(bL) - rfs - 4 * cL
        ev[5][y] = TL.total(bL) - TL.total(bW)
        dly[1].append(bA - rfd), dly[2].append(daily_net(bA - rfd, cA)), dly[3].append(daily_net(bL - rfd, cL))
        dly[5].append(bL - bW)
        row = dict(Y=y, s=str(e["s"].date()), T=str(T.date()), E=str(E.date()), eligible=len(t), basket=len(L),
                   median_G_all_pct=round(float(t["G"].median() * 100), 2),
                   median_G_losers_pct=round(float(t.loc[L, "G"].median() * 100), 2), cost_side_bp=round(cL * 1e4, 1))
        Ln = TL.with_nav(d["inp"], L, T, E)
        if len(Ln) >= TL.MIN_NAV:
            bp, bn, cn = TL.basket_daily(adj, Ln, T, E), TL.basket_daily(navl, Ln, T, E), TL.cost(t, Ln)
            ev[4][y] = TL.total(bp) - TL.total(bn) - 2 * cn
            dly[4].append(daily_net(bp - bn, cn))
            dd_ = d["inp"]["d"]
            row.update(nav_funds=len(Ln), losers_discount_T_pct=round(float(dd_.loc[T, Ln].mean() * 100), 2),
                       losers_discount_E_pct=round(float(dd_.loc[E, Ln].mean() * 100), 2),
                       losers_nav_ret_over_bills_pct=round((TL.total(bn) - rfs) * 100, 2))
            beta = TL.mub_beta(d["inp"], Ln, e["s"], d["mub_x"], rf)
            if np.isfinite(beta):
                md = d["mub_r"].loc[T:E].iloc[1:]
                yrs = (E - T).days / 365.0
                hc = 2 * TL.HEDGE_SIDE * abs(beta) + TL.HEDGE_BORROW * abs(beta) * yrs
                ev[6][y] = TL.total(bL) - rfs - beta * (TL.total(md) - rfs) - 2 * cL - hc
                dly[6].append(daily_net(bL - rfd - beta * (md - rfd) - hc / len(md), cL))
                row["mub_beta"] = round(beta, 2)
        e7 = TL.event_days(cal, y, early=TL.EARLY)
        t7 = TL.signal_table(inpM, e7["s"], e7["Y0"])
        if len(t7) >= TL.MIN_FUNDS:
            L7, _ = TL.thirds(t7)
            b7, r7 = TL.basket_daily(adj, L7, e7["T"], E), rf.loc[e7["T"]:E].iloc[1:]
            ev[7][y] = TL.total(b7) - float(r7.sum()) - 2 * TL.cost(t7, L7)
            dly[7].append(daily_net(b7 - r7, TL.cost(t7, L7)))
        b8, r8 = TL.basket_daily(adj, L, T, e["E10"]), rf.loc[T:e["E10"]].iloc[1:]
        ev[8][y] = TL.total(b8) - float(r8.sum()) - 2 * cL
        dly[8].append(daily_net(b8 - r8, cL))
        tx = TL.signal_table(inpX, e["s"], e["Y0"])
        if len(tx) >= TL.MIN_FUNDS:
            LX, WX = TL.thirds(tx)
            bLX, bWX = TL.basket_daily(adj, LX, T, E), TL.basket_daily(adj, WX, T, E)
            ev[10][y] = TL.total(bLX) - TL.total(bWX)
            dly[10].append(bLX - bWX)
            LXn = TL.with_nav(d["inp"], LX, T, E)
            if len(LXn) >= TL.MIN_NAV:
                bp, bn, cn = TL.basket_daily(adj, LXn, T, E), TL.basket_daily(navl, LXn, T, E), TL.cost(tx, LXn)
                ev[9][y] = TL.total(bp) - TL.total(bn) - 2 * cn
                dly[9].append(daily_net(bp - bn, cn))
            row.update(x_eligible=len(tx), x_basket=len(LX))
        if t["G"].median() < 0:
            ev[12][y] = ev[3][y]
            dly[12].append(dly[3][-1])
        row.update({f"row{k}_pct": round(ev[k][y] * 100, 2) for k in range(1, 13) if y in ev[k]})
        desc.append(row)
    months = 0
    for m in TL.month_events(cal):                                         # row 11, the other eleven months
        if not DD.in_choose([m["T"], m["E"]]).all() or m["T"] not in adj.index:
            continue
        t = TL.signal_table(inpM, m["s"], None)
        if len(t) < TL.MIN_FUNDS:
            continue
        L, _ = TL.thirds(t)
        Ln = TL.with_nav(d["inp"], L, m["T"], m["E"])
        if len(Ln) < TL.MIN_NAV:
            continue
        bp, bn, cn = TL.basket_daily(adj, Ln, m["T"], m["E"]), TL.basket_daily(navl, Ln, m["T"], m["E"]), TL.cost(t, Ln)
        ev[11][m["E"]] = TL.total(bp) - TL.total(bn) - 2 * cn
        dly[11].append(daily_net(bp - bn, cn))
        months += 1
    series = {k: pd.Series(v, dtype=float) for k, v in ev.items()}
    daily = {k: (DD.guard(pd.concat(v).sort_index()) if v else pd.Series(dtype=float)) for k, v in dly.items()}
    return dict(ev=series, ev2=pd.Series(ev2, dtype=float), daily=daily, desc=desc, skipped=skipped, months=months)


def rows_of(b: dict) -> list:
    rows = []
    for k in range(1, 13):
        x, dl = b["ev"][k], b["daily"][k]
        es = TL.event_stats(x)
        r = dict(id=f"TL{k:04d}", name=NAMES[k - 1], **{f"ev_{a}": v for a, v in es.items()})
        if k == 11 and es["sharpe"] is not None:
            r["ev_sharpe"] = round(es["sharpe"] * np.sqrt(11), 3)         # eleven months a year
        if k != 11:
            for label, a, z in TL.SUBS:
                seg = x[(x.index >= a) & (x.index <= z)]
                r[f"mean_pct {label}"] = round(float(seg.mean() * 100), 3) if len(seg) else ""
                r[f"n {label}"] = int(len(seg))
            r["sharpe_before_2014"] = TL.event_stats(x[x.index <= 2013])["sharpe"]
            r["sharpe_2020_22"] = TL.event_stats(x[x.index >= 2020])["sharpe"]
        if len(dl) > 5:
            st = PF.stats(dl)
            n = max(es["n"], 1) if k != 11 else max(es["n"] / 11.0, 1)
            r.update(days=st["days"], t_daily=st["t"], t_nw=st["t_nw"], usd_total=st["usd_total"], usd_year=round(st["usd_total"] / n),
                     dd=st["dd"])
        if k == 3:
            e2 = TL.event_stats(b["ev2"])
            r.update(t_2x=e2["t"], mean_2x_pct=e2["mean_pct"])
        rows.append(r)
    return rows


def verdict(rows: list) -> dict:
    r1, r3, r4, r11 = rows[0], rows[2], rows[3], rows[10]
    def ge2(r):
        return r["ev_t"] is not None and r["ev_t"] >= 2
    subs = [r3.get(f"mean_pct {label}", "") for label, _, _ in TL.SUBS]
    c = dict(a_t_at_least_2=bool(ge2(r3)),
             b_positive_in_each_sub_period=bool(all(v != "" and v > 0 for v in subs)),
             c_positive_at_twice_costs=bool(r3.get("mean_2x_pct") is not None and r3["mean_2x_pct"] > 0),
             d_discount_capture_t_at_least_2=bool(ge2(r4)),
             e_january_above_other_months=bool(r4["ev_mean_pct"] is not None and r11["ev_mean_pct"] is not None
                                               and r4["ev_mean_pct"] > r11["ev_mean_pct"]),
             f_at_least_60pct_positive=bool(r3["ev_n"] and r3["ev_pos"] / r3["ev_n"] >= 0.6))
    ok = all(c.values())
    return dict(effect_replicates=bool(ge2(r1)), conditions=c,
                judged="PASS (ask the coordinator for the look at the 10 sealed events)" if ok else "not confirmed",
                counted_bar=f"event t {r3['ev_t']} against {PF.BAR}")


def main(dry: bool = False) -> None:
    d = load(dry)
    b = build(d)
    rows = rows_of(b)
    v = verdict(rows)
    j = b["ev"][3]
    money = dict(per_10k_bought_each_december=dict(mean_usd=round(float(j.mean() * 1e4)), median_usd=round(float(j.median() * 1e4)),
                                                  worst_usd=round(float(j.min() * 1e4)), best_usd=round(float(j.max() * 1e4)),
                                                  total_usd=round(float(j.sum() * 1e4)), events=int(len(j))),
                 at_twice_costs_mean_usd=round(float(b["ev2"].mean() * 1e4)))
    info = dict(funds_M=len(d["M"]), funds_X=len(d["X"]), skipped_events=b["skipped"], control_months=b["months"])
    cols = ["id", "name", "ev_n", "ev_mean_pct", "ev_sd_pct", "ev_t", "ev_sharpe", "ev_pos", "ev_worst_pct", "t_2x", "t_nw"]
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 250, "display.max_colwidth", 70)
    if dry:
        print("DRY RUN ON RANDOM PRICES (nothing written)")
        print(df[[c for c in cols if c in df]].to_string())
        print(json.dumps(dict(verdict=v, info=info, money=money, first_events=b["desc"][:2]), indent=1, default=str)[:3000])
        return
    df.to_csv(OUT / "tl1_rows.csv", index=False)
    pd.DataFrame(b["desc"]).to_csv(OUT / "tl1_events.csv", index=False)
    pd.concat({f"row{k}": s for k, s in b["daily"].items()}, axis=1).to_csv(OUT / "tl1_daily.csv")
    window = "Januaries 1995-2013 + 2020-22"
    (OUT / "tl1_result.json").write_text(json.dumps(dict(prereg=PREREG, label=LABEL, window=window, rows=rows, verdict=v, info=info,
                                                        money=money, events=b["desc"]), indent=1, default=str))
    print(df[[c for c in cols if c in df]].to_string())
    print(df[["id"] + [c for c in df if c.startswith("mean_pct ") or c.startswith("n ")]].to_string())
    print(pd.DataFrame(b["desc"]).to_string())
    print(json.dumps(dict(verdict=v, info=info, money=money), indent=1, default=str))
    reg = HERE / "registry.csv"
    if "TL0001" not in reg.read_text():
        with reg.open("a", newline="") as f:
            w = csv.writer(f)
            for k, r in enumerate(rows):
                w.writerow([r["id"], "2026-12-04", PREREG, f"{r['name']} [survivors only; event statistics, {r['ev_n']} events]", window,
                            r.get("days", ""), r["ev_sharpe"], r["ev_t"], r.get("t_nw", ""), r.get("t_2x", ""),
                            r.get("sharpe_before_2014", ""), r.get("sharpe_2020_22", ""), r.get("usd_year", ""), r.get("usd_total", ""),
                            r.get("dd", ""), "yes" if k == 2 else "no", v["judged"] if k == 2 else "reported"])


if __name__ == "__main__":
    main(dry="--dry" in sys.argv)
