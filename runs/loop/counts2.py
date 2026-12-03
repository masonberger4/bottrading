"""Improvement loop, cycle 68 (design log D93): COUNTS, no trades, of three numbers ICT states that were never counted,
each against a mechanical baseline. Off the ledger. Futures bars through `fut_hist` under D89 rule 5 (ES / NQ / YM,
2010-09-01..2013-12-31 plus 2019-22); the FX block through `fx_data_long.load_choose` (EURUSD, GBPUSD, 2005-15 plus
2019-22, the FX lane's choosing years).

    python3 runs/loop/counts2.py se       # weeks / dates, the baselines' standard errors, what each claim needs. No count.
    python3 runs/loop/counts2.py count    # the counts, ONE run, everything printed once -> results/c68_counts2.txt

Already counted and NOT repeated (`counts.py`, `counts_note.md` A to D, stage2_note "Cheap counts, no trades"): mid-gap
by 10:00, the pre-market regime flip, the -0.5 projection, the Monday new week opening gap. Cycle 67 scored the mid-gap
trade. Neighbours of what follows: cycle 55's weekly draw (last week's high / low as a target), `fut_power4.py`'s W
(Wednesday's failed run, counts only), cycle 62's pre-FOMC drift (the 24 hours BEFORE the statement).

THE CLAIMS, in ICT's words (checked against the captions with scripts/caption_check.py show):
T  Charter ch10 ~12:46: "there's a 70% chance that Tuesday creates a low of the week when the market is bullish".
   Charter ch27 ~16:33: "70% of the time Tuesday makes the higher low of the week" (the caption's "higher low" is
   "high or low"). Both are said of FX (the Charter models trade pips).
H  Charter ch28 ~17:46: "do a cover generally on Thursdays at New York open because that typically will make the low of
   the week when we're bearish and bullish weeks it would be reverse". No number.
F  2024 Mentorship L11 ~59:02: "a rate announcement and a policy statement at 2 o'clock there's an initial run and then
   at 2:30 it usually not always usually it's going against whatever you saw going into the 2 o'clock run ... going into
   two o'clock and then 2 o'clock to 2:30 whatever you see there directionally generally you have about 70% likelihood
   that it's going to do the opposite direction and it's going to be ... much more exaggerated"; ~1:00:45 "hold on to
   it till around 15 minutes after 3".

DEFINITIONS (one each; fixed before any count)
Week (T, H). Futures: session = 18:00 the evening before to 16:14 (rule 5; no session dated on a NYSE holiday). A week
   = the five sessions Monday to Friday, all present on ES, NQ and YM, each with at least 150 bars 09:30-15:59 on every
   market. So the week runs from Sunday 18:00 to Friday 16:14 and a week with a holiday is out. FX: day = 17:00 the
   evening before to 16:59; a week = the five days Monday to Friday, each with at least 720 one-minute bars on both
   pairs. Every price is taken as a difference from the close before its own session (the last close of the previous
   session held), so a week is five blocks (high, low, close, each minus the close before the block) and its path is
   their running sum. Bullish week = Friday's close above the close before Monday's session; bearish = below.
T  Indicator, one a market and week: in a bullish week the week's LOW is made in Tuesday's session; in a bearish week
   the week's HIGH is made in Tuesday's session (the extreme the week starts from). ICT: 70%.
   Also printed, the ch27 wording, deciding nothing: Tuesday's session holds the week's high OR its low.
H  Indicator: in a bearish week the week's LOW (in a bullish week its HIGH) is made on Thursday between 07:00 and 10:59
   New York (his FX and index New York kill zones together). ICT: "typically".
   BASELINE of T and H (the decision baseline): the week's own five blocks in every one of the 120 orders; the share of
   orders in which the block standing second (T) or fourth (H) does what the claim says. It keeps each week's days,
   its direction and its size, and removes only their order. Also printed: the same share for each of the five
   weekdays as they really were.
   One value a week = the mean of the markets (three futures, or two pairs); excess = actual minus the week's own
   shuffled share; standard error = sd of the weekly excess / sqrt(weeks).
F  Dates: scheduled FOMC decision days with a 14:00 statement and a 14:30 press conference: 2013-03-20, 06-19, 09-18,
   12-18 (the Fed moved the statement to 14:00 and the conference to 14:30 on 2013-03-13; four conferences in 2013)
   and every scheduled decision of 2019-22 (`prefomc.decision_dates("late")`, 31 dates; unscheduled meetings out).
   "14:00" = the 14:00 bar's open to the close of the last bar at or before 14:29. "14:30" = the 14:30 bar's open to
   the close of the last bar at or before 15:14. Each in bp of the traded price, one value a date = the mean of ES, NQ
   and YM. Indicator: the two have opposite signs (a date with a zero is dropped and counted). ICT: about 70%.
   BASELINE: 50%, and the same count on the Wednesdays of 2013-03-20..2013-12-31 and 2019-22 that are not FOMC decision
   days (scheduled or not), NYSE holidays or early closes. Excess = FOMC share minus the Wednesday share; standard
   error from the two binomials. F must clear BOTH: at least 5 points and 2 standard errors over the Wednesdays, and
   at least 5 points over 50%. F is judged POOLED: 2013 has four dates, so the period condition below is dropped for F
   (reviewer part 10, 10:04 UTC, before the run); 2013 and 2019-22 are printed and decide nothing. Also printed,
   deciding nothing: how often the 14:30 move is the larger of the two.

DECISION RULE (reviewer part 10, written first): a claim is ABOVE ITS BASELINE only if the excess is at least 5 points
AND at least 2 standard errors AND (T and H only) has the same sign in each period alone. One cluster a week (T, H) or a date (F);
the markets are never counted as separate observations. A claim above its baseline earns ONE pre-registered trade row
in cycle 69, whose batch must say it was selected on the choose years. Otherwise the claim is closed as a count.
ACCOUNTING: five off-ledger rows (T, H and F on futures; T and H on FX): off-ledger 17 -> 22, shared 1,443 -> 1,448.
T and H on FX are ICT's own market; the FX lane is closed, so a pass there is a question for the coordinator.
"""
from __future__ import annotations

