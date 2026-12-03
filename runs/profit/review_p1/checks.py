"""Side checks for the review (CHOOSE years only unless said): bar clock, traded = raw price, days dropped as not tradable."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import rescore as R

NY = R.NY
for per in ("early", "late"):
    for s in R.SYMS:
        df = R.bars_choose(s, per)
        idx = df.index.tz_convert(NY)
        mod = np.asarray(idx.hour * 60 + idx.minute)
        v = pd.Series(df["volume"].to_numpy(float)).groupby(mod).median()
        show = [568, 569, 570, 571, 572, 958, 959, 960, 961, 974, 975]
        print(per, s, "median volume by minute:", {f"{m//60:02d}:{m%60:02d}": int(v.get(m, 0)) for m in show})
        F = R.day_frames(df)
        odd = [(str(d.date()), int(n)) for d, n, t in zip(F["days"], F["n"], F["tradable"]) if not t]
        mid = [x for x in odd if x[1] >= 300]
        print(f"   sessions {len(F['days'])}, not tradable {len(odd)}; of those with 300+ regular bars: {mid}")
        print(f"   not tradable by bar count: under 100: {sum(n < 100 for _, n in odd)}, 100-299: {sum(100 <= n < 300 for _, n in odd)}")
        if per == "late":
            raw = pd.read_parquet(R.ENGINE / f"{s}_1min_dbraw.parquet", filters=[("ts_event", ">=", df.index[0]), ("ts_event", "<=", df.index[-1])])
            j = df.join(raw[["open", "close"]], rsuffix="_raw", how="inner")
            d = ((j["close"] - j["adj"]) - j["close_raw"]).abs()
            print(f"   traded close (close - adj) against the raw file: rows {len(j)} of {len(df)}, max abs difference {d.max():.6f}, rows differing {int((d > 1e-9).sum())}")
