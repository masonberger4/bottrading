"""Cross-market check (design log D48): the statistics and the verdict rule of runs/loop/xmkt_test.py."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import xmkt_test as T  # noqa: E402

RULE = {"t_min": 2.0, "t_mirror_min": 2.0, "mkts_min": 7, "groups_min": 2, "t_fail_below": 1.0}


def _ev(edge: float, n_dates: int = 900, seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    syms = [("A", "fx"), ("B", "fx"), ("C", "metal"), ("D", "energy")]
    for i, d in enumerate(pd.date_range("2016-01-04", periods=n_dates, freq="B")):
        shock = rng.normal()                                   # one date moves every market together
        for sym, grp in syms:
            for k in range(3):
                r = shock + rng.normal() + edge
                for ctrl, x in ((0, r), (1, -r)):
                    rows.append((sym, grp, i * 10 + k, ctrl, d, d + pd.Timedelta(hours=9), r if ctrl == 0 else x, 0.05))
    ev = pd.DataFrame(rows, columns=["sym", "group", "zid", "ctrl", "date", "ts", "r", "cost"])
    ev["ts"] = ev["ts"].dt.tz_localize("America/New_York")
    ev["net"] = ev["r"] - ev["cost"]
    ev["year"] = ev["date"].dt.year
    ev["cdate"] = ev["ts"].dt.tz_localize(None).dt.normalize()
    return ev


def test_clustered_error_is_wider_than_the_naive_one():
    ev = _ev(0.0)
    real = ev[ev["ctrl"] == 0]
    m, se, nd = T.stat(real["net"], real["cdate"].values)
    assert nd == 900 and se > 1.5 * real["net"].std() / np.sqrt(len(real))


def test_no_edge_does_not_hold_and_big_edge_holds():
    rng = np.random.default_rng(0)
    flat = T.score(_ev(0.0), "ctrl >= 0", rng)
    assert T.verdict(flat, {**RULE, "mkts_min": 3})[0] != "holds"
    big = T.score(_ev(0.5), "ctrl >= 0", rng)
    assert big["t"] > 4 and big["t_vs_mirror"] > 4 and big["p_flip"] < 0.01
    assert T.verdict(big, {**RULE, "mkts_min": 3})[0] == "holds"
    assert T.verdict(big, RULE)[0].startswith("inconclusive")          # only 4 markets: the market count is not met
