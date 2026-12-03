"""Improvement loop: plain DIRECTION rules built from ICT's levels and times (cycle 52, D73, under the coordinator's D72).

ICT-concept rules, NOT ICT models, no fidelity count. Every entry model stopped at the side (cycles 46-49), so this table
tests the side alone: one trade a market-day and rule, entered at the open of the 09:30 bar, direction fixed from bars
BEFORE 09:30, no entry pattern. Same columns as clock.py so gates.py and cycle.py work unchanged (tf = 'side').
Written to .../loop/side/events_{SYM}.parquet; `enrich.py --folder .../loop/side` adds the context columns.

    python3 runs/loop/side.py            # under a minute a market

Sessions run 18:00 to 17:00; "yesterday" = the session before the entry's; "overnight" = this session's bars before 09:30.
Types (long side given; the short is the mirror; no trade when the condition is not met or is two-sided):
- pd_untaken: overnight traded under yesterday's low and NOT over its high -> long, toward the untaken high (the
              remaining draw on liquidity after one side was run).
- pd2_untaken: PLACEBO, the same with the levels of the session before yesterday.
- pd_near:    overnight took neither and 09:30 opens inside yesterday's range -> toward the NEARER of the two.
- asia_raid:  02:00-05:00 traded under the 20:00-00:00 low and not over its high -> long (London ran one side of Asia).
- org_fill:   09:30 opens under yesterday's 16:14 close -> long (the opening range gap fills).
- d3:         yesterday's close is above the close three sessions before it -> long (daily order flow).
- pd20_disc:  09:30 opens in the lower half of the last 20 sessions' range -> long (discount to premium).
- pd_close:   yesterday closed in the top quarter of its own range -> long; bottom quarter -> short.
Trades: r_a stop 0.5% of price, NO target, flat at the 15:59 bar (the day's direction; costs about 0.01 R).
r_b stop 0.20%, 2R, flat 15:59. r_c stop 0.20%, 1R. r_d stop 0.20%, flat after 60 minutes. r_n stop 0.20%, 2R, flat 12:00.
- control (ctrl = 1): the same entry and trades with the direction by coin flip.
- height_pct = distance from the entry to the level that set the side, % of price (0 where there is none).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import clock as CK  # noqa: E402

OUT = E.OUT.parent / "side"
WIDE = 0.005


def sides(o, h, l, c, mod, a, e, prev, prev2, hi20, lo20, settle, c1, c4):
    """{type: (direction, distance)} for the session starting at bar a with its 09:30 bar at e. Reads bars a..e-1, o[e] and
    earlier sessions' summaries only. prev / prev2 = (high, low, close) of the one / two sessions before."""
    out = {}
    px = o[e]
    on_hi, on_lo = h[a:e].max(), l[a:e].min()
    for name, p in (("pd_untaken", prev), ("pd2_untaken", prev2)):
        if p is not None:
            up, dn = on_hi > p[0], on_lo < p[1]
            if up != dn:
                out[name] = (1, p[0] - px) if dn else (-1, px - p[1])
    if prev is not None:
        if not (on_hi > prev[0]) and not (on_lo < prev[1]) and prev[1] < px < prev[0] and prev[0] - px != px - prev[1]:
            out["pd_near"] = (1, prev[0] - px) if prev[0] - px < px - prev[1] else (-1, px - prev[1])
        rng = prev[0] - prev[1]
        if rng > 0:
            pos = (prev[2] - prev[1]) / rng
            if pos >= 0.75 or pos <= 0.25:
                out["pd_close"] = (1 if pos >= 0.75 else -1, 0.0)
    m = mod[a:e]
    asia, ldn = (m >= 1200), (m >= 120) & (m < 300)
    if asia.any() and ldn.any():
        ah, al = h[a:e][asia].max(), l[a:e][asia].min()
        up, dn = h[a:e][ldn].max() > ah, l[a:e][ldn].min() < al
        if up != dn:
            out["asia_raid"] = (1, ah - px) if dn else (-1, px - al)
    if settle == settle and px != settle:
        out["org_fill"] = (1 if px < settle else -1, abs(px - settle))
    if c1 == c1 and c4 == c4 and c1 != c4:
        out["d3"] = (1 if c1 > c4 else -1, 0.0)
    if hi20 == hi20 and px != (hi20 + lo20) / 2:
        out["pd20_disc"] = (1 if px < (hi20 + lo20) / 2 else -1, abs(px - (hi20 + lo20) / 2))
    return out


def build(sym: str, df1: pd.DataFrame | None = None, seed: int = 73) -> pd.DataFrame:
    t0 = time.time()
    df1 = E.load(sym) if df1 is None else df1
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    td = E.trade_date(idx)
    days, starts = np.unique(td, return_index=True)
    ends = np.r_[starts[1:], len(idx)]
    rt_cost = 2 * E.SIDE_USD / E.PT_USD[sym]
    rng = np.random.default_rng(seed)
    summ = [(h[a:b].max(), l[a:b].min(), c[b - 1]) for a, b in zip(starts, ends)]
    rows, zid, settle = [], 0, np.nan
    for j, (a, b) in enumerate(zip(starts, ends)):
        w = np.flatnonzero(mod[a:b] == 570)
        fl = np.flatnonzero(mod[a:b] == E.T_FLAT)
        if len(w) and len(fl) and j >= 4 and w[0] > 0:
            e, flat = a + int(w[0]), a + int(fl[0])
            noon = np.flatnonzero(mod[a:b] == 719)
            noon = a + int(noon[0]) if len(noon) else flat
            hi20 = max(s[0] for s in summ[j - 20:j]) if j >= 20 else np.nan
            lo20 = min(s[1] for s in summ[j - 20:j]) if j >= 20 else np.nan
            got = sides(o, h, l, c, mod, a, e, summ[j - 1], summ[j - 2], hi20, lo20, settle, summ[j - 1][2], summ[j - 4][2])
            entry = o[e]
            for typ, (d0, dist) in got.items():
                zid += 1
                coin = int(rng.choice((-1, 1)))
                for ctrl, d in ((0, int(d0)), (1, coin)):
                    ra, xa, na = E.simulate(h, l, c, e, flat, entry, entry - d * WIDE * entry, d, rr=1e6)
                    sb = entry - d * E.FIX_PCT * entry
                    rb, xb, nb = E.simulate(h, l, c, e, flat, entry, sb, d)
                    rc = E.simulate(h, l, c, e, flat, entry, sb, d, rr=1.0)[0]
                    rd = E.simulate(h, l, c, e, min(e + 60, flat), entry, sb, d, rr=1e6)[0]
                    rn = E.simulate(h, l, c, e, noon, entry, sb, d)[0]
                    f = [(c[min(e + m, flat)] - entry) * d / entry * 100 for m in (30, 60, 120)]
                    rows.append((zid, ctrl, typ, "side", d, idx[e], days[j], 570, entry, entry, entry, dist / entry * 100, 0, False,
                                 WIDE * 100, ra, xa, na, rt_cost / (WIDE * entry), rb, xb, nb, rt_cost / (E.FIX_PCT * entry), *f, rc, rd, rn))
        s16 = np.flatnonzero((mod[a:b] >= 570) & (mod[a:b] <= 974))
        if len(s16):
            settle = c[a + int(s16[-1])]
    ev = pd.DataFrame(rows, columns=CK.COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = "am"
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; real rows by type:", ev[ev['ctrl'] == 0].groupby('type').size().to_dict(), flush=True)
    return ev


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s).to_parquet(OUT / f"events_{s}.parquet")
