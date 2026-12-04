"""Forward paper test of the bond-fund trend sleeve MF1 (runs/profit/PREREG_MF1.md, row 13: R21, hold 30 / block 30, the 27
no-load funds, at NAV). The paper rules are runs/paper_p1/PREREG_PAPER_MF1.md, written before the first order.
PAPER ONLY: no order is ever sent, there is no broker code here. Logged apart from P and month-end Treasuries.

    python3 runs/paper_p1/paper_mf1.py              # download NAVs, write tomorrow's orders, add final days, report
    python3 runs/paper_p1/paper_mf1.py --no-fetch

The rule's parts are imported from `runs/profit/mf_trend.py` (fund_return, momentum, book, positions), not copied. What
is written here is what running it day by day needs:
  orders      the next trading day's buys and sells from the NAVs known tonight; positions and clocks come from the
              paper's own order log (STORE/<book>/orders.csv, only grows); one run a fill date, the first one wins
  estimate    income not yet paid: accrual funds get the recent daily rate for the days after their last posted
              distribution (signal and provisional figures only)
  ledger      STORE/<book>/mf1_daily.csv, only grows, NO estimate in it: a day is added once every fund's income for it is
              posted (or 45 days have passed), from the registered return and the order log's positions
  tracking    `mf_trend.positions` replayed on the final data against the order log
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "profit"))
import daily_data as DD  # noqa: E402
import mf_data as MD  # noqa: E402
import mf_trend as MT  # noqa: E402
import paper_p1 as PP  # noqa: E402

STORE = PP.STORE / "mf1"
NY = PP.NY
L, B = 21, 30
# Four books, each with its own order log and ledger (PREREG_PAPER_MF1.md, "The two books and their funds" and
# "The broker books").
# hold 30: the registered form, only on funds with no current redemption fee found and open to new investors.
# hold 90: the form the review asked to log alongside (the one with a tradable history); only the closed fund is out.
# Redemption fees as found by web search on 2026-12-03 (fund-data sites and a few filings; SEC EDGAR itself could not be
# read from the cloud). "fund": a source names this fund with no fee. "family": only the family's fee removal was found.
FEE_EVIDENCE = {
    "fund": ("VWEHX", "SPHIX", "FAGIX", "FHIFX", "NTHEX", "JAHYX", "MWHYX", "NHINX", "BUFHX", "PYHRX", "OSTIX", "FFRHX",
             "VWAHX", "ABHYX", "FTABX", "PREMX", "FNMIX", "PYEMX", "PRHYX"),
    "family": ("VWLTX", "VWITX", "PRTAX", "PRFHX", "FHIGX"),   # Vanguard muni table "None"; T. Rowe removed all 2019-04-01; Fidelity 2017
    "fee": ("NHFIX", "PAXHX"),                                 # 2% inside 30 days (2021 summary prospectus); 2% maximum (window not read)
    "unknown": ("USHYX",),                                     # its own class not shown anywhere read
}
NO_BUY = ("PRHYX",)                                  # closed to new investors (T. Rowe Price's own page, 2026-12-03)
FEE_OR_UNCONFIRMED = ("NHFIX", "PAXHX", "USHYX")     # 2% inside 30 days; 2% (window not read); own class not confirmed
VANGUARD = ("VWEHX", "VWAHX", "VWLTX", "VWITX")     # Vanguard's own funds among the registered 97 (one high-yield, three municipal)
SCHWAB_TABLE = HERE.parent / "profit" / "mf1_schwab_funds.csv"   # Schwab's public fund pages, read 2026-12-04
BAD_DATA = ("LBHYX",)                                # Yahoo's payouts about five times too large (review); a load fund, never in the 27
VARIANTS = {"h30": dict(H=30, drop=NO_BUY + FEE_OR_UNCONFIRMED + BAD_DATA, expect_yr=0.0332,
                        expect="the registered no-load row (27 funds): 3.32% a year over bills, monthly Sharpe 0.91 on the judged years, 1.20 on 2014-18"),
            "h90": dict(H=90, drop=NO_BUY + BAD_DATA, expect_yr=0.0526,
                        expect="the registered hold-90 row (all 97 funds; the no-load subset was not scored): 5.26% a year on the judged years, 2.83% on 2014-18"),
            # The two broker books (added 2026-12-04, PREREG_PAPER_MF1.md "The broker books"): what Mase can place.
            "schwab": dict(H=90, funds="schwab", expect_yr=0.0506, title="Schwab: hold 90 days, OneSource funds",
                           expect="the broker-fit row MF0025 (scored after the fact): 5.06% a year over bills, monthly Sharpe 1.19 on the judged years; 2.90% and 1.07 on 2014-18"),
            "vanguard": dict(H=30, funds=VANGUARD, expect_yr=0.0234, title="Vanguard Roth: hold 30 days, Vanguard's own funds",
                             expect="the broker-fit row MF0026 (scored after the fact): 2.34% a year over bills, monthly Sharpe 0.52 on the judged years (no more than holding the funds); 3.07% and 1.44 on 2014-18")}
YIELD_MIN, YIELD_MAX = 0.01, 0.12                    # data check: a fund's posted payouts of the last 12 months / NAV
EST_MAX_DAYS, FINAL_AFTER_DAYS, LATE_MAX_DAYS = 23, 45, 7
WAIT_UNTIL_HOUR = 8               # with over half the NAVs late, no orders are written until 08:00 on the fill day
CAPITAL_1K = 435331.0             # capital at which one day's honest risk is $1,000 (registered row 13); used for both books
GROUPS = ("HY", "LOAN", "MUNI", "EM")
ORDER_COLS = ["written_at", "decided_on", "fill_date", "sym", "action", "days_since_last_trade", "late_nav"]
RUN_COLS = ["written_at", "decided_on", "fill_date", "buys", "sells", "held_after", "late_navs", "funds_missing"]


# ---------------------------------------------------------------------------------------------------------------------
# data: the paper's own copy of the 27 funds
def fund_list() -> pd.DataFrame:
    f = MD.funds()
    return f[f["no_load"].astype(bool)]


def schwab_onesource() -> list:
    """The registered funds a small account can trade at Schwab with no load and no transaction fee: in Mutual Fund
    OneSource, no fund redemption fee shown, minimum $3,000 or less; less the closed fund, the bad payout series and the
    fund whose own fee is unclear. Same rule as `runs/profit/mf1_broker_fit.schwab_list` (tested equal)."""
    t = pd.read_csv(SCHWAB_TABLE, dtype=str).set_index("sym")
    ok = (t["onesource"] == "True") & (t["fund_redemption_fee"] == "0.00%") & (t["min_basic_usd"].astype(float) <= 3000)
    return [s for s in t.index[ok] if s not in NO_BUY + BAD_DATA + ("PAXHX",)]


def book_funds() -> dict:
    """The funds of each book: a book with its own `funds` takes them from all 97 registered funds ("schwab" = the
    OneSource list); the two original books are the no-load funds less their `drop` list."""
    uni, base = MD.funds(), fund_list()
    out = {}
    for name, v in VARIANTS.items():
        own = v.get("funds")
        out[name] = uni.loc[schwab_onesource() if own == "schwab" else list(own)] if own else base[~base.index.isin(v["drop"])]
    return out


def quote_nav(sym: str):
    """(date, NAV, distribution dated that day or 0) of Yahoo's quote of the fund, or None. Yahoo stamps the day's NAV on the quote the same evening
    (about 18:50 New York) but adds the day to the daily history only hours later, so the evening run reads both."""
    try:
        res = MD._get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=5d&interval=1d&events=div")["chart"]["result"][0]
        m = res["meta"]
        at = pd.Timestamp(m["regularMarketTime"], unit="s", tz="UTC").tz_convert(NY)
        px = float(m["regularMarketPrice"])
    except Exception:
        return None
    if not np.isfinite(px) or px <= 0 or at.hour < 16:                # a NAV is struck at the close: an earlier stamp is not one
        return None
    day = at.tz_localize(None).normalize()
    paid = 0.0
    for e in ((res.get("events") or {}).get("dividends") or {}).values():
        if pd.Timestamp(e["date"], unit="s", tz="UTC").tz_convert(NY).tz_localize(None).normalize() == day:
            paid += float(e["amount"])
    return day, px, paid


def download(store: Path, syms, now: pd.Timestamp | None = None) -> list:
    """The paper's own copy of each fund's daily history; when the history stops before the quote's date, the quote's
    NAV is added as that day's row (and logged in raw/_quotes.csv, so it can be compared with the history later)."""
    raw = store / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    today = (now if now is not None else pd.Timestamp.now(tz=NY)).tz_localize(None).normalize()
    days = PP.nyse_days(today - pd.Timedelta(days=10), today)
    failed, quotes = [], []
    for s in syms:
        try:
            r = MD._chart(s)
        except Exception:
            r = None
        if r is None or not len(r[1]):
            failed.append(s)
        else:
            df = r[1]
            q = quote_nav(s)
            if q is not None and q[0] in days and q[0] > df.index[-1] and q[0] == days[days > df.index[-1]][0]:
                row = {c: 0.0 for c in df.columns}
                row.update(close=q[1], adjclose=q[1], div=q[2])
                df = pd.concat([df, pd.DataFrame(row, index=pd.DatetimeIndex([q[0]], name=df.index.name))])
                quotes.append(dict(sym=s, date=q[0].date(), nav=q[1], div=q[2], read_at=pd.Timestamp.now(tz=NY).strftime("%Y-%m-%d %H:%M")))
            df.to_csv(raw / f"{s}.csv")
        time.sleep(MD.SLEEP)
    if quotes:
        PP._append(raw / "_quotes.csv", pd.DataFrame(quotes))
    return failed


