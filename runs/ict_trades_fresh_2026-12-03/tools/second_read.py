"""Second reading of the Tier A rows (thread "Collect more dated ICT trades, part 2", 2026-12-03).
Reads tier_a_new.csv as built by build_tier_a.py (part 1) and tier_a_part2.csv (rows first extracted in part 2), applies the second
reader's corrections below, and writes:
  tier_a_checked.csv   every Tier A row with two more columns: conf (high / medium / low / contract) and second_read (what the check found)
  test_primary.csv     conf high or medium  -> the primary set of the pre-registration
  test_lowconf.csv     conf low or contract -> the sensitivity set
  test_tierb.csv       tier_b_logged.csv without the YM row (the engine runs ES and NQ) and without the 2 rows the price check puts beyond tolerance
Method of the second reading: each X video was downloaded again and cut to one frame a second; every sampled frame was read by an
OCR pass (rapidocr, tools/ocr_frames.py) and the frame part 1 cited, or the first frame with the position, was read by eye. 20 rows
were read blind (before the part 1 value was looked at), the rest against the cited frame. Post-text rows were re-read against the
full text of that day's posts.  No bar data was read; a disagreement was settled from the frame.
Run from the repo root: python3 runs/ict_trades_fresh_2026-12-03/tools/second_read.py"""
import csv, os
HERE = os.path.dirname(os.path.abspath(__file__)) + "/.."
# id: (changes to the row, conf, note)
C = {
 "XT-01": ({}, "medium", "confirmed against the posts; entry is between the 09:53 and 10:15 posts (22-minute window), price and stop stated at 10:34"),
 "XT-02": ({}, "low", "entry never announced (part 1: low confidence)"),
 "XT-03": ({}, "high", "confirmed: post 10:24 'Probing long here', stopped 10:29; no price"),
 "XT-04": ({}, "high", "confirmed: post 11:04 'taking a long here', stop 3987 stated 11:29; no price"),
 "XT-05": ({}, "medium", "confirmed: 'Switching direction' 12:03, in the long by 12:18; no price"),
 "XT-06": ({}, "high", "confirmed: stopped 12:42, 'Im long from 3992' 12:46"),
 "XT-07": ({}, "high", "confirmed: 'I will probe a long' 14:49, '3994 entry 3991.50 Stop' 14:51"),
 "XV-01": ({}, "high", "confirmed (read before the blind pass): ticket open 09:37:05, position -8 at 4101.25 by 09:37:21"),
 "XV-02": ({"stop": "3890.00"}, "high", "blind read agrees; stop 3890.00 added (stop line in the 08:40:03 frame)"),
 "XV-03": ({}, "high", "confirmed: frame 15:29:02, position 5 at 12942.75, stop 12937.50, arrow on the 15:28 candle"),
 "XV-04": ({"t_entry": "10:50-10:51"}, "high", "confirmed; the fill toast is already up at 10:50:57, so 10:50-10:51 (was 10:51)"),
 "XV-05": ({}, "high", "confirmed: frame 14:23:07, -6 at 4014.50, stop 4018.75, arrow at 14:22"),
 "XV-06": ({}, "high", "confirmed by OCR: toast 'BOUGHT 1 ESH2023 at 4023.25' at 09:45:03"),
 "XV-07": ({}, "medium", "confirmed: -15 on screen by 14:58:43, first 10 at 3992 per the post; entry between the 14:53 stop-out post and 14:58"),
 "XV-08": ({"t_entry": "10:34-10:35"}, "high", "confirmed by OCR: toast 'BOUGHT 5 ESU2023 at 4407.75' still up at 10:35:04; 10:34-10:35 (was 10:34)"),
 "XV-09": ({}, "high", "blind read agrees: toast 'BOUGHT 10 NQU2023 at 15065.75' at 10:55:36"),
 "XV-10": ({}, "medium", "blind read agrees on price; the position is already on in the first frame (10:11:26, +2.75 points), so the window is part 1's estimate"),
 "XV-11": ({}, "low", "not re-read (part 1: low confidence)"),
 "XV-12": ({}, "medium", "frame 08:52:28 re-read: arrows at about 08:37 and 08:43 (part 1: 08:37 and 08:46) inside the red box; price is read off the box, no fill label"),
 "XV-13": ({}, "high", "blind read agrees: label 'Sell 40 @ 14762.25', clock 11:39:28"),
 "XV-14": ({"t_entry": "09:08", "entry": "14787.75"}, "high", "blind read: first frame with the position is 09:08:55, tag 14787.75 (+0.25 point); part 1 had 09:07 and 14788.25"),
 "XV-15": ({"t_entry": "09:35"}, "high", "blind read: no position at 09:35:16, position at 09:35:22; part 1 had 09:34"),
 "XV-16": ({"t_entry": "14:23-14:25"}, "high", "blind read: 'Sell 6 @ 20,120.50' arrow at about 14:23, 'Sell 4 @ 20,117.75' at about 14:25 on the 30s chart; part 1 had 14:25"),
 "XV-17": ({}, "low", "not re-read (part 1: low confidence)"),
 "XV-18": ({"time_src": "chart clock in X video frame", "price_src": "position line in frame"}, "high", "confirmed and upgraded: frame 10:50:17 shows the label -3 at 21708.00 (-60 USD), stop 21725.75"),
 "XV-19": ({"entry": "3994.50", "t_entry": "11:30-11:40", "time_src": "video starts later, entry time approximate"}, "low",
           "CORRECTED: at 11:40:14 the position is already 25 at 3994.50 and +4.5 points; part 1 read the 50-lot average 3995.50 after the add. Entry minute not shown: moved to low confidence"),
 "XV-20": ({"t_entry": "08:57"}, "high", "blind read: toast 'BOUGHT 16 ESM2022 at 4125.50' at 08:57:35; part 1 had 08:58-09:01"),
 "XV-21": ({}, "high", "blind read agrees; the YouTube review of that day also states the 11684.75 fill"),
 "XV-22": ({}, "contract", "confirmed: position 1 at 4087.50 at 09:17:00 (-1 tick), arrow on the 09:16 candle. PRICE CHECK: 17.5 points below our bars at his minute; the frame shows the September 2022 contract in its last week, our file has rolled to December: not matchable, sensitivity set"),
 "XV-23": ({}, "high", "confirmed on the 15:37:54 frame: first sell arrow at 15:15; label 'Sell 8 @ 3893.50' (OCR)"),
 "XV-24": ({"t_entry": "08:43"}, "high", "confirmed and narrowed: no position label through 08:43:09, position at 08:43:13 to 08:43:27; was 08:40-08:43"),
 "XV-25": ({}, "high", "confirmed by OCR: position 24 on screen at 10:09:26"),
 "XV-26": ({}, "high", "confirmed by OCR: label 'Buy 6 @ 3910.75' at 09:20:10, stop 3905.75"),
 "XV-27": ({}, "low", "not re-read (part 1: low confidence)"),
 "XV-28": ({"t_entry": "11:37"}, "high", "confirmed and narrowed by OCR: toast 'BOUGHT 3 NQH2023 at 11365.50' at 11:37:36"),
 "XV-29": ({"t_entry": "08:37"}, "high", "confirmed and narrowed: no position 08:37:37, position 6 at 3909.50 by 08:37:48, stop 3906.75"),
 "XV-30": ({}, "high", "confirmed by OCR: position on at 14:18:22, labels 'Buy 6 @ 3930.25'"),
 "XV-31": ({}, "high", "time confirmed by OCR (position at 09:47:37); price not re-read"),
 "XV-32": ({}, "medium", "price confirmed by OCR (label 'Buy 4 @ 3978.50'); entry is from arrows 8 minutes apart, video starts 15:27 in the position"),
 "XV-33": ({}, "contract", "confirmed: frame 10:51:50, position 5 at 3892.00 (-62.50 USD), stop 3887.25. PRICE CHECK: 30.75 points below our bars; he is on the expiring March 2023 contract (frame), our file is on June: not matchable, sensitivity set"),
 "XV-34": ({}, "low", "not re-read (part 1: low confidence); PRICE CHECK: 29.5 points below our bars (expiring March 2023 contract)"),
 "XV-35": ({"t_entry": "12:52-12:53"}, "contract", "confirmed by OCR: toast 'SOLD 6 ESH2023 at 3890.00' at 12:53:00, stop 3893.25. PRICE CHECK: 33.75 points below our bars; expiring March 2023 contract: not matchable, sensitivity set"),
 "XV-36": ({}, "high", "confirmed by OCR: toast 'SOLD 6 ESM2023 at 3915.25 (Limit)' at 15:18:38"),
 "XV-37": ({}, "high", "confirmed by OCR: label 'Sell 6 @ 13421.75' at 09:30:48, stop 13433.75"),
 "XV-38": ({}, "high", "blind read agrees: label 'Sell 10 @ 4460.50' at about 08:01 on the 15s chart"),
 "XV-39": ({}, "high", "blind read agrees: toast 'BOUGHT 4 NQU2023 at 15185.00' at 11:48:36"),
 "XV-40": ({"t_entry": "09:28"}, "high", "blind read: toast 'BOUGHT 10 NQU2023 at 15574.75' appears between 09:28:11 and 09:28:13; part 1 had 09:27"),
 "XV-41": ({"t_entry": "09:31", "entry": "15625.00"}, "high", "blind read: toast 'SOLD 6 NQU2023 at 15625.00' appears between 09:31:22 and 09:31:23; part 1 had 09:30 and 15625.25"),
 "XV-42": ({}, "medium", "blind read agrees on price; the position is already on in the first frame (10:42:53), the window is part 1's estimate from the last candle"),
 "XV-43": ({}, "low", "not re-read (part 1: low confidence)"),
 "XV-44": ({"t_entry": "09:29-09:30"}, "high", "blind read: sell limit 14741.00 still resting at 09:29:59, position -15 at 09:30:00; part 1 had 09:28-09:29"),
 "XV-45": ({}, "high", "blind read agrees: label 'Sell 10 @ 14410.25', clock 09:42:35"),
 "XV-46": ({}, "high", "blind read agrees: label 'Sell 5 @ 4384.50' on the 09:30 candle"),
 "XV-47": ({"t_entry": "10:49"}, "high", "blind read: buy limit resting at 10:49:22, 'Buy 10 @ 15354.50' at 10:49:29; part 1 had 10:48"),
}
COLS = "id|tier|kind|src|date|sym|side|t_entry|time_src|entry|price_src|stop|exits|setup|evidence|prior_use".split("|")


