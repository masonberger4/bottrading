"""Profit lane BF1 (broad futures): free daily futures prices with TWO contracts a market, and THE LOADER for them.

    python3 runs/profit/bf_data.py download   # raw files into a scratch folder (every year, sealed years included)
    python3 runs/profit/bf_data.py build      # raw -> one small daily file a market under DATA (the lane reads only these)
    python3 runs/profit/bf_data.py check      # counts, dates, a formula check and extreme-day counts; NO return is printed

Source (free, answers from the cloud; standing rule 4): the price files kept in the open-source pysystemtrade project
(github.com/robcarver17/pysystemtrade, folder data/futures): for each market `multiple_prices_csv` holds the price of the
HELD contract (PRICE), of the contract next to it on the curve (CARRY) and their contract months, and
`adjusted_prices_csv` holds the back-adjusted series of the held contract. Origin of the prices: Barchart daily closes
for the older years and Interactive Brokers snapshots later. `csvconfig` gives point sizes, roll cycles and half-spread
estimates. Downloaded 2026-12-03; the files end 2024-03-28.

Faults (stated in PREREG_BF1.md): not an exchange file; the held contract is not always the front one (crude is held in
December only, corn and wheat in December, soybeans in November); the CARRY price is missing on some days; mixed
timestamps (the last observation of a day is used).

The seal is the lane's: raw and daily files hold every year, and the loaders return PRICES of every date (a price is an
input). A module that turns prices into returns of a RULE must keep CHOOSE dates only for anything it computes from
weights, prints, saves or scores (`bf_rules` does). Only this module names the data folder.
"""
from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path("/mnt/project-files/mentorship/data/pst_futures")
BASE = "https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/data/futures"

ENERGY = ("CRUDE_W", "GAS_US", "HEATOIL", "GASOILINE")
METALS = ("GOLD", "SILVER", "COPPER", "PLAT", "PALLAD")
GRAINS = ("CORN", "WHEAT", "REDWHEAT", "SOYBEAN", "SOYMEAL", "SOYOIL")
LIVESTOCK = ("LIVECOW", "LEANHOG", "FEEDCOW")
SOFTS = ("COFFEE", "SUGAR11", "COTTON2", "COCOA")
COMMOD = ENERGY + METALS + GRAINS + LIVESTOCK + SOFTS                       # 22
RATES = ("US2", "US5", "US10", "US20", "BUND", "BOBL", "SHATZ", "GILT", "JGB", "CAD10")
FX = ("EUR", "JPY", "GBP", "AUD", "CAD", "CHF", "NZD", "MXP")
EQUITY = ("SP500", "NASDAQ", "DOW", "SP400", "DAX", "FTSE100", "HANG")
UNIVERSE = COMMOD + RATES + FX + EQUITY                                     # 47
SECTOR = {**{m: "energy" for m in ENERGY}, **{m: "metals" for m in METALS}, **{m: "grains" for m in GRAINS},
          **{m: "livestock" for m in LIVESTOCK}, **{m: "softs" for m in SOFTS}, **{m: "rates" for m in RATES},
          **{m: "fx" for m in FX}, **{m: "equity" for m in EQUITY}}
# markets with a micro or mini contract a small account can hold (PREREG_BF1.md, the small-account row)
SMALL = ("SP500", "NASDAQ", "DOW", "GOLD", "SILVER", "COPPER", "CRUDE_W", "GAS_US", "HEATOIL", "GASOILINE",
         "CORN", "WHEAT", "SOYBEAN", "SOYMEAL", "SOYOIL", "EUR", "JPY", "GBP", "AUD", "CAD", "CHF",
         "US2", "US5", "US10")
SMALL_COMMOD = tuple(m for m in SMALL if m in COMMOD)                       # 12

CHOOSE = (("2010-01-01", "2014-01-01"), ("2019-01-01", "2023-01-01"))       # scored days, [start, end)
WARM = ("2009-01-01", "2010-01-01")                                         # computed for scaling only, never scored
USD_COMMISSION = 2.50                                                       # a full-size contract a side, with fees
NONUSD_COMM_BP = 0.2
FLOOR_BP = 0.5


class Sealed(Exception):
    pass


def in_choose(idx) -> np.ndarray:
    idx = pd.DatetimeIndex(idx)
    m = np.zeros(len(idx), bool)
    for a, b in CHOOSE:
        m |= (idx >= a) & (idx < b)
    return m


def in_live(idx) -> np.ndarray:
    """CHOOSE days plus the 2009 warm-up year: the only days on which a rule's return may be computed."""
    idx = pd.DatetimeIndex(idx)
    return in_choose(idx) | ((idx >= WARM[0]) & (idx < WARM[1]))


