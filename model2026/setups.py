"""L05 clock, L07 setups and L09 entries: the detectors. Each one looks only at closed bars of the session and
returns a `Signal` (an order to place at the close of bar `i`, live from bar `i + 1`).

Built in v0.1 (the five whose mechanics the lectures give most fully): S1, S4, S5, S11, S20.
Built in v0.3: S19, S12, S22, S6, S21, S23, S18, S15, and S9 (adds: `add_signal`, called by the engine while a
position is open). Every number and reading that is ours is tagged [OURS] and listed in docs/model_2026/ENGINE.md.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .arrays import DayArrays, Gap, five_min, smooth_groups, swing_points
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
    own: tuple = ()            # level kinds the setup is built on: they cannot vouch for it at L06 / L16b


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


# =====================================================================================================
# The setups added in v0.3
# =====================================================================================================
class S19:
    """Release morning (CPI, PPI, payrolls at 08:30). Mark one array above and one below; let the print run to one
    of them; sell (buy) inside the array it reached, short of its midpoint, back toward the other.
    [OURS] the marked arrays are the nearest two-edged arrays known before the session (the new week opening gap, an
    opening range gap of the last five days, a daily gap) at least s19_min_dist_frac from the 08:29 close; the entry
    is a limit a quarter of the way into the array (C1), the stop one tick beyond its far edge ("above the high");
    first target the origin of the run ("liquidity resting below the 8:30 lows"), best case the other array."""
    name = "S19"

    def __init__(self, ctx, A, t, cfg):
        self.ctx, self.A, self.t, self.cfg = ctx, A, t, cfg
        self.on = bool(ctx.tags & {"cpi", "ppi", "nfp"})
        self.i830 = int(np.searchsorted(t, 510))
        self.up = self.dn = None
        self.state, self.side, self.j = "wait", 0, -1          # wait -> reached -> done
        self.ready = False

    def _mark(self):
        ctx, cfg = self.ctx, self.cfg
        ref = float(self.A.c[self.i830 - 1])
        d, smin = cfg.s19_min_dist_frac * ctx.px, cfg.stop_min_frac * ctx.px
        zs = [z for z in ctx.zones if z[1] - z[0] >= smin]
        ups = [z for z in zs if z[0] >= ref + d]
        dns = [z for z in zs if z[1] <= ref - d]
        self.up = min(ups, key=lambda z: z[0]) if ups else None
        self.dn = max(dns, key=lambda z: z[1]) if dns else None
        self.ready = True

    def on_bar(self, i: int):
        cfg, ctx, A, t = self.cfg, self.ctx, self.A, int(self.t[i])
        if not self.on or self.state == "done" or i < self.i830 or self.i830 < 1 or t < 510:
            return None
        if not self.ready:
            self._mark()
        if t > cfg.s19_last or (self.up is None and self.dn is None):
            self.state = "done"
            return None
        if self.state == "wait":
            hit_up = self.up is not None and A.h[i] >= self.up[0]
            hit_dn = self.dn is not None and A.l[i] <= self.dn[1]
            if (hit_up and hit_dn) or (not (hit_up or hit_dn) and t > cfg.s19_reach_until):
                self.state = "done"                    # both in one bar, or no run by the deadline: no read
                return None
            if not (hit_up or hit_dn):
                return None
            self.state, self.side, self.j = "reached", (-1 if hit_up else 1), i
        z, other = (self.up, self.dn) if self.side < 0 else (self.dn, self.up)
        lo, hi = z[0], z[1]
        px = lo + cfg.entry_depth * (hi - lo) if self.side < 0 else hi - cfg.entry_depth * (hi - lo)
        if (A.c[i] > hi) if self.side < 0 else (A.c[i] < lo):
            self.state = "done"                        # a close beyond the array's far edge: the level did not hold
            return None
        if t < cfg.s19_start or ((A.c[i] >= px) if self.side < 0 else (A.c[i] <= px)):
            return None                                # too early, or price is past the entry: wait for it to come back
        self.state = "done"
        seg = slice(self.i830 - 1, self.j + 1)
        origin = float(A.l[seg].min() if self.side < 0 else A.h[seg].max())
        tg = [origin]
        if other is not None:
            far = other[1] if self.side < 0 else other[0]
            if (far - origin) * self.side > 0:
                tg.append(float(far))
        stop = hi + cfg.tick if self.side < 0 else lo - cfg.tick
        return Signal("S19", self.side, "limit", float(px), float(stop), tg, (float(px), float(px)),
                      cfg.s19_last - t, cfg.s19_last, cfg.flat_time, False, False,
                      dict(zone=z[3], zone_kind=z[2], zone_frac=(hi - lo) / ctx.px, reach_min=int(self.t[self.j]) - 510,
                           two_sided=other is not None, disp=np.nan, broke=True), own=(z[2],))


def _first_after_10(A, t, t_now: int, i_now: int, side: int, ref: float):
    """[ICT R5.11, R11.13] The first low (side=-1) or high (side=+1) made after 10:00: the earliest 5-minute swing
    whose candle starts at 10:00 or later, confirmed by now, not traded through since, and beyond `ref`."""
    st, hh, ll, last = five_min(A.h, A.l, t, 595, t_now)
    v = ll if side < 0 else hh
    for k in swing_points(v, top=side > 0):
        if st[k] < 600:
            continue
        lvl, a = float(v[k]), int(last[k]) + 1
        if (lvl - ref) * side <= 0:
            continue
        if a <= i_now and ((A.l[a:i_now + 1].min() < lvl) if side < 0 else (A.h[a:i_now + 1].max() > lvl)):
            continue
        return lvl
    return None


class S12:
    """Lunch macro. 10:30 to 13:30. A run through the session's high (low) is required; the gap used is the
    inefficiency left just before that high was taken; price must close out through it, and the return to it from
    the other side is the entry (104). Target: the first low (high) made after 10:00, else the first hour's midpoint.
    [OURS] "a high" = the regular session's running high since 09:30; the entry and stop are S11's."""
    name = "S12"

    def __init__(self, ctx, A, t, cfg):
        self.ctx, self.A, self.t, self.cfg = ctx, A, t, cfg
        self.i930 = int(np.searchsorted(t, 570))
        self.i1030 = int(np.searchsorted(t, 630))
        self.hi = self.lo = np.nan
        self.watch: list = []
        self.fired = False

    def on_bar(self, i: int):
        cfg, A, t = self.cfg, self.A, int(self.t[i])
        if i < self.i930 or self.fired:
            return None
        new_hi = not np.isnan(self.hi) and A.h[i] > self.hi
        new_lo = not np.isnan(self.lo) and A.l[i] < self.lo
        self.hi = A.h[i] if np.isnan(self.hi) else max(self.hi, A.h[i])
        self.lo = A.l[i] if np.isnan(self.lo) else min(self.lo, A.l[i])
        if not (cfg.s12_window[0] <= t <= cfg.s12_window[1]):
            self.watch = []
            return None
        for d, new in ((1, new_hi), (-1, new_lo)):
            if new:
                cand = [g for g in A.gaps if g.dir == d and i - cfg.s11_purge_lookback <= g.i <= i]
                if cand:
                    self.watch = [w for w in self.watch if w[0] is not cand[-1]] + [(cand[-1], i)]
        out, keep = None, []
        for g, ip in self.watch:
            if i - ip > cfg.s11_purge_lookback:
                continue
            thru = A.c[i] < g.lo if g.dir > 0 else A.c[i] > g.hi
            if i > ip and thru and out is None:
                side = -g.dir
                entry = g.lo + cfg.entry_depth * g.size if side < 0 else g.hi - cfg.entry_depth * g.size
                stop = (max(A.h[i], g.hi) + cfg.tick) if side < 0 else (min(A.l[i], g.lo) - cfg.tick)
                first = _first_after_10(A, self.t, t, i, side, entry)
                name = "first_after_10"
                if first is None and self.i1030 - self.i930 >= 30:
                    mid = float(A.h[self.i930:self.i1030].max() + A.l[self.i930:self.i1030].min()) / 2
                    if (mid - entry) * side > 0:
                        first, name = mid, "fh_mid"
                if first is None:
                    continue                                       # nothing made after 10:00 is left to run back to
                self.fired = True
                out = Signal("S12", side, "limit", float(entry), float(stop), [float(first)],
                             (g.lo, g.hi), cfg.order_ttl, cfg.s12_window[1], cfg.flat_time, False, True,
                             dict(gap_size=g.size, disp=g.disp, broke=True, bars_from_purge=i - ip, target_name=name))
            else:
                keep.append((g, ip))
        self.watch = keep
        return out


class S22:
    """Monday run to the new week opening gap. Price has moved away from the gap and neither Asia nor London traded
    back to it; at 08:30 a 1-minute gap toward it is the entry; stop beyond candle one; target the gap's near edge.
    [OURS] untouched = no trade back to the gap from 20:00 Sunday; away = 0.15% to 1% of price (no "crazy runaway");
    the gap's displacement candle prints at 08:30 or later; a long from below mirrors the short he shows."""
    name = "S22"

    def __init__(self, ctx, A, t, cfg):
        self.ctx, self.A, self.t, self.cfg, self.fired = ctx, A, t, cfg, False
        self.on = ctx.weekday == 0 and len(ctx.nwog) == 2
        self.i830 = int(np.searchsorted(t, cfg.s22_window[0]))
        self.i_from = int(np.searchsorted(t, cfg.s22_untouched_from))
        self.side = 0
        self.checked = False

    def _check(self):
        ctx, cfg, A = self.ctx, self.cfg, self.A
        self.checked = True
        lo, hi = min(ctx.nwog), max(ctx.nwog)
        if self.i830 - self.i_from < 60:
            return
        ref = float(A.c[self.i830 - 1])
        seg = slice(self.i_from, self.i830)
        if ref > hi and A.l[seg].min() > hi:
            self.side, self.edge, dist = -1, hi, ref - hi
        elif ref < lo and A.h[seg].max() < lo:
            self.side, self.edge, dist = 1, lo, lo - ref
        else:
            return
        if not (cfg.s22_min_dist_frac * ctx.px <= dist <= cfg.s22_max_dist_frac * ctx.px):
            self.side = 0
        self.dist = dist

    def on_bar(self, i: int):
        cfg, ctx, A, t = self.cfg, self.ctx, self.A, int(self.t[i])
        if not self.on or self.fired or i < self.i830 or self.i830 < 1 or t > cfg.s22_window[1]:
            return None
        if not self.checked:
            self._check()
        if not self.side:
            return None
        if (A.l[i] <= self.edge) if self.side < 0 else (A.h[i] >= self.edge):
            self.side = 0                               # the gap was reached without us
            return None
        for g in A.by_i.get(i, ()):
            if g.dir != self.side or not g.broke or g.i - 1 < self.i830:
                continue
            self.fired = True
            return _gap_signal("S22", g, cfg, [float(self.edge)], cfg.s22_last, cfg.flat_time, False,
                               nwog_dist_frac=self.dist / ctx.px, nwog_size_frac=abs(ctx.nwog[1] - ctx.nwog[0]) / ctx.px)
        return None


