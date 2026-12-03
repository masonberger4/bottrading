# Strategy map: every family worth testing that we have NOT tested (2026-12-03)

Thread "Map every strategy type worth testing". Read and research only: no return of any rule below was computed,
nothing is counted (shared count stays 1,487, ledger N 1,422, confirmatory 4 of 5, looks 4 of 5).
Goal (Mase, 2026-12-03): strategies that make a profit after costs, any market, any style.

Not in this map because another thread owns it:
- Long free histories and factor portfolios (Ken French, FRED, long Yahoo series; value, momentum, quality, low
  volatility, industry momentum, calendar effects on long index series): thread "Find more strategies on long free
  histories".
- Everything built from options (selling or buying volatility, spreads, condors, calendars, options on futures,
  VIX products, dealer positioning): thread "Test options trading strategies".

## 1. What is already tested (so nothing below repeats it)
- ICT rules on ES / NQ / YM, 1,422 ledger rows, 0 pass; fidelity lane failed; simple ICT rules on index futures stopped.
- Index-futures time-of-day and level rules: opening range break, gap fade at 09:30, last-hour follow, overnight drift,
  low-close long, pre-FOMC drift, news-day rules, 15-minute arrays against random levels (also on foreign index CFDs).
- FX: Tokyo / ECB / London fix rules (negative after costs), intraday momentum, large-move rules, carry on six currency
  ETFs and dollar carry (closed).
- Profit lane: S1 intraday momentum outside the noise area (ES / NQ / YM), S2 trend on 24 ETFs, S3 volatility-managed
  SPY, S1 through limit orders (worse), S4 month-end Treasuries (the one lead), S7 trading ahead of rebalancers, S8 VIX
  futures basis, S9 turn of the month (all closed). Dropped for power in PREREG_P3: cross-asset value, option-expiration
  week, dividend-payment days, index short-term reversal, macro announcement days, low-volatility ETFs, bitcoin trend on
  the D88 window.

## 2. The one thing the record says about where to look
Every test so far is a time-series rule on one to 24 instruments. Power is t = net Sharpe x sqrt(years), and a rule on
three index futures or a handful of ETFs rarely has a true net Sharpe above 0.5, so on 7.3 choosing years it cannot
reach t 2 (the 50% line is 0.74). Our own replications came in at about half the published size (S1 0.5 to 0.8 against
1.33; S8 0.62 against about 1.6; S7 0.28 against 1.11; only S4 matched, 0.92 against 0.88).

So the untested families that can clear the power line are the ones with BREADTH (hundreds to thousands of separate
bets a year: single stocks, events, crypto cross-section, prediction-market contracts) and with years this project has
never read. None of them has spent a look or a sealed year. That is the common thread of the top of the ranking.

Two costs of going there: survivorship-free single-stock data is paid (section 5), and the edges that survive are
mostly in small, wide-spread names where costs decide everything. A small account is an advantage there (capacity is
what keeps funds out), not a handicap.

## 3. How to read the table
- Published size: what the paper reports. "(memory)" = recalled, not re-read today; a lane must read the paper first.
- Expected net: the size to plan on, about half the published figure after our costs, lower where later studies
  report decay.
- Power: chance of t >= 2 at the expected net size on all usable years, power = Phi(Sharpe x sqrt(years) - 2).
  If the lane seals the last third of the history, multiply t by 0.82 (about 12 to 15 points less power).
  Project rule: build at 50% or more for an exploratory lane, 80% for a confirmatory one.
- Small account: can it be traded with tens of thousands of dollars, and does being small help.
- Rank = power at the expected size, then chance of surviving real costs, then data cost, then whether it is
  unrelated to what we hold (S1 + S2 + S4).

## 4. The ranked map

### Tier 1: clear the 50% power line at a haircut size, never touched here, tradable small

