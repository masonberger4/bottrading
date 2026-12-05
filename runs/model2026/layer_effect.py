"""What the v0.5 management layer itself does: each session's R with the layer minus the same session's R without
it, and the t of that difference over every session (TESTING.md section 13). Reads stored runs only; no ledger row.

    python runs/model2026/layer_effect.py strict_v04_2019_22 strict_v05_2019_22 [more pairs ...]
"""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, ".")
from model2026.report import R_COLS, day_t

ROOT = "runs/model2026"


def effect(off: str, on: str) -> dict:
    a = pd.read_csv(f"{ROOT}/{off}/days.csv").set_index("date")
    b = pd.read_csv(f"{ROOT}/{on}/days.csv").set_index("date")
    assert list(a.index) == list(b.index), "the two runs must cover the same sessions"
    ta, tb = pd.read_csv(f"{ROOT}/{off}/trades.csv"), pd.read_csv(f"{ROOT}/{on}/trades.csv")
    out = dict(off=off, on=on, sessions=len(a), trades_off=len(ta), trades_on=len(tb))
    for c in R_COLS:
        d = (b[c] - a[c]).to_numpy()
        out[f"sum_{c}_off"], out[f"sum_{c}_on"] = float(a[c].sum()), float(b[c].sum())
        out[f"diff_{c}_per_session"], out[f"t_diff_{c}"] = float(d.mean()), day_t(d)
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    rows = [effect(args[k], args[k + 1]) for k in range(0, len(args), 2)]
    df = pd.DataFrame(rows)
    df.to_csv(f"{ROOT}/layer_effect_v05.csv", index=False)
    for r in rows:
        print(f"{r['off']} -> {r['on']}: trades {r['trades_off']} -> {r['trades_on']}; "
              f"sum R gross {r['sum_R_gross_off']:+.1f} -> {r['sum_R_gross_on']:+.1f} (t of the daily difference {r['t_diff_R_gross']:+.2f}); "
              f"sum R E-mini {r['sum_R_mini_off']:+.1f} -> {r['sum_R_mini_on']:+.1f} (t {r['t_diff_R_mini']:+.2f})")
