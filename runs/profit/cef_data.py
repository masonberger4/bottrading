"""Profit lane, closed-end funds (PREREG_CEF.md): free daily prices and net asset values (NAV), and THE LOADER.

Source (free; standing rule 4): Yahoo's public chart endpoint. A US closed-end fund with ticker ABC has its daily NAV
under the fund-symbol XABCX. The fund list is found by asking Yahoo for X<ticker>X for every listed ticker of the
Nasdaq screener file (all US exchanges) and keeping a pair only when the two names match.

    python3 runs/profit/cef_data.py listed      # the screener file of listed tickers (one call)
    python3 runs/profit/cef_data.py probe       # find the NAV symbols, save the raw NAV files (resumable)
    python3 runs/profit/cef_data.py rescue      # second pass over name mismatches (renamed funds), by co-movement
    python3 runs/profit/cef_data.py prices      # the price files again, with each day's distribution and split
    python3 runs/profit/cef_data.py check       # counts and dates only; no price, NAV or discount is printed

LIMIT, stated wherever a result of this data is shown: the list is the funds LISTED TODAY. A fund that was merged,
liquidated or turned into an open-end fund before today is missing (Yahoo drops dead tickers).

Periods (the lane's seal): CHOOSE first bar..2013-12-31 and 2019-01-01..2022-12-31; SEALED 2014-18 and 2023 on.
The raw files hold every year. Rules that keep the seal (as in daily_data.py):
  * only `_raw` reads a raw file; nothing but this module names the raw folder;
  * `panel()` returns prices, NAVs and volumes of every date AS SIGNAL INPUT ONLY (a discount of a sealed date may set
    a position for a CHOOSE date; no number dated in a sealed year is printed, saved or scored);
  * `returns()` returns daily total returns of CHOOSE dates only and ends with `daily_data.guard`.
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daily_data as dd                                                    # noqa: E402

ROOT = Path("/mnt/project-files/mentorship/data/cef")
RAW_NAV, RAW_PX = ROOT / "raw" / "nav", ROOT / "raw" / "px"
LISTED, FUNDS, MISSES = ROOT / "listed.json", ROOT / "funds.csv", ROOT / "probe_log.csv"
SCREENER = "https://api.nasdaq.com/api/screener/stocks?tableonly=true&limit=25&offset=0&download=true"
FUNDLIKE = re.compile(r"fund|trust|income|municipal|opportunit|term|credit|yield|total return|portfolio|equity", re.I)
STOP = {"inc", "the", "of", "common", "stock", "shares", "beneficial", "interest", "fund", "trust", "co", "corp",
        "corporation", "company", "llc", "ltd", "and"}
SLEEP = 0.35


def _get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def _chart(sym: str):
    """Yahoo's full daily history of one symbol: (meta, frame) or None when Yahoo has no such symbol."""
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(sym)}"
           "?period1=0&period2=4102444800&interval=1d&events=div%2Csplits")
    for k in range(5):
        try:
            res = _get(url)["chart"]["result"][0]
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if k == 4:
                raise
            time.sleep(5 * 2 ** k)                                         # rate limit: back off
        except Exception:
            if k == 4:
                raise
            time.sleep(2 ** (k + 1))
    if not res.get("timestamp"):
        return None
    ts = (pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert("America/New_York")
          .normalize().tz_localize(None))
    q = res["indicators"]["quote"][0]
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose")
    df = pd.DataFrame({"high": q.get("high"), "low": q.get("low"), "close": q.get("close"),
                       "adjclose": adj if adj is not None else q.get("close"), "volume": q.get("volume")}, index=ts)
    df.index.name = "date"
    df = df[~df.index.duplicated(keep="last")].dropna(subset=["close"])
    ev = res.get("events", {})
    for col, key, val in (("div", "dividends", lambda e: float(e["amount"])),
                          ("split", "splits", lambda e: float(e["numerator"]) / float(e["denominator"]))):
        df[col] = 0.0
        for e in ev.get(key, {}).values():
            d = pd.Timestamp(e["date"], unit="s", tz="UTC").tz_convert("America/New_York").normalize().tz_localize(None)
            if d in df.index:
                df.loc[d, col] += val(e) if col == "div" else 0.0
                if col == "split":
                    df.loc[d, col] = val(e)
    meta = {"name": res["meta"].get("longName") or res["meta"].get("shortName") or "",
            "type": res["meta"].get("instrumentType", ""), "n_div": len(ev.get("dividends", {})),
            "n_split": len(ev.get("splits", {}))}
    return meta, df