| # | family | published size | expected net | usable data | power | cost sensitivity | small account |
|---|---|---|---|---|---|---|---|
| 1 | Earnings events in single stocks: drift after the announcement, premium into it | drift gone in large caps since 2006 (Martineau 2022) but t 2.18 on all stocks 2001-24, 1.43 without microcaps (Subrahmanyam 2025, secondary); value-weighted long-short 4.1% a year (Da, Wang, Zeng 2026); announcement premium 7 to 18% a year (Frazzini, Lamont 2007), 9.9% abnormal (Savor, Wilson 2016, secondary) | Sharpe 0.5 to 0.8 in small caps, long side | 16 years (2009-25), about 4,000+ events a year | 50% to 88% | high: the edge left is in small names with 20 to 100 bp spreads; hold days to weeks, so one round trip per event | good: small names are where it survives; long-only works |
| 2 | Stocks in play: 5-minute opening range breakout on the day's most unusually active stocks | Sharpe 2.81, alpha 36% a year, 2016-23, 7,000 stocks, after commissions only (Zarattini, Barbon, Aziz 2024); QuantConnect re-run 2.4; an independent re-test with spread and slippage added reports "failed" | Sharpe 0.35 to 1.4 (an eighth to a half) | 9 years of 1-minute bars (2016 on) | 17% / 54% / 99% at an eighth / a quarter / a half | extreme: about 20 round trips a day at the open, in news stocks; same authors as S1, which died at twice the costs | good on capacity (top 20 liquid movers), needs margin and a pattern-day-trader account ($25k) |
| 3 | Prediction markets (Kalshi): favorite-longshot bias, resting orders on the favorite side | 300,000+ contracts: buyers under 10 cents lose over 60%; high-priced contracts win more often than priced and make small positive returns; takers lose about 32%, makers about 10%, all contracts about -20% after fees; the bias is shrinking (Burgi, Deng, Whelan 2025-26) | 1 to 3% per contract on favorites as a maker, to be measured | 2021 on, tens of thousands of separate outcomes | t 3 to 9 on 10,000 separate outcomes at 1 to 3% (above 80%), t 1.3 to 4 on 2,000 | medium: fee about 0.07 x p x (1-p) for takers, less or none for makers; the average maker still loses, so the rule must be selective | very good: built for small money, depth is the limit; legal in the US (CFTC regulated); capital is tied up until settlement |
| 4 | Crypto: cross-sectional momentum and trend on liquid coins, plus a check that carry is still alive | trend Sharpe 1.51 against 0.84 for holding (Han, Kang, Ryu), concentrated in bull markets; carry (long spot, short perpetual) up to 40% a year, Sharpe 1.8 at retail costs (He, Manela et al.), but 4.06 from 2024 and NEGATIVE in 2025 (arXiv 2510.14435) | momentum 0.5 to 0.75; carry near zero now | 8 years (2017-08 on) for prices, 6 for funding; trades every day of the year | momentum 28% to 55%; carry 58% on the old size, but the question is whether it still exists | low to medium: 5 to 10 bp a side on majors; carry needs two legs and margin on the short | fair: US access to the short side is narrow (CME, Coinbase perpetual-style futures on BTC and ETH since 2025-07); exchange risk |
| 5 | Closed-end fund discounts: buy the funds whose discount is widest against its own history | 14.9 to 18.2% a year before costs, Sharpe 1.5 to 1.9 long-short, 1984-2011, 377 funds; long side alone about 0.8; half-life 8 months; turnover 3 to 6 times a year (Patro, Piccotti, Wu 2017, secondary) | 0.4 to 0.8, long cheap funds against an ETF of the same asset class | 18 years, about 400 funds, monthly | 38% to 92% | medium to high: 10 to 50 bp spreads, funds are hard to short | very good: too small for institutions; that is the edge |

Notes on Tier 1:
- 1 and 2 are the two with the largest upside. 1 is slow and long-only, so costs are payable; 2 is fast and its whole
  question is the cost, which only quotes (or a forward paper test against live quotes) can answer.
- 3 has the highest power per dollar of data (free, reachable today) and is unrelated to every market we hold. Its
  catch: the published average is a loss even for makers, so the claim to test is narrow (favorites only, resting
  orders, after fees), and the paper says the bias is fading.
- 4: the trend half is close to "bitcoin went up"; the honest version is market-neutral across 20 to 50 coins, which a
  US account can only partly trade. Carry is listed because one free afternoon settles whether it is dead.