import datetime as dt
import sys
from itertools import permutations
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fut_hist as FH  # noqa: E402
import fut_power3 as P3  # noqa: E402
import tgif as TG  # noqa: E402

RES = Path(__file__).resolve().parent / "results"
PERMS = np.array(list(permutations(range(5))))                          # 120 orders; row 0 is the real one
MIN_REG, MIN_FX, W0, W1 = 150, 720, 420, 659                            # 07:00 .. 10:59
FX_SYMS = ("EURUSD", "GBPUSD")
PC_2013 = ("2013-03-20", "2013-06-19", "2013-09-18", "2013-12-18")
ICT = {"T": 0.70, "H": None, "F": 0.70}
NEED_PTS, NEED_SE = 0.05, 2.0


# ----------------------------------------------------------------------------------------------- sessions and weeks
def sessions(df: pd.DataFrame, sd: np.ndarray, full_mask: np.ndarray) -> pd.DataFrame:
    """One row a session: high, low, close, the 07:00-10:59 high / low, each MINUS the close before the session; `n` =
    bars that count toward a full session."""
    mod = np.asarray(df.index.hour * 60 + df.index.minute)
    b = pd.DataFrame({"h": df["high"].to_numpy(float), "l": df["low"].to_numpy(float), "c": df["close"].to_numpy(float), "sd": sd,
                      "full": full_mask.astype(int)})
    g = b.groupby("sd", sort=True)
    out = pd.DataFrame({"h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last(), "n": g["full"].sum()})
    win = (mod >= W0) & (mod <= W1)
    gw = b[win].groupby("sd", sort=True)
    out["wh"], out["wl"] = gw["h"].max(), gw["l"].min()
    prev = out["c"].shift(1)
    for k in ("h", "l", "c", "wh", "wl"):
        out[k] = out[k] - prev
    return out.iloc[1:]


def fut_sessions(period: str, bars: dict | None = None) -> dict[str, pd.DataFrame]:
    bars = bars or TG.frames(period)
    out = {}
    for s in FH.SYMS:
        df = bars[s]
        mod = np.asarray(df.index.hour * 60 + df.index.minute)
        sd = pd.DatetimeIndex(FH.session_date(df.index)).values.astype("datetime64[D]")
        out[s] = sessions(df, sd, (mod >= 570) & (mod <= 959))
    return out


def fx_sessions(frames: dict | None = None) -> dict[str, pd.DataFrame]:
    import fx_data_long as FD
    out = {}
    for s in FX_SYMS:
        df = frames[s] if frames else FD.load_choose(s)
        sd = (df.index + pd.Timedelta(hours=7)).tz_localize(None).values.astype("datetime64[D]")     # 17:00 starts the next day
        out[s] = sessions(df, sd, np.ones(len(df), bool))
    return out


def weeks(S: dict[str, pd.DataFrame], min_n: int) -> tuple[list, dict[str, np.ndarray]]:
    """Mondays whose five sessions are present and full on every market, and each market's blocks: array [week, day, 5]
    of (h, l, c, wh, wl)."""
    syms = list(S)
    common = set(S[syms[0]].index)
    for s in syms[1:]:
        common &= set(S[s].index)
    one = np.timedelta64(1, "D")
    mondays = []
    for d in sorted(common):
        if pd.Timestamp(d).weekday() != 0:
            continue
        days = [d + k * one for k in range(5)]
        if all(x in common for x in days) and all((S[s].loc[days, "n"] >= min_n).all() for s in syms):
            mondays.append(d)
    blocks = {s: np.stack([S[s].loc[[m + k * one for k in range(5)], ["h", "l", "c", "wh", "wl"]].to_numpy(float) for m in mondays])
              if mondays else np.zeros((0, 5, 5)) for s in syms}
    return mondays, blocks


def indicators(blk: np.ndarray) -> dict[str, np.ndarray]:
    """For one market: [week, order, slot] arrays of the claims' indicators in every order of the week's blocks, and the
    week's direction (+1 / -1 / 0). slot k = the block standing k-th in that order."""
    w = len(blk)
    x = blk[:, PERMS, :]                                                # [week, order, slot, field]
    c = x[..., 2]
    before = np.cumsum(c, axis=2) - c
    hi, lo = before + x[..., 0], before + x[..., 1]
    whi, wlo = before + x[..., 3], before + x[..., 4]
    wk_hi, wk_lo = hi.max(axis=2, keepdims=True), lo.min(axis=2, keepdims=True)
    up = np.sign(blk[:, :, 2].sum(axis=1))[:, None, None] * np.ones((w, len(PERMS), 5))
    eps = 1e-9
    made_lo, made_hi = lo <= wk_lo + eps, hi >= wk_hi - eps
    origin = np.where(up > 0, made_lo, made_hi)                         # T: the low of an up week / the high of a down week
    either = made_lo | made_hi                                          # ch27's wording
    with np.errstate(invalid="ignore"):
        end_ny = np.where(up < 0, wlo <= wk_lo + eps, whi >= wk_hi - eps)   # H: the low of a down week / the high of an up week, 07:00-10:59
    return dict(origin=origin.astype(float), either=either.astype(float), end_ny=end_ny.astype(float), up=up[:, 0, 0])


def weekly(blocks: dict[str, np.ndarray], key: str, slot: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(actual, shuffled share, by-weekday actual [week, 5]) as the mean of the markets; a market with a flat week (or, for
    H, a session with no 07:00-10:59 bar) is left out of that week's mean; a week with no market left is NaN."""
    act, base, days = [], [], []
    for s, blk in blocks.items():
        ind = indicators(blk)
        ok = ind["up"] != 0
        if key == "end_ny":
            ok &= ~np.isnan(blk[:, :, 3:5]).any(axis=(1, 2))
        a = np.where(ok, ind[key][:, 0, slot], np.nan)
        b = np.where(ok, ind[key][:, :, slot].mean(axis=1), np.nan)
        d = np.where(ok[:, None], ind[key][:, 0, :], np.nan)
        act.append(a), base.append(b), days.append(d)
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return np.nanmean(act, axis=0), np.nanmean(base, axis=0), np.nanmean(days, axis=0)


# ----------------------------------------------------------------------------------------------- FOMC
def fomc_dates() -> tuple[list, list]:
    """(the claim's dates, every FOMC decision date scheduled or not, to keep out of the Wednesday baseline)."""
    import prefomc as PF
    late = [pd.Timestamp(d) for d in PF.decision_dates("late")]
    early = pd.read_csv(PF.FOMC_EARLY, comment="#", parse_dates=["date"])["date"]
    pcs = [pd.Timestamp(d) for d in PC_2013]
    assert all(d in set(early) for d in pcs), "a 2013 press-conference date is not a scheduled decision date"
    m = pd.read_csv(PF.MACRO, comment="#", parse_dates=["date"])
    every = set(m.loc[m["tag"].astype(str).str.startswith("fomc"), "date"]) | set(early)
    return sorted(pcs + late), sorted(every)


def two_windows(bars: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row a session date: the mean over ES / NQ / YM of the 14:00-14:29 and the 14:30-15:14 moves, bp of the traded
    price. A date needs the 14:00 and the 14:30 bar on every market."""
    cols = []
    for s in FH.SYMS:
        df = bars[s]
        mod = np.asarray(df.index.hour * 60 + df.index.minute)
        day = df.index.tz_localize(None).values.astype("datetime64[D]")
        px = pd.DataFrame({"o": df["open"].to_numpy(float), "c": df["close"].to_numpy(float), "t": (df["open"] - df["adj"]).to_numpy(float), "mod": mod, "day": day})

        def leg(a, z):
            x = px[(px["mod"] >= a) & (px["mod"] <= z)]
            g = x.groupby("day")
            first = g.first()
            ok = first["mod"] == a
            return ((g["c"].last() - first["o"]) / first["t"] * 1e4)[ok]

        cols.append(pd.DataFrame({f"w1_{s}": leg(840, 869), f"w2_{s}": leg(870, 914)}))
    t = pd.concat(cols, axis=1).dropna()
    return pd.DataFrame({"w1": t[[f"w1_{s}" for s in FH.SYMS]].mean(axis=1), "w2": t[[f"w2_{s}" for s in FH.SYMS]].mean(axis=1)})


def fomc_sets() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    claim, every = fomc_dates()
    tw = pd.concat([two_windows(TG.frames(p)) for p in ("early", "late")])
    tw.index = pd.DatetimeIndex(tw.index)
    f = tw[tw.index.isin(claim)]
    hol = {pd.Timestamp(h) for y in range(2013, 2023) for h in P3.nyse_holidays(y)}
    span = ((tw.index >= "2013-03-20") & (tw.index <= "2013-12-31")) | ((tw.index >= "2019-01-01") & (tw.index <= "2022-12-31"))
    wed = tw[span & (tw.index.dayofweek == 2) & ~tw.index.isin(every) & ~tw.index.isin(hol) & ~np.array([TG.early_close(d.date()) for d in tw.index])]
    note = dict(claim_dates=len(claim), claim_with_bars=len(f), missing=[str(d.date()) for d in claim if d not in set(tw.index)])
    return f, wed, note


# ----------------------------------------------------------------------------------------------- printing
def _need(base: float, se: float) -> float:
    return base + max(NEED_PTS, NEED_SE * se)


def _power(rate: float, base: float, se: float) -> float:
    return P3.power(rate - base, se, max(NEED_SE, NEED_PTS / se))


def _weeks_block(name: str, mondays: list, blocks: dict, split_year: int, count: bool) -> list[str]:
    out = []
    per = np.array(["early" if pd.Timestamp(m).year < split_year else "late" for m in mondays])
    out.append(f"{name}: weeks {len(mondays)} ({int((per == 'early').sum())} early + {int((per == 'late').sum())} late); markets {list(blocks)}")
    for claim, key, slot, label in (("T", "origin", 1, "Tuesday makes the low of a bullish week / the high of a bearish week"),
                                    ("T'", "either", 1, "Tuesday makes the week's high or low (ch27's wording; decides nothing)"),
                                    ("H", "end_ny", 3, "Thursday 07:00-10:59 makes the low of a bearish week / the high of a bullish week")):
        a, b, days = weekly(blocks, key, slot)
        ok = ~np.isnan(a)
        n = int(ok.sum())
        base = float(b[ok].mean())
        se0 = sqrt(base * (1 - base) / n)                               # binomial at the shuffled share: known before the count
        ict = ICT.get(claim[0]) if claim != "T'" else 0.70
        line = (f"  {claim} {label}: weeks {n}; shuffled-order share {base:.1%}; se at that share {se0:.1%}; the rule needs {_need(base, se0):.1%} or more"
                + (f"; ICT's {ict:.0%} would be an excess of {ict - base:+.1%}, power {_power(ict, base, se0):.0%}" if ict else "; ICT gives no number"))
        if count:
            ex = a[ok] - b[ok]
            se = float(ex.std(ddof=1) / sqrt(n))
            parts = []
            for p in ("early", "late"):
                k = ok & (per == p)
                parts.append(f"{p} {a[k].mean():.1%} against {b[k].mean():.1%} ({a[k].mean() - b[k].mean():+.1%}, weeks {int(k.sum())})")
            e = float(ex.mean())
            same = np.sign(a[ok & (per == 'early')].mean() - b[ok & (per == 'early')].mean()) == np.sign(a[ok & (per == 'late')].mean() - b[ok & (per == 'late')].mean())
            verdict = "ABOVE ITS BASELINE" if (e >= NEED_PTS and e >= NEED_SE * se and same and e > 0) else "not above its baseline"
            line += (f"\n     COUNT: actual {a[ok].mean():.1%}, shuffled {base:.1%}, excess {e:+.1%}, se {se:.1%}, t {e / se:+.2f}; " + "; ".join(parts)
                     + f"; by weekday as they were (Mon..Fri): " + " ".join(f"{x:.1%}" for x in np.nanmean(days[ok], axis=0))
                     + (f" -> {verdict}" if claim != "T'" else " (decides nothing)"))
        out.append(line)
    return out


def run(count: bool) -> str:
    out = [__doc__.split("\n")[0], "", "se: weeks / dates, baselines and what each claim needs" if not count else "COUNT (one run)", ""]
    S = {}
    for p in ("early", "late"):
        for s, t in fut_sessions(p).items():
            S[s] = pd.concat([S[s], t]) if s in S else t
    mondays, blocks = weeks(S, MIN_REG)
    out += _weeks_block("FUTURES ES / NQ / YM, 2010-09..2013 plus 2019-22", mondays, blocks, 2015, count)
    mondays, blocks = weeks(fx_sessions(), MIN_FX)
    out += _weeks_block("FX EURUSD / GBPUSD, 2005-15 plus 2019-22 (ICT's own market for T and H)", mondays, blocks, 2017, count)
    f, wed, note = fomc_sets()
    n = len(f)
    se0 = sqrt(0.25 / n)
    out.append(f"F FOMC 14:30 against 14:00: claim dates {note['claim_dates']}, with bars {note['claim_with_bars']} (missing {note['missing']}); "
               f"non-FOMC Wednesdays {len(wed)}; se at 50% {se0:.1%}; the rule needs {_need(0.5, se0):.1%} or more against 50%; ICT's 70% has power {_power(0.70, 0.5, se0):.0%}")
    if count:
        def share(t):
            z = t[(t["w1"] != 0) & (t["w2"] != 0)]
            return float((np.sign(z["w1"]) != np.sign(z["w2"])).mean()), len(z), float((z["w2"].abs() > z["w1"].abs()).mean())
        pf, nf, bf = share(f)
        pw, nw, bw = share(wed)
        se = sqrt(pf * (1 - pf) / nf + pw * (1 - pw) / nw)
        e = pf - pw
        fe, fl = f[f.index.year < 2015], f[f.index.year > 2015]
        we, wl = wed[wed.index.year < 2015], wed[wed.index.year > 2015]
        (pe, ne, _), (pl, nl, _), (qe, _, _), (ql, _, _) = share(fe), share(fl), share(we), share(wl)
        verdict = "ABOVE ITS BASELINE" if (e >= NEED_PTS and e >= NEED_SE * se and pf - 0.5 >= NEED_PTS) else "not above its baseline"
        out.append(f"     COUNT: opposite on {pf:.1%} of {nf} FOMC dates (dropped for a zero: {len(f) - nf}); non-FOMC Wednesdays {pw:.1%} of {nw}; excess {e:+.1%}, se {se:.1%}, "
                   f"t {e / se:+.2f}; against 50%: {pf - 0.5:+.1%}, t {(pf - 0.5) / sqrt(0.25 / nf):+.2f}; 2013 {pe:.0%} of {ne} (Wednesdays {qe:.1%}); 2019-22 {pl:.1%} of {nl} "
                   f"(Wednesdays {ql:.1%}); the 14:30 move is the larger on {bf:.1%} of FOMC dates, {bw:.1%} of Wednesdays (decides nothing) -> {verdict}")
    return "\n".join(out)


if __name__ == "__main__":
    cmd = sys.argv[1:]
    if cmd in (["se"], ["count"]):
        text = run(cmd == ["count"])
        print(text)
        RES.mkdir(exist_ok=True)
        (RES / ("c68_counts2.txt" if cmd == ["count"] else "c68_counts2_se.txt")).write_text(text + "\n")
    else:
        sys.exit(__doc__)
