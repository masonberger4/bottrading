"""Forward paper test of H0080 (runs/paper_h0080): roll rule, back-adjusted join, and the trade selection."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "paper_h0080"))
sys.path.insert(0, str(ROOT / "runs" / "loop"))
pytest.importorskip("pyarrow")
import feed  # noqa: E402
import run  # noqa: E402

NY = "America/New_York"


def test_roll_time_matches_the_fixed_roll_files():
    # roll rows of ES_1min_dbmeta.parquet (fixed_roll_2026-11-10)
    for y, m, want in ((2025, 12, "2025-12-11 18:00"), (2026, 3, "2026-03-12 18:00"), (2026, 6, "2026-06-11 18:00"),
                       (2026, 9, "2026-09-10 18:00"), (2026, 12, "2026-12-10 18:00")):
        assert feed.roll_time(y, m) == pd.Timestamp(want, tz=NY)


def test_contracts_names_the_front_month():
    cs = feed.contracts(pd.Timestamp("2026-11-01", tz=NY), pd.Timestamp("2026-12-20", tz=NY))
    assert [c[0] for c in cs] == ["Z26", "H27"]
    assert feed.ticker("YM", "Z26") == "YMZ26.CBT" and feed.ticker("ES", "H27") == "ESH27.CME"


def test_front_back_adjusts_the_old_contract(tmp_path):
    (tmp_path / "raw").mkdir()
    idx = pd.date_range("2026-12-10 17:00", "2026-12-10 19:00", freq="1min", tz=NY)
    idx = idx[(idx.hour != 17) | (idx.minute == 0) | (idx.minute > 58)]
    old = pd.DataFrame({k: 100.0 for k in ("open", "high", "low", "close")}, index=idx).assign(volume=1)
    new = old.copy()
    new[["open", "high", "low", "close"]] += 50.0
    old.to_parquet(tmp_path / "raw" / "ESZ26.CME_1m.parquet")
    new.to_parquet(tmp_path / "raw" / "ESH27.CME_1m.parquet")
    f = feed.front("ES", "1m", tmp_path)
    assert f.index.is_monotonic_increasing and not f.index.duplicated().any()
    assert (f["close"] == 150.0).all()                       # the old contract is lifted by the spread: no jump at the roll
    roll = pd.Timestamp("2026-12-10 18:00", tz=NY)
    assert (f.loc[f.index < roll, "adj"] == 50.0).all() and (f.loc[f.index >= roll, "adj"] == 0.0).all()


def _ev(rows):
    cols = ["ctrl", "pre", "type", "tf", "mod", "dir", "ts", "top", "bottom", "entry", "r_b", "cost_b", "exit_b", "bars_b"]
    ev = pd.DataFrame(rows, columns=cols)
    ev.insert(0, "sym", "ES")
    return ev


def test_select_keeps_only_h0080_rows():
    t = pd.Timestamp("2026-11-10 10:00", tz=NY)
    base = [0, False, "fvg", "15m", 600, 1, t, 101.0, 100.0, 101.0, 2.0, 0.02, 1, 30]
    def row(**kw):
        r = dict(zip(["ctrl", "pre", "type", "tf", "mod", "dir", "ts", "top", "bottom", "entry", "r_b", "cost_b", "exit_b", "bars_b"], base))
        r.update(kw)
        return list(r.values())
    ev = _ev([row(), row(ctrl=1), row(pre=True), row(type="ob"), row(tf="5m"), row(mod=500), row(dir=-1),
              row(type="breaker"), row(type="ifvg", ts=t + pd.Timedelta(days=1))])
    draw = pd.Series({pd.Timestamp("2026-11-10"): 1, pd.Timestamp("2026-11-11"): -1})
    x = run.select(ev, draw)
    assert list(x["type"]) == ["fvg", "breaker"]             # the next day's long is against that day's bias
    assert np.allclose(x["r_net"], 1.98) and np.allclose(x["stop"], 101.0 * 0.998) and np.allclose(x["target"], 101.0 * 1.004)
    assert run.select(ev, pd.Series(dtype=float)).empty      # no bias row for the day: no trade
