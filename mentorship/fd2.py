"""Fidelity switches fd2 (docs/fidelity/part8_prereg_2026-12-03.md): two "wait" gates of the sweep machine, both off by default and both
[our construction] - ICT states no minute count and no "skip the first setup" rule in his dated trades. They were pre-registered after the
leg-extreme measurement of part 8 (his entry comes a median 25 minutes after the leg's extreme; the engine's first sweep a median 7 minutes
before it) and are counted on his 45 dated trades only.

- `sweep_hold_min` (minutes): the machine arms nothing - no order block order, no shift, no gap order - until the sweep's extreme has stood
  N minutes with no new low. A new low restarts the count (strategy._scan_core resets the sweep on it). The sweep itself is kept.
- `sweep_second`: the first setup the machine arms in a session on a side is not sent; its sweep extreme is remembered. After that an order
  is sent only when its own sweep extreme is beyond the remembered one (a later run took the first setup's low).

Conventions as everywhere: side space (shorts run mirrored prices, so "low" reads for both sides), a bar is used only after it closes.
"""
from __future__ import annotations

HITS: dict = {}          # test hook: {name: number of calls}


def hit(name: str) -> None:
    HITS[name] = HITS.get(name, 0) + 1


def holding(sw, i: int, p, tf: int) -> bool:
    """strategy._scan_core, after the new-low reset: True while the sweep extreme is younger than sweep_hold_min minutes."""
    bars = -(-int(p.sweep_hold_min) // max(1, int(tf)))          # minutes -> bars of this frame, rounded up
    if i - int(sw["ext_i"]) < bars:
        hit("hold_wait")
        return True
    return False


def second_gate(sd, session: str, o):
    """strategy._scan, on an order of the sweep machine: drop the session's first setup on this side (remember its sweep extreme), then pass
    only orders whose sweep extreme is beyond it."""
    if not isinstance(o, dict) or o.get("ext") is None:
        return o
    d = sd.__dict__.setdefault("_fd2_first", {})
    ext = float(o["ext"])
    if session not in d:
        d[session] = ext
        hit("second_skip_first")
        return None
    if ext < d[session] - 1e-9:
        hit("second_pass")
        return o
    hit("second_skip_same")
    return None
