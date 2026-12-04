"""Profit lane, ETF flows (PREREG_F1.md): free daily SHARES OUTSTANDING of ETFs from the issuers, prices from Yahoo,
and THE LOADER.

Sources (all free, plain requests, no account; standing rule 4):
  * iShares: the fund list of the public product screener, and for each fund the "fund download" spreadsheet that
    its product page links to (tab Historical: As Of, NAV per Share, Ex-Dividends, Shares Outstanding; from launch).
  * SPDR (State Street): the public fund finder list, and for each fund navhist-us-en-<ticker>.xlsx (Date, NAV,
    Shares Outstanding, Total Net Assets; from 2003-12 or launch).
  * ProShares: one public file of every fund's daily NAV, shares outstanding and assets, from launch.
  * Yahoo's chart endpoint for the traded price, volume, dividends and splits (cef_data._chart).

    python3 runs/profit/flow_data.py lists      # the three fund lists -> funds.csv
    python3 runs/profit/flow_data.py shares     # one small file per fund: date, nav, shares (resumable)
    python3 runs/profit/flow_data.py prices     # Yahoo daily bars per fund (resumable)
    python3 runs/profit/flow_data.py check      # COUNTS AND DATES ONLY; no price, NAV, flow or return is printed

LIMIT, stated wherever a result of this data is shown: the lists are the funds LISTED TODAY. A fund that was closed
or merged before today is missing (ProShares' file may keep some).

Periods (the lane's seal): CHOOSE first bar..2013-12-31 and 2019-01-01..2022-12-31; SEALED 2014-18 and 2023 on.
The raw files hold every year. Rules that keep the seal (as in daily_data.py and cef_data.py):
  * only `_raw` reads a raw file; nothing but this module names the raw folder;
  * `panel()` returns shares, NAVs, prices and volumes of every date AS SIGNAL INPUT ONLY (a share count of a sealed
    date may set a position for a CHOOSE date; no number dated in a sealed year is printed, saved or scored);
  * `returns()` returns daily total returns of CHOOSE dates only and ends with `daily_data.guard`.
"""
from __future__ import annotations

import io
import json
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cef_data as cd                                                      # noqa: E402
import daily_data as dd                                                    # noqa: E402

ROOT = Path("/mnt/project-files/mentorship/data/etf_flows")
RAW_SH, RAW_PX = ROOT / "raw" / "shares", ROOT / "raw" / "px"
FUNDS, LOG = ROOT / "funds.csv", ROOT / "download_log.csv"
UA = "python-urllib (research, low rate)"
ISH_LIST = ("https://www.ishares.com/us/product-screener/product-screener-v3.1.jsn?dcrPath=/templatedata/config/"
            "product-screener-v3/data/en/us-ishares/ishares-product-screener-backend-config&siteEntryPassthrough=true")
ISH_FILE = ("https://www.blackrock.com/varnish-api/blk-one01-product-data/product-data/api/v1/get-fund-document"
            "?appType=PRODUCT_PAGE&appSubType=ISHARES&targetSite=us-ishares&locale=en_US&portfolioId={pid}"
            "&component=fundDownload&userType=individual")
SPDR_LIST = ("https://www.ssga.com/bin/v1/ssmp/fund/fundfinder?country=us&language=en&role=intermediary"
             "&product=@all&ui=fund-finder")
SPDR_FILE = "https://www.ssga.com/library-content/products/fund-data/etfs/us/navhist-us-en-{t}.xlsx"
PRO_FILE = "https://accounts.profunds.com/etfdata/historical_nav.csv"
GEARED = re.compile(r"^ProShares (UltraPro|UltraShort|Ultra|Short(?![- ]Term))\b")


def _bytes(url: str, tries: int = 4) -> bytes:
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            return urllib.request.urlopen(req, timeout=180).read()
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(3 * 2 ** k)


