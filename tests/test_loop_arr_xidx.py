"""The 15m array base on foreign index CFDs (runs/loop/arr_xidx.py, D87)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import arr_xidx as AX  # noqa: E402
import events as E  # noqa: E402
import gates as G  # noqa: E402


def _bars(days=12, seed=3, px=12000.0):
    rng = np.random.default_rng(seed)
    idx = pd.DatetimeIndex([d + pd.Timedelta(minutes=int(m)) for d in pd.bdate_range("2019-03-04", periods=days)
                            for m in range(60, 16 * 60)]).tz_localize("America/New_York")
    c = px + np.cumsum(rng.normal(0, 3.0, len(idx)))
    o = np.r_[px, c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + rng.uniform(0, 2, len(idx)),
                         "low": np.minimum(o, c) - rng.uniform(0, 2, len(idx)), "close": c}, index=idx)


def _rows(sym, n, seed, shift=0.0):
    rng = np.random.default_rng(seed)
    return pd.DataFrame({"sym": sym, "ctrl": np.tile([0, 1], n // 2), "type": "fvg", "tf": "15m", "dir": rng.choice([-1, 1], n),
                         "date": pd.to_datetime("2019-03-04") + pd.to_timedelta(rng.integers(0, 40, n), unit="D"),
                         "mod": rng.integers(120, 930, n), "age_min": rng.integers(0, 400, n), "pre": False,
                         "r_b": rng.normal(shift, 1.0, n), "cost_b": 0.05})


def test_build_is_events_build_with_the_bars_swapped_and_the_cfd_cost():
    df = _bars()
    ev = AX.build_from("GRXEUR", df)
    assert "GRXEUR" not in E.TICK and "GRXEUR" not in E.PT_USD and E.load.__name__ == "load"
    real_load = E.load
    E.load, E.TICK["GRXEUR"], E.PT_USD["GRXEUR"] = (lambda s: df), AX.TICK_PLACEHOLDER, AX.PT_PLACEHOLDER
    try:
        ref = E.build("GRXEUR")
    finally:
        E.load = real_load
        del E.TICK["GRXEUR"], E.PT_USD["GRXEUR"]
    ref = ref[(ref["tf"] == "15m") & ref["type"].isin(AX.PROMOTED)].reset_index(drop=True)
    assert len(ev) == len(ref) > 0 and set(ev["type"]) <= set(AX.PROMOTED)
    for col in ("ctrl", "dir", "ts", "entry", "r_b", "pre", "age_min"):
        pd.testing.assert_series_equal(ev[col], ref[col])
    assert np.allclose(ev["cost_b"], 0.008 / 100 / 0.0020) and ev["r_a"].isna().all() and ev["cost_a"].isna().all()
    assert ev["mod"].between(E.T_OPEN, E.T_LAST).all()


def test_inclusion_needs_90_percent_of_the_840_minutes_on_the_median_day():
    df = _bars(days=5)
    d = AX.window_days(df)
    assert (d == 840).all() and AX.stays(d)
    thin = df[(df.index.hour < 12) | (df.index.minute < 40)]          # 20 of 60 minutes missing from 12:00
    assert AX.window_days(thin).iloc[0] == 840 - 4 * 20 and AX.stays(AX.window_days(thin))
    noon = df[df.index.hour < 12]                                     # stops at 12:00, like the Hang Seng file
    assert AX.window_days(noon).iloc[0] == 600 and not AX.stays(AX.window_days(noon))
    assert not AX.stays(pd.Series([755, 755, 840])) and AX.stays(pd.Series([756, 756, 100]))


def test_market_matched_control_equals_the_stock_one_on_one_market_and_never_borrows_another_markets_rows():
    a = _rows("GRXEUR", 4000, 1)
    real, ctrl = a[a["ctrl"] == 0], a[a["ctrl"] == 1]
    net, netc = real["r_b"] - real["cost_b"], ctrl["r_b"] - ctrl["cost_b"]
    one, stock = AX.matched_mkt(real, ctrl, net, netc), G.matched_control(real, ctrl, net, netc)
    assert one["r_ctrl_mm"] == pytest.approx(stock["r_ctrl_m"]) and one["t_vs_ctrl_mm"] == pytest.approx(stock["t_vs_ctrl_m"])
    assert one["cover_mm"] == pytest.approx(stock["cover_m"])
    # a second market whose CONTROL rows are 5 R better: the stock pooled cells let them stand for GRXEUR's real rows
    b = _rows("JPXJPY", 4000, 2)
    b.loc[b["ctrl"] == 1, "r_b"] += 5.0
    ab = pd.concat([a, b], ignore_index=True)
    real2, ctrl2 = ab[ab["ctrl"] == 0], ab[ab["ctrl"] == 1]
    net2, netc2 = real2["r_b"] - real2["cost_b"], ctrl2["r_b"] - ctrl2["cost_b"]
    both = AX.matched_mkt(real2, ctrl2, net2, netc2)
    gb = AX.matched_mkt(real2[real2["sym"] == "JPXJPY"], ctrl2[ctrl2["sym"] == "JPXJPY"], net2[real2["sym"] == "JPXJPY"], netc2[ctrl2["sym"] == "JPXJPY"])
    n_a, n_b = one["cover_mm"] * len(real), gb["cover_mm"] * (real2["sym"] == "JPXJPY").sum()
    assert both["r_ctrl_mm"] == pytest.approx((n_a * one["r_ctrl_mm"] + n_b * gb["r_ctrl_mm"]) / (n_a + n_b))
    x = AX.evalx(ab)
    assert x["gap_mm"] == pytest.approx(both["gap_mm"]) and x["events"] == len(real2) and "r_ctrl_m" in x


def test_market_only_cells_remove_the_market_mix_of_costs_and_control_ratios():
    """Two markets, different costs and control-to-real ratios, the SAME outcomes for real and control inside each: gap 0."""
    parts = []
    for sym, cost, level, n_real, rep in (("GRXEUR", 0.04, 0.10, 600, 1), ("JPXJPY", 0.125, -0.20, 300, 3)):
        r = np.random.default_rng(len(sym) + n_real).normal(level, 1.0, n_real)
        for ctrl, k in ((0, 1), (1, rep)):
            parts.append(pd.DataFrame({"sym": sym, "ctrl": ctrl, "type": "fvg", "tf": "15m", "dir": 1,
                                       "date": np.tile(pd.to_datetime("2019-03-04") + pd.to_timedelta(np.arange(n_real) % 50, unit="D"), k),
                                       "mod": 300, "age_min": 10, "pre": False, "r_b": np.tile(r, k), "cost_b": cost}))
    x = AX.evalx(pd.concat(parts, ignore_index=True))
    assert abs(x["gap"]) > 0.02                                   # the stock pooled gap is not zero: pure market mix
    assert x["gap_mk"] == pytest.approx(0.0, abs=1e-12) and x["gap_mm"] == pytest.approx(0.0, abs=1e-12)
    assert x["t_vs_ctrl_mk"] == pytest.approx(0.0, abs=1e-9) and x["cover_mk"] == 1.0 and x["se_mk"] >= 0


def _out(gap=0.05, t=3.0, tm=3.0, mk=(1, 1, 1, 1, -1), halves=(1, 1), net=-0.02, tn=-1.0, r2=-0.08):
    sub = {f"M{i}": dict(gap_mm=0.01 * s, r_net=net) for i, s in enumerate(mk)}
    sub.update({h: dict(gap_mm=0.01 * s, r_net=net) for h, s in zip(AX.HALVES, halves)})
    sub.update({k: dict(gap_mm=0.01, r_net=net) for k in AX.SIDES})
    return dict(primary=dict(gap=9.9, t_vs_ctrl=9.9, gap_mk=gap, gap_mm=gap, t_vs_ctrl_mk=t, t_vs_ctrl_mm=tm, r_net=net, t=tn, r_2x=r2), sub=sub)


def test_the_verdict_follows_the_batch_rule():
    rule = dict(t_ctl_min=2.0, gap_min=0.0235, mkts_min=4, t_fail_below=1.0, t_min=2.0)
    v = AX.verdict(_out(), rule)
    assert v["concept"] == "HOLDS" and not v["tradeable"] and v["markets_gap_pos"] == "4/5"
    assert AX.verdict(_out(mk=(1, 1, 1, -1, -1)), rule)["concept"].startswith("INCONCLUSIVE")
    assert AX.verdict(_out(gap=0.02), rule)["concept"].startswith("INCONCLUSIVE")          # t 3 but under half the futures gap
    assert AX.verdict(_out(tm=1.9), rule)["concept"].startswith("INCONCLUSIVE")
    assert AX.verdict(_out(halves=(1, -1)), rule)["concept"].startswith("INCONCLUSIVE")
    assert AX.verdict(_out(t=0.9, tm=0.9), rule)["concept"] == "DOES NOT HOLD"
    assert AX.verdict(_out(gap=-0.01, t=-0.5, tm=-0.5), rule)["concept"] == "DOES NOT HOLD"
    assert AX.verdict(_out(net=0.03, tn=2.5, r2=0.01), rule)["tradeable"]
    assert not AX.verdict(_out(net=0.03, tn=2.5, r2=-0.01), rule)["tradeable"]
