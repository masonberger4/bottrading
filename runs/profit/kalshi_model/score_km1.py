"""Scores PREREG_KM1.md (Kalshi daily high temperature priced by a forecast model). THE RUN is made once.

    python -m runs.profit.kalshi_model.score_km1 structure   # market records WITHOUT result fields -> ranges
    python -m runs.profit.kalshi_model.score_km1 tape        # this lane's trades out of the shared tape
    python -m runs.profit.kalshi_model.score_km1 positions   # model + tape -> positions of every rule (no outcome)
    python -m runs.profit.kalshi_model.score_km1 counts      # position counts only (no outcome)
    python -m runs.profit.kalshi_model.score_km1 dry         # the whole scorer on random outcomes (null checks)
    python -m runs.profit.kalshi_model.score_km1 score       # THE RUN: joins Kalshi's results, writes the rows

Results enter only in `load_outcomes`, which only `score` calls.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import wx_data as wd
from . import wx_model as wm

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
KDATA = Path(os.environ.get("KALSHI_DATA", "/mnt/project-files/mentorship/data/kalshi/"))
WORK = Path(os.environ.get("KM_WORK", "/home/user/km_work"))
META = KDATA / "markets_by_ticker.jsonl.gz"
SEAL_FROM = pd.Timestamp(os.environ.get("KM_SEAL_FROM", "2026-01-01T00:00:00Z"))   # only a look moves these
LAST_DAY = pd.Timestamp(os.environ.get("KM_LAST_DAY", "2025-12-30"))
FIRST_DAY = pd.Timestamp(os.environ.get("KM_FIRST_DAY", "2000-01-01"))
HALF_B = pd.Timestamp("2025-01-01")
EPS = 1e-9
DAY_USD = 1000.0
TAKER = 0.07

# series ticker -> city (PREREG_KM1 section 3)
SERIES = {}
for _c in wd.CITIES:
    SERIES["HIGH" + _c] = _c
    SERIES["KXHIGH" + _c] = _c
SERIES.update({"KXDENHIGH": "DEN", "KXPHILHIGH": "PHIL", "KXHOUHIGH": "HOU", "KXHIGHOU": "HOU"})

STRUCT_FIELDS = ("ticker", "event_ticker", "open_time", "close_time", "strike_type", "floor_strike", "cap_strike",
                 "yes_sub_title", "title")             # nothing here says how a market ended
RESULT_FIELDS = ("ticker", "result", "settlement_value_dollars", "close_time")

# rule name -> (form, margin, band low, band high)
RULES = {
    "A_m05": ("A", 0.05, 0.05, 0.95), "A_m03": ("A", 0.03, 0.05, 0.95), "A_m08": ("A", 0.08, 0.05, 0.95),
    "A_m12": ("A", 0.12, 0.05, 0.95), "A_m05_wide": ("A", 0.05, 0.02, 0.98),
    "BX_m03": ("BX", 0.03, 0.05, 0.95), "BT_m03": ("BT", 0.03, 0.05, 0.95),
    "BX_m05": ("BX", 0.05, 0.05, 0.95), "BT_m05": ("BT", 0.05, 0.05, 0.95), "BX_m08": ("BX", 0.08, 0.05, 0.95),
}
# registry rows in the order of PREREG_KM1 section 8: (name, rule, filter, one cent worse, taker fee on resting fills)
ROWS = [
    ("A taker, margin 5c, band 5-95c  [LEAD ROW]", "A_m05", None, False),
    ("A taker, margin 5c, paying one cent more", "A_m05", None, True),
    ("A taker, margin 3c", "A_m03", None, False),
    ("A taker, margin 8c", "A_m08", None, False),
    ("A taker, margin 12c", "A_m12", None, False),
    ("A taker, margin 5c, YES bought only", "A_m05", "yes", False),
    ("A taker, margin 5c, NO bought only", "A_m05", "no", False),
    ("A taker, margin 5c, band 2-98c", "A_m05_wide", None, False),
    ("B resting bid 3c under the model, filled when traded through  [SECOND LEAD ROW]", "BX_m03", None, False),
    ("B resting bid 3c under, filled at touch", "BT_m03", None, False),
    ("B resting bid 5c under, traded through", "BX_m05", None, False),
    ("B resting bid 5c under, touch", "BT_m05", None, False),
    ("B resting bid 8c under, traded through", "BX_m08", None, False),
    ("B resting bid 3c under, traded through, YES bids only", "BX_m03", "yes", False),
    ("B resting bid 3c under, traded through, NO bids only", "BX_m03", "no", False),
]


# ---------------------------------------------------------------- market records -> ranges (no results)
def _records(fields):
    """Records of the shared market file (an appended gzip; a cut last member is tolerated), reduced to `fields`
    as they are read, so a caller that does not ask for the result never holds it."""
    import zlib
    raw = META.read_bytes()
    out, pos = bytearray(), 0
    while pos < len(raw):
        d = zlib.decompressobj(31)
        try:
            out += d.decompress(raw[pos:])
        except zlib.error:
            break
        if not d.eof:
            break
        pos = len(raw) - len(d.unused_data)
    for line in out.split(b"\n"):
        if line:
            try:
                m = json.loads(line)
            except ValueError:
                continue
            yield {k: m.get(k) for k in fields}


def _series_of(ticker: str) -> str:
    return ticker.split("-", 1)[0]


def _day_of(event_ticker: str):
    m = re.match(r"^[A-Z0-9]+-(\d{2}[A-Z]{3}\d{2})", event_ticker or "")
    if not m:
        return pd.NaT
    return pd.to_datetime(m.group(1), format="%y%b%d", errors="coerce")


_NUM = r"(-?\d+(?:\.\d+)?)"


def range_from_subtitle(s: str):
    """Whole-degree range (lo, hi) from the contract's own wording; None if it cannot be read."""
    if not s:
        return None
    t = s.replace("°", "").replace("F", "").strip().lower()
    m = re.match(rf"^{_NUM}\s*(?:to|-|–)\s*{_NUM}$", t)
    if m:
        return float(m.group(1)), float(m.group(2))
    m = re.match(rf"^{_NUM}\s*or\s*(above|higher|more)$", t)
    if m:
        return float(m.group(1)), np.inf
    m = re.match(rf"^{_NUM}\s*or\s*(below|lower|less)$", t)
    if m:
        return -np.inf, float(m.group(1))
    m = re.match(rf"^(?:>|above|greater than|more than)\s*{_NUM}$", t)
    if m:
        return float(m.group(1)) + 1, np.inf
    m = re.match(rf"^(?:<|below|less than|under)\s*{_NUM}$", t)
    if m:
        return -np.inf, float(m.group(1)) - 1
    return None