- 5 depends on a free source of daily net asset values; not yet confirmed (section 5).

### Tier 2: under 50% alone, or blocked on data; worth it once single-stock data exists, or as part of a basket

| # | family | published size | expected net | usable data | power | cost sensitivity | small account |
|---|---|---|---|---|---|---|---|
| 6 | Insider buying (SEC Form 4): opportunistic and cluster buys | 82 bp a month value-weighted abnormal return, 1986-2007 (Cohen, Malloy, Pomorski 2012); no post-publication figure found today | 0.45 | 18 years | 46% | low: monthly holds, long-only | good (small caps) |
| 7 | Short-term reversal in single stocks (weekly, within industry; overnight against intraday) | 30 to 50 bp a week after costs in the largest stocks, 1990-2009 (de Groot, Huij, Zhou 2012); reported much weaker since about 2010 outside crises (memory) | 0.5 at best | 15 years | 47% | extreme: 100%+ turnover a week | fine on capacity; it is the professionals' home ground |
| 8 | Commodity futures cross-section: carry, basis-momentum, momentum, curve momentum | carry 0.60, momentum 0.72, basis-momentum 0.9 (1959-2014, Boons, Prado 2019), curve momentum 1.28; trend in commodities weak after 2009 | 0.3 to 0.45 | 15 years (2010 on), 20+ markets, two contracts each | 20% to 40% | low (weekly, liquid) | poor: few micro contracts (crude, gas, gold, silver, copper); a 20-market book needs about $250k to size |
| 9 | Same-calendar-month seasonality in stocks | 13% a year long-short, 1963-2011 (Keloharju, Linnainmaa, Nyberg; Heston, Sadka 2008) | 0.4 | 20 years | 42% | high: the whole book turns each month | fair |
| 10 | Machine learning as a combiner on a cross-section (stocks or coins) | long-short Sharpe above 1 before costs (Gu, Kelly, Xiu 2020, memory); most of it is in microcaps and falls away with value weights and reasonable costs (Avramov, Cheng, Metzker 2023) | not a family: a method | needs 7 or 9 first | n/a | high turnover | fair |
| 11 | Free alternative data: FINRA daily short-sale volume, short interest, filings text ("Lazy Prices"), futures positioning (COT) | scattered, mostly pre-2015 samples (memory) | 0.3 | 14 years | 19% each | varies; several need shorting | fair |
| 12 | Closing-auction imbalance reversal (slow liquidity provision) | price pressure at the close reverts overnight (Bogousslavsky, Muravyev 2023, memory) | unknown | needs the paid imbalance feed | unknown | high (spread both ways) | fair |

Notes on Tier 2:
- 6, 7, 9 and 10 all run on the same purchase as family 1 (daily single-stock prices with delisted names). Once that
  data is in, they are cheap to add and can be judged as ONE basket, which is how the power line is cleared: three
  unrelated sleeves at 0.4 each make about 0.7 together.
- 10 on our own index-futures bars is NOT recommended: 1,487 hand-built tests found nothing there, and a model search
  on the same three markets and years only raises the multiple-testing bar.
- 8 is the best futures family left, but it is an account-size problem before it is a statistics problem.

### Tier 3: low power, decayed in the literature, or not tradable small (listed so they are not re-proposed)

