"""Improvement loop: the stack grid (D46; docs/plan_stack_grid_2026-12-03.md; Mase approved 2026-12-03 00:35 UTC).
Every full stack (PD array x entry x exit x time x bias) is scored in ONE pass on table `stack` (stack.py), with no
stack waiting for a smaller one to win. Everything below is fixed in the batch file before any score.

    python3 runs/loop/grid.py --write-batch runs/loop/batches/c25_stack_grid.json   # the slot list as a batch (no data read)
    python3 runs/loop/grid.py --control runs/loop/batches/c25_stack_grid.json       # gate 0 for the grid
    python3 runs/loop/grid.py runs/loop/batches/c25_stack_grid.json                 # ledger rows, stitch, luck check

- Slots (SLOTS): every combination is one stack and one counted ledger row. Rows with `tgt_before` = 1 are never used.
- Pick, fixed first: rank stacks by the day-clustered t of net R a trade (gates._t) on the training years, among stacks
  with trades on at least MIN_TRAIN_DAYS training days AND a training net mean above zero; take the top TOP_K, equal
  weight. A fold in which no stack made money in training stays flat (zero) in its held-out year.
- Folds: leave one year out of 2019-22. Pick on three years, score the picked stacks on the fourth, rotate. The four
  held-out pieces stitched together are the grid's only claim.
- Luck check, the test of the claim "net profit" (p_net): one coin per CALENDAR date multiplies that date's net R by
  +1 or -1 for every stack and all three markets (ES, NQ and YM on one date are nearly one bet). Stack membership never
  changes. The whole pick-and-stitch is rerun N_PERM times; p_net = share of runs whose stitched total is at least the
  real one.
- Second reported line (p_side), not part of the pass rule: the same with each date's trades swapped for their mirrored
  trades (same fill, opposite side, same stop distance and R target, same costs) by one coin per calendar date. Its
  worlds lose the costs, so it only says whether the side an array gives carries information.
  (Shuffling whole days inside a year with one order for every stack changes no total and tests nothing.)
- Pass rule: stitched total positive after costs AND at twice the costs, at least 3 of 4 held-out years positive,
  p_net under 0.05. If no stack is picked in at least 3 of the 4 folds the result is called unstable whatever the total.
- The candidate for a look is the thing the stitch tested: the equal-weight top TOP_K picked by the same rule on all
  of 2019-22 (MIN_ALL_DAYS days), traded as one strategy; the five are listed. A look is asked for only if the pass
  rule is met, at most one, and it is Mase's to approve. A candidate sharing more than 90% of its trades with the
  retired H0080 or H0188 gets no 2016-18 look (2023-26 only, with the D27 note that the 0.20% stop sits on
  back-adjusted prices).
- No second grid: if this one does not pass, the stacking idea is recorded as tested and closed.
- A single stack can never be pass or keep (gates.STACK_GRID). The stitched result is judged by its own p-value, not by
  the counted bar, and is reported in the stage note and the result file, not as a ledger row.
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gates as G  # noqa: E402

FOLDER = Path("/mnt/project-files/mentorship/loop/stack")
YEARS = (2019, 2020, 2021, 2022)
TOP_K, MIN_TRAIN_DAYS, MIN_ALL_DAYS, N_PERM, SEED = 5, 150, 200, 500, 20261203
PLANT = ("fvg 5m", "ce", "pd", "am", "draw", 0.15)             # the control's planted stack and its edge in R a trade
CTX = ["dow", "b_draw", "pd20_disc", "swept"]
SLOTS = {
    "array": {"any 5m": "tf == '5m'", "any 15m": "tf == '15m'",
              "fvg 5m": "type == 'fvg' and tf == '5m'", "fvg 15m": "type == 'fvg' and tf == '15m'",
              "ob 5m": "type == 'ob' and tf == '5m'", "ob 15m": "type == 'ob' and tf == '15m'",
              "brk 5m": "type in ['breaker', 'ifvg'] and tf == '5m'", "brk 15m": "type in ['breaker', 'ifvg'] and tf == '15m'"},
    "entry": {"tap": "ent == 'tap'", "ce": "ent == 'ce'", "ote": "ent == 'ote'"},
    "exit": {"2r": "ex == '2r'", "pd": "ex == 'pd'", "sw": "ex == 'sw'"},
    "time": {"any": "", "am": "session == 'am'", "am tue-thu": "session == 'am' and dow in [1, 2, 3]"},
    "bias": {"none": "", "draw": "b_draw == 1", "disc": "pd20_disc == 1", "swept": "swept == 1"},
}
SOURCE = ("ICT stack (Mase 2026-12-03 00:25 UTC: layers stacked together, not one at a time): PD array (fair value gap / "
          "order block / breaker or inversion gap) x entry (tap / consequent encroachment / OTE 61.8-78.6%) x exit (2R / "
          "previous day's high or low / the swing the leg came from) x time (any / New York AM / AM Tuesday-Thursday) x "
          "bias (none / daily draw agrees / discount of the 20-day range / previous day's low swept first)")


def stacks() -> list[dict]:
    out = []
    for combo in itertools.product(*(s.items() for s in SLOTS.values())):
        q = " and ".join(["tgt_before == 0"] + [c[1] for c in combo if c[1]])
        out.append(dict(name="STACK " + " | ".join(c[0] for c in combo), source=SOURCE, parent="", query=q, outcome="r_a"))
    return out


def load(period=("2019-01-01", "2022-12-31")) -> pd.DataFrame:
    """Rows of the period with the context columns the slots read; real and mirrored rows stay next to each other."""
    parts = []
    for s in ("ES", "NQ", "YM"):
        ev = pd.read_parquet(FOLDER / f"events_{s}.parquet")
        ctx = pd.read_parquet(FOLDER / f"ctx_{s}.parquet", columns=CTX)
        assert len(ev) == len(ctx), f"{s}: context table is out of step, rerun enrich.py"
        ev = pd.concat([ev, ctx], axis=1)
        parts.append(ev[(ev["date"] >= period[0]) & (ev["date"] <= period[1])])
    ev = pd.concat(parts, ignore_index=True)
    ev["year"] = ev["date"].dt.year
    return ev


def day_tables(ev: pd.DataFrame, hyps: list[dict], plant=None):
    """Per stack and market-day: net R of the real trades, of their mirrored trades, the costs, and the trade count.
    Membership is the REAL row's; its mirrored row is the next row of the table (checked)."""
    real = np.flatnonzero((ev["ctrl"] == 0).to_numpy())
    assert (ev["ctrl"].to_numpy()[real + 1] == 1).all() and (ev["zid"].to_numpy()[real + 1] == ev["zid"].to_numpy()[real]).all() \
        and (ev["ent"].to_numpy()[real + 1] == ev["ent"].to_numpy()[real]).all(), "real and mirrored rows are not paired"
    net = (ev["r_a"] - ev["cost_a"]).to_numpy()
    r = ev.iloc[real].reset_index(drop=True)
    net_r, net_m, cost = net[real], net[real + 1], r["cost_a"].to_numpy()
    if plant:                                                   # control only: an edge added to one stack's real trades
        net_r = net_r + plant[1] * r.eval(plant[0]).to_numpy()
    md_key = r["sym"].astype(str) + r["date"].dt.strftime("%Y%m%d")
    md, md_names = pd.factorize(md_key)
    dates = pd.to_datetime(pd.Series(md_names).str[2:]).to_numpy()
    n_md = len(md_names)
    S_r, S_m, K, Cn = (np.zeros((len(hyps), n_md)) for _ in range(4))
    for i, h in enumerate(hyps):
        m = r.eval(h["query"]).to_numpy()
        S_r[i] = np.bincount(md[m], net_r[m], n_md)
        S_m[i] = np.bincount(md[m], net_m[m], n_md)
        K[i] = np.bincount(md[m], cost[m], n_md)
        Cn[i] = np.bincount(md[m], minlength=n_md)
    return S_r, S_m, K, Cn, dates


