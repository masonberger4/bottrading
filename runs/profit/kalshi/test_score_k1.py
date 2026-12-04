"""Fill-model mechanics of score_k1 on a hand-made tape (no Kalshi data, no outcomes)."""
import numpy as np
import pandas as pd

from runs.profit.kalshi import score_k1 as S


def tape(rows):
    df = pd.DataFrame(rows, columns=["ticker", "sec", "yes_price", "count", "taker_yes"])
    df["ts"] = pd.Timestamp("2024-01-01", tz="UTC") + pd.to_timedelta(df.pop("sec"), unit="s")
    return df


def one(pos, ticker, band="lead"):
    return pos[(pos["ticker"] == ticker) & (pos["band"] == band)].iloc[0]


def test_touch_through_and_side():
    df = tape([
        # A: taker buys YES at 0.08 -> resting side bought NO at 0.92. Later NO trades at 0.90: traded through.
        ("A", 1, 0.08, 10, True), ("A", 2, 0.07, 5, True), ("A", 3, 0.10, 7, True),
        # B: resting side bought YES at 0.85 (taker bought NO at 0.15); price only rises: never traded through.
        ("B", 1, 0.85, 10, False), ("B", 2, 0.88, 10, False), ("B", 3, 0.95, 3, True),
        # C: first trades outside the band, then a resting NO at 0.90; a later trade at exactly 0.90 is not through.
        ("C", 1, 0.50, 10, True), ("C", 2, 0.10, 10, True), ("C", 3, 0.10, 4, False),
        # D: longshot resting fills only (resting side paid 0.05): no order in the lead band.
        ("D", 1, 0.05, 10, False),
    ])
    pos = S.positions_of_shard(df)
    a = one(pos, "A")
    assert not a["side_yes"] and abs(a["price"] - 0.92) < 1e-9
    assert a["t_touch"] == pd.Timestamp("2024-01-01 00:00:01", tz="UTC").to_datetime64() or pd.Timestamp(a["t_touch"]).second == 1
    assert pd.Timestamp(a["t_through"]).second == 3          # NO at 0.93 at second 2 is not through; 0.90 is
    assert abs(a["cap_level"] - 10) < 1e-9 and abs(a["cap_through"] - 17) < 1e-9
    b = one(pos, "B")
    assert b["side_yes"] and abs(b["price"] - 0.85) < 1e-9 and pd.isna(b["t_through"])
    c = one(pos, "C")
    assert not c["side_yes"] and abs(c["price"] - 0.90) < 1e-9 and pd.isna(c["t_through"])
    assert "D" not in set(pos[pos["band"] == "lead"]["ticker"])
    assert "D" not in set(pos["ticker"])                      # 0.05 is in no band


def test_through_by_either_taker_side_and_queue():
    df = tape([
        # resting NO at 0.90 (taker YES at 0.10); then a taker buys NO at 0.88 (yes 0.12): our side printed below 0.90.
        ("E", 1, 0.10, 10, True), ("E", 2, 0.12, 5, False),
        # resting NO at 0.90, then 12,000 more contracts taken at the same level: the queue of ten fills (10 x 1000/0.9).
        ("F", 1, 0.10, 10, True), ("F", 2, 0.10, 6000, True), ("F", 3, 0.10, 6000, True),
    ])
    pos = S.positions_of_shard(df)
    e = one(pos, "E")
    assert pd.Timestamp(e["t_through"]).second == 2 and pd.Timestamp(e["t_queue"]).second == 2
    f = one(pos, "F")
    assert pd.isna(f["t_through"]) and pd.Timestamp(f["t_queue"]).second == 3


def test_bands_and_all_fills():
    df = tape([("G", 1, 0.40, 10, True), ("G", 2, 0.02, 10, True), ("G", 3, 0.15, 10, True), ("G", 4, 0.85, 20, False)])
    pos = S.positions_of_shard(df)
    assert abs(one(pos, "G", "b50")["price"] - 0.60) < 1e-9          # resting NO at 0.60
    assert abs(one(pos, "G", "b97")["price"] - 0.98) < 1e-9
    g = one(pos, "G", "lead")                                          # resting NO at 0.85 (second 3)
    assert abs(g["price"] - 0.85) < 1e-9 and not g["side_yes"]
    assert abs(g["all_c_no"] - 10) < 1e-9 and abs(g["all_c_yes"] - 20) < 1e-9
    assert abs(g["all_cost"] - (10 * 0.85 + 20 * 0.85)) < 1e-9


def test_clustered_t():
    r = np.array([0.1, 0.1, -0.1, -0.1, 0.2, 0.2])
    mu, t, c = S.cl_t(r, np.array([1, 1, 2, 2, 3, 3]))
    assert c == 3 and abs(mu - r.mean()) < 1e-12
    s = np.array([0.2 - 2 * mu, -0.2 - 2 * mu, 0.4 - 2 * mu])
    assert abs(t - mu / (np.sqrt((s ** 2).sum() * 3 / 2) / 6)) < 1e-12
