"""Count of the four pre-registered chart side rules C1-C4 (runs/fidelity/charts/prereg_chart_side_2026-12-03.md, with
Amendment 1).  Entries only: the only thing scored is whether the rule's side equals the side ICT said.  No outcome of any
call is read.  Process D50: this file is pushed and its hash sent to the loop reviewer before it is run on the real calls,
and it is run on them once.
    python3 runs/fidelity/chart_side.py            -> runs/fidelity/chart_side_calls.csv, chart_side.csv, chart_side.txt
    CS_CALLS=file.csv CS_TRADES=none CS_OUT=dir python3 runs/fidelity/chart_side.py     (smoke test on made-up calls)

Choices fixed here before the count (the pre-registration does not spell them out):
 1. Bars: the back-adjusted 1m file (*_1min_db).  Every rule is a comparison of prices in points, so a constant offset does
    not matter, and the adjusted file equals the call-day contract's own chart shifted by a constant; the raw file would put
    a false gap at every quarterly roll inside the 60-session / 26-week lookback.
 2. C1: W = bars in [t-45m, t), R = bars in [t-165m, t-45m) by the clock.  Nothing unless W has 20+ bars and R has 60+.
    "Back inside R" = R low <= P <= R high.
 3. C2: daily bar = 18:00 to 17:00 session with over 600 1m bars, completed before the session that holds t.  Weekly bar =
    Sunday 18:00 to Friday 17:00, completed before the week that holds t.  FVG zone = candle 1 high to candle 3 low (or
    mirror); volume imbalance zone = between the two bodies when they do not overlap.  Zone width must be > 0.  "Later bar
    traded to the midpoint" = the low-to-high range of all 1m bars from the end of the forming bar (candle 3, or the second
    bar of the imbalance) to t covers the midpoint.  Nearest = smallest |midpoint - P|.
 4. C3: G1 = last close before this week's Sunday 18:00 open to that open; G2 = last close before this session's 18:00 open
    to that open.  "Not traded since 00:00 today" = the 1m range from the later of (00:00 of t's calendar day, the gap's
    18:00 open) to t does not cover the midpoint.
 5. Random control: 200 minutes drawn with replacement (seed 20261203) from the minutes that have a bar, on the same day in
    the same window as the call: 18:00-23:59, 00:00-06:59, 07:00-09:29, 09:30-11:59, 12:00-13:29, 13:30-16:59.  2,000 draws
    of one random minute per call give the distribution of the right-count; its 95th percentile is printed.
 6. Deciding set (Amendment 1 + coordinator ruling): sets 2024, 2025, 2026, te, te2 (ids C24, C25, C26, CTE, CTS) MINUS any
    call on the same date and symbol as one of the 45 trades.  Date halves: split at the median date of the set.
 7. Bars: the pre-registration's p < 0.0125 and, beside it, p < 0.05/64 (all 64 side rules ever tried on these calls)."""
import os, re, sys
import numpy as np, pandas as pd
from scipy.stats import binomtest

NY = "America/New_York"
CALLS = os.environ.get("CS_CALLS", "runs/fidelity/draw_calls.csv")
TRADES = os.environ.get("CS_TRADES", "runs/fidelity/ict_trades.csv")
OUT = os.environ.get("CS_OUT", "runs/fidelity")
NRAND, NSIM, SEED = 200, 2000, 20261203
MINW = {"ES": 2.0, "NQ": 8.0}
WINS = [(1080, 1440), (0, 420), (420, 570), (570, 720), (720, 810), (810, 1020)]
H = pd.Timedelta(hours=1)
M = pd.Timedelta(minutes=1)


def wall(naive):
    return naive.tz_localize(NY)


