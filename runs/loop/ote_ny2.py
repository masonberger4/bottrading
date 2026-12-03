"""Improvement loop: the New York OTE with the leg and stop switches from the fidelity check (cycle 39, D61;
docs/fidelity/ote_examples_2026-12-03.md, PR #218: `ote_ny` took 6 of ICT's 16 checkable example entries).
Everything not named here is ote_ny.py unchanged (level forms, 61.8% limit a tick through, window, scale-out exits,
costs, mirrored control). Written to .../loop/ote_ny2/events_{SYM}.parquet, one set of rows per `var`:

- 'live'   (item 1): a leg's END is a 5m high that is the highest of the last 24 5m candles (2 hours) at the close of
           the candle that registers it, not the day's high since 00:00; ORIGIN = the latest 3-candle swing low before
           it, as before. A leg's limit stays LIVE until it fills or a 1m bar trades above the leg's end, so an earlier
           leg can still fill after a later one has formed. This is `scan_live` of runs/fidelity/ote_examples.py,
           extended to the placebo levels (38.2 / 50%) and the late window; for the 61.8% / 08:30-11:00 rows it returns
           the same fills (tests/test_loop_ote_ny2.py). No order when the first 1m bar after the leg is registered
           opens at or through that level. Form A / B required, at most 2 fills a day per `type` and `tf`.
- 'noform' (item 2): 'live' without the form A / B test (`form` '-' when neither holds).
- 'nocap'  (item 3): 'noform' without the cap of 2 fills a day.
- 'live_w' and 'nocap_w' (item 4, review P3): 'live' and 'nocap' with the stop at the origin plus half the
           entry-to-origin distance (and a tick). R, costs and the scale-out are on that wider risk.
Note on 'live' as the fidelity script wrote it: an older high can become "the highest of the last 2 hours" again when a
higher candle leaves the 2-hour window, and its leg is then registered late (once per leg). It is causal (only complete
candles are read) and is kept because that is the rule that was matched to his examples.

- 'disp'   (cycle 42, D63; table ote_ny3, written alone): the leg rule the fidelity thread matched to his examples
           (docs/fidelity/part2_2026-12-03.md, `scan_disp` of runs/fidelity/ote_examples.py; 8 of 16 on his own legs).
           END = a 5m high that is the highest of the last 9 candles (45 minutes) when made; ORIGIN = the lowest low of
           the largest-bodied up candle (close minus open) among the 12 candles up to the end and of the two candles
           before it (his words: Vol. 13 "the direct displacement from this high", Vol. 14 "one clear candle"); no leg
           when that candle is not an up candle or the origin is not the lowest low up to the end. Limits stay live,
           no form A / B test, no cap. With live legs `form` 'B' compares the previous day's level with THIS leg's end,
           not with the day's high so far. Read `form` as a label only on these rows.

    python3 runs/loop/ote_ny2.py --disp          # table ote_ny3: the 'disp' rows alone, 08:30-11:00 at all three levels and 61.8% late; nine markets
    python3 runs/loop/ote_ny2.py                 # ES NQ YM and the six HistData markets
    python3 runs/loop/ote_ny2.py --power         # counts and standard errors only, no mean of any outcome
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import ote_ny as O  # noqa: E402
import xmkt as X  # noqa: E402

OUT = E.OUT.parent / "ote_ny2"
OUT3 = E.OUT.parent / "ote_ny3"                     # cycle 42 (D63): the 'disp' rows alone, so gate 0 runs on the tested rows only
LOOKBACK = 24
DISP_END, DISP_BACK = 9, 12                         # 45 and 60 minutes; picked by the fidelity thread from a 4 x 5 grid on ICT's 13 pinned legs
VARS = {"live": (True, O.CAP, 0.0), "noform": (False, O.CAP, 0.0), "nocap": (False, 10 ** 6, 0.0),
        "live_w": (True, O.CAP, 0.5), "nocap_w": (False, 10 ** 6, 0.5)}
VARS3 = {"disp": (False, 10 ** 6, 0.0)}


def scan_live(hu, lu, ou, mod, o5, h5, l5, c5, comp, ph, pre_hi, tick, need_form=True, lookback=LOOKBACK, disp=0):
    out, n5, n1 = [], len(h5), len(hu)
    swings, live, seen = [], {}, set()
    for k in range(n5):
        if k >= 2 and l5[k - 1] < l5[k - 2] and l5[k - 1] < l5[k]:
            swings.append(k - 1)
        a, b = int(comp[k]), (int(comp[k + 1]) if k + 1 < n5 else n1)
        if a >= b:
            continue
        lo = max(0, k - lookback + 1)
        q = lo + int(np.argmax(h5[lo:k + 1]))
        p = next((s for s in reversed(swings) if s < q), -1)
        if disp:                                    # 'disp': origin from the displacement candle, not the latest swing low
            d0 = max(0, q - disp + 1)
            dc = d0 + int(np.argmax((c5 - o5)[d0:q + 1]))
            a0 = max(0, dc - 2)
            p = a0 + int(np.argmin(l5[a0:dc + 1])) if c5[dc] > o5[dc] else -1
        if 0 <= p < q and (p, q) not in seen and l5[p:q + 1].min() >= l5[p] and h5[q] - l5[p] >= O.MIN_LEG * abs(h5[q]):
            seen.add((p, q))
            for typ, frac in O.LEVELS.items():
                if ou[a] > h5[q] - frac * (h5[q] - l5[p]):
                    live[(p, q, typ)] = a
        for e in range(a, b):
            for (p, q, typ), known in list(live.items()):
                org, ext = l5[p], h5[q]
                if hu[e] > ext:
                    del live[(p, q, typ)]
                    continue
                lvl = ext - O.LEVELS[typ] * (ext - org)
                if lu[e] <= lvl - tick:
                    del live[(p, q, typ)]
                    fill = min(lvl, ou[e])
                    form = "A" if ext > ph else ("B" if max(pre_hi, ext) <= ph and ph - ext <= O.FORM_B_MAX * (ext - org) else "")
                    m = mod[e]
                    tf = "ny" if O.T_NY[0] <= m < O.T_NY[1] else ("late" if O.T_LATE[0] <= m < O.T_LATE[1] else "")
                    if tf and fill - (org - tick) > 0 and (form or not need_form):
                        out.append((e, typ, tf, form or "-", fill, org, ext, p, q, known))
    return out


def scan_any(*a):
    return scan_live(*a, need_form=False)


def scan_disp(*a):
    return scan_live(*a, need_form=False, lookback=DISP_END, disp=DISP_BACK)


def build(sym: str, df1: pd.DataFrame | None = None, vars: dict = VARS) -> pd.DataFrame:
    parts = []
    for i, (var, (need_form, cap, stop_k)) in enumerate(vars.items()):
        scan = scan_disp if var == "disp" else (scan_live if need_form else scan_any)
        ev = O.build(sym, df1, scan=scan, cap=cap, stop_k=stop_k)
        ev["zid"] += (i + 1) * 10 ** 7
        ev["var"] = var
        parts.append(ev)
    return pd.concat(parts, ignore_index=True)


def power() -> None:
    def se(x: pd.DataFrame, col: str) -> float:
        net = x[col] - x["cost_a"]
        g = net.groupby(x["cdate"].values)
        infl = (g.sum() - net.mean() * g.count()) / len(x)
        return float(np.sqrt((infl ** 2).sum()))
    out = OUT3 if "--disp" in sys.argv else OUT
    for name, syms in (("ES NQ YM", X.FUT), ("FX and WTI", O.XMK)):
        ev = pd.concat([pd.read_parquet(out / f"events_{s}.parquet") for s in syms], ignore_index=True)
        ev = ev[ev["ctrl"] == 0]
        ev["cdate"] = ev["ts"].dt.tz_localize(None).dt.normalize()
        for (var, tf, typ), x in ev.groupby(["var", "tf", "type"], sort=False):
            if var not in ("nocap", "disp") and (tf, typ) != ("ny", "f618"):
                continue
            print(f"{name:<10} {var:<8} {tf:<4} {typ}: fills {len(x):>5}, dates {x['cdate'].nunique():>4}, form {x['form'].value_counts().to_dict()}, "
                  f"by market {x.groupby('sym').size().to_dict()}, median cost {x['cost_a'].median():.3f} R, standard error (R): r_i {se(x, 'r_i'):.3f}, r_a {se(x, 'r_a'):.3f}")


def no_examples() -> None:
    """Batch c42, reported beside row 1 and not counted: the model row without ICT's example weeks (2020-05-07 to
    2020-06-04), since the leg rule was fitted on those days. Run only after the batch is scored."""
    import cycle as C
    import gates as G
    ev = C.load_events(None, folder=OUT3)
    q = "tf == 'ny' and type == 'f618'"
    for label, qq in (("all of 2019-22", q), ("without 2020-05-07 to 2020-06-04", q + " and not (date >= '2020-05-07' and date <= '2020-06-04')")):
        r = G.evaluate(ev, qq, "r_i")
        print(f"{label}: n {r['events']}, net R {r['r_net']:+.3f}, t {r['t']:+.2f}")


if __name__ == "__main__":
    if "--no-examples" in sys.argv:
        no_examples()
    elif "--power" in sys.argv:
        power()
    else:
        out, vs = (OUT3, VARS3) if "--disp" in sys.argv else (OUT, VARS)
        out.mkdir(parents=True, exist_ok=True)
        for s in ([a for a in sys.argv[1:] if not a.startswith("--")] or list(X.FUT) + list(O.XMK)):
            ev = build(s, vars=vs)
            if out == OUT3:                                    # only the cells batch c42 / c43 tests, so gate 0 runs on the tested rows
                ev = ev[(ev["tf"] == "ny") | (ev["type"] == "f618")].reset_index(drop=True)
            ev.to_parquet(out / f"events_{s}.parquet")