class S6:
    """First hour's dealing range. At 10:30 the 09:30 to 10:30 range is graded; the entry is a 1-minute gap lying
    on a grade of the half that matches the daily read (upper half when bullish, lower when bearish).
    [OURS] grades = quarters; the gap is in the direction of the bias and displaces; targets = the nearest pools."""
    name = "S6"

    def __init__(self, ctx, A, t, cfg):
        self.ctx, self.A, self.t, self.cfg, self.fired = ctx, A, t, cfg, False
        self.i930, self.i1030 = int(np.searchsorted(t, 570)), int(np.searchsorted(t, 630))
        self.rng = None

    def on_bar(self, i: int):
        cfg, ctx, A, t = self.cfg, self.ctx, self.A, int(self.t[i])
        if self.fired or not ctx.bias or not (cfg.s6_window[0] <= t <= cfg.s6_window[1]) or self.i1030 - self.i930 < 30:
            return None
        if self.rng is None:
            self.rng = (float(A.l[self.i930:self.i1030].min()), float(A.h[self.i930:self.i1030].max()))
        lo, hi = self.rng
        if hi <= lo:
            return None
        tol = cfg.level_tol_frac * ctx.px
        qs = (0.5, 0.75, 1.0) if ctx.bias > 0 else (0.0, 0.25, 0.5)
        for g in A.by_i.get(i, ()):
            if g.dir != ctx.bias or not g.broke:
                continue
            on = [q for q in qs if g.lo - tol <= lo + (hi - lo) * q <= g.hi + tol]
            if not on:
                continue
            self.fired = True
            entry = g.near(cfg.entry_depth)
            tg = [p.px for p in nearest_pools(ctx, t, g.dir, entry)][:2]
            sig = _gap_signal("S6", g, cfg, tg, cfg.s6_window[1], cfg.flat_time, True,
                              fh_grade=on[0], fh_range_frac=(hi - lo) / ctx.px)
            sig.own = ("fh",)
            return sig
        return None