def guard(x):
    """Refuse a scored series or frame with a date outside CHOOSE."""
    if len(x) and not in_choose(x.index).all():
        raise Sealed("a row dated outside 2010-13 and 2019-22 reached a scored table")
    return x


def _bday(ts: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Calendar date of a timestamp; Saturday and Sunday rows belong to the following Monday."""
    d = ts.normalize()
    wd = d.dayofweek
    return d + pd.to_timedelta(np.where(wd == 5, 2, np.where(wd == 6, 1, 0)), unit="D")


def download(raw: Path) -> None:
    for kind in ("multiple", "adjusted"):
        (raw / kind).mkdir(parents=True, exist_ok=True)
        for m in UNIVERSE:
            f = raw / kind / f"{m}.csv"
            if not f.exists():
                urllib.request.urlretrieve(f"{BASE}/{kind}_prices_csv/{m}.csv", f)
    (raw / "csvconfig").mkdir(exist_ok=True)
    for n in ("instrumentconfig", "rollconfig", "spreadcosts"):
        f = raw / "csvconfig" / f"{n}.csv"
        if not f.exists():
            urllib.request.urlretrieve(f"{BASE}/csvconfig/{n}.csv", f)


def build(raw: Path) -> None:
    """One file a market: a row a business day with the held contract's last price, the last row of the day on which
    both contracts have a price (for carry and the two-contract returns), and the back-adjusted price."""
    (DATA / "daily").mkdir(parents=True, exist_ok=True)
    sums = []
    for m in UNIVERSE:
        f = raw / "multiple" / f"{m}.csv"
        sums.append((m, hashlib.sha256(f.read_bytes()).hexdigest()[:16],
                     hashlib.sha256((raw / "adjusted" / f"{m}.csv").read_bytes()).hexdigest()[:16]))
        mp = pd.read_csv(f, parse_dates=["DATETIME"]).set_index("DATETIME").sort_index()
        mp.index = _bday(mp.index)
        px = mp[mp["PRICE"].notna()].groupby(level=0).last()[["PRICE", "PRICE_CONTRACT"]]
        both = mp[mp["PRICE"].notna() & mp["CARRY"].notna()].groupby(level=0).last()
        both = both[["PRICE", "PRICE_CONTRACT", "CARRY", "CARRY_CONTRACT"]].rename(
            columns={"PRICE": "P2", "PRICE_CONTRACT": "P2_CONTRACT", "CARRY": "C2", "CARRY_CONTRACT": "C2_CONTRACT"})
        ad = pd.read_csv(raw / "adjusted" / f"{m}.csv", parse_dates=["DATETIME"]).set_index("DATETIME").sort_index()
        ad.index = _bday(ad.index)
        ad = ad.iloc[:, 0].dropna().groupby(level=0).last().rename("ADJ")
        out = px.join(both, how="left").join(ad, how="left")
        out.index.name = "date"
        out.to_csv(DATA / "daily" / f"{m}.csv")
    cfg = pd.read_csv(raw / "csvconfig" / "instrumentconfig.csv").merge(
        pd.read_csv(raw / "csvconfig" / "rollconfig.csv"), on="Instrument", how="left").merge(
        pd.read_csv(raw / "csvconfig" / "spreadcosts.csv"), on="Instrument", how="left")
    cfg[cfg["Instrument"].isin(UNIVERSE)].to_csv(DATA / "config.csv", index=False)
    pd.DataFrame(sums, columns=["market", "sha256_multiple", "sha256_adjusted"]).to_csv(DATA / "source_sha256.csv",
                                                                                   index=False)


def market(m: str) -> pd.DataFrame:
    return pd.read_csv(DATA / "daily" / f"{m}.csv", parse_dates=["date"]).set_index("date")


def config() -> pd.DataFrame:
    return pd.read_csv(DATA / "config.csv").set_index("Instrument")


def _months(c: pd.Series) -> pd.Series:
    """Contract id YYYYMM00 -> months since year 0."""
    y = (c // 10000).astype("Int64")
    mo = ((c // 100) % 100).astype("Int64")
    return (y * 12 + mo).astype("float")


def panel(markets=UNIVERSE) -> dict:
    """Frames on one business-day index (days on which at least 20 of the 47 markets have a price):
    ret    daily return of the held contract = change of the back-adjusted price / yesterday's held-contract price
           (0 on a market's own holiday inside its life, NaN before its first and after its last price)
    price  the held contract's price, forward filled inside its life
    roll   True on the day the held contract changes
    carry  annualised roll yield of the day = (near price / far price - 1) / years between the two contracts
           (positive = backwardation = a long earns it); NaN when the two prices are not both there
    lnn, lnf  log return of the nearer / of the farther contract between consecutive two-price days with the same
           two contracts (NaN otherwise); dnf = lnn - lnf
    """
    raw = {m: market(m) for m in UNIVERSE}
    days = pd.concat([d["PRICE"].rename(m) for m, d in raw.items()], axis=1, sort=True).notna().sum(axis=1)
    idx = days.index[(days >= 20) & (days.index.dayofweek < 5)]
    out = {k: {} for k in ("ret", "price", "roll", "carry", "lnn", "lnf", "dnf")}
    for m in markets:
        d = raw[m]
        d = d[d.index.isin(idx)]
        ok = d["ADJ"].notna()
        r = (d.loc[ok, "ADJ"].diff() / d.loc[ok, "PRICE"].shift(1))
        life = (idx >= d.index[ok][0]) & (idx <= d.index[ok][-1])
        r = r.reindex(idx).fillna(0.0).where(life)
        r[idx == d.index[ok][0]] = np.nan
        out["ret"][m] = r
        out["price"][m] = d["PRICE"].reindex(idx).ffill().where(life)
        pc = d["PRICE_CONTRACT"].reindex(idx).ffill()
        out["roll"][m] = (pc.diff().fillna(0.0) != 0) & life
        b = d[d["P2"].notna() & d["C2"].notna()]
        mp_, mc_ = _months(b["P2_CONTRACT"]), _months(b["C2_CONTRACT"])
        near = b["C2"].where(mc_ < mp_, b["P2"])
        far = b["P2"].where(mc_ < mp_, b["C2"])
        yrs = (mp_ - mc_).abs() / 12.0
        okp = (near > 0) & (far > 0) & (yrs > 0)
        out["carry"][m] = ((near / far - 1.0) / yrs).where(okp).reindex(idx)
        same = (b["P2_CONTRACT"].diff() == 0) & (b["C2_CONTRACT"].diff() == 0) & okp & okp.shift(1, fill_value=False)
        out["lnn"][m] = np.log(near / near.shift(1)).where(same).reindex(idx)
        out["lnf"][m] = np.log(far / far.shift(1)).where(same).reindex(idx)
        out["dnf"][m] = out["lnn"][m] - out["lnf"][m]
    return {k: pd.DataFrame(v, index=idx) for k, v in out.items()}


def cost_bp(price: pd.DataFrame) -> pd.DataFrame:
    """Cost of one side, in bp of the traded value, from the price traded that day: the half-spread estimate plus
    $2.50 a full-size contract (0.2 bp for a contract not quoted in dollars), never less than 0.5 bp."""
    cfg = config()
    out = {}
    for m in price.columns:
        half = float(cfg.at[m, "SpreadCost"])
        mult = float(cfg.at[m, "Pointsize"])
        spread_bp = half / price[m] * 1e4
        comm_bp = (USD_COMMISSION / (price[m] * mult) * 1e4) if cfg.at[m, "Currency"] == "USD" else NONUSD_COMM_BP
        out[m] = (spread_bp + comm_bp).clip(lower=FLOOR_BP)
    return pd.DataFrame(out, index=price.index)


def check() -> None:
    p = panel()
    idx = p["ret"].index
    print(f"business days {len(idx)}  {idx[0].date()}..{idx[-1].date()}  markets {p['ret'].shape[1]}")
    ch = in_choose(idx)
    rows = []
    c = cost_bp(p["price"])
    for m in UNIVERSE:
        r = p["ret"][m]
        sd = r.ewm(com=60, min_periods=60).std().shift(1)
        d = market(m)
        both = d["ADJ"].notna() & d["PRICE"].notna()
        same = d.loc[both, "PRICE_CONTRACT"].diff() == 0
        gap = (d.loc[both, "ADJ"].diff() - d.loc[both, "PRICE"].diff()).abs()[same]
        rows.append(dict(market=m, sector=SECTOR[m], first=str(r.first_valid_index().date()),
                         days_choose=int(r[ch].notna().sum()), carry_days_choose=int(p["carry"][m][ch].notna().sum()),
                         dnf_days_choose=int(p["dnf"][m][ch].notna().sum()), rolls_choose=int(p["roll"][m][ch].sum()),
                         price_le0=int((p["price"][m] <= 0).sum()),
                         extreme_gt10sd=int(((r.abs() > 10 * sd) & ch).sum()),
                         adj_formula_bad=int((gap > 1e-6 * d.loc[both, "PRICE"].abs()[same] + 1e-9).sum()),
                         cost_bp_2010=round(float(c[m]["2010"].median()), 2),
                         cost_bp_2022=round(float(c[m]["2022"].median()), 2)))
    pd.set_option("display.width", 220)
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    raw = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/bf_raw")
    if cmd == "download":
        download(raw)
    elif cmd == "build":
        build(raw)
    else:
        check()
