# data.md — data sources, paths, purchases

## From the old MEMORY.md index
- Data: Databento ES/NQ/YM 1m Jan 2016-Oct 16 2026, DXY 1h+1d 2019-2026, ZN/ZB 1d 2016-2026; laptop bottrading\data\databento_extra\ and shared /mnt/project-files/mentorship/data/databento/.
- Spot DXY file copied by Mase to bottrading\data\dxy\ and verified 20:59 UTC 2026-11-01.
- DXY 1m (thread "Find free 1-minute DXY data", cmsg_01FAHERC1Lsrg2bYtrKuRHmPNsqWLqNfTMRBGcyadS1Ste): in /mnt/project-files/mentorship/data/dxy/. USE spot_dxy_1m_close_2019-2025_NYtime.csv.gz (six-pair ICE rebuild from free HistData, close-only, NY time, README_spot.md) for ICT levels: matched 5 of 6 ICT examples. 2023 ~9% fewer rows (scattered short gaps). HistData UDX/USD is a futures-type series, kept for reference. No 2026. Paid Databento DX 1m ($64.48) not bought. Coverage audit: /mnt/project-files/mentorship/coverage_gaps_2026-10-31.md.
- DOWNLOADS rule (Mase, 00:45 UTC 2026-10-31): any FREE download is pre-approved. Paid purchases need Mase's OK in the thread that buys. Databento ~$26 left est.
- Cloud access: 457 mentorship text files in /mnt/project-files/mentorship/laptop/. Code: private repo https://github.com/masonberger4/bottrading.
- Project upgraded from a classic claude.ai project on 2026-10-10. Files under /mnt/project-files/ (UPGRADE-NOTES.md); imported memory under /imported/ (old Silver Bullet overview, kept in place in project memory).
- Cloud shared files in /mnt/project-files/mentorship/: rules.md, decisions.md, full_detail_check_ep01-08.md, handoff.md, handoff_wiring_2026-10-30.md, owner_answers_build_2026-10-29.md, dxy_intraday_spec_2026-10-31.md, coverage_gaps_2026-10-31.md, coverage_build_2026-10-31.md. Latest repo handoffs: mentorship/digests/handoff_2026-11-01.md, handoff_backtests_2026-11-02.md.

# Detailed memory files moved here verbatim (one section each)

## databento-extra-data — Extra Databento data bought 2026-10-24 (DXY 1h/1d, ZN/ZB daily), prices, credit left, and 2016 extension pricing
(source: databento-extra-data.md, modified 2026-10-24T18:24:16.323Z)

Bought 2026-10-24 (Mase approved, $20.11 total; ~$43 credit left of $63): DX.FUT ohlcv-1h ($17.86) and ohlcv-1d ($2.08), ZN and ZB ohlcv-1d ($0.09, $0.08), 2019-01-02 to 2026-10-16. Laptop: bottrading\data\databento_extra\; cloud copy: /mnt/project-files/mentorship/data/databento/ (DX_ohlcv1h/1d, ZN/ZB_ohlcv1d .dbn.zst). ZN/ZB are bond PRICES (invert for yield rules). Databento flagged a few degraded days (2019-01-15/16/18, 02-01, 02-22, 03-13 ...).

Why only daily/hourly: Mase wanted the cheapest timeframes that serve the rules; DX 1m would be $64.24 (2023-26 only $30.62). Hourly keeps direction for the DXY gate (ES lower low vs DXY higher high), blurs 5m/15m timing. Other prices: gold daily $0.73, crude 1m $195 (skip), ZF skip.

IFUS.IMPACT (DXY) starts 2018-12-23: no DXY before that. GLBX.MDP3 starts 2010. Extending ES/NQ/YM 1m + ZN/ZB daily to 2016-01-01..2019-01-01 priced at $15.34 (ES 5.95, NQ 4.82, YM 4.49, ZN/ZB 0.03 each); BOUGHT 2026-10-24 for $15.32 (files *_2016-18.dbn.zst, laptop data\databento_extra and cloud shared folder); ~$28 credit left. Degraded days 2017-11-13, 2018-10-21.

Credit balance is only visible on the Databento portal (Billing), not the API. Free data still free: COT (CFTC), Treasury auction/Fed-speaker/early-close calendars. Engine already has dxy_gate/bond_range/bond_dir switches (bias_htf.py) reading Yahoo daily DXY/TNX; they are OFF by default and still need wiring to the new files.