def quote_check(store: Path, now: pd.Timestamp) -> str:
    """The quotes used so far against the daily history as it stands now (a line for the report)."""
    f = store / "raw" / "_quotes.csv"
    if not f.exists():
        return ""
    q = pd.read_csv(f, parse_dates=["date"]).drop_duplicates(["sym", "date"], keep="first")
    seen = differ = 0
    for s, g in q.groupby("sym"):
        if not (store / "raw" / f"{s}.csv").exists():
            continue
        h = pd.read_csv(store / "raw" / f"{s}.csv", index_col=0, parse_dates=True)["close"]
        g = g[g["read_at"].str[:10] < now.strftime("%Y-%m-%d")]       # a row read today may still be the quote itself
        both = g[g["date"].isin(h.index)]
        seen += len(both)
        differ += int((np.abs(h.reindex(both["date"]).to_numpy() - both["nav"].to_numpy()) > 0.006).sum())
    return (f"NAVs read from Yahoo's quote the same evening (the daily history is hours behind): {len(q)} so far, "
            f"{differ} of the {seen} checked against the later history differ by more than half a cent.\n")


def load(store: Path, syms) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(NAV, distributions) of every stored date: signal input; nothing before the first paper day is scored."""
    raw = {s: pd.read_csv(store / "raw" / f"{s}.csv", index_col=0, parse_dates=True) for s in syms}
    cal = pd.DatetimeIndex(sorted(set().union(*[set(r.index) for r in raw.values()])))
    nav = pd.concat({s: r["close"] for s, r in raw.items()}, axis=1).reindex(cal)
    div = pd.concat({s: r["div"] for s, r in raw.items()}, axis=1).reindex(cal).fillna(0.0)
    return nav, div


def bills() -> pd.Series:
    """The lane's bill rule, from the daily files the P1 run refreshed (falls back to the research copy)."""
    if (PP.STORE / "daily" / "_IRX.csv").exists():
        DD.RAW = PP.STORE / "daily"
    return (DD.closes((DD.CASH,))[DD.CASH] / 100.0 / 252.0).shift(1)


