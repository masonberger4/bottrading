"""Part 2 (2026-12-03): dated trades from the X execution videos that part 1 had not read (x_video_posts.csv rows with an empty
`read` or "frame read, no trade logged").  Writes tier_a_part2.csv with the Tier A columns plus conf and second_read, and
fills the `read` column of x_video_posts.csv.

Method: every video was cut to one frame a second and read by an OCR pass (tools/ocr_frames.py, coarse, then every frame around
the first frame that shows a position, an order toast or a fill label).  The entry frame was then read once by eye: the chart
clock bottom right (UTC-4 / UTC-5 = New York), the order toast or position line, the fill label and, where the video starts after
the entry, the place of the fill arrow on the time axis.  The OCR text and the eye reading agree on every price below.  There was
no blind second reading of these rows (the 54 part 1 rows had one); the stratum is reported in the test.
conf: high = the minute is shown (toast, or the position appears between two clocked frames, or the time label of the hovered fill);
      medium = the minute is read from the fill arrow on the time axis (window of 2 to 10 minutes);
      low = the window is wider than 10 minutes or an earlier fill may be off screen.
No bar data and no engine output was read to write this file.  Run from the repo root: python3 runs/ict_trades_fresh_2026-12-03/tools/build_part2.py"""
import csv, glob, os
HERE = os.path.dirname(os.path.abspath(__file__)) + "/.."
COLS = "id|tier|kind|src|date|sym|side|t_entry|time_src|entry|price_src|stop|exits|setup|evidence|prior_use|conf|second_read".split("|")
C, T, P, A, H = "chart clock in X video frame", "order toast in frame", "position line in frame", "fill arrow on the time axis", "time label of the hovered fill"
F = "fill label in frame"
S2 = "part 2 row: OCR text and one eye reading of the frame agree; no blind second reading"
R = [
 # id, src (X post id), date, sym, side, t_entry, time_src, entry, price_src, stop, exits, setup, evidence, conf
 ("XW-01", "1526642051055603714", "2022-05-17", "NQ", "long", "14:25", C, "12417.75", P, "12376.25", "sold 1 at 12553.50 about 15:02", "PM session: sell stops run, then buy-side 12553.25", "no position at clock 14:24:59, position 2 at 12417.75 (-200 USD), stop 12376.25 at 14:25:51; NQM2022, paper account; post 15:13 'Emini Nasdaq June 2022 PM Session - Fed Manipulation 12553.25 Delivery'", "high"),
 ("XW-02", "1532374151683612674", "2022-06-02", "ES", "short", "08:34", H, "4111.50", F, "", "loss", "test short in chop ('I took a few losses testing the waters')", "review recorded at clock 10:40: mouse on the fill arrow, label 'Sell 10 @ 4111.50', time label '02 Jun 22 08:34'; 1-minute chart ESM2022, paper account", "high"),
 ("XW-03", "1532374151683612674", "2022-06-02", "ES", "short", "08:46", H, "4112.00", F, "", "loss", "test short in chop", "same review: label 'Sell 10 @ 4112.00', time label '02 Jun 22 08:46'", "high"),
 ("XW-04", "1532374151683612674", "2022-06-02", "ES", "short", "09:00", H, "4112.00", F, "", "add 'Sell 5 @ 4099.75' 09:17; 'Buy 3 @ 4085.50' 09:31", "short after the chop ('then got on side')", "same review: label 'Sell 15 @ 4112.00', time label '02 Jun 22 09:00'", "high"),
 ("XW-05", "1534249862904020998", "2022-06-07", "ES", "long", "12:17-12:19", C, "4110.25", P, "4100.25", "5 contracts off above 4140; partial close 13:52", "PM session: 'I am buying the sell stops and the FVG in a classic buy day profile, hold for close'", "clock 12:19:23: position 10 at 4110.25 with 0.00 USD, stop 4100.25, a text note being typed; ESM2022, 5-minute chart, paper account", "high"),
 ("XW-06", "1541423159311728640", "2022-06-27", "ES", "short", "09:23", C, "3925.75", P, "3934.25", "target 3901.50; closed at a loss (review of that day: out near 3931)", "short at the 5-minute FVG after the London sell stops note", "no position at clock 09:23:11; at 09:23:42 'SELL 2 F.US.EPU22 at Market', 'Shorting now', position -2; at 09:28:57 position -2 at 3925.75, stop 3934.25; AMP live account; that day's review (RQKvizn8WWs) says 'two contracts filled at 3925.75'", "high"),
 ("XW-07", "1554846934992560128", "2022-08-03", "ES", "short", "10:28-10:29", C, "4128.25", P, "4132.25", "target 4112.25; added to 10", "AM session short at the FVG", "no position at clock 10:28:13; at 10:29:05 position -5 at 4128.25 (-562.50 USD), stop 4132.25, take profit 4112.25; ESU2022 1-minute", "high"),
 ("XW-08", "1559215443621052416", "2022-08-15", "ES", "long", "08:00-08:59", A, "4250.25", P, "", "target 4309.25", "long at the hourly FVG", "clock 12:15:21, 1-hour chart: position 2 at 4250.25, buy arrow under the 08:00 hourly candle, stop trailed to 4268.75. Only the hour is shown: low confidence", "low"),
 ("XW-09", "1561428329739145216", "2022-08-19", "ES", "short", "12:40-12:49", H, "4243.50", F, "", "", "lunch raid on buy stops before the PM session price run, -breaker", "review recorded at clock 14:30:20 (posted 08-21): mouse on the fill arrow, label 'Sell 10 @ 4243.50', time label '19 Aug 22 12:40' on a 10-minute chart", "medium"),
 ("XW-10", "1564983867131445248", "2022-08-31", "ES", "long", "09:37-09:39", A, "3992.00", F, "", "'Sell 5 @ 3999.75' 09:41, 'Sell 3 @ 4013.00', 'Sell 1 @ 4015.25'", "'Practice Session' long after the open", "label 'Buy 10 @ 3992.00' first shown at clock 09:40:26 with the arrow under the 09:38 candle of the 1-minute chart (two candles before the last one); ESU2022. CORRECTED after the price check flagged 09:40 (3 points outside): the first draft took the minute the label appeared, the frame puts the arrow at 09:38", "medium"),
 ("XW-11", "1567341485623754753", "2022-09-06", "NQ", "short", "15:27-15:30", A, "12040.00", F, "", "'Buy 5 @ 11941.50' about 20:27", "PM session short", "review recorded at clock 22:20:34: label 'Sell 5 @ 12040.00' with the arrow at about 15:28 on the 1-minute axis (time label 15:30 beside it); NQU2022", "medium"),
 ("XW-12", "1575942183210795008", "2022-09-30", "ES", "short", "15:37", T, "3621.50", T, "3626.25", "target 3599.50", "3:45 pm macro: old daily low and swing projections", "clock 15:37:08 'SELL 15 ESZ2022 at 3618.25 (Limit)' placed, 15:37:18 modified to 3621.50 with 'BUY 15 at 3626.25 (Stop)' and 'BUY 15 at 3599.50 (Limit)'; position 15 short with -750 USD at 15:37:38 and +375 USD at 15:37:48; paper account", "high"),
 ("XW-13", "1585990167717974017", "2022-10-28", "ES", "long", "09:01-09:02", C, "3804.75", P, "3802.00", "added to 9 by 09:04; closed before 10:00", "pre-open long", "clock 09:02:33: position 6 at 3804.75 with 0.00 USD, the stop being placed at 3802.00, buy arrow on the last candle; ESZ2022 1-minute", "high"),
 ("XW-14", "1621571400388558849", "2023-02-03", "ES", "short", "12:52-12:54", A, "4180.75", F, "", "add 'Sell 5 @ 4178.50' about 12:55; 'BOUGHT 5 at 4164.00' 13:00:06", "NFP day lunch macro short", "clock 13:00:06, 1-minute chart ESH2023: label 'Sell 10 @ 4180.75' with the arrow on the 12:53 candle, position -15 at the start of the video (12:59:51)", "medium"),
 ("XW-15", "1621571400388558849", "2023-02-03", "ES", "short", "11:43-11:47", A, "4184.75", F, "", "'Buy 7 @ 4178.25' about 11:49", "NFP day short before lunch", "same frame: labels 'Sell 3 @ 4184.75' (arrow about 11:44) and 'Sell 2 @ 4184.25' (about 11:47); the buys add to 10, so an earlier sell may be off screen: low confidence", "low"),
 ("XW-16", "1626318561877581825", "2023-02-16", "ES", "short", "14:58", T, "4138.75", T, "", "'Buy 2 @ 4126.50', 'Buy 2 @ 4127.25' by 15:06", "'Shorting at C.E. NWOG', NWOG to NWOG", "clock 14:58:30: toast 'SOLD 6 CME_MINI:ESH2023 at 4138.75 (Market)', position -6 (-75 USD), label 'Sell 6 @ 4138.75'", "high"),
 ("XW-17", "1628028536253448192", "2023-02-21", "ES", "short", "07:46-07:50", A, "4058.25", T, "4059.50", "'Buy 11 @ 4052.25' about 08:10", "pre-market short (phone)", "phone video: toast 'SOLD 6 CME_MINI:ESH2023 at 4058.25 (Market)', position -6, stop 4059.50; the later video 1628112211020288013 shows 'Sell 6 @ 4058.25' with the arrow at about 07:48 on the 1-minute axis, then 'Sell 3 @ 4058.25', 'Sell 1 @ 4058.75'", "medium"),
 ("XW-18", "1635603747140415489", "2023-03-14", "ES", "long", "06:41", T, "3901.50", T, "3899.50", "target 3912.00; added to 8 by 07:00", "pre-CPI long", "clock 06:41:44 AM (UTC-4): toast 'BOUGHT 5 CME_MINI:ESM2023 at 3901.50 (Market)', 'SELL 5 ESM2023 at 3899.50 (Stop)', position 5 (-62.50 USD); he trades the June contract", "high"),
 ("XW-19", "1637833386306809856", "2023-03-20", "ES", "long", "10:39", T, "3967.50", T, "", "", "long at the FVG toward buy-side 3978.25", "clock 10:39:43 AM (UTC-4): toast 'BOUGHT 6 CME_MINI:ESM2023 at 3967.50 (Market)', position 6 with 0.00 USD", "high"),
 ("XW-20", "1659290788893716494", "2023-05-18", "ES", "long", "14:30-14:39", A, "4187.25", F, "", "'Sell 6 @ 4214.25' about 15:50", "weekly volume imbalance as called", "phone video, 10-minute chart ESM2023: label 'Buy 6 @ 4187.25' with the arrow under the 14:30 candle", "medium"),
 ("XW-21", "1686457593265377280", "2023-08-01", "NQ", "short", "14:52-14:54", A, "15831.25", F, "", "'Buy 2 @ 15824.25' about 14:56", "short under buy-side, live account", "clock 03:17:11 PM (UTC-4), AMP live, 1-minute chart NQU2023: label 'Sell 2 @ 15831.25' with the arrow at about 14:53, cover three candles later", "medium"),
 ("XW-22", "1689680129528668171", "2023-08-10", "ES", "short", "11:30-11:39", A, "4516.25", P, "", "", "CPI day short", "clock 11:53:12, 5-minute chart ESU2023: position -8 at 4516.25 (+7,800 USD), two sell arrows near 11:34; the price is the average of two fills and the candle is 4 pixels wide: low confidence", "low"),
 ("XW-23", "1701956761995952410", "2023-09-13", "NQ", "short", "08:29-08:30", C, "15490.75", P, "", "", "CPI release short, live account ('You aren't ready to take this kind of risk on')", "clock 08:29:59 AM (UTC-4), AMP live: position -3 at 15490.75 (-1,990 USD) seconds after 'Sell Market'; no position in the frames before; NQZ2023", "medium"),
 ("XW-24", "1834278702391460112", "2024-09-12", "NQ", "long", "12:00-12:03", A, "19263.75", F, "", "adds 'Buy 6 @ 19294.75' about 12:41, 'Buy 2 @ 19305.00' about 12:44; 20 contracts", "long at the opening range gap high", "clock 01:07:01 PM (UTC-4), 15-second chart NQU2024: labels 'Buy 4 @ 19263.75', 'Buy 4 @ 19266.25' and a third buy under them, arrows at about 12:01 to 12:02", "medium"),
 ("XW-25", "1844409943258190168", "2024-10-10", "NQ", "long", "09:50-09:54", A, "20308.50", F, "", "'Sell 5 @ 20369.75', 'Sell 5 @ 20409.00', 'Sell 5 @ 20375.75'", "CPI day: sell-side raid / retail short trap long", "clock 12:06:52 PM (UTC-4), 5-minute chart NQZ2024: labels 'Buy 6 @ 20308.50', 'Buy 4 @ 20316.00', 'Buy 5 @ 20339.50' under the 09:50 candle", "medium"),
 ("XW-26", "1844409943258190168", "2024-10-10", "NQ", "long", "11:10-11:19", A, "20419.50", F, "20429.50 (trailed)", "target 20488.75", "second long of the day, 30 contracts", "same frame: six labels 'Buy 5 @ 20419.50' to '20424.00' with arrows on the 11:10 or 11:15 candle, position 30 at 20421.75", "medium"),
 ("XW-27", "1845843039677198504", "2024-10-14", "NQ", "long", "08:12-08:32", A, "20511.25", F, "", "'Sell 34 @ 20540.00' about 09:00", "'Launch time is now' long at the volume imbalance", "phone video, 4-minute chart NQZ2024: seven buy labels 20511.25 to 20514.75 (34 contracts) with arrows 08:15 to 08:30; the axis shows only 09:00 and 12:00: low confidence", "low"),
 ("XW-28", "1845843039677198504", "2024-10-14", "NQ", "short", "10:08-10:28", A, "20637.00", F, "20625.50 (trailed)", "target 20543.25; 'Sell 2 @ 20598.00'", "short from the high", "same frame: 'Sell 5 @ 20637.00', 'Sell 4 @ 20642.25', 'Sell 2 @ 20631.75', position -19 at 20635.25; time from a 4-minute phone chart: low confidence", "low"),
 ("XW-29", "1848360946298683791", "2024-10-21", "NQ", "long", "09:27", C, "20419.50", F, "", "adds 'Buy 4 @ 20419.25' about 09:29, 'Buy 5 @ 20427.50' about 09:32", "long under the London session low before the open", "clock 09:27:52 AM (UTC-4): 'Buy Market' pressed, label 'Buy 6 @ 20419.50', position 6 (-120 USD), arrow on the last 30-second candle; NQZ2024", "high"),
 ("XW-30", "1849116298095075702", "2024-10-23", "NQ", "short", "11:11", C, "20378.25", F, "", "adds 'Sell 4 @ 20339.25', 'Sell 4 @ 20352.25', 'Sell 4 @ 20353.00'; 'Buy 10 @ 20319.00'", "'Turtle Soup Short' toward sell-side 20343.75", "clock 11:11:56 AM (UTC-4): label 'Sell 6 @ 20378.25', position -6 with 0.00 USD; NQZ2024 1-minute", "high"),
 ("XW-31", "1858530311698817362", "2024-11-18", "NQ", "long", "10:00", C, "20532.50", P, "", "", "live account long, 1 contract", "AMP live: no position while 'Buy Market' is hovered at clock 10:00:08, position 1 at 20532.50 (+5 USD) at 10:00:36 AM (UTC-5); NQZ2024", "high"),
 ("XW-32", "1898789526308348373", "2025-03-06", "NQ", "long", "10:01-10:03", A, "20310.50", F, "", "'Sell 3 @ 20453.75' about 10:18, 'Sell 1 @ 20412.25' about 10:26", "long before NFP day, shown in 'NFP Homework'", "review posted 2025-03-09, 1-minute chart NQH2025, time label 'Thu Mar 06, 2025': labels 'Buy 3 @ 20310.50' and 'Buy 1 @ 20319.00' with arrows at about 10:02 and 10:03", "medium"),
 ("XW-33", "1898789526308348373", "2025-03-07", "NQ", "short", "08:48-08:50", A, "20147.75", F, "", "add 'Sell 2 @ 20130.50' about 08:52; 'Buy 4 @ 20050.25' about 08:59", "NFP day short after the 08:30 spike", "same review, time label 'Fri Mar 07, 2025': label 'Sell 2 @ 20147.75' with the arrow at about 08:49 on the 1-minute axis", "medium"),
 ("XW-34", "1922599148890505522", "2025-05-14", "NQ", "long", "06:08-06:10", A, "21257.25", F, "21252.75", "", "pre-market long (phone)", "phone video, 1-minute chart NQM2025: label 'Buy 15 @ 21257.25' appears on the last candle, at about 06:09 on the axis (labels 05:15 to 06:00 are 89 pixels apart, the arrow is 53 pixels after 06:00; CORRECTED after the price check flagged 06:10-06:11 by 1.25 points: the first draft used the cut-off 06:15 label), position 15 (+750 USD), stop 21252.75; posted 06:25 New York time", "medium"),
 ("XW-35", "1922650744093647160", "2025-05-14", "NQ", "short", "09:38-09:40", A, "21383.25", F, "21386.75", "target 21311.75, filled (+21,450 USD)", "short after the open (phone)", "phone video, 1-minute chart NQM2025: label 'Sell 15 @ 21383.25' with the arrow at about 09:39, position -15, stop 21386.75; posted 09:50 New York time", "medium"),
 ("XW-36", "1935019769297580161", "2025-06-17", "NQ", "short", "12:38-12:39", C, "22118.50", F, "", "", "lunch short, 30 contracts ('It is not that I can't trade in it')", "clock 12:39:08 PM (UTC-4): label '30 @ 22118.50', position -30 (-600 USD), arrow on the 12:39 candle of the 15-second chart; NQU2025", "high"),
 ("XW-37", "1935321489114640494", "2025-06-18", "NQ", "short", "07:48-07:49", C, "22024.50", F, "22031.25", "target 21943.75; 6 contracts taken off and put back on", "'Complex Model With Capital Preservation' pre-market short", "clock 07:49:28 AM (UTC-4): label '6 @ 22024.50', position -6 (-60 USD), stop 22031.25, arrow on the 07:49 candle; NQU2025 1-minute", "high"),
 ("XW-38", "1935331802228404604", "2025-06-18", "NQ", "short", "09:21-09:22", C, "22012.00", F, "22016.50", "target 21944.50", "short before the open, second entry of the day", "clock 09:23:32 AM (UTC-4): labels '6 @ 22012.00' and '4 @ 22013.00' with arrows at about 09:21 to 09:22 on the 30-second chart, position -10 at 22012.50, stop 22016.50", "high"),
]
rows = [dict(zip(COLS, (r[0], "A", "live", "x:" + r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], r[11], r[12], "", r[13], S2))) for r in R]
seen = {}
for f in glob.glob(HERE + "/../ict_calls_2026-11-17/calls_*.csv") + [HERE + "/../ict_x_posts_2026-12-02/calls_xp.csv"]:
    if "scored" in f or "option_c" in f: continue
    for c in csv.DictReader(open(f), delimiter="|"):
        seen.setdefault((c["date"], c.get("sym") or "NQ"), []).append(c["id"])
