"""Does any simple candle rule pick the side ICT calls?  105 logged calls with a target (draw_calls.csv; ES / NQ, 2022-26).
Each rule reads 1m contract bars strictly before a cut and says up or down (or nothing).  Two cuts: 'ref' = the minute of
his call; 'open' = 09:30 for a call at or after 09:30 (the engine's AM lock), 13:30 for a call at or after 13:30, else the
call minute.  No bar at or after the cut is read, and no outcome of any call (2023-26 is the holdout): the only thing
scored is whether the rule's side equals the side he said.  Everything here is FITTED on these 105 calls (46 rule-cuts
tried), so a rule needs about 68 of 105 before it is more than the best of 26 coin flips.
    python3 runs/fidelity/side_rules.py  ->  runs/fidelity/side_rules.csv (per rule), side_rules_calls.csv (per call)"""
import pandas as pd, numpy as np
c = pd.read_csv("runs/fidelity/draw_calls.csv", dtype=str).fillna("")
data = {s: pd.read_parquet(f"data/mentorship/{s}_1min_dbraw.parquet") for s in ("ES", "NQ")}
NY = "America/New_York"
rows = []


def sgn(x):
    return 0 if x != x or x == 0 else (1 if x > 0 else -1)


for x in c.itertuples():
    if not x.ref or ":" not in x.ref:
        continue
    d = data[x.sym]
    day = pd.Timestamp(x.date, tz=NY)
    ref = day + pd.Timedelta(hours=int(x.ref[:2]), minutes=int(x.ref[3:5]))
    m = ref.hour * 60 + ref.minute
    opn = day + pd.Timedelta(minutes=810 if m >= 810 else 570 if m >= 570 else m)
    rec = dict(id=x.id, set=x.set, date=x.date, sym=x.sym, ref=x.ref, his=1 if x.dir == "up" else -1)
    for cut_name, cut in (("ref", ref), ("open", opn)):
        w = d[(d.index >= cut - pd.Timedelta(days=12)) & (d.index < cut)]
        if len(w) < 2000:
            continue
        px = w.close.iloc[-1]
        sess0 = (cut - pd.Timedelta(hours=18)).normalize() + pd.Timedelta(hours=18)        # 18:00 of the session
        s = w[w.index >= sess0]
        # completed daily sessions (18:00 to 17:00), newest last
        key = (w.index - pd.Timedelta(hours=18)).normalize()
        dd = w[w.index < sess0].groupby(key[w.index < sess0]).agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"), n=("close", "size"))
        dd = dd[dd.n > 600]
        if len(dd) < 5 or len(s) < 30:
            continue
        y = dd.iloc[-1]
        at = lambda hh, mm: s[s.index >= day + pd.Timedelta(hours=hh, minutes=mm)].open.iloc[0] if len(s[s.index >= day + pd.Timedelta(hours=hh, minutes=mm)]) else np.nan
        mid = s[s.index >= day].open.iloc[0] if len(s[s.index >= day]) else np.nan           # midnight open
        r = {}
        r["yday_candle"] = sgn(y.c - y.o)                          # same way as yesterday's daily candle
        r["trend_5d"] = sgn(y.c - dd.c.iloc[-5])                   # same way as the last five sessions
        r["vs_midnight"] = sgn(px - mid)                           # above the midnight open = up
        r["fade_midnight"] = -r["vs_midnight"]                     # above the midnight open = sell (premium)
        r["vs_0830"] = sgn(px - at(8, 30)) if cut > day + pd.Timedelta(hours=8, minutes=30) else 0
        r["overnight"] = sgn(px - s.open.iloc[0])                  # same way as the session since 18:00
        r["fade_overnight"] = -r["overnight"]
        r["yday_half"] = -sgn(px - (y.h + y.l) / 2)                # under yesterday's middle = up (discount)
        r["near_yday_ext"] = sgn((y.h - px) - (px - y.l)) * -1     # toward the nearer of yesterday's high / low
        r["far_yday_ext"] = -r["near_yday_ext"]
        h60 = w.iloc[-60:]
        r["mom_60"] = sgn(px - h60.open.iloc[0])                   # same way as the last hour
        r["fade_60"] = -r["mom_60"]
        # last session extreme made: a session low made more recently than the session high = up (raid, then reverse)
        r["last_ext_reverse"] = 1 if s.low.idxmin() > s.high.idxmax() else -1
        # unswept side: yesterday's high taken this session and its low not = down next (toward the untaken side)
        th, tl = s.high.max() > y.h, s.low.min() < y.l
        r["untaken_yday"] = 0 if th == tl else (-1 if th else 1)
        wk0 = (cut - pd.Timedelta(days=(cut.dayofweek + 1) % 7)).normalize() - pd.Timedelta(hours=6)     # Sunday 18:00
        wk = w[w.index >= wk0]
        r["vs_week_open"] = sgn(px - wk.open.iloc[0]) if len(wk) else 0
        r["fade_week_open"] = -r["vs_week_open"]
        r["trend_9d"] = sgn(y.c - dd.c.iloc[0])                    # same way as the sessions in the 12-day window
        rth_y = w[(w.index >= day - pd.Timedelta(days=5)) & (w.index < day) & (w.index.hour * 60 + w.index.minute <= 974) & (w.index.hour * 60 + w.index.minute >= 570)]
        if len(rth_y) and cut >= day + pd.Timedelta(minutes=570):
            o930 = at(9, 30)
            r["fill_org"] = -sgn(o930 - rth_y.close.iloc[-1])      # toward yesterday's 16:14 close (fill the opening gap)
            r["with_org"] = -r["fill_org"]
            r["since_0930"] = sgn(px - o930) if cut > day + pd.Timedelta(minutes=575) else 0
            r["fade_since_0930"] = -r["since_0930"]
        d3 = dd.iloc[-3:]
        r["untaken_3d"] = sgn((d3.h.max() - px) - (px - d3.l.min()))   # toward the farther of the 3-day high / low
        r["fade_0830"] = -r["vs_0830"]
        for k, v in r.items():
            rec[f"{k}@{cut_name}"] = v
    rec["always_up"] = 1
    rows.append(rec)
t = pd.DataFrame(rows)
t.to_csv("runs/fidelity/side_rules_calls.csv", index=False)
out = []
half = t.date < t.date.sort_values().iloc[len(t) // 2]
for k in [k for k in t.columns if "@" in k or k == "always_up"]:
    v = t[k].fillna(0)
    said = v != 0
    ok = (v == t.his) & said
    out.append(dict(rule=k, says=int(said.sum()), right=int(ok.sum()), pct=round(100 * ok.sum() / max(said.sum(), 1)),
                    first_half=f"{int(ok[half].sum())}/{int((said & half).sum())}", second_half=f"{int(ok[~half].sum())}/{int((said & ~half).sum())}",
                    ES=f"{int(ok[t.sym == 'ES'].sum())}/{int((said & (t.sym == 'ES')).sum())}", NQ=f"{int(ok[t.sym == 'NQ'].sum())}/{int((said & (t.sym == 'NQ')).sum())}"))
o = pd.DataFrame(out).sort_values("pct", ascending=False)
o.to_csv("runs/fidelity/side_rules.csv", index=False)
print(len(t), "calls; his side: up", int((t.his == 1).sum()), "down", int((t.his == -1).sum()))
print(o.to_string(index=False))