def range_from_strikes(kind, floor, cap):
    """between: floor..cap; greater: above floor; less: below cap (whole degrees)."""
    f = pd.to_numeric(floor, errors="coerce")
    c = pd.to_numeric(cap, errors="coerce")
    if kind == "between" and pd.notna(f) and pd.notna(c):
        return float(f), float(c)
    if kind == "greater" and pd.notna(f):
        return float(f) + 1, np.inf
    if kind == "less" and pd.notna(c):
        return -np.inf, float(c) - 1
    if kind == "greater_or_equal" and pd.notna(f):
        return float(f), np.inf
    if kind == "less_or_equal" and pd.notna(c):
        return -np.inf, float(c)
    return None


def _whole(x) -> bool:
    return np.isinf(x) or abs(x - round(x)) < 1e-9


def build_structure() -> pd.DataFrame:
    """One row per market of the universe: city, day, lo, hi, open and close time. Reads only STRUCT_FIELDS."""
    rows = {}
    for m in _records(STRUCT_FIELDS):
        if _series_of(m.get("ticker") or "") in SERIES:
            rows[m["ticker"]] = m
    d = pd.DataFrame(list(rows.values()))
    d["series"] = d["ticker"].map(_series_of)
    d["city"] = d["series"].map(SERIES)
    d["day"] = d["event_ticker"].map(_day_of)
    for c in ("open_time", "close_time"):
        d[c] = pd.to_datetime(d[c], utc=True, format="ISO8601", errors="coerce")
    sub = d["yes_sub_title"].map(range_from_subtitle)
    stk = [range_from_strikes(k, a, b) for k, a, b in zip(d.get("strike_type"), d.get("floor_strike"), d.get("cap_strike"))] \
        if "floor_strike" in d.columns else [None] * len(d)
    lo, hi, why = [], [], []
    for a, b in zip(sub, stk):
        r = a if a is not None else b
        if r is None:
            lo.append(np.nan), hi.append(np.nan), why.append("unreadable")
        elif a is not None and b is not None and (a[0] != b[0] or a[1] != b[1]):
            lo.append(np.nan), hi.append(np.nan), why.append("subtitle and strikes disagree")
        elif not (_whole(r[0]) and _whole(r[1])) or r[0] > r[1]:
            lo.append(np.nan), hi.append(np.nan), why.append("not whole degrees")
        else:
            lo.append(r[0]), hi.append(r[1]), why.append("")
    d["lo"], d["hi"], d["why"] = lo, hi, why
    d.loc[d["day"].isna() & (d["why"] == ""), "why"] = "no day in ticker"
    d.loc[(d["why"] == "") & ~(d["close_time"] < SEAL_FROM), "why"] = "closes in 2026 (sealed)"
    d.loc[(d["why"] == "") & (d["day"] > LAST_DAY), "why"] = "closes in 2026 (sealed)"
    d.loc[(d["why"] == "") & (d["day"] < FIRST_DAY), "why"] = "before the window"
    WORK.mkdir(parents=True, exist_ok=True)
    d.to_parquet(WORK / "structure.parquet", index=False)
    print("markets of the universe:", len(d))
    print(d.groupby("why").size().to_string())
    ok = d[d["why"] == ""]
    print(ok.groupby("series").agg(markets=("ticker", "size"), days=("day", "nunique"), first=("day", "min"),
                                   last=("day", "max")).to_string())
    # do the ranges of an event cover every degree exactly once? (description; uses no outcome)
    grid = np.arange(-60, 141)
    bad = 0
    for _, g in ok.groupby("event_ticker"):
        cover = sum(((grid >= a) & (grid <= b)).astype(int) for a, b in zip(g["lo"], g["hi"]))
        bad += int((cover != 1).any())
    print("events:", ok["event_ticker"].nunique(), "whose ranges do not cover each degree exactly once:", bad)
    return d