rd = lambda p: list(csv.DictReader(open(p), delimiter="|"))
old = {(c["date"], c["sym"]): c["id"] for c in rd(HERE + "/../fidelity/ict_trades.csv")}
ta = {(c["date"], c["sym"]): c["id"] for c in rd(HERE + "/tier_a_new.csv")}
tb = {(c["date"], c["sym"]): c["id"] for c in rd(HERE + "/tier_b_logged.csv")}
for r in rows:
    k = (r["date"], r["sym"])
    assert k not in old, (r["id"], "same day and symbol as old trade", old[k])
    assert k not in ta, (r["id"], "same day and symbol as part 1 row", ta[k])
    notes = []
    if k in tb: notes.append("same day and symbol as tier B " + tb[k])
    if k in seen: notes.append("day logged as call " + ",".join(seen[k]) + " (direction scored, no trade logged)")
    r["prior_use"] = "; ".join(notes) or "none"
with open(HERE + "/tier_a_part2.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS, delimiter="|"); w.writeheader(); w.writerows(rows)
n = lambda c: sum(r["conf"] == c for r in rows)
print(len(rows), "part 2 rows; high", n("high"), "medium", n("medium"), "low", n("low"), "; no prior use", sum(r["prior_use"] == "none" for r in rows))
for r in rows:
    if r["prior_use"] != "none": print(" ", r["id"], r["date"], r["sym"], r["prior_use"])

# the `read` column of x_video_posts.csv
NOTE = {  # videos read in part 2 that give no row, and why
 "1526947295220088833": "position already open, no entry time", "1529784202878648321": "position already open, no entry time",
 "1530128512744660992": "exit of an overnight long only, no entry time", "1542880751905021955": "position already open, no entry time",
 "1545396644597960706": "fill labels of the XV-02 day, no new trade", "1573492342870392839": "positions already open, no entry time",
 "1582322709920612352": "position already open, no entry time", "1590371084033232898": "short 6 at 3817.25, no entry time (phone, 15-minute chart)",
 "1595106536355155972": "exit toast only (phone, no time axis)", "1610686595144851456": "day already in ict_trades.csv (N01)",
 "1618716663733686273": "day already in ict_trades.csv (E06)", "1620450438192693248": "day already in ict_trades.csv (E08)",
 "1628786190496178177": "his son's trades", "1633873309975855105": "day already in ict_trades.csv (E12, E13)",
 "1634197080095748099": "day already in Tier A (XV-33 to XV-35)", "1640771544799408129": "paper demonstration for his son",
 "1677369281502142465": "day already in ict_trades.csv (N05)", "1677377529982910465": "day already in ict_trades.csv (N05)",
 "1677397689217032192": "day already in ict_trades.csv (N05)", "1692556237672488988": "day already in ict_trades.csv (E22 to E24)",
 "1704857599605428692": "day already in ict_trades.csv (N08, N09)", "1714668979396972963": "EURUSD demo, not an index trade",
 "1716460358943068423": "day already in Tier A (XV-13)", "1717561576645910532": "day already in Tier A (XV-45)",
 "1723007770532675949": "day already in Tier A (XV-47)", "1723025120149569983": "day already in Tier A (XV-47)",
 "1850874509806432721": "short 6 at 20626.25 already open, no entry time", "1853604711040995816": "position already open, no entry time",
 "1856166701433299186": "bitcoin, not an index trade", "1864691790265098574": "day already in ict_trades.csv (N16)",
 "1864702087176585644": "day already in ict_trades.csv (N16)", "1936117093637710035": "day already in Tier B (C25-08)",
}
DMCA = set(open(HERE + "/dmca_videos.txt").read().split()) if os.path.exists(HERE + "/dmca_videos.txt") else set()
logged = {}
for r in rows: logged.setdefault(r["src"][2:], []).append(r["id"])
logged.setdefault("1628112211020288013", ["XW-17"])
posts = rd(HERE + "/x_video_posts.csv")
for p in posts:
    i = p["post_id"]
    if p["read"] == "trade logged": continue
    if i in logged: p["read"] = "trade logged in part 2 (" + ", ".join(logged[i]) + ")"
    elif i in NOTE: p["read"] = "read in part 2, no row: " + NOTE[i]
    elif i in DMCA: p["read"] = "video removed (music takedown), not readable"
    else: p["read"] = "read in part 2 (machine text read of sampled frames): no position, order or fill shown"
with open(HERE + "/x_video_posts.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, list(posts[0].keys()), delimiter="|"); w.writeheader(); w.writerows(posts)
from collections import Counter
print(Counter(p["read"].split(" (")[0].split(":")[0] for p in posts))
