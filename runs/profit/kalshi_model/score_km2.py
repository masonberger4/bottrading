"""Scores PREREG_KM2.md (Kalshi S&P 500, Nasdaq-100 and bitcoin range contracts priced by a variance model).
Same rules, fills, fees and statistics as KM1 (`score_km1`); only the contracts, the model and the entry window
differ. THE RUN is made once.

    python -m runs.profit.kalshi_model.score_km2 structure   # market records WITHOUT result fields
    python -m runs.profit.kalshi_model.score_km2 tape
    python -m runs.profit.kalshi_model.score_km2 positions
    python -m runs.profit.kalshi_model.score_km2 counts
    python -m runs.profit.kalshi_model.score_km2 dry
    python -m runs.profit.kalshi_model.score_km2 score       # THE RUN
"""
from __future__ import annotations

import gzip
import json
import sys

import numpy as np
import pandas as pd

from . import px_data as pxd
from . import px_model as pm
from . import score_km1 as S

WORK = S.WORK / "km2"
SERIES = {}
for _s in ("INX", "INXU", "INXI", "KXINX", "KXINXU", "KXINXI"):
    SERIES[_s] = "SPX"
for _s in ("NASDAQ100", "NASDAQ100U", "NASDAQ100I", "KXNASDAQ100", "KXNASDAQ100U", "KXNASDAQ100I"):
    SERIES[_s] = "NDX"
for _s in ("BTC", "BTCD", "KXBTC", "KXBTCD"):
    SERIES[_s] = "BTC"
CLASS = {"SPX": "index", "NDX": "index", "BTC": "coin"}
CUTOFF_MIN = 30                      # no entry in the last 30 minutes before the expiry
COIN_MAX_H = 12                      # bitcoin: entries within 12 hours of the expiry
INDEX_FROM_MIN = 9 * 60 + 45         # index: entries from 09:45 New York on the expiry day
LAST_EXPIRY = pd.Timestamp("2025-12-31T00:00:00Z")   # expiries after this are left out (the model's data ends)

# rows per class, in the order of PREREG_KM2 section 8: (name, rule, one cent worse)
ROWS = [
    ("taker, margin 5c, band 5-95c  [LEAD ROW]", "A_m05", False),
    ("taker, margin 5c, paying one cent more", "A_m05", True),
    ("taker, margin 3c", "A_m03", False),
    ("taker, margin 8c", "A_m08", False),
    ("resting bid 3c under the model, filled when traded through  [SECOND LEAD ROW]", "BX_m03", False),
    ("resting bid 3c under, filled at touch", "BT_m03", False),
    ("resting bid 5c under, traded through", "BX_m05", False),
]
FIRST_ID = {"index": 16, "coin": 23}


