"""Profit lane, stale-priced bond mutual funds (PREREG_MF1.md): free daily net asset values (NAV), and THE LOADER.

Source (free; standing rule 4): Yahoo's public chart endpoint, one file per fund symbol, full history, with each
distribution on its date. The candidate list below was typed from memory of well-known funds in four groups
(high-yield corporate, bank loan, municipal, emerging-market debt) BEFORE any NAV was downloaded; `probe` keeps a
candidate only when Yahoo answers with a mutual fund whose name carries the group's words. One share class a portfolio.

    python3 runs/profit/mf_data.py probe      # download the candidates, write funds.csv (resumable)
    python3 runs/profit/mf_data.py etfs       # the group ETFs used as signals and as the traded-price comparison
    python3 runs/profit/mf_data.py check      # counts, names and dates only; no NAV, return or sign is printed

LIMIT, stated wherever a result of this data is shown: these are funds that EXIST TODAY and that came to mind
(large, old funds). A fund that was merged or closed is missing.

Periods (this lane's seal, PREREG_MF1.md): JUDGED 2010-01-01..2013-12-31 and 2019-01-01..2022-12-31; EARLY (separate
rows) first NAV..2009-12-31; SEALED 2014-18 and 2023 on. The raw files hold every year. Rules that keep the seal (as in
daily_data.py): only `_raw` reads a raw file and nothing but this module names the raw folder; `panel()` returns NAVs
and distributions of every date AS SIGNAL INPUT ONLY (a NAV of a sealed date may set a position for an open date; no
number dated in a sealed year is printed, saved or scored); `open_only()` cuts a return frame to the open dates and
ends with `daily_data.guard`.
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daily_data as dd                                                    # noqa: E402

ROOT = Path("/mnt/project-files/mentorship/data/bond_funds")
RAW = ROOT / "raw"
FUNDS, LOG = ROOT / "funds.csv", ROOT / "probe_log.csv"
SLEEP = 0.4
FIRST_BY = "2008-12-31"                                  # a fund is used only if its first NAV is on or before this

CANDIDATES = {
    "HY": ("VWEHX PRHYX SPHIX FAGIX FHIFX NTHEX NHFIX JAHYX MWHYX NHINX BUFHX AHITX PYHRX USHYX TIHYX LSHIX PHIYX BHYIX "
           "EVIBX FHIIX OHYFX MHCAX WAHYX FIHBX LHYAX AMHYX PAXHX INEAX AIOAX PHIGX AGEFX MHITX TAHYX PBHAX DPLTX EKHAX "
           "CPHYX HAHAX DHOAX FHYTX FAHCX KHYAX GSHAX SAMHX SHYAX LBHYX IHIYX ETHIX SHIAX OSTIX UNHIX WHIYX").split(),
    "LOAN": ("FFRHX EVBLX OOSAX LFRAX SAMBX HFLAX FAFRX AFRAX BFRAX JFIAX PRFRX DBFRX NFRAX GFRAX MFHAX FLARX EAFAX "
             "EVFHX DFRAX RFRAX PFLRX PSFRX").split(),
    "MUNI": ("VWAHX PRFHX NHMAX ORNAX ABHYX FRHIX MMHYX STXAX AMHIX GHYAX PYMAX ETHYX ACTHX CXHYX HYMAX PIMAX MAYHX "
             "FMOAX DHYAX NHYMX VWLTX VWITX FTABX FHIGX PRTAX USTEX").split(),
    "EM": ("PREMX FNMIX PEBIX GSDAX MEDAX TGEIX PYEMX JEMDX FEMDX SITEX SZEAX FMKIX REBAX SHMDX TREBX MSIEX LWEAX").split(),
}
WORDS = {                                                  # Yahoo shortens names ("High-Inc", "HY", "Muncpl", "Tx-Ex", "Emerg")
    "HY": re.compile(r"high.?yield|high.?inc|\bhy\b|hi.?yld|capital & income|capital and income|strategic income|"
                     r"northeast investors|income opportunit|income fund of boston", re.I),
    "LOAN": re.compile(r"floating|senior|bank loan|loan|fl rate", re.I),
    "MUNI": re.compile(r"mun|tax.?exempt|tax.?free|tx.?ex", re.I),
    "EM": re.compile(r"emerg|new markets", re.I),
}
NOT = {"HY": re.compile(r"mun|tax|floating|fl rate|short dur", re.I), "LOAN": re.compile(r"mun|tax", re.I),
       "MUNI": re.compile(r"emerg", re.I), "EM": re.compile(r"local|equity|stock", re.I)}
# no-load investor classes a small account can buy directly at NAV (typed before any NAV was read)
NO_LOAD = re.compile(r"^(?:vanguard|t\. rowe price|fidelity(?! advisor)|northern|northeast|payden|buffalo|"
                     r"victory high income$|tcw metwest|neuberger|janus|american century|osterweis|impax)", re.I)
# group ETFs: the signal with a fresh (traded) price, and the same rule traded at market prices
ETF = {"HY": "HYG", "LOAN": "BKLN", "MUNI": "MUB", "EM": "EMB"}
ETF_BEFORE = {"LOAN": "HYG"}                               # BKLN starts 2011-03: HYG stands in before it has history
ETF_SIDE_BP = {"HYG": 2.0, "BKLN": 5.0, "MUB": 5.0, "EMB": 5.0}

JUDGED = (("2010-01-01", "2014-01-01"), ("2019-01-01", "2023-01-01"))       # [start, end)
EARLY = (("1900-01-01", "2010-01-01"),)
OPEN = EARLY + JUDGED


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
            time.sleep(5 * 2 ** k)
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
    df = pd.DataFrame({"close": q.get("close"), "adjclose": adj if adj is not None else q.get("close")}, index=ts)
    df.index.name = "date"
    df = df[~df.index.duplicated(keep="last")].dropna(subset=["close"])
    ev = res.get("events", {})
    df["div"], df["split"] = 0.0, 0.0
    for e in ev.get("dividends", {}).values():
        d = pd.Timestamp(e["date"], unit="s", tz="UTC").tz_convert("America/New_York").normalize().tz_localize(None)
        if d in df.index:
            df.loc[d, "div"] += float(e["amount"])
    for e in ev.get("splits", {}).values():
        d = pd.Timestamp(e["date"], unit="s", tz="UTC").tz_convert("America/New_York").normalize().tz_localize(None)
        if d in df.index:
            df.loc[d, "split"] = float(e["numerator"]) / float(e["denominator"])
    meta = {"name": res["meta"].get("longName") or res["meta"].get("shortName") or "",
            "type": res["meta"].get("instrumentType", ""), "n_div": len(ev.get("dividends", {})),
            "n_split": len(ev.get("splits", {}))}
    return meta, df


def probe() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    done = pd.read_csv(LOG) if LOG.exists() else pd.DataFrame(columns=["sym"])
    rows = done.to_dict("records")
    seen = set(done["sym"])
    for g, syms in CANDIDATES.items():
        for s in syms:
            if s in seen:
                continue
            r = _chart(s)
            if r is None:
                rows.append(dict(sym=s, group=g, name="", type="", rows=0, first="", last="", n_div=0, n_split=0, keep=False,
                                 why="no such symbol"))
            else:
                meta, df = r
                ok_type = meta["type"] == "MUTUALFUND"
                ok_name = bool(WORDS[g].search(meta["name"])) and not NOT[g].search(meta["name"])
                ok_date = len(df) > 0 and str(df.index[0].date()) <= FIRST_BY
                keep = ok_type and ok_name and ok_date
                why = "" if keep else ("not a mutual fund" if not ok_type else "name does not fit the group" if not ok_name
                                       else "first NAV after " + FIRST_BY)
                if keep:
                    df.to_csv(RAW / f"{s}.csv")
                rows.append(dict(sym=s, group=g, name=meta["name"], type=meta["type"], rows=len(df),
                                 first=str(df.index[0].date()) if len(df) else "", last=str(df.index[-1].date()) if len(df) else "",
                                 n_div=meta["n_div"], n_split=meta["n_split"], keep=keep, why=why))
            pd.DataFrame(rows).to_csv(LOG, index=False)
            time.sleep(SLEEP)
    log = pd.DataFrame(rows)
    k = log[log["keep"]].copy()
    k["no_load"] = k["name"].str.contains(NO_LOAD)
    k.to_csv(FUNDS, index=False)
    print(f"candidates {len(log)}, kept {len(k)}; by group {k.groupby('group').size().to_dict()}; "
          f"no-load {k.groupby('group')['no_load'].sum().to_dict()}")                         # counts only


def etfs() -> None:
    need = tuple(t for t in sorted(set(ETF.values())) if not dd._path(t).exists())
    if need:
        dd.download(need)
    print("etf files:", {t: dd._path(t).exists() for t in ETF.values()})


def funds() -> pd.DataFrame:
    return pd.read_csv(FUNDS).set_index("sym")


def _raw(sym: str) -> pd.DataFrame:
    df = pd.read_csv(RAW / f"{sym}.csv", index_col=0, parse_dates=True)
    assert df.index.is_monotonic_increasing and df.index.is_unique
    return df


def panel() -> dict:
    """NAV (as published), distributions and Yahoo's adjusted close of every date: SIGNAL INPUT ONLY."""
    f = funds()
    raw = {s: _raw(s) for s in f.index}
    cal = pd.DatetimeIndex(sorted(set().union(*[set(r.index) for r in raw.values()])))
    nav = pd.concat({s: r["close"] for s, r in raw.items()}, axis=1).reindex(cal)
    div = pd.concat({s: r["div"] for s, r in raw.items()}, axis=1).reindex(cal).fillna(0.0)
    adj = pd.concat({s: r["adjclose"] for s, r in raw.items()}, axis=1).reindex(cal)
    spl = pd.concat({s: r["split"] for s, r in raw.items()}, axis=1).reindex(cal).fillna(0.0)
    return dict(funds=f, nav=nav, div=div, adj=adj, split=spl)