# ---------------------------------------------------------------------------------------------------------------------
# returns: final (posted income only) and live (with the estimate)
def estimate(nav: pd.Series, div: pd.Series, cal: pd.DatetimeIndex) -> pd.Series:
    """`div` plus one estimated distribution on the fund's last NAV date for the days since its last posted one:
    (median of the last 3 posted) / (median trading days between the last 4 dates) a day, at most EST_MAX_DAYS days.
    Drop funds and funds with fewer than 4 distributions are returned unchanged."""
    x = nav.dropna()
    posted = div[div > 0]
    if len(posted) < 4 or MT.fund_return(nav, div, cal)[1] == "drop":
        return div
    last, end = posted.index[-1], x.index[-1]
    k = int(((cal > last) & (cal <= end)).sum())
    if k == 0:
        return div
    where = np.searchsorted(cal, posted.index[-4:])
    rate = float(np.median(posted.iloc[-3:])) / float(np.median(np.diff(where)))
    out = div.copy()
    out.loc[end] = rate * min(k, EST_MAX_DAYS)
    return out


def frames(nav: pd.DataFrame, div: pd.DataFrame, t: pd.Timestamp) -> dict:
    """Final and live return frames on the calendar up to `t`. Live: a fund whose NAV of `t` is late (but no older
    than LATE_MAX_DAYS) stands at its last NAV; income since the last posted distribution is estimated."""
    cal = nav.index[(nav.index >= MT.START) & (nav.index <= t)]
    nav, div = nav.reindex(cal), div.reindex(cal).fillna(0.0)
    last = {s: nav[s].last_valid_index() for s in nav.columns}
    late = [s for s in nav.columns if last[s] is not None and last[s] < t and (t - last[s]).days <= LATE_MAX_DAYS]
    missing = [s for s in nav.columns if last[s] is None or (t - last[s]).days > LATE_MAX_DAYS]
    refused = []
    for s in nav.columns:                                             # the review's data check on the payouts
        if s not in missing:
            y = float(div[s][div.index > t - pd.Timedelta(days=365)].sum()) / float(nav.at[last[s], s])
            if not YIELD_MIN <= y <= YIELD_MAX:
                refused.append(s)
    missing += refused
    final, info = MT.returns_frame(nav, div)
    nav_live = nav.copy()
    for s in late:
        nav_live.loc[t, s] = nav.at[last[s], s]
    live = pd.concat({s: MT.fund_return(nav_live[s], estimate(nav_live[s], div[s], cal), cal)[0] for s in nav.columns}, axis=1)
    posted_to = {s: (div[s][div[s] > 0].index[-1] if (div[s] > 0).any() else None) for s in nav.columns}
    return dict(cal=cal, final=final, live=live, kind=info["kind"], late=late, missing=missing, refused=refused, last=last,
                posted_to=posted_to)


