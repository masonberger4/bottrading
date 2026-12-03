"""Data-quality price check for the fresh trades (coordinator ruling 2026-12-03 10:45 UTC, point b): is his stated entry price inside
the range of his entry minute(s) on our 1-minute contract-price bars?  Reads ONLY the bars of his stated entry minutes (the minute, or
each minute of the stated window) on his day: no later bar, no outcome, no P&L.  Prints in / out and, for an "out", how far outside.
    python3 runs/ict_trades_fresh_2026-12-03/tools/price_check.py FILE [DATA_DIR]
A row that is "out" is re-read from its frame; only frame or post evidence may change a row, never the bars."""
import re, sys
import pandas as pd
F = sys.argv[1]
D = sys.argv[2] if len(sys.argv) > 2 else "/mnt/project-files/mentorship/data/fixed_roll_2026-11-10/"
t = pd.read_csv(F, sep="|", dtype=str).fillna("")
bars = {}
n_in = n_out = n_na = 0
for x in t.itertuples():
    ts = re.findall(r"\d\d:\d\d", x.t_entry)
    if not x.entry or not ts or x.sym not in ("ES", "NQ"):
        n_na += 1
        continue
    if x.sym not in bars:
        bars[x.sym] = pd.read_parquet(f"{D}/{x.sym}_1min_dbraw.parquet")[["high", "low"]]
    b = bars[x.sym]
    d = pd.Timestamp(x.date, tz="America/New_York")
    m = [int(v[:2]) * 60 + int(v[3:]) for v in ts]
    w = b[(b.index >= d + pd.Timedelta(minutes=m[0])) & (b.index <= d + pd.Timedelta(minutes=m[-1]))]
    if not len(w):
        print(f"{x.id} {x.date} {x.sym} {x.t_entry}: NO BARS")
        n_na += 1
        continue
    px, lo, hi = float(x.entry), float(w.low.min()), float(w.high.max())
    if lo - 0.25 <= px <= hi + 0.25:
        n_in += 1
    else:
        n_out += 1
        print(f"{x.id} {x.date} {x.sym} {x.side} {x.t_entry} {x.entry}: OUT by {min(abs(px - lo), abs(px - hi)):.2f} points ({'above' if px > hi else 'below'} the range of his minutes)")
print(f"in {n_in}, out {n_out}, not checked (no price / no time / no bars) {n_na}, rows {len(t)}")
