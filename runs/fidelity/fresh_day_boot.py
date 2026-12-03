"""Day-clustered read of a fresh-trades gate result (standing rule 10): trades on one day are one cluster.
    python3 runs/fidelity/fresh_day_boot.py GATE_TXT TRADE_FILE
Reads the "taken:" and "mirrored takes:" id lines that gate_compare.py printed and the trade file's id / date columns; nothing else.
Prints the take share and the lead (takes minus mirrored takes) with a 2,000-draw bootstrap over days (seed fixed), and the counts by
year, symbol, side, source and exact-minute / window rows."""
import random, sys
import pandas as pd
G, F = sys.argv[1], sys.argv[2]
t = pd.read_csv(F, sep="|", dtype=str).fillna("")
t = t[t.sym.isin(["ES", "NQ"])]
ids = {}
for line in open(G):
    s = line.strip()
    for k in ("taken:", "mirrored takes:"):
        if s.startswith(k):
            ids[k] = set(s[len(k):].split())
tk, mr = ids.get("taken:", set()), ids.get("mirrored takes:", set())
t["tk"], t["mr"] = t.id.isin(tk).astype(int), t.id.isin(mr).astype(int)
n = len(t)
print(f"DAY-CLUSTERED: {n} trades on {t.date.nunique()} days; takes {t.tk.sum()} ({t.tk.mean():.0%}), mirrored {t.mr.sum()}, lead {t.tk.sum() - t.mr.sum()}; half = {(n + 1) // 2}")
days = [g for _, g in t.groupby("date")]
rnd = random.Random(20261203)
sh, ld = [], []
for _ in range(2000):
    s = [rnd.choice(days) for _ in days]
    a, b, c = sum(len(g) for g in s), sum(g.tk.sum() for g in s), sum(g.mr.sum() for g in s)
    sh.append(b / a)
    ld.append((b - c) / a)
sh.sort(); ld.sort()
print(f"  take share, day bootstrap 5th / 50th / 95th percentile: {sh[100]:.0%} / {sh[1000]:.0%} / {sh[1900]:.0%}; draws at or above half: {sum(v >= 0.5 for v in sh) / 20:.0f}%")
print(f"  lead per trade, 5th / 50th / 95th percentile: {ld[100]:+.2f} / {ld[1000]:+.2f} / {ld[1900]:+.2f}; draws with lead above 0: {sum(v > 0 for v in ld) / 20:.0f}%")
t["year"], t["exact"] = t.date.str[:4], t.t_entry.map(lambda v: "window" if "-" in v else "minute")
t["priced"] = t.entry.map(lambda v: "price" if v else "no price")
t["source"] = t.id.str[:2]
for col in ("year", "sym", "side", "source", "exact", "priced"):
    print(f"  by {col}: " + "; ".join(f"{k} {g.tk.sum()}/{len(g)} (mirrored {g.mr.sum()})" for k, g in t.groupby(col)))
