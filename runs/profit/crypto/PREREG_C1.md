# Crypto lane, pre-registration C1: momentum across coins, trend, and a check that carry is alive (written 2026-12-03, before any return was computed)

Lane from the strategy map (family 4), opened by the coordinator at 20:38 UTC. Goal (Mase, 2026-12-03): strategies
that make a profit after costs, any market. Rules carried over unchanged: rule and pass line pushed before a return is
read, a power line first, realistic fees and spreads, statistics by day, every scored row counted, dollars at $1k risk
with drawdown, sealed years fixed up front.

When this file was committed, what had been read in this lane: the papers below, the NAMES of the symbols in Binance's
public files (776 spot coins against USDT and 935 perpetuals, delisted ones included), and nothing else. No price,
return, mean, sign or t of any row below had been computed. The start date of the window and the day counts are filled
in under "Counts" in a second commit, from counts of coins only, before the scorer is run.

## The split (this lane's own; crypto has no spent years)
- CHOOSE: first bar (2017-08) .. 2022-12-31.
- SEALED: 2023-01-01 on. This is the project's standing sealed line, so a crypto sleeve can later sit in one basket with
  P (whose last look is 2023-26) on the same dates. The files are built with the sealed part in separate files that the
  loader does not open. A look needs the coordinator.
- One declared exception, for the carry check only (below): BTC and ETH funding rates, their spot-minus-perpetual daily
  spread and the bill yield are read for EVERY year. That is what "is carry alive now" means, and the published work
  already reports it to 2025-05. The carry file holds no price and no coin return, so it cannot show a momentum result.
- Both windows hold a bull and a bear market (CHOOSE: 2020-21 up, 2022 down; SEALED: 2023-24 up, then mixed).

## Papers read first (today) and the published sizes
- Liu, Tsyvinski, Wu, "Common Risk Factors in Cryptocurrency" (J. Finance 2022; NBER 25882), 2014-2018, coins above $1m
  of market value, weekly sorts into fifths, value weights: top minus bottom fifth by past return earns 2.7% a week
  (1-week), 3.3% (2-week), 4.1% (3-week), 2.5% (4-week); nothing at 8 weeks and longer. Stronger in the larger half
  (4.2% against 0.6%). Shorting bitcoin instead of the bottom fifth "virtually does not change" the result.
- Cong and co-authors, "Cryptocurrency as an Investable Asset Class: Coming of Age" (arXiv 2510.14435), to 2025-09:
  the 2-week version earns 2.6% a week (t 3.89) on the full sample and 2.1% a week (t 3.70) after 2020; almost all of
  it is the LONG side (top fifth 2.1%, bottom fifth 0.1%). 297 weeks at t 3.70 is a yearly Sharpe of about 1.55,
  before costs, on thousands of coins.
- Fieberg, Liedtke, Poddig, Walker, Zaremba, "A Trend Factor for the Cross Section of Cryptocurrency Returns" (JFQA
  2025), 2015-04..2022-05: a combined trend signal earns 3.84% a week in the larger half and 2.51% in the largest tenth;
  turnover 68% a week; breaks even at 1.41% a side.
- Against it: Han, Kang, Ryu, "Time-series and cross-sectional momentum in the cryptocurrency market" (abstract only;
  the file was refused): with real fees, tick sizes and liquidations, trend on each coin is strong and momentum ACROSS
  coins is weak. Other studies (secondary) find it weak once small coins are removed, and one large-coin study reports a
  crash that erases years. So the question for us is the liquid, tradable end, after costs.
- Carry: Schmeling, Schrimpf, Todorov, "Crypto carry" (BIS WP 1087); He, Manela, Ross, von Wachter, "Fundamentals of
  Perpetual Futures" (arXiv 2212.06888: Sharpe 1.8 for bitcoin at the highest Binance fees, 2020-2024);
  arXiv 2510.14435: long spot, short perpetual on bitcoin, funding about 8% a year, Sharpe 6.45 on 2020-08..2025-05,
  4.06 from 2024, negative in 2025.

## Data
Binance's public files (data.binance.vision), free: daily bars of every spot coin against USDT, daily bars of every
USDT-margined perpetual, and funding payments, including coins that were later delisted (LUNA, FTT, BCC and so on are
there). Loader `crypto_data.py`. A bar is dated by the UTC day it opens on. No market value is in these files, so
size is measured by dollar volume and weights are equal.
Excluded by type, from names alone: stablecoins and fiat, gold and wrapped or staked copies, tokenised stocks,
leveraged tokens (UP / DOWN / BULL / BEAR). The lists are in `crypto_data.py`. A symbol whose bars stop for two days
or more and start again is a new coin after the gap (the old LUNA and the new LUNA share a symbol).
Limit, said up front: these are Binance prices. A US account cannot trade Binance or its perpetuals. What a US account
can do is hold the long side on a US exchange and hedge with bitcoin futures (CME, or Coinbase's perpetual-style
futures since 2025-07). Row 6 is that shape.

