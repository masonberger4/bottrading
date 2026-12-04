"""Profit lane O1: score the pre-registered rows of PREREG_O1.md, each part ONCE, and write registry and result files.

    python3 runs/profit/portfolio_o1.py bars      # rows 1-2 (1-minute bars, every choosing day)        OR0001-02
    python3 runs/profit/portfolio_o1.py stage1    # rows 3-8 (trades and quotes, every third day)       OR0003-08
    python3 runs/profit/portfolio_o1.py stage2    # rows 3-8 on all choosing days, only if not futile   OR0009-14

A part refuses to run again once its result file exists (add --again to reproduce the same numbers).
Statistics are on daily returns (the day is the cluster); dollars with one day's standard deviation = $1,000.
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sip_orb as SO  # noqa: E402

OUT = HERE / "results"
REG = HERE / "registry.csv"
BAR_T = 4.14


def nw_t(x: np.ndarray, lags: int = 5) -> float:
    x = np.asarray(x, float)
    n = len(x)
    d = x - x.mean()
    v = (d @ d) / n
    for k in range(1, lags + 1):
        v += 2 * (1 - k / (lags + 1)) * (d[k:] @ d[:-k]) / n
    return float(x.mean() / np.sqrt(v / n))


def stats(x: pd.Series) -> dict:
    n, mu, sd = len(x), x.mean(), x.std(ddof=1)
    if not sd > 0:
        return dict(days=int(n), sharpe=float("nan"), t=float("nan"), t_nw=float("nan"), usd_year=0, usd_total=0, dd=0)
    usd = x / sd * 1000.0
    eq = usd.cumsum()
    return dict(days=int(n), sharpe=round(float(mu / sd * np.sqrt(252)), 3), t=round(float(mu / sd * np.sqrt(n)), 2),
                t_nw=round(nw_t(x.to_numpy()), 2), usd_year=round(float(usd.sum() / (n / 252.0))),
                usd_total=round(float(usd.sum())), dd=round(float((eq - eq.cummax().clip(lower=0)).min())))


def sharpe(x: pd.Series) -> float:
    sd = x.std(ddof=1)
    return round(float(x.mean() / sd * np.sqrt(252)), 3) if len(x) > 1 and sd > 0 else float("nan")


def daily(tr: pd.DataFrame, col: str, days: list[str]) -> pd.Series:
    """Day's return in units of 1% of equity: sum of w x (P&L in R) / 20; days with no trade are zero."""
    t = tr[tr[col].notna()]
    s = (t["w"] * t[col]).groupby(t["date"]).sum() / SO.TOPN
    return s.reindex(days).fillna(0.0)


def row(name: str, x: pd.Series, tr: pd.DataFrame, col: str) -> dict:
    r = dict(name=name, **stats(x))
    yr = x.index.str[:4].astype(int)
    r["sharpe_2016_18"], r["sharpe_2019_21"] = sharpe(x[yr <= 2018]), sharpe(x[yr >= 2019])
    t = tr[tr[col].notna()]
    r["trades"], r["mean_R"] = int(len(t)), round(float(t[col].mean()), 4) if len(t) else float("nan")
    r["win_pct"] = round(float((t[col] > 0).mean() * 100), 1) if len(t) else float("nan")
    usd = x / x.std(ddof=1) * 1000.0 if x.std(ddof=1) > 0 else x * 0
    r["usd_by_year"] = {str(y): round(float(v)) for y, v in usd.groupby(yr).sum().items()}
    r["ann_ret_pct_paper_sizing"] = round(float(((1 + x / 100.0).prod() ** (252.0 / len(x)) - 1) * 100), 1)
    return r


def register(rows: list[dict], ids: list[str], window: str, judged_i: int | None, verdicts: list[str]):
    sha = subprocess.run(["git", "log", "-1", "--format=%h", "--", str(HERE / "PREREG_O1.md")], capture_output=True,
                         text=True, cwd=HERE).stdout.strip()
    with REG.open("a", newline="") as f:
        w = csv.writer(f)
        for i, (r, rid, v) in enumerate(zip(rows, ids, verdicts)):
            w.writerow([rid, "2026-12-03", f"O1 ({sha})", r["name"], window, r["days"], r["sharpe"], r["t"], r["t_nw"], "",
                        "", "", r["usd_year"], r["usd_total"], r["dd"], "lane judged row" if i == judged_i else "no", v])