def load_structure() -> pd.DataFrame:
    d = pd.read_parquet(WORK / "structure.parquet")
    return d[d["why"] == ""].reset_index(drop=True)


# ---------------------------------------------------------------- shared tape -> this lane's trades
def slice_tape(series: set) -> pd.DataFrame:
    """Trades of the given series out of the shared daily files (block trades dropped), sorted by market and time."""
    frames = []
    for p in sorted((KDATA / "trades").glob("*/*.parquet")):
        df = pd.read_parquet(p)
        if not len(df):
            continue
        tk = df["ticker"].astype("category")
        cats = pd.Index(tk.cat.categories.astype(str))
        ok_cat = cats.str.split("-", n=1).str[0].isin(series)
        keep = ok_cat[tk.cat.codes.to_numpy()] & ~df["block"].to_numpy(dtype=bool)
        if keep.any():
            sub = df.loc[keep, ["ts", "yes_price", "count", "taker_yes"]].copy()
            sub.insert(0, "ticker", tk[keep].astype(str).to_numpy())
            frames.append(sub)
    d = pd.concat(frames, ignore_index=True)
    d["ts"] = pd.to_datetime(d["ts"], utc=True)
    return d[d["ts"] < SEAL_FROM].sort_values(["ticker", "ts"], kind="stable").reset_index(drop=True)


def build_tape() -> pd.DataFrame:
    d = slice_tape(set(SERIES))
    WORK.mkdir(parents=True, exist_ok=True)
    d.to_parquet(WORK / "tape.parquet", index=False)
    print("trades of the universe:", len(d), "markets:", d["ticker"].nunique(),
          "from", d["ts"].min(), "to", d["ts"].max())
    return d


# ---------------------------------------------------------------- model at each trade
def model_all() -> pd.DataFrame:
    return pd.concat([wm.model_table(c) for c in wd.CITIES], ignore_index=True)


