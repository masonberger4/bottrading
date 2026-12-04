"""Profit lane, leveraged-fund rebalancing on single stocks: score the eight pre-registered rows of PREREG_L1.md ONCE.

    python3 runs/profit/portfolio_l1.py --dry     # plumbing check on made-up prices; prints, writes nothing
    python3 runs/profit/portfolio_l1.py           # THE RUN: prints the table, writes results/l1_* and the registry

Do not run again to choose. Every result is a screen on funds LISTED TODAY with fund size taken from dollar volume.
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
import letf_data as LD  # noqa: E402
import letf_rules as LR  # noqa: E402

OUT = HERE / "results"
PREREG = "L1"
BAR = 4.14
JUDGED = 4
NAMES = ["Pressure events: WITH the move, 15:30 to the close, BEFORE costs",
         "Pressure events: with the move, 15:30 to the close, after costs",
         "Pressure events: AGAINST the move, close to next open, BEFORE costs",
         "Pressure events: against the move, close to next open, after costs",
         "Pressure events: with the move to the close, then against it to the next open, after costs (JUDGED)",
         "Control (move of 3%+, pressure under half the line): with then against, BEFORE costs",
         "Pressure events decided at 15:50 instead of 15:30: with then against, after costs",
         "Pressure of twice the line or more: with then against, after costs"]


def nw_t(x: np.ndarray, lags: int = 5) -> float:
    x = np.asarray(x, float)
    n = len(x)
    d = x - x.mean()
    v = (d @ d) / n
    for k in range(1, lags + 1):
        v += 2 * (1 - k / (lags + 1)) * (d[k:] @ d[:-k]) / n
    return float(x.mean() / np.sqrt(v / n)) if v > 0 else 0.0


def stats(x: pd.Series) -> dict:
    """As portfolio.stats: daily series, dollars with one day's standard deviation = $1,000."""
    x = x.dropna()
    n, mu, sd = len(x), x.mean(), x.std(ddof=1)
    if n < 3 or not sd > 0:
        return dict(days=int(n), years=round(n / 252.0, 2), sharpe=0.0, t=0.0, t_nw=0.0, usd_total=0, usd_year=0, dd=0,
                    ann_ret_pct=0.0, ann_vol_pct=0.0)
    usd = x / sd * 1000.0
    eq = usd.cumsum()
    yrs = n / 252.0
    return dict(days=int(n), years=round(yrs, 2), sharpe=round(float(mu / sd * np.sqrt(252)), 3),
                t=round(float(mu / sd * np.sqrt(n)), 2), t_nw=round(nw_t(x.to_numpy()), 2),
                usd_total=round(float(usd.sum())), usd_year=round(float(usd.sum() / yrs)),
                dd=round(float((eq - eq.cummax().clip(lower=0)).min())),
                ann_ret_pct=round(float(mu * 252 * 100), 2), ann_vol_pct=round(float(sd * np.sqrt(252) * 100), 2))