def first_day() -> str:
    return pd.read_parquet(SO.PICKS)["date"].min()


def bars(again: bool):
    f = OUT / "o1_bars.json"
    if f.exists() and not again:
        sys.exit("O1 bar rows have been scored; see results/o1_bars.json")
    tr = SO.bar_trades()
    tr = tr[tr["entered"]]
    cal = SO.calendar()
    days = list(cal.loc[cal["date"] >= first_day(), "date"])
    rows = [row("O1 row 1: paper replica on 1-minute bars, fills at the level, stop from the next minute (kind)",
                daily(tr, "r_kind", days), tr, "r_kind"),
            row("O1 row 2: paper replica on 1-minute bars, fills at the level, stop in the entry minute counts (harsh)",
                daily(tr, "r_harsh", days), tr, "r_harsh")]
    s1 = set(SO.stage_days(1))
    d1 = [d for d in days if d in s1]
    t1 = tr[tr["date"].isin(s1)]
    extra = dict(stage1_days_only=[row("row 1 on stage-1 days", daily(t1, "r_kind", d1), t1, "r_kind"),
                                   row("row 2 on stage-1 days", daily(t1, "r_harsh", d1), t1, "r_harsh")],
                 stopped_pct=dict(kind=round(float(tr["stopped_kind"].mean() * 100), 1),
                                  harsh=round(float(tr["stopped_harsh"].mean() * 100), 1)),
                 trades_a_day=round(len(tr) / len(days), 2), paper=dict(sharpe=2.81, ann_ret_pct=41.6, hit_days_pct=48.4))
    OUT.mkdir(exist_ok=True)
    f.write_text(json.dumps(dict(window="2016-01..2021-12 (choosing years)", rows=rows, **extra), indent=1))
    tr.to_csv(OUT / "o1_bar_trades.csv.gz", index=False)
    if not again:
        register(rows, ["OR0001", "OR0002"], "2016-01..2021-12", None, ["reported (replication)"] * 2)
    print(json.dumps(dict(rows=rows, **extra), indent=1))


def tick_rows(tr: pd.DataFrame, days: list[str]) -> tuple[list[dict], dict]:
    tr = tr[tr["entered"]].copy()
    c = 2 * SO.COMM / tr["R"]
    for m in ("level", "q100", "q1s"):
        tr[f"n_{m}"] = tr[f"g_{m}"] - c
    L, S = tr[tr["side"] > 0], tr[tr["side"] < 0]
    rows = [row("O1 row 3: ticks, fills at the level (the paper's assumption, true order of events)",
                daily(tr, "n_level", days), tr, "n_level"),
            row("O1 row 4: ticks, fills at the quote 100 ms after the trigger, $0.0035 a share  [LANE JUDGED ROW]",
                daily(tr, "n_q100", days), tr, "n_q100"),
            row("O1 row 5: ticks, fills at the quote 1 s after the trigger", daily(tr, "n_q1s", days), tr, "n_q1s"),
            row("O1 row 6: row 4, long trades only", daily(L, "n_q100", days), L, "n_q100"),
            row("O1 row 7: row 4, short trades only", daily(S, "n_q100", days), S, "n_q100"),
            row("O1 row 8: row 4 with zero commission", daily(tr, "g_q100", days), tr, "g_q100")]
    q = tr[tr["in_q100"].notna()]
    stp = q[q["kind_q100"] == "stop"]
    slip_in = q["side"] * (q["in_q100"] - q["level"]) / q["R"]
    slip_out = stp["side"] * ((stp["in_q100"] - stp["side"] * stp["R"]) - stp["out_q100"]) / stp["R"]
    spr = (q["ask0"] - q["bid0"]).dropna()
    desc = dict(entered=int(len(tr)), no_quote=int(tr["g_q100"].isna().sum()),
                stopped_pct={m: round(float((tr[f"kind_{m}"].astype(str).str.startswith("stop")).mean() * 100), 1)
                             for m in ("level", "q100", "q1s")},
                slip_entry_R=round(float(slip_in.mean()), 4), slip_stop_R=round(float(slip_out.mean()), 4),
                slip_entry_bp=round(float((q["side"] * (q["in_q100"] - q["level"]) / q["level"]).mean() * 1e4), 2),
                slip_stop_bp=round(float((slip_out * stp["R"] / stp["level"]).mean() * 1e4), 2),
                spread_at_trigger_R=dict(mean=round(float((spr / q.loc[spr.index, "R"]).mean()), 3),
                                         median=round(float((spr / q.loc[spr.index, "R"]).median()), 3)),
                spread_at_trigger_bp=dict(mean=round(float((spr / q.loc[spr.index, "level"]).mean() * 1e4), 2),
                                          median=round(float((spr / q.loc[spr.index, "level"]).median() * 1e4), 2)),
                commission_R=round(float(c.mean()), 4), median_R_usd=round(float(tr["R"].median()), 3),
                median_price=round(float(tr["level"].median()), 2),
                mean_R_by_year={m: {str(y): round(float(v), 4) for y, v in
                                    tr.groupby(tr["date"].str[:4])[f"n_{m}"].mean().items()} for m in ("level", "q100", "q1s")})
    return rows, desc


