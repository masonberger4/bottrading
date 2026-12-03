"""ote_ny.scan_day: the ordered New York OTE event of cycle 35 (D58)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import ote_ny as O  # noqa: E402

# 5m candles (open, high, low, close): candle 1 is a swing low at 99, candle 2 makes the day's high 103: leg 99 -> 103
C5 = [(100.2, 100.5, 100.0, 100.1), (100.1, 100.2, 99.0, 100.0), (100.0, 103.0, 99.5, 102.8), (102.8, 102.9, 100.4, 100.6),
      (100.6, 101.0, 100.3, 100.9)]


def day(c3_lows, c3_highs=None, start_mod=520, ph=102.0, pre_hi=-np.inf):
    """1m bars: candles 0-2 are flat copies of their 5m candle; candle 3's five 1m lows are given."""
    o, h, l = [], [], []
    for k, (op, hi, lo, cl) in enumerate(C5):
        for i in range(5):
            if k == 3:
                h.append(c3_highs[i] if c3_highs else 102.9)
                l.append(c3_lows[i])
                o.append(min(h[-1], max(l[-1], 102.0)))
            else:
                o.append(op), h.append(hi), l.append(lo)
    o5, h5, l5, c5 = (np.array([c[i] for c in C5], float) for i in range(4))
    h5[3], l5[3] = max(h[15:20]), min(l[15:20])
    mod = np.arange(start_mod - 15, start_mod + 10)
    comp = np.array([5, 10, 15, 20, 25])
    return O.scan_day(np.array(h), np.array(l), np.array(o), mod, o5, h5, l5, c5, comp, ph, pre_hi, 0.01)


def test_three_levels_fill_in_order_form_a():
    got = day([102.0, 101.4, 100.9, 100.5, 100.5])
    assert [(g[1], g[2], g[3]) for g in got] == [("f382", "ny", "A"), ("f500", "ny", "A"), ("f618", "ny", "A")]
    assert abs(got[2][4] - (103 - 0.618 * 4)) < 1e-9 and got[2][5] == 99.0 and got[2][6] == 103.0
    assert [g[0] for g in got] == [16, 17, 18]            # never before the candle after the leg's end has closed


def test_touch_is_not_a_fill():
    lvl = 103 - 0.618 * 4
    got = day([102.0, 102.0, 102.0, lvl, lvl - 0.005])
    assert "f618" not in [g[1] for g in got if g[0] < 20]


def test_fill_before_the_window_uses_the_leg_up():
    assert day([102.0, 101.4, 100.9, 100.5, 100.5], start_mod=400) == []
    got = day([102.0, 101.4, 100.9, 100.5, 100.5], start_mod=507)      # candle 3 spans 08:27-08:31, candle 4 08:32-08:36
    assert [g[1] for g in got] == ["f618"] and got[0][0] == 18           # f382 / f500 traded at 08:28-08:29: used up


def test_no_fill_after_the_end_is_exceeded():
    got = day([102.9, 102.0, 101.4, 100.9, 100.5], c3_highs=[103.1, 102.9, 102.9, 102.9, 102.9])
    # the old leg (end 103) is over when 103.1 trades; the new leg is known at bar 20 with price already through its
    # 38.2% and 50% levels, so only its 61.8% limit can still fill
    assert [(g[0], g[1], g[6]) for g in got] == [(20, "f618", 103.1)]


def test_form_b_needs_an_untaken_level_within_two_legs():
    lows = [102.0, 101.4, 100.9, 100.5, 100.5]
    assert {g[3] for g in day(lows, ph=110.0)} == {"B"}                 # 7 above the end, leg 4: within 2 legs
    assert day(lows, ph=112.0) == []                                    # too far
    assert day(lows, ph=110.0, pre_hi=110.5) == []                      # taken in the evening session


def test_late_window_is_its_own_label():
    assert {g[2] for g in day([102.0, 101.4, 100.9, 100.5, 100.5], start_mod=700)} == {"late"}
