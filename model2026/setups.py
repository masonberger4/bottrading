"""L05 clock, L07 setups and L09 entries: the detectors. Each one looks only at closed bars of the session and
returns a `Signal` (an order to place at the close of bar `i`, live from bar `i + 1`).

Built in v0.1 (the five whose mechanics the lectures give most fully): S1, S4, S5, S11, S20.
Not built yet: S6, S9 (adds), S12, S15, S18, S19, S21, S22, S23 (see docs/model_2026/ENGINE.md).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .arrays import DayArrays, Gap
from .config import Config
from .context import DayCtx


@dataclass
class Signal:
    setup: str
    side: int                 # +1 long, -1 short
    kind: str                 # "limit", "stop" or "market" (entry order type) [ICT R9.2]
    px: float                 # order price
    stop: float
    targets: list             # [first, best case] or [only]
    zone: tuple               # (lo, hi) the array the entry stands on
    ttl: int                  # bars the order may wait
    t_last: int               # last clock minute an entry may fill
    t_exit: int               # clock minute the position is closed if still open
    needs_side: bool          # the setup is defined WITH the daily bias (L04_side enforced)
    gap_rules: bool           # far-half cancel and the candles-in-gap time test apply
    feat: dict = field(default_factory=dict)
    chase_cancel: bool = True  # [ICT R9.5] cancel the order if the first target trades before the fill


def nearest_pools(ctx: DayCtx, t: int, side: int, ref: float) -> list:
    """Untaken pools beyond `ref` in the trade's direction, nearest first. side=+1 looks up at buy-side pools."""
    ps = [p for p in ctx.pools if p.side == side and p.t_known <= t and p.taken_t > t and (p.px - ref) * side > 0]
    return sorted(ps, key=lambda p: abs(p.px - ref))


def _gap_signal(setup: str, g: Gap, cfg: Config, targets, t_last, t_exit, needs_side, **feat) -> Signal:
    stop = g.c1 - g.dir * cfg.tick
    return Signal(setup, g.dir, "limit", g.near(cfg.entry_depth), stop, targets, (g.lo, g.hi), cfg.order_ttl,
                  t_last, t_exit, needs_side, True,
                  dict(gap_size=g.size, disp=g.disp, broke=g.broke, gap_t=None, **feat))


class S1:
    """Pre-market gap to the smooth overnight pool. 07:00 to the bell, with the daily bias. The first presented gap
    is the first gap after 07:00 that displaces through a short-term high (low), not the first three-candle gap."""
    name = "S1"

    def __init__(self, ctx, A, t, cfg):
        self.ctx, self.A, self.t, self.cfg, self.fired = ctx, A, t, cfg, False

    def on_bar(self, i: int):
        cfg, ctx, t = self.cfg, self.ctx, int(self.t[i])
        if self.fired or not ctx.bias or not (cfg.s1_window[0] <= t <= cfg.s1_window[1]):
            return None
        for g in self.A.by_i.get(i, ()):
            if g.dir != ctx.bias or not g.broke or self.t[g.i - 2] < cfg.s1_window[0]:
                continue
            entry = g.near(cfg.entry_depth)
            pools = [p for p in nearest_pools(ctx, t, g.dir, entry) if p.name.startswith("on_")]
            smooth = [p for p in pools if p.smooth]
            tgt = (smooth or pools)[:1]
            self.fired = True
            return _gap_signal("S1", g, cfg, [p.px for p in tgt], cfg.s1_window[1], cfg.s1_exit, True,
                               target_name=tgt[0].name if tgt else "", target_smooth=bool(smooth))
        return None


