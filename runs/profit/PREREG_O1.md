# Profit lane, pre-registration O1: the 5-minute opening range breakout on "stocks in play", with fills taken from quotes (written 2026-12-03, before any return of the rule was computed)

Family 2 of `STRATEGY_MAP_2026-12-03.md`. Paper: Zarattini, Barbon, Aziz, "A Profitable Day Trading Strategy for the
U.S. Equity Market" (SFI Research Paper 24-98, first version 2024-02-16), read in full today (the PDF on the authors'
site). Same first author as our S1, which died at twice its costs. The whole question here is the cost: the paper
charges a commission and nothing else, and its stop is a tenth of a day's range, so a cent of slippage is a large part
of the risk on every trade. This lane replaces the assumption with measured quotes.

Second part (C1, at the end): a per-side trading-cost measurement at the open and the close for liquid names, asked
for by the coordinator for the parked week-reversal lead (PR #375).

When this file was committed, what had been read in this lane: the paper; a secondary summary of two re-runs (below);
from Alpaca, to test the feed: seven 5-minute bars and three daily bars of AAPL (2016-01-04..06), yearly volumes of
AAPL, META, TWX, LNKD and of the first tickers of the enumeration, first and last bar dates of eight dead tickers,
five quotes and three trades of AAPL on 2019-03-04. No return, mean, sign or t of the rule had been computed or seen
on our own data.

## What the paper says (its numbers)
- Data: CRSP universe, about 7,000 stocks listed on NYSE and Nasdaq, 2016-01-01..2023-12-31, free of survivorship
  bias, intraday bars from IQFeed, not adjusted for splits. (QQQ is in its tables, so funds are in its universe.)
- Filters each day: opening price above $5; average volume of the previous 14 days at least 1,000,000 shares; ATR of
  the previous 14 days above $0.50. Relative volume = volume of the first 5 minutes / mean first-5-minute volume of
  the previous 14 days; it must be at least 100%; the 20 highest are traded.
- Direction: first 5-minute candle up (close > open) = long only, down = short only, doji = no order. Entry: a stop
  order at the 5-minute high (long) or low (short). Stop loss: 10% of the 14-day ATR from the executed entry price.
  No target; what is not stopped is closed at 16:00.
- Size: a stopped trade loses 1% of the capital allotted to that position; leverage capped at 4x. Start $25,000.
  Commission $0.0035 a share. No spread, no slippage.
- Results 2016-23: all filtered stocks ("base") Sharpe 0.48, 3.2% a year. Top 20 by relative volume: total return
  1,637%, 41.6% a year, volatility 14.8%, Sharpe 2.81, daily hit ratio 48.4%, drawdown 12%, alpha 35.8%, beta 0.00.
  Average trade 0.08 R when relative volume is above 100% (-0.02 R below), 0.38 R above 3,000%. Winning trades per
  ticker are about 17 to 24% of trades: most trades are stopped. 15-minute range Sharpe 1.43, 30-minute 0.21,
  60-minute 0.40.
- Re-runs (secondary summary read today, not our data): QuantConnect on 2016 alone, Sharpe 2.4, no spread. A public
  re-test on Alpaca ticks (github OMV0601/ORB) reports for 2016-23 +0.16 R a trade at zero slippage and -0.23 R at
  5 bp a side; for 2024-01..2026-10 0.00 R at zero and -0.34 R at 5 bp; and total returns from -99.6% to +141,000%
  depending on the fill rule. That last range is why the fill rule below is fixed before anything is run. NOTE: this
  is someone else's reading of years this lane seals (2022 on); it is recorded here as seen.

## Data (free; Alpaca SIP history with Mase's paper-account key; DATA ONLY, no order is ever sent)
- Feed: `feed=sip`, raw prices, from 2016-01-04. Bars, trades and quotes (the national best bid and offer) all answer.
- Tickers: the bar endpoint answers for dead tickers (TWX, YHOO, LNKD) and drops unknown ones, so every one-to-four
  letter string is asked (475,254) and the ones with bars are kept; longer and dotted tickers come from Alpaca's asset
  list (active and inactive, not OTC). Faults, stated: (1) a five-letter ticker that died before the asset list began
  is missing; (2) a company that changed ticker is found under its latest ticker only (FB answers as META), which is
  what we want; (3) a ticker used by two companies in turn is one series. All security types are kept, as in the
  paper's universe (funds included).
- Splits: the day's filters compare today with the previous 14 days, so earlier volumes and prices are put on the share
  basis of the day traded, using the ratio of Alpaca's raw to split-adjusted daily close. (Without this a 10-for-1
  split makes a stock look ten times "in play" for 14 days. The paper does not say what it did.)