## mentorship-laptop-copy — Where the cloud copy of the Mentorship bot's video notes, captions, digests and rulebook lives (readable with the laptop off)
(source: mentorship-laptop-copy.md, modified 2026-10-18T16:43:14.091Z)

Snapshot copied 2026-10-18 ~16:50 UTC from C:\Users\mason\bottrading to /mnt/project-files/mentorship/laptop/ (README.md there maps each folder to its laptop path). 457 text files, ~12 MB: mentorship_rules.md, mentorship/digests/ (17), mentorship/notes/ (217 videos + PROMPT/BATCH), data/mentorship/captions/ (217; 6 have no YouTube captions: 004, 023, 034, 083, 088, 097), playlists.txt, IDEAS.md. Key frames, price data, code, runs not copied.

**Why:** Mase wants every session to read these when the laptop is off; no GitHub repo needed for that.
**How to apply:** read from the shared folder first; the laptop stays the source of truth, so re-copy (same paths) after the rulebook/digests change. See [[mentorship-bot]].

## data-wiring-state — Databento data wiring DONE and pushed (origin/mentorship ed54858, 2026-10-31); lessons for laptop test runs
(source: data-wiring-state.md)

Wiring thread finished 2026-10-31 ~00:35 UTC: origin/mentorship = ed54858 (fast-forward from d318279). Params.im_source/im_bond default databento, Yahoo kept as a switch; ES/NQ/YM 1m 2016-2026 rebuilt from raw dbn (extend_2016 bug fixed, per-year coverage test). Full suite: 5,062 tests, 0 failed, 1 skipped. Next step: owner_answers_build_2026-10-29.md, built on the laptop in a NEW thread; handoff at /mnt/project-files/mentorship/handoff_wiring_2026-10-30.md.

Laptop test-run lessons:
- A suite started inside the RC Claude session is its child, so ending the session can kill it. Launch long runs detached (Start-Process powershell, minimized, log under %TEMP%\bt\).
- Check for an existing pytest (Get-CimInstance Win32_Process) before any rerun. Duplicates happened twice from misread checks.
- The xdist tail on test_bias_htf_lookahead variants can crawl on one core. Rerunning just the remaining IDs (runs\run_remaining.py, repo root on sys.path) finished 354 tests in 22 min.
- The RC session goes quiet while waiting and can park when idle; parking did NOT kill the run.
- Mase runs taskkill himself (the laptop is blocked from killing processes).

