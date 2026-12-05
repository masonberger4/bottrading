"""Command line: python -m model2026 run --mode study|strict [--period late] [--start YYYY-MM-DD --end YYYY-MM-DD] --out DIR

study  = detectors and structural gates on, every context gate logged only (the loss study's input).
strict = every gate enforced: the model as MODEL.md stacks it.
Every scored run appends one row to runs/model2026/ledger.csv, so the number of tries stays honest.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import subprocess
from pathlib import Path

import pandas as pd

from . import report
from .config import Config, study_config
from .data import ROOT, Bars, load_frame
from .engine import Engine

LEDGER = ROOT / "runs" / "model2026" / "ledger.csv"
FMT = {"share_of_trades": "{:.0%}", "share_of_losses": "{:.0%}", "win": "{:.0%}", "t": "{:.2f}", "sum_R": "{:.1f}"}


def _commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except Exception:
        return ""


def write_run(res, out: Path, label: str, period: str, note: str = "") -> dict:
    out.mkdir(parents=True, exist_ok=True)
    res.trades.to_csv(out / "trades.csv", index=False)
    res.signals.to_csv(out / "signals.csv", index=False)
    res.days.to_csv(out / "days.csv", index=False)
    s = report.summary(res)
    (out / "summary.json").write_text(json.dumps(s, indent=1, default=str))
    md = [f"# {label}: {period}", "", f"Config {res.cfg.key()}, commit {_commit()}. Setups: {', '.join(res.cfg.setups)}.",
          f"Gates logged only: {', '.join(sorted(res.cfg.soft)) or 'none'}.", "", "## Score", ""]
    md += [f"- {k}: {v:.3f}" if isinstance(v, float) else f"- {k}: {v}" for k, v in s.items()]
    if len(res.trades):
        md += ["", "## By setup (R after Schwab micro costs)", "", report.md_table(report.by(res.trades, "setup"), FMT),
               "", "## By exit", "", report.md_table(report.by(res.trades, "reason"), FMT),
               "", "## By year", "", report.md_table(report.by(res.trades, "year"), FMT)]
        ls = report.loss_study(res.trades)
        ls.to_csv(out / "loss_study.csv", index=False)
        if len(ls):
            md += ["", "## Loss study: cuts whose trades did worst against the rest (day-clustered t, worst first)", "",
                   f"{len(ls)} cuts were tried, so a few |t| above 2 are expected by chance alone.", "",
                   report.md_table(ls.head(25), FMT), "", "## Cuts that did best", "",
                   report.md_table(ls.tail(10).iloc[::-1], FMT)]
        if len(res.signals):
            sg = res.signals
            blk = sg.loc[sg["blocked_by"] != "", "blocked_by"].str.split("|").explode().value_counts()
            md += ["", "## Signals", "", f"{len(sg)} signals, {int(sg['placed'].sum())} orders placed, "
                   f"{int(sg['in_position'].sum())} arrived while a position was open.", ""]
            md += [f"- blocked by {k}: {v}" for k, v in blk.items()]
    (out / "summary.md").write_text("\n".join(md) + "\n")
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    new = not LEDGER.exists()
    with open(LEDGER, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["utc", "commit", "config", "label", "period", "soft", "trades", "mean_R_micro", "t_R_micro",
                        "mean_R_mini", "t_R_mini", "note"])
        w.writerow([dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"), _commit(), res.cfg.key(), label, period,
                    "|".join(sorted(res.cfg.soft)), s.get("trades", 0), round(s.get("mean_R_micro", float("nan")), 4),
                    round(s.get("t_R_micro", float("nan")), 2), round(s.get("mean_R_mini", float("nan")), 4),
                    round(s.get("t_R_mini", float("nan")), 2), note])
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(prog="model2026")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--mode", choices=("study", "strict"), default="study")
    r.add_argument("--period", default="late")
    r.add_argument("--start")
    r.add_argument("--end")
    r.add_argument("--out", required=True)
    r.add_argument("--note", default="")
    a = ap.parse_args(argv)
    cfg = study_config() if a.mode == "study" else Config()
    bars = Bars(load_frame(cfg.symbol, a.period))
    eng = Engine(bars, cfg)
    res = eng.run(dt.date.fromisoformat(a.start) if a.start else None, dt.date.fromisoformat(a.end) if a.end else None)
    period = f"{a.start or res.days['date'].min()} to {a.end or res.days['date'].max()}"
    s = write_run(res, Path(a.out), a.mode, period, a.note)
    print(json.dumps(s, indent=1, default=str))


if __name__ == "__main__":
    main()
