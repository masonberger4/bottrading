"""Tables for README.md from trades.csv (python summary.py > summary.txt)."""
from pathlib import Path
import pandas as pd
T = pd.read_csv(Path(__file__).resolve().parent / "trades.csv")
T["year"] = T.date.str[:4]
T["pre930"] = T.ref < "09:30"


def st(x):
    if not len(x):
        return "n=0"
    x = x.sort_values("entry_time"); r = x.R; eq = r.cumsum(); dd = (eq - eq.cummax().clip(lower=0)).min()
    t = r.mean() / r.std() * len(r) ** .5 if len(r) > 2 else float("nan")
    return (f"trades {len(x):3d} | winners {100 * (r > 0).mean():3.0f}% | right at horizon {100 * x.win_end.mean():3.0f}% | "
            f"R {r.mean():+.2f} (t {t:+.1f}) | total ${r.sum():+6.1f}k | max DD ${dd:5.1f}k | exits {dict(x.exit.value_counts())}")


H = T[T.variant == "his"]
new = H[(H.group != "orig63") & (H.group != "s7_2022_live")]      # the 46 of the first pass
s7 = H[H.group == "s7_2022_live"]
G = {"orig63 (PR #97 main group)": H[H.group == "orig63"],
     "NEW, all 46": new,
     "  sets 1-4 partly/unclear (8)": H[H.group == "s1-4_partly_unclear"],
     "  set 5 spoken TE + X": H[H.group == "s5_spoken"],
     "  set 6 silent TE trades": H[H.group == "s6_silent"],
     "  new, spoken only (sets 1-5)": new[new.group != "s6_silent"],
     "  new, call at or after 09:30": new[~new.pre930],
     "  new, call before 09:30 (entry at 09:30 is not his trade)": new[new.pre930],
     "  silent, at or after 09:30": new[(new.group == "s6_silent") & ~new.pre930],
     "  silent, before 09:30": new[(new.group == "s6_silent") & new.pre930],
     "  new NQ": new[new.sym == "NQ"], "  new ES": new[new.sym == "ES"],
     "  new longs": new[new.sign > 0], "  new shorts": new[new.sign < 0],
     "ALL 109 together (before the 2022 set)": H[H.group != "s7_2022_live"],
     "2022 Mentorship live trades (added later, split fixed first)": s7,
     "  2022, call at or after 09:30": s7[~s7.pre930],
     "ALL 112 together": H,
     "ALL at or after 09:30": H[~H.pre930],
     "ALL before 09:30": H[H.pre930]}
for y in sorted(new.year.unique()):
    G[f"  new {y}"] = new[new.year == y]
for k, v in G.items():
    print(f"{k:58s} {st(v)}")
print()
for v in ("opp", "his_late15", "his_late30"):
    x = T[T.variant == v]
    print(f"{v:12s} orig63: {st(x[x.group == 'orig63'])}")
    print(f"{v:12s} NEW   : {st(x[(x.group != 'orig63') & (x.group != 's7_2022_live')])}")
print()
for v in ("his", "his_late15", "his_late30", "opp"):
    x = T[T.variant == v]
    print(f"{v:11s} orig63 at/after 09:30: {st(x[(x.group == 'orig63') & ~x.pre930])}")
    print(f"{v:11s} orig63 before 09:30  : {st(x[(x.group == 'orig63') & x.pre930])}")
    print(f"{v:11s} NEW at/after 09:30   : {st(x[(x.group != 'orig63') & (x.group != 's7_2022_live') & ~x.pre930])}")
    print(f"{v:11s} 2022 live            : {st(x[x.group == 's7_2022_live'])}")