def by_date(X: np.ndarray, dates: np.ndarray):
    """Market-day columns summed to calendar days (the cluster of every t-stat)."""
    u, inv = np.unique(dates, return_inverse=True)
    out = np.zeros((X.shape[0], len(u)))
    np.add.at(out.T, inv, X.T)
    return out, u


def t_stats(s: np.ndarray, k: np.ndarray):
    """Day-clustered t of the mean net R a trade for every stack (rows), over the given days (columns); and its days."""
    n = k.sum(1)
    m = np.divide(s.sum(1), n, out=np.zeros(len(n)), where=n > 0)
    infl = np.divide(s - m[:, None] * k, n[:, None], out=np.zeros_like(s), where=n[:, None] > 0)
    se = np.sqrt((infl ** 2).sum(1))
    return np.divide(m, se, out=np.zeros(len(n)), where=se > 0), (k > 0).sum(1)


def pick(s: np.ndarray, k: np.ndarray, min_days: int, top: int = TOP_K) -> np.ndarray:
    t, days = t_stats(s, k)
    t = np.where((days >= min_days) & (s.sum(1) > 0), t, -np.inf)
    order = np.argsort(-t, kind="stable")[:top]
    return order[np.isfinite(t[order])]


def stitch(s: np.ndarray, k: np.ndarray, years: np.ndarray):
    """Leave one year out: (stitched daily R of the equal-weight picks, {year: picked stack indices})."""
    out, picks = np.zeros(s.shape[1]), {}
    for y in YEARS:
        test = years == y
        p = pick(s[:, ~test], k[:, ~test], MIN_TRAIN_DAYS)
        picks[y] = p
        if len(p):
            out[test] = s[p][:, test].mean(0)
    return out, picks


