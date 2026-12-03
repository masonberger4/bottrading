"""Improvement loop, cycle 56 (design log D77, under the coordinator's D72): FADE yesterday's close location on ES / NQ / YM,
one row whose test is 2016-18 (holdout look 3 of 5, approved by the coordinator 2026-12-03 06:16 UTC).

ICT-concept rule, NOT an ICT model, no fidelity count. SELECTED AFTER THE FACT: it is the mirror of cycle 52's H1301
(pd_close, "with yesterday's close location", t -2.1 on 2019-22), so its 2019-22 row is a description and decides nothing.

    python3 runs/loop/closefade.py build              # table .../loop/closefade, then enrich.py --folder on it
    python3 runs/loop/closefade.py power BATCH.json   # counts and standard errors of both periods, NO mean and NO sign
    python3 runs/loop/closefade.py score BATCH.json   # ONCE: 2019-22 rows through cycle.py, then the 2016-18 look

Types (side.py's table, same entry and trades: 09:30 open, r_a = stop 0.5% of price, no target, flat 15:59):
- pd_close_fade:  yesterday closed in the top quarter of its own range -> SHORT; bottom quarter -> long.
- pd2_close_fade: PLACEBO, the same with the close location of the session BEFORE yesterday.
- control (ctrl = 1): the same entry and trade with the side by coin flip.
The table holds these two types only and no bar from 2023 on, so the score cannot read another rule's 2016-18 rows or any
2023-26 row. side.py's own table is not touched (its coin flips, and so the audit of H1294-H1301, would change).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import gates as G  # noqa: E402
import side as SD  # noqa: E402

OUT = E.OUT.parent / "closefade"


def sides(o, h, l, c, mod, a, e, prev, prev2, hi20, lo20, settle, c1, c4):
    """Same signature as side.sides: reads only the summaries (high, low, close) of the two sessions before the entry's."""
    out = {}
    for name, p in (("pd_close_fade", prev), ("pd2_close_fade", prev2)):
        if p is not None and p[0] - p[1] > 0:
            pos = (p[2] - p[1]) / (p[0] - p[1])
            if pos >= 0.75 or pos <= 0.25:
                out[name] = (-1 if pos >= 0.75 else 1, 0.0)
    return out


def build(sym: str, df1=None, seed: int = 77):
    keep = SD.sides
    SD.sides = sides                                   # side.build's loop, entries and trades, with this module's two rules
    try:
        if df1 is None:
            df1 = E.load(sym)
            df1 = df1[df1.index < pd.Timestamp("2023-01-01", tz=df1.index.tz)]     # 2023-26 is never built into this table
        return SD.build(sym, df1, seed)
    finally:
        SD.sides = keep


def main(argv: list[str]) -> None:
    if argv[0] == "build":
        OUT.mkdir(parents=True, exist_ok=True)
        for s in (argv[1:] or ["ES", "NQ", "YM"]):
            build(s).to_parquet(OUT / f"events_{s}.parquet")
        return
    import cycle as CY
    batch = json.loads(Path(argv[1]).read_text())
    prim, plac = batch["hypotheses"]
    ev = CY.load_events(folder=OUT)
    if argv[0] == "power":
        for period in ("discovery", "extra"):
            a, b = G.PERIODS[period]
            for hyp in (prim, plac):
                s = ev[(ev["date"] >= a) & (ev["date"] <= b) & ~ev["pre"] & (ev["ctrl"] == 0)].query(hyp["query"])
                net = (s["r_a"] - s["cost_a"]).to_numpy()
                dev = net - net.mean()
                by = np.bincount(np.unique(s["date"].values, return_inverse=True)[1], weights=dev)
                print(f"{period:9s} {hyp['query']:28s} trades {len(s):5d} days {len(by):4d} day-clustered se {np.sqrt((by ** 2).sum()) / len(s):.4f} R")
        return
    if argv[0] != "score":
        sys.exit(__doc__)
    led = G.Ledger()
    if any(r["period"] == "extra" and r["query"] == prim["query"] and (r.get("table") or "") == "closefade" for r in led.rows):
        sys.exit("the 2016-18 look for this row is already in the ledger: it is scored once")
    CY.run(argv[1])                                    # exits unless the batch is committed and pushed; 2019-22 rows, N + 2
    led = G.Ledger()
    row = led.test(ev, prim, cycle=batch["cycle"], stage=batch["stage"], period="extra", table="closefade")
    pl = G.evaluate(ev, plac["query"], "r_a", "extra")
    rule = batch["rule"]
    mk, yr = (int(row[k].split("/")[0]) for k in ("mkts_pos", "yrs_pos"))
    checks = {
        f"net R above zero with a day-clustered t of at least {rule['t_min']}": row["r_net"] > 0 and row["t"] >= rule["t_min"],
        f"beats the coin-flip side at t {rule['t_ctl_min']}": row["t_vs_ctrl"] >= rule["t_ctl_min"],
        "positive at twice the costs": row["r_2x"] > 0,
        "positive on 3 of 3 markets": mk == 3,
        f"positive in at least {rule['yrs_min']} of 3 years": yr >= rule["yrs_min"],
        f"at least {rule['placebo_gap']} R better than its placebo": row["r_net"] - pl["r_net"] >= rule["placebo_gap"],
        "the ledger's look rule (gate 4: positive, 2 of 3 markets, at least half the 2019-22 R)": row["verdict"] == "pass",
    }
    print(f"2016-18 {row['id']} n {row['events']} days {row['days']} R {row['r_net']:+.3f} t {row['t']:+.2f} coin {row['r_ctrl']:+.3f} vs coin t {row['t_vs_ctrl']:+.2f} "
          f"mk {row['mkts_pos']} yr {row['yrs_pos']} 2x {row['r_2x']:+.3f} ${row['usd_1k']:,.0f} dd ${row['dd_1k']:,.0f} ledger: {row['verdict']} {row['note']}")
    print(f"2016-18 placebo n {pl['events']} R {pl['r_net']:+.3f} t {pl['t']:+.2f} vs coin t {pl['t_vs_ctrl']:+.2f} mk {pl['mkts_pos']} yr {pl['yrs_pos']}")
    print("VERDICT on 2016-18:", "holds" if all(checks.values()) else "does not hold")
    print("\n".join(f"{'MET' if ok else 'NOT MET'}: {k}" for k, ok in checks.items()))
    print(f"N = {led.n}, looks outside 2019-22: {led.holdout_looks} of {G.HOLDOUT_LOOKS}")


if __name__ == "__main__":
    main(sys.argv[1:])
