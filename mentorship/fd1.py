"""Fidelity switches #1 (docs/fidelity/part3_2026-12-03.md section 1e, items 2 to 4): entries ICT takes in his dated video trades that the sweep
machine cannot arm. All off by default; each is fitted on the handful of trades named below, so a count on those trades is a fit, not evidence.

- `continuation_entry` (fitted on 11: E10, E13, E15, E16, E17, E18, E19, E20, E24, N02, L01): after a session's FIRST shift on a side, each new
  fair value gap completed in that direction arms a resting limit at its near edge with NO new sweep, until the session's draw is met (the final
  target of the first order armed after the shift is traded) or the low the shift came from is traded through.
- `reentry_after_exit` (int, re-entries per session slot; fitted on 5: E20, E24 and the 2023-05-04 shorts): after a trade closes (stop or target)
  the slot re-opens and the same side arms on the next gap completed after the exit bar, again with no new sweep.
- `fd1_draw` ("order" as built / "off") and `reentry_until_fill` (part 7): the traces of L01 and N13 showed the continuation idea ending 1 to 3 bars
  after the shift (the "draw" is the first order's last rung, a few points away with min_draw_pts=0) and the one re-entry order being dropped
  unfilled by run_cancel. "off" keeps the idea until the shift's low is traded through; reentry_until_fill lets each newer gap arm again.
- `release_entry` (fitted on 4: E25, N07, N04, N05; FIDELITY THIN): a bar that opens at 08:30 or 14:00 on a jobs / CPI / FOMC day, runs a pool
  and closes back above it arms an entry at that bar's close (the next bar fills it), stop under the bar's low.

[our interpretation] the stop of a gap entry is one pad under the low of the gap's three candles; he does not give one rule for it.
Conventions as everywhere: side space (shorts run mirrored prices), a bar is used only after it closes, a gap only from the bar that completes it.
"""
from __future__ import annotations

import numpy as np

HITS: dict = {}          # test hook: {name: number of calls}


def hit(name: str) -> None:
    HITS[name] = HITS.get(name, 0) + 1


def _S():
    from . import strategy as S
    return S


def any_on(p) -> bool:
    return bool(p.continuation_entry or p.reentry_after_exit or p.release_entry)


def _notes(sd) -> dict:
    return sd.__dict__.setdefault("_fd1_shift", {})


def note_shift(sd, sw, session: str, brk_i: int) -> None:
    """strategy._scan_core, at the structure break: remember the session's first shift on this side."""
    d = _notes(sd)
    if session in d and not d[session].get("dead"):
        return
    d[session] = dict(broke=int(brk_i), ext=float(sw["ext"]), ext_i=int(sw["ext_i"]), name=sw.get("name", "continuation"), level=float(sw["level"]),
                      smt=sw.get("smt"), smt2=sw.get("smt2"), draw=None, sent=set())
    hit("note_shift")


def note_order(sd, session: str, o: dict) -> None:
    """strategy._scan: the first order armed after the shift fixes the session's draw (its final target) and marks its own gap as used."""
    n = _notes(sd).get(session)
    if n is None or not isinstance(o, dict):
        return
    if o.get("fvg_i") is not None:
        n["sent"].add(int(o["fvg_i"]))
    lv = [float(x) for x in (o.get("levels") or []) if x is not None]
    if n["draw"] is None and lv:
        n["draw"] = max(lv)


def after_close(ctx, tr, done, key, state, p, i) -> None:
    """strategy._after_close: reentry_after_exit re-opens the slot and remembers the side and the exit bar."""
    if not p.reentry_after_exit or ctx is None or i is None or done is None:
        return
    S = _S()
    if p.reentry_until_fill:
        (ctx.__dict__.get("_fd1_re") or {}).pop(tr.session, None)      # the re-entry this trade filled from is over (a new one opens below when the count allows)
    n_ = state.setdefault("fd1_re_n", {})
    if n_.get(key, 0) >= int(p.reentry_after_exit) or state.get("day_done") or S._MG.blocked_now(state, tr.session):
        return
    n_[key] = n_.get(key, 0) + 1
    done[key] = False
    ctx.__dict__.setdefault("_fd1_re", {})[tr.session] = dict(sign=1 if tr.side == "long" else -1, i=int(i))
    hit("reentry_open")


