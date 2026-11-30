"""Screen table for the ranking / selection switches.   python screen.py OUTDIR [--years 2019-2022] [--md]
One row per variant, ES + NQ + YM pooled (and per market $): trades, R a trade (t), total $ at $1k risk, max drawdown,
median risk, wrong-side-stop trades, and the paired weekly difference in R to the variant's matched base (variants.py).
A pick (chosen on 2019-22 only) needs: >= 100 trades, R a trade > 0, and positive on at least 2 of the 3 markets;
or a paired difference to its base with t >= 2 that is not just fewer trades of the same kind (R a trade better too)."""
import sys, glob, re
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
from variants import V, COMBOS

def load(out):
    rows = []
    for f in sorted(glob.glob(f"{out}/trades_*.csv")):
        m = re.match(r"trades_([A-Z]+)_(.+)_(\d{4})\.csv$", Path(f).name)
        if not m or sum(1 for _ in open(f)) < 2:
            continue
        t = pd.read_csv(f, low_memory=False); t["market"], t["variant"], t["year"] = m.group(1), m.group(2), int(m.group(3)); rows.append(t)
    t = pd.concat(rows, ignore_index=True)
    t["week"] = pd.to_datetime(t.date).dt.to_period("W").astype(str)
    t["bad"] = np.where(t.side == "long", 1, -1) * (t.entry - t.stop) <= 0
    return t

def row(t, base=None):
    t = t[~t.bad]; n = len(t)
    if not n:
        return dict(trades=0)
    eq = t.sort_values("exit_time").net.cumsum().values
    r = dict(trades=n, R_tr=t.R.mean(), t=t.R.mean() / t.R.std() * n ** .5 if n > 1 and t.R.std() else 0.0, total=t.net.sum(),
             maxdd=(eq - np.maximum.accumulate(np.maximum(eq, 0))).min(), med_risk=((t.entry - t.stop).abs() * t.shares).median(),
             **{m: t.net[t.market == m].sum() for m in ("ES", "NQ", "YM")}, mk_up=sum(t.R[t.market == m].sum() > 0 for m in ("ES", "NQ", "YM")))
    if base is not None:
        b = base[~base.bad]
        d = t.groupby(["market", "week"]).R.sum().sub(b.groupby(["market", "week"]).R.sum(), fill_value=0)
        r.update(base_n=len(b), base_R_tr=b.R.mean(), dR=d.sum(), d_t=d.mean() / d.std() * len(d) ** .5 if len(d) > 1 and d.std() else 0.0)
    return r

def main():
    out = sys.argv[1]; yrs = sys.argv[sys.argv.index("--years") + 1] if "--years" in sys.argv else "2019-2022"
    y0, y1 = map(int, yrs.split("-")); T = load(out); T = T[(T.year >= y0) & (T.year <= y1)]
    full = {v for v, g in T.groupby("variant")}
    names = {"wd_off": ("", {})}; names.update(V); names.update(COMBOS); bn = {"W": "wd_off"}
    rows = []
    for v, (b, _) in names.items():
        if v not in full:
            continue
        g = T[T.variant == v]; bv = bn.get(b, b)
        rows.append(dict(variant=v, base=bv, bad_stop=int(g.bad.sum()), **row(g, T[T.variant == bv] if bv and bv in full else None)))
    R = pd.DataFrame(rows)
    R["pick"] = np.where((R.trades >= 100) & (R.R_tr > 0) & (R.mk_up >= 2), "abs", np.where((R.get("d_t", 0) >= 2) & (R.R_tr > R.get("base_R_tr", np.inf)), "vs_base", ""))
    pd.set_option("display.width", 320); pd.set_option("display.max_rows", 500); pd.set_option("display.float_format", lambda x: f"{x:,.2f}" if abs(x) < 100 else f"{x:,.0f}")
    cols = ["variant", "base", "trades", "bad_stop", "R_tr", "t", "total", "maxdd", "med_risk", "ES", "NQ", "YM", "mk_up", "base_n", "base_R_tr", "dR", "d_t", "pick"]
    R = R[[c for c in cols if c in R]]
    print(f"years {yrs}; {len(R)} variants; markets with files: {sorted(T.market.unique())}")
    print(R.to_markdown(index=False, floatfmt=",.2f") if "--md" in sys.argv else R.to_string(index=False))
    R.to_csv(f"{out}/screen_{yrs}.csv", index=False)

if __name__ == "__main__":
    main()