| # | family | why it ranks low |
|---|---|---|
| 13 | Merger arbitrage | spread fell by more than 400 bp since 2002 and kept falling (Jetley, Ji 2010 and follow-up); about bills plus 2 to 3% with deal-break tails; no free deal database; power about 33%. Side note, not a strategy: odd-lot tender offers (99 shares accepted in full) pay a few hundred dollars a deal, a handful of deals a year; cannot be backtested, can simply be done. |
| 14 | Pairs trading, PCA stat-arb | top-20 pairs fell from 0.86% a month (1962-88) to 0.37% (1989-2002) and lower since; not profitable after costs (Do, Faff 2010, 2012); power about 13% |
| 15 | IPO lock-up expiry, spin-offs, buyback announcements | lock-up drop about 1 to 2% but borrow fees above 15% a year on the affected names; the rest are hand-built samples with old evidence |
| 16 | Rates leftovers: Treasury auction cycle, even-week FOMC cycle, curve carry | auction pattern held 1992-2010 and reversed after (Somogyi, Wallen, Xu 2025; NY Fed SR 1188); the others about 0.3, power about 26% |
| 17 | FX leftovers: cross-sectional momentum and value | weak in the majors since 2008 (memory); lane already closed; power about 19% |
| 18 | Index inclusion and reconstitution | S&P 500 addition effect 7.6% in the 1990s, 0.8% in the last decade, not different from zero (Greenwood, Sammon 2025) |
| 19 | Shorting leveraged and inverse ETF pairs | borrow cost and crash tails; overlaps the options thread's volatility work |
| 20 | True market making, latency or cross-exchange arbitrage | needs speed and rebates we do not have; our own limit-order test for S1 lost to market orders (t -7.9) |

## 5. Data: what is free, what is paid, what answered from the cloud today

Checked from the cloud container on 2026-12-03 (a generic client, no account):

| source | answers? | use |
|---|---|---|
| Nasdaq earnings calendar (api.nasdaq.com/api/calendar/earnings?date=) | YES, rows for 2009-02-03, 2013-02-05, 2020-02-03 with eps, forecast, surprise %, number of estimates, time of day | family 1: free earnings dates and surprises back to at least 2009 |
| Kalshi public API (api.elections.kalshi.com/trade-api/v2) | YES | family 3 |
| Polymarket order-book API | YES | family 3 (second venue; not open to US traders in the same way) |
| Binance public data files (data.binance.vision): spot and futures candles, funding rates | YES (the live futures API is refused, 451; the files are enough) | family 4 |
| Coinbase, Kraken, Deribit public history | YES | family 4 |
| FINRA daily short-sale volume files | YES | family 11 |
| CFTC positioning history | YES | families 8, 11 |
| Ken French library | YES | the long-histories thread |
| SEC EDGAR | NO (403: it wants a declared contact in the request; needs Mase's OK to send one, or the laptop) | families 6, 11, 13 |
| Alpaca market data | needs a free account key (401 without) | family 2 |
| CEFConnect / Yahoo fund net asset values | not confirmed (page answers, the history call did not parse; Yahoo rate-limited) | family 5: first step is to confirm a source |
| Stooq, OpenInsider | NO | |

Paid, with today's quoted prices (each to be confirmed at checkout; purchases need Mase's OK):