def stage(n: int, again: bool):
    f = OUT / f"o1_stage{n}.json"
    if f.exists() and not again:
        sys.exit(f"O1 stage {n} has been scored; see {f}")
    cal = SO.calendar()
    s1 = set(SO.stage_days(1))
    if n == 1:
        tr = pd.read_parquet(SO.RAW / "o1_tick_trades_stage1.parquet")
        days = [d for d in cal["date"] if d >= first_day() and d in s1]
        ids, window = [f"OR{i:04d}" for i in range(3, 9)], "2016-01..2021-12, every third day (stage 1)"
    else:
        if not (OUT / "o1_stage1.json").exists() or json.loads((OUT / "o1_stage1.json").read_text())["futile"]:
            sys.exit("stage 2 is not run: stage 1 is missing or futile (PREREG_O1)")
        tr = pd.concat([pd.read_parquet(SO.RAW / f"o1_tick_trades_stage{k}.parquet") for k in (1, 2)], ignore_index=True)
        days = [d for d in cal["date"] if d >= first_day()]
        ids, window = [f"OR{i:04d}" for i in range(9, 15)], "2016-01..2021-12 (all choosing days)"
    missing = [d for d in days if d not in set(tr["date"]) and d in set(pd.read_parquet(SO.PICKS).query("side != 0")["date"])]
    if missing:
        sys.exit(f"{len(missing)} days have no tick result yet (first {missing[0]}): finish the download first")
    rows, desc = tick_rows(tr, days)
    j = rows[1]
    if n == 1:
        futile = not j["mean_R"] > 0
        verdict = ("FUTILE: mean P&L a trade is not positive at measured fills; lane closed" if futile
                   else "not futile: stage 2 to be run")
        res = dict(window=window, futile=futile, rows=rows, desc=desc)
    else:
        ok = bool(j["t"] >= 2 and j["sharpe_2016_18"] > 0 and j["sharpe_2019_21"] > 0 and rows[2]["sharpe"] > 0)
        verdict = "PASSES the written line: request the look" if ok else "does not pass the written line"
        res = dict(window=window, passes=ok, counted_bar_t=BAR_T, rows=rows, desc=desc)
    OUT.mkdir(exist_ok=True)
    f.write_text(json.dumps(res, indent=1))
    if not again:
        register(rows, ids, window, 1, ["reported", verdict, "reported", "reported", "reported", "reported"])
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    again = "--again" in sys.argv
    {"bars": lambda: bars(again), "stage1": lambda: stage(1, again), "stage2": lambda: stage(2, again)}[sys.argv[1]]()