def build_structure() -> pd.DataFrame:
    rows = {}
    with gzip.open(S.META, "rt") as f:
        for line in f:
            m = json.loads(line)
            if S._series_of(m.get("ticker", "")) in SERIES:
                rows[m["ticker"]] = {k: m.get(k) for k in S.STRUCT_FIELDS}
    d = pd.DataFrame(list(rows.values()))
    d["series"] = d["ticker"].map(S._series_of)
    d["und"] = d["series"].map(SERIES)
    d["cls"] = d["und"].map(CLASS)
    for c in ("open_time", "close_time"):
        d[c] = pd.to_datetime(d[c], utc=True, format="ISO8601", errors="coerce")
    f_, c_ = pd.to_numeric(d.get("floor_strike"), errors="coerce"), pd.to_numeric(d.get("cap_strike"), errors="coerce")
    k = d["strike_type"].fillna("")
    lo = np.where(k.isin(["between", "greater", "greater_or_equal"]), f_, 0.0)
    hi = np.where(k.isin(["between", "less", "less_or_equal"]), c_, np.inf)
    d["lo"], d["hi"] = lo, hi
    why = np.where(~k.isin(["between", "greater", "greater_or_equal", "less", "less_or_equal"]), "strike type not a range",
                   np.where(np.isnan(lo) | np.isnan(hi) | (lo >= hi), "strikes unreadable", ""))
    ex = d["close_time"]
    loc = ex.dt.tz_convert("America/New_York")
    mins = loc.dt.hour * 60 + loc.dt.minute
    on_grid = (ex.dt.second == 0) & (ex.dt.minute % 5 == 0)
    idx = d["cls"] == "index"
    day = loc.dt.normalize().dt.tz_localize(None)
    bad_idx = idx & ~((mins >= 600) & (mins <= 960) & (loc.dt.dayofweek < 5) & ~day.isin(pxd.EARLY_CLOSE))
    why = np.where((why == "") & ~on_grid, "expiry not on a 5-minute mark", why)
    why = np.where((why == "") & bad_idx, "index expiry outside 10:00-16:00 of a full session", why)
    why = np.where((why == "") & ~(ex < LAST_EXPIRY), "expires after 2025-12-30 (sealed or no model data)", why)
    d["why"], d["day"] = why, day
    WORK.mkdir(parents=True, exist_ok=True)
    d.to_parquet(WORK / "structure.parquet", index=False)
    print("markets of the universe:", len(d))
    print(d.groupby(["cls", "why"]).size().to_string())
    ok = d[d["why"] == ""]
    print(ok.groupby("series").agg(markets=("ticker", "size"), days=("day", "nunique"), first=("day", "min"),
                                   last=("day", "max")).to_string())
    print("expiry minute of day (New York), index:", ok[ok["cls"] == "index"]["close_time"].dt.tz_convert(
        "America/New_York").dt.strftime("%H:%M").value_counts().head(12).to_dict())
    print("hours from open to expiry, by class (median):",
          ((ok["close_time"] - ok["open_time"]) / pd.Timedelta(hours=1)).groupby(ok["cls"]).median().round(1).to_dict())
    return d


def load_structure() -> pd.DataFrame:
    d = pd.read_parquet(WORK / "structure.parquet")
    return d[d["why"] == ""].reset_index(drop=True)


def build_tape() -> pd.DataFrame:
    frames = []
    for p in sorted((S.KDATA / "trades").glob("*/*.parquet")):
        df = pd.read_parquet(p)
        if not len(df):
            continue
        t = df["ticker"].astype(str)
        keep = t.str.split("-", n=1).str[0].isin(SERIES) & ~df["block"].astype(bool)
        if keep.any():
            frames.append(df.loc[keep, ["ticker", "ts", "yes_price", "count", "taker_yes"]].assign(ticker=t[keep]))
    d = pd.concat(frames, ignore_index=True)
    d["ts"] = pd.to_datetime(d["ts"], utc=True)
    d = d[d["ts"] < S.SEAL_FROM].sort_values(["ticker", "ts"], kind="stable").reset_index(drop=True)
    WORK.mkdir(parents=True, exist_ok=True)
    d.to_parquet(WORK / "tape.parquet", index=False)
    print("trades of the universe:", len(d), "markets:", d["ticker"].nunique(), "from", d["ts"].min(), "to", d["ts"].max())
    return d


def models() -> dict:
    return {"SPX": pm.index_model("SPY", "GSPC"), "NDX": pm.index_model("QQQ", "NDX"), "BTC": pm.coin_model()}


def priced_trades(tape: pd.DataFrame, struct: pd.DataFrame, mods: dict) -> pd.DataFrame:
    """Trades inside the entry window with the model's probability of YES at that moment (PREREG_KM2 4-5)."""
    t = tape.merge(struct[["ticker", "und", "cls", "day", "lo", "hi", "open_time", "close_time"]], on="ticker")
    left = (t["close_time"] - t["ts"]) / pd.Timedelta(minutes=1)
    loc = t["ts"].dt.tz_convert("America/New_York")
    same_day = loc.dt.normalize().dt.tz_localize(None) == t["day"]
    ok = (left >= CUTOFF_MIN) & (t["ts"] >= t["open_time"]) & np.where(
        t["cls"] == "index", same_day & (loc.dt.hour * 60 + loc.dt.minute >= INDEX_FROM_MIN), left <= COIN_MAX_H * 60)
    t = t[ok].copy()
    out = []
    for und, g in t.groupby("und"):
        a = mods[und].at(g["ts"], g["close_time"])
        g = g.assign(s_t=a["s_t"].to_numpy(), scale=a["scale"].to_numpy()).dropna(subset=["s_t", "scale"])
        g["q_yes"] = pm.prob_range(g["s_t"].to_numpy(), g["scale"].to_numpy(), g["lo"].to_numpy(), g["hi"].to_numpy(),
                                   mods[und].df)
        out.append(g)
    t = pd.concat(out, ignore_index=True)
    t["city"], t["key"] = t["und"], (t["close_time"] - t["ts"]) // pd.Timedelta(hours=1)   # names the KM1 code uses
    return t.sort_values(["ticker", "ts"], kind="stable").reset_index(drop=True)