class S4:
    """Opening range gap, half gap by 10:00. A sizable gap; the trade is toward the gap's midpoint from the first
    gap after 09:31 that displaces toward it. Targets: the midpoint, then the far quadrant; never a full close."""
    name = "S4"

    def __init__(self, ctx, A, t, cfg):
        self.ctx, self.A, self.t, self.cfg, self.fired = ctx, A, t, cfg, False
        self.ok = not np.isnan(ctx.org) and abs(ctx.org) >= cfg.s4_min_gap_frac * ctx.px
        self.i930 = int(np.searchsorted(t, 570))

    def on_bar(self, i: int):
        cfg, ctx, t = self.cfg, self.ctx, int(self.t[i])
        if self.fired or not self.ok or not (cfg.s4_window[0] <= t <= cfg.s4_window[1]):
            return None
        side = -int(np.sign(ctx.org))
        for g in self.A.by_i.get(i, ()):
            if g.dir != side or not g.broke or g.i - 2 < self.i930:
                continue
            self.fired = True
            mid, far = ctx.org_base + ctx.org / 2, ctx.org_base + ctx.org / 4
            pre = [p for p in ctx.pools if p.side == -side and p.t_known <= 570 and 570 <= p.taken_t <= t]
            return _gap_signal("S4", g, cfg, [mid, far], cfg.s4_window[1], cfg.flat_time, False,
                               org_frac=abs(ctx.org) / ctx.px, ran_pool=bool(pre))
        return None


class S5:
    """Opening range raid and reversal. The 09:30 run takes a pool against the bias; entry by stop order when price
    trades back through the opening price of the candle at the run's extreme; stop beyond the extreme."""
    name = "S5"

    def __init__(self, ctx, A, t, cfg):
        self.ctx, self.A, self.t, self.cfg = ctx, A, t, cfg
        self.i930 = int(np.searchsorted(t, 570))
        self.ext, self.j, self.done, self.sent = np.nan, -1, False, -2

    def on_bar(self, i: int):
        cfg, ctx, A, t = self.cfg, self.ctx, self.A, int(self.t[i])
        if self.done or not ctx.bias or i < self.i930 or t > cfg.s5_window[1]:
            return None
        b = ctx.bias
        ext_i = A.h[i] if b < 0 else A.l[i]
        new = np.isnan(self.ext) or (ext_i > self.ext if b < 0 else ext_i < self.ext)
        if new:
            self.ext, self.j = float(ext_i), i
        raided = [p for p in ctx.pools if p.side == -b and p.t_known <= 570 and 570 <= p.taken_t <= t]
        if cfg.s5_entry == "close":
            # one market order per extreme, on the first close back through the open of the candle that made it
            o_lvl = float(A.o[self.j])
            back = A.c[i] > o_lvl if b > 0 else A.c[i] < o_lvl
            if self.sent == self.j or i - self.j > cfg.s5_ttl or not back or not raided or t >= cfg.s5_window[1]:
                return None
            self.sent = self.j
            px, stop = float(A.c[i]), self.ext - b * cfg.tick
            tg = [p.px for p in nearest_pools(ctx, t, b, px)][:2]
            return Signal("S5", b, "market", px, stop, tg, (self.ext, self.ext), 1, cfg.s5_window[1], cfg.flat_time,
                          True, False, dict(raided=raided[0].name, raid_depth=abs(self.ext - raided[0].px),
                                            disp=np.nan, broke=True, bars_from_extreme=i - self.j))
        if not new or i - self.j > cfg.s5_ttl:
            return None
        if not raided:
            return None
        trig = float(A.o[i]) + b * cfg.tick          # back through the open of the candle at the level
        stop = self.ext - b * cfg.tick
        tg = [p.px for p in nearest_pools(ctx, t, b, trig)][:2]
        return Signal("S5", b, "stop", trig, stop, tg, (self.ext, self.ext), cfg.s5_ttl, cfg.s5_window[1],
                      cfg.flat_time, True, False,
                      dict(raided=raided[0].name, raid_depth=abs(self.ext - raided[0].px), disp=np.nan, broke=True))

    def filled(self):
        self.done = True


