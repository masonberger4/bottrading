"""The simulator: one session at a time, one 1-minute bar at a time.

Order of work on each bar: (1) mark pools taken and the daily draw met, (2) manage the open position (stop first,
then targets, then the time test), (3) try to fill resting orders, (4) let the detectors read the closed bar and
place orders for the next one, (5) close anything still open at its exit minute.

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
from .setups import SETUPS, Signal

START_T = 420        # [ICT R5.4] 07:00 is the start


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
        own = {"S20": {"proj"}}.get(sig.setup, set())          # a level cannot vouch for itself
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
        # pools and the draw before 07:00: a pool marked earlier can already be gone
        for p in ctx.pools:
            a = int(np.searchsorted(t, p.t_known))
            if a < i_start:
                hit = np.flatnonzero(h[a:i_start] > p.px) if p.side > 0 else np.flatnonzero(l[a:i_start] < p.px)
                if len(hit):
                    p.taken_t = int(t[a + hit[0]])
        if ctx.bias and not math.isnan(ctx.draw) and i_start > 0:
            st.draw_met = bool(h[:i_start].max() >= ctx.draw) if ctx.bias > 0 else bool(l[:i_start].min() <= ctx.draw)
        setups = [SETUPS[x](ctx, A, t, cfg) for x in cfg.setups]
        orders: list[Order] = []
        pos: Position | None = None
        n_tr0 = len(self.trades)

        def close(i, px, reason, runner_px=None):
            nonlocal pos
            od, sig = pos.od, pos.od.sig
            side = sig.side
            leg1 = pos.t1_px if pos.t1_px is not None else px
            run = px if runner_px is None else runner_px
            r1, r2 = (leg1 - pos.entry) * side / pos.d0, (run - pos.entry) * side / pos.d0
            two = len(sig.targets) > 1
            pf = cfg.partial_frac if two else 1.0
            rg = pf * r1 + (1 - pf) * r2
            cm = 2 * (cfg.comm_side + cfg.fee_side_micro) / cfg.usd_pt_micro / pos.d0
            ci = 2 * (cfg.comm_side + cfg.fee_side_mini) / cfg.usd_pt_mini / pos.d0
            nn = od.n
            n1 = nn if (not two or nn < cfg.min_micros_for_partial) else int(nn * cfg.partial_frac + 0.5)
            usd = (n1 * r1 + (nn - n1) * r2) * pos.d0 * cfg.usd_pt_micro - nn * 2 * (cfg.comm_side + cfg.fee_side_micro)
            rec = dict(date=day.date, setup=sig.setup, side=side, t_signal=int(t[od.i]), t_in=int(t[pos.i_in]),
                       t_out=int(t[i]), entry=pos.entry, stop=pos.entry - side * pos.d0, d0=pos.d0,
                       d0_frac=pos.d0 / ctx.px, t1=sig.targets[0], t2=sig.targets[1] if two else np.nan,
                       exit=px, reason=reason, hit_t1=pos.t1_px is not None, R_gross=rg, R_micro=rg - cm,
                       R_mini=rg - ci, R_micro_now=rg - cm * ctx.px / cfg.ref_px_now, n_micros=nn, usd_micro=usd, mfe_R=pos.mfe / pos.d0, mae_R=pos.mae / pos.d0,
                       weekday=ctx.weekday, month=day.date.month, year=day.date.year, bias=ctx.bias,
                       bias_age=ctx.bias_age, with_bias=side == ctx.bias, hr_overlap=ctx.hr_overlap,
                       draw=ctx.draw_name, tags="|".join(sorted(ctx.tags)), stops_before=st.stops,
                       trade_no=len(self.trades) - n_tr0 + 1)
            rec.update({f"f_{a}": v for a, v in {**sig.feat, **od.feat}.items()})
            rec.update({f"g_{a}": bool(v[0]) for a, v in od.gates.items()})
            self.trades.append(rec)
            if reason == "stop":
                st.stops += 1
                st.last_stop_side = side
                st.fails += 1
            if reason in ("target", "target2"):
                st.target_met = True
            pos = None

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

            # (2) the open position
            if pos is not None and i > pos.i_in:
                sig, side = pos.od.sig, pos.od.sig.side
                pos.mfe = max(pos.mfe, (h[i] - pos.entry) if side > 0 else (pos.entry - l[i]))
                pos.mae = max(pos.mae, (pos.entry - l[i]) if side > 0 else (h[i] - pos.entry))
                if (l[i] <= pos.stop) if side > 0 else (h[i] >= pos.stop):
                    px = (min(pos.stop, o[i]) if side > 0 else max(pos.stop, o[i])) - side * slip
                    close(i, px, "be_stop" if pos.t1_px is not None else "stop")
                else:
                    tg = sig.targets
                    reach = lambda T: (h[i] >= T + thr) if side > 0 else (l[i] <= T - thr)
                    if pos.t1_px is None and tg and reach(tg[0]):
                        if len(tg) > 1:
                            pos.t1_px = tg[0]
                            if cfg.be_after_t1:
                                pos.stop = pos.entry
                        else:
                            close(i, tg[0], "target")
                    if pos is not None and pos.t1_px is not None and reach(tg[1]):
                        close(i, tg[1], "target2")
                    if pos is not None and sig.gap_rules and cfg.max_candles_in_gap and pos.t1_px is None:
                        if sig.zone[0] <= c[i] <= sig.zone[1]:
                            pos.in_gap += 1
                            if pos.in_gap > cfg.max_candles_in_gap:
                                close(i, c[i] - side * slip, "time_test")

            # (3) resting orders
            if pos is None and orders:
                for od in list(orders):
                    sig, side = od.sig, od.sig.side
                    if i - od.i > sig.ttl or ti > sig.t_last:
                        orders.remove(od)
                        continue
                    if sig.kind == "limit":
                        hit = (l[i] <= sig.px - thr) if side > 0 else (h[i] >= sig.px + thr)
                        px = (min(sig.px, o[i]) if side > 0 else max(sig.px, o[i])) if hit else None
                    elif sig.kind == "market":                          # sent at the last close: fills at this open
                        hit, px = True, o[i] + side * slip
                    else:
                        hit = (h[i] >= sig.px) if side > 0 else (l[i] <= sig.px)
                        px = ((max(sig.px, o[i]) if side > 0 else min(sig.px, o[i])) + side * slip) if hit else None
                    if not hit:
                        continue
                    if (px <= sig.stop) if side > 0 else (px >= sig.stop):
                        orders.remove(od)                               # the bar opened beyond the stop: the setup is
                        continue                                        # gone before it could fill, so no trade
                    ok3, why = calmod.gate_l03(ctx.tags, ti, cfg)       # the fill minute must be allowed too
                    if not ok3:
                        od.gates["L03_calendar"] = (False, why)
                        if cfg.enforced("L03_calendar"):
                            orders.remove(od)
                            continue
                    if st.stops:
                        st.reversal_used = True                         # [L16e] the one try after a stop-out is spent
                    pos = Position(od, i, px, sig.stop, abs(px - sig.stop))
                    orders.clear()
                    for su in setups:
                        if su.name == sig.setup and hasattr(su, "filled"):
                            su.filled()
                    if pos.d0 <= 0 or ((l[i] <= pos.stop) if side > 0 else (h[i] >= pos.stop)):
                        pos.d0 = max(pos.d0, cfg.tick)
                        pos.mae = pos.d0
                        close(i, pos.stop - side * slip, "stop")
                    break

            # order upkeep on the closed bar: [ICT R8.6] far-half body, [ICT R9.5] do not chase
            for od in list(orders):
                sig, side = od.sig, od.sig.side
                mid = (sig.zone[0] + sig.zone[1]) / 2
                if sig.gap_rules and cfg.far_half_cancel and ((c[i] < mid) if side > 0 else (c[i] > mid)) and i > od.i:
                    orders.remove(od)
                    st.fails += 1
                elif sig.chase_cancel and sig.targets and ((h[i] >= sig.targets[0]) if side > 0 else (l[i] <= sig.targets[0])):
                    orders.remove(od)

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

            # (5) exit minute
            if pos is not None and ti >= min(pos.od.sig.t_exit, cfg.flat_time):
                close(i, c[i] - pos.od.sig.side * slip, "flat")
        if pos is not None:                                              # session ended early (half day)
            close(n - 1, c[n - 1] - pos.od.sig.side * slip, "flat")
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
