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
LOOKBACK = 24
VARS = {"live": (True, O.CAP, 0.0), "noform": (False, O.CAP, 0.0), "nocap": (False, 10 ** 6, 0.0),
        "live_w": (True, O.CAP, 0.5), "nocap_w": (False, 10 ** 6, 0.5)}


def scan_live(hu, lu, ou, mod, o5, h5, l5, c5, comp, ph, pre_hi, tick, need_form=True):
    out, n5, n1 = [], len(h5), len(hu)
    swings, live, seen = [], {}, set()
    for k in range(n5):
        if k >= 2 and l5[k - 1] < l5[k - 2] and l5[k - 1] < l5[k]:
            swings.append(k - 1)
        a, b = int(comp[k]), (int(comp[k + 1]) if k + 1 < n5 else n1)
        if a >= b:
            continue
        lo = max(0, k - LOOKBACK + 1)
        q = lo + int(np.argmax(h5[lo:k + 1]))
        p = next((s for s in reversed(swings) if s < q), -1)
        if p >= 0 and (p, q) not in seen and l5[p:q + 1].min() >= l5[p] and h5[q] - l5[p] >= O.MIN_LEG * abs(h5[q]):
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


def build(sym: str, df1: pd.DataFrame | None = None) -> pd.DataFrame:
    parts = []
    for i, (var, (need_form, cap, stop_k)) in enumerate(VARS.items()):
        ev = O.build(sym, df1, scan=scan_live if need_form else scan_any, cap=cap, stop_k=stop_k)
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
    for name, syms in (("ES NQ YM", X.FUT), ("FX and WTI", O.XMK)):
        ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in syms], ignore_index=True)
        ev = ev[ev["ctrl"] == 0]
        ev["cdate"] = ev["ts"].dt.tz_localize(None).dt.normalize()
        for (var, tf, typ), x in ev.groupby(["var", "tf", "type"], sort=False):
            if var != "nocap" and (tf, typ) != ("ny", "f618"):
                continue
            print(f"{name:<10} {var:<8} {tf:<4} {typ}: fills {len(x):>5}, dates {x['cdate'].nunique():>4}, form {x['form'].value_counts().to_dict()}, "
                  f"by market {x.groupby('sym').size().to_dict()}, median cost {x['cost_a'].median():.3f} R, standard error (R): r_i {se(x, 'r_i'):.3f}, r_a {se(x, 'r_a'):.3f}")


if __name__ == "__main__":
    if "--power" in sys.argv:
        power()
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        for s in ([a for a in sys.argv[1:] if not a.startswith("--")] or list(X.FUT) + list(O.XMK)):
            build(s).to_parquet(OUT / f"events_{s}.parquet")
