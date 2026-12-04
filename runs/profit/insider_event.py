"""Profit lane IN1: the insider-buying event builder (PREREG_IN1.md). Filings -> event streams -> eligible events and
their control picks. Positions and legs come from `earn_event.py` unchanged.

Nothing here computes a return of a traded position. Prices are read as signal input only (bars present, traded
value, the past 126-day return that sorts the control tiers).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import earn_event as EE
import insider_data as ID

MIN_VALUE = 5000.0
MAX_LAG_DAYS = 10
QUIET_DAYS = 30
CLUSTER_OWNERS = 3
CONTROL_PICKS = 3
CONTROL_EXCL_DAYS = 90
SEED = 20261203
LIVE_FROM = "20250101"


def _norm(s: str) -> str:
    return "".join(ch for ch in s.upper() if ch.isalnum())


def issuer_link(m: EE.Market) -> dict:
    """issuerCIK -> column of the price panel: the ticker on the issuer's latest filing, live in 2025+, Yahoo EQUITY."""
    iss = ID.issuer_symbols()
    iss["rows"] = iss["rows"].astype(int)
    iss = iss.sort_values(["issuerCIK", "last_filing", "rows"]).groupby("issuerCIK").tail(1)
    iss = iss[iss["last_filing"] >= LIVE_FROM]
    by_norm = {}
    for j, s in enumerate(m.syms):
        if m.equity[j]:
            by_norm.setdefault(_norm(s), []).append(j)
    link = {}
    for cik, sym in zip(iss["issuerCIK"], iss["symbol"]):
        c = by_norm.get(_norm(sym))
        if sym and c and len(c) == 1:
            link[cik] = c[0]
    return link


def qualifying(t: pd.DataFrame) -> pd.DataFrame:
    """One row per qualifying purchase filing: accession, issuerCIK, filing date, value."""
    p = t[(t["transactionCode"] == "P") & (t["type"] == "4") & (t["transactionAcquiredDisposedCode"] == "A")
          & ~t["equitySwapInvolved"].isin(["1", "1.0", "true"]) & (t["price"] > 0) & (t["shares"] > 0)
          & (t["m_isOfficer"] | t["m_isDirector"])].copy()
    p["value"] = p["shares"] * p["price"]
    g = p.groupby("accessionNumber").agg(issuerCIK=("issuerCIK", "first"), filing=("filing", "first"),
                                         value=("value", "sum"), last_t=("tdate", "max")).reset_index()
    lag = (g["filing"] - g["last_t"]).dt.days
    return g[(g["value"] >= MIN_VALUE) & (lag >= 0) & (lag <= MAX_LAG_DAYS)].reset_index(drop=True)


def opportunistic(q: pd.DataFrame, t: pd.DataFrame, own: pd.DataFrame) -> np.ndarray:
    """True for a qualifying filing with an owner who traded the issuer in each of the 3 preceding calendar years and
    in no single calendar month of all three (Cohen, Malloy, Pomorski)."""
    h = t[t["type"].str.startswith("4") & t["tdate"].notna()][["accessionNumber", "issuerCIK", "tdate"]]
    h = h.merge(own[["accessionNumber", "rptOwnerCik"]], on="accessionNumber")
    h["y"], h["mo"] = h["tdate"].dt.year, h["tdate"].dt.month
    ym = h.drop_duplicates(["rptOwnerCik", "issuerCIK", "y", "mo"])
    months = {}
    for o, c, y, mo in zip(ym["rptOwnerCik"], ym["issuerCIK"], ym["y"], ym["mo"]):
        months.setdefault((o, c, y), set()).add(mo)
    qo = q.merge(own[["accessionNumber", "rptOwnerCik"]], on="accessionNumber")
    flag = {}
    for a, o, c, y in zip(qo["accessionNumber"], qo["rptOwnerCik"], qo["issuerCIK"], qo["filing"].dt.year):
        ms = [months.get((o, c, y - k)) for k in (1, 2, 3)]
        ok = all(ms) and not (ms[0] & ms[1] & ms[2])
        flag[a] = flag.get(a, False) or bool(ok)
    return q["accessionNumber"].map(flag).fillna(False).to_numpy(bool)


def _thin(df: pd.DataFrame) -> pd.DataFrame:
    """Keep an event day if the symbol had no event day of the stream in the previous QUIET_DAYS calendar days."""
    df = df.drop_duplicates(["s", "date"]).sort_values(["s", "date"])
    gap = df.groupby("s")["date"].diff().dt.days
    return df[gap.isna() | (gap > QUIET_DAYS)]


def streams(m: EE.Market) -> dict:
    """ALL, CLUSTER, OPP: tables (s, d0, date) of thinned event days; plus ALL_RAW (every qualifying day, unthinned)."""
    t, own = ID.trades(), ID.owners()
    q = qualifying(t)
    link = issuer_link(m)
    n_q = len(q)
    q["opp"] = opportunistic(q, t, own)
    q["s"] = q["issuerCIK"].map(link)
    q = q.dropna(subset=["s"]).copy()
    q["s"] = q["s"].astype(int)
    q["d0"] = np.searchsorted(m.days.values, q["filing"].to_numpy())
    q = q[q["d0"] < len(m.days)].copy()
    q["date"] = m.days[q["d0"].to_numpy()]
    raw = q.drop_duplicates(["s", "date"])[["s", "d0", "date"]]
    # cluster days: 3+ different owners with a qualifying filing in the 30 calendar days up to and including the day
    qo = q.merge(own[["accessionNumber", "rptOwnerCik"]], on="accessionNumber")[["s", "filing", "rptOwnerCik"]]
    cl = []
    for s, g in qo.groupby("s"):
        f = g["filing"].to_numpy()
        o = g["rptOwnerCik"].to_numpy()
        for d in np.unique(f):
            w = (f <= d) & (f >= d - np.timedelta64(QUIET_DAYS, "D"))
            if len(set(o[w])) >= CLUSTER_OWNERS:
                cl.append((s, d))
    cl = pd.DataFrame(cl, columns=["s", "filing"])
    cl["d0"] = np.searchsorted(m.days.values, cl["filing"].to_numpy())
    cl = cl[cl["d0"] < len(m.days)].copy()
    cl["date"] = m.days[cl["d0"].to_numpy()]
    out = {"ALL": _thin(raw), "CLUSTER": _thin(cl[["s", "d0", "date"]]), "OPP": _thin(q.loc[q["opp"], ["s", "d0", "date"]]),
           "ALL_RAW": raw}
    out["counts"] = dict(qualifying_filings=int(n_q), linked_filings=int(len(q)), linked_issuers=int(q["s"].nunique()),
                         opportunistic_filings=int(q["opp"].sum()),
                         linked_by_year={str(y): int(v) for y, v in q.groupby(q["filing"].dt.year).size().items()})
    return out


