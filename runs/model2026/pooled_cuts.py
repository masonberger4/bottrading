"""The loss review across both choose periods: every cut of report._flags on two study runs, the cut's mean R
before costs against the rest in each period, and a pooled day-clustered t (each period's mean removed first).
Reads stored trade logs only; nothing is scored anew.

    python runs/model2026/pooled_cuts.py study_v03_2019_22 study_v03_2010_13 [--out FILE.csv]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from model2026 import report  # noqa: E402


def pooled(late: pd.DataFrame, early: pd.DataFrame, r: str = "R_gross", min_n: int = 5) -> pd.DataFrame:
    fl, fe = report._flags(late), report._flags(early)
    rows = []
    for cut in sorted(set(fl) | set(fe)):
        if cut.startswith(("year ", "bias age", "daily overlap")):
            continue
        ml = fl.get(cut, np.zeros(len(late), bool)).astype(bool)
        me = fe.get(cut, np.zeros(len(early), bool)).astype(bool)
        yl, ye = late[r].to_numpy(float), early[r].to_numpy(float)
        if ml.sum() < min_n or me.sum() < min_n or (~ml).sum() < min_n or (~me).sum() < min_n:
            continue
        dl, tl = report.cluster_t(yl, ml.astype(float), late["date"].astype(str).to_numpy())
        de, te = report.cluster_t(ye, me.astype(float), early["date"].astype(str).to_numpy())
        y = np.concatenate([yl - yl.mean(), ye - ye.mean()])
        x = np.concatenate([ml, me]).astype(float)
        g = np.concatenate([late["date"].astype(str).to_numpy(), early["date"].astype(str).to_numpy()])
        d, t = report.cluster_t(y, x, g)
        rows.append(dict(cut=cut, n_late=int(ml.sum()), in_late=yl[ml].mean(), rest_late=yl[~ml].mean(), t_late=tl,
                         n_early=int(me.sum()), in_early=ye[me].mean(), rest_early=ye[~me].mean(), t_early=te,
                         same_sign=bool(np.sign(dl) == np.sign(de)), pooled_diff=d, pooled_t=t))
    return pd.DataFrame(rows).sort_values("pooled_t").reset_index(drop=True)


if __name__ == "__main__":
    a, b = sys.argv[1], sys.argv[2]
    late = pd.read_csv(ROOT / "runs" / "model2026" / a / "trades.csv", keep_default_na=False, na_values=[""])
    early = pd.read_csv(ROOT / "runs" / "model2026" / b / "trades.csv", keep_default_na=False, na_values=[""])
    for df in (late, early):
        df["tags"] = df["tags"].fillna("")
    out = pooled(late, early)
    if "--out" in sys.argv:
        out.to_csv(sys.argv[sys.argv.index("--out") + 1], index=False)
    pd.set_option("display.width", 250, "display.max_rows", 300)
    print(out.round(2).to_string())