## The universe (decided each day from bars up to that day's close only)
A coin is eligible when it has 42 unbroken daily bars and the standard deviation of its daily return over the last 28
days is at least 0.5% (a peg is not a coin). The universe is the 30 eligible coins with the highest median daily
dollar volume over the last 28 days. The rule is live on days with at least 20 eligible coins. Scoring starts seven
days after the first live day, when the book is full.

## M1, the rule (the lead row)
Each day, at the 00:00 UTC close, sort the universe by the return of the last 14 days (the 2-week version, the one with
evidence after 2020). Buy the top fifth (6 of 30) in equal dollars, short the bottom fifth in equal dollars, $1 a side,
and hold for 7 days without trading. One seventh of the book is re-formed each day (seven overlapping one-week
tranches), so the result does not depend on which weekday a "week" starts. Daily return = long side minus short side.
Cost: 15 bp a side on every dollar traded (Binance's standard 10 bp taker fee plus 5 bp for spread and slippage), on
both legs, counted from the old tranche's value at the time it is replaced. Twice the costs = 30 bp a side. Printed
beside the row: the t at 40 bp a side (about a small US account's fee on Kraken Pro or Coinbase Advanced), the
break-even cost, turnover, the long and the short side alone.
What the row leaves out, and row 7 measures: before perpetuals existed a short could not really be held, and a short
pays or earns funding.

## Rows (all counted; ids CR0001 to CR0011 in runs/profit/registry.csv)
1. M1, CHOOSE window. THE LEAD ROW. With twice the costs beside it.
2. M1 a day late (decided at one close, entered at the next).
3. M1 with a 7-day sort.  4. M1 with a 21-day sort.  5. M1 with a 28-day sort. (The papers' other three lengths.)
6. M1's long side minus bitcoin (long the top fifth, short $1 of spot bitcoin, held; the shape a US account can trade).
   Cost 15 bp a side on the long side.
7. M1 on perpetuals with funding (universe, sort and returns from the perpetuals' own bars; a long pays the funding
   rate and a short receives it; 8 bp a side = 5 bp taker fee plus 3 bp). From the first day with 20 eligible
   perpetuals to 2022-12-31. This is the fully tradable version, on a shorter window.
8. T1, trend: each coin of the universe is held (1/N of $1) when its own 28-day return is above zero, otherwise cash;
   same seven tranches; 15 bp a side; return in excess of bills.
9. Control: hold the whole universe in equal dollars (same tranches and costs; in excess of bills). T1 is judged
   against it: beta, alpha and the t of the alpha.
10. Carry, bitcoin: long $1 spot, short $1 perpetual, held without trading. Daily return = spot return minus perpetual
    return plus the funding received, minus the bill yield on $1. 2020-01 (or the first funding payment) to 2026-11.
11. Carry, ether: the same.
Printed beside them (description): by year, halves (before 2021 and 2021-22), correlation of M1 with bitcoin and with
the control, the worst week, dollars at $1k of daily risk with drawdown, and percent a year on $1 a side.
Statistics: plain t of the daily mean; Newey-West with 7 lags printed (the tranches overlap for 7 days); a year is 365
days. Dollars: the daily series scaled so one standard deviation is $1,000.

## The lane's rule (written before the run)
M1 is a LEAD if row 1 has t >= 2, is positive before 2021 and in 2021-22 each alone, is positive at twice the costs,
and row 2 (a day late) is positive. A lead earns only a message to the coordinator, who decides any look at 2023 on.
If a look is granted, its pass line is fixed here: the same rule and costs on 2023-01..2026-11, net return positive at
twice the costs, Sharpe at least half the CHOOSE Sharpe, and t >= 2 on CHOOSE and SEALED together.
T1 is a lead only if its alpha against the control has t >= 2 (otherwise it is holding coins part of the time).
If M1 is not a lead it is closed on these data: no other sort length, universe size, holding period or weighting is
tried, and rows 3 to 5 are not promoted. The loop's counted bar (t 4.14) is printed beside row 1.
Carry is ALIVE if, on the last 24 months (2024-12..2026-11), the return in excess of bills is positive with t >= 2 on
bitcoin and on ether. Otherwise it is closed as dead or too thin. Alive earns a message, not a trade: the US venue
(Coinbase's hourly funding, CME basis) would have to be measured separately.

## Power, honestly
t = net Sharpe x square root of the years. The published size after 2020 is a Sharpe of about 1.55 before costs on
thousands of coins. Costs: if half of each fifth changes each week, about $2 is traded per $1 a side per week, 30 bp a
week or 16% a year, about 0.25 of Sharpe on a book with 60% yearly swings.
- At the full published size (1.3 after costs) on about 4 CHOOSE years: t 2.6, power 72%.
- At half the published size (0.5 after costs), which is what our replications have come in at: t 1.0, power 16%.
- The 50% line needs a net Sharpe of 1.0.
So this is under the exploratory 50% line at the planning size, as the map said (28% to 55%). It is built because the
coordinator opened the lane, it is free, and the long side is something a small account can trade. A "nothing" will
not show the effect is absent in small coins; it will say the liquid end does not pay enough to see in four years.
Carry: the daily series has a tiny standard deviation, so the check has power; its question is the level against bills.

## Counts
Eleven scored rows, ids CR0001 to CR0011 (prefix CR, this lane's own). Shared count before: 1,487 plus whatever the
other open lanes add (the coordinator totals). Confirmatory stays 4 of 5; looks stay 4 of 5; ledger N stays 1,422.

## Counts and three notes, added before the scorer was run (coin counts and dates only; still no return read)
- Spot: bars 2017-08-17..2022-12-31, 362 coins after the exclusions. First day with 20 eligible coins 2019-02-26, so the
  scored window is 2019-03-05..2022-12-31: 1,398 days, 3.83 years. The universe holds 30 coins on all but 65 days of
  2019. Power on 3.83 years: 71% at the full published size, 15% at half.
- Perpetuals: bars from 2020-01-01, 163 coins; first live day 2020-03-25; 1,005 scored days, 2.75 years.
- Note 1 (a defect in the files, not a choice): Binance's monthly perpetual files lack 2022-02-26..28 and
  2022-04-01..02 for 48 symbols. Holes of up to 10 days are filled from Binance's daily files (247 of 255 bars found;
  none of the 41 missing spot bars has a daily file, so those are real halts or delistings).
- Note 2: index perpetuals (BTCDOM, DEFI, FOOTBALL, BLUEBIRD, DOTECO) are baskets, not coins, and are excluded by type.
- Note 3: Binance has not yet published the spot file for 2026-11, so the carry rows end 2026-10-31 and "the last 24
  months" is 2024-12..2026-10 (23 months).

## T1's pass line for the look (added 2026-12-03 after the CHOOSE rows were scored, BEFORE any sealed bar was read)
The CHOOSE result is known (T1 Sharpe 1.24, t 2.43; alpha against the control t 2.91); nothing dated 2023 or later
has been read for any momentum or trend row. The coordinator approved ONE look at 2023-01..2026-10 with M1 and T1
frozen together (21:19 UTC). M1's pass line is above and unchanged. T1 had none, so it is fixed here:
T1 passes the look if, on 2023-01..2026-10 with the same rule and costs, (1) its alpha against the control (hold the
universe in equal dollars) is positive at twice the costs, (2) its Sharpe is at least 0.62 (half the CHOOSE Sharpe),
and (3) the alpha against the control has t >= 2 on CHOOSE and SEALED together.
Each rule passes or fails on its own line. The look is run once; no rule, cost, universe or sort length is changed
after it. The look rows are counted (ids CL0001 on).

## The look: readings, rows and one note (added 2026-12-03 with `look_c1.py`, pushed BEFORE the look was run)
Written by the thread that runs the look. Nothing dated 2023 or later had been read when this was pushed, except the
NAMES and first-listing DATES of the symbols in the sealed files and their date range (no price, volume or return).
- Window: returns dated 2023-01-01..2026-10-31 (1,400 days, 3.84 years). The perpetual files run to 2026-11-30 and are
  cut at 2026-10-31, the last day of the spot files.
- Seam: `look_c1.py` builds CHOOSE and SEALED as one series with the functions `score_c1.py` used, and must reproduce
  the committed CHOOSE days (`results/c1_daily.csv`) to 1e-10 before any sealed number is printed.
- M1's line, as read: (1) mean daily net return at 30 bp a side above zero on the sealed days; (2) sealed Sharpe at
  15 bp a side at least 0.5175 (half of 1.035); (3) the plain t of the daily mean over the CHOOSE and SEALED days
  together at least 2.
- T1's line, as read: (1) the alpha of T1 at twice its costs against the control at the control's standard costs, on
  the sealed days, above zero (the stricter of the two readings; the other is printed as description); (2) sealed
  Sharpe at 15 bp a side, in excess of bills, at least 0.62; (3) one regression over the CHOOSE and SEALED days together
  at standard costs, plain t of the alpha at least 2 (the statistic that gave 2.91 on CHOOSE; Newey-West beside it).
- Rows, all counted, ids CL0001 to CL0006: M1; M1 a day late; M1's long side minus bitcoin; M1 on perpetuals with
  funding; T1; the control. The 7-, 21- and 28-day sorts are not read on the sealed years. Printed beside them: both at
  40 bp a side (a small US account's fee), by year, dollars at $1k of daily risk with drawdown (sized on the window's
  own swings, and sized on the CHOOSE swings), the sides of M1, correlations.
- Note 4 (a type exclusion, from names and listing dates alone): from 2025-12 Binance lists perpetuals on gold, silver,
  oil, shares, funds and private companies (XAU, TSLA, NVDA, SPY, OPENAI and others; 241 in all). They are not coins and
  are excluded from the perpetual row by type, like the index perpetuals of Note 2. The rule: a perpetual first listed
  on or after 2025-12-01 is excluded when its name is in the list in `look_c1.py` or when its name plus "B" is one of
  the spot tokenised stocks already excluded. Nineteen late names could not be placed from the name alone; they stay
  in as coins, and any that enters the universe is printed. No spot row is touched (the spot lists were complete), so
  neither pass line depends on this note. CHOOSE is unchanged (the dry run checks that no CHOOSE perpetual is dropped).
- The look is run once. `look_c1.py look` refuses to run when its result file exists.