def lists() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    rows = []
    d = json.loads(_bytes(ISH_LIST).decode("utf-8-sig"))
    for v in d.values():
        if "etf" in (v.get("productView") or []) and v.get("localExchangeTicker"):
            inc = v.get("inceptionDate")
            inc = inc.get("r") if isinstance(inc, dict) else inc
            rows.append({"ticker": v["localExchangeTicker"].strip(), "issuer": "ishares", "key": v["portfolioId"],
                         "name": v.get("fundName", ""), "class": v.get("aladdinAssetClass", ""),
                         "inception": pd.to_datetime(str(inc), format="%Y%m%d", errors="coerce")})
    e = json.loads(_bytes(SPDR_LIST))["data"]["funds"]["etfs"]["datas"]
    for x in e:
        t = re.sub(r"[^A-Z]", "", x["fundTicker"].upper())
        inc = x.get("inceptionDate")
        rows.append({"ticker": t, "issuer": "spdr", "key": t.lower(), "name": x.get("fundName", ""), "class": "",
                     "inception": pd.to_datetime(inc[1] if isinstance(inc, list) else inc, errors="coerce")})
    pro = pd.read_csv(io.BytesIO(_bytes(PRO_FILE)), usecols=[0, 1, 2], names=["date", "name", "ticker"], header=0)
    pro["date"] = pd.to_datetime(pro["date"], format="%m/%d/%Y")
    for t, g in pro.groupby("ticker"):
        rows.append({"ticker": t, "issuer": "proshares", "key": t, "name": g["name"].iloc[0], "class": "",
                     "inception": g["date"].min()})
    f = pd.DataFrame(rows)
    f["geared"] = f["name"].map(lambda n: bool(GEARED.match(n)))
    f = f.drop_duplicates("ticker").sort_values(["issuer", "ticker"])
    f.to_csv(FUNDS, index=False)
    print(f.groupby("issuer").size().to_dict(), "geared", int(f["geared"].sum()))


def funds() -> pd.DataFrame:
    return pd.read_csv(FUNDS, parse_dates=["inception"])


def _num(x):
    try:
        return float(str(x).replace(",", ""))
    except ValueError:
        return np.nan


def _ishares(pid) -> pd.DataFrame:
    s = _bytes(ISH_FILE.format(pid=pid)).decode("utf-8-sig", errors="replace")
    i = s.find('Name="Historical"')
    if i < 0:
        raise ValueError("no Historical tab")
    blk = s[i:]
    blk = blk[:blk.find("</ss:Worksheet>")]
    out = []
    for r in re.findall(r"<ss:Row[^>]*>(.*?)</ss:Row>", blk, flags=re.S)[1:]:
        c = re.findall(r"<ss:Data[^>]*>(.*?)</ss:Data>", r, flags=re.S)
        if len(c) >= 4:
            out.append((c[0], _num(c[1]), _num(c[3])))
    df = pd.DataFrame(out, columns=["date", "nav", "shares"])
    df["date"] = pd.to_datetime(df["date"], format="%b %d, %Y", errors="coerce")
    return df


def _spdr(t) -> pd.DataFrame:
    x = pd.read_excel(io.BytesIO(_bytes(SPDR_FILE.format(t=t))), header=None, engine="openpyxl")
    h = x.index[x[0].astype(str).str.strip() == "Date"][0]
    cols = [str(c).strip() for c in x.loc[h]]
    x = x.loc[h + 1:]
    x.columns = cols
    df = pd.DataFrame({"date": pd.to_datetime(x["Date"], format="%d-%b-%Y", errors="coerce"),
                       "nav": x["NAV"].map(_num), "shares": x["Shares Outstanding"].map(_num)})
    return df


def _save(t: str, df: pd.DataFrame) -> int:
    df = df.dropna(subset=["date", "shares"]).drop_duplicates("date").sort_values("date").set_index("date")
    df = df[df["shares"] > 0]
    df.to_csv(RAW_SH / f"{t}.csv")
    return len(df)