class S21:
    """Inside a graded daily array. Price is inside a daily gap graded in eighths; the entry is a 1-minute gap lying
    on an octant: sold in the array's upper half, bought in its lower half; targets each grade, then the far edge.
    [OURS] the stop is candle one's (C3), not a wick's midpoint; the first target is the first octant ahead that is
    at least min_rr stops away; the best case is the array's far edge."""
    name = "S21"

    def __init__(self, ctx, A, t, cfg):
        self.ctx, self.A, self.t, self.cfg, self.fired = ctx, A, t, cfg, False
        self.arr = [a for a in ctx.darrays if a["hi"] - a["lo"] >= cfg.s21_min_array_frac * ctx.px]

    def on_bar(self, i: int):
        cfg, ctx, A, t = self.cfg, self.ctx, self.A, int(self.t[i])
        if self.fired or not self.arr or not (cfg.s21_window[0] <= t <= cfg.s21_window[1]):
            return None
        tol = cfg.level_tol_frac * ctx.px
        for g in A.by_i.get(i, ()):
            if not g.broke:
                continue
            for a in self.arr:
                lo, hi = a["lo"], a["hi"]
                if g.lo < lo - tol or g.hi > hi + tol:
                    continue                                       # the gap is not inside this array
                oct_ = [lo + (hi - lo) * q / 8 for q in range(9)]
                on = [q for q, x in enumerate(oct_) if g.lo - tol <= x <= g.hi + tol]
                where = (g.mid - lo) / (hi - lo)
                if not on or (g.dir < 0 and where <= 0.5) or (g.dir > 0 and where >= 0.5):
                    continue
                entry = g.near(cfg.entry_depth)
                d = abs(entry - (g.c1 - g.dir * cfg.tick))
                far = lo if g.dir < 0 else hi
                ahead = sorted((x for x in oct_ if (x - entry) * g.dir >= cfg.min_rr * d), key=lambda x: abs(x - entry))
                tg = [ahead[0]] if ahead else [far]
                if (far - tg[0]) * g.dir > 0:
                    tg.append(far)
                self.fired = True
                sig = _gap_signal("S21", g, cfg, [float(x) for x in tg], cfg.s21_window[1], cfg.flat_time, False,
                                  octant=on[0], where=where, array_frac=(hi - lo) / ctx.px, array_dir=a["dir"])
                sig.own = ("daily_array",)
                return sig
        return None


