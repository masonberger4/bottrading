"""Improvement loop: engine runs as ledger rows (design log D54).

    python3 runs/loop/engine_tbl.py OUTDIR [--counts]      # OUTDIR = a runs/bt/run.py output folder (5m bars, ES,NQ,YM, 2019-2022)

Turns the engine's own trade files into the loop's table format so a preset is counted and scored by `cycle.py` like any
other hypothesis: one row per engine trade, `variant` = the preset's name. Nothing is simulated here; entries, stops,
targets and costs are the engine's.
  r_b    = gross $ / risk $ (risk $ = |entry - stop| x shares, the engine's own size), so every trade is one unit of risk
  cost_b = costs $ / risk $ (the engine's $5 a side per contract); r_2x in the ledger charges it twice
  ctrl   = 1 rows are the DEFAULTS run's trades of the same session, copied under each preset's name. They are the
           comparison the review asked for ("next to the defaults"), read as description: defaults are not random levels.
  date   = the entry bar's calendar date; `pre` is always False (the 45 warm-up days are not in the trade files).
`--counts` prints trade and day counts per variant and session and nothing about results (the power line).
"""
from __future__ import annotations

import glob
import re
import sys
from pathlib import Path

import warnings

import pandas as pd

warnings.simplefilter("ignore", pd.errors.PerformanceWarning)

OUT = Path("/mnt/project-files/mentorship/loop/engine")
KEEP = ["date", "sym", "variant", "session", "setup", "side", "entry_time", "exit_time", "exit_reason", "risk_usd", "n_adds", "r_b", "cost_b", "ctrl", "pre"]


def load(folder: str) -> pd.DataFrame:
    rows = []
    for f in sorted(glob.glob(f"{folder}/trades_*.csv")):
        m = re.match(r"trades_([A-Z]+)_(.+)_(\d{4})\.csv$", Path(f).name)
        if not m or sum(1 for _ in open(f)) < 2:
            continue
        t = pd.read_csv(f, low_memory=False)
        t["sym"], t["variant"] = m.group(1), m.group(2)
        rows.append(t)
    t = pd.concat(rows, ignore_index=True)
    t["risk_usd"] = (t["entry"] - t["stop"]).abs() * t["shares"]
    t.attrs["dropped"] = t[t["risk_usd"] <= 0].groupby("variant").size().to_dict()      # reviewer: never drop silently
    t.attrs["adds"] = t[t.get("n_adds", 0) > 0].groupby("variant").size().to_dict() if "n_adds" in t else {}
    at = dict(t.attrs)
    t = t[t["risk_usd"] > 0].copy()
    t.attrs.update(at)
    t["n_adds"] = t["n_adds"].fillna(0).astype(int) if "n_adds" in t else 0
    t["r_b"], t["cost_b"] = t["gross"] / t["risk_usd"], t["costs"] / t["risk_usd"]
    t["date"] = pd.to_datetime(t["entry_time"].astype(str).str[:10])
    t["ctrl"], t["pre"] = 0, False
    return t


def build(folder: str) -> pd.DataFrame:
    t = load(folder)
    real = t[t["variant"] != "defaults"]
    base = t[t["variant"] == "defaults"]
    parts = [real]
    print("rows dropped for risk <= 0, by variant:", t.attrs["dropped"] or 0, "| trades with adds, by variant:", t.attrs["adds"] or 0)
    for v in sorted(real["variant"].unique()):
        parts.append(base.assign(variant=v, ctrl=1))
    return pd.concat(parts, ignore_index=True)[KEEP]


if __name__ == "__main__":
    ev = build(sys.argv[1])
    if "--counts" in sys.argv:
        r = ev[ev["ctrl"] == 0]
        print(r.groupby(["variant", "session"]).agg(trades=("r_b", "size"), days=("date", "nunique")).to_string())
        print(r.groupby(["variant", "sym"]).size().unstack().to_string())
        am = r[r["session"] == "AM"]
        print("AM-session trades by entry hour:")
        print(am.groupby(["variant", am["entry_time"].astype(str).str[11:13]]).size().unstack(fill_value=0).to_string())
        c = ev[(ev["ctrl"] == 1)].drop_duplicates(["sym", "entry_time", "setup"])
        print("defaults (ctrl) trades:", len(c), "of which AM:", int((c["session"] == "AM").sum()))
        sys.exit(0)
    OUT.mkdir(parents=True, exist_ok=True)
    for s in ("ES", "NQ", "YM"):
        e = ev[ev["sym"] == s].reset_index(drop=True)
        e.to_parquet(OUT / f"events_{s}.parquet")
        pd.DataFrame({"tf": ["5m"] * len(e)}).to_parquet(OUT / f"ctx_{s}.parquet")
        print(s, len(e), "rows", int((e["ctrl"] == 0).sum()), "preset trades")