def final_days(fr: dict, t: pd.Timestamp) -> pd.DatetimeIndex:
    """Days whose return is final for every fund: its NAV of the day is in, and its income for the day is posted (a
    distribution on or after the day), or it is a drop fund, or FINAL_AFTER_DAYS calendar days have passed."""
    cal = fr["cal"]
    ok = np.ones(len(cal), dtype=bool)
    old = np.asarray((t - cal).days > FINAL_AFTER_DAYS)
    for s in fr["final"].columns:
        nav_in = np.asarray(cal <= fr["last"][s]) if fr["last"][s] is not None else np.zeros(len(cal), bool)
        paid = np.ones(len(cal), bool) if fr["kind"][s] == "drop" else (
            np.asarray(cal <= fr["posted_to"][s]) if fr["posted_to"][s] is not None else np.zeros(len(cal), bool))
        ok &= old | (nav_in & paid)
    return cal[ok]


# ---------------------------------------------------------------------------------------------------------------------
# the order log and the state it implies
def read_orders(store: Path) -> pd.DataFrame:
    p = store / "orders.csv"
    if not p.exists():
        return pd.DataFrame(columns=ORDER_COLS)
    return pd.read_csv(p, parse_dates=["decided_on", "fill_date"])


def read_runs(store: Path) -> pd.DataFrame:
    p = store / "runs.csv"
    if not p.exists():
        return pd.DataFrame(columns=RUN_COLS)
    return pd.read_csv(p, parse_dates=["decided_on", "fill_date"])


