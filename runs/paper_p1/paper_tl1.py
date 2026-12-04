"""Forward paper record of TL1, the tax-loss rebound in municipal closed-end funds (runs/profit/PREREG_TL1.md, row 3;
paper rules in PREREG_PAPER_TL1.md, written before this code). ONE event: the January of 2027. PAPER ONLY: no order is
ever sent, there is no broker code here. A separate book: not part of P.

    python3 runs/paper_p1/paper_tl1.py             # refresh the funds (inside the window), form / score, print the report
    python3 runs/paper_p1/paper_tl1.py --no-fetch

The rule is imported, not copied (`tl_rules.signal_table`, `thirds`, `basket_daily`, `cost`, `total`):
  basket   formed once from the closes to s = 2026-12-30: LOSERS = the third of the eligible municipal funds with the
           lowest price change of the year (STORE/basket.csv, written once with the time)
  trade    bought at the close of T = 2026-12-31 in equal dollars, sold at the close of E = 2027-01-29
  costs    as written: 30 bp a side (60 bp for a fund under $1 million a day), one buy and one sell
  record   STORE/tl1_daily.csv, only grows: one row a hold day; STORE/event.csv at the exit, written once
"""
from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "profit"))
sys.path.insert(0, str(HERE))
import cef_data as CD  # noqa: E402
import daily_data as DD  # noqa: E402
import paper_p1 as PP  # noqa: E402
import tl_rules as TL  # noqa: E402

STORE = PP.STORE / "tl1"
NY = PP.NY
YEAR = 2027                                        # the event: the January of 2027
FETCH_FROM = pd.Timestamp("2026-12-21")            # the fund files are refreshed from here until the event is closed
DROP_AFTER = pd.Timestamp("2027-01-05")            # no basket by this evening: the event is dropped
USD = 10_000.0
SEEN = ("the lane's judged row on 21 seen Januaries (survivors only): 2.80% a January after costs, standard deviation "
        "5.79%, 17 of 21 positive, worst -6.95%, +$280 a year per $10,000; losers beat winners in 19 of 21. NOT CONFIRMED "
        "by the lane's written rule")


def days() -> dict:
    """Y0, s, T, E of the event from the exchange calendar."""
    cal = PP.nyse_days(pd.Timestamp(f"{YEAR - 2}-12-01"), pd.Timestamp(f"{YEAR}-02-10"))
    return TL.event_days(cal, YEAR)


# ---------------------------------------------------------------------------------------------------------------------
# data: the paper's own copy of the municipal funds' files
def muni_funds() -> pd.DataFrame:
    f = pd.read_csv(CD.FUNDS)
    return f[[TL.is_muni(n) for n in f["px_name"]]].reset_index(drop=True)


def use_store(store: Path) -> None:
    """Point the lane's loader at the paper's copy (seeded once from the research files, municipal funds only)."""
    raw = store / "raw"
    if not (store / "funds.csv").exists():
        funds = muni_funds()
        for kind, src in (("px", CD.RAW_PX), ("nav", CD.RAW_NAV)):
            (raw / kind).mkdir(parents=True, exist_ok=True)
            for t in funds["ticker"]:
                shutil.copy(src / f"{t}.csv", raw / kind / f"{t}.csv")
        funds.to_csv(store / "funds.csv", index=False)
    CD.FUNDS, CD.RAW_PX, CD.RAW_NAV = store / "funds.csv", raw / "px", raw / "nav"
    if (PP.STORE / "daily" / "SPY.csv").exists():
        DD.RAW = PP.STORE / "daily"                                   # the exchange calendar and the bills, refreshed by P's run


def refresh(store: Path) -> list:
    """Download every fund's price and NAV file again. Returns the tickers whose price download failed."""
    failed = []
    for t, c in pd.read_csv(store / "funds.csv")[["ticker", "nav_symbol"]].itertuples(index=False):
        for sym, kind in ((t, "px"), (c, "nav")):
            try:
                got = CD._chart(sym)
            except Exception:
                got = None
            if got is not None and len(got[1]):
                got[1].to_csv(store / "raw" / kind / f"{t}.csv")
            elif kind == "px":
                failed.append(t)
            time.sleep(CD.SLEEP)
    return failed


def load() -> dict:
    """The lane's inputs (as `portfolio_tl1.load`, without its seal on dates: only the event's own days are scored)."""
    p = CD.panel()
    inp = CD.inputs(p)
    cal = inp["close"].index
    adj = p["px_adj"].mask(CD.bad_print(p["px"] * CD.future_split_factor(p["split"]))).ffill()
    navl = (1 + inp["nav_tr"].fillna(0.0)).cumprod().where(inp["nav"].ffill().notna())
    rf = (DD.closes((DD.CASH,))[DD.CASH] / 100.0 / 252.0).shift(1).reindex(cal).ffill()
    return dict(inp=inp, adj=adj, navl=navl, rf=rf)


# ---------------------------------------------------------------------------------------------------------------------
# the basket, the record, the event
def read_basket(store: Path) -> pd.DataFrame:
    f = store / "basket.csv"
    return pd.read_csv(f) if f.exists() else pd.DataFrame()


