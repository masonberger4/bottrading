"""Profit lane IN1: insider filings (SEC Forms 3 / 4 / 5) from the Layline Insider Trading Dataset, and THE LOADER.

    python3 runs/profit/insider_data.py download [workdir]   # two zips from Harvard Dataverse (about 860 MB), then build
    python3 runs/profit/insider_data.py check                # row counts only

Source: Balogh, "Insider trading", Scientific Data 2023; Harvard Dataverse doi:10.7910/DVN/VH6GVH (CC BY 4.0). It is a
parsed copy of every ownership filing on SEC EDGAR since 2003, so the cloud container does not need EDGAR itself.
Filings are not prices: nothing in this module is sealed. The reporting owners' names and addresses are public in the
source but are NOT kept here; only the owner's SEC number is.

Built files (in RAW):
  trades_ps.csv.gz       every transaction row with code P or S (non-derivative and derivative tables)
  owners_ps.csv.gz       accession number -> reporting owner number(s) and role flags, for those filings
  issuer_symbols.csv.gz  issuer number x ticker written on its filings: first and last filing date, rows
"""
from __future__ import annotations

import collections
import csv
import gzip
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

RAW = Path("/mnt/project-files/mentorship/data/layline_insider")
FILES = {"lit_panel.zip": 13148305, "lit_reportingowner.zip": 13148287}       # Dataverse file ids, version 2026-05-21
KEEP = ["accessionNumber", "acceptanceDatetime", "type", "filingDate", "issuerCIK", "issuerTradingSymbol",
        "m_isDirector", "m_isOfficer", "m_isTenPercentOwner", "m_isOther", "transactionType", "securityTitle",
        "transactionDate", "transactionCode", "equitySwapInvolved", "transactionShares", "transactionPricePerShare",
        "transactionAcquiredDisposedCode", "directOrIndirectOwnership"]
OWN = ["accessionNumber", "rptOwnerCik", "isDirector", "isOfficer", "isTenPercentOwner", "isOther", "officerTitle"]


def download(work: Path):
    work.mkdir(parents=True, exist_ok=True)
    for name, fid in FILES.items():
        dst = work / name
        if not dst.exists():
            urllib.request.urlretrieve(f"https://dataverse.harvard.edu/api/access/datafile/{fid}", dst)
        print(name, dst.stat().st_size, flush=True)


def _rows(zpath: Path, member: str):
    z = zipfile.ZipFile(zpath)
    r = csv.reader(io.TextIOWrapper(z.open(member), encoding="utf-8", errors="replace", newline=""))
    h = next(r)
    return h, r


def build(work: Path):
    RAW.mkdir(parents=True, exist_ok=True)
    h, r = _rows(work / "lit_panel.zip", "lit_panel.csv")
    ix = {k: i for i, k in enumerate(h)}
    ki = [ix[k] for k in KEEP]
    ic, isym, ifd, icode, ia = ix["issuerCIK"], ix["issuerTradingSymbol"], ix["filingDate"], ix["transactionCode"], ix["accessionNumber"]
    last, acc, n = {}, set(), 0
    with gzip.open(RAW / "trades_ps.csv.gz", "wt", newline="") as g:
        out = csv.writer(g)
        out.writerow(KEEP)
        for row in r:
            n += 1
            if len(row) != len(h):
                continue
            key, fd = (row[ic], row[isym].strip().upper()), row[ifd]
            v = last.get(key)
            if v is None:
                last[key] = [fd, fd, 1]
            else:
                v[0], v[1], v[2] = min(v[0], fd), max(v[1], fd), v[2] + 1
            if row[icode] in ("P", "S"):
                out.writerow([row[i] for i in ki])
                acc.add(row[ia])
    with gzip.open(RAW / "issuer_symbols.csv.gz", "wt", newline="") as g:
        w = csv.writer(g)
        w.writerow(["issuerCIK", "symbol", "first_filing", "last_filing", "rows"])
        for (c, s), v in last.items():
            w.writerow([c, s] + v)
    h, r = _rows(work / "lit_reportingowner.zip", "lit_reportingowner.csv")
    ix = {k: i for i, k in enumerate(h)}
    ki = [ix[k] for k in OWN]
    seen, k = set(), 0
    with gzip.open(RAW / "owners_ps.csv.gz", "wt", newline="") as g:
        out = csv.writer(g)
        out.writerow(OWN)
        for row in r:
            if len(row) != len(h) or row[ki[0]] not in acc or (row[ki[0]], row[ki[1]]) in seen:
                continue
            seen.add((row[ki[0]], row[ki[1]]))
            out.writerow([row[i] for i in ki])
            k += 1
    print("panel rows", n, "P/S filings", len(acc), "owner rows kept", k, "issuer-ticker pairs", len(last), flush=True)


def trades() -> pd.DataFrame:
    """Non-derivative P and S rows, typed. One row per transaction line."""
    t = pd.read_csv(RAW / "trades_ps.csv.gz", dtype=str, keep_default_na=False)
    t = t[t["transactionType"] == "nonDerivativeTransaction"].copy()
    t["filing"] = pd.to_datetime(t["filingDate"], format="%Y%m%d", errors="coerce")
    t["tdate"] = pd.to_datetime(t["transactionDate"].str.slice(0, 10), errors="coerce")
    t["shares"] = pd.to_numeric(t["transactionShares"], errors="coerce")
    t["price"] = pd.to_numeric(t["transactionPricePerShare"], errors="coerce")
    for c in ("m_isDirector", "m_isOfficer"):
        t[c] = t[c].isin(["1", "1.0", "true"])
    return t.dropna(subset=["filing"])


def owners() -> pd.DataFrame:
    return pd.read_csv(RAW / "owners_ps.csv.gz", dtype=str, keep_default_na=False)


def issuer_symbols() -> pd.DataFrame:
    return pd.read_csv(RAW / "issuer_symbols.csv.gz", dtype=str, keep_default_na=False)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd in ("download", "build"):
        work = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/layline_insider")
        if cmd == "download":
            download(work)
        build(work)
    else:
        t = trades()
        print("non-derivative P/S rows", len(t), "filings", t["accessionNumber"].nunique())
        print(t["transactionCode"].value_counts().to_string())
        print("filing dates", t["filing"].min().date(), "to", t["filing"].max().date())
        print(t.groupby(t["filing"].dt.year)["accessionNumber"].nunique().to_string())
        print("owner rows", len(owners()), "issuer-ticker pairs", len(issuer_symbols()))