def state(orders: pd.DataFrame, syms) -> dict:
    """Per fund: long?, the fill date of its last purchase and of its last sale."""
    st = {s: dict(long=False, buy=None, sale=None) for s in syms}
    for _, o in orders.sort_values("fill_date", kind="stable").iterrows():
        if o["action"] == "BUY":
            st[o["sym"]].update(long=True, buy=o["fill_date"])
        else:
            st[o["sym"]].update(long=False, sale=o["fill_date"])
    return st


def check_broker_rules(orders: pd.DataFrame, H: int = 30) -> dict:
    """Raises if a sale is H days or less after its purchase (H 30: a Fidelity round trip) or a purchase is 30 days or
    less after a sale (Vanguard's and T. Rowe Price's block), or a fund is bought twice / sold while flat. Returns counts."""
    held, n_sales, in60, in90 = [], 0, 0, 0
    for s, g in orders.sort_values("fill_date", kind="stable").groupby("sym"):
        long, buy, sale = False, None, None
        for _, o in g.iterrows():
            if o["action"] == "BUY":
                if long or (sale is not None and (o["fill_date"] - sale).days <= B):
                    raise RuntimeError(f"order log breaks the re-purchase rule: {s} {o['fill_date'].date()}")
                long, buy = True, o["fill_date"]
            else:
                if not long or (o["fill_date"] - buy).days <= H:
                    raise RuntimeError(f"order log breaks the holding rule: {s} {o['fill_date'].date()}")
                d = (o["fill_date"] - buy).days
                held.append(d)
                n_sales, in60, in90 = n_sales + 1, in60 + (d <= 60), in90 + (d <= 90)
                long, sale = False, o["fill_date"]
    return dict(sales=n_sales, inside_60=in60, inside_90=in90, median_days_held=int(np.median(held)) if held else None)


def positions_from(orders: pd.DataFrame, cal: pd.DatetimeIndex, syms) -> pd.DataFrame:
    """Holding after the fill at NAV(d), per fund, on `cal`, from the order log."""
    pos = pd.DataFrame(0.0, index=cal, columns=list(syms))
    for _, o in orders.sort_values("fill_date", kind="stable").iterrows():
        pos.loc[pos.index >= o["fill_date"], o["sym"]] = 1.0 if o["action"] == "BUY" else 0.0
    return pos


def next_fill_date(now: pd.Timestamp) -> pd.Timestamp:
    """The first trading day whose 16:00 New York is still ahead of `now`."""
    d0 = now.tz_localize(None).normalize()
    for d in PP.nyse_days(d0, d0 + pd.Timedelta(days=10)):
        if now < d.tz_localize(NY) + pd.Timedelta(hours=16):
            return d
    raise RuntimeError("no trading day found")


def decide(fr: dict, rf: pd.Series, st: dict, fill: pd.Timestamp, H: int = 30) -> list:
    """The orders for `fill` from the live returns up to the last calendar day (PREREG_MF1.md: signal of t-1, hold
    more than H days, no re-purchase for B days). A fund with no recent NAV gets no order."""
    cal = fr["cal"]
    rfc = rf.reindex(cal).ffill().fillna(0.0)
    mom = MT.momentum(fr["live"], rfc, L).iloc[-1]
    n_ret = fr["live"].notna().sum()
    out = []
    for s in fr["live"].columns:
        if s in fr["missing"]:
            continue
        want, z = bool(mom[s] > 0), st[s]
        if not z["long"] and want and n_ret[s] >= MT.LIVE_DAYS and (z["sale"] is None or (fill - z["sale"]).days > B):
            out.append(dict(sym=s, action="BUY", days_since_last_trade=(fill - z["sale"]).days if z["sale"] is not None else ""))
        elif z["long"] and not want and (fill - z["buy"]).days > H:
            out.append(dict(sym=s, action="SELL", days_since_last_trade=(fill - z["buy"]).days))
    return out


