"""L03 calendar: the tags each trading day carries, and the three calendar gates (L03, L13 calendar, L16a).

Sources: data/mentorship/macro_risk_dates.csv (official pages, 2016 on: payrolls, CPI, FOMC, PPI 2016-18, 10:00
releases, roll weeks), the PPI list of mentorship/calendar.py for 2019 on, US holidays by rule, and for the early
choose years data/mentorship/macro_risk_dates_2010_13.csv (built by runs/model2026/build_cal_2010_13.py from ALFRED
release dates and the Fed's FOMC history pages). The engine refuses 2014-15 and anything before 2010: no calendar.
"""
from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "mentorship" / "macro_risk_dates.csv"
CSV_EARLY = ROOT / "data" / "mentorship" / "macro_risk_dates_2010_13.csv"
FIRST_YEAR = 2010
NO_CALENDAR = (2014, 2015)             # sealed years: no release dates in the repo, and none are needed


def easter(y: int) -> dt.date:
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    j, k = c // 4, c % 4
    m = (a + 11 * h) // 319
    r = (2 * e + 2 * j - k - h + m + 32) % 7
    n = (h - m + r + 90) // 25
    p = (h - m + r + n + 19) % 32
    return dt.date(y, n, p)


def _nth(y: int, m: int, wd: int, n: int) -> dt.date:
    """n-th weekday `wd` (Mon=0) of a month; n=-1 is the last."""
    if n > 0:
        d = dt.date(y, m, 1)
        d += dt.timedelta((wd - d.weekday()) % 7)
        return d + dt.timedelta(7 * (n - 1))
    d = dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(1)
    return d - dt.timedelta((d.weekday() - wd) % 7)


def holidays(y: int) -> tuple[set, set]:
    """(actual dates of fixed-date bank holidays, weekdays on which banks or the stock market are closed)."""
    fixed = [dt.date(y, 1, 1), dt.date(y, 7, 4), dt.date(y, 11, 11), dt.date(y, 12, 25)]
    if y >= 2021:
        fixed.append(dt.date(y, 6, 19))
    closed = {_nth(y, 1, 0, 3), _nth(y, 2, 0, 3), _nth(y, 5, 0, -1), _nth(y, 9, 0, 1), _nth(y, 10, 0, 2),
              _nth(y, 11, 3, 4), easter(y) - dt.timedelta(2)}
    for d in fixed:
        closed.add(d - dt.timedelta(1) if d.weekday() == 5 else d + dt.timedelta(1) if d.weekday() == 6 else d)
    return set(fixed), closed


def _prev_weekday(d: dt.date) -> dt.date:
    d -= dt.timedelta(1)
    while d.weekday() >= 5:
        d -= dt.timedelta(1)
    return d


def _next_weekday(d: dt.date) -> dt.date:
    d += dt.timedelta(1)
    while d.weekday() >= 5:
        d += dt.timedelta(1)
    return d


class Calendar:
    def __init__(self, years=range(FIRST_YEAR, 2028)):
        self.ev: dict[str, set] = {k: set() for k in ("cpi", "ppi", "nfp", "fomc", "news10", "roll_week")}
        recs = []
        for path in (CSV_EARLY, CSV):
            with open(path, newline="") as f:
                rows = [r for r in csv.reader(x for x in f if not x.startswith("#"))]
            recs += [dict(zip(rows[0], r)) for r in rows[1:]]
        for row in recs:
            d = dt.date.fromisoformat(row["date"])
            tag = row["tag"]
            if tag in ("cpi", "ppi", "nfp", "fomc", "roll_week"):
                self.ev[tag].add(d)
            if row["time_et"] == "10:00":
                self.ev["news10"].add(d)
        try:   # PPI from 2019 on lives in the older engine's calendar module
            from mentorship import calendar as mcal
            self.ev["ppi"] |= {d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d)) for d in mcal.DT.PPI}
        except Exception as e:   # pragma: no cover
            raise RuntimeError(f"PPI dates not found in mentorship/calendar.py: {e}")
        self.fixed, self.closed = set(), set()
        for y in years:
            fx, cl = holidays(y)
            self.fixed |= fx
            self.closed |= cl
        self.holy = set()
        for y in years:
            e = easter(y)
            self.holy |= {e - dt.timedelta(k) for k in (6, 5, 4, 3)}   # Monday to Thursday after Palm Sunday
        self.heavy = self.ev["cpi"] | self.ev["ppi"] | self.ev["nfp"]
        self.heavy_eve = {_prev_weekday(d) for d in self.heavy}
        self.fomc_eve = {_prev_weekday(d) for d in self.ev["fomc"]}
        self.nfp_week = set()
        for d in self.ev["nfp"]:
            mon = d - dt.timedelta(d.weekday())
            self.nfp_week |= {mon + dt.timedelta(k) for k in range(5)}

    def tags(self, d: dt.date) -> frozenset:
        if d.year < FIRST_YEAR or d.year in NO_CALENDAR:
            raise ValueError(f"no release calendar for {d.year}: {d}")
        t = {k for k, s in self.ev.items() if d in s}
        if d in self.fomc_eve:
            t.add("fomc_eve")
        if d in self.heavy_eve:
            t.add("heavy_eve")
        if d in self.nfp_week:
            t.add("nfp_week")
        if d in self.holy:
            t.add("holy_week")
        if d in self.closed:
            t.add("bank_holiday")
        if d.weekday() == 0 and ((d - dt.timedelta(1)) in self.fixed or (d - dt.timedelta(2)) in self.fixed):
            t.add("post_holiday_monday")          # [ICT R3.23] a weekend bank holiday makes Monday a no-touch day
        if _prev_weekday(d) in self.closed:
            t.add("day_after_holiday")            # [ICT R3.28]
        if _next_weekday(d) in self.closed:
            t.add("holiday_eve")                  # not covered by the lectures (7d item 12): logged only
        return frozenset(t)


def gate_l03(tags: frozenset, tod: int, cfg) -> tuple[bool, str]:
    """Release, FOMC and holiday no-trade windows. `tod` = minute of the New York day of the entry decision."""
    if "bank_holiday" in tags or "post_holiday_monday" in tags:
        return False, "holiday"
    if "fomc_eve" in tags:
        return False, "fomc_eve"
    if "fomc" in tags and not (cfg.fomc_mode == "first_hour" and 570 <= tod <= 630):
        return False, "fomc"
    if tags & {"cpi", "ppi", "nfp"} and tod < cfg.print_wait_until:
        return False, "before_print"
    if "news10" in tags and 600 + cfg.news10_block[0] <= tod <= 600 + cfg.news10_block[1]:
        return False, "news10"
    return True, ""


def gate_l13_calendar(tags: frozenset) -> tuple[bool, str]:
    if "roll_week" in tags:
        return False, "roll_week"
    if "holy_week" in tags:
        return False, "holy_week"
    return True, ""


def gate_l16a(tags: frozenset, weekday: int, cfg) -> tuple[bool, str]:
    """Loss filter (a): his reserved days as a hard filter (R3.23, R2.13, R3.5, R3.7, R3.28)."""
    if "post_holiday_monday" in tags or "bank_holiday" in tags:
        return False, "holiday"
    if "day_after_holiday" in tags:
        return False, "day_after_holiday"
    if "nfp" in tags:
        return False, "payroll_day"
    if "heavy_eve" in tags:
        return False, "eve_of_release"
    if cfg.l16a_mondays and weekday == 0 and "nfp_week" not in tags:
        return False, "monday"
    return True, ""