class S23:
    """The macro trap. Inside a macro a run takes a pool against the draw and carries price into an opposing gap
    left earlier in the session (a premium array for a short); the entry is at that gap's midpoint, the stop one
    tick beyond the gap, the target the pools on the other side.
    [OURS] the pool is any pool the engine marks (he says relative equal highs); the array is the nearest unfilled
    1-minute gap beyond the pool that the run reached; a long from below mirrors the short."""
    name = "S23"

    def __init__(self, ctx, A, t, cfg):
        self.ctx, self.A, self.t, self.cfg = ctx, A, t, cfg
        self.seen: set = set()
        i7, i9 = int(np.searchsorted(t, 420)), int(np.searchsorted(t, 540))
        self.pm_eff = np.nan
        if i9 - i7 >= 30:
            r = A.h[i7:i9].max() - A.l[i7:i9].min()
            self.pm_eff = float(abs(A.c[i9 - 1] - A.o[i7]) / r) if r > 0 else 0.0     # read only from 09:50 on

    def on_bar(self, i: int):
        cfg, ctx, A, t = self.cfg, self.ctx, self.A, int(self.t[i])
        win = [w for w in cfg.s23_windows if w[0] <= t <= w[1]]
        if not win or not ctx.bias:
            return None
        side = ctx.bias
        for p in ctx.pools:
            if p.side != -side or p.taken_t != t or p.t_known >= t or id(p) in self.seen:
                continue
            self.seen.add(id(p))
            cand = []
            for g in A.gaps:
                if g.dir != side or g.i >= i:
                    continue
                reached = (A.h[i] >= g.lo and g.hi >= p.px) if side < 0 else (A.l[i] <= g.hi and g.lo <= p.px)
                seg_c = A.c[g.i + 1:i + 1]
                filled = len(seg_c) and ((seg_c.max() > g.hi) if side < 0 else (seg_c.min() < g.lo))
                far_half = (A.c[i] >= g.mid) if side < 0 else (A.c[i] <= g.mid)   # [ICT R8.6] no body in the far half
                if reached and not filled and not far_half:
                    cand.append(g)
            if not cand:
                continue
            g = min(cand, key=lambda x: x.lo) if side < 0 else max(cand, key=lambda x: x.hi)
            stop = g.hi + cfg.tick if side < 0 else g.lo - cfg.tick
            tg = [q.px for q in nearest_pools(ctx, t, side, g.mid)][:2]
            return Signal("S23", side, "limit", float(g.mid), float(stop), tg, (g.lo, g.hi), cfg.order_ttl,
                          win[0][1], cfg.flat_time, True, True,
                          dict(purged=p.name, purged_smooth=p.smooth, gap_size=g.size, disp=g.disp, broke=True,
                               gap_age=i - g.i, pm_eff=self.pm_eff,
                               pm_trending=bool(self.pm_eff >= cfg.s23_trend_eff) if not np.isnan(self.pm_eff) else False))
        return None