def priced_trades(tape: pd.DataFrame, struct: pd.DataFrame, model: pd.DataFrame) -> pd.DataFrame:
    """Trades inside the entry window with the model's probability of YES at that moment (PREREG_KM1 sections 4-5)."""
    t = tape.merge(struct[["ticker", "city", "day", "lo", "hi", "open_time"]], on="ticker", how="inner")
    off = t["city"].map({c: v[1] for c, v in wd.CITIES.items()})
    start = (t["day"] + pd.to_timedelta(off, unit="h")).dt.tz_localize("UTC")     # the climate day begins
    t = t[(t["ts"] < start) & (t["ts"] >= t["open_time"])].copy()
    t["ts_naive"] = t["ts"].dt.tz_localize(None).astype("datetime64[ns]")
    m = model[["city", "day", "avail", "key", "mu", "sd"]].copy()
    m["avail"] = m["avail"].astype("datetime64[ns]")
    t = pd.merge_asof(t.sort_values("ts_naive"), m.sort_values("avail"), left_on="ts_naive", right_on="avail",
                      by=["city", "day"], direction="backward")
    t = t.dropna(subset=["mu", "sd"])
    t["q_yes"] = wm.prob_between(t["mu"].to_numpy(), t["sd"].to_numpy(), t["lo"].to_numpy(), t["hi"].to_numpy())
    return t.sort_values(["ticker", "ts"], kind="stable").reset_index(drop=True)


def _first(df: pd.DataFrame, flag: np.ndarray, by) -> pd.DataFrame:
    """First flagged row of each group (rows already sorted by ticker and time)."""
    return df[flag].drop_duplicates(by, keep="first")


def positions_of(t: pd.DataFrame) -> pd.DataFrame:
    """Positions of every rule in RULES from priced trades. No outcome is used."""
    yes = t["yes_price"].to_numpy()
    ty = t["taker_yes"].to_numpy().astype(bool)
    q = t["q_yes"].to_numpy()
    out = []
    for name, (form, m, blo, bhi) in RULES.items():
        if form == "A":
            p = np.where(ty, yes, 1.0 - yes)                      # what the taker paid for its side
            qs = np.where(ty, q, 1.0 - q)
            ok = (qs - p - TAKER * p * (1 - p) >= m - EPS) & (p >= blo - EPS) & (p <= bhi + EPS)
            pos = _first(t.assign(side_yes=ty, price=p, q=qs), ok, ["ticker"])
        else:
            parts = []
            for side_yes in (True, False):
                qs = q if side_yes else 1.0 - q
                b = np.floor((qs - m) * 100 + 1e-6) / 100         # our resting bid on this side
                sell = (~ty) if side_yes else ty                  # a taker selling our side
                sp = yes if side_yes else 1.0 - yes               # the price it sold at
                hit = (sp < b - EPS) if form == "BX" else (sp <= b + EPS)
                ok = sell & hit & (b >= blo - EPS) & (b <= bhi + EPS)
                parts.append(_first(t.assign(side_yes=side_yes, price=b, q=qs), ok, ["ticker"]))
            pos = pd.concat(parts, ignore_index=True)
        out.append(pos.assign(rule=name)[["rule", "ticker", "city", "day", "ts", "key", "side_yes", "price", "q",
                                           "yes_price", "count"]])
    return pd.concat(out, ignore_index=True)


def build_positions() -> pd.DataFrame:
    tape = pd.read_parquet(WORK / "tape.parquet")
    t = priced_trades(tape, load_structure(), model_all())
    t.to_parquet(WORK / "priced.parquet", index=False)
    pos = positions_of(t)
    pos.to_parquet(WORK / "positions.parquet", index=False)
    print("trades in the entry window with a model price:", len(t), "markets:", t["ticker"].nunique(),
          "days:", t["day"].nunique())
    return pos


def counts() -> None:
    pos = pd.read_parquet(WORK / "positions.parquet")
    t = pd.read_parquet(WORK / "priced.parquet")
    print("priced trades by year:", t.groupby(t["day"].dt.year).size().to_dict())
    g = pos.groupby("rule").agg(positions=("ticker", "size"), days=("day", "nunique"), markets=("ticker", "nunique"),
                                yes_share=("side_yes", "mean"), avg_price=("price", "mean"),
                                first=("day", "min"), last=("day", "max"))
    g["half_A"] = pos[pos["day"] < HALF_B].groupby("rule").size()
    g["half_B"] = pos[pos["day"] >= HALF_B].groupby("rule").size()
    print(g.loc[list(RULES)].to_string(float_format=lambda v: f"{v:.3f}"))
    a = pos[pos["rule"] == "A_m05"]
    print("lead rule positions by city:", a.groupby("city").size().to_dict())
    print("lead rule positions by year:", a.groupby(a["day"].dt.year).size().to_dict())


