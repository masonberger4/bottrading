"""The FX lane's re-screen arithmetic (runs/loop/fx_power4.py, cycle F4): one stored row to one power line."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import fx_power4 as P  # noqa: E402


def test_line_costs_weights_and_power():
    # stored: net +0.02, gross +0.05 (cost 0.03), se 0.02 on 1,000 market-days and dates; 3,000 early market-days,
    # ranges the same in both periods: the early cost is 2 x 0.03, so the early net is -0.01
    ln = P.line(0.02, 0.05, 0.02, 1000, 3000, 1000, 1000, 4000, 1.0)
    assert ln["cost_late"] == pytest.approx(0.03) and ln["cost_early"] == pytest.approx(0.06)
    assert ln["net_early_if_gross_holds"] == pytest.approx(-0.01)
    assert ln["pooled"] == pytest.approx(0.75 * -0.01 + 0.25 * 0.02)
    assert ln["se_common"] == pytest.approx(0.01) and ln["se_indep"] == pytest.approx(0.01)
    assert ln["need50"] == pytest.approx(0.02) and ln["need80"] == pytest.approx(0.0284)
    assert ln["power"] == pytest.approx(P.phi(-0.0025 / 0.01 - 2.0))
    # a wider daily range in the early period lowers the early cost in R; the 3x line costs more than the 2x line
    assert P.line(0.02, 0.05, 0.02, 1000, 3000, 1000, 1000, 4000, 0.5)["cost_early"] == pytest.approx(0.03)
    assert P.line(0.02, 0.05, 0.02, 1000, 3000, 1000, 1000, 4000, 1.0, mult=3.0)["net_early_if_gross_holds"] == pytest.approx(-0.04)


def test_power_is_a_half_at_two_standard_errors():
    ln = P.line(0.02, 0.02, 0.02, 1000, 3000, 1000, 1000, 4000, 1.0)     # no costs: pooled +0.02 = 2 x se 0.01
    assert ln["power"] == pytest.approx(0.5) and P.phi(0.84) == pytest.approx(0.80, abs=0.005)
