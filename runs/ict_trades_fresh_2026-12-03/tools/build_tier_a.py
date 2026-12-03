"""Tier A rows: trades first extracted in the thread "Collect more dated ICT trades" (2026-12-03).
Sources: ICT's X posts (text, timed to the second by X) and the execution videos attached to them (chart clock read
from frames cut with tools/xvid.py). Nothing here was run through the engine and no bar data was read.
Run from the repo root: python3 runs/ict_trades_fresh_2026-12-03/tools/build_tier_a.py"""
import csv, os
HERE = os.path.dirname(os.path.abspath(__file__)) + "/.."
COLS = "id|tier|kind|src|date|sym|side|t_entry|time_src|entry|price_src|stop|exits|setup|evidence|prior_use".split("|")
V = "chart clock in X video frame"; P = "X post time"; B = "between X posts"
R = [
 # id, kind, src(post id), date, sym, side, t_entry, time_src, entry, price_src, stop, exits, setup, evidence
 ("XT-01","live","x:1534537...","2022-06-08","ES","long","09:53-10:15",B,"4149.50","stated in post","4144.75","stopped 4144.75 by 10:15","1m displacement and FVG after a dip into a 15m FVG, draw 4168.25","posts 09:53 'ES 1min watch the run in here. We have displacement. Note your FVG', 10:15 'I got a stop out on that one', 10:34 'I went long 4149.50 stopped at 4144.75'"),
 ("XV-01","live","x:1534899713320812545","2022-06-09","ES","short","09:37",V,"4101.25","position line in frame","4109.50","two partials, rest stopped better than fill (post 09:49)","opening range reversal after the 09:30 drop and run back up","frame at 5 s: clock 09:37:26, position -8 at 4101.25, stop order 4109.50, ESM2022; post 10:06 'ES Opening Range / Managing a Real Time Reversal after 1st partial'"),
 ("XV-02","live","x:1545393169235431425","2022-07-08","ES","short","08:39",V,"3887.25","position line in frame","","","NFP Friday: sell-side draw, FVG after the 08:30 drop","frame at 53 s: clock 08:39:43, toast 'SOLD 8 CME_MINI:ESU2022', position -8 at 3887.25; post 09:03 'NonFarm Payroll Friday / Liquidity Drill & Execution Example / ESU2022 / Sellside Draw On Liquidity'"),
 ("XV-03","live","x:1554199724282023937","2022-08-01","NQ","long","15:28",V,"12942.75","position line in frame","12937.50","manual close after the first partial (post)","PM session FVG to FVG, pyramided","frame at 8 s: clock 15:29:16, position 5 at 12942.75, stop 12937.50, buy arrow on the 15:28 candle; post 16:17 'NQ PM Session Bread n Butter Setup / FVG to FVG pyramided'"),
 ("XV-04","live","x:1562097780054806530","2022-08-23","ES","short","10:51",V,"4146.50","position line in frame","","","AM session short; first 4 sold by mistake, second part entered in the FVG","frame at 1 s: clock 10:51:02, toast 'SOLD 4 CME_MINI:ESU2022', position -4 at 4146.50; post 11:21 'I hit the Sell button when I wanted to change the contract size, I worked with it and entered the second portion in the FVG'"),
 ("XT-02","live","x:2023-02-22 am posts","2023-02-22","ES","short","10:08-10:12",B,"","","4000.50","partial at the new low 10:12; partial 3991.75 at 10:32; buy limit 3988.25","short under the 07:05 FVG as resistance (5m FVG refined to 1m)","posts 10:08 'No setup yet... watching this FVG to see if it respects it as resistance', 10:12 'Screenshot your 1min ES at new low of day. Lable Partial 50% off here', 10:32 'Partial Off Here 3991.75 / Buy Limit rests at 3988.25', 10:37 'Stop Loss at 4000.50'. Entry not announced: low confidence"),
 ("XV-05","live","x:1628491190260695043","2023-02-22","ES","short","14:22",V,"4014.50","position line in frame","4018.75","partial 4000 at 14:32; 3988.25 booked 15:00 (posts); stopped after partials and re-entry","FOMC minutes PM: FVG entry, NWOG draw","frame at 6 s: clock 14:23:07, position -6 at 4014.50, stop 4018.75, target 3987.50, sell arrow on the 14:21-14:22 candle; post 15:25 'PM Session ES FOMC Minutes / NWOG Draw On Liquidity & FVG Entries'"),
 ("XV-06","live","x:1628771763843739650","2023-02-23","ES","long","09:45",V,"4023.25","fill label in frame","","","09:30 drop was the fake move; long inside the +breaker toward the 60m FVG","frame at 2 s: clock 09:45:04, toast 'BOUGHT 1 CME_MINI:ESH2023 at Market', label 'Buy 1 @ 4023.25'; post 10:00"),
 ("XT-03","live","x:2023-02-28 posts","2023-02-28","ES","long","10:24",P,"","","9:40 FVG low","stopped 10:29","probing long at the 9:29 FVG, draw 3996","post 10:24 'Probing long here, took a loss on the short I tried with the blue FVG ... 3996 is my next Draw / 9:29 FVG support', 10:25 'stop at that FVG low', 10:29 'Stopped on the long'"),
 ("XT-04","live","x:2023-02-28 posts","2023-02-28","ES","long","11:04",P,"","","3987.00","partial 11:18; balance stopped 3987 at 11:35","long for 3996 then 4000","post 11:04 'taking a long here for 3996 and if I can get 4000', 11:29 '3987.00 Stop Loss', 11:35 'Stopped on the balance at 3987'"),
 ("XT-05","live","x:2023-02-28 posts","2023-02-28","ES","long","12:03-12:10",B,"","","","80% off at 3996 at 12:22; stop +5; rest stopped +5 at 12:42","lunch: 11:56 +OB and 11:44 FVG support, 'switching direction', draw 3996","posts 12:03 '11:56 +OB and 11:44 FVG Support / Switching direction', 12:18 'its been one way since long entry', 12:22 '80% position off at 3996'"),
 ("XT-06","live","x:2023-02-28 posts","2023-02-28","ES","long","12:42-12:46",B,"3992.00","stated in post","3994 after partials","3996 at 12:51; 4000 at 12:53; balance stopped 3994 (14:06)","re-entry long for 3996, 4000, 4003.75","posts 12:46 'Im long from 3992 want that 3996', 12:53 '4000 booked', 12:54 'Stop Loss at 3994'"),
 ("XT-07","live","x:2023-02-28 posts","2023-02-28","ES","long","14:49-14:51",B,"3994.00","stated in post","3991.50","stopped 3991.50 at 14:53","probe long at the 2:47 FVG","posts 14:49 '2:47 FVG I will probe a long entry', 14:51 '3994 entry 3991.50 Stop', 14:53 'Stopped on 3991.50'"),
 ("XV-07","live","x:1630677276038660099","2023-02-28","ES","short","14:53-14:58",B,"3992.00","stated in post; frame shows -15 at 3991.00 average","3992.25 at 14:58","3982 at 15:26; 3976.50 at 15:35; stop 3981.50 hit 15:52","short from the 2:39 FVG toward the NWOG high and the 3am lows","frame at 2 s: clock 14:58:43, position -15 at 3991.00, stop 3992.25; post 16:12 '3992 10 contracts / 3989.25 5 contracts / 3987 5 contracts'; long stopped 14:53 so the short is after it"),
 ("XV-08","live","x:1668669294375317521","2023-06-13","ES","long","10:34",V,"4407.75","fill label in frame","4404.00","","buying an inversion breaker toward the premium wick CE and buy-side","frame at 6 s: clock 10:35:33, label 'Buy 5 @ 4407.75' on the 10:34 candle, position 5 at 4407.75, stop 4404.00, ESU2023 (roll week: he is on the September contract)"),
 ("XV-09","live","x:1674452821977038857","2023-06-29","NQ","long","10:55",V,"15065.75","position line in frame","15049.00","sell limit 15102.50","10:50 to 11:10 macro, +breaker, opening range gap draw","frame at 2 s: clock 10:56:03, position 10 at 15065.75, stop 15049.00, buy arrow on the 10:55 candle, NQU2023"),
 ("XV-10","live","x:1704504337571909876","2023-09-20","NQ","short","10:08-10:11",V,"15403.00","position line in frame","","","opening range CE short: three drives high, shift, premium FVGs, sell-side draw 15375","frame at 2 s: clock 10:11:29, position -7 near 15403.00 already +765 USD, NQZ2023; entry within the few minutes before the first frame"),
 ("XV-11","live","x:1704578537032765618","2023-09-20","NQ","short","14:45-15:05","video starts later, entry time approximate","15309.50","position line in frame","","","post-FOMC -breaker, sell-side draw","frame at 1 s: clock 15:15:17, position -7 at 15309.50 already +7,830 USD. Entry minute not shown: low confidence"),
 ("XV-12","live","x:1706662907436544020","2023-09-26","NQ","short","08:37","sell arrow on the 1m chart in X video frame","14858","read off the chart at the arrow, about 2 points","","","pre-AM-session short: -breaker and FVG to sell-side 14835.75","frame at 34 s: clock 08:52:28, sell arrows on the 08:37 and 08:46 candles inside the red FVG box 14857.5 to 14860.5, NQZ2023; post 09:32 '*Yes Real Money Executions - Not Demo'"),
 ("XV-13","live","x:1716492695827370485","2023-10-23","NQ","short","11:39",V,"14762.25","fill label in frame","14772.75","target 14688.00","short above the 5m SIBI","frame at 6 s: clock 11:39:37, label 'Sell 40 @ 14762.25', position -40, stop 14772.75, target 14688.00"),
 ("XV-14","live","x:1716813241115095117","2023-10-24","NQ","short","09:07",V,"14788.25","position line in frame","14793.00","pyramided to 40, three partials, stopped in gains (post)","pre-opening-bell short: -breaker and FVG, swing projections","frame at 5 s: clock 09:09:03, position -10 at 14788.25, stop 14793.00, sell arrow on the 09:07 candle"),
 ("XV-15","live","x:1718992173712982042","2023-10-30","NQ","long","09:34",V,"14388.25","position line in frame","14374.50","partials at the daily volume imbalance quadrants","AM long: IFVG entry, daily volume imbalance draw, pyramided","frame at 6 s: clock 09:35:27, position 10 at 14388.25, stop 14374.50"),
 ("XV-16","live","x:1843364511958634506","2024-10-07","NQ","short","14:25",V,"20120.50","fill label in frame","20128.00","target 20075.75","PM short as outlined on the livestream; missed the turtle soup, entered on the -volume imbalance","frame at 128 s: clock 14:27:11, labels 'Sell 6 @ 20,120.50' and 'Sell 4 @ 20,117.75', position -10 at 20,119.50, stop 20,128.00"),
 ("XV-17","live","x:1859623992945975444","2024-11-21","NQ","short","10:10-10:20","video starts later, entry time approximate","20699.75","position line in frame","20707.75","target 20549.25","retrace into a bearish breaker, sell-side 20556.50","frame at 2 s: clock 10:22:41, position -1 at 20,699.75 already +830 USD, stop 20,707.75. Entry minute not shown: low confidence"),
 ("XV-18","live","x:1866886581845393487","2024-12-11","NQ","short","10:50","X video frame, lines only","21708.00","line in frame","21725.75","","macro scalp for sell-side at the -IFVG","frame at 80 s: clock 10:50:17, line 21,708.00 at the -IFVG and 21,725.75 above; position label not legible: medium confidence"),
]
rows = [dict(zip(COLS, (r[0], "A", r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], r[11], r[12], r[13], ""))) for r in R]
# prior exposure: same day and symbol already in a call log (as a call, no trade logged)
import glob
seen = {}
for f in glob.glob(HERE + "/../ict_calls_2026-11-17/calls_*.csv") + [HERE + "/../ict_x_posts_2026-12-02/calls_xp.csv"]:
    if "scored" in f or "option_c" in f: continue
    for c in csv.DictReader(open(f), delimiter="|"):
        seen.setdefault((c["date"], c.get("sym") or "NQ"), []).append(c["id"])
old = {(c["date"], c["sym"]): c["id"] for c in csv.DictReader(open(HERE + "/../fidelity/ict_trades.csv"), delimiter="|")}
tb = {(c["date"], c["sym"]): c["id"] for c in csv.DictReader(open(HERE + "/tier_b_logged.csv"), delimiter="|")}
for r in rows:
    k = (r["date"], r["sym"])
    assert k not in old, (r["id"], "same day and symbol as old trade", old[k])
    notes = []
    if k in tb: notes.append("same day and symbol as tier B " + tb[k])
    if k in seen: notes.append("day logged as call " + ",".join(seen[k]) + " (direction scored, no trade logged)")
    r["prior_use"] = "; ".join(notes) or "none"
with open(HERE + "/tier_a_new.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS, delimiter="|"); w.writeheader(); w.writerows(rows)
print(len(rows), "rows;", sum(r["prior_use"] == "none" for r in rows), "with no prior use")
for r in rows:
    if r["prior_use"] != "none": print(r["id"], r["date"], r["prior_use"])