def shares(workers: int = 3) -> None:
    RAW_SH.mkdir(parents=True, exist_ok=True)
    f = funds()
    if not all((RAW_SH / f"{t}.csv").exists() for t in f.loc[f.issuer == "proshares", "ticker"]):
        pro = pd.read_csv(io.BytesIO(_bytes(PRO_FILE)), usecols=[0, 2, 3, 7], header=0,
                          names=["date", "ticker", "nav", "shares"])
        pro["date"] = pd.to_datetime(pro["date"], format="%m/%d/%Y")
        pro["shares"] = pro["shares"].map(_num) * 1000.0
        for t, g in pro.groupby("ticker"):
            _save(t, g[["date", "nav", "shares"]])
    todo = [r for r in f.itertuples() if r.issuer != "proshares" and not (RAW_SH / f"{r.ticker}.csv").exists()]

    def one(r):
        try:
            n = _save(r.ticker, _ishares(r.key) if r.issuer == "ishares" else _spdr(r.key))
            return r.ticker, n, ""
        except Exception as e:                                             # logged, not fatal
            return r.ticker, 0, repr(e)[:80]
        finally:
            time.sleep(0.5)

    log = []
    with ThreadPoolExecutor(workers) as ex:
        for k, res in enumerate(ex.map(one, todo)):
            log.append(res)
            if k % 50 == 0:
                print(k, len(todo), flush=True)
    pd.DataFrame(log, columns=["ticker", "rows", "error"]).to_csv(LOG, index=False)
    print("done", len(todo), "errors", sum(1 for x in log if x[2]))


def prices() -> None:
    RAW_PX.mkdir(parents=True, exist_ok=True)
    miss = 0
    for k, t in enumerate(sorted(funds()["ticker"])):
        p = RAW_PX / f"{t}.csv"
        if p.exists():
            continue
        res = cd._chart(t.replace(".", "-"))
        if res is None:
            miss += 1
            continue
        res[1].to_csv(p)
        time.sleep(cd.SLEEP)
        if k % 100 == 0:
            print(k, flush=True)
    print("done; no Yahoo history for", miss)


def tickers() -> list:
    return sorted(t for t in funds()["ticker"] if (RAW_SH / f"{t}.csv").exists() and (RAW_PX / f"{t}.csv").exists())


def _raw(t: str, kind: str) -> pd.DataFrame:
    df = pd.read_csv((RAW_SH if kind == "shares" else RAW_PX) / f"{t}.csv", index_col=0, parse_dates=True)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df


def panel() -> dict:
    """Wide frames (date x fund) of every date: SIGNAL INPUT ONLY (see the module docstring).
    shares, nav = the issuer's file as published; px = Yahoo close (split-adjusted, not dividend-adjusted);
    px_adj = dividend-adjusted close; dvol = close x volume; split = Yahoo's split ratio on its day."""
    ts = tickers()
    sh = {t: _raw(t, "shares") for t in ts}
    px = {t: _raw(t, "px") for t in ts}
    out = {"shares": pd.concat({t: sh[t]["shares"] for t in ts}, axis=1, sort=True),
           "nav": pd.concat({t: sh[t]["nav"] for t in ts}, axis=1, sort=True),
           "px": pd.concat({t: px[t]["close"] for t in ts}, axis=1, sort=True),
           "px_adj": pd.concat({t: px[t]["adjclose"] for t in ts}, axis=1, sort=True),
           "dvol": pd.concat({t: px[t]["close"] * px[t]["volume"] for t in ts}, axis=1, sort=True),
           "split": pd.concat({t: px[t]["split"] for t in ts}, axis=1, sort=True)}
    days = dd._raw("SPY").index                                            # the exchange calendar
    return {k: v.reindex(days[days >= "2003-12-01"]) for k, v in out.items()}


def returns(p: dict | None = None) -> pd.DataFrame:
    """Daily total returns of the funds, CHOOSE dates only (a day with no price earns nothing; the next price
    carries both days)."""
    p = p or panel()
    bpx = cd.bad_print(p["px"] * cd.future_split_factor(p["split"]))
    adj = p["px_adj"].mask(bpx)
    r = adj.ffill().pct_change(fill_method=None).where(adj.ffill().notna())
    return dd.guard(r[dd.in_choose(r.index)])


def check() -> None:
    f = funds()
    have = [t for t in f["ticker"] if (RAW_SH / f"{t}.csv").exists()]
    px = [t for t in have if (RAW_PX / f"{t}.csv").exists()]
    print("funds listed", len(f), f.groupby("issuer").size().to_dict(), "| with a shares file", len(have),
          "| and Yahoo bars", len(px))
    p = panel()
    sh = p["shares"]
    by = sh.notna().groupby(sh.index.year).any().sum(axis=1)
    print("funds with a share count, by year:", by.to_dict())


if __name__ == "__main__":
    {"lists": lists, "shares": shares, "prices": prices, "check": check}[sys.argv[1]]()