def _tokens(name: str) -> set:
    return {w for w in re.sub(r"[^a-z0-9 ]", " ", name.lower()).split() if w not in STOP}


def same_fund(a: str, b: str) -> bool:
    """Two Yahoo names are the same fund when their words (less filler) overlap by at least 0.6 (Jaccard)."""
    x, y = _tokens(a), _tokens(b)
    return bool(x) and bool(y) and len(x & y) / len(x | y) >= 0.6


def nav_candidates(t: str, name: str) -> list:
    if len(t) == 3:
        return [f"X{t}X"]
    if not FUNDLIKE.search(name):
        return []
    if len(t) == 4:
        return list(dict.fromkeys([f"X{t[:3]}X", f"X{t[1:]}X", f"X{t[0]}{t[2:]}X", f"X{t[:2]}{t[3]}X"]))
    if len(t) == 2:
        return [f"X{t}{c}X" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
    return []


def listed() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    rows = _get(SCREENER)["data"]["rows"]
    LISTED.write_text(json.dumps([{"symbol": r["symbol"].strip(), "name": r["name"]} for r in rows]))
    print(f"listed tickers: {len(rows)}")


def probe(shard: int = 0, of: int = 1) -> None:
    """For every listed ticker ask Yahoo for the NAV symbol; keep the pair when the names match. Resumable; `probe k n`
    takes every n-th ticker so that n copies can run side by side."""
    RAW_NAV.mkdir(parents=True, exist_ok=True)
    RAW_PX.mkdir(parents=True, exist_ok=True)
    rows = [r for r in json.loads(LISTED.read_text()) if r["symbol"].isalpha()]
    done = set(pd.read_csv(MISSES)["ticker"]) if MISSES.exists() else set()
    if not MISSES.exists():
        MISSES.write_text("ticker,nav_symbol,result,px_name,nav_name\n")
    n = 0
    for r in rows[shard::of]:
        t = r["symbol"]
        cands = nav_candidates(t, r["name"])
        if t in done or not cands:
            continue
        out = (t, "", "none", "", "")
        px = None
        for c in cands:
            time.sleep(SLEEP)
            got = _chart(c)
            if got is None or got[0]["type"] != "MUTUALFUND":
                continue
            if px is None:
                time.sleep(SLEEP)
                px = _chart(t) or ({"name": ""}, None)
            if px[1] is None or not same_fund(px[0]["name"], got[0]["name"]):
                out = (t, c, "name mismatch", px[0]["name"], got[0]["name"])
                continue
            got[1].to_csv(RAW_NAV / f"{t}.csv")
            px[1].to_csv(RAW_PX / f"{t}.csv")
            out = (t, c, f"ok div_nav={got[0]['n_div']} div_px={px[0]['n_div']} split_px={px[0]['n_split']}",
                   px[0]["name"], got[0]["name"])
            break
        with MISSES.open("a") as f:
            f.write(",".join('"' + str(x).replace('"', "'") + '"' for x in out) + "\n")
        n += 1
        if n % 100 == 0:
            print(f"probed {n}", flush=True)
    _funds_file()


def _funds_file() -> None:
    log = pd.read_csv(MISSES)
    ok = log[log["result"].str.startswith("ok")]
    ok[["ticker", "nav_symbol", "px_name", "result"]].to_csv(FUNDS, index=False)
    print(f"probed {len(log)} tickers; funds with a matched NAV history: {len(ok)}; "
          f"name mismatches left: {(log['result'] == 'name mismatch').sum()}")


def rescue() -> None:
    """Name mismatches whose listed name looks like a fund (a renamed fund keeps its old name on one of the two
    symbols). Accepted when price and NAV move together: over the days both exist (at least 250), the median size of
    price / NAV - 1 is under 0.35 and the correlation of their 5-day changes is above 0.5. Only the verdict is printed."""
    log = pd.read_csv(MISSES)
    for i, r in log[log["result"] == "name mismatch"].iterrows():
        if not FUNDLIKE.search(str(r["px_name"])):
            continue
        time.sleep(SLEEP)
        nav = _chart(r["nav_symbol"])
        time.sleep(SLEEP)
        px = _chart(r["ticker"])
        if nav is None or px is None:
            continue
        j = pd.concat([px[1]["close"], nav[1]["close"]], axis=1, keys=["p", "n"], sort=True).dropna()
        if len(j) < 250:
            continue
        med = float((j["p"] / j["n"] - 1).abs().median())
        ch = np.log(j).diff(5).dropna()
        cor = float(ch["p"].corr(ch["n"]))
        if med < 0.35 and cor > 0.5:
            nav[1].to_csv(RAW_NAV / f"{r['ticker']}.csv")
            px[1].to_csv(RAW_PX / f"{r['ticker']}.csv")
            log.loc[i, "result"] = (f"ok (rescued by co-movement) div_nav={nav[0]['n_div']} div_px={px[0]['n_div']} "
                                    f"split_px={px[0]['n_split']}")
            print(f"rescued {r['ticker']}: {r['px_name']} = {r['nav_name']}")
    log.to_csv(MISSES, index=False)
    _funds_file()


# Name audit of 2026-12-03, done by reading the two names of every pattern-guessed, rescued and mismatched pair, before
# any return was read. REJECT: a sibling fund's NAV symbol or not a fund. ACCEPT: the same fund under an old name
# (three-letter tickers, where the NAV symbol is not a guess; bond funds fail the co-movement rescue because their
# NAVs barely move). REPROBE: four- and two-letter tickers, best name match among the candidates, at least 0.8.
REJECT = ("BMEZ", "BSTZ", "ECAT", "FT", "RFMZ", "RMMZ", "PRT")
ACCEPT = {"CLM": "XCLMX", "DHY": "XDHYX", "DMO": "XDMOX", "HQH": "XHQHX", "MIN": "XMINX", "MMT": "XMMTX",
          "NCA": "XNCAX", "NNY": "XNNYX", "SRV": "XSRVX", "RSF": "XRSFX", "HFRO": "XHFOX"}
REPROBE = ("BMEZ", "BSTZ", "FT", "RFMZ", "RMMZ", "GBAB", "CCIF", "SABA")   # ECAT: only its sibling BCAT answers


def _jaccard(a: str, b: str) -> float:
    x, y = _tokens(a), _tokens(b)
    return len(x & y) / len(x | y) if x and y else 0.0


def audit() -> None:
    log = pd.read_csv(MISSES).drop_duplicates("ticker", keep="last").set_index("ticker")
    names = {r["symbol"]: r["name"] for r in json.loads(LISTED.read_text())}
    for t in REJECT:
        if t in log.index and str(log.loc[t, "result"]).startswith("ok"):
            log.loc[t, "result"] = "rejected by the name audit"
            for f in (RAW_NAV / f"{t}.csv", RAW_PX / f"{t}.csv"):
                f.unlink(missing_ok=True)
    for t, c in ACCEPT.items():
        time.sleep(SLEEP)
        nav = _chart(c)
        time.sleep(SLEEP)
        px = _chart(t)
        if nav is None or px is None:
            continue
        nav[1].to_csv(RAW_NAV / f"{t}.csv")
        px[1].to_csv(RAW_PX / f"{t}.csv")
        log.loc[t, ["nav_symbol", "result", "px_name", "nav_name"]] = [
            c, f"ok (name audit) div_nav={nav[0]['n_div']} div_px={px[0]['n_div']} split_px={px[0]['n_split']}",
            px[0]["name"], nav[0]["name"]]
    for t in REPROBE:
        cands = ([f"X{t}{c}X" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"] if len(t) == 2 else
                 list(dict.fromkeys([f"X{t[:3]}X", f"X{t[1:]}X", f"X{t[0]}{t[2:]}X", f"X{t[:2]}{t[3]}X"])))
        time.sleep(SLEEP)
        px = _chart(t)
        best = (0.0, None, None)
        for c in cands:
            time.sleep(SLEEP)
            got = _chart(c)
            if got is None or got[0]["type"] != "MUTUALFUND" or px is None:
                continue
            j = max(_jaccard(px[0]["name"], got[0]["name"]), _jaccard(names.get(t, ""), got[0]["name"]))
            if j > best[0]:
                best = (j, c, got)
        if best[0] >= 0.8:
            best[2][1].to_csv(RAW_NAV / f"{t}.csv")
            px[1].to_csv(RAW_PX / f"{t}.csv")
            log.loc[t, ["nav_symbol", "result", "px_name", "nav_name"]] = [
                best[1], f"ok (name audit, best match) div_nav={best[2][0]['n_div']} div_px={px[0]['n_div']} "
                         f"split_px={px[0]['n_split']}", px[0]["name"], best[2][0]["name"]]
            print(f"{t}: {best[1]} {best[2][0]['name']}")
        else:
            print(f"{t}: no NAV symbol found")
    log.reset_index().to_csv(MISSES, index=False)
    _funds_file()


def prices() -> None:
    """The price and NAV files again, now carrying each day's distribution (`div`) and split ratio (`split`)."""
    for t, c in pd.read_csv(FUNDS)[["ticker", "nav_symbol"]].itertuples(index=False):
        if "div" in pd.read_csv(RAW_PX / f"{t}.csv", nrows=1).columns:
            continue
        for sym, folder in ((t, RAW_PX), (c, RAW_NAV)):
            time.sleep(SLEEP)
            got = _chart(sym)
            if got is not None:
                got[1].to_csv(folder / f"{t}.csv")
    print(f"price and NAV files with events: {len(pd.read_csv(FUNDS))}")


def tickers() -> list:
    return sorted(pd.read_csv(FUNDS)["ticker"])


def _raw(t: str, kind: str) -> pd.DataFrame:
    df = pd.read_csv((RAW_NAV if kind == "nav" else RAW_PX) / f"{t}.csv", index_col=0, parse_dates=True)
    assert df.index.is_monotonic_increasing and df.index.is_unique
    return df


def panel() -> dict:
    """Wide frames (date x fund) of every date: SIGNAL INPUT ONLY (see the module docstring).
    px, nav = closes as Yahoo gives them (split-adjusted, not dividend-adjusted); px_adj = dividend-adjusted price;
    high, low = the price bar; dvol = close x shares; div = distribution a share on its ex-day; split = split ratio."""
    ts = tickers()
    px = {t: _raw(t, "px") for t in ts}
    nav = {t: _raw(t, "nav") for t in ts}
    out = {"px": pd.concat({t: px[t]["close"] for t in ts}, axis=1, sort=True),
           "px_adj": pd.concat({t: px[t]["adjclose"] for t in ts}, axis=1, sort=True),
           "high": pd.concat({t: px[t]["high"] for t in ts}, axis=1, sort=True),
           "low": pd.concat({t: px[t]["low"] for t in ts}, axis=1, sort=True),
           "dvol": pd.concat({t: px[t]["close"] * px[t]["volume"] for t in ts}, axis=1, sort=True),
           "div": pd.concat({t: px[t]["div"] for t in ts}, axis=1, sort=True),
           "split": pd.concat({t: px[t]["split"] for t in ts}, axis=1, sort=True),
           "nav_split": pd.concat({t: nav[t]["split"] for t in ts}, axis=1, sort=True),
           "nav": pd.concat({t: nav[t]["close"] for t in ts}, axis=1, sort=True),
           "nav_adj": pd.concat({t: nav[t]["adjclose"] for t in ts}, axis=1, sort=True)}
    days = dd._raw("SPY").index                                            # the exchange calendar
    return {k: v.reindex(days[days >= "1990-01-01"]) for k, v in out.items()}


def future_split_factor(split: pd.DataFrame) -> pd.DataFrame:
    """Product of the split ratios dated AFTER each day. Yahoo's close = as-traded close / that product."""
    sp = split.where(split > 0, 1.0).fillna(1.0)
    return sp.iloc[::-1].cumprod().iloc[::-1].shift(-1).fillna(1.0)


def bad_print(x: pd.DataFrame, jump: float = 0.4) -> pd.DataFrame:
    """A close that differs from the close before AND the close after by more than 40%, in the same direction."""
    a, b = x.ffill().shift(1), x.bfill().shift(-1)
    up = (x > a * (1 + jump)) & (x > b * (1 + jump))
    dn = (x < a / (1 + jump)) & (x < b / (1 + jump))
    return up | dn


def inputs(p: dict | None = None) -> dict:
    """Cleaned frames of every date: SIGNAL INPUT ONLY. px, nav = as-traded closes (Yahoo's split adjustment taken
    back out, each file by its own splits; bad prints removed); d = px / nav - 1; dvol = dollar volume;
    nav_tr = daily total return of the NAV (NAV change plus the price file's distribution on its ex-day);
    high, low, close = the price bar as Yahoo gives it (for the spread estimate)."""
    p = p or panel()
    px = p["px"] * future_split_factor(p["split"])
    nav = p["nav"] * future_split_factor(p["nav_split"])
    bpx, bnav = bad_print(px), bad_print(nav)
    px, nav = px.mask(bpx), nav.mask(bnav)
    navc = p["nav"].mask(bnav)
    prev = navc.ffill().shift(1)
    nav_tr = ((navc + p["div"].fillna(0.0)) / prev - 1).where(navc.notna())
    return {"px": px, "nav": nav, "d": px / nav - 1, "dvol": p["dvol"].mask(bpx), "nav_tr": nav_tr,
            "high": p["high"].mask(bpx), "low": p["low"].mask(bpx), "close": p["px"].mask(bpx),
            "n_bad_px": int(bpx.sum().sum()), "n_bad_nav": int(bnav.sum().sum())}


def returns(p: dict | None = None) -> pd.DataFrame:
    """Daily total returns of the funds, CHOOSE dates only (a day with no price earns nothing; the next price
    carries both days)."""
    p = p or panel()
    bpx = bad_print(p["px"] * future_split_factor(p["split"]))
    adj = p["px_adj"].mask(bpx)
    r = adj.ffill().pct_change(fill_method=None).where(adj.ffill().notna())
    return dd.guard(r[dd.in_choose(r.index)])


def check_splits() -> None:
    """Data check, two numbers a convention: the median size of the one-day change of the discount on split days,
    with Yahoo's closes as given and with the split adjustment taken back out (the lower one is the right reading)."""
    p = panel()
    f_px, f_nav = future_split_factor(p["split"]), future_split_factor(p["nav_split"])
    for label, d in (("closes as Yahoo gives them", p["px"] / p["nav"] - 1),
                     ("split adjustment taken back out", (p["px"] * f_px) / (p["nav"] * f_nav) - 1)):
        j = d.diff().abs()
        v = j.to_numpy()
        on_px = v[(p["split"] > 0).to_numpy() & ~(p["nav_split"] > 0).to_numpy()]
        on_both = v[(p["split"] > 0).to_numpy() & (p["nav_split"] > 0).to_numpy()]
        on_px, on_both = on_px[~np.isnan(on_px)], on_both[~np.isnan(on_both)]
        print(f"{label}: split days in the price file only {len(on_px)}, median jump {np.median(on_px) * 100:.2f} "
              f"points; in both files {len(on_both)}, median jump {np.median(on_both) * 100:.2f} points; "
              f"any day {np.nanmedian(v) * 100:.2f} points")


def check() -> None:
    """Counts and dates only."""
    ts = tickers()
    p = panel()
    both = p["px"].notna() & p["nav"].notna()
    first = both.idxmax()
    print(f"funds: {len(ts)}; first day with both a price and a NAV: earliest {first.min().date()}, "
          f"median {first.sort_values().iloc[len(first) // 2].date()}, latest {first.max().date()}")
    for y in (1995, 2000, 2003, 2005, 2007, 2010, 2013, 2019, 2022):
        d = both.loc[str(y)]
        print(f"  {y}: funds with a price and a NAV on the median day {int(d.sum(axis=1).median()) if len(d) else 0}")
    log = pd.read_csv(FUNDS)["result"]
    nd = log.str.extract(r"div_nav=(\d+) div_px=(\d+) split_px=(\d+)").astype(int)
    print(f"funds whose NAV file carries distributions: {(nd[0] > 0).sum()}; whose price file does: {(nd[1] > 0).sum()};"
          f" with a split in the price file: {(nd[2] > 0).sum()}")


if __name__ == "__main__":
    if sys.argv[1] == "probe":
        probe(*[int(a) for a in sys.argv[2:4]])
    else:
        {"listed": listed, "rescue": rescue, "prices": prices, "check": check, "check_splits": check_splits,
         "audit": audit}[sys.argv[1]]()
