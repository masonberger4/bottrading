"""Improvement loop: run one cycle's batch of hypotheses (docs/improvement_loop_design_2026-12-02.md, section 5).

    python3 runs/loop/cycle.py runs/loop/batches/c02_stage2.json

The batch file is written and committed BEFORE it is run: {"cycle": 2, "stage": 2, "load_tf": ["15m"], "hypotheses": [
{"name", "source", "query", "parent", optional "outcome"}]}. At most 20 hypotheses a cycle. Every one goes through
Ledger.test, which counts it, sets the bar from the count, refuses near-copies and writes it down pass or fail.
The controls (gate 0) run first on the loaded rows; a failed control stops the cycle before anything is tested.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gates as G  # noqa: E402
from stage1 import EVENTS, controls  # noqa: E402

MAX_BATCH = 20
NEEDS_FLOOR = 0.10                 # D23: no layer has added more than about 0.06 R, so a base losing over 0.10 R is not layered


def load_events(tfs=None, syms=("ES", "NQ", "YM"), folder: Path = EVENTS) -> pd.DataFrame:
    """Event rows joined side by side with their context columns (enrich.py), optionally only some timeframes."""
    parts = []
    for s in syms:
        ev = pd.read_parquet(folder / f"events_{s}.parquet")
        ctx = pd.read_parquet(folder / f"ctx_{s}.parquet")
        assert len(ev) == len(ctx), f"{s}: context table is out of step with the event table, rerun enrich.py"
        ev = pd.concat([ev, ctx], axis=1)
        if (folder / f"exits_{s}.parquet").exists():        # D57: extra exit outcomes written next to a table (scaleout.py)
            ex = pd.read_parquet(folder / f"exits_{s}.parquet")
            assert len(ex) == len(ev), f"{s}: exits table is out of step with the event table, rerun scaleout.py"
            ev = pd.concat([ev, ex], axis=1)
        parts.append(ev[ev["tf"].isin(tfs)] if tfs else ev)
    ev = pd.concat(parts, ignore_index=True)
    ev["year"] = ev["date"].dt.year
    return ev


def committed(path: str) -> bool:
    """True when the file is in git, has no uncommitted change, and its last commit is on a remote branch (pushed)."""
    import subprocess
    p = Path(path).resolve()
    git = lambda *a: subprocess.run(["git", "-C", str(p.parent), *a], capture_output=True, text=True)   # noqa: E731
    if git("ls-files", "--error-unmatch", p.name).returncode != 0 or git("status", "--porcelain", "--", p.name).stdout.strip():
        return False
    # D50: the commit that last changed the batch must already be PUSHED. Two commits made seconds apart prove no order;
    # the push leaves a time on the remote that the runner does not write.
    sha = git("log", "-1", "--format=%H", "--", p.name).stdout.strip()
    return bool(sha) and bool(git("branch", "-r", "--contains", sha).stdout.strip())


def run(batch_path: str, ledger: Path = G.LEDGER) -> list[dict]:
    if ledger == G.LEDGER and not committed(batch_path):   # D20: the batch is fixed in git before anything is scored
        sys.exit(f"{batch_path} is not committed and pushed as it stands (runs/ is ignored: git add -f it, commit, PUSH), then run again")
    batch = json.loads(Path(batch_path).read_text())
    hyps = batch["hypotheses"]
    if len(hyps) > MAX_BATCH:
        sys.exit(f"{len(hyps)} hypotheses: the limit is {MAX_BATCH} a cycle")
    table = batch.get("table", "arrays")                    # "sweeps" = the sweep-as-event table (sweeps.py), design log D14
    ev = load_events(batch.get("load_tf"), folder=EVENTS if table == "arrays" else EVENTS.parent / table)
    if batch.get("choose") == "D88":                        # D91: a pooled row of the D88 choosing period (2010-09..2013 plus 2019-22)
        import fut_hist as FH
        assert FH.in_choose(ev["date"]).all(), "a D88 batch needs a table with rows of the choose years only"
        G.PERIODS["discovery"] = G.CHOOSE_D88
    led = G.Ledger(ledger)
    n_before = len(led.rows)
    share = batch.get("plant_share", 0.10)                  # a small table can only find the planted edge on a larger share (D15)
    ctl = controls(ev, led.n, share)
    ctl["plant_share"] = share
    print("controls:", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in ctl.items()})
    low = bool(batch.get("low_power"))                      # D45: Mase allowed a labelled low-power run; random control still has to pass
    if low and ctl["random_flat"] and not ctl["planted_found"]:
        print("low power batch: the planted control fails, rows are counted but can only end as fail (small or nothing)")
        ctl["ok"] = True
    elif low:
        sys.exit("a batch labelled low_power is only for a table whose planted control fails and whose random control passes")
    if not ctl["ok"]:
        sys.exit("a control failed: stop and fix before testing anything (stop rule 5)")
    rows, by_name = [], {}
    for hyp in hyps:
        base = by_name.get(hyp.get("needs"))                # D16: a layer written as depending on a base in the same batch
        if hyp.get("needs") and (base is None or base["r_net"] <= 0 and (base["t_vs_ctrl"] < G.CTRL_T or base["r_net"] < -NEEDS_FLOOR)):
            hyp["skipped"] = f"base '{hyp['needs']}' " + ("was not run" if base is None else "loses and does not beat random levels, or loses more than a layer can add")
            print(f"skipped {hyp['name']}: {hyp['skipped']}")
            Path(batch_path).write_text(json.dumps(batch, indent=1))
            continue
        gone = led.retired() & set(str(hyp.get("parent", "")).split("/"))
        if gone:                                            # D40: no new layers on a result that failed out of sample
            hyp["skipped"] = f"parent {'/'.join(sorted(gone))} failed its look outside 2019-22 and is retired"
            print(f"skipped {hyp['name']}: {hyp['skipped']}")
            Path(batch_path).write_text(json.dumps(batch, indent=1))
            continue
        done = [r for r in led.rows if r["period"] == "discovery" and str(r["cycle"]) == str(batch["cycle"]) and r["name"] == hyp["name"]
                and r["query"] == hyp["query"] and (r.get("table") or "arrays") == table]
        if done:                                            # D53: this batch was interrupted after writing this row; it is not scored twice
            r = done[0]
            by_name[hyp["name"]] = {**r, **{k: float(r[k]) for k in ("r_net", "t_vs_ctrl") if r.get(k) not in ("", None)}}
            print(f"already in the ledger from an interrupted run of this batch: {r['id']} {r['name']}")
            continue
        if hyp.get("skipped"):                              # D53: skipped by rule in the interrupted run, the reason is in the batch file
            print(f"skipped {hyp['name']}: {hyp['skipped']}")
            continue
        try:
            row = led.test(ev, hyp, cycle=batch["cycle"], stage=batch["stage"], table=table, low_power=low)
        except ValueError as err:                           # a near-copy: not run, not counted
            print(f"skipped {hyp['name']}: {err}")
            hyp["skipped"] = str(err)                       # noted in the batch file so the audit can see it was not lost
            Path(batch_path).write_text(json.dumps(batch, indent=1))
            continue
        rows.append(row)
        by_name[hyp["name"]] = row
        print(f"{row['id']} {row['name']:<34} ev {row['events']:>6} days {row['days']:>5} R {row['r_net']:+.3f} t {row['t']:+.2f} "
              f"vs random {row['t_vs_ctrl']:+.2f} vs matched {row.get('t_vs_ctrl_m', float('nan')):+.2f} vs rest of parent {row.get('t_vs_rest', float('nan')):+.2f} mk {row['mkts_pos']} "
              f"yr {row['yrs_pos']} 2x {row['r_2x']:+.3f} ${row['usd_1k']:,.0f} dd ${row['dd_1k']:,.0f} {row['verdict']}")
    n_after = len(G.Ledger(ledger).rows)
    bad = [r["id"] for r in rows if not r["events"] or r["r_net"] != r["r_net"] or r["t"] != r["t"]]
    health = dict(controls_ok=ctl["ok"], run=len(rows), skipped=len(hyps) - len(rows), written=n_after == n_before + len(rows),
                  empty_or_nan=bad, ok=bool(ctl["ok"] and n_after == n_before + len(rows) and not bad))
    print("health:", health)
    print(f"N = {led.n}, bar = {G.bar(led.n):.2f}, passes this cycle: {sum(r['verdict'] == 'pass' for r in rows)}, "
          f"kept as consistent small edges: {[r['id'] for r in rows if r['verdict'] == 'keep']}")
    return rows


def status(ledger: Path = G.LEDGER) -> dict:
    """Where the loop stands against its stop rules (design section 9), from the ledger alone."""
    led = G.Ledger(ledger)
    disc = [r for r in led.rows if r["period"] == "discovery"]
    cycles = sorted({int(r["cycle"]) for r in disc})
    passed = {int(r["cycle"]) for r in disc if r["verdict"] == "pass"}
    dry = 0
    for c in reversed(cycles):
        if c in passed:
            break
        dry += 1
    out = dict(n=led.n, bar=round(G.bar(led.n + 1), 2), last_cycle=cycles[-1] if cycles else 0, cycles_without_a_pass=dry,
               gate1_passes=len(passed and [r for r in disc if r["verdict"] == "pass"]), holdout_looks=led.holdout_looks,
               kept=[r["id"] for r in disc if r["verdict"] == "keep"])
    stops, noted = [], []          # Mase 2026-12-02 21:48 UTC: keep running until a usage limit, so these two are only noted
    if dry >= 6:
        noted.append("6 cycles in a row with no gate 1 pass")
    if led.n >= 600:
        noted.append("N reached 600")
    out["noted"] = "; ".join(noted)
    if led.holdout_looks >= G.HOLDOUT_LOOKS:
        stops.append("holdout budget spent")
    out["stop"] = "; ".join(stops)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "--status":
        print(json.dumps(status(), indent=1))
    else:
        run(sys.argv[1])
