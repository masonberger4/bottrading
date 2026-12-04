"""Profit lane O1: the tick simulator of the stocks-in-play opening range breakout. A stop order triggers on the first
counted trade through its level, the realistic fill is the quote in force a latency later, the stop loss sits one R
from the entry FILL, and what is not stopped leaves at the close."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "profit"))
import sip_orb as SO  # noqa: E402

DAY = "2019-03-04"
NS = SO.NS
T0 = SO.utc_ns(DAY, "09:35")
TC = SO.utc_ns(DAY, "16:00")


class Fake:
    """Trades by minute and one quote path, held in memory (no network)."""

    def __init__(self, trades, quotes):
        self.day, self.t, self.q, self.calls = DAY, trades, sorted(quotes, reverse=True), 0

    def trades(self, sym, m):
        rows = [(t, p) for t, p in self.t if m <= t < m + 60 * NS]
        return np.array([r[0] for r in rows], dtype=np.int64), np.array([r[1] for r in rows], dtype=float)

    def quote(self, sym, t, a):
        for tq, bp, ap in self.q:
            if tq <= a:
                return bp, ap
        return None


def _bars(trades):
    df = pd.DataFrame(trades, columns=["t", "p"])
    df["m"] = df["t"] - df["t"] % (60 * NS)
    g = df.groupby("m")["p"].agg(["max", "min"])
    return g.index.to_numpy(), g["max"].to_numpy(), g["min"].to_numpy()


PICK = dict(symbol="XYZ", side=1, level=50.00, R=0.20, w=1.0, rank=1, relvol=5.0)


def test_times_and_conditions():
    assert SO.utc_ns("2019-03-04", "09:30") == 14 * 3600 * NS + 30 * 60 * NS          # winter: UTC-5
    assert SO.utc_ns("2019-07-01", "09:30") == 13 * 3600 * NS + 30 * 60 * NS          # summer: UTC-4
    assert SO.tns("2019-03-04T14:35:00.084Z") == T0 + 84_000_000
    assert SO.tns(SO.iso(DAY, T0 + 123)) == T0 + 123
    assert "I" in SO.BAD and "T" in SO.BAD and "@" not in SO.BAD and "F" not in SO.BAD


def test_long_stopped_fill_at_quote_costs_more_than_fill_at_level():
    s = NS
    trades = [(T0 + 5 * s, 49.90), (T0 + 10 * s, 50.00),                    # the trigger: first trade at the level
              (T0 + 12 * s, 50.05), (T0 + 30 * s, 49.86), (T0 + 31 * s, 49.80),
              (T0 + 90 * s, 49.70)]
    quotes = [(T0, 49.88, 49.92), (T0 + 10 * s, 49.99, 50.03),              # in force at the trigger and 100 ms later
              (T0 + 10 * s + NS // 2, 50.02, 50.06),                        # in force one second later
              (T0 + 30 * s, 49.83, 49.87), (T0 + 31 * s, 49.78, 49.82)]
    r = SO.sim_pick(Fake(trades, quotes), PICK, _bars(trades), TC, 49.50)
    assert r["entered"] and r["t_entry"] == T0 + 10 * s
    # the paper's assumption: in at 50.00, stop 49.80 hit at 30 s (49.86 is not through it; 49.80 at 31 s is)
    assert r["in_level"] == 50.00 and r["out_level"] == 49.80 and abs(r["g_level"] + 1.0) < 1e-9
    # realistic: in at the offer 50.03, stop 49.83, first trade at or under it is 49.80 at 31 s, out at the bid 49.78
    assert r["in_q100"] == 50.03 and r["out_q100"] == 49.78 and abs(r["g_q100"] + 1.25) < 1e-9
    # one second late: in at 50.06, stop 49.86 triggers at 30 s, bid one second later is 49.78
    assert r["in_q1s"] == 50.06 and r["out_q1s"] == 49.78 and abs(r["g_q1s"] + 1.40) < 1e-9


def test_short_not_stopped_leaves_at_the_close_and_no_entry_in_the_last_minute():
    s = NS
    pk = dict(PICK, side=-1, level=50.00)
    trades = [(T0 + 60 * s, 50.10), (T0 + 120 * s, 49.99), (T0 + 600 * s, 49.00)]
    quotes = [(T0, 50.05, 50.12), (T0 + 120 * s, 49.97, 50.01)]
    r = SO.sim_pick(Fake(trades, quotes), pk, _bars(trades), TC, 48.00)
    assert r["entered"] and r["in_q100"] == 49.97 and r["kind_q100"] == "close" and r["out_q100"] == 48.00
    assert abs(r["g_q100"] - (49.97 - 48.00) / 0.20) < 1e-9 and abs(r["g_level"] - 10.0) < 1e-9
    late = [(TC - 30 * s, 49.90)]                                           # only trade through the level: last minute
    r2 = SO.sim_pick(Fake(late, quotes), pk, _bars(late), TC, 48.00)
    assert not r2["entered"]


def test_stage_days_are_every_third_and_nothing_sealed():
    SO.calendar = lambda: pd.DataFrame({"date": ["2016-01-04", "2016-01-05", "2016-01-06", "2016-01-07"], "n": range(4)})
    assert SO.stage_days(1) == ["2016-01-04", "2016-01-07"] and SO.stage_days(2) == ["2016-01-05", "2016-01-06"]
    assert SO.LAST_DAY < str(SO.SEAL_FROM.date())
