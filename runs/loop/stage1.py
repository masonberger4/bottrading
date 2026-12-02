"""Improvement loop, stage 1: arrays alone. Does price react at each PD array (by timeframe) more than at a random level?

    python3 runs/loop/stage1.py            # runs the controls, tests every array x timeframe on 2019-22, writes the ledger

One hypothesis per array type and timeframe, ES + NQ + YM pooled, the fixed-stop plain trade (r_b), touches 02:00-15:30.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gates as G  # noqa: E402

EVENTS = Path("/mnt/project-files/mentorship/loop/events")
SOURCE = {"fvg": "fair value gap (2022 Mentorship ep. 2-3)", "ifvg": "inversion fair value gap (015, 048, 102)", "ob": "order block (Ep 07; A12)",
          "breaker": "breaker (A13)", "vi": "volume imbalance (A9: 009, 036)", "rb": "rejection block (A17)", "mit": "mitigation block (A15)",
          "pdh": "previous day's high", "pdl": "previous day's low", "pwh": "previous week's high", "pwl": "previous week's low",
          "ndog": "new day opening gap", "nwog": "new week opening gap"}


def load_events(syms=("ES", "NQ", "YM"), folder: Path = EVENTS) -> pd.DataFrame:
    ev = pd.concat([pd.read_parquet(folder / f"events_{s}.parquet") for s in syms], ignore_index=True)
    ev["year"] = ev["date"].dt.year
    return ev


def controls(ev: pd.DataFrame, n: int, share: float = 0.10) -> dict:
    """Gate 0. The planted layer (right 5 points more often on `share` of the events, a tenth on the array table) must
    clear the bar; the random levels, scored as if they were arrays, must not."""
    real = ev[ev["ctrl"] == 0].copy()
    real["planted"] = G.plant(real, share=share)
    p = G.evaluate(real, "planted", "r_b")
    c = ev[ev["ctrl"] == 1].copy()
    c["ctrl"] = 0
    r = G.evaluate(c, "", "r_b")
    return dict(planted_t=p["t"], planted_r=p["r_net"], planted_found=p["t"] >= G.bar(n), random_t=r["t"], random_r=r["r_net"],
                random_flat=r["t"] < G.bar(n), ok=bool(p["t"] >= G.bar(n) and r["t"] < G.bar(n)))


def hypotheses(ev: pd.DataFrame) -> list[dict]:
    out = []
    for (typ, tf), _ in ev[ev["ctrl"] == 0].groupby(["type", "tf"], sort=True):
        out.append(dict(name=f"{typ} {tf} alone", source=SOURCE.get(typ, typ), query=f"type == '{typ}' and tf == '{tf}'"))
    return out


if __name__ == "__main__":
    ev = load_events()
    led = G.Ledger()
    ctl = controls(ev, led.n)
    print("controls:", ctl)
    if not ctl["ok"]:
        sys.exit("a control failed: stop and fix before testing anything")
    for hyp in hypotheses(ev):
        row = led.test(ev, hyp, cycle=1, stage=1, check_copy=False)
        print(f"{row['id']} {row['name']:<18} days {row['days']:>5} R {row['r_net']:+.3f} t {row['t']:+.2f} vs random t {row['t_vs_ctrl']:+.2f} "
              f"mk {row['mkts_pos']} yr {row['yrs_pos']} {row['verdict']} {row['note']}")
    print("N =", led.n, "bar =", round(G.bar(led.n), 2))
