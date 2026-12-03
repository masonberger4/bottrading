"""Crypto lane: Binance's free public data files (data.binance.vision), and THE LOADER.

Periods of this lane (fixed in PREREG_C1.md before any return was read):
  CHOOSE  first bar .. 2022-12-31
  SEALED  2023-01-01 on            (the project's standing sealed years; a look needs the coordinator)

    python3 runs/profit/crypto/crypto_data.py download   # spot + USD-M perpetual daily bars, funding; every symbol ever listed
    python3 runs/profit/crypto/crypto_data.py check      # counts and dates only; no price or return is printed

A daily bar is dated by the UTC day it opens on; a return dated D runs from 00:00 UTC of D to 00:00 UTC of D+1.
Files are built with the sealed part in SEPARATE files, so a CHOOSE run cannot read a sealed price:
  spot_1d_choose.csv.gz / spot_1d_sealed.csv.gz        symbol, date, open, close, quote_volume
  um_1d_choose.csv.gz / um_1d_sealed.csv.gz            the same for USDT-margined perpetuals
  funding_choose.csv.gz / funding_sealed.csv.gz        symbol, date, funding (sum of the payments in (00:00 D, 00:00 D+1])
  carry_btc_eth.csv.gz                                 BTC and ETH only, EVERY year: date, symbol, spread_ret (spot return minus
                                                       perpetual return), funding. No price, no coin return. For the carry alive-check.
Only this module names the data folder. `spot()`, `um()`, `funding()` read CHOOSE files only.
"""
from __future__ import annotations

import io
import re
import sys
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path("/mnt/project-files/mentorship/data/binance_vision")
CACHE = Path.home() / "crypto_raw"                       # raw zips, local disk only (rebuilt by `download`)
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
FILES = "https://data.binance.vision/"
SEAL = pd.Timestamp("2023-01-01")
SEALED_TEXT = "2023-01-01 on is sealed for the crypto lane"

# Excluded by the asset's TYPE, from names alone (written before any return was read).
STABLE_FIAT = set("""AEUR AUD BFUSD BKRW BUSD DAI EUR EURI FDUSD GBP KGST PAX RLUSD RWUSD SUSD TUSD U USD1 USDC USDE USDEB
USDP USDS USDSB USDSOLD UST USTC XUSD""".split())
PEGGED = set("PAXG XAUT WBTC WBETH BETH BNSOL".split())  # gold, wrapped and staked copies of another asset
TOKENISED_STOCKS = set("""AAOIB AAPLB ADBEB AGPUB ALABB AMATB AMCB AMDB AMZNB APPB ARMB ASMLB ASTSB AVGOB AXTIB BABAB BEB
BMNRB BNCB BOTB BRKBB BSPB CBRSB COHRB COINB CRCLB CRDOB CRMB CRWDB CRWVB CYPHB DELLB DJTB DRAMB EWYB FLNCB FWDIB GEVB GLWB
GMEB GOOGLB GPROB GSB HIMSB HOODB HPEB IBMB INTCB INTWB IRENB JPMB KORUB KSTRB LITEB LLYB MDBB METAB MRNAB MRVLB MSFTB MSTRB
MUUB MVLLB NBISB NFLXB NOKB NVDAB ORCLB PDDB PENGB PLTRB PYPLB QCOMB QNTB QQQB RDDTB RKLBB SECZB SHAZB SKDDB SKHYB SKUUB
SMCIB SMHB SNDKB SNXXB SOXLB SOXSB SPCXB SPYB SQQQB STXB TMFB TQQQB TSLAB TSMB USARB UVXYB VSTB WDCB WENB ZMB""".split())


class Sealed(Exception):
    pass


def base_of(symbol: str) -> str:
    return symbol[:-4]


def excluded(symbol: str, all_symbols: set[str]) -> bool:
    """True for stablecoins, fiat, pegged copies, tokenised stocks and leveraged tokens (names only)."""
    b = base_of(symbol)
    if b in STABLE_FIAT or b in PEGGED or b in TOKENISED_STOCKS:
        return True
    if b in ("BULL", "BEAR") or b.endswith("BULL") or b.endswith("BEAR") or b.endswith("DOWN"):
        return True
    if b.endswith("UP") and (b[:-2] + "DOWNUSDT") in all_symbols:
        return True
    return False


