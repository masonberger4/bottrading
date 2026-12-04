"""Crypto lane C1: THE ONE LOOK at the sealed years (2023-01-01..2026-10-31) for M1 and T1, frozen together.

Approved by the coordinator 2026-12-03 21:19 UTC. Pass lines: PREREG_C1.md (M1's in "The lane's rule", T1's in
"T1's pass line for the look", both on mentorship at 559bb25 before this file existed). The readings of those lines
that this script uses are in PREREG_C1.md, "The look: readings, rows and one note", pushed with this file BEFORE it ran.

    python3 runs/profit/crypto/look_c1.py dry     # CHOOSE files only: the builders must reproduce results/c1_daily.csv
    python3 runs/profit/crypto/look_c1.py look    # reads the *_sealed files. Runs ONCE: refuses if its result exists

Nothing is chosen here: universe, sort length, tranches and costs are score_c1.py's, through the same functions.
The sealed bars are read through the loader's folder (crypto_data.DATA); the loader itself still has no function for them.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import crypto_data as CD  # noqa: E402
import score_c1 as S  # noqa: E402
import xmom as X  # noqa: E402

OUT = HERE / "results"
RESULT = OUT / "look_c1_result.json"
SEAL = CD.SEAL
END = pd.Timestamp("2026-10-31")            # last day both the spot and the perpetual files hold
CHOOSE_M1_SHARPE, T1_SHARPE_LINE = 1.035, 0.62
C_US = 0.0040                                # a small US account's fee a side (Kraken Pro, Coinbase Advanced), as in C1

# Perpetuals that are not coins (written from NAMES and first-listing DATES only, before the look; see the pre-registration).
# From 2025-12 Binance lists perpetuals on metals, oil, shares, funds and private companies. A perpetual first listed on or
# after TRADFI_FROM is excluded by type when its name is below or when name + "B" is one of the spot tokenised stocks.
TRADFI_FROM = pd.Timestamp("2025-12-01")
TRADFI = set("""XAU XAG XPT XPD COPPER CL NATGAS BZ USDBRL USDEX
EWJ MU DIS CSCO HD UBER WMT V NVO SLX EWT NOW ONDS IWM BX EBAY URNM COST RIVN XLE EWZ DKNG LRCX SONY KLAC CIEN TER CAT TTWO
TXN STRC XBI SNOW VRT TZA SOFI PANW TBT BITO KO GDX NET SHOP MRK MARA IONQ TEM DDOG TEAM TSLL GTLB NVDL ZS BYD APLD PATH ANET
HUT RUM OKLO CVNA XOM TWST UNH MP CRML BWET ACN NKE MCD VKTX AKAM RDW SNPS MSTU CEG IBKR BAC STM ABBV EIDO EQT MELI AMGN OXY
PFE SMR EWZS FRHC IGV ETN IBIT SOXX CCJ AMDL NIO JNJ BILL FLEX QNTX STXX PAYP
HYUNDAI SAMSUNG SKHYNIX TENCENT HK0700 HK1810 POPMART MEITUAN KUAISHOU CSOPSAMSUNG2L CSOPSKHYNIX2L ZHONGJI KODEX200
LGELECTRONICS NAVER SAMSUNGEM HANMI HK0625 HK0992 XIAOMI HK1888 GIGADEV
OPENAI ANTHROPIC ZHIPU MINIMAX CXMT UNITREE OURA""".split())
# Names the author could not place from the name alone. They STAY IN as coins; any that enters the universe is printed.
UNSURE = set("BSB STAR CTR BBX ZEST BTW ARX CAP DATAIP DOS LYTE RAM PONS MOONSHOT CT ZCSH PREDICT ARTY O".split())


def _frame(name: str, sealed: bool) -> pd.DataFrame:
    df = {"spot_1d": CD.spot, "um_1d": CD.um, "funding": CD.funding}[name]()
    if sealed:
        s = pd.read_csv(CD.DATA / f"{name}_sealed.csv.gz", parse_dates=["date"])
        assert s["date"].min() >= SEAL
        df = pd.concat([df, s[s["date"] <= END]], ignore_index=True)
    return df


def build(sealed: bool) -> dict:
    """score_c1.score()'s series, from the CHOOSE files alone or from CHOOSE + SEALED (to END)."""
    syms = CD.all_symbols("spot")
    close, qv = X.panels(_frame("spot_1d", sealed), lambda s: CD.excluded(s, syms))
    assert "BTCUSDT#2" not in close.columns
    uni = X.universe(close, qv)
    days, days_late = X.live_days(uni), X.live_days(uni, 1)
    bil = S.bills(close.index)
    btc = close["BTCUSDT"].pct_change(fill_method=None)
    hi, lo = X.legs_xs(close, uni, 14)
    m1 = X.long_short(close, hi, lo, S.C_SPOT)
    late = X.long_short(close, hi, lo, S.C_SPOT, delay=1)
    long_leg = X.leg_pnl(close, hi, S.C_SPOT)

    um = _frame("um_1d", sealed)
    first = um.groupby("symbol")["date"].min()
    usyms = CD.all_symbols("um")

    def tradfi(s: str) -> bool:
        return first[s] >= TRADFI_FROM and (s[:-4] in TRADFI or s[:-4] + "B" in CD.TOKENISED_STOCKS)
    out_tradfi = sorted(s for s in first.index if tradfi(s))
    pc, pq = X.panels(um, lambda s: CD.excluded(s, usyms) or s in S.INDEX_PERPS or tradfi(s))
    f = _frame("funding", sealed).pivot(index="date", columns="symbol", values="funding")
    F = pd.DataFrame({c: f[c.split("#")[0]] if c.split("#")[0] in f.columns else np.nan for c in pc.columns}).reindex(pc.index)
    pu = X.universe(pc, pq)
    pdays = X.live_days(pu)
    pls = X.long_short(pc, *X.legs_xs(pc, pu, 14), S.C_PERP, funding=F)

    n = uni.sum(axis=1)
    up = uni & ((close / close.shift(28) - 1) > 0)
    t1 = X.leg_pnl(close, up, S.C_SPOT, denom=n.where(n > 0, 1))
    expo = (up.sum(axis=1) / n.where(n > 0)).fillna(0).rolling(X.HOLD).mean().shift(1)
    ctl = X.leg_pnl(close, uni, S.C_SPOT)

    def t1_at(mult: float) -> pd.Series:
        return (t1["gross"] - mult * t1["cost"] - bil * expo).reindex(days)

    def r6_at(mult: float) -> pd.Series:
        return (long_leg["gross"] - mult * long_leg["cost"] - btc).reindex(days)
    unsure_in = sorted({c for c in pu.columns[pu.any()] if c.split("#")[0][:-4] in UNSURE and first[c.split("#")[0]] >= TRADFI_FROM})
    return dict(
        days=days, pdays=pdays, m1=m1.reindex(days), late=late.reindex(days_late), pls=pls.reindex(pdays),
        M1=S.at_cost(m1, 1).reindex(days), M1x2=S.at_cost(m1, 2).reindex(days), M1us=S.at_cost(m1, C_US / S.C_SPOT).reindex(days),
        M1_day_late=S.at_cost(late, 1).reindex(days_late), M1_day_latex2=S.at_cost(late, 2).reindex(days_late),
        M1_long_minus_btc=r6_at(1), M1_long_minus_btcx2=r6_at(2), M1_long_minus_btc_us=r6_at(C_US / S.C_SPOT),
        M1_perp=S.at_cost(pls, 1).reindex(pdays), M1_perpx2=S.at_cost(pls, 2).reindex(pdays),
        T1=t1_at(1), T1x2=t1_at(2), T1us=t1_at(C_US / S.C_SPOT),
        control=(ctl["gross"] - ctl["cost"] - bil).reindex(days), control_x2=(ctl["gross"] - 2 * ctl["cost"] - bil).reindex(days),
        btc=btc.reindex(days), expo=expo.reindex(days), t1_cost=t1["cost"].reindex(days),
        tradfi_out=out_tradfi, unsure_in=unsure_in,
        spot_universe_size=n.reindex(days), perp_universe_size=pu.sum(axis=1).reindex(pdays))


