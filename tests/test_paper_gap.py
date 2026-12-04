"""Forward borrow log: the slots are in UTC, weekdays only, and each slot names one file a day."""
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "paper_gap"))
import borrow_snapshot as B  # noqa: E402

U = dt.timezone.utc


def test_slots():
    fri = dt.datetime(2026, 12, 4, 13, 31, tzinfo=U)
    assert B.slot_of(fri) == "o1" and B.slot_of(fri.replace(hour=14, minute=45)) == "o2"
    assert B.slot_of(fri.replace(hour=13, minute=5)) == "pre" and B.slot_of(fri.replace(hour=20, minute=59)) == "c"
    assert B.slot_of(fri.replace(hour=21, minute=40)) == "eod"
    assert B.slot_of(fri.replace(hour=14, minute=5)) is None and B.slot_of(fri.replace(hour=3)) is None
    assert B.slot_of(dt.datetime(2026, 12, 5, 13, 31, tzinfo=U)) is None          # Saturday


def test_one_file_a_slot_a_day():
    a = dt.datetime(2026, 12, 4, 13, 31, tzinfo=U)
    assert B.target(a, "o1").name == "usa_20261204_o1.txt.gz"
    assert B.target(a, "o1") == B.target(a.replace(minute=46), "o1")
    assert B.target(a, "eod").name == "nasdaq_20261204_eod.json.gz"


def test_describe_counts_rows_and_reads_the_stamp():
    raw = b"#BOF|2026.12.04|09:30:05\n#SYM|CUR|NAME|CON|ISIN|REBATERATE|FEERATE|AVAILABLE|\nA|USD|X|1|US|1|0.25|>10000000|\nB|USD|Y|2|US|1|35.1|1500|\n#EOF|2\n"
    assert B.describe(raw, "o1") == (2, "#BOF|2026.12.04|09:30:05")