def form(store: Path, inp: dict, ev: dict, now: pd.Timestamp) -> pd.DataFrame:
    """Write the basket once, from the closes to s, after s's close. Uses nothing dated after s."""
    old = read_basket(store)
    s = ev["s"]
    if len(old) or now < s.tz_localize(NY) + pd.Timedelta(hours=16, minutes=10) or s not in inp["close"].index:
        return old
    if now.tz_localize(None).normalize() > DROP_AFTER or inp["close"].loc[s].notna().sum() == 0:
        return old
    t = TL.signal_table(inp, s, ev["Y0"])
    if len(t) < TL.MIN_FUNDS:
        return old
    losers, winners = TL.thirds(t)
    t = t.assign(group="middle")
    t.loc[losers, "group"], t.loc[winners, "group"] = "LOSERS", "WINNERS"
    out = t.rename_axis("ticker").reset_index()
    out["side_bp"] = out.pop("side") * 1e4
    out["written_at"] = now.strftime("%Y-%m-%d %H:%M")
    out["late"] = now.tz_localize(None).normalize() > s
    out.to_csv(store / "basket.csv", index=False)
    return out


def groups(basket: pd.DataFrame) -> dict:
    return {"LOSERS": list(basket.loc[basket["group"] == "LOSERS", "ticker"]),
            "WINNERS": list(basket.loc[basket["group"] == "WINNERS", "ticker"]), "ALL": list(basket["ticker"])}


def side(basket: pd.DataFrame, names: list) -> float:
    """`tl_rules.cost`: one side as a fraction of the basket."""
    return TL.cost(basket.set_index("ticker").assign(side=lambda x: x["side_bp"] / 1e4), names)


def add_days(store: Path, basket: pd.DataFrame, d: dict, ev: dict, now: pd.Timestamp) -> pd.DataFrame:
    """Append the hold days whose close is in: the losers' return, bills, net (one side of costs on the first day and
    one on the last), and ALL and WINNERS before costs as description."""
    path = store / "tl1_daily.csv"
    old = pd.read_csv(path, parse_dates=["date"]) if path.exists() else pd.DataFrame(columns=["date"])
    if not len(basket):
        return old
    T, E = ev["T"], ev["E"]
    g = groups(basket)
    b = {k: TL.basket_daily(d["adj"], v, T, E) for k, v in g.items()}
    cl = side(basket, g["LOSERS"])
    today = now.tz_localize(None).normalize()
    rows = []
    for day, r in b["LOSERS"].items():
        if day in set(old["date"]) or day > today or (day == today and now < day.tz_localize(NY) + pd.Timedelta(hours=16, minutes=10)):
            continue
        if not np.isfinite(d["adj"].loc[day, g["LOSERS"]]).any() or d["inp"]["close"].loc[day].notna().sum() == 0:
            continue                                                 # the day's closes are not stored yet
        cost = cl * ((day == b["LOSERS"].index[0]) + (day == E))
        rf = float(d["rf"].get(day, 0.0))
        rows.append(dict(date=day.date(), losers=r, bills=rf, cost=cost, net=r - rf - cost, all=b["ALL"].get(day, np.nan),
                         winners=b["WINNERS"].get(day, np.nan), added=now.strftime("%Y-%m-%d %H:%M")))
    if rows and len(old) and pd.Timestamp(rows[0]["date"]) <= old["date"].max():
        raise RuntimeError("a day before the last TL1 day would be added: the record only grows")
    PP._append(path, pd.DataFrame(rows))
    return pd.read_csv(path, parse_dates=["date"]) if path.exists() else old


def close_event(store: Path, basket: pd.DataFrame, led: pd.DataFrame, d: dict, ev: dict, now: pd.Timestamp) -> pd.DataFrame:
    """At the exit, once: the lane's formula for row 3 (total return T to E, less the hold's bills, less two sides),
    with ALL, WINNERS and the losers' discount capture as description."""
    path = store / "event.csv"
    if path.exists():
        return pd.read_csv(path)
    if not len(led) or led["date"].max() < ev["E"]:
        return pd.DataFrame()
    T, E = ev["T"], ev["E"]
    g = groups(basket)
    tot = {k: TL.total(TL.basket_daily(d["adj"], v, T, E)) for k, v in g.items()}
    rfs = float(d["rf"].loc[T:E].iloc[1:].sum())
    cl = side(basket, g["LOSERS"])
    row = dict(Y=YEAR, T=T.date(), E=E.date(), eligible=len(g["ALL"]), basket=len(g["LOSERS"]), cost_side_bp=cl * 1e4,
               net=tot["LOSERS"] - rfs - 2 * cl, net_2x_costs=tot["LOSERS"] - rfs - 4 * cl, gross=tot["LOSERS"], bills=rfs,
               all_gross=tot["ALL"], winners_gross=tot["WINNERS"], usd_per_10k=(tot["LOSERS"] - rfs - 2 * cl) * USD)
    ln = TL.with_nav(d["inp"], g["LOSERS"], T, E)
    if len(ln) >= TL.MIN_NAV:
        cn = side(basket, ln)
        row.update(nav_funds=len(ln), discount_capture=TL.total(TL.basket_daily(d["adj"], ln, T, E))
                   - TL.total(TL.basket_daily(d["navl"], ln, T, E)) - 2 * cn)
    row["written_at"] = now.strftime("%Y-%m-%d %H:%M")
    pd.DataFrame([row]).to_csv(path, index=False)
    return pd.read_csv(path)