def build_positions() -> None:
    tape = pd.read_parquet(WORK / "tape.parquet")
    t = priced_trades(tape, load_structure(), models())
    t.to_parquet(WORK / "priced.parquet", index=False)
    pos = S.positions_of(t).merge(t[["ticker", "cls"]].drop_duplicates("ticker"), on="ticker")
    pos.to_parquet(WORK / "positions.parquet", index=False)
    print("trades in the entry window with a model price:", len(t), "markets:", t["ticker"].nunique())
    print(t.groupby("und").agg(trades=("ticker", "size"), markets=("ticker", "nunique"), days=("day", "nunique"),
                               first=("day", "min"), last=("day", "max")).to_string())


def counts() -> None:
    pos = pd.read_parquet(WORK / "positions.parquet")
    g = pos.groupby(["cls", "rule"]).agg(positions=("ticker", "size"), days=("day", "nunique"),
                                          yes_share=("side_yes", "mean"), avg_price=("price", "mean"))
    g["half_A"] = pos[pos["day"] < S.HALF_B].groupby(["cls", "rule"]).size()
    g["half_B"] = pos[pos["day"] >= S.HALF_B].groupby(["cls", "rule"]).size()
    print(g.to_string(float_format=lambda v: f"{v:.3f}"))
    a = pos[pos["rule"] == "A_m05"]
    print("lead rule positions by underlying and year:", a.groupby(["city", a["day"].dt.year]).size().to_dict())


def all_rows(pos: pd.DataFrame, y: pd.Series) -> pd.DataFrame:
    rows = []
    for cls in ("index", "coin"):
        pc = pos[pos["cls"] == cls]
        for i, (name, rule, worse) in enumerate(ROWS):
            p = S.row_frame(pc, y, rule, None, worse)
            s = S.stats_of(p)
            a, b = S.stats_of(p[p["day"] < S.HALF_B]), S.stats_of(p[p["day"] >= S.HALF_B])
            s.update({"id": f"KM{FIRST_ID[cls] + i:04d}", "name": f"{cls}: {name}", "rule": rule, "cls": cls,
                      "mean_r_A": a.get("mean_r"), "t_A": a.get("t"), "n_A": a.get("n"),
                      "mean_r_B": b.get("mean_r"), "t_B": b.get("t"), "n_B": b.get("n")})
            if rule.startswith("B"):
                s["mean_r_taker_fee"] = S.stats_of(S.row_frame(pc, y, rule, None, worse, "taker")).get("mean_r")
            rows.append(s)
    return pd.DataFrame(rows)


def verdict(R: pd.DataFrame, cls: str) -> str:
    r = R[R["cls"] == cls].set_index("rule")
    a, b, bt = r[~r.index.duplicated()].loc["A_m05"], r.loc["BX_m03"], r.loc["BT_m03"]
    a2 = R[(R["cls"] == cls) & (R["rule"] == "A_m05")].iloc[1]

    def both(x):
        return (x.get("mean_r_A") or 0) > 0 and (x.get("mean_r_B") or 0) > 0
    lead_a = a.get("t", np.nan) >= 2.5 and both(a) and a2.get("mean_r", -1) > 0
    lead_b = b.get("t", np.nan) >= 2.5 and both(b) and b.get("mean_r_taker_fee", -1) > 0
    if lead_a or lead_b:
        return "LEAD (" + " and ".join(n for n, f in (("taker row", lead_a), ("resting row", lead_b)) if f) + ")"
    if bt.get("t", np.nan) >= 2.5 and both(bt):
        return "QUEUE-DEPENDENT (touch row only; not a lead)"
    return "CLOSED"


