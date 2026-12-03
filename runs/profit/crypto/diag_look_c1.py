"""Crypto lane C1: description of the look's perpetual row (after the look; changes nothing, chooses nothing).

    python3 runs/profit/crypto/diag_look_c1.py

Where the funding of the perpetual row came from (long side and short side, by year), how concentrated it was, and how
many days the two unplaced names (BSB, BTW) sat in the universe and in a fifth. Writes results/look_c1_diag.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import crypto_data as CD  # noqa: E402
import look_c1 as L  # noqa: E402
import score_c1 as S  # noqa: E402
import xmom as X  # noqa: E402


def main() -> None:
    um = L._frame("um_1d", True)
    first = um.groupby("symbol")["date"].min()
    usyms = CD.all_symbols("um")
    tradfi = lambda s: first[s] >= L.TRADFI_FROM and (s[:-4] in L.TRADFI or s[:-4] + "B" in CD.TOKENISED_STOCKS)  # noqa: E731
    pc, pq = X.panels(um, lambda s: CD.excluded(s, usyms) or s in S.INDEX_PERPS or tradfi(s))
    f = L._frame("funding", True).pivot(index="date", columns="symbol", values="funding")
    F = pd.DataFrame({c: f[c.split("#")[0]] if c.split("#")[0] in f.columns else np.nan for c in pc.columns}).reindex(pc.index)
    pu = X.universe(pc, pq)
    hi, lo = X.legs_xs(pc, pu, 14)
    a, b = X.leg_pnl(pc, hi, S.C_PERP, funding=F), X.leg_pnl(pc, lo, S.C_PERP, funding=F)
    w = (pc.index >= L.SEAL) & (pc.index <= L.END)
    net = (a["gross"] - a["fund"] - a["cost"]) + (-b["gross"] + b["fund"] - b["cost"])
    assert np.allclose(net[w], pd.read_csv(L.OUT / "look_c1_daily.csv", index_col=0, parse_dates=True)["M1_perp"], atol=1e-10)
    earned = (b["fund"] - a["fund"])[w]
    yr = lambda x: {str(y): round(float(v * 100), 1) for y, v in x[w].groupby(x[w].index.year).sum().items()}  # noqa: E731
    top = earned.sort_values(ascending=False)
    no_fund = (a["gross"] - a["cost"] - b["gross"] - b["cost"])[w]
    out = {
        "funding PAID by the long side, percent of $1 by year (negative = received)": yr(a["fund"]),
        "funding RECEIVED by the short side, percent of $1 by year": yr(b["fund"]),
        "share of the funding earned that came on the 20 best funding days of 1,400": round(float(top.iloc[:20].sum() / earned.sum()), 3),
        "perpetual row without any funding (price and costs only)": S.stats(no_fund),
        "mean daily funding of all universe coins, percent a year": round(float(F.where(pu)[w].mean(axis=1).mean() * 365 * 100), 1),
        "days in the universe / in the top fifth / in the bottom fifth": {
            c: [int(pu[c][w].sum()), int(hi[c][w].sum()), int(lo[c][w].sum())] for c in ("BSBUSDT", "BTWUSDT")},
    }
    print(json.dumps(out, indent=1))
    (L.OUT / "look_c1_diag.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