# ---------------------------------------------------------------- download
def _get(url: str, tries: int = 4) -> bytes:
    for k in range(tries):
        try:
            return urllib.request.urlopen(url, timeout=90).read()
        except Exception:                                       # noqa: BLE001
            if k == tries - 1:
                raise
    return b""


def _list(prefix: str, delimiter: str = "") -> list[str]:
    out, marker = [], ""
    while True:
        q = {"prefix": prefix, "marker": marker}
        if delimiter:
            q["delimiter"] = delimiter
        x = _get(S3 + "?" + urllib.parse.urlencode(q)).decode()
        out += re.findall(r"<Prefix>([^<]+)</Prefix>", x)[1:] if delimiter else re.findall(r"<Key>([^<]+)</Key>", x)
        if "<IsTruncated>true</IsTruncated>" not in x:
            return out
        m = re.findall(r"<NextMarker>([^<]+)</NextMarker>", x)
        marker = m[0] if m else re.findall(r"<Key>([^<]+)</Key>", x)[-1]


def _symbols(root: str) -> list[str]:
    return sorted(p.rstrip("/").split("/")[-1] for p in _list(root, "/") if p.rstrip("/").endswith("USDT"))


def _fetch(key: str, tries: int = 4) -> Path:
    p = CACHE / key
    if not p.exists() or p.stat().st_size == 0:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(_get(FILES + urllib.parse.quote(key), tries))  # a few symbols are not ASCII
    return p


def _keys(root: str, sym: str, leaf: str) -> list[str]:
    return [k for k in _list(f"{root}{sym}/{leaf}") if k.endswith(".zip")]


def _read_zip(p: Path) -> pd.DataFrame:
    with zipfile.ZipFile(p) as z:
        raw = z.read(z.namelist()[0])
    head = raw[:1]
    return pd.read_csv(io.BytesIO(raw), header=0 if head.isalpha() else None)