def run_grid(S_r, S_m, K, Cn, dates, n_perm: int = N_PERM, seed: int = SEED) -> dict:
    s, u = by_date(S_r, dates)
    k, _ = by_date(Cn, dates)
    c, _ = by_date(K, dates)
    years = pd.DatetimeIndex(u).year.to_numpy()
    daily, picks = stitch(s, k, years)
    total = float(daily.sum())
    twice = float(sum((s[p] - c[p])[:, years == y].mean(0).sum() for y, p in picks.items() if len(p)))
    by_year = {int(y): float(daily[years == y].sum()) for y in YEARS}
    trades = {int(y): int(k[p][:, years == y].sum()) for y, p in picks.items()}
    se = float(daily.std(ddof=1) * np.sqrt(len(daily)))
    cum = np.cumsum(daily)
    sm, _ = by_date(S_m, dates)
    rng, null, side = np.random.default_rng(seed), [], []
    for _ in range(n_perm):
        sign = np.where(rng.random(s.shape[1]) < 0.5, -1.0, 1.0)
        null.append(float(stitch(s * sign[None, :], k, years)[0].sum()))
        flip = rng.random(s.shape[1]) < 0.5
        side.append(float(stitch(np.where(flip[None, :], sm, s), k, years)[0].sum()))
    null, side = np.array(null), np.array(side)
    p = float((1 + (null >= total).sum()) / (n_perm + 1)) if n_perm else float("nan")
    p_side = float((1 + (side >= total).sum()) / (n_perm + 1)) if n_perm else float("nan")
    counts = pd.Series(np.concatenate([v for v in picks.values()])).value_counts() if any(len(v) for v in picks.values()) else pd.Series(dtype=int)
    stable = bool(len(counts) and counts.iloc[0] >= 3)
    first = pick(s, k, MIN_ALL_DAYS)
    ok = total > 0 and twice > 0 and sum(v > 0 for v in by_year.values()) >= 3 and p < 0.05
    return dict(total_r=total, total_r_2x=twice, t=total / se if se > 0 else 0.0, by_year=by_year, trades=trades,
                usd_1k=total * 1000, dd_1k=float((cum - np.maximum.accumulate(np.maximum(cum, 0))).min()) * 1000,
                p=p, p_net=p, p_side=p_side, null_mean=float(null.mean()) if n_perm else None, null_q95=float(np.quantile(null, 0.95)) if n_perm else None,
                picks={int(y): [int(i) for i in v] for y, v in picks.items()}, stable=stable,
                look_candidate=[int(i) for i in first], passed=bool(ok and stable), positive_but_unstable=bool(ok and not stable))


