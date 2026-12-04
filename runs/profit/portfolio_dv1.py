"""Profit lane DV1: score the pre-registered rows of PREREG_DV1.md once.

    python3 runs/profit/portfolio_dv1.py --dry     # plumbing check on random returns; prints, writes nothing
    python3 runs/profit/portfolio_dv1.py           # THE RUN: prints the table, writes results/dv1_* and the registry

Do not run the real run again to choose anything. Every statistic is on the daily excess series (the day is the
cluster) over all CHOOSE trading days, 2016-2021.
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
import dv_data as DVD  # noqa: E402
import dv_rules as DV  # noqa: E402

OUT = HERE / "results"
PREREG = "DV1 (PREREG_DV1.md)"
BAR = 4.14
DAILY = Path("/mnt/project-files/mentorship/data/alpaca_sip/daily_raw_2016_2021.parquet")
NAMES = ["PAY ALL: close of day -1 to close of pay date, excess over other payers, before costs",
         "PAY HIGH (yield >= 0.5%), before costs",
         "PAY HIGH, after 3 bp a side (JUDGED)",
         "PAY HIGH, LIQUID tier (>= $20M a day), after costs",
         "PAY HIGH, days +1..+5 after the pay date, before costs (reversal check)",
         "PAY HIGH, night only (close -1 to open 0), before costs",
         "PAY HIGH, day only (open 0 to close 0), before costs",
         "EX RUN-UP HIGH: close of EX-5 to close of EX-1, after costs",
         "EX DAY HIGH: close of EX-1 to close of EX with the dividend, after costs",
         "PLACEBO: PAY HIGH with day 0 moved 10 trading days later, before costs",
         "PAY HIGH after costs against the all-stock control",
         "PAY LOW (yield 0.1% to under 0.5%), before costs"]


def nw_t(x: np.ndarray, lags: int = 5) -> float:
    x = np.asarray(x, float)
    n = len(x)
    d = x - x.mean()
    v = (d @ d) / n
    for k in range(1, lags + 1):
        v += 2 * (1 - k / (lags + 1)) * (d[k:] @ d[:-k]) / n
    return float(x.mean() / np.sqrt(v / n)) if v > 0 else float("nan")


def stats(x: pd.Series) -> dict:
    n, mu, sd = len(x), x.mean(), x.std(ddof=1)
    if not sd > 0:
        return dict(days=int(n), sharpe=None, t=None, t_nw=None, usd_total=None, usd_year=None, dd=None, mean_bp=0.0)
    usd = x / sd * 1000.0
    eq = usd.cumsum()
    return dict(days=int(n), sharpe=round(float(mu / sd * np.sqrt(252)), 3), t=round(float(mu / sd * np.sqrt(n)), 2),
                t_nw=round(nw_t(x.to_numpy()), 2), usd_total=round(float(usd.sum())),
                usd_year=round(float(usd.sum() / (n / 252.0))), dd=round(float((eq - eq.cummax().clip(lower=0)).min())),
                mean_bp=round(float(mu * 1e4), 2))


def load(dry: bool) -> tuple[dict, pd.DataFrame]:
    daily = pd.read_parquet(DAILY, columns=["symbol", "date", "open", "close", "volume", "close_split"])
    pn = DV.panel(daily)
    del daily
    if dry:                                                   # random returns in place of the real ones
        rng = np.random.default_rng(7)
        for k in ("R", "RN", "RD"):
            pn[k] = np.where(np.isfinite(pn[k]), rng.normal(0, 0.015, pn[k].shape), np.nan)
    ev = DV.events(DVD.load_events_source(), pn)
    return pn, ev


def build(pn: dict, ev: pd.DataFrame) -> dict:
    ctl = DV.controls(pn, ev)
    d0, ex = ev["d0_i"].to_numpy(), ev["ex_i"].to_numpy()
    B = lambda r0, r1, **kw: DV.basket(pn, ev, ctl, r0, r1, **kw)   # noqa: E731
    S = DV.SIDE
    b = {1: B(d0, d0, ylo=DV.Y_ALL),
         2: B(d0, d0),
         3: B(d0, d0, side=S),
         4: B(d0, d0, side=S, liquid=True),
         5: B(d0 + 1, d0 + 5),
         6: B(d0, d0, kind="RN"),
         7: B(d0, d0, kind="RD"),
         8: B(ex - 4, ex - 1, side=S, need_announce=True),
         9: B(ex, ex, side=S, need_announce=True, add_div=True),
         10: B(d0 + 10, d0 + 10),
         11: B(d0, d0, side=S, control="all"),
         12: B(d0, d0, ylo=DV.Y_ALL, yhi=DV.Y_HIGH)}
    b["3x2"] = B(d0, d0, side=2 * S)
    b["ctl_n"] = ctl[("payers", "n")]
    return b


def rows_of(b: dict) -> list:
    rows = []
    for k in range(1, 13):
        x, n = b[k]["excess"], b[k]["n"]
        on = n >= DV.MIN_BASKET
        r = dict(id=f"DV{k:04d}", name=NAMES[k - 1], **stats(x), events=b[k]["events"],
                 event_mean_bp=round(b[k]["event_mean"] * 1e4, 2), basket_days=int(on.sum()),
                 median_basket=float(n[on].median()) if on.any() else 0.0,
                 pos_share=round(float((x[on] > 0).mean()), 3) if on.any() else None,
                 mean_bp_basket_day=round(float(x[on].mean() * 1e4), 2) if on.any() else None)
        for label, a, z in DV.SUBS:
            seg = x[(x.index >= a) & (x.index <= z)]
            r[f"mean_bp {label}"] = round(float(seg.mean() * 1e4), 2)
        r["sharpe_2016_18"] = stats(x[x.index < "2019-01-01"])["sharpe"]
        r["sharpe_2019_21"] = stats(x[x.index >= "2019-01-01"])["sharpe"]
        if k == 3:
            s2 = stats(b["3x2"]["excess"])
            r.update(t_2x=s2["t"], mean_bp_2x=s2["mean_bp"])
        rows.append(r)
    return rows


def verdict(rows: list) -> dict:
    r2, r3, r4, r10, r11 = rows[1], rows[2], rows[3], rows[9], rows[10]
    ge2 = lambda r: r["t_nw"] is not None and r["t_nw"] >= 2   # noqa: E731
    c = dict(a_nw_t_at_least_2=bool(ge2(r3)),
             b_positive_in_each_sub_period=bool(all(r3[f"mean_bp {label}"] > 0 for label, _, _ in DV.SUBS)),
             c_positive_at_twice_costs=bool(r3.get("mean_bp_2x", -1) > 0),
             d_placebo_flat=bool(r10["t"] is not None and abs(r10["t"]) < 2 and r10["mean_bp"] < r2["mean_bp"]),
             e_liquid_tier_positive=bool(r4["mean_bp"] > 0),
             f_all_stock_control_positive=bool(r11["mean_bp"] > 0))
    ok = all(c.values())
    cand = [r["id"] for r in (rows[7], rows[8]) if ge2(r)]
    return dict(effect_replicates=bool(ge2(r2)), conditions=c,
                judged="PASS (ask the coordinator for the look at 2022 on)" if ok else "not confirmed",
                ex_date_candidates=cand, counted_bar=f"Newey-West t {r3['t_nw']} against {BAR}")


def main(dry: bool = False) -> None:
    pn, ev = load(dry)
    b = build(pn, ev)
    rows = rows_of(b)
    v = verdict(rows)
    j, n = b[3]["excess"], b[3]["n"]
    on = n >= DV.MIN_BASKET
    yrs = len(j) / 252.0
    money = dict(per_10k_in_each_days_basket=dict(usd_a_year=round(float(j.sum() * 1e4 / yrs)), basket_days_a_year=round(float(on.sum() / yrs)),
                                                  worst_day_usd=round(float(j.min() * 1e4)), best_day_usd=round(float(j.max() * 1e4))),
                 raw_basket_mean_bp_a_basket_day=round(float(b[3]["raw"][on].mean() * 1e4), 2))
    evy = ev.assign(year=pn["days"][ev["d0_i"].to_numpy()].year)
    info = dict(trading_days=len(pn["days"]), symbols=len(pn["syms"]), events_with_bar=len(ev), event_symbols=int(ev["sym"].nunique()),
                events_by_pay_year=evy.groupby("year").size().to_dict(), events_from_second_source=int(ev["adj"].sum()), **ev.attrs,
                median_control_names=float(np.median(b["ctl_n"][b["ctl_n"] > 0])) if (b["ctl_n"] > 0).any() else 0,
                pay_on_1st_or_15th=round(float(ev["pay_date"].dt.day.isin([1, 15]).mean()), 3))
    cols = ["id", "events", "basket_days", "median_basket", "mean_bp", "mean_bp_basket_day", "event_mean_bp", "sharpe", "t", "t_nw", "t_2x", "pos_share"]
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 250, "display.max_colwidth", 90)
    print("DRY RUN ON RANDOM RETURNS (nothing written)" if dry else "DV1, THE RUN")
    print(df[["id", "name"]].to_string(index=False))
    print(df[[c for c in cols if c in df]].to_string(index=False))
    print(df[["id"] + [c for c in df if c.startswith("mean_bp 20")] + ["sharpe_2016_18", "sharpe_2019_21"]].to_string(index=False))
    print(json.dumps(dict(verdict=v, info=info, money=money), indent=1, default=str))
    if dry:
        return
    OUT.mkdir(exist_ok=True)
    df.to_csv(OUT / "dv1_rows.csv", index=False)
    pd.concat({f"row{k}": b[k]["excess"] for k in range(1, 13)} | {"n_row3": n}, axis=1).to_csv(OUT / "dv1_daily.csv")
    (OUT / "dv1_result.json").write_text(json.dumps(dict(prereg=PREREG, window="2016-2021", rows=rows, verdict=v, info=info, money=money),
                                                    indent=1, default=str))
    reg = HERE / "registry.csv"
    if "DV0001" not in reg.read_text():
        with reg.open("a", newline="") as f:
            w = csv.writer(f)
            for k, r in enumerate(rows):
                w.writerow([r["id"], "2026-12-04", PREREG, f"{r['name']} [{r['events']} events; split columns are 2016-18 and 2019-21]",
                            "2016-2021", r["days"], r["sharpe"], r["t"], r["t_nw"], r.get("t_2x", ""), r["sharpe_2016_18"],
                            r["sharpe_2019_21"], r["usd_year"], r["usd_total"], r["dd"], "yes" if k == 2 else "no",
                            v["judged"] if k == 2 else "reported"])


if __name__ == "__main__":
    main(dry="--dry" in sys.argv)