**Why:** next threads must not re-diagnose. **How to apply:** for laptop suites, launch detached, one run at a time. Related: [[databento-extra-data]].
## Moved from the MEMORY.md index 2026-11-13 (Mase approved trimming the index, 2026-11-13 00:52 UTC; entries verbatim as they stood in the index on 2026-11-12)
- DATA AUDIT (2026-11-09, runs/data_audit_2026-11-09/README.md, PR #61 merged per Mase 11-11; not yet in data.md, needs Mase OK): ES engine parquets match a fresh rebuild from the Databento .dbn.zst; 5m = resample of 1m; no dupes/bad prices/DST errors; agrees with Dukascopy and Yahoo. Two known issues: (1) rolls were late (2016-18 expiry-week Sunday, 2019-26 Tuesday 20:00 ET), thin volume before each roll on ~2-5% of days; FIXED 11-10, see ROLL FIX; (2) back-adjust offset +805.75 pts at 2016 start distorts percent-of-price logic in early years (points-based stops/targets unaffected; engine use of percent logic unchecked). Laptop ES_1min_dbraw.csv restored from parquet (3,793,103 rows); backup_2026-10-30 copy is an older build, don't use.
- ROLL FIX (2026-11-10, Mase approved purchase and the engine switch; PR #65 merged per Mase 11-11; not yet in data.md): bought ES+NQ+YM next-contract 1m bars for all 31 expiries 2019-26 ($4.12 quoted, 93 files in data/databento_extra/roll_next_2019-26/; script runs\buy_es_roll_2019-26.py). Databento API doesn't show balance; expected ~$23.90 credit left, Mase to confirm on the portal Billing page. Laptop auto mode blocks Claude from paying, so purchases need Mase to run the script or allow the command. ENGINE NOW RUNS ON THE FIXED ROLL DATA for ES/NQ/YM (rolls on CME roll date, Thursday 8 days before expiry; same file names; session counts unchanged ES 2,692, NQ 2,692, YM 2,689; NQ/YM meta now back to 2016). Old files in data/mentorship/backup_pre_rollfix_2026-11-10/; undo: .venv\Scripts\python.exe runs\roll_fix_2026-11-10\switch.py --undo. Backtests before 11-10 used the old rolls and will differ slightly from new runs.
- ICT CHART CHECK (2026-11-10, runs/ict_price_check, PR #64 merged per Mase 11-11; not yet in data.md, needs Mase OK): 47 checks, 24 videos 2022-26, ES/MES/NQ vs unadjusted Databento: 35 exact, 7 within 0.5 pt, 5 misses all the late roll (2023-06-13, 2024-09-17: ICT on next contract, offset = roll spread). No timezone/bad-bar issues. ICT's opening range gap uses the 16:14 close, not 16:00. A video's upload date can be a day after the session shown. Helpers lk.py/find.py look up raw ES/NQ bars.
- ICT CORPUS FULLY DOWNLOADED (2026-11-06): final counts in data/ict_fetch_handoff.md ("FINISHED"). Frames in data/ict_frames + data/mentorship/frames (1.84 GB). Captions publish via runs/sync_captions_pr.sh to branch claude/project-thread-dqjjol. Optional cleanup for Mase: delete *.bak_* in ict_fetch\out, set keep_hours back to 48 in prep_config.json. YouTube fetch uses Firefox cookies from a spare Google account. Mase declined: auto-ack speedup, multi-account, VPN.
- ICT CORPUS ADDITIONS AND WHAT IS HELD (2026-12-02, thread "Download the missing ICT playlists", PR #126 into mentorship, merged 2026-12-02 22:24 UTC). Already held before this: all twelve Core Content months of the 2016-17 Mentorship, 115 videos, captioned and noted as cc01 to cc12 (Mase's playlist PLVgHx4Z63paYzh3KwUFX0UHQUf31CAEXk is Core Content Month 01). Added 2026-12-02, captions only, no video or frames: 2022 ICT Mentorship, 41 videos, 40 with captions (episode 28 is a silent clip), in data/ict_captions/PLVgHx4Z63paYiFGQ56PjTF1PGePL3r69s/; Emini Market Reviews, 3 videos (1, 2 and 6 Sep 2022), in data/ict_captions/PLVgHx4Z63pabcuPMu6wlM56iPE10RV81X/. Trade Executions videos 1-5 have silent audio, so they hold no spoken calls. 2022 episode dates not said in the video were pinned from prices: ep 14 = 2022-02-28, ep 15 = 2022-03-16, ep 26 = 2022-05-11, ep 23 = 2022-05-04. Before starting a download for a playlist link, check it against this line and data/ict_fetch_handoff.md.
- ICT X POSTS, HOW THEY WERE COLLECTED (2026-12-02, thread "Collect ICT's timestamped X posts", PRs #131 and #145). Account I_Am_The_ICT, about 15,500 posts; 3,415 held in runs/ict_x_posts_2026-12-02/ (cloud copy /mnt/project-files/mentorship/runs/ict_x_posts_2026-12-02/). Any post's text and exact time is free with no sign-in from X's public embed feed, cdn.syndication.twimg.com/tweet-result?id=ID&token=a, but it needs the post id. The id list came from the Wayback Machine capture index (web.archive.org/cdx/search/cdx?url=twitter.com/I_Am_The_ICT/status/*&fl=original,timestamp&collapse=urlkey&filter=statuscode:200, and the same for x.com and mobile.twitter.com): 3,370 distinct posts (1,944 from 2022, 1,134 from 2023, 292 from 2024-26). web.archive.org cannot be reached from cloud threads (connection reset) or from the laptop's sandboxed shell (403); it worked with curl.exe in a laptop Remote Control session, pushed as branch x-post-ids-2026-12-02. X's own timeline needs a sign-in and was not used.

## databento-holdings-and-roll (2026-11-10)
- 2016-18: every ES contract (ES.FUT) is on disk, so the next contract's bars for each roll week are already there and the roll fix is free.
- 2019-26: only the continuous series ES.v.0 (and the NQ and YM equivalents). It holds one contract at a time and rolls late, on the Tuesday of expiry week, so the next contract's bars from before the roll were never downloaded.
- Open-interest batch of 2026-10-31: no price bars, but enough to pick each roll date.
- Effect: ICT is sometimes already on the next contract while our series hasn't rolled, so levels are off by exactly the roll spread (2023-06-13: 45 points; 2024-09-17: 61 points). Report: PR #64.
- Roll-fix PURCHASED (Mase approved 2026-11-10 ~18:45 UTC: ES, NQ and YM, next contract's 1-minute bars for the 2 weeks before each expiry, quoted $4.12); the engine switched to the fixed-roll data in PR #65.
- Roll-fix quotes (Databento get_cost, 2019 to 2026-10-16): the next contract's 1-minute bars for the 2 weeks before each expiry cost $1.57 for ES only or $4.12 for ES, NQ and YM. ES.v.1 in full costs $3.61. Every contract's 1-minute bars for the whole period cost $15.98 for ES or $42.43 for all three. Daily bars per contract cost $0.15 for ES or $0.34 for all three. The credit left is about $28, which is unverified (the balance shows only on the portal's Billing page).
- Chart notes: ICT's opening range gap uses the 16:14 close, not 16:00, and a video's upload date can be a day after the session it shows.

## databento-credit (2026-11-16)
- Databento credit left is about $23.90: the roughly $28 quoted on 2026-11-10 less the $4.12 roll-fix purchase. This replaces the "about $28" in the roll-fix quotes bullet above. Still not confirmed on the portal's Billing page (the API does not show the balance).


## cloud-engine-data (2026-11-16)
- The fixed-roll engine parquets were not in the cloud shared folder; threads staged them read-only from the laptop on 2026-11-16. They are now at /mnt/project-files/mentorship/data/fixed_roll_2026-11-10/ (ES, NQ, YM: 1min_db, 1min_dbmeta, 1min_dbraw, 5min_db, 5min_dbmeta). The 1-minute study trades are at /mnt/project-files/mentorship/runs/bt_1m_2026-11-16/ (README.md, trades_and_skips.tgz). The cloud runner run.py takes --tf 1 for 1-minute bars (PR #80).
- The cloud container needs `pip install pyarrow` before it can read the fixed-roll parquets (noted 2026-11-17).

## smc-2026-note-dates (2026-11-17)
- The 2026 SMC playlist is not in date order and many per-video notes carry inferred dates, some wrong. Pin a session's date by matching the prices ICT says out loud to the NQ 1-minute file (09:30 open, 16:14 settlement, session highs and lows). Dates corrected this way (PR #90, runs/ict_calls_2026-11-17/README.md): 006/007 = Tue Sep 29 (not Thanksgiving week); 018 = Thu Sep 3 (not NFP Friday Sep 4); 138 = Thu Jan 29 (not Jan 8); 089 = Wed May 13; 027 = Tue Aug 25; 055 = Tue Jul 21 (the same trade 054 reviews); 030 = Thu Aug 20; 067 = Wed Jul 8; 095 = Tue Apr 21 (the pre-market short 097 mentions).

## ict-frames-and-macro-dates (2026-11-17)
- Frames for the Trade Executions playlist exist on the laptop for videos 6-71: C:\Users\mason\bottrading\data\ict_frames\PLVgHx4Z63paYhYt0DTyeBBxQomkeCEIq1\NN_<id>\tHHMMSS.s.webp (the file name is the position in the video as h m s). Videos 1-5 (2023-11-20 to 11-30) have none. Cloud threads can read them read-only with the folder tools, with no laptop writes (thread "Log ICT's calls from silent videos", PR #107): copy 4-7 frames per video, build 2-column contact sheets at 800x450, read the date, chart clock, fills and limit orders, then pin the fill price in the 1-minute file.
- (updated 2026-12-02) data/mentorship/macro_risk_dates.csv, the news calendar the engine reads, is in git since PR #109 (merged 2026-11-30 09:34 UTC; Mase approved adding it 2026-11-17 18:39 UTC), so cloud backtests and tests use the real calendar. Cloud runs before that used the built-in fallback calendar; PR #110 measured the difference as small (defaults 2019-26: 542 trades, -$34.3k with the real calendar against 544, -$35.5k with the fallback).
