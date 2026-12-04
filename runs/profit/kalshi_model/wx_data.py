"""Weather side of the Kalshi model lane (thread "Price Kalshi contracts with forecast models", prefix KM).

Free archives of the Iowa Environmental Mesonet (IEM), no account:
  - station guidance as issued (GFS MOS "GFS", NAM MOS "NAM", National Blend text "NBS"): every run, with its run time
  - the NWS daily climate report (CLI), the report the contracts name as their source: the day's high

    python -m runs.profit.kalshi_model.wx_data mos     # guidance, 2020-07..2025-12
    python -m runs.profit.kalshi_model.wx_data cli     # climate reports, 2020..2025

SEAL: nothing dated 2026 is requested (PREREG_KM1.md). Raw files live outside the repo (RAW).
"""
from __future__ import annotations

import io
import json
import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests

RAW = Path(os.environ.get("KALSHI_WX_RAW", "/mnt/project-files/mentorship/data/kalshi_wx/"))
LAST = os.environ.get("KM_LAST", "2025-12-31")   # last local day read; 2026 is sealed unless a look sets this
MODELS = ("GFS", "NAM", "NBS")
# city key -> (station, hours behind UTC in local STANDARD time; the climate day is midnight to midnight standard)
CITIES = {
    "NY": ("KNYC", 5), "CHI": ("KMDW", 6), "MIA": ("KMIA", 5), "AUS": ("KAUS", 6),
    "DEN": ("KDEN", 7), "PHIL": ("KPHL", 5), "LAX": ("KLAX", 8), "HOU": ("KHOU", 6),
}

_s = requests.Session()
_s.headers["User-Agent"] = "research-client"


def _get(url: str, params: dict, tries: int = 60) -> requests.Response:
    wait = 6.0
    for i in range(tries):
        try:
            r = _s.get(url, params=params, timeout=300)
            if r.status_code == 200:
                return r
            last = f"{r.status_code} {r.text[:80]}"
        except requests.RequestException as e:
            last = repr(e)[:120]
        print(f"  retry {i} {params}: {last}", flush=True)
        time.sleep(wait)
        wait = min(wait * 1.5, 90)
    raise RuntimeError(f"{url} {params}: gave up")


def download_mos(first: str = "2020-07-01", pace: float = 4.0, models=("NBS", "GFS", "NAM")) -> None:
    """One csv.gz per station, model and half year. A file is written once, complete."""
    out = RAW / "mos"
    out.mkdir(parents=True, exist_ok=True)
    end = pd.Timestamp(LAST) + pd.Timedelta(days=1)
    edges = list(pd.date_range(first, end, freq="6MS"))
    if edges[-1] < end:
        edges.append(end)                                    # a part half-year, only ever asked for by a look
    for model in models:                                 # the blend first: it is the one the model uses
        for city, (st, _) in CITIES.items():
            for a, b in zip(edges[:-1], edges[1:]):
                f = out / f"{st}_{model}_{a:%Y%m}.csv.gz"
                if f.exists():
                    continue
                t0 = time.time()
                r = _get("https://mesonet.agron.iastate.edu/cgi-bin/request/mos.py",
                         {"station": st, "model": model, "sts": f"{a:%Y-%m-%d}T00:00Z",
                          "ets": f"{b:%Y-%m-%d}T00:00Z", "format": "csv"})
                df = pd.read_csv(io.StringIO(r.text), low_memory=False)
                mx = "txn" if "txn" in df.columns else None
                keep = pd.DataFrame({"runtime": df["runtime"], "ftime": df["ftime"], "tmp": df.get("tmp")})
                nx = df["n_x"] if "n_x" in df.columns else pd.Series(float("nan"), index=df.index)
                if mx:
                    nx = nx.where(nx.notna(), df[mx]) if "n_x" in df.columns else df[mx]
                keep["n_x"] = nx
                keep["xnd"] = df["xnd"] if "xnd" in df.columns else float("nan")
                tmp = f.with_suffix(".tmp")
                keep.to_csv(tmp, index=False, compression="gzip")
                tmp.rename(f)
                print(f"{f.name}: {len(keep)} rows, {time.time() - t0:.0f}s", flush=True)
                time.sleep(pace)


def download_cli() -> None:
    out = RAW / "cli"
    out.mkdir(parents=True, exist_ok=True)
    for city, (st, _) in CITIES.items():
        for year in range(2020, int(LAST[:4]) + 1):
            f = out / f"{st}_{year}.json"
            if f.exists() and year < int(LAST[:4]):
                continue                                     # the last year is asked again (it may have grown)
            r = _get("https://mesonet.agron.iastate.edu/json/cli.py", {"station": st, "year": year})
            rows = [{"valid": x["valid"], "high": x.get("high"), "high_time": x.get("high_time"),
                     "low": x.get("low"), "product": x.get("product")} for x in r.json()["results"]
                    if x["valid"] <= LAST]
            f.write_text(json.dumps(rows))
            print(f"{f.name}: {len(rows)} days", flush=True)
            time.sleep(3)


def load_cli() -> pd.DataFrame:
    """city, day (local standard date), high (whole deg F as reported)."""
    rows = []
    for city, (st, _) in CITIES.items():
        for f in sorted((RAW / "cli").glob(f"{st}_*.json")):
            for x in json.loads(f.read_text()):
                rows.append((city, x["valid"], x["high"]))
    d = pd.DataFrame(rows, columns=["city", "day", "high"])
    d["high"] = pd.to_numeric(d["high"], errors="coerce")
    d = d.dropna().drop_duplicates(["city", "day"], keep="last")
    d = d[d["day"] <= LAST]
    d["day"] = pd.to_datetime(d["day"])
    return d.reset_index(drop=True)


def load_mos(city: str, model: str) -> pd.DataFrame:
    st = CITIES[city][0]
    fs = sorted((RAW / "mos").glob(f"{st}_{model}_*.csv.gz"))
    d = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    d["runtime"] = pd.to_datetime(d["runtime"])
    d["ftime"] = pd.to_datetime(d["ftime"])
    return d.drop_duplicates(["runtime", "ftime"], keep="last")


if __name__ == "__main__":
    {"mos": download_mos, "cli": download_cli}[sys.argv[1]]()
