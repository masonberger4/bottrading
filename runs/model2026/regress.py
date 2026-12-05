"""Regression: the changed engine, with the v0.5 management layer off, must reproduce every stored run of v0.1 to
v0.4b trade for trade (twenty runs). No ledger row: nothing new is scored, the stored results are only re-derived."""
import sys, time
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from model2026.config import model_config
from model2026.data import Bars, load_frame
from model2026.engine import Engine

RUNS = [("study_2019_22", "v0.1", True, "late"), ("strict_2019_22", "v0.1", False, "late"),
        ("study_v02_2019_22", "v0.2", True, "late"), ("strict_v02_2019_22", "v0.2", False, "late"),
        ("strict_v02b_2019_22", "v0.2b", False, "late"),
        ("study_2010_13", "v0.1", True, "early"), ("strict_2010_13", "v0.1", False, "early"),
        ("study_v02_2010_13", "v0.2", True, "early"), ("strict_v02_2010_13", "v0.2", False, "early"),
        ("strict_v02b_2010_13", "v0.2b", False, "early"),
        ("study_v03_2019_22", "v0.3", True, "late"), ("strict_v03_2019_22", "v0.3", False, "late"),
        ("strict_v03s_2019_22", "v0.3s", False, "late"), ("strict_v04_2019_22", "v0.4", False, "late"),
        ("strict_v04b_2019_22", "v0.4b", False, "late"),
        ("study_v03_2010_13", "v0.3", True, "early"), ("strict_v03_2010_13", "v0.3", False, "early"),
        ("strict_v03s_2010_13", "v0.3s", False, "early"), ("strict_v04_2010_13", "v0.4", False, "early"),
        ("strict_v04b_2010_13", "v0.4b", False, "early")]
bars = {}
bad = 0
for name, model, study, period in RUNS:
    if period not in bars:
        bars[period] = Bars(load_frame("NQ", period))
    t0 = time.time()
    res = Engine(bars[period], model_config(model, study=study)).run()
    old = pd.read_csv(f"runs/model2026/{name}/trades.csv")
    new = res.trades
    same_n = len(old) == len(new)
    ok = same_n
    if same_n and len(old):
        for c in ("entry", "stop", "exit", "R_gross", "R_micro", "R_mini", "usd_micro", "t_in", "t_out"):
            ok &= bool(np.allclose(old[c].to_numpy(float), new[c].to_numpy(float), atol=1e-9))
        ok &= list(old["setup"]) == list(new["setup"]) and list(old["reason"]) == list(new["reason"])
        gcols = [c for c in old.columns if c.startswith("g_")]
        ok &= all((old[c].astype(bool).to_numpy() == new[c].astype(bool).to_numpy()).all() for c in gcols)
    bad += not ok
    print(f"{name:24s} stored {len(old):4d} now {len(new):4d}  {'SAME' if ok else 'DIFFERENT'}  {time.time()-t0:.0f}s")
print("regression", "OK" if not bad else f"FAILED ({bad})")