def eligible(st: pd.DataFrame, m: EE.Market) -> pd.DataFrame:
    """E1's eligibility: bars on D0-1, D0, D0+1; 55+ bars in D0-61..D0-2; ADV >= $0.5M; D0+1 in CHOOSE."""
    n = len(m.days)
    c = st[(st["d0"] >= 128) & (st["d0"] + 1 < n)].copy()
    s, d0 = c["s"].to_numpy(), c["d0"].to_numpy()
    ok = m.has[d0 - 1, s] & m.has[d0, s] & m.has[d0 + 1, s] & m.choose[d0 + 1]
    adv = np.full(len(c), np.nan)
    for k in range(len(c)):
        if ok[k]:
            w = m.dvol[d0[k] - 61:d0[k] - 1, s[k]]
            good = np.isfinite(w)
            if good.sum() >= 55:
                adv[k] = np.median(w[good])
    c["adv"] = adv
    c = c[ok & np.isfinite(adv) & (adv >= EE.SMALL_LO)].copy()
    c["group"] = np.where(c["adv"] < EE.SMALL_HI, "SMALL", "BIG")
    c["next_d0"] = np.nan
    return c.sort_values(["d0", "s"]).reset_index(drop=True)


def tiers(m: EE.Market):
    """Monthly snapshot (first trading day of each month): ADV tier 0..3 and past-126-day return fifth 0..4 of every
    EQUITY symbol, -1 where it has none. Returns (month key per day, tier matrix, fifth matrix, adv matrix) by month."""
    months = m.days.to_period("M")
    first = np.nonzero(np.r_[True, months[1:] != months[:-1]])[0]
    key = {months[i]: k for k, i in enumerate(first)}
    T = np.full((len(first), len(m.syms)), -1, int)
    F = np.full((len(first), len(m.syms)), -1, int)
    A = np.full((len(first), len(m.syms)), np.nan)
    for k, i in enumerate(first):
        if i < 127:
            continue
        w = m.dvol[i - 60:i]
        bars = np.isfinite(w).sum(axis=0)
        with np.errstate(all="ignore"):
            adv = np.nanmedian(w, axis=0)
            past = m.adj[i - 1] / m.adj[i - 127] - 1.0
        ok = m.equity & (bars >= 55) & m.has[i - 127] & np.isfinite(adv) & (adv >= EE.SMALL_LO) & np.isfinite(past)
        tier = np.searchsorted(EE.COST_EDGES, adv, side="right")
        for tt in range(4):
            idx = np.nonzero(ok & (tier == tt))[0]
            if len(idx) < 5:
                continue
            rk = past[idx].argsort().argsort()
            T[k, idx] = tt
            F[k, idx] = (rk * 5) // len(idx)
        A[k] = adv
    return months, key, T, F, A


def controls(ev: pd.DataFrame, raw: pd.DataFrame, m: EE.Market, tr) -> tuple[pd.DataFrame, pd.DataFrame]:
    """For each event, 3 seeded picks from the same ADV tier and past-return fifth (month of D0), excluding symbols with
    a qualifying purchase day in the 90 calendar days up to D0. Returns (events that got picks, the control positions)."""
    months, key, T, F, A = tr
    recent = {}
    for s, d in zip(raw["s"].to_numpy(), raw["date"].to_numpy()):
        recent.setdefault(int(s), []).append(d)
    recent = {s: np.sort(np.array(v)) for s, v in recent.items()}
    rng = np.random.default_rng(SEED)
    keep, picks = [], []
    for k, (s, d0, grp) in enumerate(zip(ev["s"].to_numpy(), ev["d0"].to_numpy(), ev["group"].to_numpy())):
        mk = key[months[d0]]
        if T[mk, s] < 0:
            continue
        cand = np.nonzero((T[mk] == T[mk, s]) & (F[mk] == F[mk, s]))[0]
        day = m.days.values[d0]
        lo = day - np.timedelta64(CONTROL_EXCL_DAYS, "D")
        good = []
        for c in cand:
            r = recent.get(int(c))
            if r is not None:
                j = np.searchsorted(r, lo)
                if j < len(r) and r[j] <= day:
                    continue
            good.append(c)
        if len(good) < CONTROL_PICKS:
            continue
        keep.append(k)
        for c in rng.choice(np.array(good), CONTROL_PICKS, replace=False):
            picks.append((int(c), int(d0), float(A[mk, c]), grp))
    ctl = pd.DataFrame(picks, columns=["s", "d0", "adv", "group"])
    ctl["next_d0"] = np.nan
    return ev.iloc[keep].reset_index(drop=True), ctl
