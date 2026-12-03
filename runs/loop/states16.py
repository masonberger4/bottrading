"""Improvement loop: batch c45's 16 combined states of H0188 on one period, without touching the ledger (D65).

    python3 runs/loop/states16.py extra        # 2016-18: already seen for H0188, diagnosis only
    python3 runs/loop/states16.py discovery    # 2019-22: the same numbers the ledger rows hold

Never run with `holdout`: that is a counted look only the coordinator can allow.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import gates as G  # noqa: E402
from cycle import load_events  # noqa: E402

if __name__ == "__main__":
    period = sys.argv[1]
    assert period in ("extra", "discovery"), "no holdout look from this script"
    batch = json.loads((Path(__file__).resolve().parent / "batches" / "c45_h0188_states.json").read_text())
    ev = load_events(["15m"], folder=E.OUT.parent / "regime")
    base = G.evaluate(ev, "tf == '15m' and swept == 1", "r_l", period)
    print(f"{period}: H0188 all {base['events']} trades, net {base['r_net']:+.4f} R, t {base['t']:+.2f}")
    for h in batch["hypotheses"]:
        r = G.evaluate(ev, h["query"], "r_l", period)
        if not r["events"]:
            print(f"{h['name'][7:]:<62} n      0")
            continue
        a = G.added_edge(ev, h["query"], h["parent_query"], "r_l", period)
        print(f"{h['name'][7:]:<62} n {r['events']:>5} days {r['days']:>4} net {r['r_net']:+.3f} R t {r['t']:+.2f} 2x {r['r_2x']:+.3f} ${r['usd_1k']:>10,.0f} dd ${r['dd_1k']:>9,.0f} "
              f"rest {a.get('r_rest', float('nan')):+.3f} t_vs_rest {a.get('t_vs_rest', float('nan')):+.2f}{'  (under 300: too small to judge)' if r['events'] < 300 else ''}")