def write_orders(store: Path, fr: dict, rf: pd.Series, now: pd.Timestamp, H: int = 30) -> dict | None:
    """Tomorrow's orders, once per fill date (the first run wins). Returns the run row, None if already written, or
    {"waiting": True} when over half the day's NAVs are still missing the evening before."""
    fill = next_fill_date(now)
    runs = read_runs(store)
    if len(runs) and (runs["fill_date"] == fill).any():
        return None
    t = fr["cal"][-1]
    if t >= fill:
        raise RuntimeError("a NAV dated on or after the fill date is in the data: the order would look ahead")
    if 2 * len(fr["late"]) > fr["live"].shape[1] and now < fill.tz_localize(NY) + pd.Timedelta(hours=WAIT_UNTIL_HOUR):
        return dict(waiting=True, late_navs=len(fr["late"]))          # tonight's NAVs are not out yet: run again later
    orders = read_orders(store)
    new = decide(fr, rf, state(orders, fr["live"].columns), fill, H)
    stamp = now.strftime("%Y-%m-%d %H:%M")
    rows = pd.DataFrame([dict(written_at=stamp, decided_on=t.date(), fill_date=fill.date(), late_nav=o["sym"] in fr["late"], **o)
                         for o in new], columns=ORDER_COLS)
    if len(rows):
        both = pd.concat([orders, rows.assign(decided_on=pd.to_datetime(rows["decided_on"]), fill_date=pd.to_datetime(rows["fill_date"]))])
        check_broker_rules(both, H)
        PP._append(store / "orders.csv", rows)
    held = sum(z["long"] for z in state(read_orders(store), fr["live"].columns).values())
    run = dict(written_at=stamp, decided_on=t.date(), fill_date=fill.date(), buys=int((rows["action"] == "BUY").sum()),
               sells=int((rows["action"] == "SELL").sum()), held_after=held, late_navs=len(fr["late"]),
               funds_missing=len(fr["missing"]))
    PP._append(store / "runs.csv", pd.DataFrame([run], columns=RUN_COLS))
    return run


# ---------------------------------------------------------------------------------------------------------------------
# the ledger (final days only), the provisional days and the tracking check
def book(orders: pd.DataFrame, ret: pd.DataFrame, rf: pd.Series, funds: pd.DataFrame) -> pd.DataFrame:
    """`mf_trend.book` of the order log's positions: group and basket excess return of every calendar day, and the
    number of funds held into it."""
    cal = ret.index
    exc = ret.sub(rf.reindex(cal).ffill().fillna(0.0), axis=0)
    pos = positions_from(orders, cal, ret.columns)
    groups = {g: [s for s in ret.columns if funds.loc[s, "group"] == g] for g in GROUPS}
    out = MT.book(pos, MT.live(ret), exc, groups)
    out["held"] = pos.shift(1).fillna(0).sum(axis=1)
    return out


