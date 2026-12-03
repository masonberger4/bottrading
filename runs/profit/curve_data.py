"""Profit lane P6: free daily government yield curves with long histories, and THE LOADER for them.

    python3 runs/profit/curve_data.py download     # raw files (every year, sealed years included)
    python3 runs/profit/curve_data.py check        # counts, dates and a formula check on yields; no return is printed

Sources (all free, all answer from the cloud; standing rule 4):
  US  Federal Reserve, Gurkaynak-Sack-Wright fitted Treasury curve (feds200628.csv), daily from 1961-06-14: Svensson
      parameters and zero-coupon yields, continuously compounded, percent. The same curve Hartley and Schwarz used.
  US  cash: Ken French's daily file, column RF (the one-month bill as a simple rate per trading day), from 1926-07.
  UK  Bank of England, nominal government liability curve, spot (zero-coupon) yields at half-year maturities,
      continuously compounded, percent, daily from 1979-01 (glcnominalddata.zip, eight workbooks).
  DE  Bundesbank, term structure of listed Federal securities (Svensson), zero-coupon yields at whole-year residual
      maturities, yearly compounding, percent, daily from 1997-08-07 (series BBSIS...R06XX and R07XX).
  JP  Ministry of Finance, JGB constant-maturity par yields, half-yearly compounding, percent, daily from 1974-09-24.
  Cash abroad: the BIS policy-rate file of P2 (`daily_data.policy_rates`).

The seal is the lane's (see `daily_data`): raw files hold every year; the loaders return YIELDS of every date. A yield
is an input, not a return of a rule; a module that turns yields into returns must keep CHOOSE dates only for anything
it prints, saves or scores (`s4_long.sleeve` does, through `daily_data.guard`). Only this module names the raw folder.
"""
from __future__ import annotations

import io
import sys
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daily_data as DD  # noqa: E402

RAW = Path("/mnt/project-files/mentorship/data/long_hist/raw")
URLS = {
    "feds200628.csv": "https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv",
    "F-F_Research_Data_Factors_daily_CSV.zip":
        "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip",
    "boe_glcnominalddata.zip":
        "https://www.bankofengland.co.uk/-/media/boe/files/statistics/yield-curves/glcnominalddata.zip",
    "buba_zero_R06XX.csv":
        "https://api.statistiken.bundesbank.de/rest/download/BBSIS/D.I.ZST.ZI.EUR.S1311.B.A604.R06XX.R.A.A._Z._Z.A?format=csv&lang=en",
    "buba_zero_R07XX.csv":
        "https://api.statistiken.bundesbank.de/rest/download/BBSIS/D.I.ZST.ZI.EUR.S1311.B.A604.R07XX.R.A.A._Z._Z.A?format=csv&lang=en",
    "jgbcme_all.csv": "https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/historical/jgbcme_all.csv",
}
GSW_COLS = ["BETA0", "BETA1", "BETA2", "BETA3", "TAU1", "TAU2", "SVENY06", "SVENY07"]


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=300).read()


def build_boe() -> None:
    """The 6.5-year and 7-year spot yields of every workbook in one small file (the workbooks are 40 MB)."""
    parts = []
    with zipfile.ZipFile(RAW / "boe_glcnominalddata.zip") as z:
        for name in sorted(z.namelist()):
            if not name.endswith(".xlsx"):
                continue
            book = pd.ExcelFile(io.BytesIO(z.read(name)))
            sheet = [s for s in book.sheet_names if s.startswith("4.")][0]
            df = book.parse(sheet, header=None)
            years = pd.to_numeric(df.iloc[3], errors="coerce")
            c65, c7 = int(np.flatnonzero(np.isclose(years, 6.5))[0]), int(np.flatnonzero(np.isclose(years, 7.0))[0])
            body = df.iloc[5:, [0, c65, c7]]
            body.columns = ["date", "y65", "y7"]
            parts.append(body)
    out = pd.concat(parts)
    out["date"] = pd.to_datetime(out["date"], errors="coerce")
    out = out.dropna(subset=["date"]).set_index("date").apply(pd.to_numeric, errors="coerce").dropna()
    out = out[~out.index.duplicated(keep="last")].sort_index()
    out.to_csv(RAW / "boe_spot_65_7.csv")
    print(f"UK spot yields: rows {len(out)}")                                 # counts only