SMALL = ("any 5m", "tap", "2r", "am", "none")                   # reported only: could a small edge on a broad stack pass?


def control(ev, tabs, hyps) -> dict:
    """Gate 0 for the grid, on p_net. Planted: PLANT[5] R a trade added to one named stack's own trades (and so to every
    larger stack that holds them) must be found (p_net under 0.05, stitched total positive). Null: one world with every
    calendar date's net R sign-flipped by coin, scored as if it were real, must not pass. Also printed, not a gate:
    whether +0.05 and +0.08 R planted on the broad stack SMALL would be found."""
    S_r, S_m, K, Cn, dates = tabs
    query = lambda names: next(h["query"] for h in hyps if h["name"] == "STACK " + " | ".join(names))   # noqa: E731
    planted = run_grid(*day_tables(ev, hyps, plant=(query(PLANT[:5]), PLANT[5])), n_perm=200)
    small = {}
    for edge in (0.05, 0.08):
        r = run_grid(*day_tables(ev, hyps, plant=(query(SMALL), edge)), n_perm=200)
        small[f"small_{edge}_found"] = bool(r["passed"])
    u, inv = np.unique(dates, return_inverse=True)
    sign = np.where(np.random.default_rng(SEED + 1).random(len(u)) < 0.5, -1.0, 1.0)[inv]
    fake = run_grid(S_r * sign[None, :], S_m, K, Cn, dates, n_perm=200)
    found = bool(planted["p_net"] < 0.05 and planted["total_r"] > 0)
    flat = not (fake["passed"] or fake["positive_but_unstable"])
    return dict(planted_found=found, planted_p=planted["p_net"], null_flat=flat, null_p=fake["p_net"], **small, ok=bool(found and flat))


def main(argv: list[str]) -> None:
    if argv[0] == "--write-batch":
        Path(argv[1]).write_text(json.dumps(dict(
            cycle=25, stage=2, table="stack", written="2026-12-03, before any stack was scored",
            grid=dict(slots=SLOTS, top_k=TOP_K, min_train_days=MIN_TRAIN_DAYS, min_all_days=MIN_ALL_DAYS, n_perm=N_PERM,
                      seed=SEED, folds="leave one year out of 2019-2022", plant=list(PLANT)),
            pass_rule=__doc__.split("\n\n", 2)[2].strip(), hypotheses=stacks()), indent=1))
        print(len(stacks()), "stacks written")
        return
    ctl_only = argv[0] == "--control"
    path = argv[-1]
    import cycle as C  # noqa: E402
    if not C.committed(path):
        sys.exit(f"{path} is not committed and pushed as it stands")
    batch = json.loads(Path(path).read_text())
    hyps = batch["hypotheses"]
    assert [h["query"] for h in hyps] == [h["query"] for h in stacks()], "the batch file is not this code's slot list"
    ev = load()
    tabs = day_tables(ev, hyps)
    ctl = control(ev, tabs, hyps)
    print("grid controls:", ctl, flush=True)
    if ctl_only:
        return
    if not ctl["ok"]:
        sys.exit("a grid control failed: nothing is scored")
    led = G.Ledger()
    n0 = len(led.rows)
    done = {r["name"] for r in led.rows if int(r["cycle"]) == batch["cycle"]}
    for h in hyps:
        if h["name"] not in done:
            led.test(ev, h, cycle=batch["cycle"], stage=batch["stage"], table="stack", check_copy=False, low_power=G.STACK_GRID)
    res = run_grid(*tabs)
    res["controls"] = ctl
    res["pick_names"] = {y: [hyps[i]["name"] for i in v] for y, v in res["picks"].items()}
    res["look_candidate_names"] = [hyps[i]["name"] for i in res["look_candidate"]]
    res["ledger_rows"] = [led.rows[n0]["id"], led.rows[-1]["id"]] if len(led.rows) > n0 else []
    out = Path(path).resolve().parents[1] / "results" / (Path(path).stem + "_result.json")   # not in batches/: the audit reads every c*.json there
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    print(f"N = {led.n}, bar = {G.bar(led.n):.2f}; grid {'PASSED' if res['passed'] else 'did not pass'}")


if __name__ == "__main__":
    main(sys.argv[1:])