def add_days(store: Path, fr: dict, rf: pd.Series, funds: pd.DataFrame, now: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Append the final days to STORE/mf1_daily.csv (only grows; no estimate). Returns (ledger, provisional days)."""
    orders, runs = read_orders(store), read_runs(store)
    path = store / "mf1_daily.csv"
    old = pd.read_csv(path, parse_dates=["date"]) if path.exists() else pd.DataFrame(columns=["date"])
    if not len(runs):
        return old, pd.DataFrame()
    first = runs["fill_date"].min()                                   # the first fill; the day after it is the first that earns
    t = fr["cal"][-1]
    fin = final_days(fr, t)
    earn = fr["cal"][fr["cal"] > first]
    bk = book(orders, fr["final"], rf, funds)
    done = set(pd.DatetimeIndex(old["date"]))
    last_done = max(done) if done else first
    rows = []
    for d in earn:
        if d in done or d <= last_done:
            continue
        if d not in fin:
            break                                                     # days are added in order, none skipped
        rows.append(dict(date=d, **{g: bk.at[d, g] for g in GROUPS}, ALL=bk.at[d, "ALL"], held=int(bk.at[d, "held"]),
                         usd=bk.at[d, "ALL"] * CAPITAL_1K, added=now.strftime("%Y-%m-%d %H:%M")))
    PP._append(path, pd.DataFrame(rows))
    led = pd.read_csv(path, parse_dates=["date"]) if path.exists() else old
    after = max(set(pd.DatetimeIndex(led["date"]))) if len(led) else first
    prov = book(orders, fr["live"], rf, funds)
    prov = prov[(prov.index > after) & (prov.index > first)]
    return led, prov


def tracking(store: Path, fr: dict, rf: pd.Series, H: int = 30) -> dict:
    """`mf_trend.positions` replayed from the first fill day on the final data, against the order log, on the fill
    days whose signal inputs are final."""
    orders, runs = read_orders(store), read_runs(store)
    if not len(runs):
        return dict(fund_days=0, differ=0)
    first, cal = runs["fill_date"].min(), fr["cal"]
    ext = cal.append(PP.nyse_days(cal[-1] + pd.Timedelta(days=1), cal[-1] + pd.Timedelta(days=7))[:1])   # the forced-flat row
    ret = fr["final"].reindex(ext)
    want = MT.wants(ret, rf.reindex(ext).ffill().fillna(0.0), L)
    pos, _ = MT.positions(want, MT.live(ret), ((str(first.date()), "2100-01-01"),), H, B)
    mine = positions_from(orders, ext, ret.columns)
    fin = final_days(fr, cal[-1])
    ok = [d for d in cal[cal >= first] if cal[cal < d][-1] in fin]      # the signal of d reads returns to d-1
    diff = int((pos.loc[ok] != mine.loc[ok]).to_numpy().sum()) if ok else 0
    return dict(fund_days=len(ok) * ret.shape[1], differ=diff)


# ---------------------------------------------------------------------------------------------------------------------
def report(store: Path, led: pd.DataFrame, prov: pd.DataFrame, run: dict | None, track: dict, funds: pd.DataFrame,
           fr: dict | None = None, H: int = 30, expect_yr: float = 0.0332, expect: str = "", title: str = "") -> str:
    n_f = len(funds)
    out = ["", f"### {title or f'Hold {H} days'} ({n_f} funds)", ""]
    orders, runs = read_orders(store), read_runs(store)
    if run and run.get("waiting"):
        out.append(f"TONIGHT'S NAVS ARE NOT OUT YET ({run['late_navs']} of {n_f} late): no orders written. Run again later "
                   f"this evening; after 08:00 on the fill day the run decides on what is known.\n")
    if not len(runs):
        return "\n".join(out + ["No orders written yet."]) + "\n"
    last = runs.iloc[-1]
    st = state(orders, funds.index)
    by = {g: sum(st[s]["long"] for s in funds.index if funds.loc[s, "group"] == g) for g in GROUPS}
    out.append(f"Last orders: written {last['written_at']} New York from NAVs to {pd.Timestamp(last['decided_on']).date()}, "
               f"filled at the NAV of {pd.Timestamp(last['fill_date']).date()}: {int(last['buys'])} buy(s), {int(last['sells'])} sale(s). "
               f"Held after them: {sum(by.values())} of {n_f} ({', '.join(f'{g} {n}' for g, n in by.items())}). "
               f"Late NAVs at that run: {int(last['late_navs'])}." + ("" if run and not run.get("waiting") else " (This run wrote no new orders.)"))
    n = len(led)
    if n:
        tot = led["ALL"].sum()
        out.append(f"Final ledger: {n} day(s) to {led['date'].iloc[-1].date()}, {tot * 100:+.2f}% over bills on unlevered capital "
                   f"(${led['usd'].sum():,.0f} at the honest $1k-a-day size, $435k of capital). Expected over the same days at "
                   f"{expect_yr * 100:.2f}% a year: {expect_yr / 252 * n * 100:+.2f}%.")
    else:
        out.append("Final ledger: no day yet. A day is added once every fund's dividend for it is posted (up to about a month later).")
    if len(prov):
        out.append(f"Provisional since then (income estimated, will be replaced): {len(prov)} day(s) to {prov.index[-1].date()}, "
                   f"{prov['ALL'].sum() * 100:+.2f}% over bills.")
    c = check_broker_rules(orders, H)
    out.append(f"Orders so far: {int((orders['action'] == 'BUY').sum())} buys, {c['sales']} sales ({c['inside_60']} inside 60 days, "
               f"{c['inside_90']} inside 90 days of the purchase); every sale more than {H} days after its purchase and every "
               f"re-purchase more than 30 days after a sale (checked each run). Evening runs: {len(runs)}.")
    if track["fund_days"]:
        out.append(f"Tracking: the registered rule replayed on the final data differs from the order log on {track['differ']} "
                   f"of {track['fund_days']} fund-days.")
    if fr and fr["refused"]:
        out.append(f"Refused by the data check tonight (payouts of the last 12 months outside 1% to 12% of NAV): {', '.join(fr['refused'])}.")
    if expect:
        out.append(f"Measured against {expect}.")
    return "\n".join(out) + "\n"


def evening(store: Path, nav: pd.DataFrame, div: pd.DataFrame, rf: pd.Series, funds: pd.DataFrame, now: pd.Timestamp,
            H: int = 30, expect_yr: float = 0.0332, expect: str = "", title: str = "") -> str:
    """One evening's work for one book from the NAVs and distributions known at `now`: orders, final days, report."""
    store.mkdir(parents=True, exist_ok=True)
    today = now.tz_localize(None).normalize()
    nav, div = nav.loc[nav.index <= today, list(funds.index)], div.loc[div.index <= today, list(funds.index)]
    closed = [d for d in PP.nyse_days(today - pd.Timedelta(days=10), today) if now >= d.tz_localize(NY) + pd.Timedelta(hours=16)]
    t = max(nav.index[-1], closed[-1])                               # the day whose NAV should be out tonight
    if t not in nav.index:                                           # no fund has it yet: every fund is late
        nav = nav.reindex(nav.index.append(pd.DatetimeIndex([t])))
        div = div.reindex(nav.index).fillna(0.0)
    fr = frames(nav, div, t)
    run = write_orders(store, fr, rf, now, H)
    led, prov = add_days(store, fr, rf, funds, now)
    return report(store, led, prov, run, tracking(store, fr, rf, H), funds, fr, H, expect_yr, expect, title)


def run_all(store: Path, now: pd.Timestamp, fetch: bool = True) -> str:
    books = book_funds()
    syms = sorted(set().union(*[set(b.index) for b in books.values()]) | set(fund_list().index))
    store.mkdir(parents=True, exist_ok=True)
    failed = download(store, syms, now) if fetch else []
    nav, div = load(store, syms)
    rf = bills()
    text = "\n## Bond-fund trend (funds bought and sold at NAV), four books logged apart from P\n"
    for name, v in VARIANTS.items():
        text += evening(store / name, nav, div, rf, books[name], now, v["H"], v["expect_yr"], v["expect"], v.get("title", ""))
    text += ("\nDaily figures of this sleeve are smoothed by stale NAVs; judge it by months. Survivors-only fund list; the "
             "redemption fees were read from fund-data sites and a few filings, not from each prospectus; fund minimums and "
             "a fund refusing a frequent trader are not modelled. The loan group is one fund (FFRHX) in the two no-load books "
             "and 14 funds in the Schwab book; the Vanguard book holds one high-yield and three municipal funds only. The two "
             "broker books are measured against rows scored after the fact, on years already seen.\n")
    text += quote_check(store, now)
    if failed:
        text += f"Download failed tonight for: {', '.join(failed)} (their stored NAVs were used).\n"
    (store / "report_mf1.md").write_text(text)
    return text


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--store", default=str(STORE))
    a = ap.parse_args()
    print(run_all(Path(a.store), pd.Timestamp.now(tz=NY), fetch=not a.no_fetch))


if __name__ == "__main__":
    main()
