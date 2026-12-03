"""Improvement loop, confirmatory track rule 1 of 5 (coordinator D80; design log D84, cycle 61): the low close.

Published rule (Pagonidis 2013, "The IBS effect: mean reversion in equity ETFs", read only through a secondary summary;
size not verified against the paper): after a session that closes in the low fifth of its own range, equity indices rise
to the next close. Family: the close-location rules H1301 (with it), H1308 (fade, 2019-22) and H1310 (fade, 2016-18),
all traded 09:30 to 15:59 of the NEXT session only; the night between was never read.

    python3 runs/loop/ibs.py build      # writes table `ibs`, prints counts only
    python3 runs/loop/ibs.py power      # counts and day-clustered standard errors, no mean, no sign
    python3 runs/loop/ibs.py decide     # after cycle.py has scored the batch: both halves and the batch rule

Definitions (New York time, fixed-roll 1m bars; nothing from 2023 on is loaded, nothing before 2018-11-01):
- full session of a market: a calendar date with at least 380 one-minute bars 09:30-15:59 including the 09:30, 15:49,
  15:50 and 15:59 bars. A full date = full on all three of ES / NQ / YM. Early closes and holidays are not full dates.
- IBS of a market on a full date = (close of the 15:49 bar - session low) / (session high - session low), high and low
  over 09:30 to 15:49. The signal is the MEAN of the three markets' IBS, fixed at the 15:49 close: one bet a date.
- trade: long each market at the open of the 15:50 bar, flat at the close of the 15:49 bar of the NEXT FULL DATE. If the
  next trading day is an early close or a holiday the trade simply stays on until the next full date (column age_min =
  calendar days held; a hold of more than 5 calendar days is dropped as a data hole and counted in the build print).
- stop: 1.0 x the market's mean 09:30-15:59 range of the 20 full dates before the signal date; no target
  (swing.sim_multi: a bar that opens beyond the stop is filled at its open). Costs $5 a side, as R of that risk.
- types: `ibs_lo` mean IBS under 0.20 (the rule). `ibs_mid` mean IBS 0.40 to 0.60 (placebo).
- control rows (ctrl = 1) of a type: the SAME long trade on every other full date (all dates the type does not take), so
  the ledger's t_vs_ctrl is "better than being long on the other days", one cluster a date (reviewer part 7).
- columns (clock.COLS so gates.py and cycle.py work unchanged): r_a = the trade. r_b = the same with a 2R target
  (gate 0 only). r_c = the OVERNIGHT half: the same trade marked at the open of the next trading day's 09:30 bar (or its
  stop if hit before). r_d = r_a - r_c, the rest. r_n = r_a. height_pct = the mean IBS x 100. Only r_a is scored.
The table holds signal dates 2019-01-02 to 2022-12-29 only (exit by 2022-12-30).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import clock as CK  # noqa: E402
import swing as SW  # noqa: E402
import gates as G  # noqa: E402

OUT = E.OUT.parent / "ibs"
SYMS = ("ES", "NQ", "YM")
FIRST, LAST = "2019-01-01", "2022-12-31"
TYPES = {"ibs_lo": (-1.0, 0.20), "ibs_mid": (0.40, 0.60)}      # ibs_lo: IBS < 0.20; ibs_mid: 0.40 <= IBS <= 0.60
STOP_K, RANGE_N, MAX_HOLD = 1.0, 20, 5


def load(sym: str) -> pd.DataFrame:
    df = E.load(sym)
    return df[(df.index >= pd.Timestamp("2018-11-01", tz=df.index.tz)) & (df.index < pd.Timestamp("2023-01-01", tz=df.index.tz))]


def sessions(df1: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """One row a full session: positions of the 09:30 / 15:49 / 15:50 bars, IBS at 15:49, the 09:30-15:59 range."""
    idx = df1.index
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values
    pos = np.arange(len(idx))
    rth = (mod >= 570) & (mod <= 959)
    f = pd.DataFrame({"cal": cal[rth], "pos": pos[rth], "mod": mod[rth], "h": df1["high"].to_numpy(float)[rth],
                      "l": df1["low"].to_numpy(float)[rth], "c": df1["close"].to_numpy(float)[rth]})
    g = f.groupby("cal")
    s = pd.DataFrame({"n": g.size(), "rng": g["h"].max() - g["l"].min()})
    for name, minute in (("k930", 570), ("k1549", 949), ("k1550", 950), ("k1559", 959)):
        s[name] = f[f["mod"] == minute].set_index("cal")["pos"]
    sig = f[f["mod"] <= 949].groupby("cal")
    hi, lo = sig["h"].max(), sig["l"].min()
    s["ibs"] = (f[f["mod"] == 949].set_index("cal")["c"] - lo) / (hi - lo)
    full = s[(s["n"] >= 380) & s[["k930", "k1549", "k1550", "k1559"]].notna().all(axis=1) & s["ibs"].notna()].copy()
    full[["k930", "k1549", "k1550"]] = full[["k930", "k1549", "k1550"]].astype(int)
    return full, pd.Series(pos[mod == 570], index=cal[mod == 570])           # and every trading day's 09:30 bar


def build(bars: dict[str, pd.DataFrame] | None = None) -> dict[str, pd.DataFrame]:
    bars = bars or {s: load(s) for s in SYMS}
    SK = {s: sessions(bars[s]) for s in SYMS}
    S, K9 = {s: SK[s][0] for s in SYMS}, {s: SK[s][1] for s in SYMS}
    full = S[SYMS[0]].index
    for s in SYMS[1:]:
        full = full.intersection(S[s].index)
    full = full.sort_values()
    ibs = pd.concat([S[s].loc[full, "ibs"] for s in SYMS], axis=1).mean(axis=1)
    out, dropped, longer = {}, 0, 0
    for sym in SYMS:
        df1, ss = bars[sym], S[sym].loc[full]
        o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        k930_all = K9[sym]
        rt_cost = 2 * E.SIDE_USD / E.PT_USD[sym]
        mean_rng = ss["rng"].rolling(RANGE_N).mean().shift(1)
        rows = []
        for j in range(RANGE_N, len(full) - 1):
            d, nxt = full[j], full[j + 1]
            if not (pd.Timestamp(FIRST) <= d and nxt <= pd.Timestamp(LAST)):
                continue
            held = int((nxt - d).days)
            if held > MAX_HOLD:
                dropped += sym == SYMS[0]
                continue
            longer += (sym == SYMS[0]) and bool(k930_all.index[k930_all.index > d][0] != nxt)
            e, end = int(ss["k1550"].iloc[j]), int(ss["k1549"].iloc[j + 1])
            entry, risk = o[e], STOP_K * float(mean_rng.iloc[j])
            stop = entry - risk
            ra, xa, na, _ = SW.sim_multi(o, h, l, c, e, end, entry, stop, np.inf, 1)
            rb, xb, nb, _ = SW.sim_multi(o, h, l, c, e, end, entry, stop, entry + 2 * risk, 1)
            k9 = int(k930_all[k930_all.index > d].iloc[0])                       # the next trading day's 09:30 bar
            rc, xc, _, _ = SW.sim_multi(o, h, l, c, e, k9 - 1, entry, stop, np.inf, 1)
            if xc == 0:
                rc = (o[k9] - entry) / risk
            cost = rt_cost / risk
            v = float(ibs.loc[d])
            for typ, (lo_, hi_) in TYPES.items():
                took = (v < hi_) if typ == "ibs_lo" else (lo_ <= v <= hi_)
                rows.append((j, 0 if took else 1, typ, "ibs", 1, df1.index[e], d, 950, entry, entry, entry, v * 100, held, False,
                             risk / entry * 100, ra, xa, na, cost, rb, xb, nb, cost, 0.0, 0.0, 0.0, rc, ra - rc, ra))
        ev = pd.DataFrame(rows, columns=CK.COLS)
        ev.insert(0, "sym", sym)
        ev["date"] = pd.to_datetime(ev["date"])
        ev["session"] = "pm"
        out[sym] = ev
    x = out[SYMS[0]]
    print(f"full dates with a trade {x['date'].nunique()} ({x['date'].min().date()} to {x['date'].max().date()}); dropped for a hold over "
          f"{MAX_HOLD} days {dropped}; held past an early close or holiday {longer}; real rows a market:",
          x[x["ctrl"] == 0].groupby("type").size().to_dict(), "; median risk % of price:",
          {s: round(float(out[s]["risk_a_pct"].median()), 2) for s in SYMS}, "; median cost R:",
          {s: round(float(out[s]["cost_a"].median()), 4) for s in SYMS}, flush=True)
    return out


def table() -> pd.DataFrame:
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in SYMS], ignore_index=True)
    return ev


def _se(net: pd.Series, dates) -> tuple[float, int, int]:
    m, n, s, k = G._cl(net, dates)
    return float(np.sqrt((G._infl(m, n, s, k) ** 2).sum())), int(n), len(s)


def power():
    ev = table()
    for typ in TYPES:
        x = ev[(ev["type"] == typ) & (ev["ctrl"] == 0)]
        se, n, days = _se(x["r_a"] - x["cost_a"], x["date"].values)
        bp = float(x["risk_a_pct"].mean()) * 100
        print(f"{typ}: n {n} on {days} dates, day-clustered se {se:.4f} R (1 R is about {bp:.0f} bp of price, so se {se * bp:.1f} bp); "
              f"t 2 needs {2 * se:.3f} R = {2 * se * bp:.1f} bp net; stopped {float((x['exit_a'] == -1).mean()):.0%}; "
              f"mean cost {float(x['cost_a'].mean()):.4f} R")


def decide():
    """The batch rule on 2019-22, read from the stored table with the gates' own scorer. Run only after cycle.py."""
    ev = table()
    ev["year"] = ev["date"].dt.year
    for typ in TYPES:
        q = f"type == '{typ}'"
        r = G.evaluate(ev, q, "r_a")
        on = G.evaluate(ev, q, "r_c")
        x = ev.query(q)
        real = x[x["ctrl"] == 0]
        bp = float(real["risk_a_pct"].mean()) * 100
        print(f"{typ}: n {r['events']} dates {r['days']} net {r['r_net']:+.4f} R ({r['r_net'] * bp:+.1f} bp) t {r['t']:+.2f} | other dates long "
              f"{r['r_ctrl']:+.4f} R, difference t {r['t_vs_ctrl']:+.2f} | 2x costs {r['r_2x']:+.4f} | markets {r['mkts_pos']} years {r['yrs_pos']} | "
              f"$ {r['usd_1k']:,.0f} dd {r['dd_1k']:,.0f} | overnight half before costs {float(real['r_c'].mean()):+.4f} R "
              f"(net of the full cost {on['r_net']:+.4f}, t {on['t']:+.2f}), rest of the hold {float(real['r_d'].mean()):+.4f} R")
        if typ == "ibs_lo":
            ok = dict(t_zero=r["t"] >= 2.0, t_control=r["t_vs_ctrl"] >= 2.0, twice_costs=r["r_2x"] > 0, overnight_positive=float(real["r_c"].mean()) > 0)
            print("   batch rule:", ok, "->", "CONFIRMED on 2019-22 (report to the coordinator for the 2016-18 repeat)" if all(ok.values()) else "NOT confirmed")


if __name__ == "__main__":
    cmd = sys.argv[1:2]
    if cmd == ["build"]:
        OUT.mkdir(parents=True, exist_ok=True)
        for s, ev in build().items():
            ev.to_parquet(OUT / f"events_{s}.parquet")
            pd.DataFrame({"dow": ev["date"].dt.dayofweek.to_numpy()}).to_parquet(OUT / f"ctx_{s}.parquet")   # cycle.py wants a context file
    elif cmd == ["power"]:
        power()
    elif cmd == ["decide"]:
        decide()
    else:
        sys.exit(__doc__)
