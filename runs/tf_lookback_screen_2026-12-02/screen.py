"""tf_lookback screen (2026-12-02).   python screen.py OUTDIR [--years 2019-2022]
Same table as runs/switch_screen_2026-11-30/screen.py for the two tf_lookback variants and their matched bases."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "switch_screen_2026-11-30"))
from screen import load, row
TFL = {"D": 252, "4h": 63, "1h": 15, "15m": 4}
V = {  # name -> (base, switches); every variant has week_done_on_draw='off'
    "wd_off": ("", {}),
    "tf_lookback": ("wd_off", dict(tf_lookback=TFL)),                                   # study: new-lookback-per-tf-topdown
    "pool_rank": ("wd_off", dict(pool_rank=True, rel_tfs=(60, 240))),
    "pool_rank_tfpools": ("pool_rank", dict(tf_lookback=TFL, tf_pools=True, pool_rank=True, rel_tfs=(60, 240))),   # ..._pools
}
if __name__ == "__main__":
    out = sys.argv[1]; yrs = sys.argv[sys.argv.index("--years") + 1] if "--years" in sys.argv else "2019-2022"
    y0, y1 = map(int, yrs.split("-")); T = load(out); T = T[(T.year >= y0) & (T.year <= y1)]
    rows = []
    for v, (b, _) in V.items():
        g = T[T.variant == v]
        rows.append(dict(variant=v, base=b, bad_stop=int(g.bad.sum()), **row(g, T[T.variant == b] if b else None)))
        if b == "pool_rank":   # also against the plain base
            r2 = row(g, T[T.variant == "wd_off"]); rows.append(dict(variant=v + " (vs wd_off)", base="wd_off", bad_stop=int(g.bad.sum()), **r2))
    R = pd.DataFrame(rows)
    pd.set_option("display.width", 320); pd.set_option("display.float_format", lambda x: f"{x:,.2f}" if abs(x) < 100 else f"{x:,.0f}")
    print(f"years {yrs}"); print(R.to_string(index=False)); R.to_csv(f"{out}/screen_{yrs}.csv", index=False)
    print("\nby year, total $:"); print(T[~T.bad].pivot_table(index="variant", columns="year", values="net", aggfunc="sum").round(0).to_string())
    print("\ntrade overlap with base (same market, date, entry_time if present):")
    k = [c for c in ("market", "date", "entry_time", "side") if c in T]
    for v, (b, _) in V.items():
        if b:
            a_, b_ = set(map(tuple, T[T.variant == v][k].values)), set(map(tuple, T[T.variant == b][k].values))
            print(f"  {v} vs {b}: same {len(a_ & b_)}, only variant {len(a_ - b_)}, only base {len(b_ - a_)}")