class Sym:
    def __init__(self, s):
        d = pd.read_parquet(f"data/mentorship/{s}_1min_db.parquet")
        self.s = s
        self.ix = d.index
        self.ns = d.index.asi8                       # UTC ns, sorted
        self.o, self.h, self.l, self.c = (d[k].to_numpy() for k in ("open", "high", "low", "close"))
        self.cache = {}

    def pos(self, ts):                               # first bar at or after ts
        return int(np.searchsorted(self.ns, ts.value))

    def rng(self, a, b):                             # (low, high) of bars in [a, b) by position; None if empty
        if b <= a:
            return None
        return self.l[a:b].min(), self.h[a:b].max()

    def session(self, t):
        """Everything that is fixed for the session holding t: daily / weekly gaps open at the session start, ADR, G1, G2."""
        sess0 = wall((t.tz_localize(None) - 18 * H).normalize() + 18 * H)
        if sess0 in self.cache:
            return self.cache[sess0]
        p0 = self.pos(sess0)
        a = self.pos(sess0 - pd.Timedelta(days=215))
        ix = self.ix[a:p0]
        o, h, l, c = self.o[a:p0], self.h[a:p0], self.l[a:p0], self.c[a:p0]
        fr = pd.DataFrame(dict(o=o, h=h, l=l, c=c, p=np.arange(a, p0)), index=ix)
        gaps = []                                    # (mid, lo_since, hi_since) for gaps still open at sess0

        def scan(bars):                              # bars: o h l c, pend = position just after the bar's last 1m bar
            B = bars.to_dict("records")
            for i in range(1, len(B)):
                z = []
                if i >= 2:
                    if B[i - 2]["h"] < B[i]["l"]:
                        z.append((B[i - 2]["h"], B[i]["l"]))
                    if B[i - 2]["l"] > B[i]["h"]:
                        z.append((B[i]["h"], B[i - 2]["l"]))
                b1 = (min(B[i - 1]["o"], B[i - 1]["c"]), max(B[i - 1]["o"], B[i - 1]["c"]))
                b2 = (min(B[i]["o"], B[i]["c"]), max(B[i]["o"], B[i]["c"]))
                if b2[0] > b1[1]:
                    z.append((b1[1], b2[0]))
                if b2[1] < b1[0]:
                    z.append((b2[1], b1[0]))
                for lo, hi in z:
                    if hi - lo <= 0:
                        continue
                    mid = (lo + hi) / 2
                    r = self.rng(int(B[i]["pend"]), p0)
                    if r is not None and r[0] <= mid <= r[1]:
                        continue
                    gaps.append(mid)

        nv = ix.tz_localize(None)                    # wall-clock time, so daylight-saving Sundays keep 18:00
        key = (nv - 18 * H).normalize()
        dd = fr.groupby(key).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size"), pend=("p", "max"))
        dd = dd[dd.n > 600]
        dd["pend"] += 1
        adr = (dd.h - dd.l).iloc[-20:].mean() if len(dd) >= 20 else np.nan
        scan(dd.iloc[-60:])
        wk0 = wall(sess0.tz_localize(None) - pd.Timedelta(days=(sess0.dayofweek + 1) % 7))          # Sunday 18:00 of the week holding t
        wkey = key
        wkey = wkey - pd.to_timedelta((wkey.dayofweek + 1) % 7, unit="D")   # the Sunday date of each bar's week
        m = ix < wk0
        ww = fr[m].groupby(wkey[m]).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size"), pend=("p", "max"))
        ww["pend"] += 1
        scan(ww.iloc[-26:])
        og = []                                      # opening gaps: (mid, position of the gap's 18:00 open)
        for g0 in (wk0, sess0):
            q = self.pos(g0)
            if q == 0 or q >= len(self.ns) or self.ix[q] - g0 > 6 * H or g0 - self.ix[q - 1] > pd.Timedelta(days=4):
                og.append(None)
                continue
            lo, hi = sorted((self.c[q - 1], self.o[q]))
            og.append(((lo + hi) / 2, q) if hi - lo >= MINW[self.s] else None)
        out = dict(p0=p0, gaps=np.array(sorted(set(gaps))), adr=adr, og=og, ok=len(dd) >= 20)
        self.cache[sess0] = out
        return out

    def rules(self, t):
        """C1..C4 at minute t (bars strictly before t).  1 up, -1 down, 0 nothing."""
        S = self.session(t)
        pt = self.pos(t)
        if pt == 0 or not S["ok"] or t - self.ix[pt - 1] > 3 * H:
            return 0, 0, 0, 0
        P = self.c[pt - 1]
        # C1
        c1 = 0
        w0, r0 = self.pos(t - 45 * M), self.pos(t - 165 * M)
        if pt - w0 >= 20 and w0 - r0 >= 60:
            wl, wh = self.rng(w0, pt)
            rl, rh = self.rng(r0, w0)
            lo, hi = wl < rl, wh > rh
            if lo != hi and rl <= P <= rh:
                c1 = 1 if lo else -1
        # C2
        c2 = 0
        g = S["gaps"]
        if len(g):
            tr = self.rng(S["p0"], pt)
            if tr is not None:
                g = g[(g < tr[0]) | (g > tr[1])]
            g = g[g != P]
            if len(g):
                k = g[np.argmin(np.abs(g - P))]
                if abs(k - P) <= 1.5 * S["adr"]:
                    c2 = 1 if k > P else -1
        # C3
        c3 = 0
        best = None
        day0 = self.pos(t.normalize())
        for og in S["og"]:
            if og is None:
                continue
            mid, q = og
            tr = self.rng(max(day0, q), pt)
            if tr is not None and tr[0] <= mid <= tr[1]:
                continue
            if mid != P and (best is None or abs(mid - P) < abs(best - P)):
                best = mid
        if best is not None:
            c3 = 1 if best > P else -1
        c4 = c1 if c1 != 0 and c1 == (c3 if c3 != 0 else c2) else 0
        return c1, c2, c3, c4

    def window_minutes(self, t):
        m = t.hour * 60 + t.minute
        a, b = next((w for w in WINS if w[0] <= m < w[1]), (m, m + 1))        # 17:00-17:59 has no bars
        d0 = t.tz_localize(None).normalize()
        p, q = self.pos(wall(d0 + a * M)), self.pos(wall(d0 + b * M - M) + M)
        return self.ix[p:q]


