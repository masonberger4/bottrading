"""Forward paper test of the loop's kept idea H0080 (runs/loop/ledger.csv): 15m breaker / inversion gap / fair value gap,
first touch from 09:30 to 15:30 New York, taken only when the engine's 09:30 daily draw bias points the same way.
Trade B of the loop: limit at the near edge, stop 0.20% of price away, target 2R, flat at 16:00, $5 a side.

    python3 runs/paper_h0080/run.py            # fetch new bars, add finished days to the ledger, write the report
    python3 runs/paper_h0080/run.py --no-fetch

Paper only: fills are simulated on the bars exactly as the loop's event table does it (runs/loop/events.py is imported,
not copied, so the rules cannot drift). No order is ever sent; there is no broker code here.
The ledger (STORE/trades.csv) only grows: a day is added once, after its 16:00 bar is stored, and never rewritten.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "loop"))
import events as E  # noqa: E402
import bias  # noqa: E402
import feed  # noqa: E402

SYMS = ("ES", "NQ", "YM")
TYPES = ("breaker", "ifvg", "fvg")
WARM = 5                    # sessions of 1m bars before the first counted day (a 15m array lives 3 sessions)
MIN_RTH = 0.90              # a day with fewer of its 09:30-16:00 1m bars than this is skipped and listed
RISK_USD = 1000.0
BACKTEST = dict(r=0.0392, per_day=17.08, usd_day=669.0, sd_day=9811.0)      # 2019-22, from the loop ledger row
COLS = ["sym", "date", "ts", "type", "dir", "top", "bottom", "entry", "stop", "target", "exit", "bars", "r", "cost", "r_net", "bias"]


def select(ev: pd.DataFrame, draw: pd.Series) -> pd.DataFrame:
    """The H0080 rows of an event table: "type in (breaker, ifvg, fvg) and tf == '15m' and b_draw == 1", real arrays only,
    not already inside the array when it became known (the loop's base filter)."""
    x = ev[(ev["ctrl"] == 0) & ~ev["pre"] & ev["type"].isin(TYPES) & (ev["tf"] == "15m") & (ev["mod"] >= 570)].copy()
    cal = pd.DatetimeIndex(x["ts"]).tz_localize(None).normalize()
    x["bias"] = draw.reindex(cal).fillna(0).to_numpy().astype(int)
    x["date"] = cal
    x = x[x["bias"] * x["dir"] == 1].copy()
    risk = E.FIX_PCT * x["entry"]
    x["stop"], x["target"] = x["entry"] - x["dir"] * risk, x["entry"] + 2 * x["dir"] * risk
    x = x.rename(columns={"r_b": "r", "cost_b": "cost", "exit_b": "exit", "bars_b": "bars"})
    x["r_net"] = x["r"] - x["cost"]
    return x[COLS].sort_values("ts")


def day_trades(sym: str, df1: pd.DataFrame, df5: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """(H0080 trades, share of RTH 1m bars present per calendar day) from a 1m frame and the joined 5m frame."""
    load = E.load
    E.load = lambda s: df1[["open", "high", "low", "close"]]
    try:
        ev = E.build(sym)
    finally:
        E.load = load
    draw = bias.table(sym, df5)["draw"]
    mod = df1.index.hour * 60 + df1.index.minute
    rth = df1[(mod >= 570) & (mod < 960)]
    days = pd.DatetimeIndex(rth.index.tz_localize(None).normalize())
    n = pd.Series(1, index=days).groupby(level=0).sum()
    last = pd.Series(mod[(mod >= 570) & (mod < 960)], index=days).groupby(level=0).max()
    cover = n / (last - 570 + 1).clip(lower=1)                  # against the day's own length, so half days are not dropped
    return select(ev, draw), cover


def update_ledger(store: Path = feed.STORE, now: pd.Timestamp | None = None) -> dict:
    now = now or pd.Timestamp.now(tz=feed.NY)
    path = store / "trades.csv"
    old = pd.read_csv(path, parse_dates=["date"]) if path.exists() else pd.DataFrame(columns=COLS)
    info, new = {"skipped": []}, []
    for sym in SYMS:
        df1 = feed.front(sym, "1m", store)
        tr, cover = day_trades(sym, df1, bias.joined_5m(sym, feed.front(sym, "5m", store)))
        days = cover.index
        done = pd.Timestamp(old.loc[old["sym"] == sym, "date"].max()) if (old["sym"] == sym).any() else pd.Timestamp(0)
        first = days[min(WARM, len(days) - 1)]
        marker = store / f"start_{sym}.txt"                    # the first counted day is fixed once, on the first run
        if marker.exists():
            first = pd.Timestamp(marker.read_text().strip())
        else:
            marker.write_text(str(first.date()))
        closed = days[[(d + pd.Timedelta(hours=16)).tz_localize(feed.NY) <= min(now, df1.index[-1] + pd.Timedelta(minutes=1)) for d in days]]
        ok = [d for d in closed if d >= first and d > done]
        bad = [str(d.date()) for d in ok if cover[d] < MIN_RTH]
        info["skipped"] += [f"{sym} {d}" for d in bad]
        keep = [d for d in ok if cover[d] >= MIN_RTH]
        new.append(tr[tr["date"].isin(keep)])
        info[sym] = dict(days_added=len(keep), trades_added=int(tr["date"].isin(keep).sum()), last_bar=str(df1.index[-1]))
    add = pd.concat(new) if new else pd.DataFrame(columns=COLS)
    out = pd.concat([old, add.assign(ts=add["ts"].astype(str))], ignore_index=True) if len(add) else old
    if len(add):
        out.to_csv(path, index=False)
    (store / "skipped_days.txt").open("a").writelines(f"{s}\n" for s in info["skipped"])
    info["total"] = len(out)
    return info


def report(store: Path = feed.STORE) -> str:
    path = store / "trades.csv"
    if not path.exists():
        return "No trades yet."
    t = pd.read_csv(path, parse_dates=["date"])
    usd = t["r_net"] * RISK_USD
    day = usd.groupby(t["date"]).sum().sort_index()
    eq = day.cumsum()
    dd = float((eq - eq.cummax().clip(lower=0)).min()) if len(eq) else 0.0
    n_days = len(day)
    exp = BACKTEST["usd_day"] * n_days
    band = 2 * BACKTEST["sd_day"] * np.sqrt(max(n_days, 1))
    L = ["# H0080 forward paper test", "",
         "15m breaker / inversion gap / fair value gap, first touch 09:30-15:30 New York, only with the 09:30 daily draw bias. "
         "Stop 0.20% of price, target 2R, flat at 16:00, $5 a side. Simulated fills on free Yahoo 1-minute bars; no orders are sent.", "",
         f"Days counted: {n_days} ({day.index[0].date()} to {day.index[-1].date()}). Trades: {len(t)} ({len(t) / n_days:.1f} a day; backtest {BACKTEST['per_day']:.1f}).", "",
         "| | forward | backtest 2019-22 |", "|---|---|---|",
         f"| R per trade after costs | {t['r_net'].mean():+.3f} | {BACKTEST['r']:+.3f} |",
         f"| win rate | {(t['r_net'] > 0).mean():.0%} | 41% |",
         f"| total at $1k risk | ${usd.sum():+,.0f} | ${exp:+,.0f} expected over {n_days} days |",
         f"| worst drawdown at $1k risk | ${dd:,.0f} | $159k over 4 years |", "",
         f"Luck range: over {n_days} days the backtest's own day-to-day swings give ${exp - band:+,.0f} to ${exp + band:+,.0f} "
         "(expected plus or minus 2 standard deviations). A total inside that range says nothing either way yet.", "",
         "## By market", "", "| market | trades | R per trade | $ at $1k risk |", "|---|---|---|---|"]
    for s, g in t.groupby("sym"):
        L.append(f"| {s} | {len(g)} | {g['r_net'].mean():+.3f} | ${g['r_net'].sum() * RISK_USD:+,.0f} |")
    L += ["", "## By day (last 15)", "", "| day | trades | $ at $1k risk | running total |", "|---|---|---|---|"]
    cnt = t.groupby("date").size()
    for d in day.index[-15:]:
        L.append(f"| {d.date()} | {cnt[d]} | ${day[d]:+,.0f} | ${eq[d]:+,.0f} |")
    sk = store / "skipped_days.txt"
    if sk.exists() and sk.read_text().strip():
        L += ["", "Days skipped for missing bars: " + ", ".join(sorted(set(sk.read_text().split("\n")) - {""}))]
    txt = "\n".join(L) + "\n"
    (store / "report.md").write_text(txt)
    return txt


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    a = ap.parse_args()
    if not a.no_fetch:
        feed.update(SYMS)
    print(update_ledger())
    print(report())
