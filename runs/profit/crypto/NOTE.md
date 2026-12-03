# Crypto lane: results in words (newest last)

## C1 (2026-12-03): momentum across coins, trend, and whether carry is alive
Pre-registration `PREREG_C1.md` (pushed at 8ea44a5 before any return was read; counts added at df850a2). Binance's
free files, every coin ever listed. CHOOSE 2019-03-05..2022-12-31 (1,398 days, 3.83 years, 30 coins); 2023 on SEALED
and unread. Scored once by `score_c1.py`. Dollars are at $1,000 of daily risk; a year is 365 days.

| row | days | Sharpe | t | t at 2x costs | before 2021 | 2021-22 | $ a year | worst drawdown $ |
|---|---|---|---|---|---|---|---|---|
| M1 momentum across coins, 14-day sort, 15 bp a side (LEAD ROW) | 1,398 | 1.04 | 2.03 | 1.50 | 1.10 | 0.99 | 19,781 | 20,589 |
| M1 a day late | 1,397 | 0.88 | 1.73 | 1.19 | 0.94 | 0.84 | 16,887 | 21,494 |
| M1 with a 7-day sort | 1,398 | 0.80 | 1.56 | 0.81 | 0.83 | 0.78 | 15,256 | 15,806 |
| M1 with a 21-day sort | 1,398 | 1.29 | 2.52 | 2.08 | 1.79 | 0.89 | 24,604 | 18,220 |
| M1 with a 28-day sort | 1,398 | 1.10 | 2.15 | 1.77 | 1.86 | 0.51 | 21,007 | 20,654 |
| M1 long side minus bitcoin (the shape a US account can trade) | 1,398 | 0.44 | 0.86 | 0.61 | -0.10 | 0.88 | 8,407 | 37,703 |
| M1 on perpetuals with funding, 8 bp a side (2020-04 on) | 1,005 | 1.00 | 1.66 | 1.43 | 1.99 | 0.68 | 19,160 | 17,870 |
| T1 trend, long or cash, 28-day | 1,398 | 1.24 | 2.43 | 2.35 | 1.46 | 1.07 | 23,735 | 27,219 |
| Control: hold the 30 coins | 1,398 | 0.49 | 0.96 | | 0.88 | 0.19 | 9,336 | 38,926 |
| Carry, bitcoin, 2020-01..2026-10 | 2,495 | 6.54 | 17.09 | | | | | |
| Carry, ether, 2020-01..2026-10 | 2,495 | 6.09 | 15.91 | | | | | |