def halves(ev_days: pd.DatetimeIndex) -> pd.Timestamp:
    """The date that splits the judged row's event days into a first and a second half."""
    return ev_days[len(ev_days) // 2]


def book(rho, wide, t, theta=LR.THETA, ctrl=False, mult=1.0) -> dict:
    cols = [c for c in t["sig"].columns if c in rho.columns]
    a = {k: v[cols] for k, v in t.items()}
    r, w = rho.reindex(a["sig"].index)[cols], wide.reindex(a["sig"].index)[cols].fillna(True).astype(bool)
    pick = LR.control if ctrl else LR.events
    ev = pick(r, a["sig"], a["entry"], a["close"], a["nxt"], theta)
    lg = LR.legs(ev, a["sig"], a["entry"], a["close"], a["nxt"], w, mult)
    return dict(ev=ev, phi=(r * a["sig"].abs()).where(ev), sig=a["sig"].where(ev), **lg)


def series(p: dict, t30: dict, t50: dict) -> dict:
    """The eight rows as daily series, each with its twice-the-costs twin (or None)."""
    rho, wide = p["rho"], p["V"] < LR.WIDE_DV
    b, b2 = book(rho, wide, t30), book(rho, wide, t30, mult=2.0)
    c = book(rho, wide, t30, ctrl=True)
    l, l2 = book(rho, wide, t50), book(rho, wide, t50, mult=2.0)
    h, h2 = book(rho, wide, t30, theta=2 * LR.THETA), book(rho, wide, t30, theta=2 * LR.THETA, mult=2.0)
    d = LR.daily
    ser = dict(m_gross=(d(b["m_gross"]), None), m_net=(d(b["m_net"]), d(b2["m_net"])),
               f_gross=(d(b["f_gross"]), None), f_net=(d(b["f_net"]), d(b2["f_net"])),
               mf_net=(d(b["m_net"]) + d(b["f_net"]), d(b2["m_net"]) + d(b2["f_net"])),
               control_gross=(d(c["m_gross"]) + d(c["f_gross"]), None),
               late_net=(d(l["m_net"]) + d(l["f_net"]), d(l2["m_net"]) + d(l2["f_net"])),
               high_net=(d(h["m_net"]) + d(h["f_net"]), d(h2["m_net"]) + d(h2["f_net"])))
    return dict(ser=ser, book=b, control=c, late=l, high=h)


def crow(name: str, x: pd.Series, x2, cut: pd.Timestamp) -> dict:
    r = dict(name=name, **stats(x))
    a, z = x[x.index < cut], x[x.index >= cut]
    r["sharpe_first_half"], r["sharpe_second_half"] = stats(a)["sharpe"], stats(z)["sharpe"]
    r["t_2x"] = stats(x2)["t"] if x2 is not None else ""
    return r


def per_event(b: dict, keys=("m_gross", "f_gross")) -> dict:
    """Event-level description, in basis points: mean, and a t clustered by day (the day's mean event)."""
    out = dict(events=int(b["ev"].sum().sum()), days=int((b["ev"].sum(axis=1) > 0).sum()), stocks=int(b["ev"].any().sum()))
    for k in keys:
        x = b[k].stack().dropna()
        dm = b[k].mean(axis=1).dropna()
        out[k] = dict(mean_bp=round(float(x.mean() * 1e4), 1), median_bp=round(float(x.median() * 1e4), 1),
                      win_pct=round(float((x > 0).mean() * 100), 1),
                      t_by_day=round(float(dm.mean() / dm.std(ddof=1) * np.sqrt(len(dm))), 2) if len(dm) > 2 else 0.0)
    return out


def verdict(rows: list, s: dict, cut: pd.Timestamp) -> dict:
    j, (y, y2) = rows[JUDGED], s["ser"]["mf_net"]
    b, c = s["book"], s["control"]
    tot = (b["m_net"].fillna(0) + b["f_net"].fillna(0)).sum()
    top = tot.idxmax() if len(tot) else None
    rest = (b["m_net"].drop(columns=top).sum(axis=1) + b["f_net"].drop(columns=top).sum(axis=1)) if top else y
    ge = (b["m_gross"] + b["f_gross"]).stack().dropna().mean()
    gc = (c["m_gross"] + c["f_gross"]).stack().dropna().mean()
    chk = dict(a_t_at_least_2=bool(j["t"] >= 2),
               b_both_halves_positive=bool(y[y.index < cut].mean() > 0 and y[y.index >= cut].mean() > 0),
               c_positive_at_twice_costs=bool(y2.mean() > 0),
               d_above_the_control_before_costs=bool(ge > gc),
               e_positive_without_its_best_stock=bool(rest.mean() > 0))
    lead = [n for n, k in (("with the move", 1), ("against the move", 3)) if rows[k]["t"] >= 2]
    return dict(checks=chk, judged="PASS (ask for the lane's own 2026 look)" if all(chk.values()) else "not confirmed",
                leads_not_passes=lead, best_stock=top, split_date=str(cut.date()),
                per_event_gross_bp=dict(pressure=round(float(ge * 1e4), 1), control=round(float(gc * 1e4), 1)),
                counted_bar=f"t {j['t']} against {BAR}")


def fake_tables(p: dict, seed: int = 11) -> tuple[dict, dict]:
    """Made-up prices with no edge, for the dry run: the plumbing must produce t near zero and costs must bite."""
    rng = np.random.default_rng(seed)
    idx = p["cal"][LD.in_choose(p["cal"])][:-1]
    cols = p["rho"].columns
    def one():
        sh = (len(idx), len(cols))
        sig = pd.DataFrame(rng.normal(0, 0.03, sh), index=idx, columns=cols)
        entry = pd.DataFrame(100.0, index=idx, columns=cols)
        close = entry * (1 + rng.normal(0, 0.008, sh))
        nxt = close * (1 + rng.normal(0, 0.012, sh))
        return dict(sig=sig, entry=entry, close=close, nxt=nxt)
    return one(), one()


def main(dry: bool = False) -> None:
    p = LD.ratio_panel()
    if dry:
        t30, t50 = fake_tables(p)
    else:
        t30, t50 = LD.tables("15:30"), LD.tables("15:50")
    s = series(p, t30, t50)
    b = s["book"]
    first = b["ev"].index[p["rho"].reindex(b["ev"].index).notna().any(axis=1)][0]
    ser = {k: (x[x.index >= first], None if x2 is None else x2[x2.index >= first]) for k, (x, x2) in s["ser"].items()}
    s["ser"] = ser
    ev_days = b["ev"].index[b["ev"].sum(axis=1) > 0]
    cut = halves(ev_days)
    rows = [crow(n, x, x2, cut) for n, (x, x2) in zip(NAMES, ser.values())]
    v = verdict(rows, s, cut)
    j = ser["mf_net"][0]
    sd = float(j.std(ddof=1))
    yr = b["ev"].index.year
    desc = dict(first_day=str(first.date()), last_day=str(b["ev"].index[-1].date()),
                pressure=per_event(b), control=per_event(s["control"]), decided_15_50=per_event(s["late"]),
                twice_the_line=per_event(s["high"]),
                events_by_year={int(k): int(n) for k, n in b["ev"].sum(axis=1).groupby(yr).sum().items()},
                event_days_by_year={int(k): int(n) for k, n in (b["ev"].sum(axis=1) > 0).groupby(yr).sum().items()},
                up_move_share=round(float((b["sig"].stack().dropna() > 0).mean()), 3),
                median_move_pct=round(float(b["sig"].abs().stack().dropna().median() * 100), 2),
                median_pressure_pct_of_volume=round(float(b["phi"].stack().dropna().median() * 100), 2),
                top_stocks_by_events=b["ev"].sum().sort_values(ascending=False).head(12).astype(int).to_dict(),
                by_side_gross_bp={k: dict(with_move=round(float(b["m_gross"].where(m).stack().mean() * 1e4), 1),
                                          against_move=round(float(b["f_gross"].where(m).stack().mean() * 1e4), 1),
                                          events=int(m.sum().sum()))
                                  for k, m in (("after_up_moves", b["sig"] > 0), ("after_down_moves", b["sig"] < 0))})
    money = dict(book_for_1k_a_day=round(1000.0 / sd) if sd > 0 else None,
                 pct_a_year_on_the_book=rows[JUDGED]["ann_ret_pct"], vol_pct_a_year=rows[JUDGED]["ann_vol_pct"],
                 usd_a_year_on_a_25k_book=round(rows[JUDGED]["ann_ret_pct"] / 100 * 25000),
                 by_year_usd_1k_day={int(y): round(float(x.sum() / sd * 1000)) for y, x in j.groupby(j.index.year)} if sd > 0 else {})
    cols = ["name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe_first_half", "sharpe_second_half", "usd_year", "dd",
            "ann_ret_pct", "ann_vol_pct"]
    if dry:
        print("DRY RUN ON MADE-UP PRICES (nothing written)")
        print(pd.DataFrame(rows)[cols].to_string())
        print(json.dumps(dict(verdict=v, describe=desc, money=money), indent=1, default=str)[:4000])
        return
    df = pd.DataFrame(rows)
    OUT.mkdir(exist_ok=True)
    df.to_csv(OUT / "l1_rows.csv", index=False)
    window = f"{desc['first_day'][:7]}..2025-12"
    label = "SCREEN ON FUNDS LISTED TODAY; fund size from dollar volume"
    (OUT / "l1_result.json").write_text(json.dumps(dict(prereg=PREREG, label=label, window=window, rows=rows, verdict=v,
                                                        describe=desc, money=money), indent=1, default=str))
    LD.guard(pd.concat({k: x for k, (x, _) in ser.items()}, axis=1)).to_csv(OUT / "l1_daily.csv")
    print(df[cols].to_string())
    print(json.dumps(dict(verdict=v, describe=desc, money=money), indent=1, default=str))
    reg = HERE / "registry.csv"
    if "LR0001" not in reg.read_text():
        with reg.open("a", newline="") as f:
            w = csv.writer(f)
            for k, r in enumerate(rows):
                w.writerow([f"LR{k + 1:04d}", "2026-12-04", PREREG_ID(), r["name"] + " [funds listed today; size from volume]",
                            window, r["days"], r["sharpe"], r["t"], r["t_nw"], r["t_2x"], "", "", r["usd_year"],
                            r["usd_total"], r["dd"], "yes" if k == JUDGED else "no",
                            v["judged"] if k == JUDGED else "reported"])


def PREREG_ID() -> str:
    f = HERE / "PREREG_L1.commit"
    return f"L1 ({f.read_text().strip()})" if f.exists() else "L1"


if __name__ == "__main__":
    main(dry="--dry" in sys.argv)
