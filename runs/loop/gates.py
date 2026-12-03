"""Improvement loop: gates and ledger (docs/improvement_loop_design_2026-12-02.md, sections 6 and 7).

A hypothesis is a pandas query on the event table (runs/loop/events.py). `evaluate` scores it on one period; `gate1` applies
the discovery rule; `Ledger` counts every hypothesis ever tested and sets the bar from that count.
All statistics are pooled by day over ES, NQ and YM (one bet a day, not three) and are net of costs.
"""
from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "ledger.csv"
N_START = 100                      # Mase 2026-12-02: the count starts at 100 for the related ideas already tried
PERIODS = {"discovery": ("2019-01-01", "2022-12-31"), "holdout": ("2023-01-01", "2026-12-31"), "extra": ("2016-01-01", "2018-12-31")}
CHOOSE_D88 = ("2010-09-01", "2022-12-31")   # D91: a batch marked "choose": "D88" is scored on 2010-09..2013 plus 2019-22 pooled; its table is
#                                            built through fut_hist, which holds no bar of 2014-18 (cycle.py asserts it), so this span selects the choose years only
MIN_DAYS, CTRL_T, HOLDOUT_LOOKS = 300, 2.0, 5
KEEP_T = 2.0                       # the fixed t-stat of the "consistent small edge" track (does not rise with the count)
FIELDS = ["id", "date", "cycle", "stage", "parent", "name", "source", "query", "outcome", "period", "events", "days", "r_net", "t",
          "bar", "n_at_test", "r_ctrl", "t_vs_ctrl", "mkts_pos", "yrs_pos", "r_2x", "usd_1k", "dd_1k", "ict_agree", "verdict", "note",
          "r_ctrl_m", "t_vs_ctrl_m", "cover_m", "r_rest", "t_vs_rest", "table"]
AGE_EDGES = [3, 6, 16, 61, 241]    # minutes since the array was known: 0-2, 3-5, 6-15, 16-60, 61-240, over 240


def bar(n: int) -> float:
    """The t-stat a result needs when n hypotheses have been tried (two-sided 5%, corrected for n tries)."""
    return NormalDist().inv_cdf(1 - 0.025 / max(1, n))


def _cl(net: pd.Series, days) -> tuple[float, float, pd.Series, pd.Series]:
    """Mean net R per event and its day-clustered standard error pieces: (mean, events, daily sums, daily counts)."""
    g = net.groupby(np.asarray(days))
    return (float(net.mean()) if len(net) else 0.0), float(len(net)), g.sum(), g.count()


def _infl(m: float, n: float, s: pd.Series, k: pd.Series) -> pd.Series:
    """Each day's pull on the mean per event (so events on the same day are one cluster, not independent)."""
    return (s - m * k) / n if n else s * 0.0


def _t(m: float, infl: pd.Series) -> float:
    se = float(np.sqrt((infl ** 2).sum()))
    return m / se if se > 0 else 0.0