### M1 is a LEAD by the written rule, a thin one
t 2.03 (Newey-West 2.02), positive in both halves, positive at twice the costs, positive a day late. A lead earns a
message to the coordinator, nothing more. The loop's counted bar (4.14) is not met. What a reader should know:
- Size: 74% a year on $1 long and $1 short, with 72% yearly swings; worst week -42%, worst drawdown -77% of the $1.
  Before costs the Sharpe is 1.31 (the published figure after 2020 is about 1.55), costs take 19% a year
  ($2.47 traded a week per $1 a side). Break-even cost 73 bp a side; at 40 bp a side (a small US account's fee) the
  Sharpe is 0.59, t 1.15.
- By year, dollars at $1k risk: 2019 -4,945, 2020 +40,605, 2021 +49,759, 2022 -9,654. Both halves are positive only
  because each holds one bull year. It paid in the two bull years and lost in the other two.
- 58% of the profit came from the 10 best days of 1,398 (without the 10 best and the 10 worst days the Sharpe is 1.16,
  so it is fat tails on both sides, not one lucky day). 26 of 46 months up; longest stretch under water 351 days.
- Both sides matter here: winners earned 27 bp a day, bitcoin 18, losers about 7. Half the edge is in SHORTING the
  losers, which needs perpetuals. On perpetuals with funding (row 7) it holds: Sharpe 1.00 on 2.75 years, and the book
  earned 3.7% a year of funding. Not correlated with bitcoin (0.01) or with holding coins (-0.06).
- The shape a US account can trade today (long the winners, short bitcoin) is weak: Sharpe 0.44, t 0.86, negative
  before 2021. So as built this is a Binance-perpetuals strategy, which a US person cannot trade.
- The 21-day and 28-day sorts scored higher. They are NOT promoted (written rule); the lead is the 14-day row.
- Checked: the builder's M1 equals a slow tranche-by-tranche recomputation to 3e-16 (`diag_c1.py`); the no-look-ahead
  test passes; the only daily moves beyond -50% in the universe are the LUNA collapse (2022-05) and one other day.

### T1 (trend on each coin) is a LEAD by its rule
Sharpe 1.24, t 2.43 (2.35 at twice the costs; 2.30 at 40 bp a side, since it trades little: 2.3% a year of cost).
Against holding the same 30 coins: beta 0.49, alpha 46% a year, t 2.91. It is in the market 52% of the time.
By year: 2019 +6,433, 2020 +40,884, 2021 +64,945, 2022 -21,352 (the control: -613, +28,565, +40,328, -32,523). It
still lost in 2022, about two thirds of what holding lost. Long-only on spot coins, so a US account can trade it.
Correlation with M1 0.09. This matches Han, Kang, Ryu: trend on each coin is the stronger of the two.

### Carry is NOT alive (closed)
Long spot, short the perpetual, in excess of bills, percent of $1 by year:
| | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (10 months) |
|---|---|---|---|---|---|---|---|
| bitcoin: funding | 17.3 | 30.6 | 4.2 | 7.9 | 11.9 | 5.1 | 2.6 |
| bitcoin: after bills | 16.2 | 30.6 | 2.1 | 2.7 | 7.0 | 1.1 | -0.5 |
| ether: funding | 27.5 | 37.5 | 0.8 | 8.3 | 13.0 | 4.9 | 1.7 |
| ether: after bills | 25.9 | 37.2 | -1.3 | 3.1 | 8.1 | 0.8 | -1.4 |
Whole sample Sharpe 6.5 (the paper's 6.45), but that is 2020-21. On the last 23 months (2024-12..2026-10) funding was
4.65% a year on bitcoin and 4.09% on ether against 3.91% on bills: +0.8% a year on bitcoin (t 3.14, Newey-West 1.82)
and +0.2% on ether (t 0.63). The written rule needed t >= 2 on both. In 2026 funding is below the bill yield and
negative on a quarter of the days. Before the one-off 46 bp of entry and exit costs and before margin capital. Closed.

### Counts
Eleven rows, CR0001-CR0011, in `../registry.csv`. Sealed years (2023 on) unread for every momentum and trend row.
Confirmatory 4 of 5, looks 4 of 5, ledger N 1,422: unchanged.

### Limits
Binance prices, equal weights, no market value in the files. 3.83 years with one full bull and one bear market.
Power was 15% at half the published size, so a t of 2.03 is as likely a lucky draw from a small effect as a true 1.0.
The sealed years (2023-01..2026-10, 3.8 years, unread) are the test. The look's pass line for M1 is in the
pre-registration. T1 had no look line written; proposed to the coordinator before any look: alpha against the control
positive at twice the costs, Sharpe at least half of 1.24, and alpha t >= 2 on CHOOSE and SEALED together.

Update 21:19 UTC: the coordinator approved one look at 2023-01..2026-10 with M1 and T1 frozen together. T1's pass line
is now in `PREREG_C1.md` (committed before the look). The look runs in a fresh thread from the handoff.

## The look at the sealed years (2026-12-03, run once): M1 PASSED its line, T1 FAILED its line
One look at 2023-01-01..2026-10-31 (1,400 days, 3.84 years), M1 and T1 frozen together, approved by the coordinator
21:19 UTC. Pass lines on mentorship at 559bb25; the readings of the lines, the rows and Note 4 pushed at 777e1b4
before the run; the build reproduced the committed CHOOSE days to 1e-10 before any sealed number was printed.
PROCESS MISS, said plainly: `look_c1.py` itself was meant to be in 777e1b4 and was not. `runs/` is in .gitignore and
the commit used `git add -A`, which skipped the new file; this was found after the run. The script was written before
the run and has not been edited since (file time 21:24:40 UTC, result 21:25:32 UTC; sha256 67fab76d...e79bb, the
version committed with the results). Every judged choice (how each line is read, the rows, the exclusion rule) was in
the pushed text; the list of names behind Note 4 was only in the script, and it touches the perpetual row alone. Rows
CL0001-CL0006 in `../registry.csv`. This is crypto's own sealed window, NOT the reserved 2023-26 look for P + S4.
Dollars at $1,000 of daily risk (sized on the window's own swings; sized on the CHOOSE swings in brackets).

| row | Sharpe | t | t at 2x costs | $ a year | worst drawdown $ | CHOOSE+SEALED Sharpe, t |
|---|---|---|---|---|---|---|
| M1 momentum across coins, spot, 15 bp a side | 0.72 | 1.41 | 0.77 | 13,783 (11,159) | 29,758 (24,094) | 0.89, 2.46 |
| M1 a day late | 0.69 | 1.36 | 0.70 | 13,223 | 27,635 | 0.79, 2.20 |
| M1 long side minus bitcoin (US-tradable shape) | -0.77 | -1.51 | -1.81 | -14,761 | 80,423 | -0.12, -0.32 |
| M1 on perpetuals with funding, 8 bp a side | 1.24 | 2.43 | 2.18 | 23,672 (26,812) | 20,455 (23,168) | 1.15, 2.94 |
| T1 trend, long or cash (US-tradable) | 0.17 | 0.34 | 0.22 | 3,272 (2,512) | 40,404 (31,014) | 0.77, 2.13 |
| Control: hold the 30 coins | -0.04 | -0.07 | | -724 | 45,325 | 0.26, 0.71 |

By year, dollars: M1 2023 +11,306, 2024 -3,010, 2025 +34,469, 2026 +10,101. M1 on perpetuals +17,750, +2,513,
+42,332, +28,202. T1 +24,045, +9,112, -11,490, -9,116. Control +18,355, +8,078, -24,053, -5,156.
M1's long side minus bitcoin lost in all four years.

### M1 against its line: PASSED, three of three
1. Net return at twice the costs above zero: +22.7% a year on $1 a side. PASS.
2. Sealed Sharpe at least 0.5175: 0.72. PASS.
3. t at least 2 on CHOOSE and SEALED together: 2.46 (Newey-West 2.56) on 2,798 days. PASS.
What a reader should know before calling it an edge:
- Alone, the sealed years are t 1.41. The pooled 2.46 is under the loop's counted bar (4.14), and M1 was the lead row
  of eleven on CHOOSE.
- All of it is now the SHORT side. Winners earned 1.1 bp a day, losers lost 10.3, bitcoin gained 13.9. The long side
  alone is flat (Sharpe 0.05); bitcoin beat the winners in every sealed year.
- It needs cheap fills: 42% a year on $1 a side after 19% a year of costs, break-even 48 bp a side (73 on CHOOSE). At
  a small US account's 40 bp a side the Sharpe is 0.17.
- Yearly swing 58%, worst week -25%, worst drawdown -90% of the $1 a side.
- On Binance perpetuals with funding the result is stronger: Sharpe 1.24, t 2.43 on the sealed years, 1.15 and t 2.94
  on all 2,405 days. But 27 points of its 103% a year are funding, and 63% of that funding came on 20 days: winners
  whose perpetual was being squeezed paid the longs (the long side RECEIVED 37%, 49% and 77% of $1 in 2023, 2025
  and 2026). Fills and position limits on those days are doubtful. Without any funding: Sharpe 0.92, t 1.80.
- The 230 perpetuals on metals, shares and funds were excluded by type (Note 4). Two of the nineteen names that could
  not be placed entered the perpetual universe: BSB (49 days) and BTW (57 days). No spot row is affected.

### T1 against its line: FAILED (one of three lines missed)
1. Alpha against the control at twice the costs above zero: +6.1% a year (t 0.50). PASS, barely.
2. Sealed Sharpe at least 0.62: 0.17. FAIL.
3. Alpha t at least 2 on CHOOSE and SEALED together: 2.75. PASS, carried by the CHOOSE years (sealed alone: 0.70).
T1 made 7% a year over bills with a 42% swing; at 40 bp a side 3%. It was in the market half the time and did what
half a holding of these coins did. Holding the 30 coins lost 3% a year over bills while bitcoin made 51% a year: in
2023-26 the money was in bitcoin, not in the other coins. T1 is CLOSED on these data (written rule: nothing changed
after the look).

### The US-tradable shapes
- T1 (long-only spot, the one a US account could trade as built): failed, above.
- M1's long side minus bitcoin: lost, Sharpe -0.77 (-1.03 at 40 bp a side), -$14,761 a year, drawdown $80,423.
- So nothing here is tradable from a US account. What passed is a long-short book that needs shorts in about six
  small coins a day on an offshore venue.

### Where this leaves the lane
- M1 is a passed look on Binance prices, not a US strategy. A US version would be a NEW rule (shorts only where a US
  venue lists futures on the coin: Coinbase's perpetual-style futures, CME). It would need its own pre-registration and
  has no unread years left: crypto's sealed window is now spent for this family, so the only clean test is paper.
- Not done, by the written rule: no other sort length, universe size, holding period or weighting.
- Counts: six look rows CL0001-CL0006. Confirmatory 4 of 5, looks 4 of 5 (the reserved look is untouched), ledger N
  1,422: unchanged.
