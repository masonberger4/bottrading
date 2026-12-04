"""The daily paper run: P1 and month-end Treasuries (paper_p1.py), intraday momentum on the ETFs' own bars
(paper_s1e.py), the forum rule FM-C (paper_fmc.py), the tax-loss record TL1 (paper_tl1.py), then the bond-fund trend
books (paper_mf1.py).

    python3 runs/paper_p1/run_all.py              # one run each weekday evening after 18:00 New York
    python3 runs/paper_p1/run_all.py --no-fetch

Paper only, no orders are sent. Writes STORE/report.md with every sleeve, each logged in its own ledger.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_fmc as FC  # noqa: E402
import paper_mf1 as MF  # noqa: E402
import paper_p1 as PP  # noqa: E402
import paper_s1e as SE  # noqa: E402
import paper_tl1 as TP  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    a = ap.parse_args()
    PP.STORE.mkdir(parents=True, exist_ok=True)
    now = pd.Timestamp.now(tz=PP.NY)
    led = PP.add_days(PP.STORE, now, refresh=not a.no_fetch)
    text = PP.report(led, now) + PP.report_s4(PP.add_s4(PP.STORE, now))
    try:
        text += SE.run_all(SE.STORE, now, fetch=not a.no_fetch)
    except Exception as e:
        text += f"\n## Intraday momentum on the ETFs' own bars (SPY, QQQ, DIA)\n\nTHE RUN FAILED: {type(e).__name__}: {e}\n"
    try:
        text += FC.run_all(FC.STORE, now, fetch=not a.no_fetch)
    except Exception as e:
        text += f"\n## TQQQ For The Long Term (forum rule FM-C)\n\nTHE RUN FAILED: {type(e).__name__}: {e}\n"
    try:
        text += TP.run_all(TP.STORE, now, fetch=not a.no_fetch)
    except Exception as e:
        text += f"\n## Tax-loss rebound in municipal closed-end funds (TL1)\n\nTHE RUN FAILED: {type(e).__name__}: {e}\n"
    try:
        text += MF.run_all(MF.STORE, now, fetch=not a.no_fetch)
    except Exception as e:                                           # one sleeve failing must not hide the others
        text += f"\n## Bond-fund trend\n\nTHE RUN FAILED: {type(e).__name__}: {e}\n"
    (PP.STORE / "report.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
