"""Forward log for FM-E (shorting small-cap gap-ups): snapshots of Interactive Brokers' free shortable-shares file.

Runs on the LAPTOP from Windows Task Scheduler every 15 minutes (no Claude session, no key, standard library only):

    pythonw runs\\paper_gap\\borrow_snapshot.py            # saves a snapshot only inside a slot that has none yet
    python  runs\\paper_gap\\borrow_snapshot.py --force    # saves one now (slot "manual"), to test the connection
    python  runs\\paper_gap\\borrow_snapshot.py --status   # prints the log's last lines

Why the laptop: the file is served by FTP only (ftp2 / ftp3.interactivebrokers.com, user "shortstock", no password, file
usa.txt: one row a US stock with the shares available to short and the indicative fee rate, refreshed about every 15
minutes). The cloud container reaches HTTPS only. The file is perishable: yesterday's cannot be fetched tomorrow.

Slots, in UTC so the laptop's time zone and daylight saving do not matter (weekdays only):
    pre   13:00-13:29   before the open in summer (09:00 New York)
    o1    13:30-13:59   the open in summer time (09:30 New York)
    o2    14:30-14:59   the open in winter time (09:30 New York)
    c     20:30-20:59   near the close
    eod   21:30-21:59   Nasdaq's public screener (last price, % change, volume of every listed stock): a keyless
                        fallback list of the day's movers. The real gap list comes later from daily bars.
Files: data/ibkr_short/usa_YYYYMMDD_<slot>.txt.gz, data/ibkr_short/nasdaq_YYYYMMDD_eod.json.gz, data/ibkr_short/log.csv.
What the log is for, and the line it is read against, is PREREG_PAPER_GAP.md.
"""
from __future__ import annotations

import csv
import datetime as dt
import ftplib
import gzip
import io
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "ibkr_short"
LOG = OUT / "log.csv"
HOSTS, USER, NAME = ("ftp2.interactivebrokers.com", "ftp3.interactivebrokers.com"), "shortstock", "usa.txt"
NASDAQ = "https://api.nasdaq.com/api/screener/stocks?tableonly=true&limit=25000&offset=0"
SLOTS = (("pre", 13 * 60, 13 * 60 + 29), ("o1", 13 * 60 + 30, 13 * 60 + 59), ("o2", 14 * 60 + 30, 14 * 60 + 59),
         ("c", 20 * 60 + 30, 20 * 60 + 59), ("eod", 21 * 60 + 30, 21 * 60 + 59))


def slot_of(now: dt.datetime) -> str | None:
    """The slot a UTC time falls in, or None (weekends and every other minute)."""
    if now.weekday() >= 5:
        return None
    m = now.hour * 60 + now.minute
    for name, a, z in SLOTS:
        if a <= m <= z:
            return name
    return None


def target(now: dt.datetime, slot: str) -> Path:
    day = now.strftime("%Y%m%d")
    return OUT / (f"nasdaq_{day}_eod.json.gz" if slot == "eod" else f"usa_{day}_{slot}.txt.gz")


def fetch_ibkr() -> bytes:
    """Tries each host in turn (IBKR's help page names ftp2; ftp3 is the older mirror)."""
    err = None
    for host in HOSTS:
        try:
            buf = io.BytesIO()
            with ftplib.FTP(host, timeout=30) as f:
                f.login(USER, "")
                f.retrbinary(f"RETR {NAME}", buf.write)
            return buf.getvalue()
        except Exception as e:                                     # try the next host
            err = e
    raise err


def fetch_nasdaq() -> bytes:
    req = urllib.request.Request(NASDAQ, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    return urllib.request.urlopen(req, timeout=90).read()


def describe(raw: bytes, slot: str) -> tuple[int, str]:
    """Rows and the file's own timestamp line (IBKR: '#BOF|date|time')."""
    if slot == "eod":
        return raw.count(b'"symbol"'), ""
    lines = raw.split(b"\n")
    stamp = lines[0].decode("ascii", "replace").strip() if lines else ""
    return sum(1 for x in lines if x and not x.startswith(b"#")), stamp


def save(now: dt.datetime, slot: str) -> str:
    OUT.mkdir(parents=True, exist_ok=True)
    path = target(now, slot) if slot != "manual" else OUT / f"usa_{now.strftime('%Y%m%d_%H%M')}_manual.txt.gz"
    try:
        raw = fetch_nasdaq() if slot == "eod" else fetch_ibkr()
        rows, stamp = describe(raw, slot)
        if rows < 1000:
            raise ValueError(f"only {rows} rows")
        with gzip.open(path, "wb") as g:
            g.write(raw)
        note = "ok"
    except Exception as e:                                         # logged; the next run in the slot tries again
        rows, stamp, note = 0, "", f"FAILED {type(e).__name__}: {e}"[:200]
    new = not LOG.exists()
    with LOG.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["utc", "slot", "file", "rows", "file_stamp", "note"])
        w.writerow([now.strftime("%Y-%m-%d %H:%M:%S"), slot, path.name if note == "ok" else "", rows, stamp, note])
    return note


def main(argv: list[str]) -> None:
    now = dt.datetime.now(dt.timezone.utc)
    if "--status" in argv:
        print(LOG.read_text()[-1500:] if LOG.exists() else "no log yet")
        return
    if "--force" in argv:
        print(save(now, "manual"))
        return
    slot = slot_of(now)
    if slot and not target(now, slot).exists():
        save(now, slot)


if __name__ == "__main__":
    main(sys.argv[1:])