def download() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for name, url in URLS.items():
        (RAW / name).write_bytes(_get(url))
        print(f"{name}: {(RAW / name).stat().st_size} bytes")
    build_boe()


def gsw() -> pd.DataFrame:
    """US: Svensson parameters and the 6- and 7-year zero yields (percent, continuously compounded), every date."""
    df = pd.read_csv(RAW / "feds200628.csv", skiprows=9, index_col=0, parse_dates=True)[GSW_COLS]
    df = df.apply(pd.to_numeric, errors="coerce").dropna(subset=["BETA0", "BETA1", "BETA2", "TAU1", "SVENY07"])
    return df.sort_index()


def us_rf() -> pd.Series:
    """US cash: the one-month bill as a simple daily rate (a fraction, not percent), one value a trading day."""
    with zipfile.ZipFile(RAW / "F-F_Research_Data_Factors_daily_CSV.zip") as z:
        text = z.read(z.namelist()[0]).decode("latin-1")
    rows = [ln.split(",") for ln in text.splitlines() if ln[:8].strip().isdigit() and len(ln.split(",")) >= 5]
    s = pd.Series({pd.Timestamp(r[0].strip()): float(r[4]) / 100.0 for r in rows}).sort_index()
    return s


def uk() -> pd.DataFrame:
    """UK: spot yields at 6.5 and 7 years (percent, continuously compounded), every date."""
    return pd.read_csv(RAW / "boe_spot_65_7.csv", index_col=0, parse_dates=True).sort_index()


def _buba(name: str) -> pd.Series:
    df = pd.read_csv(RAW / name, skiprows=9, header=None, usecols=[0, 1], names=["date", "y"])
    df["y"] = pd.to_numeric(df["y"], errors="coerce")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    return df.dropna().set_index("date")["y"].sort_index()


def de() -> pd.DataFrame:
    """Germany: zero yields at 6 and 7 years (percent, yearly compounding), every date."""
    return pd.concat({"y6": _buba("buba_zero_R06XX.csv"), "y7": _buba("buba_zero_R07XX.csv")}, axis=1).dropna()


def jp() -> pd.DataFrame:
    """Japan: par yields at 6 and 7 years (percent, half-yearly compounding), every date."""
    df = pd.read_csv(RAW / "jgbcme_all.csv", skiprows=1, usecols=["Date", "6Y", "7Y"])
    df["Date"] = pd.to_datetime(df["Date"], format="%Y/%m/%d", errors="coerce")
    df = df.dropna(subset=["Date"]).set_index("Date").apply(pd.to_numeric, errors="coerce").dropna()
    df.columns = ["y6", "y7"]
    return df[~df.index.duplicated(keep="last")].sort_index()


def check() -> None:
    g = gsw()
    import s4_long as SL
    c = g[DD.in_choose(g.index)]
    fit = SL.svensson(7.0, c)
    print(f"US  rows {len(g)}  first {g.index[0].date()}  choose rows {len(c)}  "
          f"largest gap between our Svensson 7-year yield and the file's (choose dates, percent): {float((fit - c['SVENY07']).abs().max()):.5f}")
    print(f"US  cash rows {len(us_rf())}  first {us_rf().index[0].date()}")
    for name, df in (("UK", uk()), ("DE", de()), ("JP", jp())):
        c = df[DD.in_choose(df.index)]
        gaps = int((pd.Series(c.index).diff().dt.days > 7).sum())
        print(f"{name}  rows {len(df)}  first {df.index[0].date()}  choose rows {len(c)}  gaps over 7 days (choose) {gaps}")


if __name__ == "__main__":
    {"download": download, "check": check, "build_boe": build_boe}[sys.argv[1]]()