# ---------------------------------------------------------------- outcomes (ONLY the run reads these)
def load_outcomes(tickers) -> pd.Series:
    """Kalshi's own result as the value of YES (1, 0, or the settlement value). Sealed markets are refused."""
    want = set(tickers)
    out = {}
    for m in _records(RESULT_FIELDS):
        if m.get("ticker") in want:
            if not (pd.Timestamp(m["close_time"]) < SEAL_FROM):
                raise SystemExit("sealed market asked for: " + m["ticker"])
            r = m.get("result")
            v = 1.0 if r == "yes" else 0.0 if r == "no" else pd.to_numeric(m.get("settlement_value_dollars"),
                                                                          errors="coerce")
            out[m["ticker"]] = v
    return pd.Series(out, dtype="float64")


# ---------------------------------------------------------------- statistics
def add_returns(pos: pd.DataFrame, yes_value: pd.Series, worse: bool = False, fee: str = "rule") -> pd.DataFrame:
    """r per dollar paid. Each climate day's $1,000 is split equally over that day's positions; whole contracts;
    the taker fee is rounded up to a cent on the order."""
    p = pos.copy()
    p["y"] = p["ticker"].map(yes_value)
    p = p.dropna(subset=["y"])
    cost = p["price"] + (0.01 if worse else 0.0)
    p = p[cost <= 0.99 + EPS].copy()
    cost = cost[p.index]
    payoff = np.where(p["side_yes"], p["y"], 1.0 - p["y"])
    n_day = p.groupby("day")["ticker"].transform("size")
    usd = DAY_USD / n_day
    c = np.maximum(np.floor(usd / cost + EPS), 1.0)
    taker = p["rule"].str.startswith("A") if fee == "rule" else pd.Series(fee == "taker", index=p.index)
    f = np.where(taker, np.ceil(TAKER * c * cost * (1 - cost) * 100 - 1e-6) / 100, 0.0)
    p["cost"], p["contracts"], p["fee"], p["payoff"], p["usd"] = cost, c, f, payoff, usd
    p["r"] = (c * payoff - c * cost - f) / (c * cost)
    return p


def cluster_t(r: np.ndarray, g: np.ndarray):
    n = len(r)
    if n < 2:
        return np.nan, np.nan, np.nan
    mean = r.mean()
    s = pd.Series(r - mean).groupby(g).sum().to_numpy()
    k = len(s)
    se = np.sqrt((s ** 2).sum() * k / max(k - 1, 1)) / n
    return mean, se, mean / se if se > 0 else np.nan


def stats_of(p: pd.DataFrame) -> dict:
    if len(p) < 2:
        return {"n": len(p)}
    mean, se, t = cluster_t(p["r"].to_numpy(), p["day"].to_numpy())
    cm = (p["city"] + p["day"].dt.strftime("%Y%m")).to_numpy()
    _, _, t_cm = cluster_t(p["r"].to_numpy(), cm)
    daily = (p["usd"] * p["r"]).groupby(p["day"]).sum()
    idx = pd.date_range(p["day"].min(), p["day"].max())
    d = daily.reindex(idx, fill_value=0.0)
    eq = d.cumsum()
    dd = float((eq - eq.cummax()).min())
    sd = d.std()
    return {"n": len(p), "days": int(p["day"].nunique()), "span_days": len(idx), "mean_r": mean, "se": se, "t": t,
            "t_city_month": t_cm, "win": float((p["payoff"] > 0.5).mean()), "avg_cost": float(p["cost"].mean()),
            "cents": float(((p["payoff"] - p["cost"]) * 100 - p["fee"] / p["contracts"] * 100).mean()),
            "edge_at_entry": float((p["q"] - p["cost"]).mean()),
            "usd_year": float(d.mean() * 365), "usd_total": float(d.sum()), "dd": dd,
            "sharpe": float(d.mean() / sd * np.sqrt(365)) if sd > 0 else np.nan,
            "t_usd": float(d.mean() / sd * np.sqrt(len(d))) if sd > 0 else np.nan,
            "first": str(p["day"].min().date()), "last": str(p["day"].max().date())}


def row_frame(pos: pd.DataFrame, yes_value: pd.Series, rule: str, side, worse: bool, fee: str = "rule"):
    p = pos[pos["rule"] == rule]
    if side == "yes":
        p = p[p["side_yes"]]
    elif side == "no":
        p = p[~p["side_yes"]]
    return add_returns(p, yes_value, worse, fee)


