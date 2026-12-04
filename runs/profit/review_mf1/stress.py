"""Review of MF1: stress rows (not registered rows, description only). Same cut at 2022-12-31 as rescore.py.
  (1) the judged row without the fund whose Yahoo distributions are about five times too large (LBHYX), and without
      every fund with an implausible distribution year (LBHYX, SITEX, FEMDX, LSHIX);
  (2) timing: fill one day later (order on t fills at NAV(t+1)); signal one day older (NAVs to t-2);
  (3) monthly autocorrelation of the judged row and Newey-West t at 60 lags (stale-NAV smoothing beyond a month).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rescore as R

f, nav, div, cal, rf, er = R.load()
ret, kinds, bad = R.returns(f, nav, div, cal)
WIN = {"2010-13": R.J1, "2019-22": R.J2, "2014-18": R.LOOK}
out = {}


def rows(tag, **kw):
    drop = kw.pop("drop", ())
    keep = [s for s in ret.columns if s not in drop]
    parts = {k: R.build(sp, f.loc[keep], ret[keep], rf, er, **kw) for k, sp in WIN.items()}
    parts["judged"] = pd.concat([parts["2010-13"], parts["2019-22"]])
    for w in ("judged", "2010-13", "2019-22", "2014-18"):
        s = parts[w]
        for k in ("held", "R21_norule", "R21_H30", "R21_H90", "R21_H30_noload"):
            l = R.line(s[k])
            a = R.alpha(s[k], s["held"].rename("h").to_frame()) if k != "held" else ("", "")
            out[f"{tag} | {w} | {k}"] = dict(pct_yr=l["ann_ret_pct"], sharpe_m=l["sharpe_monthly"], t_nw20=l["t_nw20"], alpha_pct=a[0], alpha_t=a[1])
    return parts


base = rows("registered timing")
rows("without LBHYX", drop=("LBHYX",))
rows("without LBHYX SITEX FEMDX LSHIX", drop=("LBHYX", "SITEX", "FEMDX", "LSHIX"))
rows("fill one day later", fill_delay=1)
rows("signal one day older", signal_lag=2)
rows("signal two days older", signal_lag=3)
df = pd.DataFrame(out).T
pd.set_option("display.width", 250, "display.max_rows", 500)
print(df[df.index.str.contains("R21_H30$|R21_H90$|held$|norule$")].to_string())
x = base["judged"]["R21_H30"].dropna()
m = x.groupby(x.index.to_period("M")).sum()
extra = dict(monthly_autocorr_lag1=round(float(m.autocorr(1)), 3), monthly_autocorr_lag2=round(float(m.autocorr(2)), 3),
             nw_t_60_lags=round(R.nw_t(x.to_numpy(), 60), 2), nw_t_120_lags=round(R.nw_t(x.to_numpy(), 120), 2),
             quarterly_sharpe=round(float((lambda q: q.mean() / q.std(ddof=1) * 2)(x.groupby(x.index.to_period("Q")).sum())), 3))
print(extra)
(Path(__file__).resolve().parent / "stress_result.json").write_text(json.dumps(dict(rows=out, judged_row_smoothing=extra), indent=1, default=str))