def _klines(root: str, syms: list[str]) -> pd.DataFrame:
    def one(sym: str) -> pd.DataFrame:
        parts = []
        for k in _keys(root, sym, "1d/"):
            d = _read_zip(_fetch(k)).iloc[:, [0, 1, 4, 7]]
            d.columns = ["t", "open", "close", "quote_volume"]
            parts.append(d)
        if not parts:
            return pd.DataFrame()
        d = pd.concat(parts)
        t = d["t"].astype("int64")
        t = np.where(t > 10**14, t // 1000, t)                 # spot files switch to microseconds in 2025
        d["date"] = pd.to_datetime(t, unit="ms").normalize()
        d["symbol"] = sym
        return d[["symbol", "date", "open", "close", "quote_volume"]].drop_duplicates(["symbol", "date"])
    with ThreadPoolExecutor(16) as ex:
        return pd.concat(list(ex.map(one, syms))).sort_values(["symbol", "date"])


def _fill_gaps(daily_root: str, df: pd.DataFrame) -> pd.DataFrame:
    """Binance's MONTHLY files miss a few days for some symbols (48 perpetuals lack 2022-02-26..28 and 2022-04-01..02).
    Holes of up to 10 days inside a symbol's history are filled from the DAILY files where those exist."""
    want = []
    for sym, d in df.groupby("symbol")["date"]:
        d = d.sort_values()
        for a, b in zip(d.iloc[:-1], d.iloc[1:]):
            if 1 < (b - a).days <= 11:
                want += [(sym, a + pd.Timedelta(days=k)) for k in range(1, (b - a).days)]

    def one(job) -> pd.DataFrame:
        sym, day = job
        try:
            d = _read_zip(_fetch(f"{daily_root}{sym}/1d/{sym}-1d-{day.date()}.zip", tries=2)).iloc[:, [0, 1, 4, 7]]
        except Exception:                                       # noqa: BLE001  (no daily file: a real halt)
            return pd.DataFrame()
        d.columns = ["t", "open", "close", "quote_volume"]
        return pd.DataFrame({"symbol": sym, "date": day, "open": d["open"], "close": d["close"], "quote_volume": d["quote_volume"]}).iloc[:1]
    with ThreadPoolExecutor(16) as ex:
        got = [g for g in ex.map(one, want) if len(g)]
    print(daily_root, "holes", len(want), "filled from daily files", len(got))
    return pd.concat([df] + got).sort_values(["symbol", "date"]) if got else df


def _funding(syms: list[str]) -> pd.DataFrame:
    root = "data/futures/um/monthly/fundingRate/"

    def one(sym: str) -> pd.DataFrame:
        parts = [_read_zip(_fetch(k)) for k in _keys(root, sym, "")]
        if not parts:
            return pd.DataFrame()
        d = pd.concat(parts)
        d.columns = ["t", "hours", "rate"][: len(d.columns)]
        ts = pd.to_datetime(d["t"].astype("int64"), unit="ms").dt.round("h")
        d["date"] = (ts - pd.Timedelta(hours=1)).dt.normalize()  # a payment at 00:00 of D+1 belongs to day D
        g = d.groupby("date")["rate"].sum().rename("funding").reset_index()
        g["symbol"] = sym
        return g[["symbol", "date", "funding"]]
    with ThreadPoolExecutor(16) as ex:
        return pd.concat(list(ex.map(one, syms))).sort_values(["symbol", "date"])


def _write(df: pd.DataFrame, name: str) -> None:
    df[df["date"] < SEAL].to_csv(DATA / f"{name}_choose.csv.gz", index=False)
    df[df["date"] >= SEAL].to_csv(DATA / f"{name}_sealed.csv.gz", index=False)


def download() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    spot_syms = _symbols("data/spot/monthly/klines/")
    um_syms = _symbols("data/futures/um/monthly/klines/")
    spot = _fill_gaps("data/spot/daily/klines/", _klines("data/spot/monthly/klines/", spot_syms))
    _write(spot, "spot_1d")
    um = _fill_gaps("data/futures/um/daily/klines/", _klines("data/futures/um/monthly/klines/", um_syms))
    _write(um, "um_1d")
    fund = _funding(um_syms)
    _write(fund, "funding")
    parts = []                                                   # carry file: spreads and funding only, every year
    for sym in ("BTCUSDT", "ETHUSDT"):
        s = spot[spot["symbol"] == sym].set_index("date")["close"].pct_change()
        p = um[um["symbol"] == sym].set_index("date")["close"].pct_change()
        f = fund[fund["symbol"] == sym].set_index("date")["funding"]
        c = pd.concat({"spread_ret": s - p, "funding": f}, axis=1).dropna().reset_index()
        c.insert(1, "symbol", sym)
        parts.append(c)
    pd.concat(parts).to_csv(DATA / "carry_btc_eth.csv.gz", index=False)
    (DATA / "symbols_spot.txt").write_text("\n".join(spot_syms) + "\n")
    (DATA / "symbols_um.txt").write_text("\n".join(um_syms) + "\n")
    print("spot symbols", len(spot_syms), "rows", len(spot), "| perpetual symbols", len(um_syms), "rows", len(um),
          "| funding rows", len(fund))


# ---------------------------------------------------------------- loader (CHOOSE only)
def _load(name: str) -> pd.DataFrame:
    df = pd.read_csv(DATA / f"{name}_choose.csv.gz", parse_dates=["date"])
    if len(df) and df["date"].max() >= SEAL:
        raise Sealed(SEALED_TEXT)
    return df


def spot() -> pd.DataFrame:
    return _load("spot_1d")


def um() -> pd.DataFrame:
    return _load("um_1d")


def funding() -> pd.DataFrame:
    return _load("funding")


def carry() -> pd.DataFrame:
    """BTC and ETH: daily spot-minus-perpetual return and funding, every year (no price; see PREREG_C1.md)."""
    return pd.read_csv(DATA / "carry_btc_eth.csv.gz", parse_dates=["date"])


def all_symbols(kind: str = "spot") -> set[str]:
    return set((DATA / f"symbols_{kind}.txt").read_text().split())


def check() -> None:
    for name in ("spot_1d", "um_1d", "funding"):
        d = _load(name)
        per = d.groupby("symbol")["date"].agg(["min", "max", "size"])
        print(name, "CHOOSE: symbols", len(per), "rows", len(d), "first", d["date"].min().date(), "last", d["date"].max().date())
    c = carry()
    print("carry rows", c.groupby("symbol")["date"].agg(["min", "max", "size"]).to_string())


if __name__ == "__main__":
    {"download": download, "check": check}[sys.argv[1]]()