COLS = ["id", "name", "n", "days", "mean_r", "t", "t_city_month", "win", "avg_cost", "cents", "edge_at_entry",
        "usd_year", "usd_total", "dd", "sharpe", "mean_r_A", "t_A", "mean_r_B", "t_B"]


def dry() -> None:
    pos = pd.read_parquet(WORK / "positions.parquet")
    t = pd.read_parquet(WORK / "priced.parquet")
    rng = np.random.default_rng(20261203)
    last = t.drop_duplicates("ticker", keep="last").set_index("ticker")
    for label, prob in (("drawn from the last traded price", last["yes_price"]), ("drawn from the model", last["q_yes"])):
        y = pd.Series((rng.random(len(prob)) < prob.to_numpy()).astype(float), index=prob.index)
        R = all_rows(pos, y)
        print(f"\nDRY RUN, outcomes {label} (not real results)")
        print(R[[c for c in ("id", "rule", "n", "days", "mean_r", "t", "avg_cost", "cents", "edge_at_entry",
                             "mean_r_A", "mean_r_B") if c in R]].round(4).to_string(index=False))


def score() -> None:
    pos = pd.read_parquet(WORK / "positions.parquet")
    priced = pd.read_parquet(WORK / "priced.parquet")
    y = S.load_outcomes(set(priced["ticker"]))
    R = all_rows(pos, y)
    S.OUT.mkdir(exist_ok=True)
    R.to_csv(S.OUT / "km2_rows.csv", index=False)
    print(R[[c for c in COLS if c in R]].round(4).to_string(index=False))
    print(R[R["rule"].str.startswith("B")][["id", "mean_r", "mean_r_taker_fee"]].round(4).to_string(index=False))
    for cls in ("index", "coin"):
        v = verdict(R, cls)
        print(f"\nVERDICT {cls} (PREREG_KM2 section 9): {v} | the loop's counted bar: t 4.14 at ledger N 1,422")
        S.describe(pos[pos["cls"] == cls], y, priced[priced["cls"] == cls])
        write_registry(R[R["cls"] == cls], v)


def write_registry(R: pd.DataFrame, v: str) -> None:
    """Appends rows KM0016 onward (other lines, KM1's included, are left byte for byte)."""
    import csv
    import io
    reg = S.HERE.parent / "registry.csv"
    ids = set(R["id"])
    with open(reg, newline="") as fh:
        lines = [ln for ln in fh.read().splitlines(keepends=True) if ln.split(",", 1)[0] not in ids]
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    cols = lines[0].strip().split(",")

    def num(x, nd):
        return "" if x is None or pd.isna(x) else (str(int(round(x))) if nd == 0 else str(round(float(x), nd)))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    for _, r in R.iterrows():
        lead = r["rule"] in ("A_m05", "BX_m03") and "LEAD ROW" in r["name"]
        row = {"id": r["id"], "date": "2026-12-04", "prereg": "KM2", "name": r["name"],
               "window": f"{r.get('first')}..{r.get('last')}", "days": num(r.get("days"), 0),
               "sharpe": num(r.get("sharpe"), 3), "t": num(r.get("t"), 2),
               "usd_year_1k_day": num(r.get("usd_year"), 0), "usd_total_1k_day": num(r.get("usd_total"), 0),
               "dd_1k_day": num(r.get("dd"), 0), "judged": "lead row" if lead else "no",
               "verdict": v if lead else "reported"}
        w.writerow([row.get(c, "") for c in cols])
    with open(reg, "w", newline="") as fh:
        fh.write("".join(lines) + buf.getvalue())
    print("registry rows written:", len(R))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    pd.set_option("display.width", 250)
    {"structure": build_structure, "tape": build_tape, "positions": build_positions, "counts": counts, "dry": dry,
     "score": score}.get(cmd, lambda: print(__doc__))()
