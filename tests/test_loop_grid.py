"""Stack grid (runs/loop/grid.py): the pick, the leave-one-year-out stitch and the mirror-flip luck check, on made-up days."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import gates as G  # noqa: E402
import grid as GR  # noqa: E402


def _world(edge=0.0, n_stacks=40, seed=0):
    """Market-day tables: every stack trades about 3 times a day; stacks 0 to 5 get `edge` R a trade
    (in the real grid a good stack has near-copies: the same trades with one slot loosened)."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2019-01-01", "2022-12-31")
    dates = np.tile(days.to_numpy(), 3)
    n_md = len(dates)
    Cn = rng.integers(1, 6, (n_stacks, n_md)).astype(float)
    S_r = rng.normal(0, 1.2, (n_stacks, n_md)) * np.sqrt(Cn) - 0.03 * Cn
    S_m = rng.normal(0, 1.2, (n_stacks, n_md)) * np.sqrt(Cn) - 0.03 * Cn
    S_r[:6] += edge * Cn[:6]
    return S_r, S_m, 0.03 * Cn, Cn, dates


def test_t_matches_the_gates():
    S_r, _, _, Cn, dates = _world()
    s, u = GR.by_date(S_r, dates)
    k, _ = GR.by_date(Cn, dates)
    t, days = GR.t_stats(s, k)
    m = s[3].sum() / k[3].sum()
    want = G._t(m, G._infl(m, k[3].sum(), pd.Series(s[3]), pd.Series(k[3])))
    assert abs(t[3] - want) < 1e-9 and days[3] == len(u)


def test_noise_does_not_pass_and_a_real_stack_is_found():
    noise = GR.run_grid(*_world(), n_perm=100)
    assert not noise["passed"] and noise["p"] > 0.05
    real = GR.run_grid(*_world(edge=0.25), n_perm=100)
    assert real["passed"] and real["p"] < 0.05 and max(real["look_candidate"]) < 6
    assert all(max(v) < 6 for v in real["picks"].values()) and real["total_r_2x"] < real["total_r"]


def test_a_year_is_scored_only_with_picks_made_without_it():
    S_r, S_m, K, Cn, dates = _world(seed=2)
    s, u = GR.by_date(S_r, dates)
    k, _ = GR.by_date(Cn, dates)
    years = pd.DatetimeIndex(u).year.to_numpy()
    _, picks = GR.stitch(s, k, years)
    s2 = s.copy()
    s2[:, years == 2021] += 100.0 * np.arange(len(s))[:, None]      # change 2021 only: the 2021 picks must not move
    _, picks2 = GR.stitch(s2, k, years)
    assert list(picks[2021]) == list(picks2[2021]) and list(picks[2019]) != list(picks2[2019])


def test_slot_list_is_the_full_product():
    hyps = GR.stacks()
    assert len(hyps) == 8 * 3 * 3 * 3 * 4 == len({h["query"] for h in hyps}) == len({h["name"] for h in hyps})
    assert all(h["query"].startswith("tgt_before == 0") and h["outcome"] == "r_a" for h in hyps)


def test_a_fold_with_no_winner_in_training_stays_flat():
    S_r, S_m, K, Cn, dates = _world(seed=4)
    res = GR.run_grid(S_r - 0.5 * Cn, S_m, K, Cn, dates, n_perm=20)      # every stack loses in every year
    assert res["total_r"] == 0.0 and all(v == [] for v in res["picks"].values()) and not res["passed"]
