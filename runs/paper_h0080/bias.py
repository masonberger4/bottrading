"""The engine's 09:30 daily bias table for forward dates: the same call as runs/bias_direction_2026-11-16/build_tables.py
(htf.table with every bias_htf column on, default settings), on the last TAIL sessions of fixed-roll Databento 5m bars
joined to the Yahoo 5m bars that follow them."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from mentorship import backtest as B, bias_htf as BH, htf  # noqa: E402
from mentorship.strategy import Params  # noqa: E402

DATA = Path("/mnt/project-files/mentorship/data/fixed_roll_2026-11-10/")
TAIL = "2025-06-01"            # history kept before the forward bars (checked: the draw column matches the full table)


def es_pt(sym: str) -> float:
    if sym == "ES":
        return 1.0
    df, es = (pd.read_parquet(DATA / f"{s}_5min_db.parquet", columns=["close"]) for s in (sym, "ES"))
    return round(float(df.close.median() / es.close.median()), 2)


def joined_5m(sym: str, fwd: pd.DataFrame | None, tail: str = TAIL) -> pd.DataFrame:
    """Databento 5m from `tail`, shifted to the forward series' price scale, then the forward bars after its last bar."""
    cols = ["open", "high", "low", "close", "volume"]
    db = pd.read_parquet(DATA / f"{sym}_5min_db.parquet")[cols]
    db = db[db.index >= pd.Timestamp(tail, tz=db.index.tz)]
    if fwd is None or not len(fwd):
        return db
    new = fwd[fwd.index > db.index[-1]]
    if not len(new):
        return db
    shift = float(new["adj"].iloc[0]) if "adj" in new else 0.0      # rolls after the Databento file ends move its prices too
    db = db.copy()
    db[["open", "high", "low", "close"]] += shift
    return pd.concat([db, new[cols]])


def table(sym: str, df5: pd.DataFrame) -> pd.DataFrame:
    p = Params()
    bx = dict(ord=1, iof=[p.iof_days, p.iof_min],
              pd20=[p.pd_day_range, int(p.pd_body_multiday), p.pd_zone, list(p.ote_band), 0, int(p.pd60_only_consol), float(p.consol_ratio)],
              wk=1, obmt=1, obj=1, mwd=p.mwd_disp_mult, wo=p.weekly_open_early_days, woa=p.weekly_open_array_days,
              nwog=[p.nwog_leave_adr, p.nwog_returns_cons, p.nwog_converge_pts, p.nwog_bias_reclaim or p.nwog_flip_edge, p.nwog_converge_mode, p.nwog_ref, p.nwog_bias_basis],
              bc=1, dpd=1, qs=[p.qs_turn_pct, p.qs_cons_pct, p.qs_due_lo, p.qs_due_hi], wpr=p.wpr_len)
    bx = {**bx, **json.loads(BH.bx_string(p) or "{}")}
    kw = B.table_kw(p)
    kw["bx"] = json.dumps(bx, sort_keys=True, separators=(",", ":"))
    t = htf.table(df5, es_pt(sym), vi=p.vi_arrays, flip_triggers=p.flip_triggers, **kw)
    t.index = pd.to_datetime(t.index)
    return t
