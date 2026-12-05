"""Every switch and number of the engine, in one place.

Tags in the comments: [ICT Rx.y] = stated in the 2026 lectures (rule id in docs/model_2026/OUTLINE.md);
[OURS] = our interpretation of a term he judges by eye or never gives (MODEL.md, "If this is ever built").
Fractions "of price" are of the TRADED price (bar price minus the back-adjustment), so one setting scales
across years: 0.0004 of 25,000 is his "10 handles".
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field, replace

# Gates in the order MODEL.md stacks them. A trade needs every ENFORCED gate to pass. A gate listed in
# `Config.soft` is still scored and logged on every trade but does not block it (used by the loss study).
GATES = (
    "L01_regime",    # high resistance: the last daily candles share each other's range        [ICT R1.4]
    "L01_january",   # January is not traded with real money                                    [ICT R1.1]
    "L03_calendar",  # release, FOMC and holiday no-trade windows                               [ICT R3.3, R3.5, R3.6, R3.11, R3.23]
    "L13_calendar",  # rollover week and the days after Palm Sunday                             [ICT R13.4]
    "L04_bias",      # a daily bias with a draw exists                                          [ICT R4.3]
    "L04_side",      # the trade is on the bias side                                            [ICT R4.8]
    "L06_level",     # the entry is at a level marked before the session, not "no man's land"   [ICT R8.3]
    "L08_array",     # the gap came from displacement through a short-term high or low          [ICT R8.1]
    "L10_stop",      # the structural stop is neither too small nor too wide                    [ICT R10.5, R10.11]
    "L11_target",    # a pool or inefficiency is left in range                                  [ICT R11.1]
    "L13_done",      # done after the day's target, or after the third failed array             [ICT R13.14, R13.22]
    "L14_size",      # at least one micro fits the risk budget                                  [ICT R14.1, R14.4]
    "L16a_calendar", # loss filter (a): his poor-calendar days as a hard filter (student scope)
    "L16b_level",    # loss filter (b): entry at a projection, daily array, gap grade, week gap or range extreme
    "L16e_after_stop",  # loss filter (e): after a stop-out stand aside, or take the other side once
    "L16d_add_half",    # loss filter (d): an add only in the entry-side half of the run (always true for a first entry)  [ICT R12.34]
)
# L05 (clock), L07 (setup), L09 (entry) are the detectors themselves, not gates. L12 is management (`manage`).
# L16c is L13_done. L16d applies to S9 adds only. L16f is the `stop_mode` switch below.

BASE_SETUPS = ("S1", "S4", "S5", "S11", "S20")                      # built in v0.1
NEW_SETUPS = ("S19", "S12", "S22", "S6", "S21", "S23", "S18", "S15", "S9")   # built in v0.3 (S9 = adds, handled by the engine)
ALL_SETUPS = BASE_SETUPS + NEW_SETUPS


@dataclass(frozen=True)
class Config:
    # ---- L00 scope ----
    symbol: str = "NQ"                 # [ICT R0.1]
    tick: float = 0.25
    flat_time: int = 15 * 60 + 55      # [ICT R0.6] intraday only; [OURS] the minute everything is closed
    setups: tuple = ("S1", "S4", "S5", "S11", "S20")
    soft: frozenset = frozenset()      # gates that are logged but not enforced

    # ---- costs: Schwab (decisions.md items 45, 46) ----
    comm_side: float = 2.25            # per contract per side, mini or micro
    fee_side_micro: float = 0.37       # exchange + NFA per side (the audit's figure, unconfirmed)
    fee_side_mini: float = 1.40
    slip_ticks: int = 1                # [OURS] market and stop orders give up one tick
    limit_through_ticks: int = 1       # [OURS] a limit fills only when price trades one tick THROUGH it
    usd_pt_micro: float = 2.0
    usd_pt_mini: float = 20.0
    ref_px_now: float = 25_000.0       # [OURS] NQ's level in the 2026 lectures (24,800 to 30,100), low end. The flat
                                       #   $ fee is a bigger share of a trade when the index is lower, so R_micro_now
                                       #   restates the micro cost for the same percentage stop at this price.

    # ---- L01 long-horizon context ----
    hr_days: int = 3                   # [OURS] high resistance = the last 3 daily ranges overlap ...
    hr_overlap: float = 0.60           # [OURS] ... by 60% or more (shared range / combined range)
    skip_january: bool = True          # [ICT R1.1]

    # ---- L03 calendar ----
    fomc_mode: str = "out"             # [ICT R3.6, C14] "out" = student rule (decision day and the day before);
                                       #   "first_hour" = his own (entries 09:30-10:30 on the day, day before out)
    print_wait_until: int = 9 * 60 + 30  # [ICT R3.5; C4 open] on CPI, PPI, payroll days no entry before 09:30
    news10_block: tuple = (-5, 1)      # [OURS for R3.11] no new entry from 09:55 to 10:01 on a 10:00 release day

    # ---- L04 daily bias ----
    bias_max_age: int = 10             # [OURS] a bias older than 10 sessions is stale: "both sides can be argued"
    daily_lookback: int = 60           # [ICT R6.1] 20 / 40 / 60 day look-back
    draw_min_frac: float = 0.002       # [OURS] a draw must be at least 0.2% of price away

    # ---- L06 levels ----
    level_tol_frac: float = 0.0002     # [OURS] "on a level" = within 0.02% of price (5 points at 25,000)
    org_keep_days: int = 5             # [ICT R2.2] opening gaps kept at least five trading days
    eq_tol_frac: float = 0.00012       # [OURS] relative equal highs or lows: within 0.012% of price (3 pts at 25,000)

    # ---- L08 array qualification ----
    disp_k: float = 2.0                # [OURS] displacement: the gap's middle candle is >= 2x the median 1-minute
    disp_window: int = 30              #        range of the 30 minutes before it
    gap_min_frac: float = 0.00008      # [OURS] ignore gaps under 0.008% of price (2 points at 25,000)

    # ---- L09 entry ----
    entry_depth: float = 0.25          # [ICT R9.1, C1] in the near half of the gap; [OURS] a quarter of the way in
    order_ttl: int = 20                # [OURS] an unfilled order is cancelled after 20 minutes
    far_half_cancel: bool = True       # [ICT R8.6] a body closing in the far half cancels the order

    # ---- L10 stop ----
    stop_mode: str = "candle_one"      # [ICT R10.1] one tick beyond candle one; "structure" = L16f (behind the swing)
    stop_min_frac: float = 0.0002      # [OURS for R10.5] under 0.02% of price the stop is widened to this
    stop_max_frac: float = 0.0020      # [OURS from R10.16: 48.5 points at about 25,000] wider than this: no trade

    # ---- L11 targets ----
    min_rr: float = 1.0                # [OURS] the first target must be at least 1x the stop distance away
    partial_frac: float = 0.5          # [OURS; R11.11 gives a quarter to two thirds] share closed at the first target

    # ---- L12 management ----
    be_after_t1: bool = True           # [ICT R12.2 "after a partial, move the stop"; OURS: to the entry price]
    max_candles_in_gap: int = 5        # [ICT R12.25 "no more than five"] 0 switches the time test off
    done_after_target: bool = True     # [ICT R13.22 / L16c]
    max_failed_arrays: int = 3         # [ICT R13.14] done for the morning after the third failed array

    # ---- L12 management layer, v0.5 (docs/model_2026/ENGINE.md, "The management layer added in v0.5") ----
    manage: bool = False               # the layer's switch. Off = v0.1 to v0.4 to the trade
    early_partial_frac: float = 1 / 3  # [OURS; "one of three at each of three levels" (088), three micros at most R14.3]
    early_partial_min_way: float = 0.5  # [ICT 041 "I just don't want to take a partial below halfway"; R12.27]
    fast_run_bars: int = 5             # [OURS for R11.8 "delivered in a few minutes"] the halfway close comes within
                                       #   five 1-minute candles of the fill
    # With `manage` on: the stop goes to cost after any partial [ICT R12.2, R12.21], to cost on the first close
    # through a short-term high or low beyond the entry [ICT R10.18], and behind the start of each later leg
    # [ICT R12.3, R12.5]. "Cost" is `Engine.cover_pts`: the micro round trip at `ref_px_now`, scaled to the day's price.

    # ---- L14 risk and size ----
    account_usd: float = 25_000.0      # [OURS] he gives no account size; used only to count micros
    risk_frac: float = 0.005           # [ICT R14.1] a quarter to a half of one percent
    max_micros: int = 3                # [ICT R14.3] one to three micros
    min_micros_for_partial: int = 2    # [ICT R12.5] with one contract there is no partial

    # ---- L16 loss filter ----
    l16a_mondays: bool = True          # [ICT R2.13] Mondays out unless it is payroll week
    after_stop_mode: str = "other_side_once"   # [ICT R12.30 / L16e] or "stand_aside"

    # ---- setup numbers ----
    s1_window: tuple = (7 * 60, 9 * 60 + 29)
    s1_exit: int = 9 * 60 + 29         # [ICT R5.5] pre-market trades run to the bell; [OURS] flat at 09:29
    s4_window: tuple = (9 * 60 + 31, 10 * 60)
    s4_min_gap_frac: float = 0.0020    # [ICT C37: 15, 20-30 or 30-40 handles from the open to the midpoint, at about
                                       #   29,000; OURS the middle figure: midpoint 30 handles away = a gap of 0.2%]
    s5_window: tuple = (9 * 60 + 30, 10 * 60)
    s5_ttl: int = 10                   # [OURS] the reversal must trigger within 10 minutes of the raid's extreme
    s5_entry: str = "stop"             # [ICT R9.2 "a market or stop order"] "stop" = a resting stop order one tick through
                                       #   the open of the candle at the level (v0.1). On 1-minute bars a fill and a
                                       #   new extreme inside one bar cannot be put in order, and v0.1 books those as
                                       #   losses. "close" = wait for a 1-minute CLOSE back through that open [R9.10 an
                                       #   up-close candle off the level], then a market order at the next open: nothing
                                       #   inside a bar has to be guessed.
    s11_windows: tuple = ((9 * 60 + 30, 11 * 60 + 30), (13 * 60 + 30, 15 * 60 + 30))
    s11_purge_lookback: int = 30       # [OURS] the gap "just before" the purge formed within 30 minutes of it
    s20_window: tuple = (9 * 60, 10 * 60)
    s20_stop_frac: float = 0.25        # [OURS; "Stop: not shown"] a quarter of the range beyond the projection

    # ---- the nine setups added in v0.3 (docs/model_2026/ENGINE.md, "The nine setups added in v0.3") ----
    # S19 release morning [ICT S19, R3.3, R3.8]
    s19_start: int = 8 * 60 + 45       # [ICT R3.4 "about 15 minutes"; C4 open] the earliest minute an order may rest
    s19_reach_until: int = 10 * 60 + 30  # [OURS] the print must reach one of the two marked arrays by 10:30
    s19_last: int = 11 * 60            # [OURS] last minute the order may fill (his fills: 08:55 to 10:21)
    s19_min_dist_frac: float = 0.001   # [OURS] a marked array is at least 0.1% of price from the 08:29 close
    # S12 lunch macro [ICT S12, R5.11, R11.13]
    s12_window: tuple = (10 * 60 + 30, 13 * 60 + 30)   # [ICT R5.11] 11:30 to 13:30, starting no earlier than 10:30
    # S22 Monday run to the new week opening gap [ICT S22]
    s22_window: tuple = (8 * 60 + 30, 9 * 60)          # [ICT S22 "at 08:30"; OURS the gap must form by 09:00]
    s22_last: int = 9 * 60 + 29        # [OURS] the order may fill until the bell
    s22_untouched_from: int = -240     # [OURS] "never traded to it": no trade back into the gap from 20:00 Sunday on
    s22_min_dist_frac: float = 0.0015  # [OURS] price has moved at least 0.15% of price away from the gap ...
    s22_max_dist_frac: float = 0.010   # [OURS for "some crazy runaway", 7c item 42] ... and no more than 1%
    # S6 first hour's dealing range [ICT S6]
    s6_window: tuple = (10 * 60 + 30, 12 * 60)         # [ICT S6 "at 10:30"; OURS to 12:00, his fills 10:54 to 12:00]
    # S21 inside a graded daily array [ICT S21]
    s21_window: tuple = (7 * 60, 11 * 60 + 30)         # [OURS] his fills run 07:13 to 11:21
    s21_min_array_frac: float = 0.0032  # [OURS] the daily array is at least 16 level-tolerances high, so that its
                                        #   eighths are two tolerances apart and "on an octant" means something
    # S23 macro trap [ICT S23, R5.7, R13.25]
    s23_windows: tuple = ((9 * 60 + 50, 10 * 60 + 10), (10 * 60 + 50, 11 * 60 + 10), (13 * 60 + 50, 14 * 60 + 10))
    s23_trend_eff: float = 0.6         # [OURS for "trending" 07:00-09:00, R5.19] net move / range; logged, not required
    # S18 last hour [ICT S18, R5.13]
    s18_window: tuple = (15 * 60 + 15, 15 * 60 + 45)
    # S15 short near the all-time high [ICT S15, R6.21, R4.20]
    s15_window: tuple = (7 * 60, 11 * 60 + 30)         # [OURS] his four shorts: 08:16 to 10:51
    s15_high_days: int = 250           # [OURS] the "old high" is the highest high of the last 250 sessions
    s15_near_frac: float = 0.01        # [OURS] "near": the prior close is within 1% of it
    s15_up_days: int = 5               # [OURS for "a long run of up-close days"] 5 of the last 7 closes were up
    # S9 adds [ICT S9, R9.6, R12.34]
    s9_max_adds: int = 3               # [ICT 122 "a position of four micro contracts"] three adds at most, one micro each

    def with_(self, **kw) -> "Config":
        return replace(self, **kw)

    def enforced(self, gate: str) -> bool:
        return gate not in self.soft

    def key(self) -> str:
        d = asdict(self)
        d["soft"] = sorted(d["soft"])
        if not self.manage:                # the keys of v0.1 to v0.4b stay what the ledger holds
            for k in MANAGE_FIELDS:
                d.pop(k)
        return hashlib.sha1(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()[:10]


MANAGE_FIELDS = ("manage", "early_partial_frac", "early_partial_min_way", "fast_run_bars")

# The loss-study configuration: the detectors and the structural gates stay on; every context gate is logged
# only, so the trades each one WOULD have blocked are in the log beside the ones it lets through.
STUDY_SOFT = frozenset({
    "L01_regime", "L01_january", "L03_calendar", "L13_calendar", "L04_bias", "L04_side", "L06_level",
    "L13_done", "L16a_calendar", "L16b_level", "L16e_after_stop", "L16d_add_half",
})


def study_config(base: Config | None = None) -> Config:
    return (base or Config()).with_(soft=STUDY_SOFT)


# ---- v0.2 (2026-12-05): chosen by the rule written in docs/model_2026/TESTING.md section 4 before 2010-13 was run ----
# Gates whose failing trades did BETTER than the rest in both 2019-22 and 2010-13 are logged only; the S5 entry waits
# for a close so nothing inside a 1-minute bar is guessed. No number is re-tuned.
V02_SOFT = frozenset({"L04_side", "L03_calendar", "L01_january"})
V02B_SOFT = frozenset({"L04_side"})        # sensitivity: his stated calendar and January rules stay enforced
V04_SOFT = frozenset({"L04_side", "L04_bias", "L03_calendar"})   # wrong way in both periods on the v0.3 study runs


def model_config(model: str = "v0.1", study: bool = False) -> Config:
    """The named model versions. `study` logs every context gate without enforcing it."""
    if model == "v0.1":
        cfg = Config()
    elif model in ("v0.2", "v0.2b"):
        cfg = Config(s5_entry="close", soft=V02_SOFT if model == "v0.2" else V02B_SOFT)
    elif model in ("v0.3", "v0.3s"):
        # v0.3 = v0.2's gates with all fourteen setups; v0.3s = the same setups with EVERY gate enforced (MODEL.md as stacked)
        cfg = Config(s5_entry="close", setups=ALL_SETUPS, soft=V02_SOFT if model == "v0.3" else frozenset())
    elif model in ("v0.4", "v0.4b"):
        # chosen by the rule of TESTING.md section 9 from the v0.3 study runs of both periods: S23 as built is set
        # aside; v0.4 logs L04 side, L04 bias and L03 calendar only; v0.4b enforces every gate.
        cfg = Config(s5_entry="close", setups=tuple(x for x in ALL_SETUPS if x != "S23"),
                     soft=V04_SOFT if model == "v0.4" else frozenset())
    elif model in ("v0.5", "v0.5b"):
        # v0.4 and v0.4b with the L12 management layer on (TESTING.md section 13). No other change.
        cfg = Config(s5_entry="close", setups=tuple(x for x in ALL_SETUPS if x != "S23"),
                     soft=V04_SOFT if model == "v0.5" else frozenset(), manage=True)
    else:
        raise ValueError(f"unknown model {model!r}")
    return cfg.with_(soft=STUDY_SOFT) if study else cfg
