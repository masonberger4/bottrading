"""Print the 1-minute bars (contract prices) before ICT's entry and the orders the entry test armed on his side.
    python3 runs/fidelity/miss_bars.py OUTDIR VARIANT ID [MIN_BEFORE] [MIN_AFTER]
Bars stop MIN_AFTER (default 3) minutes after his entry so no outcome is shown (2023-26 is the holdout)."""
import sys, re, pandas as pd
out, v, tid = sys.argv[1:4]
nb = int(sys.argv[4]) if len(sys.argv) > 4 else 45
na = int(sys.argv[5]) if len(sys.argv) > 5 else 3
ict = pd.read_csv("runs/fidelity/ict_trades.csv", sep="|", dtype=str).fillna("")
x = ict[ict.id == tid].iloc[0]
print(x.to_dict())
ts = re.findall(r"\d\d:\d\d", x.t_entry)
if not ts:
    sys.exit("no entry time")
d = pd.read_parquet(f"data/mentorship/{x.sym}_1min_dbraw.parquet")
a = pd.Timestamp(f"{x.date} {ts[0]}", tz="America/New_York") - pd.Timedelta(minutes=nb)
b = pd.Timestamp(f"{x.date} {ts[-1]}", tz="America/New_York") + pd.Timedelta(minutes=na)
w = d[(d.index >= a) & (d.index <= b)]
for r in w.itertuples():
    print(r.Index.strftime("%H:%M"), f"{r.open:9.2f} {r.high:9.2f} {r.low:9.2f} {r.close:9.2f} {'+' if r.close > r.open else '-' if r.close < r.open else '='} {r.volume}")
try:
    o = pd.read_csv(f"{out}/orders_{x.sym}_{v}_{x.date[:4]}.csv")
    o = o[o.day == x.date]
    print(o.drop_duplicates(["side", "setup", "entry_kind", "entry", "stop"]).to_string(index=False))
except Exception as e:
    print("no orders", e)