def all_rows(pos: pd.DataFrame, yes_value: pd.Series) -> pd.DataFrame:
    rows = []
    for i, (name, rule, side, worse) in enumerate(ROWS, 1):
        p = row_frame(pos, yes_value, rule, side, worse)
        s = stats_of(p)
        a, b = stats_of(p[p["day"] < HALF_B]), stats_of(p[p["day"] >= HALF_B])
        s.update({"id": f"KM{i:04d}", "name": name, "rule": rule, "mean_r_A": a.get("mean_r"), "t_A": a.get("t"),
                  "n_A": a.get("n"), "mean_r_B": b.get("mean_r"), "t_B": b.get("t"), "n_B": b.get("n")})
        if rule.startswith("B"):
            s["mean_r_taker_fee"] = stats_of(row_frame(pos, yes_value, rule, side, worse, "taker")).get("mean_r")
        rows.append(s)
    return pd.DataFrame(rows)


def describe(pos: pd.DataFrame, yes_value: pd.Series, priced: pd.DataFrame) -> None:
    """Description beside the rows (PREREG_KM1 section 8): never rows, never carried into a look."""
    for rule in ("A_m05", "BX_m03"):
        p = row_frame(pos, yes_value, rule, None, False)
        if not len(p):
            continue
        print(f"\n--- {rule}: by city, year, run hour, price paid")
        for by in (p["city"], p["day"].dt.year, p["key"], pd.cut(p["cost"], [0, .1, .2, .35, .5, .65, .8, .9, 1])):
            g = pd.DataFrame({k: stats_of(x) for k, x in p.groupby(by, observed=True)}).T
            print(g[[c for c in ("n", "days", "mean_r", "t", "win", "avg_cost", "cents", "usd_total") if c in g]]
                  .astype(float).round(3).to_string())
        cov = (p["count"] * p["cost"])
        print("capacity: trade behind the entry covers our order at $1,000 a day:",
              round(float((cov >= p["usd"]).mean()), 3), "at $100 a day:", round(float((cov >= p["usd"] / 10).mean()), 3),
              "positions a day:", round(len(p) / p["day"].nunique(), 1))
    # does the model add to the price? first trade of each market in the window
    f = priced.drop_duplicates("ticker", keep="first").copy()
    f["y"] = f["ticker"].map(yes_value)
    f = f.dropna(subset=["y"])
    x = (f["q_yes"] - f["yes_price"]).to_numpy()
    yy = (f["y"] - f["yes_price"]).to_numpy()
    X = np.c_[np.ones(len(x)), x]
    beta = np.linalg.lstsq(X, yy, rcond=None)[0]
    u = yy - X @ beta
    bread = np.linalg.inv(X.T @ X)
    sc = pd.DataFrame(X * u[:, None]).groupby(f["day"].to_numpy()).sum().to_numpy()
    V = bread @ (sc.T @ sc) @ bread
    print(f"\n--- does the model add to the price? (result - price) = a + b x (model - price), {len(f)} markets, by day")
    print(f"a = {beta[0]:.4f} (t {beta[0] / np.sqrt(V[0, 0]):.2f}), b = {beta[1]:.3f} (t {beta[1] / np.sqrt(V[1, 1]):.2f});"
          f" b = 0 means the model adds nothing, b = 1 means the price adds nothing")
    print("Brier score: price", round(float(((f["y"] - f["yes_price"]) ** 2).mean()), 4),
          "model", round(float(((f["y"] - f["q_yes"]) ** 2).mean()), 4))
    # the tape's own taker return in the window
    p = np.where(priced["taker_yes"], priced["yes_price"], 1 - priced["yes_price"])
    y = priced["ticker"].map(yes_value).to_numpy()
    pay = np.where(priced["taker_yes"], y, 1 - y)
    ok = ~np.isnan(y) & (p > 0) & (p < 1)
    r = (pay - p - TAKER * p * (1 - p))[ok] / p[ok]
    w = priced["count"].to_numpy()[ok] * p[ok]
    _, _, tt = cluster_t(r, priced["day"].to_numpy()[ok])
    print(f"\n--- the tape's own takers in the window: {ok.sum()} trades, mean return per trade {r.mean():.4f} (t {tt:.2f}),"
          f" dollar-weighted {np.average(r, weights=w):.4f}")