def in_spans(idx, spans) -> np.ndarray:
    d = pd.DatetimeIndex(idx)
    ok = np.zeros(len(d), dtype=bool)
    for a, z in spans:
        ok |= (d >= pd.Timestamp(a)) & (d < pd.Timestamp(z))
    return ok


def open_only(df):
    """Rows of the open dates (EARLY and JUDGED) only; raises if a sealed date is left."""
    out = df[in_spans(df.index, OPEN)]
    return dd.guard(out)


def check() -> None:
    f = funds()
    print(f.groupby("group").agg(funds=("name", "size"), no_load=("no_load", "sum"), first_min=("first", "min"),
                                 first_max=("first", "max"), rows_median=("rows", "median")).to_string())
    for s, r in f.iterrows():
        x = _raw(s)
        gaps = int((pd.Series(x.index).diff().dt.days > 5).sum())
        print(f"{s:6s} {r['group']:5s} {'NL' if r['no_load'] else '  '} rows {len(x):5d} first {x.index[0].date()} last {x.index[-1].date()} "
              f"dists {int((x['div'] > 0).sum()):4d} splits {int((x['split'] > 0).sum())} gaps>5d {gaps}  {r['name'][:60]}")
    log = pd.read_csv(LOG)
    print("\nnot kept:")
    print(log[~log["keep"]][["sym", "group", "name", "first", "why"]].to_string(index=False))


if __name__ == "__main__":
    {"probe": probe, "etfs": etfs, "check": check}[sys.argv[1]]()