| data | what it unlocks | price |
|---|---|---|
| Daily US stock prices with delisted names | families 1, 6, 7, 9, 10 | Norgate Platinum $346.50 for 6 months or $630 a year (vendor page; Windows app, so the laptop; history to 1990; access ends when the subscription lapses). Sharadar full-history bundle $69 a month or $499 a year (vendor site; check that it includes daily prices). MarketParquet $79 once (vendor's own claim of 23,000 tickers with delisted from 2000; no independent review found). |
| 1-minute US stock bars, 2016 on | family 2 | Alpaca free plan (history since 2016, 15 minutes delayed; third-party sources, confirm on signup). Massive (Polygon) Starter $29 a month for about 5 years, Developer $79 for about 10. |
| Commodity futures, daily, two nearest contracts | family 8 | Databento daily bars for CME / NYMEX / COMEX / CBOT: usage priced, the quote call is free; credit left about $0.89. ICE softs are a separate licence. |
| Closing-auction imbalance | family 12 | paid exchange feeds; not priced |

Without the paid prices, family 1 can still be SCREENED on Yahoo closes (living tickers only). That screen is biased
(names that died are missing) and must be labelled exploratory; it cannot be a judged row.

## 6. Recommended next 3 lanes (the coordinator decides)

1. **Earnings events in single stocks** (family 1; then 6 and 9 on the same data as one basket).
   Start today, free: pull the Nasdaq earnings calendar 2009-25, write the rule down first (buy the top fifth by
   announcement-day surprise among stocks above a price and volume floor, hold a fixed number of days; and the
   pre-announcement version), fix a sealed last third (for example 2020 on) before any return is read.
   Ask for Mase: survivorship-free daily prices, cheapest credible option $69 for one month of Sharadar (confirm it
   carries prices) against $346.50 for six months of Norgate. Power 50% to 88% on 16 years.

2. **Stocks in play, opening range breakout** (family 2).
   The largest published size in this map, and the only intraday one. It needs one thing from Mase first: a free Alpaca
   data key (or $29 for a month of Massive). Plan: replicate the paper's rule exactly on 2016-21, with the spread taken
   from quotes rather than assumed, seal 2022 on; then forward paper-trade in an Alpaca paper account against live
   quotes, which is the only real test of its cost. Expect a clean answer either way: 54% power even at a quarter of
   the published size. Until the key arrives, run family 4 (crypto) in this slot: free, reachable today, and one
   afternoon settles whether carry is dead.

3. **Prediction-market favorites as a maker** (family 3, Kalshi).
   Start today, free. Pull every settled Kalshi market, write the rule first (rest a bid on contracts above a price
   threshold, hold to settlement, after fees), cluster by event and by day, seal 2026. Highest power in the map and
   unrelated to stocks, bonds and futures. Open questions the lane must answer before any claim: how much size the
   order book takes, and whether the bias has already faded in 2025-26.

Next in line if a fourth and fifth lane are wanted: crypto cross-sectional momentum (family 4, free) and closed-end
fund discounts (family 5, once a net-asset-value source is confirmed).

Rules every new lane should carry over unchanged: rule and pass line written and pushed before any return is read; a
power line first; costs from quoted spreads where they exist; day- or event-clustered statistics; its own sealed
years fixed up front (these markets have no spent years); every scored row counted on the shared count.

## 7. Sources read today
- Zarattini, Barbon, Aziz, "A Profitable Day Trading Strategy for the U.S. Equity Market" (SSRN 4729284; Swiss Finance
  Institute 24-98); QuantConnect research 18444; github.com/OMV0601/ORB.
- Martineau, "Rest in Peace Post-Earnings Announcement Drift" (Critical Finance Review 2022); UCLA Anderson Review brief
  on Subrahmanyam 2025; Da, Wang, Zeng working paper (2026).
- Frazzini, Lamont, "The Earnings Announcement Premium and Trading Volume" (NBER 13090); Savor, Wilson (2016) via
  Alpha Architect; Barber, De George, Lehavy, Trueman (2013).
- Burgi, Deng, Whelan, "Makers and Takers: The Economics of the Kalshi Prediction Market" (UCD WP 2025/19; CEPR DP
  20631; GWU 2026-001); VoxEU column.
- Schmeling, Schrimpf, Todorov, "Crypto carry" (BIS WP 1087); arXiv 2510.14435; He, Manela et al. (arXiv 2212.06888);
  Han, Kang, Ryu on crypto momentum; Coinbase help pages on US perpetual-style futures.
- Patro, Piccotti, Wu, "Exploiting Closed-End Fund Discounts" (J. Financial Research 2017) via CXO Advisory.
- Cohen, Malloy, Pomorski, "Decoding Inside Information" (J. Finance 2012).
- de Groot, Huij, Zhou (J. Banking and Finance 2012); Do, Faff (FAJ 2010); Greenwood, Sammon, "The Disappearing Index
  Effect" (J. Finance 2025); Jetley, Ji (FAJ 2010).
- Boons, Prado, "Basis-Momentum" (J. Finance 2019); Keloharju, Linnainmaa, Nyberg (NBER 20815); Heston, Sadka (2008).
- Avramov, Cheng, Metzker (Management Science 2023); Somogyi, Wallen, Xu (2025); NY Fed Staff Report 1188.
- Prices: norgatedata.com package page; sharadar.com; marketparquet.com; third-party tables for Alpaca and Massive.

Limits of this map: most sizes come from abstracts and secondary summaries read today, a few from memory (marked);
no paper was read in full, so each lane reads its own paper before writing a rule. The power figures are planning
numbers at a haircut size, not forecasts. Vendor prices and plan contents were not confirmed at a checkout page.
