"""Unit tests of the KM1 scorer's mechanics on hand-made trades (no Kalshi data)."""
import numpy as np
import pandas as pd

from runs.profit.kalshi_model import score_km1 as S


def _t(rows):
    d = pd.DataFrame(rows, columns=["ticker", "ts", "yes_price", "count", "taker_yes", "q_yes"])
    d["ts"] = pd.to_datetime(d["ts"], utc=True)
    d["city"], d["day"], d["key"] = "NY", pd.Timestamp("2025-07-15"), 13
    return d.sort_values(["ticker", "ts"]).reset_index(drop=True)


def test_ranges():
    assert S.range_from_subtitle("84° to 85°") == (84.0, 85.0)
    assert S.range_from_subtitle("86° or above") == (86.0, np.inf)
    assert S.range_from_subtitle("77° or below") == (-np.inf, 77.0)
    assert S.range_from_subtitle("who knows") is None
    assert S.range_from_strikes("between", 84, 85) == (84.0, 85.0)
    assert S.range_from_strikes("greater", 85, None) == (86.0, np.inf)
    assert S.range_from_strikes("less", None, 78) == (-np.inf, 77.0)
    assert S._day_of("KXHIGHNY-25JUL15") == pd.Timestamp("2025-07-15")
    assert S._day_of("HIGHNY-23JAN02") == pd.Timestamp("2023-01-02")


def test_taker_first_qualifying():
    # model says YES 0.60. Taker buys YES at 0.58 (edge too small), then at 0.50 (edge 0.60-0.50-0.0175 = 0.0825), then 0.40
    t = _t([("M", "2025-07-14T15:00Z", 0.58, 10, True, 0.60), ("M", "2025-07-14T16:00Z", 0.50, 10, True, 0.60),
            ("M", "2025-07-14T17:00Z", 0.40, 10, True, 0.60)])
    p = S.positions_of(t)
    a = p[p["rule"] == "A_m05"]
    assert len(a) == 1 and a["price"].iloc[0] == 0.50 and bool(a["side_yes"].iloc[0])
    assert len(p[p["rule"] == "A_m12"]) == 1 and p[p["rule"] == "A_m12"]["price"].iloc[0] == 0.40
    # NO side: taker buys NO when YES trades at 0.75 (NO costs 0.25, model NO 0.40): edge 0.40-0.25-0.013 = 0.137
    t = _t([("M", "2025-07-14T15:00Z", 0.75, 10, False, 0.60)])
    a = S.positions_of(t)
    a = a[a["rule"] == "A_m05"]
    assert len(a) == 1 and not bool(a["side_yes"].iloc[0]) and abs(a["price"].iloc[0] - 0.25) < 1e-9


def test_resting_through_and_touch():
    # model YES 0.60, margin 0.03: YES bid 0.57, NO bid 0.37.
    # a taker sells YES (buys NO) at 0.57: touch only. Then at 0.55: traded through.
    t = _t([("M", "2025-07-14T15:00Z", 0.57, 10, False, 0.60), ("M", "2025-07-14T16:00Z", 0.55, 10, False, 0.60)])
    p = S.positions_of(t)
    x, tt = p[p["rule"] == "BX_m03"], p[p["rule"] == "BT_m03"]
    assert len(x) == 1 and str(x["ts"].iloc[0])[11:13] == "16" and abs(x["price"].iloc[0] - 0.57) < 1e-9
    assert len(tt) == 1 and str(tt["ts"].iloc[0])[11:13] == "15"
    # a taker BUYING YES never fills our YES bid; it fills our NO bid only if NO sold under 0.37 (YES above 0.63)
    t = _t([("M", "2025-07-14T15:00Z", 0.50, 10, True, 0.60), ("M", "2025-07-14T16:00Z", 0.70, 10, True, 0.60)])
    x = S.positions_of(t)
    x = x[x["rule"] == "BX_m03"]
    assert len(x) == 1 and not bool(x["side_yes"].iloc[0]) and abs(x["price"].iloc[0] - 0.37) < 1e-9


def test_returns_and_fee():
    pos = pd.DataFrame({"rule": ["A_m05", "A_m05"], "ticker": ["W", "L"], "city": "NY",
                        "day": pd.Timestamp("2025-07-15"), "ts": pd.Timestamp("2025-07-14T15:00Z"), "key": 13,
                        "side_yes": [True, False], "price": [0.50, 0.25], "q": [0.6, 0.4], "yes_price": [0.5, 0.75],
                        "count": [10.0, 10.0]})
    y = pd.Series({"W": 1.0, "L": 1.0})           # YES wins both: the YES buyer wins, the NO buyer loses
    p = S.add_returns(pos, y)
    w, l = p[p["ticker"] == "W"].iloc[0], p[p["ticker"] == "L"].iloc[0]
    assert w["contracts"] == 1000 and abs(w["fee"] - 17.5) < 1e-9           # $500 at 50c; 0.07 x 1000 x 0.25
    assert abs(w["r"] - (1000 - 500 - 17.5) / 500) < 1e-9
    assert l["contracts"] == 2000 and abs(l["r"] - (0 - 500 - np.ceil(0.07 * 2000 * 0.1875 * 100) / 100) / 500) < 1e-9
    m, se, t = S.cluster_t(np.array([1.0, -1.0, 1.0, 1.0]), np.array([1, 1, 2, 3]))
    assert abs(m - 0.5) < 1e-12 and se > 0
