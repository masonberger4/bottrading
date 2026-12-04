"""Paper record S1E: the registered intraday rule on the ETFs' own bars (runs/paper_p1/PREREG_PAPER_S1E.md)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("pyarrow")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "paper_p1"))
import paper_p1 as PP  # noqa: E402
import paper_s1e as E  # noqa: E402

NY = "America/New_York"
DAYS = pd.bdate_range("2026-10-01", "2026-11-20")
T0 = pd.Timestamp("2026-11-10")                                # the test's START
PX = {"SPY": 700.0, "QQQ": 650.0, "DIA": 500.0}


def _bars(days, t, seed=0, drop=None):
    """Synthetic regular-session 1-minute bars with a few trend days; `drop` = (ex-date, dividend) lowers every bar from it."""
    rng = np.random.default_rng(seed)
    rows, px = [], PX[t]
    for i, d in enumerate(days):
        ts = pd.date_range(d + pd.Timedelta("09:30:00"), periods=390, freq="1min", tz=NY)
        if drop and d == drop[0]:
            px -= drop[1]
        step = rng.normal(0, 0.0003, 390) + (0.02 / 390 * (1 if i % 2 else -1) if i % 3 == 0 else 0.0)
        c = px * np.cumprod(1 + step)
        o = np.r_[px, c[:-1]]
        rows.append(pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c,
                                  "volume": rng.integers(1, 500, 390).astype(float)}, index=ts))
        px = c[-1]
    return pd.concat(rows)


def _store(tmp_path, days=DAYS, drop=None):
    raw = tmp_path / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    for k, t in enumerate(E.ETFS):
        _bars(days, t, seed=k, drop=drop if t == "SPY" else None).to_parquet(raw / f"{t}_1m.parquet")
    return tmp_path


@pytest.fixture
def start(monkeypatch):
    monkeypatch.setattr(E, "START", T0)


def test_costs_cap_and_the_decision_log():
    df = _bars(DAYS, "DIA", seed=5)
    df["adj"] = 0.0
    sim, log = E.market(df, "DIA")
    m = PP.S1.day_matrix(df)
    raw = PP.S1.simulate(m, np.zeros(len(m["days"])))                         # the registered rule with no cost
    raw = raw.reindex(sim.index)
    assert (sim["fills"] == raw["fills"]).all() and len(sim) == len(raw.dropna())
    lev = np.minimum(raw["lev"], PP.ETF_MAX_LEV)
    assert np.allclose(sim["lev"], lev) and sim["lev"].max() <= PP.ETF_MAX_LEV + 1e-12 and np.allclose(sim["lev_rule"], raw["lev"])
    bp = 0.02 / sim["open"] * 1e4 + 0.22                                      # DIA: two cents wide + the sale fees, a round trip
    assert np.allclose(sim["net"], lev * (raw["gross"] / raw["lev"] - sim["fills"] * 0.5 * bp / 1e4))
    assert set(log["etf"]) == {"DIA"} and set(sim["last_pos"]) <= {-1, 0, 1}
    held = log[log["time"] == "16:00"].set_index("date")["pos_before"]
    assert (sim["last_pos"].reindex(held.index) == held).all()


def test_a_dividend_is_not_a_move(tmp_path):
    ex, div = pd.Timestamp("2026-11-13"), 2.0
    store = _store(tmp_path, drop=(ex, div))
    none = pd.DataFrame(columns=E.DIV_COLS)
    known = pd.DataFrame([dict(etf="SPY", ex_date=ex, amount=div, read_at="x", late=0)])
    a, b = E.bars_adj(store, "SPY", none), E.bars_adj(store, "SPY", known)
    day = b.index.tz_localize(None).normalize()
    assert np.allclose(b.loc[day < ex, "close"], a.loc[day < ex, "close"] - div) and np.allclose(b.loc[day >= ex, "close"], a.loc[day >= ex, "close"])
    ma, mb = PP.S1.day_matrix(a), PP.S1.day_matrix(b)
    i = int(np.flatnonzero(pd.DatetimeIndex(mb["days"]) == ex)[0])
    assert mb["prev"][i] == pytest.approx(ma["prev"][i] - div)                # the previous close, less the dividend
    assert np.allclose(np.delete(mb["prev"], i)[1:], np.delete(ma["prev"], i)[1:])   # every other day is untouched
    assert np.allclose(mb["open"], ma["open"])                                # traded prices are what was traded
    sa, sb = E.market(a, "SPY")[0], E.market(b, "SPY")[0]
    before = sa.index < ex
    assert np.allclose(sa.loc[before, "net"], sb.loc[before, "net"])          # a later dividend changes no earlier day


def test_ledger_only_grows_and_starts_at_start(tmp_path, start):
    store = _store(tmp_path, DAYS[:-1])
    now = pd.Timestamp("2026-11-19 17:30", tz=NY)
    a = E.add_days(store, now, fetch=False)
    assert a["date"].min() == T0 and a["date"].max() == pd.Timestamp("2026-11-19") and (a["etfs"] == 3).all()
    assert np.allclose(a["usd"], a["s1e"] * E.ACCOUNT_USD)
    again = E.add_days(store, now, fetch=False)
    pd.testing.assert_frame_equal(again, a)
    days = pd.read_csv(store / "s1e_days.csv", parse_dates=["date"])
    assert len(days) == 3 * len(a) and days["date"].min() == T0
    assert np.allclose(days.groupby("date")["net"].mean().to_numpy(), a["s1e"].to_numpy())
    assert pd.read_csv(store / "s1e_decisions.csv", parse_dates=["date"])["date"].min() == T0
    b = E.add_days(_store(tmp_path, DAYS), pd.Timestamp("2026-11-20 17:30", tz=NY), fetch=False)
    assert len(b) == len(a) + 1
    pd.testing.assert_frame_equal(b.iloc[:-1], a)


def test_a_day_waits_for_the_close_and_for_every_etf(tmp_path, start):
    store = _store(tmp_path, DAYS)
    early = E.add_days(store, pd.Timestamp("2026-11-20 16:10", tz=NY), fetch=False)       # before 16:30
    assert early["date"].max() == pd.Timestamp("2026-11-19")
    short = pd.read_parquet(store / "raw" / "QQQ_1m.parquet")
    short[short.index < pd.Timestamp("2026-11-20 15:00", tz=NY)].to_parquet(store / "raw" / "QQQ_1m.parquet")
    still = E.add_days(store, pd.Timestamp("2026-11-20 17:30", tz=NY), fetch=False)       # QQQ's bars stop at 15:00
    assert still["date"].max() == pd.Timestamp("2026-11-19")


def test_stored_bars_keep_their_first_reading_and_a_split_stops(tmp_path, start, monkeypatch):
    store = _store(tmp_path, DAYS[:-1])
    first = {t: pd.read_parquet(store / "raw" / f"{t}_1m.parquet") for t in E.ETFS}

    def bars(t, p1, p2):
        df = _bars(DAYS, t, seed=E.ETFS.index(t)) * 1.01                      # Yahoo restates every bar by 1%
        pre = df.iloc[[0]].copy()
        pre.index = pre.index - pd.Timedelta(hours=2)                         # a pre-market bar: never stored
        df = pd.concat([pre, df])
        return df[(df.index >= pd.Timestamp(p1, unit="s", tz=NY)) & (df.index < pd.Timestamp(p2, unit="s", tz=NY))]

    monkeypatch.setattr(E, "fetch_bars", bars)
    now = pd.Timestamp("2026-11-20 17:30", tz=NY)
    E.update_bars(store, now)
    for t in E.ETFS:
        new = pd.read_parquet(store / "raw" / f"{t}_1m.parquet")
        pd.testing.assert_frame_equal(new.loc[first[t].index], first[t])     # the old bars are untouched
        assert len(new) == len(first[t]) + 390 and new.index[-1] == pd.Timestamp("2026-11-20 15:59", tz=NY)
    ex = pd.Timestamp("2026-11-13")
    monkeypatch.setattr(E, "fetch_events", lambda t: ([(ex, 1.5)] if t == "DIA" else [], []))
    d = E.update_divs(store, now, done={ex})
    assert len(d) == 1 and d["etf"].iloc[0] == "DIA" and d["late"].iloc[0] == 1 and d["ex_date"].iloc[0] == ex
    assert len(E.update_divs(store, now, done=set())) == 1                    # logged once
    monkeypatch.setattr(E, "fetch_events", lambda t: ([], [pd.Timestamp("2026-11-12")]))
    with pytest.raises(RuntimeError, match="split"):
        E.update_divs(store, now, done=set())


def test_report_and_the_comparison_with_the_futures_book(tmp_path, start):
    store = _store(tmp_path / "etf", DAYS)
    now = pd.Timestamp("2026-11-20 17:30", tz=NY)
    assert "No counted day yet" in E.report(store, pd.DataFrame(columns=["date"]), now, tmp_path)
    led = E.add_days(store, now, fetch=False)
    e = pd.read_csv(store / "s1e_days.csv", parse_dates=["date"])
    fut = e.assign(sym=e["etf"].map(E.SYM_OF))[["date", "sym", "fills"]].copy()
    fut.loc[fut.index[0], "fills"] += 1                                       # one market-day trades differently
    fut.to_csv(tmp_path / "s1_days.csv", index=False)
    pd.DataFrame(columns=["date", "sym", "time", "pos_before"]).to_csv(tmp_path / "s1_decisions.csv", index=False)
    led.rename(columns={"s1e": "s1_schwab_etf"})[["date", "s1_schwab_etf"]].to_csv(tmp_path / "daily.csv", index=False)
    c = E.compare(store, led, tmp_path)
    held = int((e["last_pos"] != 0).sum())
    assert c["days"] == len(led) and c["own"] == pytest.approx(c["fut"]) and c["market_days"] == len(e)
    assert c["differ"] == len(e[(e["last_pos"] != 0) | (e.index == 0)]) and held < len(e)
    text = E.report(store, led, now, tmp_path)
    assert "a separate record, not part of P" in text and "Different trades" in text and "not a counted try" in text


def test_no_broker_code():
    src = (ROOT / "runs" / "paper_p1" / "paper_s1e.py").read_text()
    for word in ("schwab_broker", "import schwab", "schwabdev", "place_order", "submit("):
        assert word not in src
