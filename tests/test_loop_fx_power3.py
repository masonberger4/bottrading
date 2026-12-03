"""FX lane F3 power screen: the arithmetic only (no market data needed)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import fx_power3 as P  # noqa: E402


def test_power_is_half_at_two_standard_errors():
    assert abs(P.power(2.0, 1.0) - 0.5) < 1e-9
    assert abs(P.power(2.84, 1.0) - 0.80) < 0.005
    assert P.power(-1.0, 1.0) < 0.01


def test_clustered_se_matches_iid_and_grows_when_markets_move_together():
    rng = np.random.default_rng(1)
    days = pd.date_range("2019-01-01", periods=1000, freq="B")
    common = rng.normal(0, 10, len(days))
    rets = {s: pd.Series(-P.usd(s) * common, index=days) for s in ("EURUSD", "USDJPY", "XAUUSD", "GBPUSD")}
    n, rms, se_i, se_c = P.clustered(rets)
    assert n == 4000
    assert abs(se_i - rms / np.sqrt(n)) / se_i < 0.15          # independent flips: the plain standard error
    assert abs(se_c - rms / np.sqrt(len(days))) / se_c < 1e-6  # one flip a date on one common move: only 1,000 bets