def seam(b: dict) -> None:
    """The CHOOSE days of this build must equal the committed c1_daily.csv (same code, same data, same rows)."""
    old = pd.read_csv(OUT / "c1_daily.csv", index_col=0, parse_dates=True)
    for col in old.columns:
        new = b[col].reindex(old.index)
        assert np.allclose(new.to_numpy(float), old[col].to_numpy(float), rtol=0, atol=1e-10, equal_nan=True), f"seam: {col} differs on CHOOSE days"
    print(f"seam: {len(old.columns)} series equal the committed CHOOSE rows on {len(old)} days (to 1e-10)")


def alpha_nw(y: pd.Series, m: pd.Series, lags: int = 7) -> float:
    """t of the alpha with Newey-West errors (printed beside the plain one, which is the judged one, as on CHOOSE)."""
    df = pd.concat([y, m], axis=1).dropna()
    Xm = np.c_[np.ones(len(df)), df.iloc[:, 1].to_numpy()]
    yv = df.iloc[:, 0].to_numpy()
    b = np.linalg.lstsq(Xm, yv, rcond=None)[0]
    u = (yv - Xm @ b)[:, None] * Xm
    Sm = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        Sm += (1 - k / (lags + 1)) * (g + g.T)
    XtXi = np.linalg.inv(Xm.T @ Xm)
    return round(float(b[0] / np.sqrt((XtXi @ Sm @ XtXi)[0, 0])), 2)


