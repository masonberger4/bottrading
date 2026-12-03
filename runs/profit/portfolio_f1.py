"""Profit lane, ETF flow reversal: score the nine pre-registered rows of PREREG_F1.md ONCE.

    python3 runs/profit/portfolio_f1.py --count   # coverage: COUNTS ONLY (no return is read); writes the fund list
    python3 runs/profit/portfolio_f1.py --dry     # plumbing check on random returns; prints, writes nothing
    python3 runs/profit/portfolio_f1.py           # THE RUN: prints the table, writes results/f1_* and the registry

Do not run again to choose. Every result is a screen on funds LISTED TODAY (closed funds are missing).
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
import cef_discount as CF  # noqa: E402
import daily_data as DD  # noqa: E402
import flow_data as FD  # noqa: E402
import flow_rules as FR  # noqa: E402
import portfolio as PF  # noqa: E402
from portfolio_cef import SUBS, crow, intercept_nw, sub  # noqa: E402

OUT = HERE / "results"
PREREG = "F1 (see git log of PREREG_F1.md)"
FACTORS = ("SPY", "EFA", "IEF", "GLD")
JUDGED = 3                                                                 # index of the judged row


def inputs(p: dict) -> dict:
    """Cleaned frames of every date: SIGNAL INPUT ONLY."""
    px = p["px"] * CD.future_split_factor(p["split"])                      # as-traded close
    bpx = CD.bad_print(px)
    c = FR.clean_shares(p["shares"], p["nav"], CD.bad_print)
    geared = FD.funds().set_index("ticker")["geared"].astype(bool)
    return {"shares": c["shares"], "growth": c["growth"], "nav": p["nav"], "px": px.mask(bpx),
            "dvol": p["dvol"].mask(bpx), "geared": geared, "n_split": c["n_split"], "n_bad_shares": c["n_bad"],
            "n_bad_px": int(bpx.sum().sum()), "n_yahoo_splits": int((p["split"] > 0).sum().sum())}


def periods(inp: dict, freq: str) -> tuple[pd.DataFrame, dict]:
    """Scored periods (whole holding span in CHOOSE dates) from the first with MIN_FUNDS eligible, and their tables."""
    pdays = FR.period_days(inp["px"].index, freq)
    pdays["s_prev"] = pdays["s"].shift(1)
    pdays = pdays.dropna(subset=["s_prev"])
    months = CF.scored_months(pdays[pdays["T"] >= FR.FIRST_T], DD.in_choose)
    tables, keep, started = {}, [], False
    for i, (s, T, s_prev) in enumerate(months[["s", "T", "s_prev"]].itertuples(index=False)):
        t = FR.signal_table(inp, s, s_prev)
        started = started or int(t["tight"].sum()) >= FR.MIN_FUNDS
        if started:
            tables[T] = t
            keep.append(i)
    return CF.mark_first(months.iloc[keep]), tables


def hold(targets: dict, months: pd.DataFrame, ret: pd.DataFrame, geared: pd.Series) -> pd.DataFrame:
    """cef_discount.hold with one cost a side, a flat period when the book is empty, and the borrow rate of the
    book (a year, by the weights set at T) for when it is the short leg."""
    rows, drift = [], pd.Series(dtype=float)
    for T, T_next, first in months[["T", "T_next", "first"]].itertuples(index=False):
        w = targets[T]
        if first:
            drift = pd.Series(dtype=float)
        idx = w.index.union(drift.index)
        dw = (w.reindex(idx, fill_value=0.0) - drift.reindex(idx, fill_value=0.0)).abs()
        cost = float(dw.sum()) * FR.SIDE
        bor = float((w * np.where(geared.reindex(w.index).fillna(False), FR.BORROW_GEARED, FR.BORROW)).sum()) if len(w) else 0.0
        days = ret.index[(ret.index > T) & (ret.index <= T_next)]
        v = w.copy()
        for k, day in enumerate(days):
            r = ret.loc[day, v.index].fillna(0.0) if len(v) else v
            rows.append((day, float((v * r).sum() / v.sum()) if len(v) else 0.0, cost if k == 0 else 0.0,
                         float(dw.sum()) if k == 0 else 0.0, bor))
            v = v * (1.0 + r)
        drift = v / v.sum() if len(v) else pd.Series(dtype=float)
    return pd.DataFrame(rows, columns=["date", "gross", "cost", "traded", "borrow"]).set_index("date")


def eq(names: list) -> pd.Series:
    return CF.equal(names) if names else pd.Series(dtype=float)


def books_of(tables: dict) -> dict:
    """P = the paper's sample (tenths), PU = its ungeared funds (tenths), T = tight funds (fifths), U = tight
    ungeared funds (fifths), G = tight geared funds (thirds, empty under three a side), U_ALL = every tight ungeared fund."""
    b = {k: {} for k in ("P_OUT", "P_IN", "PU_OUT", "PU_IN", "T_OUT", "T_IN", "U_OUT", "U_IN", "G_OUT", "G_IN", "U_ALL")}
    for T, t in tables.items():
        tight = t[t["tight"]]
        for key, tt, n in (("P", t, 10), ("PU", t[~t["geared"]], 10), ("T", tight, 5), ("U", tight[~tight["geared"]], 5)):
            o, i = FR.legs(tt, n)
            b[key + "_OUT"][T], b[key + "_IN"][T] = eq(o), eq(i)
        o, i = FR.legs(tight[tight["geared"]], 3)
        b["G_OUT"][T], b["G_IN"][T] = (eq(o), eq(i)) if len(o) >= 3 else (eq([]), eq([]))
        b["U_ALL"][T] = eq(tight[~tight["geared"]].index.tolist())
    return b


def build(inp: dict, ret: pd.DataFrame) -> dict:
    months, tables = periods(inp, "M")
    weeks, wtables = periods(inp, "W")
    weeks = weeks[weeks["T"] >= months["T"].iloc[0]]
    weeks = CF.mark_first(weeks.drop(columns="first"))
    bm, bw = books_of(tables), books_of({T: wtables[T] for T in weeks["T"]})
    g = inp["geared"]
    held = {k: hold(bm[k], months, ret, g) for k in bm}
    held["W_OUT"], held["W_IN"] = hold(bw["U_OUT"], weeks, ret, g), hold(bw["U_IN"], weeks, ret, g)
    return dict(months=months, tables=tables, weeks=weeks, books=bm, held=held)


def ls(h: dict, key: str, mult: float = 1.0, gross: bool = False) -> pd.Series:
    o, i = (h["W_OUT"], h["W_IN"]) if key == "W" else (h[key + "_OUT"], h[key + "_IN"])
    return FR.long_short(o, i, i["borrow"], mult, gross)


def series_of(b: dict) -> dict:
    h = b["held"]
    return {"P_ls_gross": (ls(h, "P", gross=True), None),
            "PU_ls_gross": (ls(h, "PU", gross=True), None),
            "T_ls_gross": (ls(h, "T", gross=True), None),
            "T_ls_net": (ls(h, "T"), ls(h, "T", 2.0)),
            "U_ls_net": (ls(h, "U"), ls(h, "U", 2.0)),
            "G_ls_net": (ls(h, "G"), ls(h, "G", 2.0)),
            "U_out_minus_all": (h["U_OUT"]["gross"] - h["U_OUT"]["cost"] - h["U_ALL"]["gross"],
                                h["U_OUT"]["gross"] - 2 * h["U_OUT"]["cost"] - h["U_ALL"]["gross"]),
            "U_all_minus_in": (h["U_ALL"]["gross"] - h["U_IN"]["gross"] - h["U_IN"]["cost"] - h["U_IN"]["borrow"] / 252.0,
                               h["U_ALL"]["gross"] - h["U_IN"]["gross"] - 2 * (h["U_IN"]["cost"] + h["U_IN"]["borrow"] / 252.0)),
            "U_weekly_ls_net": (ls(h, "W"), ls(h, "W", 2.0))}


NAMES = ["Paper's sample (assets $50M+, any spread, geared included): redeemed tenth minus created tenth, monthly, BEFORE costs (replication)",
         "Paper's sample, ungeared funds only: redeemed minus created tenth, monthly, BEFORE costs",
         "Tight funds: redeemed fifth minus created fifth, monthly, BEFORE costs",
         "Tight funds: redeemed minus created fifth, monthly, after costs and borrow (JUDGED)",
         "Tight ungeared funds only: redeemed minus created fifth, monthly, after costs and borrow",
         "Tight geared funds only: redeemed minus created third, monthly, after costs and borrow",
         "Tight ungeared: redeemed fifth minus all tight ungeared funds, after its costs (long-only tilt)",
         "Tight ungeared: all tight ungeared funds minus created fifth, after its costs and borrow (the short side)",
         "Tight ungeared: redeemed minus created fifth, WEEKLY, after costs and borrow"]


def rows_of(ser: dict) -> list:
    return [crow(n, x, x2) for n, (x, x2) in zip(NAMES, ser.values())]


def verdict(rows: list, ser: dict, fx: pd.DataFrame) -> dict:
    j, (y, y2) = rows[JUDGED], ser["T_ls_net"]
    ic = intercept_nw(y, fx)
    subs = [s for s in SUBS if len(sub(y, s[1], s[2])) >= 252]
    c = dict(a_t_at_least_2=bool(j["t"] >= 2),
             b_each_period_positive=bool(all(sub(y, a, z).mean() > 0 for _, a, z in subs)),
             c_positive_at_twice_costs=bool(y2.mean() > 0),
             d_intercept_nw_t_at_least_2=bool(ic["alpha_t_nw"] >= 2),
             e_ungeared_row_positive=bool(ser["U_ls_net"][0].mean() > 0))
    return dict(signal_replicates_in_papers_sample=bool(rows[0]["t"] >= 2), signal_in_tight_funds_before_costs=bool(rows[2]["t"] >= 2), checks=c, intercept=ic, periods_judged=[s[0] for s in subs],
                judged="PASS (ask for the lane's own 2014-18 look)" if all(c.values()) else "not confirmed",
                counted_bar=f"t {j['t']} against {PF.BAR}")


def counts(months: pd.DataFrame, tables: dict) -> dict:
    n = pd.DataFrame({T: dict(papers_sample=len(t), tight=int(t["tight"].sum()), tight_ungeared=int((t["tight"] & ~t["geared"]).sum()),
                              tight_geared=int((t["tight"] & t["geared"]).sum()), sample_geared=int(t["geared"].sum()))
                      for T, t in tables.items()}).T
    return {c: {int(y): int(v) for y, v in n[c].groupby(n.index.year).median().items()} for c in n.columns}


def describe(b: dict, inp: dict) -> dict:
    months, tables, held, books = b["months"], b["tables"], b["held"], b["books"]
    turn = {k: round(float(held[k]["traded"].sum() / 2 / len(months) * 12), 2) for k in ("P_OUT", "P_IN", "T_OUT", "T_IN")}
    turn["W_OUT"] = round(float(held["W_OUT"]["traded"].sum() / 2 / len(b["weeks"]) * 52), 2)
    mf = {k: round(float(np.median([tables[T].loc[books[k][T].index, "F"].median() for T in tables if len(books[k][T])]) * 100), 2)
          for k in ("P_OUT", "P_IN", "T_OUT", "T_IN")}
    gshare = {k: round(float(np.mean([tables[T].loc[books[k][T].index, "geared"].mean() for T in tables])), 3)
              for k in ("P_OUT", "P_IN", "T_OUT", "T_IN")}
    tight = [t[t["tight"]] for t in tables.values()]
    return dict(months=int(len(months)), weeks=int(len(b["weeks"])), first_T=str(months["T"].iloc[0].date()),
                funds_median_by_year=counts(months, tables), turnover_times_a_year=turn,
                median_flow_pct_of_leg=mf, geared_share_of_leg=gshare,
                tight_median_price=round(float(np.median([t["px"].median() for t in tight])), 1),
                tight_median_dollar_volume_musd=round(float(np.median([t["dvm"].median() for t in tight]) / 1e6), 1),
                cleaning=dict(splits_found_in_issuer_files=inp["n_split"], yahoo_split_events=inp["n_yahoo_splits"],
                              bad_share_prints=inp["n_bad_shares"], bad_price_prints=inp["n_bad_px"]))


def count_only() -> None:
    """Coverage. Reads share counts, NAVs, prices and volumes as inputs; computes and prints NO return."""
    inp = inputs(FD.panel())
    months, tables = periods(inp, "M")
    print("issuer splits found", inp["n_split"], "| Yahoo split events", inp["n_yahoo_splits"],
          "| bad share prints", inp["n_bad_shares"])
    if not len(months):
        print("no month reaches", FR.MIN_FUNDS, "eligible funds")
        return
    print("first month", months["T"].iloc[0].date(), "| scored months", len(months))
    print(json.dumps(counts(months, tables), indent=1))
    late = [T for T in tables if T >= pd.Timestamp("2019-01-01")]
    n = pd.Series([x for T in late for x in tables[T].index[tables[T]["tight"]]]).value_counts().rename("months_eligible_2019_22")
    f = FD.funds().set_index("ticker")
    out = n.to_frame().join(f[["issuer", "geared", "name"]])
    out.index.name = "ticker"
    out.to_csv(FD.ROOT / "eligible_2019_22.csv")
    print("funds ever eligible 2019-22:", len(out), "-> eligible_2019_22.csv")


def main(dry: bool = False) -> None:
    p = FD.panel()
    inp = inputs(p)
    rf_all = (DD.closes((DD.CASH,))[DD.CASH] / 100.0 / 252.0).shift(1).reindex(inp["px"].index).ffill()
    if dry:
        rng = np.random.default_rng(11)
        idx = inp["px"].index[DD.in_choose(inp["px"].index)]
        ret = pd.DataFrame(rng.normal(0.0, 0.01, (len(idx), inp["px"].shape[1])), index=idx, columns=inp["px"].columns)
        fx = pd.DataFrame(rng.normal(0.0, 0.01, (len(idx), len(FACTORS))), index=idx, columns=FACTORS)
    else:
        ret = FD.returns(p)
        fx = DD.returns(FACTORS).reindex(ret.index).sub(rf_all.reindex(ret.index), axis=0)
    b = build(inp, ret)
    ser = series_of(b)
    rows = rows_of(ser)
    v = verdict(rows, ser, fx)
    desc = describe(b, inp)
    j = ser["T_ls_net"][0].dropna()
    sd = float(j.std(ddof=1))
    g = PF.stats(ser["T_ls_gross"][0])
    money = dict(capital_each_side_for_1k_a_day=round(1000.0 / sd), pct_a_year_on_each_side=rows[JUDGED]["ann_ret_pct"],
                 vol_pct_a_year=rows[JUDGED]["ann_vol_pct"], usd_a_year_on_25k_each_side=round(rows[JUDGED]["ann_ret_pct"] / 100 * 25000),
                 costs_and_borrow_pct_a_year=round(g["ann_ret_pct"] - rows[JUDGED]["ann_ret_pct"], 2),
                 by_year_usd_1k_day={int(y): round(float(x.sum() / sd * 1000)) for y, x in j.groupby(j.index.year)})
    if dry:
        print("DRY RUN ON RANDOM RETURNS (nothing written)")
        print(pd.DataFrame(rows)[["name", "days", "sharpe", "t", "t_2x"]].to_string())
        print(json.dumps(dict(verdict=v, describe=desc, money=money), indent=1, default=str)[:3500])
        return
    try:
        P = pd.read_csv(OUT / "p1_daily.csv", index_col=0, parse_dates=True)["P"].dropna()
        both = pd.concat([j, P], axis=1).dropna()
        money["corr_with_P"] = round(float(both.corr().iloc[0, 1]), 3)
        money["days_with_P"] = int(len(both))
    except Exception as e:                                                   # description only
        money["corr_with_P"] = f"n/a ({e})"
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "f1_rows.csv", index=False)
    window = f"{desc['first_T'][:7]}..2013 + 2019-22"
    (OUT / "f1_result.json").write_text(json.dumps(dict(prereg=PREREG, label="SCREEN ON FUNDS LISTED TODAY (closed funds missing)",
                                                       window=window, rows=rows, verdict=v, describe=desc, money=money), indent=1, default=str))
    DD.guard(pd.concat({k: x for k, (x, _) in ser.items()}, axis=1)).to_csv(OUT / "f1_daily.csv")
    print(df[["name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe before 2010", "sharpe 2010-13", "sharpe 2019-22", "usd_year", "dd",
              "ann_ret_pct", "ann_vol_pct"]].to_string())
    print(json.dumps(dict(verdict=v, describe=desc, money=money), indent=1, default=str))
    reg = HERE / "registry.csv"
    if "FL0001" not in reg.read_text():
        with reg.open("a", newline="") as f:
            w = csv.writer(f)
            for k, r in enumerate(rows):
                w.writerow([f"FL{k + 1:04d}", "2026-12-03", PREREG, r["name"] + " [funds listed today]", window, r["days"], r["sharpe"], r["t"],
                            r["t_nw"], r.get("t_2x", ""), r["sharpe_2010_13"], r["sharpe_2019_22"], r["usd_year"], r["usd_total"], r["dd"],
                            "yes" if k == JUDGED else "no", v["judged"] if k == JUDGED else "reported"])


if __name__ == "__main__":
    if "--count" in sys.argv:
        count_only()
    else:
        main(dry="--dry" in sys.argv)
