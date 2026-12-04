# PREREG FM1: strategies that traders post on forums (2026-12-04)

Thread "Test strategies traders post online" (Mase, 2026-12-04 00:18 UTC: "what about people posting trading strategies
on forums like reddit. there's probably some profitable traders on there"). Written and pushed BEFORE any return of any
rule below is computed. Exploratory screen: no confirmatory slot, no look. Every scored row is counted (ids FM0001 on).

## 1. What was searched, and what it found
Searched 2026-12-04 (web search and page reads; Reddit itself is reached only through search summaries and mirrors):
r/algotrading, r/Daytrading, r/LETFs, r/thetagang, r/options, r/futures, QuantConnect and Quantopian forums, Elite
Trader, TradingView public scripts, Composer's shared strategies, and the Substack posts those threads link to.

What the search says before any test:
- NO post was found that has both a broker-verified track record and fully stated rules. The posts with live results
  ("3 months of live trading with proof", "5 months update of live automated trading", "Full 2 year data", the
  regime-based overnight post with 69 live trades) do not give their rules; the posts with full rules give a backtest.
- So the test this lane can make is the one the posters could not: the rule exactly as posted, with costs, on years
  the poster had not seen when posting (where our choosing years hold any), and against simply holding the fund.

## 2. The ranked candidates (plausibility, then cost-robustness, then data)

| # | strategy, where posted | rule complete? | already covered here? | tested in FM1? |
|---|---|---|---|---|
| 1 | Shorting small-cap gap-ups at the open (r/Daytrading and short-selling communities; Stonks Capital post of 2025-03-24 gives the base case) | yes, except the stop size (a reader's 30% is used) | no: single-stock intraday short, new family | YES (FM-E) |
| 2 | QQQ dip-buy "A Mean Reversion Strategy with 2.11 Sharpe" (r/algotrading 2024-05-20, from Quantitativo) | yes | family of the closed low-close rule (ES 2019-22 and 2010-13), but a different, fully stated rule on 19 years of QQQ | YES (FM-A) |
| 3 | "TQQQ For The Long Term" (r/LETFs, then Composer; 2022) | yes (tree recalled; tickers confirmed on Composer's page) | no | YES (FM-C) |
| 4 | "In & Out" (Quantopian, continued on QuantConnect 2020-10; Peter Guenther) | yes (the QuantConnect port's code) | no | YES (FM-B) |
| 5 | Connors RSI(2) on SPY (the staple of Elite Trader and TradingView scripts; book of 2008) | yes | same family as 2 | YES (FM-D): it has 9 post-publication choosing years |
| 6 | Hold 3x funds above the 200-day average ("Leverage for the Long Run", r/LETFs) | yes | YES: trend and volatility timing of SPY (S2, S3; S3 had no alpha over holding SPY) | no |
| 7 | HFEA, 55% UPRO and 45% TMF held and rebalanced (Bogleheads 2019, r/LETFs) | yes | not a timing rule: borrowed buy-and-hold | no |
| 8 | 0DTE SPX iron condors, the wheel (r/thetagang, r/options) | partly | YES: options lane closed (P7; chains are paid data, quote on file) | no |
| 9 | Turnaround Tuesday, Double 7s, IBS below 0.2 (Elite Trader, Quantified Strategies) | yes, many variants | same family as 2 and 5; one rule of each kind is enough | no |
| 10 | Regime-based overnight holds of leveraged ETFs (r/Daytrading 2025, 69 live trades) | NO (rules sold, not posted) | overnight drift closed | no |

## 3. Windows
- ETFs (FM-A to FM-D): the lane's standing seal in `daily_data.py`: CHOOSE = first bar to 2013-12-31 and 2019-01-01 to
  2022-12-31. SEALED = 2014-18 and 2023 on. Signals may read sealed closes (a 200-day average for January 2019 needs
  2018); no return dated in a sealed year is computed, printed or saved.
- Single stocks (FM-E): the opening breakout lane's file (Alpaca daily bars 2016-21, dead tickers included). CHOOSE =
  2016-01 to 2021-12. 2022 on is sealed and not on disk.
- Periods for "positive in each period": ETFs, to 2013 and 2019-22; FM-E, 2016-18 and 2019-21.
- Post-publication years inside CHOOSE: FM-B 2020-11 to 2022-12; FM-D 2009 to 2013 and 2019-22. FM-A (posted 2024-05)
  and FM-C (posted 2022) have none: their CHOOSE rows are replications of the poster's own backtest years.

## 4. Common to the ETF rules
- Daily bars from Yahoo (open, high, low, close as Yahoo gives them, adjusted for splits; `adjclose` for returns, so a
  return is a total return). Indicators are computed on close (high and low for FM-A), all through the close of day t.
- Fill at the close of the signal day, as the posts assume (a market-on-close order from a signal read just before
  the close). Each row also prints "a day late" (every position taken one close later): a description, not a row.
- Return of a day = position x (fund return - bill rate); flat days earn 0 excess. Bill rate: `^IRX` / 252, known the
  day before. Statistics on ALL scored days, flat days included.
- Costs a side, bp of traded value: SPY, QQQ, TLT, IEF 2; TQQQ, UPRO, SPXL, TECL, SQQQ 5; UVXY 10. A switch from one
  fund to another is two sides. Every row is also scored at twice the costs.
- RSI is Wilder's (smoothing 1/n). SMA is the simple average of closes including day t.
- Alpha: ordinary regression of the row's daily net excess return on the excess return of the fund it times (FM-A QQQ;
  FM-B SPY and the 50/50 TLT + IEF mix; FM-C TQQQ; FM-D SPY).

## 5. The rules, as posted

### FM-A: QQQ dip-buy (r/algotrading 2024-05-20; rules read on the 2024-10-30 repost)
QQQ. range25 = 25-day mean of (High - Low). IBS = (Close - Low) / (High - Low). band = 10-day highest High - 2.5 x range25.
- A1 (posted Sharpe 1.83, 14.6% a year, drawdown 24.7%): buy at the close when Close < band and IBS < 0.3. Sell at the
  close when Close > yesterday's High.
- A2 (posted Sharpe 2.11, 13.0% a year, drawdown 20.3%) = A1 plus "close the trade whenever the price is lower than the
  300-SMA": on any day after the entry day, also sell at the close when Close < 300-day SMA. Entries are unchanged.
  A2 is the LEAD ROW of FM-A.
A day with High = Low has no IBS and no entry. Exits are checked from the day after entry.

### FM-B: In & Out (the QuantConnect port, code headed "Based on 'In & Out' strategy by Peter Guenther 10-04-2020")
In: SPY 100%. Out: TLT 50% and IEF 50%. Each trading day d, from the last 252 closes ending the day BEFORE (d-1):
- ret = close / (mean of the closes 55 to 65 trading days earlier) - 1, for each day of the window.
- Eight signals: XLI, DBB, IGE, SHY, minus UUP, minus (GLD - SLV), minus (XLU - XLI), minus (FXF - FXA), each on ret.
- A signal is extreme when its latest value is below the 1st percentile (numpy nanpercentile, linear) of its own
  values in the window.
- wait = int(max(0.5 x previous wait, 15 x max(1, GLD/SLV, XLU/XLI, FXF/FXA))) on the latest ret values, start 15;
  wait used = min(60, wait).
- If any signal is extreme: out, and the out-day is today. If today >= out-day + wait used: in again.
- Out is acted on the same day; in is acted on only on the last trading day of a week (the port's weekly job).
- The port trades 75 minutes after the open of day d. Here the trade is filled at the CLOSE of day d (later, never
  earlier, than the port). Start: the first day every fund has 253 closes (UUP and DBB list in early 2007).
Posted result of the port: 2008 on, 20.2% a year, Sharpe 1.62, drawdown 15.4%.
Rows: all CHOOSE days from 2008 (LEAD ROW), and the post-publication days 2020-11-01 to 2022-12-31.

### FM-C: TQQQ For The Long Term (r/LETFs, shared on Composer; trades once a day near the close)
All indicators on each fund's own closes; RSI is RSI(10).
- If SPY > its 200-day SMA: if RSI(TQQQ) > 79 hold UVXY; else if RSI(SPXL) > 80 hold UVXY; else hold TQQQ.
- Else: if RSI(TQQQ) < 31 hold TECL; else if RSI(SPY) < 30 hold UPRO; else if TQQQ < its 20-day SMA hold whichever
  of SQQQ and TLT has the higher RSI; else if RSI(SQQQ) < 31 hold SQQQ; else hold TQQQ.
100% in the one fund, decided at each close, held to the next. Start 2011-10 (UVXY lists).
Source limit, stated: the tree is as recalled from the Reddit post and its Composer copies; Composer's page for the
"Reddit Post Link" copy confirms the eight funds and daily trading and lists its out-of-sample start as 2023-01-24;
the thresholds could not be re-read today (the page shows prose only). Composer's own backtest: Sharpe 1.78,
drawdown 56.7%.

### FM-D: Connors RSI(2) on SPY (Short Term Trading Strategies That Work, 2008; the forum version)
Buy at the close when Close > 200-day SMA and RSI(2) < 10. Sell at the close when Close > 5-day SMA.
Rows: all CHOOSE days from 1994 (LEAD ROW), and the post-publication CHOOSE days (2009 to 2013, 2019-22).

### FM-E: shorting small-cap gap-ups at the open (Stonks Capital 2025-03-24: "short the open on every gap up and
cover at the close", gaps over 50% with pre-market volume over $200k, a wide stop; a reader's replication used 30%)
Every ticker in the Alpaca daily file, each day t:
- prior close in today's shares = previous split-adjusted close x (today's raw close / today's split-adjusted close);
  the previous bar must be within 5 calendar days.
- gap = open / prior close - 1, with 0.50 <= gap <= 5.00 (above 5 is treated as a data error), and open >= $1.00.
- Liquidity (the daily file has no pre-market volume, so two stand-ins, each a row):
  E1 (LEAD ROW): the day's own dollar volume (volume x vwap) >= $2,000,000. This reads the day's close-of-day
  volume, which is not known at the open; stated as a limit.
  E2: mean dollar volume of the previous 20 bars (at least 10) >= $200,000. Nothing from day t.
- Short at the open. Stop at open x 1.30: if the day's high >= the stop, cover at the stop; else cover at the close.
- Fills, as the post models them: entry 1% below the open, cover at the close 1% above it, cover at the stop 2% above
  it. Borrow and locate: 1% of the position a trade (the post's $0.01 a share is its author's own average and is too
  kind for hard-to-borrow names). Twice the costs doubles all four.
- Trade return = (entry fill - cover fill) / open - borrow. A day's return = sum of its trades at 5% of equity each;
  with more than 20 trades in a day each gets 1/n. Days without a trade score 0.
What no backtest can show, stated before the run: whether the shares could be borrowed at all, and what a stop fills
at through a trading halt. So FM-E can be a lead at most; its real test would be a paper account against a broker's
locate list.

## 6. Power (Phi(net Sharpe x sqrt(years) - 2), at about half the posted size)
| rule | posted | planned net | CHOOSE years | t, power |
|---|---|---|---|---|
| FM-A | 2.11 (a commenter: about 0.65 counting flat days) | 0.5 | 18.8 | 2.2, 57% |
| FM-B | 1.62 | 0.8 | 9.9 | 2.5, 70% |
| FM-C | 1.78 | 0.9 | 6.2 | 2.2, 59% |
| FM-D | about 0.8 to 1.0 in forum backtests (memory) | 0.45 | 23.9 | 2.2, 58% |
| FM-E | not given in numbers | 1% a trade net on about 300 trades a year | 6 | above 80% if there at all |
All clear the 50% line for an exploratory lane.

## 7. Rows and the written test
| id | row |
|---|---|
| FM0001 | FM-A1 |
| FM0002 | FM-A2 (lead) |
| FM0003 | FM-B, all CHOOSE days (lead) |
| FM0004 | FM-B, post-publication days |
| FM0005 | FM-C (lead) |
| FM0006 | FM-D, all CHOOSE days (lead) |
| FM0007 | FM-D, post-publication days |
| FM0008 | FM-E1 (lead) |
| FM0009 | FM-E2 |

A lead row is a LEAD only if ALL hold, after costs: t >= 2 on daily returns; positive in each period; positive at
twice the costs; and for the ETF rules alpha t >= 2 against the fund it times (a rule that is only the fund's own
return is not an edge); and for FM-B and FM-D a positive mean on the post-publication days. Anything else: "not a
lead", closed as posted: no other threshold, lookback, fund or stop is tried on these years.

A lead is not a result. It is below the counted bar (4.14) unless its t says otherwise, and it earns only a request
to the coordinator for this lane's own look (2014-18 for the ETF rules; and, for the question that matters for FM-A
and FM-C, the years after their posts, which are sealed and need the coordinator's ruling). Nothing sealed is read here.

## 8. Order of work
1. Push this file. 2. Download the extra Yahoo bars (counts only). 3. Push builders and tests; `--dry` run on
scrambled returns to check the plumbing. 4. One real run: `python3 runs/profit/portfolio_fm1.py`. 5. NOTE.md, registry,
PR. Scored once; not run again to choose.