def cut(x: pd.Series, a=SEAL, z=END) -> pd.Series:
    return x[(x.index >= a) & (x.index <= z)].dropna()


def look() -> None:
    if RESULT.exists():
        raise SystemExit("the look has been run: read results/look_c1_result.json (it is not run again)")
    b = build(sealed=True)
    seam(b)                                                     # nothing sealed is printed before this passes
    sl = lambda k: cut(b[k])                                    # noqa: E731  SEALED days
    al = lambda k: cut(b[k], pd.Timestamp("2000-01-01"))        # noqa: E731  CHOOSE + SEALED days
    ch = lambda k: cut(b[k], pd.Timestamp("2000-01-01"), SEAL - pd.Timedelta(days=1))  # noqa: E731

    def row(name: str, k: str, k2: str | None = None) -> dict:
        x = sl(k)
        r = dict(name=name, **S.stats(x))
        if k2:
            r["t_2x"] = S.stats(sl(k2))["t"]
        r["all_days"], r["all_sharpe"], r["all_t"], r["all_t_nw"] = (S.stats(al(k))[q] for q in ("days", "sharpe", "t", "t_nw"))
        sd0 = ch(k).std(ddof=1)                                 # dollars when the size is set on the CHOOSE years' swings
        usd = x / sd0 * 1000.0
        eq = usd.cumsum()
        r["usd_year_choose_size"], r["dd_choose_size"] = round(float(usd.sum() / (len(x) / 365))), round(float((eq - eq.cummax().clip(lower=0)).min()))
        r["by_year_usd"] = {str(y): round(float(v)) for y, v in (x / x.std(ddof=1) * 1000).groupby(x.index.year).sum().items()}
        return r

    rows = [
        row("SEALED LOOK: M1 momentum across coins, 14-day sort, top 30 spot, 15 bp a side", "M1", "M1x2"),
        row("SEALED LOOK: M1 a day late", "M1_day_late", "M1_day_latex2"),
        row("SEALED LOOK: M1 long side minus bitcoin (US-tradable shape)", "M1_long_minus_btc", "M1_long_minus_btcx2"),
        row("SEALED LOOK: M1 on perpetuals with funding, 8 bp a side", "M1_perp", "M1_perpx2"),
        row("SEALED LOOK: T1 trend, hold each coin when its 28-day return is above zero (excess of bills; US-tradable)", "T1", "T1x2"),
        row("SEALED LOOK: control, hold the universe in equal dollars (excess of bills)", "control"),
    ]
    m1, t1 = rows[0], rows[4]
    # M1's line (PREREG_C1.md, "The lane's rule")
    m1_lines = {
        "1 net return positive at twice the costs (SEALED)": [round(float(sl("M1x2").mean() * 365 * 100), 2), bool(sl("M1x2").mean() > 0)],
        f"2 Sharpe at least half the CHOOSE Sharpe ({CHOOSE_M1_SHARPE / 2:.4f}) (SEALED)": [m1["sharpe"], bool(m1["sharpe"] >= CHOOSE_M1_SHARPE / 2)],
        "3 t >= 2 on CHOOSE and SEALED together": [m1["all_t"], bool(m1["all_t"] >= 2)],
    }
    # T1's line (PREREG_C1.md, "T1's pass line for the look")
    a2 = S.alpha_t(sl("T1x2"), sl("control"))                   # T1 at twice the costs against the control at its standard costs
    a_all = S.alpha_t(al("T1"), al("control"))
    t1_lines = {
        "1 alpha against the control positive at twice the costs (SEALED)": [a2, bool(a2["alpha_yr_pct"] > 0)],
        f"2 Sharpe at least {T1_SHARPE_LINE} (SEALED)": [t1["sharpe"], bool(t1["sharpe"] >= T1_SHARPE_LINE)],
        "3 alpha t >= 2 on CHOOSE and SEALED together": [a_all, bool(a_all["alpha_t"] >= 2)],
    }
    m1["verdict"] = "PASSED the look" if all(v[1] for v in m1_lines.values()) else "FAILED the look: " + "; ".join(k for k, v in m1_lines.items() if not v[1])
    t1["verdict"] = "PASSED the look" if all(v[1] for v in t1_lines.values()) else "FAILED the look: " + "; ".join(k for k, v in t1_lines.items() if not v[1])

    g = b["m1"]
    g = g[(g.index >= SEAL) & (g.index <= END)]
    p = b["pls"]
    p = p[(p.index >= SEAL) & (p.index <= END)]
    a = sl("M1")
    extra = {
        "window": [str(a.index[0].date()), str(a.index[-1].date()), len(a)],
        "M1 lines": m1_lines, "T1 lines": t1_lines,
        "M1 gross (no costs)": S.stats(g["gross"]),
        "M1 cost a year, percent of $1 a side": round(float(g["cost"].mean() * 365 * 100), 2),
        "M1 break-even cost, bp a side": round(float(g["gross"].mean() / (g["cost"].mean() / S.C_SPOT) * 1e4), 1),
        "M1 at 40 bp a side": S.stats(sl("M1us")),
        "M1 long side alone (net, before bills)": S.stats(g["long"]), "M1 short side alone (net)": S.stats(g["short"]),
        "M1 long side, short side, bitcoin: mean bp a day": [round(float(g["long"].mean() * 1e4), 2), round(float(g["short"].mean() * 1e4), 2), round(float(sl("btc").mean() * 1e4), 2)],
        "M1 percent a year on $1 a side, yearly swing, worst week %, worst drawdown %":
            [m1["ann_ret_pct"], m1["ann_vol_pct"], round(float(a.rolling(7).sum().min() * 100), 1), round(float((a.cumsum() - a.cumsum().cummax()).min() * 100), 1)],
        "M1 correlation with bitcoin, with the control, with T1": [round(float(a.corr(sl("btc"))), 3), round(float(a.corr(sl("control"))), 3), round(float(a.corr(sl("T1"))), 3)],
        "M1 long side minus bitcoin at 40 bp a side": S.stats(sl("M1_long_minus_btc_us")),
        "M1 long side minus bitcoin, against bitcoin": S.alpha_t(sl("M1_long_minus_btc"), sl("btc")),
        "perpetual row: gross, funding earned a year %, cost a year %":
            [S.stats(p["gross"]), round(float(p["fund"].mean() * 365 * 100), 2), round(float(p["cost"].mean() * 365 * 100), 2)],
        "T1 against the control, SEALED, standard costs": S.alpha_t(sl("T1"), sl("control")),
        "T1 against the control, SEALED, both at twice the costs (description)": S.alpha_t(sl("T1x2"), cut(b["control_x2"])),
        "T1 alpha t, Newey-West 7 lags: SEALED, CHOOSE + SEALED": [alpha_nw(sl("T1"), sl("control")), alpha_nw(al("T1"), al("control"))],
        "T1 at 40 bp a side (SEALED)": S.stats(sl("T1us")),
        "T1 at 40 bp a side against the control at 15 bp (SEALED)": S.alpha_t(sl("T1us"), sl("control")),
        "T1 share of the universe held (mean), cost a year %": [round(float(sl("expo").mean()), 3), round(float(sl("t1_cost").mean() * 365 * 100), 2)],
        "T1 percent a year, yearly swing, worst drawdown % of $1": [t1["ann_ret_pct"], t1["ann_vol_pct"], round(float((sl("T1").cumsum() - sl("T1").cumsum().cummax()).min() * 100), 1)],
        "control percent a year, yearly swing, worst drawdown % of $1": [rows[5]["ann_ret_pct"], rows[5]["ann_vol_pct"], round(float((sl("control").cumsum() - sl("control").cumsum().cummax()).min() * 100), 1)],
        "bitcoin percent a year (SEALED, before bills)": round(float(sl("btc").mean() * 365 * 100), 1),
        "universe size (mean): spot, perpetuals": [round(float(cut(b["spot_universe_size"]).mean()), 1), round(float(cut(b["perp_universe_size"]).mean()), 1)],
        "perpetuals excluded as not coins (count)": len(b["tradfi_out"]), "unsure names that entered the perpetual universe": b["unsure_in"],
    }
    cols = ["name", "days", "sharpe", "t", "t_nw", "t_2x", "usd_year", "usd_total", "dd", "usd_year_choose_size", "dd_choose_size",
            "ann_ret_pct", "ann_vol_pct", "all_days", "all_sharpe", "all_t", "all_t_nw", "verdict"]
    tab = pd.DataFrame(rows).reindex(columns=cols)
    pd.set_option("display.width", 320)
    pd.set_option("display.max_colwidth", 70)
    print(tab.to_string(index=False))
    print(json.dumps({"by year ($ at $1k risk a day)": {r["name"]: r["by_year_usd"] for r in rows}, **extra}, indent=1, default=str))
    OUT.mkdir(exist_ok=True)
    tab.to_csv(OUT / "look_c1_rows.csv", index=False)
    RESULT.write_text(json.dumps({"rows": rows, "extra": extra, "perpetuals excluded as not coins": b["tradfi_out"]}, indent=1, default=str))
    pd.DataFrame({k: sl(k) for k in ("M1", "M1_day_late", "M1_long_minus_btc", "M1_perp", "T1", "control")}).to_csv(OUT / "look_c1_daily.csv")

    reg = HERE.parent / "registry.csv"
    if "CL0001" not in reg.read_text():
        with reg.open("a", newline="") as f:
            w = csv.writer(f)
            for k, r in enumerate(rows):
                w.writerow([f"CL{1 + k:04d}", "2026-12-03", "C1 look (559bb25)", r["name"], "2023-01..2026-10 (crypto's sealed years)", r["days"], r["sharpe"],
                            r["t"], r["t_nw"], r.get("t_2x", ""), "", "", r["usd_year"], r["usd_total"], r["dd"],
                            "look: pass line" if k in (0, 4) else "no", r.get("verdict", "reported")])


def dry() -> None:
    b = build(sealed=False)
    seam(b)
    print("CHOOSE only: perpetuals excluded as not coins", len(b["tradfi_out"]), "(must be 0) | unsure in universe", b["unsure_in"])
    assert not b["tradfi_out"]


if __name__ == "__main__":
    {"dry": dry, "look": look}[sys.argv[1]]()