def rows(name):
    p = f"{HERE}/{name}"
    return list(csv.DictReader(open(p), delimiter="|")) if os.path.exists(p) else []


def write(name, rs, cols):
    with open(f"{HERE}/{name}", "w", newline="") as f:
        w = csv.DictWriter(f, cols, delimiter="|", extrasaction="ignore")
        w.writeheader()
        w.writerows(rs)


out = []
for r in rows("tier_a_new.csv"):
    ch, conf, note = C[r["id"]]
    r.update(ch)
    r["conf"], r["second_read"] = conf, note
    out.append(r)
for r in rows("tier_a_part2.csv"):          # rows first extracted in part 2 carry their own conf / second_read
    out.append(r)
out.sort(key=lambda r: (r["date"], r["t_entry"]))
write("tier_a_checked.csv", out, COLS + ["conf", "second_read"])
SENS = ("low", "contract")              # low: entry minute not shown; contract: he trades a contract month our bars do not hold that day (price check)
write("test_primary.csv", [r for r in out if r["conf"] not in SENS], COLS + ["conf", "second_read"])
write("test_lowconf.csv", [r for r in out if r["conf"] in SENS], COLS + ["conf", "second_read"])
TB_OUT = {"CTS-05": "211 points below our bars at his minute (December 2023 roll week)", "CTS-36": "42.5 points below our bars at his minute"}   # price check, beyond 16 NQ points
tb = [r for r in rows("tier_b_logged.csv") if r["sym"] in ("ES", "NQ") and r["id"] not in TB_OUT]
write("test_tierb.csv", tb, COLS)
n = lambda c: sum(1 for r in out if r["conf"] == c)
print(f"Tier A checked: {len(out)} rows; high {n('high')}, medium {n('medium')}, low {n('low')}, contract mismatch {n('contract')}; primary {n('high') + n('medium')}; Tier B test rows {len(tb)}")
