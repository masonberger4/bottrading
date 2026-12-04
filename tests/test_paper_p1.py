"""Paper test of P1: the decision log equals the registered rule, the ledger only grows, nothing before START is logged."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("pyarrow")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runs" / "paper_p1"))
import paper_p1 as R  # noqa: E402

NY = "America/New_York"
DAYS = pd.bdate_range("2026-09-21", "2026-11-20")              # inside the December contract's front window
T0 = pd.Timestamp("2026-11-10")                                # the test's START


def _minute_bars(days, seed=0):
    """Synthetic 1-minute bars 09:30..16:29 (so every day has bars past 16:00), with a few trend days."""
    rng = np.random.default_rng(seed)
    rows, px = [], 6000.0
    for i, d in enumerate(days):
        t = pd.date_range(d + pd.Timedelta("09:30:00"), periods=420, freq="1min", tz=NY)
        step = rng.normal(0, 0.0003, 420) + (0.02 / 420 * (1 if i % 2 else -1) if i % 3 == 0 else 0.0)
        c = px * np.cumprod(1 + step)
        o = np.r_[px, c[:-1]]
        rows.append(pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c,
                                  "volume": rng.integers(1, 500, 420).astype(float)}, index=t))
        px = c[-1]
    return pd.concat(rows)


def _store(tmp_path, days=DAYS, etf_days=None):
    raw = tmp_path / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    for k, sym in enumerate(R.SYMS):
        _minute_bars(days, seed=k).to_parquet(raw / f"{sym}Z26{R.feed.SUFFIX[sym]}_1m.parquet")
    daily = tmp_path / "daily"
    daily.mkdir(exist_ok=True)
    idx = pd.bdate_range("2025-01-02", (etf_days if etf_days is not None else days)[-1])
    for k, t in enumerate(R.DD.UNIVERSE):                       # one seed per ETF: a longer file keeps its old days
        c = 100 * np.cumprod(1 + np.random.default_rng(100 + k).normal(0.0003, 0.01, len(idx)))
        pd.DataFrame({"close": c, "adjclose": c, "volume": 1.0}, index=idx.rename("date")).to_csv(daily / f"{t}.csv")
    pd.DataFrame({"close": 4.0, "adjclose": 4.0, "volume": 0.0}, index=idx.rename("date")).to_csv(daily / "_IRX.csv")
    return tmp_path


@pytest.fixture
def start(monkeypatch):
    monkeypatch.setattr(R, "START", T0)
    monkeypatch.setattr(R, "SEED_RAW", Path("/nonexistent"))
    raw = R.DD.RAW
    yield
    R.DD.RAW = raw


def test_decision_log_equals_the_registered_rule():
    df = _minute_bars(DAYS, seed=3)
    df["adj"] = 0.0
    sim, log, _ = R.s1_market(df, "ES")                         # raises if a day's log and `simulate` differ
    assert len(sim) > 20 and sim["fills"].sum() > 0
    fills = log.dropna(subset=["fill"])
    f = fills[fills["time"] != "16:00"].iloc[0]                 # a fill is the OPEN of the minute after the decision
    ts = pd.Timestamp(f"{f['date'].date()} {f['time']}", tz=NY)
    assert f["fill"] == df.at[ts, "open"] and f["price"] == df.at[ts - pd.Timedelta(minutes=1), "close"]
    d0 = log[(log["date"] == sim.index[0])]
    assert list(d0["time"].iloc[:12]) == [f"{h:02d}:{m:02d}" for h in range(10, 16) for m in (0, 30)]
    assert int((log["pos_before"] != log["pos_after"]).sum()) <= int(sim["fills"].sum())


def test_divisor_uses_the_seed_then_yesterday_and_earlier():
    hist = pd.Series(np.random.default_rng(0).normal(0, 0.01, 126))
    fwd = pd.Series([0.5, -0.5, 0.01], index=pd.bdate_range("2026-12-04", periods=3))
    sd = R.divisor(hist, fwd)
    assert sd.iloc[0] == pytest.approx(hist.std(ddof=1))        # day 1: the seed only, not day 1's own return
    fwd2 = fwd.copy()
    fwd2.iloc[-1] = 99.0
    assert R.divisor(hist, fwd2).equals(sd)                     # a day's own return never changes its divisor
    assert sd.iloc[1] > sd.iloc[0]                              # yesterday's big day is in today's divisor


def test_ledger_only_grows_and_starts_at_start(tmp_path, start):
    store = _store(tmp_path, DAYS[:-1])
    now = pd.Timestamp("2026-11-19 17:30", tz=NY)
    led = R.add_days(store, now, refresh=False)
    assert led["date"].min() == T0 and led["date"].max() == pd.Timestamp("2026-11-19")
    assert led["usd"].notna().all() and (led["s1_markets"] == 3).all()
    for f in ("s1_days.csv", "s1_decisions.csv", "s2_book.csv"):
        assert pd.to_datetime(pd.read_csv(store / f).iloc[:, 0 if f != "s2_book.csv" else 1]).min() >= T0
    again = R.add_days(store, now + pd.Timedelta(hours=1), refresh=False)
    pd.testing.assert_frame_equal(led, again)
    n_dec = len(pd.read_csv(store / "s1_decisions.csv"))
    store = _store(tmp_path, DAYS)                              # one more day of bars and closes
    more = R.add_days(store, pd.Timestamp("2026-11-20 17:30", tz=NY), refresh=False)
    assert len(more) == len(led) + 1
    pd.testing.assert_frame_equal(more.iloc[:-1].drop(columns="added"), led.drop(columns="added"), check_exact=False)
    assert len(pd.read_csv(store / "s1_decisions.csv")) > n_dec
    assert "counted day(s)" in R.report(more, now)


def test_a_day_waits_for_its_closes_and_its_bars(tmp_path, start):
    store = _store(tmp_path, DAYS[:-1], etf_days=DAYS)          # ETF closes for the 20th, futures bars only to the 19th
    led = R.add_days(store, pd.Timestamp("2026-11-20 17:30", tz=NY), refresh=False)
    assert led["date"].max() == pd.Timestamp("2026-11-19")
    store = _store(tmp_path, DAYS)
    early = R.add_days(store, pd.Timestamp("2026-11-20 16:10", tz=NY), refresh=False)   # too soon after the close
    assert early["date"].max() == pd.Timestamp("2026-11-19")
    p = store / "daily" / "SPY.csv"
    d = pd.read_csv(p)
    d.iloc[-1, d.columns.get_loc("adjclose")] = np.nan          # one ETF's close is missing
    d.to_csv(p, index=False)
    late = R.add_days(store, pd.Timestamp("2026-11-20 17:30", tz=NY), refresh=False)
    assert late["date"].max() == pd.Timestamp("2026-11-19")


def test_no_broker_code():
    text = (ROOT / "runs" / "paper_p1" / "paper_p1.py").read_text().lower()
    for word in ("schwab_broker", "import schwab", "schwabdev", "place_order", "submit("):   # Schwab's COSTS are booked; nothing talks to it
        assert word not in text.replace("no broker code", "")


def test_a_halt_day_is_traded_and_micro_costs_are_higher():
    df = _minute_bars(DAYS, seed=3)
    df["adj"] = 0.0
    halt = DAYS[30]
    cut = (df.index.normalize().tz_localize(None) == halt) & (df.index.hour == 13) & (df.index.minute < 15)
    df = df[~cut]                                               # a 15-minute halt: 375 regular bars
    reg, _, _ = R.s1_market(df, "ES", min_bars=380)
    pap, log, _ = R.s1_market(df, "ES")
    assert halt not in reg.index and halt in pap.index and pap.at[halt, "bars"] == 375
    assert (pap["bars"].drop(halt) == 390).all()
    before = pap.index < halt                                   # days before the halt are the registered rule exactly
    pd.testing.assert_series_equal(pap.loc[before, "net"], reg.loc[reg.index < halt, "net"])
    traded = pap["fills"] > 0
    assert (pap.loc[traded, "net_micro"] < pap.loc[traded, "net"]).all()
    assert np.allclose(pap["gross"] - pap["net_micro"], (pap["gross"] - pap["net"]) * R.MICRO_SIDE_USD / 5.0)


def test_nyse_days_and_the_running_month():
    d = R.nyse_days(pd.Timestamp("2026-12-21"), pd.Timestamp("2027-01-05"))
    assert pd.Timestamp("2026-12-25") not in d and pd.Timestamp("2027-01-01") not in d and pd.Timestamp("2026-12-24") in d
    assert pd.Timestamp("2027-06-18") not in R.nyse_days(pd.Timestamp("2027-06-14"), pd.Timestamp("2027-06-21"))   # Juneteenth, a Saturday
    assert pd.Timestamp("2027-03-26") not in R.nyse_days(pd.Timestamp("2027-03-22"), pd.Timestamp("2027-03-29"))   # Good Friday
    idx = R.nyse_days(pd.Timestamp("2026-06-01"), pd.Timestamp("2026-12-31"))
    close = pd.Series(100 * np.cumprod(1 + np.random.default_rng(1).normal(0, 0.003, len(idx))), index=idx)
    cash = pd.Series(0.0001, index=idx)
    full = R.S46.month_end(close, cash)
    for stop in ("2026-12-04", "2026-12-28", "2026-12-29", "2026-12-31"):       # the month still running
        part = R.s4_all(close[:stop], cash)
        pd.testing.assert_frame_equal(part, full.loc[:stop], check_freq=False)
    assert list(full.index[full["w"] == 1][-3:]) == list(pd.to_datetime(["2026-12-29", "2026-12-30", "2026-12-31"]))
    naive = R.S46.month_end(close[:"2026-12-04"], cash)         # without the calendar the early days look like month-end
    assert naive["w"].iloc[-1] == 1 and R.s4_all(close[:"2026-12-04"], cash)["w"].iloc[-1] == 0


def test_month_end_ledger_only_grows(tmp_path, start):
    store = _store(tmp_path, DAYS[:-1])
    a = R.add_s4(store, pd.Timestamp("2026-11-19 17:30", tz=NY))
    assert a["date"].min() == T0 and a["date"].max() == pd.Timestamp("2026-11-19") and a["held"].sum() == 0
    b = R.add_s4(_store(tmp_path, DAYS), pd.Timestamp("2026-11-20 17:30", tz=NY))
    assert len(b) == len(a) + 1
    pd.testing.assert_frame_equal(b.iloc[:-1], a)
    assert "Month-end Treasuries" in R.report_s4(b)


def test_the_real_cost_etf_sleeve(tmp_path, start):
    store = _store(tmp_path, DAYS)
    s2, w, e, close = R.s2_all(store, refresh=False)
    cash = (R.DD.closes((R.DD.CASH,))[R.DD.CASH] / 100.0 / 252.0).shift(1)
    free = R.s2_real(w, e, cash, cap=np.inf, spread_yr=0.0)     # no cap, no spread: the registered net less the bills lost on shorts
    assert np.allclose(free["net"] + free["fin"], s2["net"]) and np.allclose(free["lev"], s2["lev"]) and (free["k"] == 1).all()
    real = R.s2_real(w, e, cash)
    assert real["lev"].max() <= R.S2_GROSS_CAP + 1e-12 and s2["lev"].max() > R.S2_GROSS_CAP    # the registered book is over 2
    assert (real["fin"] >= 0).all() and real["fin"].sum() > 0
    capped = real["k"] < 1
    assert capped.any() and np.allclose(real.loc[capped, "lev"], R.S2_GROSS_CAP)
    led = R.add_days(store, pd.Timestamp("2026-11-20 17:30", tz=NY), refresh=False)
    assert {"s2_real", "s2_real_lev", "s2_fin", "usd_real"} <= set(led.columns) and led["usd_real"].notna().all()
    assert np.allclose(led.set_index("date")["s2_real"], real["net"].reindex(led["date"]))
    text = R.report(led, pd.Timestamp("2026-11-20 17:30", tz=NY))
    assert "SCHWAB, MICROS" in text and "after April 2024" in text
    assert {"s1_schwab_emini", "s1_schwab_micro", "usd_schwab_emini", "usd_schwab_micro"} <= set(led.columns)
    assert (led["usd_schwab_micro"] <= led["usd_schwab_emini"] + 1e-9).all()


def test_schwab_costs():
    assert R.schwab_side("ES", False) == pytest.approx(9.90) and R.schwab_side("NQ", False) == pytest.approx(6.15)
    assert R.schwab_side("ES", True) == pytest.approx(32.45) and R.schwab_side("YM", True) == pytest.approx(28.70)
    df = _minute_bars(DAYS, seed=3)
    df["adj"] = 0.0
    sim, _, _ = R.s1_market(df, "ES")
    cost = sim["gross"] - sim["net"]                            # the registered $5 a side
    assert np.allclose(sim["gross"] - sim["net_schwab_emini"], cost * 9.90 / 5.0)
    assert np.allclose(sim["gross"] - sim["net_schwab_micro"], cost * 32.45 / 5.0)


def test_the_etf_form(tmp_path, start):
    """S1 priced in SPY / QQQ / DIA at Schwab, S2 unlevered, and the P of the two (coordinator, 2026-12-04)."""
    assert R.etf_round_trip_bp("ES", 6800.0) == pytest.approx(0.01 / 680.0 * 1e4 + 0.22)        # a cent on $680 + the sale fees
    assert R.etf_round_trip_bp("YM", 48000.0) == pytest.approx(0.02 / 480.0 * 1e4 + 0.22)       # DIA: two cents
    assert R.etf_round_trip_bp("NQ", 24600.0, cents=1.0, fee_bp=0.0) == pytest.approx(0.01 / 600.0 * 1e4)
    df = _minute_bars(DAYS, seed=3)
    df["adj"] = 0.0
    sim, _, _ = R.s1_market(df, "ES")
    m = R.S1.day_matrix(df)
    px = pd.Series(m["open"][:, 0], index=pd.DatetimeIndex(m["days"])).reindex(sim.index)
    lev = np.minimum(sim["lev"], R.ETF_MAX_LEV)
    want = lev * (sim["gross"] / sim["lev"] - sim["fills"] * 0.5 * R.etf_round_trip_bp("ES", px.to_numpy()) / 1e4)
    assert np.allclose(sim["net_schwab_etf"], want)                                              # same fills, ETF cost, capped
    assert (sim["net_schwab_etf"] >= sim["net_schwab_micro"] - 1e-12).all()                      # never dearer than Schwab's micros
    store = _store(tmp_path, DAYS)
    s2, w, e, close = R.s2_all(store, refresh=False)
    cash = (R.DD.closes((R.DD.CASH,))[R.DD.CASH] / 100.0 / 252.0).shift(1)
    un = R.s2_real(w, e, cash, cap=R.S2_UNLEV_CAP, spread_yr=0.0)
    assert un["lev"].max() <= 1.0 + 1e-12
    assert np.allclose(un["fin"], (un["k"] * (-w.fillna(0).clip(upper=0)).sum(axis=1) / w.notna().sum(axis=1) *
                                   cash.reindex(w.index).ffill().fillna(0.0)).reindex(un.index))  # no loan: only the bills lost on shorts
    now = pd.Timestamp("2026-11-20 17:30", tz=NY)
    led = R.add_days(store, now, refresh=False)
    assert {"s1_schwab_etf", "s2_unlev", "s2_unlev_lev", "usd_schwab_etf"} <= set(led.columns) and led["usd_schwab_etf"].notna().all()
    assert np.allclose(led.set_index("date")["s2_unlev"], un["net"].reindex(led["date"]))
    assert (led["s2_unlev_lev"] <= 1.0 + 1e-12).all()
    text = R.report(led, now)
    assert "SCHWAB, ETFs" in text and "ETF form (Sharpe 0.70)" in text and "nothing borrowed" in text
    again = R.add_days(store, now, refresh=False)                                                 # a second run changes nothing
    pd.testing.assert_frame_equal(again, pd.read_csv(store / "daily.csv", parse_dates=["date"]), check_dtype=False)
    assert len(again) == len(led)