class S18:
    """Last hour: the run to the smooth, untouched pool in the 15:15 to 15:45 macro. The entry is a foothold gap
    toward relative equal highs (lows) the day left untaken; a tight stop; one limit at the pool.
    [OURS] smooth = two or more 5-minute swing points of the regular session within eq_tol_frac that nothing has
    traded through since; only one side may have such a pool; the foothold is the first 1-minute gap toward it formed
    inside the window; the stop is candle one's."""
    name = "S18"

    def __init__(self, ctx, A, t, cfg):
        self.ctx, self.A, self.t, self.cfg, self.fired = ctx, A, t, cfg, False
        self.plan = None

    def _plan(self, i: int, t: int):
        A, cfg, ctx = self.A, self.cfg, self.ctx
        st, hh, ll, last = five_min(A.h, A.l, self.t, 570, t)
        tol, px, out = cfg.eq_tol_frac * ctx.px, float(A.c[i]), {}
        for side, v in ((1, hh), (-1, ll)):
            pos = swing_points(v, top=side > 0)
            lv = []
            for lvl, k in smooth_groups(v[pos], pos, tol, side > 0):
                a = int(last[k]) + 1
                taken = a <= i and ((A.h[a:i + 1].max() > lvl) if side > 0 else (A.l[a:i + 1].min() < lvl))
                if not taken and (lvl - px) * side > 0:
                    lv.append(lvl)
            if lv:
                out[side] = min(lv, key=lambda x: abs(x - px))
        return (next(iter(out.items())) if len(out) == 1 else (0, np.nan))

    def on_bar(self, i: int):
        cfg, A, t = self.cfg, self.A, int(self.t[i])
        if self.fired or not (cfg.s18_window[0] <= t <= cfg.s18_window[1]):
            return None
        if self.plan is None:
            self.plan = self._plan(i, t)                 # fixed at 15:15 from the bars closed by then
            self.i0 = i
        side, lvl = self.plan
        if not side:
            return None
        if (A.h[i] > lvl) if side > 0 else (A.l[i] < lvl):
            self.plan = (0, np.nan)                      # the pool went without us
            return None
        for g in A.by_i.get(i, ()):
            if g.dir != side or g.i - 2 < self.i0:
                continue
            self.fired = True
            return _gap_signal("S18", g, cfg, [float(lvl)], cfg.s18_window[1], cfg.flat_time, False,
                               pool_dist_frac=abs(lvl - g.near(cfg.entry_depth)) / self.ctx.px)
        return None


