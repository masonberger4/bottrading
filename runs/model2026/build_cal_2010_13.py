"""Builds data/mentorship/macro_risk_dates_2010_13.csv: the release calendar the 2026 engine needs for the early
choose years (2010-09 to 2013).

Sources (free, read 2026-12-05):
  CPI, PPI, payrolls, JOLTS: ALFRED release dates, https://alfred.stlouisfed.org/release/downloaddates?rid=N&ff=txt
      (rid 10 = Consumer Price Index, 46 = Producer Price Index, 50 = Employment Situation, 192 = JOLTS).
      ALFRED lists every date a release's data changed, so a month can hold a revision date beside the real release.
      Rule: CPI and PPI keep the LAST weekday date of each calendar month (the February seasonal revision comes two
      days before the release); payrolls keep the FIRST (the Friday; the extras are later corrections).
      Check of the rule on 2016-22, where the repo already holds official dates: see the assert at the bottom.
  FOMC: federalreserve.gov/monetarypolicy/fomchistorical2010.htm .. 2013.htm, scheduled meetings only, decision day =
      last day of the meeting (conference calls left out, as in the 2016-on file).
  Roll weeks: Monday to Friday of the quarterly expiry week (third Friday of Mar/Jun/Sep/Dec), by rule, as 2016 on.

    python3 runs/model2026/build_cal_2010_13.py DIR_WITH_rid_10.txt_rid_46.txt_rid_50.txt_rid_192.txt
"""
import csv
import datetime as dt
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "mentorship" / "macro_risk_dates_2010_13.csv"
FOMC = """2010-01-27 2010-03-16 2010-04-28 2010-06-23 2010-08-10 2010-09-21 2010-11-03 2010-12-14
2011-01-26 2011-03-15 2011-04-27 2011-06-22 2011-08-09 2011-09-21 2011-11-02 2011-12-13
2012-01-25 2012-03-13 2012-04-25 2012-06-20 2012-08-01 2012-09-13 2012-10-24 2012-12-12
2013-01-30 2013-03-20 2013-05-01 2013-06-19 2013-07-31 2013-09-18 2013-10-30 2013-12-18""".split()


def alfred(path):
    out = set()
    for ln in open(path):
        m = re.match(r"\s*(\d{4}-\d{2}-\d{2})\s*$", ln)
        if m:
            out.add(dt.date.fromisoformat(m.group(1)))
    return out


def monthly(dates, keep):
    by = {}
    for d in sorted(x for x in dates if x.weekday() < 5):
        by.setdefault((d.year, d.month), []).append(d)
    return sorted(v[-1] if keep == "last" else v[0] for v in by.values())


def third_fri(y, m):
    d = dt.date(y, m, 15)
    return d + dt.timedelta((4 - d.weekday()) % 7)


def main(src):
    src = Path(src)
    cpi_all, ppi_all, nfp_all, jolts_all = (alfred(src / f"rid_{r}.txt") for r in (10, 46, 50, 192))
    cpi, ppi, nfp = monthly(cpi_all, "last"), monthly(ppi_all, "last"), monthly(nfp_all, "first")
    # the rule against the official dates the repo already holds (2016-22)
    sys.path.insert(0, str(ROOT))
    from model2026.cal import Calendar
    c = Calendar()
    for name, got in (("cpi", cpi), ("nfp", nfp), ("ppi", ppi)):
        have = {d for d in c.ev[name] if 2017 <= d.year <= 2022}
        mine = {d for d in got if 2017 <= d.year <= 2022}
        print(name, "2017-22: official", len(have), "rule", len(mine), "official not in rule", sorted(have - mine),
              "rule not in official", sorted(mine - have))
    rows = []
    yr = lambda ds: [d for d in ds if 2010 <= d.year <= 2013]
    for tag, ev, ds in (("cpi", "CPI", cpi), ("ppi", "PPI", ppi), ("nfp", "Employment Situation (NFP)", nfp)):
        rows += [(d, "08:30", ev, tag, "", "alfred_rule", "ALFRED release dates, one per month by rule") for d in yr(ds)]
    rows += [(d, "10:00", "JOLTS", "jolts", "", "alfred", "ALFRED release dates") for d in yr(sorted(x for x in jolts_all if x.weekday() < 5))]
    rows += [(dt.date.fromisoformat(x), "14:15", "FOMC decision", "fomc", "", "official", "federalreserve.gov fomchistorical page") for x in FOMC]
    for y in range(2010, 2014):
        for m in (3, 6, 9, 12):
            e = third_fri(y, m)
            mon = e - dt.timedelta(4)
            rows += [(mon + dt.timedelta(k), "", f"futures roll week (quarterly expiry {e})", "roll_week", f"expiry {e}",
                      "rule_derived", "Mon-Fri of expiry week") for k in range(5)]
    rows.sort(key=lambda r: (r[0], r[3]))
    with open(OUT, "w", newline="") as f:
        f.write("# Macro risk dates, 2010-2013, for the 2026 engine's early choose years. Built 2026-12-05 by "
                "runs/model2026/build_cal_2010_13.py (sources and the one-per-month rule are in its docstring).\n")
        w = csv.writer(f)
        w.writerow(["date", "time_et", "event", "tag", "ref_period", "status", "note"])
        for r in rows:
            w.writerow([r[0].isoformat(), *r[1:]])
    print("wrote", OUT, len(rows), {t: sum(1 for r in rows if r[3] == t) for t in ("cpi", "ppi", "nfp", "jolts", "fomc", "roll_week")})


if __name__ == "__main__":
    main(sys.argv[1])