def verdict(R: pd.DataFrame) -> str:
    r = R.set_index("id")
    a, a2, b, bt = r.loc["KM0001"], r.loc["KM0002"], r.loc["KM0009"], r.loc["KM0010"]

    def both(x):
        return (x["mean_r_A"] or 0) > 0 and (x["mean_r_B"] or 0) > 0
    lead_a = a["t"] >= 2 and both(a) and a2["mean_r"] > 0
    lead_b = b["t"] >= 2.5 and both(b) and b["mean_r_taker_fee"] > 0
    if lead_a or lead_b:
        return "LEAD (" + " and ".join(n for n, f in (("taker row 1", lead_a), ("resting row 9", lead_b)) if f) + ")"
    if bt["t"] >= 2.5 and both(bt):
        return "QUEUE-DEPENDENT (touch row 10 only; not a lead)"
    return "CLOSED"


def dry() -> None:
    """Null checks of the whole scorer. (1) outcomes drawn from each market's last traded price in the window:
    every row should lose about the fee or the spread. (2) outcomes drawn from the model's own probability:
    the taker rows should earn about their margin. Neither reads a real result."""
    pos = pd.read_parquet(WORK / "positions.parquet")
    t = pd.read_parquet(WORK / "priced.parquet")
    rng = np.random.default_rng(20261203)
    last = t.drop_duplicates("ticker", keep="last").set_index("ticker")
    for label, prob in (("drawn from the last traded price", last["yes_price"]), ("drawn from the model", last["q_yes"])):
        y = pd.Series((rng.random(len(prob)) < prob.to_numpy()).astype(float), index=prob.index)
        R = all_rows(pos, y)
        print(f"\nDRY RUN, outcomes {label} (not real results)")
        print(R[["id", "rule", "n", "days", "mean_r", "t", "avg_cost", "cents", "edge_at_entry", "mean_r_A",
                 "mean_r_B"]].round(4).to_string(index=False))


def score() -> None:
    pos = pd.read_parquet(WORK / "positions.parquet")
    priced = pd.read_parquet(WORK / "priced.parquet")
    y = load_outcomes(set(priced["ticker"]))
    R = all_rows(pos, y)
    OUT.mkdir(exist_ok=True)
    R.to_csv(OUT / "km1_rows.csv", index=False)
    pd.set_option("display.width", 250)
    print(R[["id", "name", "n", "days", "mean_r", "t", "t_city_month", "win", "avg_cost", "cents", "edge_at_entry",
             "usd_year", "usd_total", "dd", "sharpe", "mean_r_A", "t_A", "mean_r_B", "t_B"]].round(4).to_string(index=False))
    print(R[R["rule"].str.startswith("B")][["id", "mean_r", "mean_r_taker_fee"]].round(4).to_string(index=False))
    v = verdict(R)
    print("\nVERDICT (PREREG_KM1 section 9):", v, "| the loop's counted bar: t 4.14 at ledger N 1,422")
    describe(pos, y, priced)
    # agreement of the climate report read here with Kalshi's result (description)
    s = load_structure().merge(wd.load_cli(), on=["city", "day"], how="inner")
    s["y"] = s["ticker"].map(y)
    s = s.dropna(subset=["y"])
    s = s[(s["y"] == 0) | (s["y"] == 1)]
    mine = ((s["high"] >= s["lo"]) & (s["high"] <= s["hi"])).astype(float)
    print("\nclimate report read here agrees with Kalshi's result on", round(float((mine == s["y"]).mean()), 4),
          "of", len(s), "markets")
    write_registry(R, v)


def write_registry(R: pd.DataFrame, v: str) -> None:
    """Appends this lane's rows to the shared registry (other lanes' lines are left byte for byte)."""
    import csv
    import io
    reg = HERE.parent / "registry.csv"
    with open(reg, newline="") as fh:
        lines = [ln for ln in fh.read().splitlines(keepends=True) if not ln.startswith("KM")]
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    cols = lines[0].strip().split(",")

    def num(x, nd):
        return "" if x is None or pd.isna(x) else (str(int(round(x))) if nd == 0 else str(round(float(x), nd)))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    for _, r in R.iterrows():
        lead = r["id"] in ("KM0001", "KM0009")
        row = {"id": r["id"], "date": "2026-12-03", "prereg": "KM1", "name": r["name"],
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