- Files: `/mnt/project-files/mentorship/data/alpaca_sip/` (`sip_data.py` is the loader). Intraday data dated 2022 or
  later is not downloaded in this lane.

## Windows
- Usable history: 2016-01-04..2026-11-30 (10.9 years). The first tradable day is the 15th trading day of 2016.
- CHOOSING YEARS: 2016-01..2021-12 (6.0 years; all inside the paper's own sample, so this is a replication, not an
  out-of-sample test).
- SEALED, this lane's own window: 2022-01-01..2026-11-30 (4.9 years: two years of the paper's sample and 2.9 years
  after its publication). No return dated there is computed, printed or saved. A look needs the coordinator's go and
  is separate from the five holdout looks.
- Note for other single-stock lanes: this lane reads 2016-18 for THIS rule only (intraday returns of the twenty most
  unusual stocks of each day). The X1 reversal lane's 2014-18 seal is not touched by C1 (which uses 2019-21 only).

## Definitions (fixed)
- Trading days: days with a daily bar of SPY. Times are New York time.
- Daily inputs for day d, from the 14 trading days before d (all 14 daily bars required), on the share basis of d:
  AVGVOL = mean daily volume; ATR = mean of the true range (max of high-low, |high-previous close|,
  |low-previous close|), a plain mean, not Wilder's smoothing.
- OR = the 5-minute bar starting 09:30 (Alpaca `5Min`; it includes the opening auction print). OPEN, HIGH, LOW, CLOSE
  and ORVOL are that bar's. RELVOL = ORVOL / mean of ORVOL over the 14 trading days before d (a day with no bar counts
  as zero volume; the mean must be positive).
- ELIGIBLE on d: OPEN > $5, AVGVOL >= 1,000,000, ATR > $0.50, RELVOL >= 1.
- PICKS: the 20 eligible names with the highest RELVOL (ties by ticker). A pick with CLOSE = OPEN gets no order.
  CLOSE > OPEN: buy stop at HIGH. CLOSE < OPEN: sell-short stop at LOW. The order is live from 09:35:00.
- R = 0.10 x ATR, rounded to the cent (at least one cent). The stop loss is R away from the ENTRY FILL.
- Trigger (tick rows): the first trade at or after 09:35:00.000 at or through the level (>= HIGH for a buy), counting
  only trades that can set the last sale: trades carrying any of the conditions C, G, H, I (odd lot), L, M, N, P, Q,
  R, T, U, V, W, Z, 4, 7, 9 are ignored. The stop loss triggers the same way from the entry fill time on. To find the
  minute, 1-minute bars are scanned for the first bar that reaches the level, then that minute's trades are read; if
  no counted trade reaches it, the scan goes on.
- Exit when not stopped: the day's official close (the daily bar's close; a market-on-close order, no spread).
  No new entry in the last minute of the session.
