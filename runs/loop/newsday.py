"""Improvement loop: ICT's calendar rules as context columns on the stack table (cycle 29, D52).

Definitions are those pre-registered in batches/c29_ict_news_days.json ("new_columns"; rules and sources in
docs/ict_news_calendar_rules_2026-12-03.md). Calendar only: every column is known before the day starts, except
`since_rel`, which uses the entry minute and the day's scheduled release times.
Adds the columns to .../loop/stack/ctx_{SYM}.parquet in place (run again after enrich.py --folder .../loop/stack).

    python3 runs/loop/newsday.py            # a few seconds a market
    python3 runs/loop/newsday.py --power runs/loop/batches/c29_ict_news_days.json   # counts only, no outcomes

Where the pre-registration leaves a case open (logged in design_log.md D52, before any score):
- the day of a row is the calendar date of its entry bar.
- nfp_ok when NFP is on Friday: Monday and Tuesday all day, Wednesday before 11:00. NFP on Thursday: Monday all day,
  Tuesday before 11:00 (each moved one day earlier; the Friday before is outside the NFP week). NFP on another day: 0.
- "the row is before 12:00 on the trading day after an FOMC decision" uses calendar.fomc_info(d)["after"].
- "tag holiday_eve" = calendar.holiday_eve(d) (the trading day before a market holiday).
"""
from __future__ import annotations

import json
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
from mentorship import calendar as C  # noqa: E402

FOLDER = E.OUT.parent / "stack"
COLS = ["rel_am", "rel_n_am", "since_rel", "nfp_wk", "nfp_ok", "wk_pos", "ict_off"]
DESTROYERS = {"cpi", "ppi", "jobs", "fomc"}
AM = (510, 585, 600)


def day_facts(d) -> dict:
    """Everything about calendar day d that does not depend on the entry minute."""
    rel = C.release_times(d, claims=True, minutes=False, pmi=True, conf=False)
    wd = d.weekday()
    mon = d - timedelta(days=wd)
    dest = [k for k in range(5) if C.events(mon + timedelta(days=k)) & DESTROYERS]
    pos = "none"
    if dest:
        if wd in (0, 1) and dest[0] in (3, 4):
            pos = "pre_late"
        elif max(dest) <= 1 and wd > max(dest):
            pos = "post_early"
        elif wd in (0, 1) and dest[0] == 2:
            pos = "pre_mid"
    shift = C.nfp_shift(d)
    full = {0: (0, 1), 1: (0,)}.get(shift, ())            # days allowed all day
    half = {0: 2, 1: 1}.get(shift, -1)                    # the day allowed before 11:00
    return dict(times=[t for t in rel if t in AM or t == 840], rel_am=int(any(t in AM for t in rel)),
                rel_n_am=int(510 in rel) + int(585 in rel or 600 in rel), nfp_wk=int(C.nfp_date(d) is not None),
                nfp_full=int(wd in full), nfp_half=int(wd == half), wk_pos=pos,
                eve=int(C.eve_of(d, "cpi") or C.eve_of(d, "fomc")), after_fomc=int(C.fomc_info(d)["after"]),
                hol_eve=int(C.holiday_eve(d)))


def columns(ts: pd.Series, mod: np.ndarray) -> pd.DataFrame:
    """The seven columns for rows entered at `ts` (New York time) with minute of day `mod`."""
    assert C.use("csv") == "csv", "macro_risk_dates.csv is missing"
    days = pd.DatetimeIndex(ts).tz_localize(None).normalize()
    facts = {d: day_facts(d.date()) for d in days.unique()}
    f = pd.DataFrame([facts[d] for d in days])
    since = np.full(len(f), -1, dtype=np.int32)
    for t in (510, 585, 600, 840):                         # ascending, so the latest release at or before the entry wins
        has = np.array([t in x for x in f["times"]]) & (mod >= t)
        since[has] = mod[has] - t
    nfp_wk = f["nfp_wk"].to_numpy()
    nfp_ok = (nfp_wk == 1) & ((f["nfp_full"].to_numpy() == 1) | ((f["nfp_half"].to_numpy() == 1) & (mod < 660)))
    off = ((nfp_wk == 1) & ~nfp_ok) | (f["eve"].to_numpy() == 1) | ((f["after_fomc"].to_numpy() == 1) & (mod < 720)) | (f["hol_eve"].to_numpy() == 1)
    return pd.DataFrame({"rel_am": f["rel_am"].to_numpy(np.int8), "rel_n_am": f["rel_n_am"].to_numpy(np.int8), "since_rel": since,
                         "nfp_wk": nfp_wk.astype(np.int8), "nfp_ok": nfp_ok.astype(np.int8), "wk_pos": f["wk_pos"].to_numpy(),
                         "ict_off": off.astype(np.int8)})


def power(batch_path: str):
    """Counts and day-clustered standard errors of each row on 2019-22. No mean is printed."""
    import gates as G
    from cycle import load_events
    batch = json.loads(Path(batch_path).read_text())
    ev = load_events(folder=FOLDER)
    ev = ev[(ev["date"] >= "2019-01-01") & (ev["date"] <= "2022-12-31") & (ev["ctrl"] == 0) & ~ev["pre"] & ev["r_a"].notna()]
    need = G.bar(G.Ledger().n + len(batch["hypotheses"]))
    for hyp in batch["hypotheses"]:
        s = ev.query(hyp["query"])
        net = (s["r_a"] - s["cost_a"]).to_numpy()
        infl = pd.Series(net - net.mean()).groupby(s["date"].values).sum() / max(len(net), 1)
        se = float(np.sqrt((infl ** 2).sum()))
        print(f"{hyp['name'][:58]:<58} trades {len(s):>6} days {len(infl):>4} se {se:.3f}  R for t=2: {2 * se:.3f}  R for the bar ({need:.2f}): {need * se:.3f}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--power":
        power(sys.argv[2])
    else:
        for sym in ("ES", "NQ", "YM"):
            ev = pd.read_parquet(FOLDER / f"events_{sym}.parquet", columns=["ts", "mod"])
            ctx = pd.read_parquet(FOLDER / f"ctx_{sym}.parquet")
            new = columns(ev["ts"], ev["mod"].to_numpy())
            ctx = ctx.drop(columns=[c for c in COLS if c in ctx]).reset_index(drop=True)
            pd.concat([ctx, new], axis=1).to_parquet(FOLDER / f"ctx_{sym}.parquet")
            print(sym, len(ctx), {c: round(float((new[c] != (0 if c != "wk_pos" else "none")).mean()), 3) for c in COLS if c != "since_rel"}, flush=True)
