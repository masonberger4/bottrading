"""Improvement loop: independent audit of the ledger after a cycle (design log D7).

    python3 runs/loop/audit.py                 # checks from the ledger, the batch files and git alone (seconds)
    python3 runs/loop/audit.py --recompute 8   # also re-scores the last 8 rows from the event tables (about a minute)

It only reads. Re-scoring an old row is not a new try: the same query on the same period, compared with what was stored.
Checks: ids in order with no gap; the count at each test is 100 + its position (never reset or lowered); the stored bar
is the bar for that count; no query tested twice; every hypothesis of every batch file is in the ledger under that
cycle, and no cycle has rows without a batch file (cycle 1 is stage1.py); each batch file was committed before the
ledger rows of its cycle; each verdict follows from the stored numbers; holdout looks within the limit; the context
tables are in step with the event tables and older than no event table.
Exit code 1 if anything is wrong.
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gates as G  # noqa: E402

TOL = 2e-4            # stored numbers are rounded to 4 places


def _git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(HERE), *args], capture_output=True, text=True).stdout.strip()


def _first_commit(path: Path, pattern: str | None = None) -> int | None:
    """Unix time of the first commit that added the file (or, with a pattern, that added a line matching it)."""
    args = ["log", "--format=%ct", "--reverse"] + (["-S", pattern] if pattern else ["--diff-filter=A"]) + ["--", str(path)]
    out = _git(*args).split()
    if not out and not pattern:       # D38: a file renamed inside a merge commit has no "added" commit; use the first commit that touched this path
        out = _git("log", "--format=%ct", "--reverse", "-m", "--first-parent", "--", str(path)).split()
    return int(out[0]) if out else None


def check_ledger(rows: list[dict], batches: dict[int, dict], use_git: bool = True, ledger: Path = G.LEDGER) -> list[str]:
    bad = []
    disc = 0
    seen = {}
    for i, r in enumerate(rows, 1):
        if r["id"] != f"H{i:04d}":
            bad.append(f"{r['id']}: id out of order at row {i}")
        if r["period"] != "discovery":
            continue
        disc += 1
        if int(r["n_at_test"]) != G.N_START + disc:
            bad.append(f"{r['id']}: count {r['n_at_test']} should be {G.N_START + disc}")
        if abs(float(r["bar"]) - round(G.bar(G.N_START + disc), 2)) > 1e-9:
            bad.append(f"{r['id']}: bar {r['bar']} is not the bar for its count")
        key = (r.get("table") or "arrays", r.get("outcome") or "r_b", r["query"])
        if key in seen:
            bad.append(f"{r['id']}: same query as {seen[key]}")
        seen[key] = r["id"]
        res = dict(days=int(r["days"]), r_net=float(r["r_net"]), r_2x=float(r["r_2x"]), mkts_pos=r["mkts_pos"], yrs_pos=r["yrs_pos"],
                   t_vs_ctrl=float(r["t_vs_ctrl"]), t=float(r["t"]))
        if r.get("t_vs_ctrl_m") not in ("", None):
            res["t_vs_ctrl_m"] = float(r["t_vs_ctrl_m"])
        ok = G.gate1(res, int(r["n_at_test"]))[0]
        keep = not ok and hasattr(G, "keep_track") and G.keep_track({**res, "t_vs_ctrl_m": r.get("t_vs_ctrl_m")})[0]
        if str(r.get("note", "")).startswith(("low power", "stack grid")):      # D45 / D46: counted, but never pass or keep
            ok = keep = False
        want = "pass" if ok else ("keep" if keep else "fail")
        if want != r["verdict"]:
            bad.append(f"{r['id']}: verdict {r['verdict']} but its stored numbers give {want}")
    if sum(r["period"] in ("holdout", "extra") for r in rows) > G.HOLDOUT_LOOKS:
        bad.append("more holdout looks than the limit")
    for r in rows:
        if r["period"] != "discovery" and hasattr(G, "gate4"):
            disc = next((float(q["r_net"]) for q in rows if q["period"] == "discovery" and q["query"] == r["query"] and q["outcome"] == r["outcome"]
                         and (q.get("table") or "arrays") == (r.get("table") or "arrays")), None)
            want = "pass" if G.gate4(dict(r_net=float(r["r_net"]), mkts_pos=r["mkts_pos"]), disc)[0] else "fail"
            if want != r["verdict"]:
                bad.append(f"{r['id']}: look verdict {r['verdict']} but gate 4 on its stored numbers gives {want}")
    tested = {r["query"] for r in rows if r["period"] == "discovery"}
    for r in rows:
        if r["period"] != "discovery" and r["query"] not in tested:
            bad.append(f"{r['id']}: a look outside 2019-22 with a query that was never tested on 2019-22")
    cycles = {int(r["cycle"]) for r in rows}
    for c in sorted(cycles - set(batches) - {1}):
        bad.append(f"cycle {c}: ledger rows but no batch file")
    for c, b in sorted(batches.items()):
        led = {r["name"]: r for r in rows if int(r["cycle"]) == c and r["period"] == "discovery"}   # looks outside 2019-22 are not batch items
        names = [h["name"] for h in b["hypotheses"]]
        if not led:
            continue                                                  # written, not run yet
        for h in b["hypotheses"]:
            if h.get("skipped"):
                continue                                              # a near-copy the ledger refused, noted by cycle.py
            if h["name"] not in led:
                bad.append(f"cycle {c}: '{h['name']}' is in the batch but not in the ledger (a near-copy skip must be noted)")
            elif led[h["name"]]["query"] != h["query"]:
                bad.append(f"cycle {c}: '{h['name']}' was run with a different query than the batch file has")
        for n in set(led) - set(names):
            bad.append(f"cycle {c}: '{n}' is in the ledger but not in the batch file")
        if use_git:
            t_batch = _first_commit(b["_path"])
            # D39: a batch renamed or renumbered in a merge keeps its text, so date it by when its hypotheses first
            # appeared in any batch file (the latest of them), whatever the file was called then
            seen_at = [_first_commit(b["_path"].parent, json.dumps(h["name"])[1:-1]) for h in b["hypotheses"]]
            if seen_at and all(seen_at):
                t_batch = max(seen_at)
            t_rows = _first_commit(ledger, next(r["id"] for r in rows if int(r["cycle"]) == c) + ",")
            if t_batch is None:
                bad.append(f"cycle {c}: batch file is not committed")
            elif t_rows is not None and t_batch >= t_rows:
                bad.append(f"cycle {c}: batch file was not committed before its results")
    return bad


def check_tables(folder: Path) -> list[str]:
    import pyarrow.parquet as pq
    bad = []
    for s in ("ES", "NQ", "YM"):
        e, c = folder / f"events_{s}.parquet", folder / f"ctx_{s}.parquet"
        if not e.exists() or not c.exists():
            bad.append(f"{s}: event or context table missing")
            continue
        if pq.ParquetFile(e).metadata.num_rows != pq.ParquetFile(c).metadata.num_rows:
            bad.append(f"{s}: context table has a different row count from the event table")
        if c.stat().st_mtime < e.stat().st_mtime:
            bad.append(f"{s}: context table is older than the event table, rerun enrich.py")
    return bad


def recompute(rows: list[dict], k: int, batches: dict[int, dict] | None = None) -> list[str]:
    """Re-score the last k discovery rows from the tables and compare with the stored numbers (catches a rebuilt or
    changed table, or a row edited by hand)."""
    import cycle as C
    from stage1 import EVENTS
    bad = []
    last = [r for r in rows if r["period"] == "discovery"][-k:] + [r for r in rows if r["period"] != "discovery"]   # and every look outside 2019-22
    for table in sorted({r.get("table") or "arrays" for r in last}):
        mine = [r for r in last if (r.get("table") or "arrays") == table]
        folder = EVENTS if table == "arrays" else EVENTS.parent / table
        if not folder.exists():
            bad.append(f"table {table}: folder {folder} is missing, {len(mine)} rows not re-scored")
            continue
        tfs = sorted({tf for r in mine for tf in ("1m", "5m", "15m", "60m", "240m", "D", "W") if f"'{tf}'" in r["query"]})
        ev = C.load_events((tfs or None) if table == "arrays" else None, folder=folder)
        d88 = any(b.get("choose") == "D88" and b.get("table", "arrays") == table for b in (batches or {}).values())
        keep = G.PERIODS["discovery"]
        if d88:                                                       # D91: this table's rows were scored on the pooled choosing period
            G.PERIODS["discovery"] = G.CHOOSE_D88
        try:
            for r in mine:
                res = G.evaluate(ev, r["query"], r["outcome"], r["period"])
                for key in ("events", "days", "r_net", "t", "t_vs_ctrl", "r_2x"):
                    if abs(float(res[key]) - float(r[key])) > TOL * max(1.0, abs(float(r[key]))):
                        bad.append(f"{r['id']}: {key} stored {r[key]}, now {res[key]:.4f}")
        finally:
            G.PERIODS["discovery"] = keep
    return bad


def power(rows: list[dict], cycle: int) -> str:
    """How small an edge the last cycle's tests could have proved: the R a trade each needed to reach its bar (bar x its
    standard error). Tests that needed more than 0.15 R could not have passed on any edge seen so far."""
    need = sorted(float(r["bar"]) * abs(float(r["r_net"]) / float(r["t"])) for r in rows
                  if r["period"] == "discovery" and int(r["cycle"]) == cycle and float(r["t"]) != 0)
    if not need:
        return ""
    return f"cycle {cycle}: edge needed to clear the bar, median {need[len(need) // 2]:.2f} R; {sum(x > 0.15 for x in need)} of {len(need)} tests needed more than 0.15 R"


def load(ledger: Path = G.LEDGER, batch_dir: Path = HERE / "batches"):
    rows = list(csv.DictReader(ledger.open()))
    batches = {}
    for p in sorted(batch_dir.glob("c*.json")):
        b = json.loads(p.read_text())
        b["_path"] = p
        batches[int(b["cycle"])] = b
    return rows, batches


def main(argv: list[str]) -> int:
    rows, batches = load()
    bad = check_ledger(rows, batches)
    from stage1 import EVENTS
    bad += check_tables(EVENTS)
    if _git("ls-files", "__pycache__"):
        bad.append("compiled __pycache__ files are committed: git rm -r --cached runs/loop/__pycache__ (add batch files one by one, not the folder)")
    k = int(argv[argv.index("--recompute") + 1]) if "--recompute" in argv else 0
    if k:
        bad += recompute(rows, k, batches)
    disc = [r for r in rows if r["period"] == "discovery"]
    by = {}
    for r in disc:
        by.setdefault(int(r["cycle"]), []).append(r["verdict"])
    print("cycles:", {c: {v: vs.count(v) for v in sorted(set(vs))} for c, vs in sorted(by.items())})
    print(f"N = {G.N_START + len(disc)}, next bar = {G.bar(G.N_START + len(disc) + 1):.2f}, holdout looks = "
          f"{sum(r['period'] in ('holdout', 'extra') for r in rows)} of {G.HOLDOUT_LOOKS}, re-scored = {k}")
    print(power(rows, max(by)))
    print("audit:", "ok" if not bad else f"{len(bad)} problem(s)")
    for b in bad:
        print(" -", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