- Fills, by row:
  - "at the level" (the paper's assumption): entry at HIGH or LOW exactly, exit at the stop price exactly.
  - "at the quote" (realistic): the triggered stop becomes a market order that reaches the market L after the
    trigger trade and is filled at the national best offer (buy) or bid (sell) in force at that instant. L = 100 ms;
    the pessimistic row uses L = 1 s. Sizes are small (the paper's $25,000 account holds tens to a few hundred
    shares a position), so the best quote's size is taken as enough.
- Commission: $0.0035 a share each side (the paper's), no minimum. A second realistic row has zero commission.
- P&L of a trade in R: side x (exit - entry) / R, less commissions / R.
- Weight: w = min(1, (ATR / level) / 0.025): the paper's 4x leverage cap on a position's slot, which cuts the risk of
  a position whose stop is under 0.25% of its price. Day's return = sum over the day's trades of w x (P&L in R) / 20,
  in units of 1% of equity. Days with no trade count as zero.
- Not modelled, stated: short locates and hard-to-borrow names, the short-sale uptick rule on stocks down 10%,
  trading halts (a halted position is carried at the prices that print), partial fills. All of these make the short
  side look better than it is; the long-only and short-only rows are there for that reason.

## Rows (all counted; ids OR0001 on in `runs/profit/registry.csv`)
On every choosing day, from 1-minute bars only:
1. Paper replica, bars, kind ordering: fills at the level; entry in the first minute bar from 09:35 whose high (low)
   reaches the level; the stop can be hit from the NEXT minute on.
2. Paper replica, bars, harsh ordering: as row 1, but the trade is stopped in its entry minute if that bar also
   reaches the stop.
On the stage-1 days (below), from trades and quotes:
3. Ticks, fills at the level (the paper's assumption with the true order of events).
4. Ticks, fills at the quote, L = 100 ms, commission $0.0035. THE LANE'S JUDGED ROW.
5. Row 4 with L = 1 s (pessimistic).
6. Row 4, long trades only.
7. Row 4, short trades only.
8. Row 4 with zero commission.
Printed beside them (description, not counted): trades a day, share triggered, share stopped, mean P&L in R a trade,
the mean slippage in R and in bp on entry and on stop (quote fill against level fill), the quoted spread at the
trigger, results by year, the compounded return of row 1 at the paper's sizing beside the paper's 41.6% a year,
the share of picks that are funds or missing from today's asset list, rows 1 and 2 on the stage-1 days alone.

## Two stages (written before the run)
The tick rows cost about five data requests a trade at 200 requests a minute, so they run in two stages.
- Stage 1: every third trading day of the choosing years (trading days numbered from 2016-01-04 = 0; days whose
  number is divisible by 3). Rows 3 to 8 are scored on those days.
- FUTILITY (the only stopping rule): if row 4's mean P&L in R a trade is zero or negative on the stage-1 days, the
  lane is CLOSED: the rule does not survive measured fills, and no other range length, stop size, top-N, filter or
  time window is then tried on these data. Stage 2 is not run.
- Otherwise stage 2 reads the other two thirds, and rows 3 to 8 are scored again on ALL choosing days as new counted
  rows. PASS LINE (for the all-days row 4): t >= 2 on daily returns, positive in 2016-18 alone and in 2019-21 alone,
  and row 5 (one second late) positive. A pass earns one thing: a request to the coordinator for the look at 2022 on,
  and after that a forward paper test in the Alpaca paper account against live quotes. It is not an edge until then.
- Statistics: daily returns (the day is the cluster), Sharpe x sqrt(years); Newey-West (5 lags) printed. Dollars: the
  row scaled so one day's standard deviation is $1,000, with the drawdown in the same dollars. The counted bar
  (t 4.14) is printed beside the judged row.

## Power, honestly (planning numbers; power = Phi(Sharpe x sqrt(years) - 2))
- Published Sharpe 2.81 before spread. At half (1.4): t 3.4 on 6.0 years, power 92%. At a quarter (0.7): t 1.7,
  power 39%. At an eighth (0.35): t 0.86, power 13%.
- Stage 1 alone is 2.0 years of days: at half the published size t 2.0 (power 50%), at a quarter 1.0 (16%). That is
  why stage 1 is only a futility screen and cannot pass anything.
- What decides it is arithmetic, not statistics: the paper's average trade is about 0.1 to 0.2 R before spread, R is
  a tenth of a day's range (often 5 to 30 cents), and each trade crosses the spread twice in the first minutes of
  the session in a news stock. If the measured slippage is above about 0.1 R a side the rule is gone. The prior from
  our own S1 (dead at twice its costs) and from the public re-test is that it fails; the lane is run because the
  data is free, the answer is measured rather than assumed, and the published size is the largest in the map.

## C1: what it costs to trade liquid names at the open and at the close (a measurement, no strategy row)
For the parked week-reversal lead (XS0001-03; it needs about 3 bp a side or less at the open, break-even 9.2 bp).
- Names: X1's BIG group, rebuilt on Alpaca's raw daily bars: median of close x volume over the 63 trading days ending
  d at least $50M (at least 42 bars). Window: 2019-01-01..2021-12-31 only (years the reversal lane has already read
  and this lane does not seal). Nothing dated 2014-18 or 2022 on is read for it.
- M1, every BIG name-day: the gap between the first-5-minute volume-weighted price (the 09:30 5-minute bar's `vw`)
  and the opening print (the daily bar's open), in bp of the open. Reported unsigned (mean, median, 90th centile)
  and SIGNED by the reversal rule's side: with X1's own builder (`xs_build.reversal`, BIG, with the hold rule,
  row XS0003), each name-day the rule buys counts +(vw - open)/open and each it sells counts -(vw - open)/open,
  weighted by the dollars traded. A positive mean is what the rule would lose a side by trading through the first
  five minutes instead of at the opening print. Also the share of name-days where Yahoo's open (what X1 used)
  differs from Alpaca's by more than 1 bp, and the same signed gap measured from Yahoo's open.
  The same at the close: the daily close against the `vw` of the 15:55 5-minute bar.
- M2, the quoted half-spread, (ask - bid) / 2 / mid in bp, at 09:31:00, 09:35:00 and 15:50:00, on a sample: every
  18th trading day of 2019-21 (numbered from 2019-01-02 = 0) and 100 BIG names a day drawn with numpy's default
  generator seeded 20261203. Mean, median and 90th centile by time and by ADV group ($50-100M, $100-250M, above).
- Reading it (written now): an auction order (market-on-open, market-on-close) pays no spread, so its cost is the
  commission plus whatever M1 signed shows; a marketable order after the open pays M2. The reversal lead is
  "tradable at 3 bp" only if the auction route's total (M1 signed + 0.5 bp commission and fees) is at or under 3 bp,
  OR M2 at 09:31 plus the signed drift to 09:31 is. This is description of a parked lead: it scores no row, uses no
  look, and reopens nothing by itself; the result goes to the coordinator.

## Addendum 1 (2026-12-03 22:40 UTC, before any return of the rule or any C1 gap was computed)
Two details of the data changed while it was being collected. No rule, row, window or pass line changes.
- Ticker list. A yearly-bar request turned out to page by the daily bars under it (about 40 rows a page), so listing
  every ticker over the whole range would have taken hours. The list is instead every one-to-four letter string (and
  the asset list's longer or dotted tickers) with a daily bar on one of 24 sample days, one a quarter, 2016-21: 14,128
  tickers with daily bars. Extra fault, stated: a ticker that lived for less than a quarter between two sample days is
  missing. Daily bars, opening bars, minute bars, trades and quotes are downloaded for 2016-21 only; nothing dated
  2022 on has been requested for any of these names except the handful of feed tests listed at the top.
- C1's signed gap. X1's builder does not hand out its trades, so the trades are rebuilt with the same book loop
  (`xs_build.run_book`'s weights: week reversal, BIG, with the hold rule, books re-formed every 5 days, drifted old
  weights against equal new weights), keeping for each name and day the signed dollars traded per dollar of book.
  The signed gap is the dollar-weighted mean over those trades, entries and exits together and separately.
  BIG for the unsigned gaps and for M2 is this lane's Alpaca rebuild (it includes funds); the signed gap uses X1's own
  names (Yahoo survivors, stocks only).

## Addendum 2 (2026-12-03 22:52 UTC, before any return of the rule was computed): two downloads made for other lanes
This thread holds the only Alpaca key, so two other lanes asked it to fetch data. Neither file is read by any code of
this lane, and only row counts are printed here.
- ETF flow lane: the best bid and offer 10 minutes before the close for its 223 ETFs on the 12 quarter-end days of
  2019-21 (its 2022 days were left out because this lane seals 2022 on).
- Kalshi forecast lane (by the coordinator's ruling for that lane): SPY and QQQ 1-minute bars, regular session,
  2021-07..2025-12, into `alpaca_sip/minute_spy_qqq/`. This IS intraday data dated inside this lane's sealed window
  for two tickers of its universe; it is the one exception to "not downloaded", it is written straight to that
  folder, and `sip_orb.py` cannot read it (its loaders stop at 2021-12-31).

## Addendum 3 (2026-12-03 23:14 UTC, before any tick row was scored): a third download for another lane
- Leveraged-ETF rebalancing lane (coordinator's instruction to that lane): for its 217 underlying stocks, 5-minute bars
  of the last hour (15:00-15:55) and daily bars, split-adjusted, over that lane's own ranges (2022-08 on), written
  straight to `letf_rebal/alpaca/`; and, if the queue allows, month-end quotes at 15:30 in 2024-25. Same exception as
  addendum 2: intraday data inside this lane's sealed window for names of its universe, never read by this lane's
  code (its loaders stop at 2021-12-31), only counts printed here.