class S15:
    """Short near the all-time high. The index is at or near its old high after a run of up-close days; the session
    runs above a high; the first 1-minute gap down that displaces is sold on the return; a wide stop above the day's
    high; the nearest pools below are the targets.
    [OURS] old high = the highest high of the last 250 sessions, "near" = within 1%, a run of up closes = 5 of the
    last 7; the high run = the prior session's high. He scopes this to experienced traders (093 0:14:02)."""
    name = "S15"

    def __init__(self, ctx, A, t, cfg):
        self.ctx, self.A, self.t, self.cfg, self.fired = ctx, A, t, cfg, False
        prev_c = ctx.day.o if np.isnan(ctx.org_base) else ctx.org_base
        self.on = (not np.isnan(ctx.old_high) and prev_c >= ctx.old_high * (1 - cfg.s15_near_frac)
                   and ctx.up_days >= cfg.s15_up_days)
        self.pdh = next((x.px for x in ctx.levels if x.name == "pdh_eth"), np.nan)
        self.day_hi, self.ran_i, self.started = -np.inf, -1, False

    def on_bar(self, i: int):
        cfg, ctx, A, t = self.cfg, self.ctx, self.A, int(self.t[i])
        if not self.on or self.fired:
            return None
        if not self.started:                             # the session's bars before the engine's first bar (18:00 on)
            self.started = True
            if i > 0:
                self.day_hi = float(A.h[:i].max())
                over = np.flatnonzero(A.h[:i] > self.pdh)
                if len(over):
                    self.ran_i = int(over[0])
        self.day_hi = max(self.day_hi, float(A.h[i]))
        if self.ran_i < 0 and A.h[i] > self.pdh:
            self.ran_i = i
        if self.ran_i < 0 or not (cfg.s15_window[0] <= t <= cfg.s15_window[1]):
            return None
        for g in A.by_i.get(i, ()):
            if g.dir != -1 or not g.broke or g.i - 2 < self.ran_i:
                continue
            self.fired = True
            entry = g.near(cfg.entry_depth)
            tg = [p.px for p in nearest_pools(ctx, t, -1, entry)][:2]
            sig = _gap_signal("S15", g, cfg, tg, cfg.s15_window[1], cfg.flat_time, False,
                              old_high_frac=(ctx.old_high - entry) / ctx.px, up_days=ctx.up_days,
                              above_old_high=bool(self.day_hi > ctx.old_high))
            sig.stop = self.day_hi + cfg.tick            # [ICT S15] above the day's high, left wide
            return sig
        return None


def add_signal(pos_side: int, entry: float, stop0: float, stop_now: float, parent: Signal, i_in: int, n_adds: int,
               A: DayArrays, i: int, cfg: Config):
    """S9: an add inside an unfinished run. A new 1-minute gap in the position's direction, formed after the fill
    and lying between the entry and the pool the position is aiming for; a limit at its near quarter; the stop is
    candle one's or the position's own, whichever is closer; the target is the same pool. Returns (Signal, L16d ok).
    [ICT R12.34 / L16d] an add belongs in the entry-side half of the range from the entry's origin to the target."""
    if n_adds >= cfg.s9_max_adds or not parent.targets:
        return None
    final = parent.targets[-1]
    for g in A.by_i.get(i, ()):
        if g.dir != pos_side or g.i - 2 < i_in:
            continue
        px = g.near(cfg.entry_depth)
        if (px - entry) * pos_side <= 0 or (final - px) * pos_side <= 0:
            continue
        c1 = g.c1 - g.dir * cfg.tick
        stop = max(c1, stop_now) if pos_side > 0 else min(c1, stop_now)
        eq = (stop0 + final) / 2
        sig = Signal("S9", pos_side, "limit", float(px), float(stop), [float(final)], (g.lo, g.hi), cfg.order_ttl,
                     parent.t_exit - 1, parent.t_exit, False, True,
                     dict(gap_size=g.size, disp=g.disp, broke=g.broke, parent=parent.setup, add_no=n_adds + 1,
                          run_frac=(px - stop0) / (final - stop0) if final != stop0 else np.nan))
        return sig, bool((eq - px) * pos_side >= 0)
    return None


SETUPS = {"S1": S1, "S4": S4, "S5": S5, "S11": S11, "S20": S20,
          "S19": S19, "S12": S12, "S22": S22, "S6": S6, "S21": S21, "S23": S23, "S18": S18, "S15": S15}