class S11:
    """Liquidity purge, then the gap left just before it, used from the other side (the inversion gap).
    [OURS, simple form of C29] a pool is run; the newest gap of the run closes through on a 1-minute close;
    the entry is the return into its near half; the stop is beyond the candle that closed through it."""
    name = "S11"

    def __init__(self, ctx, A, t, cfg):
        self.ctx, self.A, self.t, self.cfg = ctx, A, t, cfg
        self.watch: list = []          # (gap, purge index, pool name)
        self.seen: set = set()

    def _in_window(self, t: int) -> bool:
        return any(a <= t <= z for a, z in self.cfg.s11_windows)

    def on_bar(self, i: int):
        cfg, ctx, A, t = self.cfg, self.ctx, self.A, int(self.t[i])
        if not self._in_window(t):
            self.watch = []
            return None
        for p in ctx.pools:                          # a pool taken on this bar: find the gap left just before it
            if p.taken_t == t and p.t_known < t and id(p) not in self.seen:
                self.seen.add(id(p))
                cand = [g for g in A.gaps if g.dir == p.side and i - cfg.s11_purge_lookback <= g.i <= i]
                if cand:
                    self.watch.append((cand[-1], i, p.name))
        out = None
        keep = []
        for g, ip, nm in self.watch:
            if i - ip > cfg.s11_purge_lookback:
                continue
            thru = A.c[i] < g.lo if g.dir > 0 else A.c[i] > g.hi
            if i > ip and thru and out is None:
                side = -g.dir
                entry = g.lo + cfg.entry_depth * g.size if side < 0 else g.hi - cfg.entry_depth * g.size
                stop = (max(A.h[i], g.hi) + cfg.tick) if side < 0 else (min(A.l[i], g.lo) - cfg.tick)
                tg = [q.px for q in nearest_pools(ctx, t, side, entry)][:2]
                last = max(z for a, z in cfg.s11_windows if a <= t <= z)
                out = Signal("S11", side, "limit", entry, stop, tg, (g.lo, g.hi), cfg.order_ttl, last,
                             cfg.flat_time, True, True,
                             dict(purged=nm, gap_size=g.size, disp=g.disp, broke=True, bars_from_purge=i - ip))
            else:
                keep.append((g, ip, nm))
        self.watch = keep
        return out


class S20:
    """Pre-market range and its -0.5 projection. The range that drifted lower is projected up and sold there
    (the mirror for one that drifted higher is OURS: 7c item 41). Stop: not shown; OURS a quarter of the range."""
    name = "S20"

    def __init__(self, ctx, A, t, cfg):
        self.ctx, self.A, self.t, self.cfg, self.fired = ctx, A, t, cfg, False
        self.t_start = max(cfg.s20_window[0], ctx.pm_end)
        if ctx.tags & {"cpi", "ppi", "nfp"}:               # [ICT R3.5] on a print day nothing rests before the bell
            self.t_start = max(self.t_start, cfg.print_wait_until)
        self.i_end = int(np.searchsorted(t, ctx.pm_end))

    def on_bar(self, i: int):
        cfg, ctx, A, t = self.cfg, self.ctx, self.A, int(self.t[i])
        if self.fired or not ctx.pm or t < self.t_start or t >= cfg.s20_window[1]:
            return None
        self.fired = True
        lo, hi, drift = ctx.pm
        rng = hi - lo
        if drift == 0 or rng <= 0:
            return None
        side = int(drift)                              # drifted lower (-1): sell the projection above
        proj = hi + rng / 2 if side < 0 else lo - rng / 2
        seg_h, seg_l = A.h[self.i_end:i + 1], A.l[self.i_end:i + 1]
        if len(seg_h) and (seg_h.max() >= proj if side < 0 else seg_l.min() <= proj):
            return None                                # already traded to before the order could rest
        stop = proj - side * cfg.s20_stop_frac * rng
        tg = [(lo + hi) / 2, lo if side < 0 else hi]
        return Signal("S20", side, "limit", proj, stop, tg, (proj, proj), cfg.s20_window[1] - t, cfg.s20_window[1],
                      cfg.flat_time, False, False, dict(pm_range_frac=rng / ctx.px, disp=np.nan, broke=True),
                      chase_cancel=False)


SETUPS = {"S1": S1, "S4": S4, "S5": S5, "S11": S11, "S20": S20}
