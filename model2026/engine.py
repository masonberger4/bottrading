"""The simulator: one session at a time, one 1-minute bar at a time.

Order of work on each bar: (1) mark pools taken and the daily draw met, (2) manage the open position (stop first,
then targets, then the time test, then with `Config.manage` the L12 layer on the bar's close: the early partial and
the stop's next step), (3) try to fill resting orders, (4) let the detectors read the closed bar and place orders
for the next one, (5) close anything still open at its exit minute.

Fills are deliberately unkind: a limit fills only when price trades THROUGH it, a stop order gives up a tick, when a
bar touches both the stop and a target the stop is taken, and a position can be stopped on the bar it was opened.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import cal as calmod
from .arrays import DayArrays
from .config import GATES, Config
from .context import NARROW, Context, DayCtx, near_levels
from .data import Bars
from .setups import SETUPS, Signal, add_signal

START_T = 420        # [ICT R5.4] 07:00 is the start
# Gates an S9 add takes from the position it is added to: the idea, its day and its level are the parent's. The add's
# own array (L08), stop (L10), target (L11), size (L14), fill minute (L03) and half of the run (L16d) are scored anew.
ADD_INHERITS = ("L01_regime", "L01_january", "L13_calendar", "L04_bias", "L04_side", "L06_level", "L13_done",
                "L16a_calendar", "L16b_level", "L16e_after_stop")


@dataclass
class Order:
    sig: Signal
    i: int               # bar whose close placed it
    gates: dict
    n: int
    feat: dict


@dataclass
class Position:
    od: Order
    i_in: int
    entry: float
    stop: float
    d0: float
    t1_px: float | None = None     # exit price of the first leg once the first target is filled
    in_gap: int = 0
    mfe: float = 0.0
    mae: float = 0.0
    is_add: bool = False           # an S9 add riding on the open position
    n_adds: int = 0                # adds placed on this position (filled or resting)
    legs: list = field(default_factory=list)   # (share of the position, exit price) of each partial already taken
    rem: float = 1.0               # share still open
    early_px: float | None = None  # [L12 v0.5] exit price of the early partial
    early_i: int = -1
    steps: int = 0                 # [L12 v0.5] stop steps taken on closes
    moved: bool = False            # [L12 v0.5] the stop has left its first place


@dataclass
class DayState:
    fails: int = 0
    stops: int = 0
    last_stop_side: int = 0
    reversal_used: bool = False
    target_met: bool = False
    draw_met: bool = False


def _to_ticks(sig: Signal, tick: float) -> None:
    """Order prices on the tick grid, each rounded the unkind way: a limit deeper, a stop entry later, the
    protective stop wider. Targets go to the nearest tick."""
    dn, up = (lambda x: math.floor(x / tick + 1e-9) * tick), (lambda x: math.ceil(x / tick - 1e-9) * tick)
    buy = sig.side > 0
    if sig.kind == "limit":
        sig.px = dn(sig.px) if buy else up(sig.px)
    else:
        sig.px = up(sig.px) if buy else dn(sig.px)
    sig.stop = dn(sig.stop) if buy else up(sig.stop)
    sig.targets = [round(x / tick) * tick for x in sig.targets]


class Engine:
    def __init__(self, bars: Bars, cfg: Config | None = None, cal=None):
        self.b, self.cfg = bars, cfg or Config()
        self.cal = cal or calmod.Calendar()
        self.ctxs = Context(bars, self.cal, self.cfg)
        self.trades: list[dict] = []
        self.signals: list[dict] = []
        self.dayrows: list[dict] = []

    def cover_pts(self, px: float) -> float:
        """[L12 v0.5; ICT R12.21 "covers commissions"] Points beyond the entry at which a stop-out pays the round
        trip: the Schwab micro round trip in points with NQ at `ref_px_now`, scaled to the day's price `px` and
        rounded up to a tick. 2.75 points at 25,000."""
        cfg = self.cfg
        pts = 2 * (cfg.comm_side + cfg.fee_side_micro) / cfg.usd_pt_micro * px / cfg.ref_px_now
        return max(math.ceil(pts / cfg.tick - 1e-9), 1) * cfg.tick

    # ------------------------------------------------------------------ gates
    def _gates(self, sig: Signal, ctx: DayCtx, t: int, st: DayState):
        cfg = self.cfg
        tol = cfg.level_tol_frac * ctx.px
        d = abs(sig.px - sig.stop)
        g: dict[str, tuple] = {}
        g["L01_regime"] = (not ctx.hr, f"{ctx.hr_overlap:.2f}")
        g["L01_january"] = (not (cfg.skip_january and ctx.day.date.month == 1), "")
        g["L03_calendar"] = calmod.gate_l03(ctx.tags, t, cfg)
        g["L13_calendar"] = calmod.gate_l13_calendar(ctx.tags)
        g["L04_bias"] = (bool(ctx.bias) and not math.isnan(ctx.draw), ctx.draw_name)
        g["L04_side"] = (sig.side == ctx.bias, "")
        lv = near_levels(ctx.levels_at(t), sig.zone[0], sig.zone[1], tol)
        own = {"S20": {"proj"}}.get(sig.setup, set()) | set(sig.own)   # a level cannot vouch for itself
        lv = [x for x in lv if x.kind not in own]
        g["L06_level"] = (bool(lv), lv[0].name if lv else "")
        nar = [x for x in lv if x.kind in NARROW]
        g["L16b_level"] = (bool(nar), nar[0].name if nar else "")
        disp = sig.feat.get("disp", np.nan)
        g["L08_array"] = (bool(sig.feat.get("broke", True)) and (math.isnan(disp) or disp >= cfg.disp_k), "")
        g["L10_stop"] = (d <= cfg.stop_max_frac * ctx.px, f"{d:.2f}")
        rr = abs(sig.targets[0] - sig.px) / d if sig.targets and d > 0 else 0.0
        ok_dir = bool(sig.targets) and (sig.targets[0] - sig.px) * sig.side > 0
        g["L11_target"] = (ok_dir and rr >= cfg.min_rr, f"{rr:.2f}")
        g["L13_done"] = (not ((st.target_met or st.draw_met) and cfg.done_after_target)
                         and st.fails < cfg.max_failed_arrays, "")
        rt = 2 * (cfg.comm_side + cfg.fee_side_micro)
        n = int((cfg.account_usd * cfg.risk_frac) // (d * cfg.usd_pt_micro + rt)) if d > 0 else 0
        g["L14_size"] = (n >= 1, str(n))
        g["L16a_calendar"] = calmod.gate_l16a(ctx.tags, ctx.weekday, cfg)
        if st.stops == 0:
            ok = True
        elif cfg.after_stop_mode == "other_side_once":
            ok = st.stops == 1 and not st.reversal_used and sig.side == -st.last_stop_side
        else:
            ok = False
        g["L16e_after_stop"] = (ok, "")
        g["L16d_add_half"] = (True, "")                        # set by the engine for an S9 add
        feat = dict(n_levels=len(lv), level=lv[0].name if lv else "", level_kinds="|".join(sorted({x.kind for x in lv})),
                    rr1=rr, in_macro=(t % 60 >= 50 or t % 60 <= 10))
        return g, max(1, min(n, cfg.max_micros)), feat

    def _blocked(self, sig: Signal, g: dict) -> list:
        return [k for k in GATES if not g[k][0] and self.cfg.enforced(k) and (k != "L04_side" or sig.needs_side)]

    # ------------------------------------------------------------------ one session
    def run_day(self, k: int):
        cfg, b = self.cfg, self.b
        ctx = self.ctxs.build(k)
        if ctx is None:
            return
        day = ctx.day
        s = slice(day.i0, day.i1)
        o, h, l, c, t = b.o[s], b.h[s], b.l[s], b.c[s], b.t[s]
        n = len(o)
        A = DayArrays(o, h, l, c, cfg, ctx.px)
        i930 = int(np.searchsorted(t, 570))
        first = next((g for g in A.gaps if g.i - 2 >= i930 and g.broke), None)
        if first:
            self.ctxs.fpg_prev[k] = (first.lo, first.hi)        # read by tomorrow's levels only
        i_start = int(np.searchsorted(t, START_T))
        st = DayState()
        slip, thr = cfg.slip_ticks * cfg.tick, cfg.limit_through_ticks * cfg.tick
        cover = self.cover_pts(ctx.px)
        # pools and the draw before 07:00: a pool marked earlier can already be gone
        for p in ctx.pools:
            a = int(np.searchsorted(t, p.t_known))
            if a < i_start:
                hit = np.flatnonzero(h[a:i_start] > p.px) if p.side > 0 else np.flatnonzero(l[a:i_start] < p.px)
                if len(hit):
                    p.taken_t = int(t[a + hit[0]])
        if ctx.bias and not math.isnan(ctx.draw) and i_start > 0:
            st.draw_met = bool(h[:i_start].max() >= ctx.draw) if ctx.bias > 0 else bool(l[:i_start].min() <= ctx.draw)
        setups = [SETUPS[x](ctx, A, t, cfg) for x in cfg.setups if x != "S9"]
        do_adds = "S9" in cfg.setups
        orders: list[Order] = []
        pos: Position | None = None
        adds: list[Position] = []          # S9 adds riding on `pos`
        add_orders: list[Order] = []
        n_tr0 = len(self.trades)

        def close(P, i, px, reason):
            nonlocal pos
            od, sig = P.od, P.od.sig
            side = sig.side
            rr = lambda x: (x - P.entry) * side / P.d0
            leg1 = P.t1_px if P.t1_px is not None else px
            r1, r2 = rr(leg1), rr(px)
            two = len(sig.targets) > 1
            rg = sum(f * rr(x) for f, x in P.legs) + P.rem * r2    # every partial already taken, then what is left
            cm = 2 * (cfg.comm_side + cfg.fee_side_micro) / cfg.usd_pt_micro / P.d0
            ci = 2 * (cfg.comm_side + cfg.fee_side_mini) / cfg.usd_pt_mini / P.d0
            nn = od.n
            # whole micros: one off at the early partial when there are two or three [ICT R12.5: none with one]
            n0 = 1 if (P.early_px is not None and nn >= cfg.min_micros_for_partial) else 0
            m = nn - n0
            n1 = m if (not two or m < cfg.min_micros_for_partial) else int(m * cfg.partial_frac + 0.5)
            usd = ((n0 * rr(P.early_px) if n0 else 0.0) + n1 * r1 + (m - n1) * r2) * P.d0 * cfg.usd_pt_micro \
                - nn * 2 * (cfg.comm_side + cfg.fee_side_micro)
            rec = dict(date=day.date, setup=sig.setup, side=side, t_signal=int(t[od.i]), t_in=int(t[P.i_in]),
                       t_out=int(t[i]), entry=P.entry, stop=P.entry - side * P.d0, d0=P.d0,
                       d0_frac=P.d0 / ctx.px, t1=sig.targets[0], t2=sig.targets[1] if two else np.nan,
                       exit=px, reason=reason, hit_t1=P.t1_px is not None, R_gross=rg, R_micro=rg - cm,
                       R_mini=rg - ci, R_micro_now=rg - cm * ctx.px / cfg.ref_px_now, n_micros=nn, usd_micro=usd, mfe_R=P.mfe / P.d0, mae_R=P.mae / P.d0,
                       weekday=ctx.weekday, month=day.date.month, year=day.date.year, bias=ctx.bias,
                       bias_age=ctx.bias_age, with_bias=side == ctx.bias, hr_overlap=ctx.hr_overlap,
                       draw=ctx.draw_name, tags="|".join(sorted(ctx.tags)), stops_before=st.stops,
                       trade_no=len(self.trades) - n_tr0 + 1,
                       m_early=P.early_px is not None, m_early_px=P.early_px if P.early_px is not None else np.nan,
                       m_early_t=int(t[P.early_i]) if P.early_px is not None else -1, m_steps=P.steps, m_stop=P.stop)
            rec.update({f"f_{a}": v for a, v in {**sig.feat, **od.feat}.items()})
            rec.update({f"g_{a}": bool(v[0]) for a, v in od.gates.items()})
            self.trades.append(rec)
            if reason == "stop":
                st.fails += 1
                if not P.is_add:                                # an add stopped inside a live run is a failed array,
                    st.stops += 1                               # not a stop-out of the idea (L16e reads the parent)
                    st.last_stop_side = side
            if reason in ("target", "target2"):
                st.target_met = True
            if P.is_add:
                adds.remove(P)
            else:
                pos = None

        def move_stop(P, level):
            """Tighten only: "never never never want to pull the stop back" [ICT R12.2]."""
            side = P.od.sig.side
            if (level - P.stop) * side > 0:
                P.stop, P.moved = level, True

        def manage(P, i):
            """One open position on bar `i`: the stop first, then the targets, then the time test; with `cfg.manage`
            the L12 layer then reads the bar's close (early partial, the stop's next step) for the next bar."""
            sig, side = P.od.sig, P.od.sig.side
            P.mfe = max(P.mfe, (h[i] - P.entry) if side > 0 else (P.entry - l[i]))
            P.mae = max(P.mae, (P.entry - l[i]) if side > 0 else (h[i] - P.entry))
            if (l[i] <= P.stop) if side > 0 else (h[i] >= P.stop):
                px = (min(P.stop, o[i]) if side > 0 else max(P.stop, o[i])) - side * slip
                close(P, i, px, "be_stop" if P.t1_px is not None else ("trail_stop" if P.moved else "stop"))
                return
            tg = sig.targets
            cost = P.entry + side * cover
            reach = lambda T: (h[i] >= T + thr) if side > 0 else (l[i] <= T - thr)
            if P.t1_px is None and tg and reach(tg[0]):
                if len(tg) > 1:
                    P.t1_px = tg[0]
                    f = P.rem * cfg.partial_frac
                    P.legs.append((f, tg[0]))
                    P.rem -= f
                    if cfg.manage:                              # [ICT R12.2, R12.21] after a partial, to cost
                        move_stop(P, cost if (tg[0] - cost) * side >= cfg.tick else P.entry)
                    elif cfg.be_after_t1:
                        P.stop = P.entry
                else:
                    close(P, i, tg[0], "target")
                    return
            if P.t1_px is not None and reach(tg[1]):
                close(P, i, tg[1], "target2")
                return
            if sig.gap_rules and cfg.max_candles_in_gap and P.t1_px is None:
                if sig.zone[0] <= c[i] <= sig.zone[1]:
                    P.in_gap += 1
                    if P.in_gap > cfg.max_candles_in_gap:
                        close(P, i, c[i] - side * slip, "time_test")
                        return
            if not cfg.manage:
                return
            # ---- L12 layer, on this bar's close, in force from the next bar ----
            room = lambda level: (c[i] - level) * side >= cfg.tick   # a stop cannot rest through the market
            # the early partial [ICT R11.8, R12.27; not below halfway, 041]
            if not P.is_add and P.t1_px is None and P.early_px is None and tg and (tg[0] - P.entry) * side > 0:
                way = (c[i] - P.entry) / (tg[0] - P.entry)
                if way >= cfg.early_partial_min_way:
                    fast = i - P.i_in <= cfg.fast_run_bars
                    cleared = any(p.side == side and (p.px - P.entry) * side > 0 and t[P.i_in] < p.taken_t <= t[i]
                                  for p in ctx.pools)
                    if fast or cleared:
                        P.early_px, P.early_i = c[i] - side * slip, i
                        P.legs.append((cfg.early_partial_frac, P.early_px))
                        P.rem -= cfg.early_partial_frac
                        if room(cost):                          # [ICT R12.2, R12.21] after a partial, to cost
                            move_stop(P, cost)
            # the stop's next step [ICT R10.18 on closes, one step at a time; R12.3 / R12.5 on structure]
            got = A.swing_unclosed(i, side, P.entry)
            if got is not None and (c[i] - got[1]) * side > 0:
                if P.steps == 0:
                    if room(cost):                              # first step: "bring the risk to positive"
                        P.steps = 1
                        move_stop(P, cost)
                else:                                           # later steps: behind the start of the leg
                    P.steps += 1
                    move_stop(P, A.leg_start(got[0], i, side) - side * cfg.tick)

        def fill_price(od, i, ti):
            """What bar `i` does to a resting order: ("drop", None), ("wait", None) or ("fill", price)."""
            sig, side = od.sig, od.sig.side
            if i - od.i > sig.ttl or ti > sig.t_last:
                return "drop", None
            if sig.kind == "limit":
                hit = (l[i] <= sig.px - thr) if side > 0 else (h[i] >= sig.px + thr)
                px = (min(sig.px, o[i]) if side > 0 else max(sig.px, o[i])) if hit else None
            elif sig.kind == "market":                          # sent at the last close: fills at this open
                hit, px = True, o[i] + side * slip
            else:
                hit = (h[i] >= sig.px) if side > 0 else (l[i] <= sig.px)
                px = ((max(sig.px, o[i]) if side > 0 else min(sig.px, o[i])) + side * slip) if hit else None
            if not hit:
                return "wait", None
            if (px <= sig.stop) if side > 0 else (px >= sig.stop):
                return "drop", None                             # the bar opened beyond the stop: the setup is gone
            ok3, why = calmod.gate_l03(ctx.tags, ti, cfg)       # the fill minute must be allowed too
            if not ok3:
                od.gates["L03_calendar"] = (False, why)
                if cfg.enforced("L03_calendar"):
                    return "drop", None
            return "fill", px

        def drop_adds(i, side):
            """The position is gone: its adds go with it at this bar's close, and nothing more is added."""
            for P in list(adds):
                close(P, i, c[i] - side * slip, "parent")
            add_orders.clear()

        for i in range(i_start, n):
            ti = int(t[i])
            if ti > cfg.flat_time:
                break
            if ti == 780:
                st.fails = 0                                    # [ICT R13.14] "done for the morning"
            # (1) pools taken, draw met
            for p in ctx.pools:
                if p.taken_t > ti and p.t_known <= ti and (h[i] > p.px if p.side > 0 else l[i] < p.px):
                    p.taken_t = ti
            if ctx.bias and not math.isnan(ctx.draw) and not st.draw_met:
                st.draw_met = bool(h[i] >= ctx.draw) if ctx.bias > 0 else bool(l[i] <= ctx.draw)

            # (2) the open position, its adds first (their stops are the closer ones)
            if pos is not None:
                side0 = pos.od.sig.side
                for P in list(adds):
                    if i > P.i_in:
                        manage(P, i)
                if i > pos.i_in:
                    manage(pos, i)
                if pos is None:
                    drop_adds(i, side0)

            # (3) resting orders
            if pos is None and orders:
                for od in list(orders):
                    what, px = fill_price(od, i, ti)
                    if what == "drop":
                        orders.remove(od)
                    if what != "fill":
                        continue
                    if st.stops:
                        st.reversal_used = True                         # [L16e] the one try after a stop-out is spent
                    orders.clear()
                    for su in setups:
                        if su.name == od.sig.setup and hasattr(su, "filled"):
                            su.filled()
                    P = Position(od, i, px, od.sig.stop, abs(px - od.sig.stop))
                    pos = P
                    side = od.sig.side
                    if P.d0 <= 0 or ((l[i] <= P.stop) if side > 0 else (h[i] >= P.stop)):
                        P.d0 = max(P.d0, cfg.tick)
                        P.mae = P.d0
                        close(P, i, P.stop - side * slip, "stop")
                    break
            elif pos is not None and add_orders:                        # (3b) S9: resting adds
                for od in list(add_orders):
                    what, px = fill_price(od, i, ti)
                    if what != "wait":
                        add_orders.remove(od)
                    if what != "fill":
                        continue
                    side = od.sig.side
                    P = Position(od, i, px, od.sig.stop, abs(px - od.sig.stop), is_add=True)
                    adds.append(P)
                    if P.d0 <= 0 or ((l[i] <= P.stop) if side > 0 else (h[i] >= P.stop)):
                        P.d0 = max(P.d0, cfg.tick)
                        P.mae = P.d0
                        close(P, i, P.stop - side * slip, "stop")

            # order upkeep on the closed bar: [ICT R8.6] far-half body, [ICT R9.5] do not chase
            for book in (orders, add_orders):
                for od in list(book):
                    sig, side = od.sig, od.sig.side
                    mid = (sig.zone[0] + sig.zone[1]) / 2
                    if sig.gap_rules and cfg.far_half_cancel and ((c[i] < mid) if side > 0 else (c[i] > mid)) and i > od.i:
                        book.remove(od)
                        st.fails += 1
                    elif sig.chase_cancel and sig.targets and ((h[i] >= sig.targets[0]) if side > 0 else (l[i] <= sig.targets[0])):
                        book.remove(od)

            # (4) detectors on the closed bar
            if ti < cfg.flat_time:
                for su in setups:
                    sig = su.on_bar(i)
                    if sig is None:
                        continue
                    dmin = cfg.stop_min_frac * ctx.px                  # [ICT R10.5] very small stops do not work
                    if abs(sig.px - sig.stop) < dmin:
                        sig.stop = sig.px - sig.side * dmin
                    _to_ticks(sig, cfg.tick)
                    g, nn, feat = self._gates(sig, ctx, ti, st)
                    blocked = self._blocked(sig, g)
                    busy = pos is not None
                    self.signals.append(dict(date=day.date, t=ti, setup=sig.setup, side=sig.side,
                                             placed=not blocked and not busy, in_position=busy,
                                             blocked_by="|".join(blocked),
                                             **{f"g_{a}": bool(v[0]) for a, v in g.items()}))
                    if blocked or busy:
                        continue
                    orders[:] = [x for x in orders if x.sig.setup != sig.setup]
                    orders.append(Order(sig, i, g, nn, feat))

                # (4b) S9: an add inside the open position's unfinished run [ICT S9, R9.6, R12.34]
                if do_adds and pos is not None and not pos.is_add:
                    got = add_signal(pos.od.sig.side, pos.entry, pos.entry - pos.od.sig.side * pos.d0, pos.stop,
                                     pos.od.sig, pos.i_in, pos.n_adds, A, i, cfg)
                    if got is not None:
                        sig, half_ok = got
                        dmin = cfg.stop_min_frac * ctx.px
                        if abs(sig.px - sig.stop) < dmin:
                            sig.stop = sig.px - sig.side * dmin
                        _to_ticks(sig, cfg.tick)
                        g, nn, feat = self._gates(sig, ctx, ti, st)
                        for k_ in ADD_INHERITS:                         # the idea is the parent's
                            g[k_] = pos.od.gates[k_]
                        g["L16d_add_half"] = (half_ok, "")
                        blocked = self._blocked(sig, g)
                        self.signals.append(dict(date=day.date, t=ti, setup="S9", side=sig.side, placed=not blocked,
                                                 in_position=True, blocked_by="|".join(blocked),
                                                 **{f"g_{a}": bool(v[0]) for a, v in g.items()}))
                        if not blocked:
                            pos.n_adds += 1
                            add_orders[:] = [Order(sig, i, g, 1, feat)]   # one micro, one resting add at a time

            # (5) exit minute
            if pos is not None and ti >= min(pos.od.sig.t_exit, cfg.flat_time):
                side0 = pos.od.sig.side
                close(pos, i, c[i] - side0 * slip, "flat")
                drop_adds(i, side0)
        if pos is not None:                                              # session ended early (half day)
            side0 = pos.od.sig.side
            close(pos, n - 1, c[n - 1] - side0 * slip, "flat")
            drop_adds(n - 1, side0)
        day_tr = self.trades[n_tr0:]
        self.dayrows.append(dict(date=day.date, weekday=ctx.weekday, bias=ctx.bias, hr=ctx.hr,
                                 tags="|".join(sorted(ctx.tags)), n_trades=len(day_tr),
                                 R_micro=sum(x["R_micro"] for x in day_tr), R_mini=sum(x["R_mini"] for x in day_tr),
                                 R_gross=sum(x["R_gross"] for x in day_tr),
                                 R_micro_now=sum(x["R_micro_now"] for x in day_tr), usd_micro=sum(x["usd_micro"] for x in day_tr)))

    # ------------------------------------------------------------------ all sessions
    def run(self, start=None, end=None):
        for k, d in enumerate(self.b.days):
            if (start and d.date < start) or (end and d.date > end):
                # sessions outside the window still feed tomorrow's levels through Context, nothing else
                continue
            self.run_day(k)
        return Result(pd.DataFrame(self.trades), pd.DataFrame(self.signals), pd.DataFrame(self.dayrows), self.cfg)


@dataclass
class Result:
    trades: pd.DataFrame
    signals: pd.DataFrame
    days: pd.DataFrame
    cfg: Config