def report(ev: dict, basket: pd.DataFrame, led: pd.DataFrame, event: pd.DataFrame, now: pd.Timestamp, note: str = "") -> str:
    out = ["", "## Tax-loss rebound in municipal closed-end funds (TL1), one event, a separate book, not part of P", ""]
    when = f"the basket is formed on {ev['s'].date()}, bought at the close of {ev['T'].date()} and sold at the close of {ev['E'].date()}"
    if not len(basket):
        dropped = now.tz_localize(None).normalize() > DROP_AFTER
        out.append(("NO EVENT: no basket was formed in time (fewer than 15 eligible funds, or the runs were missed). "
                    if dropped else "Waiting: ") + f"{when}; costs 30 bp a side (60 bp for a thin fund). " + note)
        return "\n".join(out) + "\n"
    g = groups(basket)
    lo = basket[basket["group"] == "LOSERS"]
    out.append(f"Basket written {basket['written_at'].iloc[0]} New York" + (" (LATE, from the same closes)" if basket["late"].iloc[0] else "")
               + f": {len(g['LOSERS'])} losers of {len(g['ALL'])} eligible funds ({', '.join(g['LOSERS'])}); their price change "
               f"of the year, median {lo['G'].median() * 100:+.1f}% against {basket['G'].median() * 100:+.1f}% for all; cost a side "
               f"{lo['side_bp'].mean():.0f} bp. Bought at the close of {ev['T'].date()}, sold at the close of {ev['E'].date()}.")
    if len(led):
        net, n = (1 + led["net"]).prod() - 1, len(led)
        out.append(f"Record: {n} day(s) to {led['date'].iloc[-1].date()}: the losers {net * 100:+.2f}% over bills after the costs "
                   f"booked so far (${net * USD:+,.0f} per $10,000); before costs the losers {((1 + led['losers']).prod() - 1) * 100:+.2f}%, "
                   f"every eligible fund {((1 + led['all']).prod() - 1) * 100:+.2f}%, the winners {((1 + led['winners']).prod() - 1) * 100:+.2f}%.")
    else:
        out.append("Record: no day yet (the first is the trading day after the purchase).")
    if len(event):
        e = event.iloc[0]
        out.append(f"EVENT CLOSED: {e['net'] * 100:+.2f}% over bills after two sides of costs (${e['usd_per_10k']:+,.0f} per $10,000; "
                   f"{e['net_2x_costs'] * 100:+.2f}% at twice the costs); losers minus winners before costs "
                   f"{(e['gross'] - e['winners_gross']) * 100:+.2f} points"
                   + (f"; rebound against the funds' own NAVs after costs {e['discount_capture'] * 100:+.2f}% ({int(e['nav_funds'])} funds)."
                      if "discount_capture" in event and pd.notna(e.get("discount_capture")) else "."))
    out.append(f"Compare with {SEEN}. One January cannot confirm or refute it; this is the first event with no survivorship in it. " + note)
    return "\n".join(out) + "\n"


def run_all(store: Path, now: pd.Timestamp, fetch: bool = True) -> str:
    ev = days()
    today = now.tz_localize(None).normalize()
    store.mkdir(parents=True, exist_ok=True)
    closed = (store / "event.csv").exists()
    if today < FETCH_FROM and not (store / "funds.csv").exists():
        text = report(ev, pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), now, f"The fund files are refreshed from {FETCH_FROM.date()}.")
        (store / "report_tl1.md").write_text(text)
        return text
    use_store(store)
    note, failed = "", []
    if fetch and not closed and today >= FETCH_FROM:
        failed = refresh(store)
        note = (f"Download failed tonight for {len(failed)} fund(s) ({', '.join(failed)}): nothing was formed or added; "
                f"the next run does it from the same closes.") if failed else ""
    d = load()
    if failed:                                                       # a partial refresh must not form or score anything
        basket, path = read_basket(store), store / "tl1_daily.csv"
        led = pd.read_csv(path, parse_dates=["date"]) if path.exists() else pd.DataFrame(columns=["date"])
        event = pd.read_csv(store / "event.csv") if closed else pd.DataFrame()
    else:
        basket = form(store, d["inp"], ev, now)
        led = add_days(store, basket, d, ev, now)
        event = close_event(store, basket, led, d, ev, now)
    text = report(ev, basket, led, event, now, note)
    (store / "report_tl1.md").write_text(text)
    return text


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--store", default=str(STORE))
    a = ap.parse_args()
    print(run_all(Path(a.store), pd.Timestamp.now(tz=NY), fetch=not a.no_fetch))


if __name__ == "__main__":
    main()