RULES = ["C1", "C2", "C3", "C4"]


def main():
    rng = np.random.default_rng(SEED)
    syms = {s: Sym(s) for s in ("ES", "NQ")}
    rows = []
    c = pd.read_csv(CALLS, dtype=str).fillna("")
    for x in c.itertuples():
        if ":" not in x.ref:
            continue
        rows.append(dict(src="call", id=x.id, set=x.set, date=x.date, sym=x.sym, ref=x.ref[:5], his=1 if x.dir == "up" else -1))
    tkeys = set()
    if TRADES != "none":
        tr = pd.read_csv(TRADES, sep="|", dtype=str).fillna("")
        tkeys = set(zip(tr.date, tr.sym))
        for x in tr.itertuples():
            mt = re.match(r"(\d\d:\d\d)", x.t_entry)
            if mt:
                rows.append(dict(src="trade", id=x.id, set="45", date=x.date, sym=x.sym, ref=mt.group(1), his=1 if x.side == "long" else -1))
    rand = {k: [] for k in RULES}
    for r in rows:
        S = syms[r["sym"]]
        t = pd.Timestamp(f'{r["date"]} {r["ref"]}', tz=NY)
        v = S.rules(t)
        mins = S.window_minutes(t)
        rv = np.zeros((NRAND, 4), dtype=int)
        if len(mins):
            for j, i in enumerate(rng.integers(0, len(mins), NRAND)):
                rv[j] = S.rules(mins[i])
        for k, name in enumerate(RULES):
            r[name] = v[k]
            rand[name].append(rv[:, k])
        r["in_45"] = (r["date"], r["sym"]) in tkeys
    t = pd.DataFrame(rows)
    os.makedirs(OUT, exist_ok=True)
    t.to_csv(f"{OUT}/chart_side_calls.csv", index=False)
    R = {k: np.array(v) for k, v in rand.items()}                 # rows x NRAND
    pick = rng.integers(0, NRAND, (NSIM, len(t)))                 # one random minute per call per draw
    call = (t.src == "call").to_numpy()
    oos = call & t.set.isin(["2024", "2025", "2026", "te", "te2"]).to_numpy()
    groups = [("DECIDING: out-of-sample calls minus the 45 trades' days", oos & ~t.in_45.to_numpy()),
              ("info: out-of-sample calls, all", oos),
              ("info: in-sample calls (2022, 2023, x)", call & ~oos),
              ("info: all calls", call),
              ("info: the 45 trades with a time (rules were written from these)", (t.src == "trade").to_numpy())]
    his = t.his.to_numpy()
    out, lines = [], []
    for gname, g in groups:
        lines.append(f"\n== {gname}: {int(g.sum())} rows, he said up on {int((his[g] == 1).sum())}")
        dates = t.date[g].sort_values()
        med = dates.iloc[len(dates) // 2] if len(dates) else ""
        first = (t.date < med).to_numpy()
        for name in RULES:
            v = t[name].to_numpy()
            said = g & (v != 0)
            ok = said & (v == his)
            n, k = int(said.sum()), int(ok.sum())
            p = binomtest(k, n, 0.5, alternative="greater").pvalue if n else 1.0
            sim = R[name][np.arange(len(t))[None, :], pick]       # NSIM x rows
            sr = ((sim == his[None, :]) & (sim != 0) & g[None, :]).sum(1)
            sn = ((sim != 0) & g[None, :]).sum(1)
            r95 = float(np.percentile(sr, 95))
            up = int((said & (his == 1)).sum())
            f = lambda m: f"{int((ok & m).sum())}/{int((said & m).sum())}"
            h1, h2 = (ok & first).sum() / max((said & first).sum(), 1), (ok & ~first).sum() / max((said & ~first).sum(), 1)
            passed = n >= 40 and k > r95 and k > up and h1 > 0.5 and h2 > 0.5
            verdict = "too few to judge" if n < 40 else ("PASS" if passed and p < 0.0125 else "FAIL")
            verdict64 = "too few to judge" if n < 40 else ("PASS" if passed and p < 0.05 / 64 else "FAIL")
            rec = dict(group=gname, rule=name, says=n, right=k, pct=round(100 * k / n, 1) if n else np.nan, mirror_pct=round(100 - 100 * k / n, 1) if n else np.nan,
                       p=round(p, 5), rand95_right=r95, rand_mean_right=round(sr.mean(), 1), rand_mean_says=round(sn.mean(), 1),
                       rand_pct=round(100 * sr.sum() / max(sn.sum(), 1), 1), always_up_right=up, first_half=f(first), second_half=f(~first),
                       ES=f((t.sym == "ES").to_numpy()), NQ=f((t.sym == "NQ").to_numpy()), bar_prereg=verdict, bar_64=verdict64)
            out.append(rec)
            lines.append("  " + "  ".join(f"{a}={b}" for a, b in rec.items() if a != "group"))
    pd.DataFrame(out).to_csv(f"{OUT}/chart_side.csv", index=False)
    txt = "\n".join(lines)
    open(f"{OUT}/chart_side.txt", "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