def _gap_order(ctx, sd, i, p, session, risk_mult, g, n, kind):
    S = _S()
    l, h = sd.l, sd.h
    entry = float(g.top)                                         # the near edge of a bullish gap (side space)
    stop = float(l[max(0, g.i - 2):g.i + 1].min()) - p.pad       # [our interpretation] under the gap's three candles
    if n is not None:
        ext, ext_i, broke, name, level, smt, smt2 = n["ext"], n["ext_i"], n["broke"], n["name"], n["level"], n["smt"], n["smt2"]
    else:                                                        # a re-entry after a trade that came from no shift: the session's low so far stands in
        a = max(0, getattr(ctx, "start", 0) or 0, i - 120)
        ext_i = a + int(np.argmin(l[a:i + 1]))
        ext, broke, name, level, smt, smt2 = float(l[ext_i]), int(g.i), "reentry", float(l[ext_i]), None, None
    if p.fd1_stop == "ext":                                      # part 5: under the leg's extreme, never tighter than the gap stop
        stop = min(stop, float(ext) - p.pad)
    sw = dict(session=session, name=name, level=level, key="fd1_" + kind, ext=ext, ext_i=ext_i, broke=broke, sweep_i=ext_i, smt=smt, smt2=smt2)
    tags = dict(unicorn=False, fvg_bottom=float(g.bottom), fvg_ce=float((g.top + g.bottom) / 2), fvg_i=int(g.i), entry_kind=kind, mitigation=False,
                propulsion=False, lv_tags=["fd1_" + kind])
    o = S._finish_order(ctx, sd, i, p, session, sw, entry, stop, risk_mult, float(h[ext_i:i + 1].max()), tags, skip_leg_pd=True)
    if o is not None:
        hit(kind + "_order")
    return o


def cont_order(ctx, sd, i: int, p, session: str, risk_mult: float):
    """The newest untouched gap completed after the session's first shift (continuation_entry) or after the last exit of this side
    (reentry_after_exit) arms a limit at its near edge. One order per gap."""
    l, h = sd.l, sd.h
    n = _notes(sd).get(session)
    if n is not None and not n.get("dead"):
        if float(l[n["broke"]:i + 1].min()) < n["ext"] - 1e-9:
            n["dead"] = True                                     # the low the shift came from was traded through: the idea is over
            hit("cont_dead_low")
        elif p.fd1_draw == "order" and n["draw"] is not None and float(h[n["broke"]:i + 1].max()) >= n["draw"] - 1e-9:
            n["dead"] = True                                     # the session's draw is met
            hit("cont_dead_draw")
    live = n is not None and not n.get("dead")
    re = (ctx.__dict__.get("_fd1_re") or {}).get(session) if p.reentry_after_exit else None
    if re is not None and re["sign"] != sd.sign:
        re = None
    sent = n["sent"] if n is not None else sd.__dict__.setdefault("_fd1_sent", {}).setdefault(session, set())
    for g in sorted(sd.gaps, key=lambda z: -z.i):
        if g.i > i or g.i in sent:
            continue
        kind = None
        if re is not None and g.i > re["i"]:
            kind = "reentry"
        elif p.continuation_entry and live and g.i - 2 >= n["broke"]:
            kind = "continuation"
        if kind is None:
            break                                                # older gaps cannot qualify either
        if g.i < i and float(l[g.i + 1:i + 1].min()) <= g.top + 1e-9:
            continue                                             # already traded into: the limit's moment has passed
        sent.add(g.i)
        o = _gap_order(ctx, sd, i, p, session, risk_mult, g, n if live else None, kind)
        if o is not None:
            if n is not None:
                note_order(sd, session, o)
            if kind == "reentry" and not p.reentry_until_fill:
                ctx.__dict__["_fd1_re"].pop(session, None)       # one order per re-entry (reentry_until_fill: the newer gaps keep arming until a trade closes again)
            return o
    return None


def release_order(ctx, sd, i: int, p, session: str, risk_mult: float):
    """release_entry: the 08:30 / 14:00 bar of a jobs / CPI / FOMC day ran a pool (a low of the last 60 minutes) and closed back above it:
    entry at its close on the next bar, stop one pad under its low."""
    S = _S()
    if not (S.events(ctx.day) & {"jobs", "cpi", "fomc"}):
        return None
    t = int(ctx.t[i])
    if not any(t0 <= t < t0 + 5 for t0 in p.release_entry_times):
        return None
    sent = sd.__dict__.setdefault("_fd1_rel", set())
    t0 = next(x for x in p.release_entry_times if x <= t < x + 5)
    if (session, t0) in sent:
        return None
    l, c = sd.l, sd.c
    a = max(0, i - max(1, 60 // ctx.tf))
    if a >= i:
        return None
    pool = float(l[a:i].min())
    if not (l[i] < pool - 1e-9 and c[i] > pool):
        return None
    sent.add((session, t0))
    sw = dict(session=session, name="release_run", level=pool, key="fd1_release", ext=float(l[i]), ext_i=i, broke=i, sweep_i=i, smt=None, smt2=None)
    tags = dict(unicorn=False, fvg_bottom=float(l[i]), fvg_ce=float(c[i]), entry_kind="release", mitigation=False, propulsion=False,
                lv_tags=["fd1_release"])
    o = S._finish_order(ctx, sd, i, p, session, sw, float(c[i]), float(l[i]) - p.pad, risk_mult, float(sd.h[i]), tags, skip_leg_pd=True)
    if o is not None:
        hit("release_order")
    return o


def extra(ctx, sd, i: int, p, session: str, risk_mult: float):
    o = None
    if p.release_entry:
        o = release_order(ctx, sd, i, p, session, risk_mult)
    if o is None and (p.continuation_entry or p.reentry_after_exit):
        o = cont_order(ctx, sd, i, p, session, risk_mult)
    return o