def matched_control(real: pd.DataFrame, ctrl: pd.DataFrame, net: pd.Series, netc: pd.Series) -> dict:
    """Second control (stage 1 note, limits): the random levels re-weighted so they are touched at the same time of day
    (30-minute buckets) and the same number of minutes after the array was known (AGE_EDGES) as the real arrays. Real
    events in a cell with no control row are left out; cover_m is the share kept. The t-stat clusters by day."""
    if not len(real) or not len(ctrl) or "age_min" not in real or "mod" not in real:
        return {}
    cell = lambda d: (d["mod"].to_numpy() // 30) * 10 + np.digitize(d["age_min"].to_numpy(), AGE_EDGES)   # noqa: E731
    cr, cc = cell(real), cell(ctrl)
    n_c = pd.Series(cc).value_counts()
    keep = np.isin(cr, n_c.index.to_numpy())
    if not keep.any():
        return {}
    n_r = pd.Series(cr[keep]).value_counts()
    n_cov = float(keep.sum())
    use = np.isin(cc, n_r.index.to_numpy())
    w = (n_r.reindex(cc[use]).to_numpy() / n_cov) / n_c.reindex(cc[use]).to_numpy()          # weight of each control event
    xc = netc.to_numpy()[use]
    m_cell = pd.Series(xc).groupby(cc[use]).transform("mean").to_numpy()
    m_ctrl = float((w * xc).sum())
    xr = net.to_numpy()[keep]
    m_real = float(xr.mean())
    i_r = pd.Series((xr - m_real) / n_cov).groupby(real["date"].values[keep]).sum()
    i_c = pd.Series(w * (xc - m_cell)).groupby(ctrl["date"].values[use]).sum()
    return dict(r_ctrl_m=m_ctrl, t_vs_ctrl_m=_t(m_real - m_ctrl, i_r.sub(i_c, fill_value=0.0)), cover_m=float(keep.mean()))


def cost_col(outcome: str) -> str:
    """The cost column of an outcome. r_a and its scale-out forms r_i / r_j (scaleout.py, D57) share the zone stop's risk."""
    return "cost_a" if outcome in ("r_a", "r_i", "r_j") else "cost_b"


def evaluate(ev: pd.DataFrame, query: str, outcome: str = "r_b", period: str = "discovery") -> dict:
    """Score one hypothesis. r_net is the mean net R per event (every event risks the same $1k); t is that mean over its
    day-clustered standard error; t_vs_ctrl is the same for the difference to the random-level control; $ is the sum over
    events at $1k risk, with the drawdown of the daily sums."""
    a, b = PERIODS[period]
    cost = cost_col(outcome)
    sel = ev[(ev["date"] >= a) & (ev["date"] <= b) & ~ev["pre"] & ev[outcome].notna()]
    sel = sel.query(query) if query else sel
    real, ctrl = sel[sel["ctrl"] == 0], sel[sel["ctrl"] == 1]
    net, netc = real[outcome] - real[cost], ctrl[outcome] - ctrl[cost]
    m, n, s, k = _cl(net, real["date"].values)
    mc, nc, sc, kc = _cl(netc, ctrl["date"].values)
    i_r, i_c = _infl(m, n, s, k), _infl(mc, nc, sc, kc)
    day_usd = (s * 1000).sort_index()
    cum = day_usd.cumsum()
    by_m = net.groupby(real["sym"].values).mean() > 0
    by_y = net.groupby(real["date"].dt.year.values).mean() > 0
    return dict(**matched_control(real, ctrl, net, netc), events=len(real), days=len(s), r_net=m, t=_t(m, i_r), r_ctrl=mc,
                t_vs_ctrl=_t(m - mc, i_r.sub(i_c, fill_value=0.0)) if n and nc else 0.0,
                mkts_pos=f"{int(by_m.sum())}/{len(by_m)}", yrs_pos=f"{int(by_y.sum())}/{len(by_y)}",
                r_2x=float((net - real[cost]).mean()) if n else 0.0,
                usd_1k=float(day_usd.sum()), dd_1k=float((cum - cum.cummax().clip(lower=0)).min()) if len(cum) else 0.0)


def added_edge(ev: pd.DataFrame, query: str, parent_query: str, outcome: str = "r_b", period: str = "discovery") -> dict:
    """What the new layer adds to its parent (design log D6). The parent's events that the layer selects are compared with
    the parent's other events touched in the same half hours of the day (so a layer that only exists from 09:30 is not
    compared with the night). r_rest is the mean net R of those other events; t_vs_rest is the day-clustered t-stat of the
    difference. Reported, not a gate: a layer can clear gate 1 only because its parent array beats random levels."""
    a, b = PERIODS[period]
    cost = cost_col(outcome)
    par = ev[(ev["date"] >= a) & (ev["date"] <= b) & ~ev["pre"] & ev[outcome].notna() & (ev["ctrl"] == 0)].query(parent_query)
    sel = par.index.isin(par.query(query).index)
    if "mod" in par:
        half = par["mod"].to_numpy() // 30
        rest = ~sel & np.isin(half, np.unique(half[sel]))
    else:
        rest = ~sel
    if not sel.any() or not rest.any():
        return {}
    net = par[outcome] - par[cost]
    x, y = net[sel], net[rest]
    mx, nx, sx, kx = _cl(x, par["date"].values[sel])
    my, ny, sy, ky = _cl(y, par["date"].values[rest])
    return dict(r_rest=my, t_vs_rest=_t(mx - my, _infl(mx, nx, sx, kx).sub(_infl(my, ny, sy, ky), fill_value=0.0)))


STACK_GRID = "stack grid: a single stack cannot be pass or keep, the grid's only claim is its stitched held-out result (D46)"
LOW_POWER = "low power: the planted control fails on this table, so the row cannot be pass or keep (D45)"


def gate1(res: dict, n: int) -> tuple[bool, str]:
    """Discovery gate on 2019-22: enough days, positive net of costs and at 2x costs, better than its random-level control
    (and, when the table has touch time and age, than the control matched on time of day and minutes since the array formed),
    positive on at least 2 of 3 markets and 3 of 4 years, and a t-stat at or above the bar for n tries."""
    m, y = (int(x) for x in res["mkts_pos"].split("/")), (int(x) for x in res["yrs_pos"].split("/"))
    m, y = list(m), list(y)
    fails = []
    if res["days"] < MIN_DAYS:
        fails.append(f"days {res['days']} < {MIN_DAYS}")
    if res["r_net"] <= 0:
        fails.append("not positive after costs")
    if res["r_2x"] <= 0:
        fails.append("not positive at 2x costs")
    if res["t_vs_ctrl"] < CTRL_T:
        fails.append(f"not better than random levels (t {res['t_vs_ctrl']:.1f})")
    if res.get("t_vs_ctrl_m") is not None and res["t_vs_ctrl_m"] < CTRL_T:
        fails.append(f"not better than time-matched random levels (t {res['t_vs_ctrl_m']:.1f})")
    if m[0] < min(2, m[1]):
        fails.append(f"markets {res['mkts_pos']}")
    if y[0] < min(3, y[1]):
        fails.append(f"years {res['yrs_pos']}")
    if res["t"] < bar(n):
        fails.append(f"t {res['t']:.2f} < bar {bar(n):.2f}")
    return (not fails), "; ".join(fails)


def gate4(res: dict, r_disc: float | None) -> tuple[bool, str]:
    """A look outside 2019-22 (design section 6, gates 4 and 5; D32): positive R a trade, positive on at least 2 of 3
    markets, and at least half the R a trade the same query made on 2019-22."""
    m = [int(x) for x in res["mkts_pos"].split("/")]
    fails = []
    if res["r_net"] <= 0:
        fails.append("not positive after costs")
    if m[0] < min(2, m[1]):
        fails.append(f"markets {res['mkts_pos']}")
    if r_disc is None:
        fails.append("no 2019-22 row with this query to compare with")
    elif res["r_net"] < 0.5 * r_disc:
        fails.append(f"R {res['r_net']:.3f} is under half the 2019-22 R {r_disc:.3f}")
    return (not fails), "; ".join(fails)


def keep_track(res: dict) -> tuple[bool, str]:
    """Consistent small edge (Mase 2026-12-02 21:51 UTC: "A small edge is worth keeping if it is consistent").
    A result below the counted bar is still KEPT, and carried forward as a candidate, when it is positive after costs and
    at 2x costs, on every market and in every year, beats both controls (random levels, and random levels matched on time),
    has enough days and a plain t-stat of at least KEEP_T. Kept is not proven: it still counts as a try, and only the
    engine run and a holdout look (5 in total) can confirm it."""
    m, y = [int(x) for x in res["mkts_pos"].split("/")], [int(x) for x in res["yrs_pos"].split("/")]
    tm = res.get("t_vs_ctrl_m")
    tm = None if tm in ("", None) else float(tm)
    fails = []
    if res["days"] < MIN_DAYS:
        fails.append("days")
    if res["r_net"] <= 0 or res["r_2x"] <= 0:
        fails.append("costs")
    if m[0] < m[1] or m[1] < 3:
        fails.append("not every market")
    if y[0] < y[1] or y[1] < 4:
        fails.append("not every year")
    if res["t_vs_ctrl"] < CTRL_T:
        fails.append("random levels")
    if tm is None or tm < CTRL_T:
        fails.append("time-matched random levels")
    if res["t"] < KEEP_T:
        fails.append(f"t below {KEEP_T}")
    return (not fails), ", ".join(fails)


def overlap(ev: pd.DataFrame, q1: str, q2: str) -> float:
    """Share of events two hypotheses have in common (Jaccard) on the discovery period: above 0.9 is a near-copy."""
    a, b = PERIODS["discovery"]
    base = ev[(ev["date"] >= a) & (ev["date"] <= b) & (ev["ctrl"] == 0) & ~ev["pre"]]
    s1, s2 = set(base.query(q1).index), set(base.query(q2).index)
    return len(s1 & s2) / max(1, len(s1 | s2))


class Ledger:
    def __init__(self, path: Path = LEDGER):
        self.path = Path(path)
        self.rows = list(csv.DictReader(self.path.open())) if self.path.exists() else []

    @property
    def n(self) -> int:
        """Hypotheses tried so far, counting the starting 100. Holdout and extra-check rows are looks, not new tries."""
        return N_START + sum(r["period"] == "discovery" for r in self.rows)

    @property
    def holdout_looks(self) -> int:
        """Looks at years outside 2019-22. 2016-18 ("extra") counts against the same 5-look limit as 2023-26 (D18)."""
        return sum(r["period"] in ("holdout", "extra") for r in self.rows)

    def retired(self) -> set[str]:
        """Ids of 2019-22 rows whose exact query, exit and table failed a look outside 2019-22 (D40)."""
        dead = {(r["query"], r["outcome"], r.get("table") or "arrays") for r in self.rows if r["period"] != "discovery" and r["verdict"] == "fail"}
        return {r["id"] for r in self.rows if r["period"] == "discovery" and (r["query"], r["outcome"], r.get("table") or "arrays") in dead}

    def discovery_r(self, query: str, outcome: str = "r_b", table: str = "arrays") -> float | None:
        """R a trade the same query, exit and table made on 2019-22, or None if it was never tested there."""
        for r in self.rows:
            if r["period"] == "discovery" and r["query"] == query and r["outcome"] == outcome and (r.get("table") or "arrays") == table:
                return float(r["r_net"])
        return None

    def relabel_looks(self) -> list[str]:
        """Apply gate 4 to looks recorded before D32, from their stored numbers (no new look)."""
        out = []
        for r in self.rows:
            if r["period"] == "discovery":
                continue
            ok, why = gate4(dict(r_net=float(r["r_net"]), mkts_pos=r["mkts_pos"]), self.discovery_r(r["query"], r["outcome"], r.get("table") or "arrays"))
            want = "pass" if ok else "fail"
            if r["verdict"] != want:
                r["verdict"], r["note"] = want, (why + "; relabelled 2026-12-02 (D32)").strip("; ")
                out.append(r["id"])
        self.save()
        return out

    def parent_query(self, parent: str, table: str = "arrays") -> str:
        """The query of a parent id; "H0001/H0006/H0012" (a pooled parent) is any of them. Parents on another table are left out."""
        qs = [r["query"] for r in self.rows if r["period"] == "discovery" and r["id"] in str(parent).split("/")
              and (r.get("table") or "arrays") == table]
        return " or ".join(f"({q})" for q in qs)

    def near_copy(self, ev: pd.DataFrame, query: str, table: str = "arrays", outcome: str = "r_b") -> str | None:
        """Only rows scored on the same event table can be copies: row numbers mean nothing across tables (D14). The
        same events with the other plain trade (zone stop r_a against fixed stop r_b) are a different idea (D22).
        D53 (speed only, same answer): the new query's events are found once, and an old row whose stored event count
        is under half or over twice the new one is not compared (two sets that share over 90% differ in size by under
        10%; the wide margin covers the few events the stored count leaves out for a missing outcome)."""
        a, b = PERIODS["discovery"]
        base = ev[(ev["date"] >= a) & (ev["date"] <= b) & (ev["ctrl"] == 0) & ~ev["pre"]]
        s2 = set(base.query(query).index)
        for r in self.rows:
            if not (r["period"] == "discovery" and (r.get("table") or "arrays") == table and (r.get("outcome") or "r_b") == outcome):
                continue
            if r["query"] == query:
                return r["id"]
            n1 = int(float(r.get("events") or 0))
            if n1 and s2 and not (0.5 * len(s2) <= n1 <= 2 * len(s2) + 10):
                continue
            s1 = set(base.query(r["query"]).index)
            if len(s1 & s2) / max(1, len(s1 | s2)) > 0.9:
                return r["id"]
        return None

    def test(self, ev: pd.DataFrame, hyp: dict, cycle: int, stage: int, period: str = "discovery", check_copy: bool = True,
             table: str = "arrays", low_power: bool | str = False) -> dict:
        """Test one hypothesis and write it down, pass or fail. `hyp`: name, source, query, optional outcome / parent / note.
        `low_power` (D45): the batch's table failed the planted control, so a row is counted but can never be pass or keep."""
        if period in ("holdout", "extra") and self.holdout_looks >= HOLDOUT_LOOKS:
            raise RuntimeError("holdout budget spent: ask Mase")
        if period == "discovery" and check_copy:
            dup = self.near_copy(ev, hyp["query"], table, hyp.get("outcome", "r_b"))
            if dup:
                raise ValueError(f"near-copy of {dup}")
        n = self.n + (1 if period == "discovery" else 0)
        res = evaluate(ev, hyp["query"], hyp.get("outcome", "r_b"), period)
        # D34: a batch on a derived table may give the parent's query itself, when the parent id sits on another table
        pq = hyp.get("parent_query") or self.parent_query(hyp.get("parent", ""), table)
        if pq and pq != hyp["query"]:
            res.update(added_edge(ev, hyp["query"], pq, hyp.get("outcome", "r_b"), period))
        ok, why = gate1(res, n) if period == "discovery" else gate4(res, self.discovery_r(hyp["query"], hyp.get("outcome", "r_b"), table))
        keep = period == "discovery" and not ok and keep_track(res)[0]
        if keep:
            why = "kept as a consistent small edge; " + why
        if low_power:
            if ok or keep:
                why = "would be " + ("pass" if ok else "keep") + " on a table that can prove something; " + why
            ok, keep, why = False, False, ((low_power if isinstance(low_power, str) else LOW_POWER) + "; " + why).strip("; ")
        row = dict(id=f"H{len(self.rows) + 1:04d}", date=dt.date.today().isoformat(), cycle=cycle, stage=stage,
                   parent=hyp.get("parent", ""), name=hyp["name"], source=hyp.get("source", ""), query=hyp["query"],
                   outcome=hyp.get("outcome", "r_b"), period=period, bar=round(bar(n), 2), n_at_test=n,
                   ict_agree=hyp.get("ict_agree", ""), table=table, verdict="pass" if ok else ("keep" if keep else "fail"), note=why or hyp.get("note", ""))
        row.update({k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items()})
        self.rows.append(row)
        self.save()
        return row

    def relabel(self) -> list[str]:
        """Apply the keep track to rows tested before it existed, from their stored numbers (no new test, no new count)."""
        out = []
        for r in self.rows:
            if r["period"] != "discovery" or r["verdict"] != "fail":
                continue
            res = dict(days=int(r["days"]), r_net=float(r["r_net"]), r_2x=float(r["r_2x"]), mkts_pos=r["mkts_pos"], yrs_pos=r["yrs_pos"],
                       t_vs_ctrl=float(r["t_vs_ctrl"]), t_vs_ctrl_m=r.get("t_vs_ctrl_m"), t=float(r["t"]))
            if keep_track(res)[0]:
                r["verdict"], r["note"] = "keep", "kept as a consistent small edge (relabelled 2026-12-02); " + r["note"]
                out.append(r["id"])
        self.save()
        return out

    def backfill_rest(self, ev: pd.DataFrame) -> list[str]:
        """Fill r_rest / t_vs_rest for discovery rows tested before the columns existed (design log D12). A second number on
        a row that is already counted: no new test, no new count, verdicts untouched."""
        out = []
        for r in self.rows:
            pq = self.parent_query(r.get("parent", ""))
            if (r.get("table") or "arrays") != "arrays" or r["period"] != "discovery" or r.get("t_vs_rest") not in ("", None) or not pq or pq == r["query"]:
                continue
            res = added_edge(ev, r["query"], pq, r["outcome"])
            if res:
                r.update({k: round(v, 4) for k, v in res.items()})
                out.append(r["id"])
        self.save()
        return out

    def save(self):
        with self.path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(self.rows)


def plant(ev: pd.DataFrame, edge: float = 0.05, share: float = 0.10, outcome: str = "r_b", seed: int = 11) -> pd.Series:
    """Control: a fake layer on `share` of the events that is right `edge` more often than the rest. The gates must find it."""
    rng = np.random.default_rng(seed)
    win = (ev[outcome] > 0).to_numpy()
    p = win.mean()
    q = min(0.99, p + edge)
    pw, pl = share * q / max(p, 1e-9), share * (1 - q) / max(1 - p, 1e-9)
    return pd.Series(rng.random(len(ev)) < np.where(win, pw, pl), index=ev.index)
