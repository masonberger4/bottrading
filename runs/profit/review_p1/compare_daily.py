"""Day-by-day difference between the review's CHOOSE-year series and the registered results/p1_daily.csv."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent
reg = pd.read_csv(H.parent / "results" / "p1_daily.csv", index_col=0, parse_dates=True)
me = pd.read_csv(H / "review_daily_choose.csv", index_col=0, parse_dates=True)
print("registered days", len(reg), "mine", len(me), "only mine", list(me.index.difference(reg.index).date), "only registered", list(reg.index.difference(me.index).date))
for c in [c for c in reg.columns if c in me.columns]:
    a, b = reg[c], me[c].reindex(reg.index)
    both = a.notna() & b.notna()
    d = (a - b)[both]
    sd = a[both].std()
    print(f"{c:4s} days both {both.sum():5d}  corr {np.corrcoef(a[both], b[both])[0,1]:.6f}  max|diff|/sd {d.abs().max()/sd:.4f}  days |diff|>1e-9: {(d.abs()>1e-9).sum():5d}  >0.05sd: {(d.abs()>0.05*sd).sum():4d}  mean diff/sd {d.mean()/sd:+.5f}")
    if "-v" in sys.argv:
        w = d.abs().sort_values(ascending=False).head(8)
        print(pd.DataFrame({"reg": a[w.index], "mine": b[w.index]}).to_string())
