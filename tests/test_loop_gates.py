"""Improvement loop gates and ledger (runs/loop/gates.py): the bar, the discovery gate, the count, the controls."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import gates as G  # noqa: E402


def _events(n_days=900, per_day=6, edge=0.0, seed=1):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2019-01-02", periods=n_days)
    n = n_days * per_day * 2
    ev = pd.DataFrame({"date": np.repeat(days, per_day * 2), "sym": rng.choice(["ES", "NQ", "YM"], n), "ctrl": np.tile([0, 1], n // 2),
                       "pre": False, "cost_b": 0.02, "cost_a": 0.05, "layer": rng.random(n) < 0.5})
    win = rng.random(n) < (1 / 3 + np.where((ev["ctrl"] == 0) & ev["layer"], edge, 0.0))
    ev["r_b"] = np.where(win, 2.0, -1.0)
    ev["r_a"] = ev["r_b"]
    return ev


def test_bar_rises_with_the_count():
    assert G.bar(1) == pytest.approx(1.96, abs=0.01)
    assert G.bar(100) == pytest.approx(3.48, abs=0.01)
    assert G.bar(1000) == pytest.approx(4.06, abs=0.01)
    assert G.bar(20) < G.bar(100) < G.bar(500)


def test_noise_fails_and_a_real_edge_passes():
    noise = G.evaluate(_events(), "layer")
    assert not G.gate1(noise, 101)[0]
    good = G.evaluate(_events(edge=0.08), "layer")
    ok, why = G.gate1(good, 101)
    assert ok, why
    assert good["r_net"] > 0 and good["r_2x"] > 0 and good["t_vs_ctrl"] >= 2 and good["dd_1k"] <= 0


def test_gate_needs_enough_days():
    res = G.evaluate(_events(n_days=200, edge=0.3), "layer")
    ok, why = G.gate1(res, 101)
    assert not ok and "days" in why


def test_ledger_counts_every_try_and_blocks_copies(tmp_path):
    ev = _events(edge=0.08)
    led = G.Ledger(tmp_path / "ledger.csv")
    assert led.n == 100
    row = led.test(ev, dict(name="layer", query="layer"), cycle=1, stage=1)
    assert row["verdict"] == "pass" and row["n_at_test"] == 101 and led.n == 101
    with pytest.raises(ValueError):
        led.test(ev, dict(name="copy", query="layer == True"), cycle=1, stage=1)
    led.test(ev, dict(name="other", query="not layer"), cycle=1, stage=1)
    assert G.Ledger(tmp_path / "ledger.csv").n == 102          # the count survives a reload


def test_holdout_budget(tmp_path):
    ev = _events()
    ev["date"] = ev["date"] + pd.Timedelta(days=365 * 4 + 1)
    led = G.Ledger(tmp_path / "ledger.csv")
    for _ in range(G.HOLDOUT_LOOKS):
        led.test(ev, dict(name="x", query="layer"), cycle=1, stage=4, period="holdout")
    assert led.n == 100                                           # looks are not new tries
    with pytest.raises(RuntimeError):
        led.test(ev, dict(name="x", query="layer"), cycle=1, stage=4, period="holdout")


def test_planted_signal_is_found():
    ev = _events()
    real = ev[ev["ctrl"] == 0].copy()
    real["planted"] = G.plant(real, edge=0.05, share=0.5)
    assert G.evaluate(real, "planted")["t"] > G.evaluate(real, "not planted")["t"] + 2


def test_matched_control_removes_a_time_of_day_effect():
    """Real arrays that only look good because they are touched early (when everything wins more) must not beat the
    control matched on time of day and age, even though they beat the plain control."""
    rng = np.random.default_rng(5)
    n = 40000
    days = pd.bdate_range("2019-01-02", periods=800)
    ctrl = np.tile([0, 1], n // 2)
    early = np.where(ctrl == 0, rng.random(n) < 0.8, rng.random(n) < 0.2)       # real events are mostly early
    win = rng.random(n) < np.where(early, 0.45, 1 / 3)                          # early touches win more, real or not
    ev = pd.DataFrame({"date": rng.choice(days, n), "sym": rng.choice(["ES", "NQ", "YM"], n), "ctrl": ctrl, "pre": False,
                       "cost_b": 0.02, "cost_a": 0.05, "mod": np.where(early, 600, 800), "age_min": np.where(early, 1, 100),
                       "r_b": np.where(win, 2.0, -1.0)})
    ev["r_a"] = ev["r_b"]
    res = G.evaluate(ev, "")
    assert res["t_vs_ctrl"] > 5 and abs(res["t_vs_ctrl_m"]) < 3 and res["cover_m"] == 1.0
    assert not G.gate1(res, 101)[0]


def test_keep_track_takes_a_small_consistent_edge_and_not_an_inconsistent_one():
    base = dict(days=1000, r_net=0.04, r_2x=0.02, mkts_pos="3/3", yrs_pos="4/4", t_vs_ctrl=2.7, t_vs_ctrl_m=2.1, t=2.2)
    assert not G.gate1(base, 185)[0] and G.keep_track(base)[0]
    for change in (dict(yrs_pos="3/4"), dict(mkts_pos="2/3"), dict(r_2x=-0.01), dict(t_vs_ctrl_m=1.4), dict(t_vs_ctrl_m=""), dict(t=1.9)):
        assert not G.keep_track({**base, **change})[0], change


def test_added_edge_separates_a_layer_that_adds_from_one_that_rides_its_parent():
    ev = _events(edge=0.06)
    ev["mod"] = 600
    ev["coin"] = np.random.default_rng(5).random(len(ev)) < 0.5
    assert G.added_edge(ev, "layer", "ctrl == 0")["t_vs_rest"] > 3            # the layer is where the edge is
    assert abs(G.added_edge(ev, "coin", "layer")["t_vs_rest"]) < 2.5          # a coin flip on top adds nothing


def test_audit_catches_a_lowered_count_a_missing_row_and_a_changed_query(tmp_path):
    import audit as A
    ev = _events()
    led = G.Ledger(tmp_path / "ledger.csv")
    hyps = [dict(name="a", query="layer"), dict(name="b", query="not layer")]
    for h in hyps:
        led.test(ev, h, cycle=2, stage=2, check_copy=False)
    rows = [dict(r) for r in led.rows]
    rows = [{k: str(v) for k, v in r.items()} for r in rows]
    batches = {2: dict(cycle=2, stage=2, hypotheses=hyps)}
    assert A.check_ledger(rows, batches, use_git=False) == []
    low = [dict(r) for r in rows]
    low[1]["n_at_test"] = "101"
    assert any("count" in b for b in A.check_ledger(low, batches, use_git=False))
    assert any("not in the ledger" in b for b in A.check_ledger(rows[:1], batches, use_git=False))
    other = {2: dict(cycle=2, stage=2, hypotheses=[dict(name="a", query="layer"), dict(name="b", query="layer and sym == 'ES'")])}
    assert any("different query" in b for b in A.check_ledger(rows, other, use_git=False))


def test_near_copies_are_only_looked_for_on_the_same_table(tmp_path):
    ev = _events()
    led = G.Ledger(tmp_path / "ledger.csv")
    led.test(ev, dict(name="a", query="layer"), cycle=2, stage=2)
    with pytest.raises(ValueError):
        led.test(ev, dict(name="b", query="layer"), cycle=2, stage=2)
    row = led.test(ev, dict(name="c", query="layer"), cycle=2, stage=2, table="sweeps")
    assert row["table"] == "sweeps" and led.n == G.N_START + 2


def test_a_look_must_keep_half_the_discovery_edge():
    assert G.gate4(dict(r_net=0.09, mkts_pos="2/3"), 0.157)[0]
    assert not G.gate4(dict(r_net=0.027, mkts_pos="2/3"), 0.157)[0]          # positive but under half
    assert not G.gate4(dict(r_net=0.09, mkts_pos="1/3"), 0.157)[0]
    assert not G.gate4(dict(r_net=0.09, mkts_pos="3/3"), None)[0]            # never tested on 2019-22


def test_low_power_row_is_counted_but_never_passes(tmp_path):
    ev = _events(edge=0.08)
    led = G.Ledger(tmp_path / "ledger.csv")
    row = led.test(ev, dict(name="layer", query="layer"), cycle=1, stage=1, low_power=True)
    assert row["verdict"] == "fail" and row["note"].startswith("low power") and "would be pass" in row["note"]
    assert led.n == 101


def test_batch_must_be_pushed_before_scoring(tmp_path):
    import subprocess
    import cycle as C
    run = lambda *a, cwd: subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *a], cwd=cwd, check=True, capture_output=True)  # noqa: E731
    remote, work = tmp_path / "remote.git", tmp_path / "work"
    run("init", "--bare", str(remote), cwd=tmp_path)
    run("clone", str(remote), str(work), cwd=tmp_path)
    f = work / "batch.json"
    f.write_text("{}")
    run("add", "batch.json", cwd=work)
    run("commit", "-m", "batch", cwd=work)
    assert not C.committed(str(f))                              # committed but not pushed
    run("push", "origin", "HEAD", cwd=work)
    assert C.committed(str(f))
    f.write_text("{ }")
    assert not C.committed(str(f))                              # changed after the push
