"""Scores and the loss study. Every t-statistic is clustered by trading day (project rule: day-clustered stats).

`summary` scores a run. `loss_study` cuts the trade log by every layer and feature and asks, for each cut, whether
the trades inside it did worse than the rest: Mase's method (2026-12-04) of finding what the losers share.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

R_COLS = ("R_gross", "R_mini", "R_micro", "R_micro_now")


def day_t(daily: np.ndarray) -> float:
    """t of the mean of a per-day series (days with no trade count as zero)."""
    x = np.asarray(daily, float)
    if len(x) < 3 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))


def cluster_t(y: np.ndarray, x: np.ndarray, groups: np.ndarray) -> tuple[float, float]:
    """Slope of y on a 0/1 flag x and its t, with errors clustered by `groups` (trading day)."""
    y, x = np.asarray(y, float), np.asarray(x, float)
    if x.sum() < 2 or (1 - x).sum() < 2:
        return float("nan"), float("nan")
    X = np.column_stack([np.ones(len(x)), x])
    xtx = np.linalg.inv(X.T @ X)
    beta = xtx @ X.T @ y
    u = y - X @ beta
    meat = np.zeros((2, 2))
    for gval in pd.unique(groups):
        m = groups == gval
        s = X[m].T @ u[m]
        meat += np.outer(s, s)
    ng = len(pd.unique(groups))
    v = xtx @ meat @ xtx * (ng / max(ng - 1, 1))
    return float(beta[1]), float(beta[1] / np.sqrt(v[1, 1])) if v[1, 1] > 0 else float("nan")


def summary(res) -> dict:
    tr, days = res.trades, res.days
    out = {"sessions": len(days), "trades": len(tr)}
    if not len(tr):
        return out
    out["days_traded"] = int((days["n_trades"] > 0).sum())
    out["win_rate"] = float((tr["R_gross"] > 0).mean())
    out["median_stop_frac"] = float(tr["d0_frac"].median())
    for c in R_COLS:
        out[f"mean_{c}"] = float(tr[c].mean())
        out[f"sum_{c}"] = float(tr[c].sum())
        out[f"t_{c}"] = day_t(days[c].to_numpy())
        eq = days[c].cumsum()
        out[f"maxdd_{c}"] = float((eq.cummax() - eq).max())
    out["usd_micro"] = float(tr["usd_micro"].sum())
    out["usd_at_1k_risk_micro_costs"] = out["sum_R_micro"] * 1000.0
    out["usd_at_1k_risk_mini_costs"] = out["sum_R_mini"] * 1000.0
    return out


def by(tr: pd.DataFrame, col: str, r: str = "R_micro") -> pd.DataFrame:
    g = tr.groupby(col, dropna=False)
    return pd.DataFrame({"n": g.size(), "win": g["R_gross"].apply(lambda s: (s > 0).mean()),
                         "mean_R": g[r].mean(), "sum_R": g[r].sum()}).reset_index()


def _flags(tr: pd.DataFrame) -> dict[str, np.ndarray]:
    """Every yes/no cut of the trade log."""
    f: dict[str, np.ndarray] = {}
    for c in tr.columns:
        if c.startswith("g_"):
            f[f"FAILS {c[2:]}"] = ~tr[c].to_numpy(bool)
    for d, nm in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri")):
        f[f"weekday {nm}"] = (tr["weekday"] == d).to_numpy()
    for tag in sorted({x for s in tr["tags"] for x in s.split("|") if x}):
        f[f"day tag {tag}"] = tr["tags"].str.split("|").apply(lambda z: tag in z).to_numpy()
    for s in sorted(tr["setup"].unique()):
        f[f"setup {s}"] = (tr["setup"] == s).to_numpy()
    f["short"] = (tr["side"] < 0).to_numpy()
    f["against the bias"] = (~tr["with_bias"].astype(bool)).to_numpy()
    f["no bias that day"] = (tr["bias"] == 0).to_numpy()
    f["entry inside a macro"] = tr["f_in_macro"].to_numpy(bool)
    f["after a stop-out that day"] = (tr["stops_before"] > 0).to_numpy()
    f["second or later trade of the day"] = (tr["trade_no"] > 1).to_numpy()
    for a, z, nm in ((420, 570, "07:00-09:29"), (570, 600, "09:30-09:59"), (600, 690, "10:00-11:29"), (690, 1020, "11:30 on")):
        f[f"entry {nm}"] = ((tr["t_in"] >= a) & (tr["t_in"] < z)).to_numpy()
    for c, nm in (("d0_frac", "stop distance"), ("f_rr1", "reward to risk at entry"), ("f_disp", "displacement"),
                  ("hr_overlap", "daily overlap"), ("bias_age", "bias age"), ("f_n_levels", "levels at the entry")):
        if c in tr and tr[c].notna().sum() >= 30:
            lo, hi = tr[c].quantile([1 / 3, 2 / 3])
            f[f"{nm}: lowest third"] = (tr[c] <= lo).to_numpy()
            f[f"{nm}: highest third"] = (tr[c] >= hi).to_numpy()
    for m in sorted(tr["month"].unique()):
        f[f"month {int(m):02d}"] = (tr["month"] == m).to_numpy()
    for y in sorted(tr["year"].unique()):
        f[f"year {int(y)}"] = (tr["year"] == y).to_numpy()
    return f


def loss_study(tr: pd.DataFrame, r: str = "R_micro", min_n: int = 20) -> pd.DataFrame:
    """One row per cut: how many trades are in it, their mean R against the rest, the share of all losing R they
    carry against their share of trades, and a day-clustered t for the difference. Sorted worst first."""
    if not len(tr):
        return pd.DataFrame()
    y = tr[r].to_numpy(float)
    grp = tr["date"].astype(str).to_numpy()
    loss_total = -y[y < 0].sum()
    rows = []
    for name, m in _flags(tr).items():
        n = int(m.sum())
        if n < min_n or len(y) - n < min_n:
            continue
        diff, t = cluster_t(y, m.astype(float), grp)
        rows.append(dict(cut=name, n=n, share_of_trades=n / len(y), mean_R=float(y[m].mean()),
                         mean_R_rest=float(y[~m].mean()), diff=diff, t=t, win=float((tr["R_gross"].to_numpy()[m] > 0).mean()),
                         share_of_losses=float(-y[m & (y < 0)].sum() / loss_total) if loss_total > 0 else np.nan,
                         sum_R=float(y[m].sum())))
    return pd.DataFrame(rows).sort_values("t").reset_index(drop=True)


def md_table(df: pd.DataFrame, fmt: dict | None = None) -> str:
    fmt = fmt or {}
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, row in df.iterrows():
        cells = []
        for c in cols:
            v = row[c]
            cells.append(fmt[c].format(v) if c in fmt and pd.notna(v) else (f"{v:.3f}" if isinstance(v, float) else str(v)))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)
