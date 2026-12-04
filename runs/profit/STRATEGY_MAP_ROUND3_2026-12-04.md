# Strategy map, round 3: new families that can beat Schwab small-account costs (2026-12-04)

Thread "Find new strategy ideas, round 3". The ranking below is research only: no return of any rule was computed for
it and nothing is scored or counted. Rounds 1 and 2 are strategy_map_2026-12-03.md and
strategy_map_round2_2026-12-03.md; nothing here repeats them. The first family was then tested in this thread
(PREREG_DV1.md): NOT CONFIRMED and not replicated, see NOTE.md section DV1.

## 1. What the record says now

Closed since round 2: ETF flow reversal, leveraged-fund rebalancing in single stocks, Kalshi favorites as a resting
buyer, the tax-loss rebound in muni closed-end funds (not confirmed), forum rules except one TQQQ book. Live: Kalshi
weather priced by a forecast model (taker, capacity-limited), bond fund trend at net asset value, month-end
Treasuries, the stocks-in-play opening breakout (running).

Three lessons decide this ranking:

- The edges that lived are where the cost is zero or tiny against the edge: funds bought at net asset value, a
  cents-wide edge on a contract that pays 0 or 100, a 3-day hold in the most liquid bond ETF. Everything that needed
  the spread in small names died.
- A small account at Schwab pays nothing to trade a stock at the closing auction (a market-on-close order: no
  commission, no spread, no visible impact at a few thousand dollars). So any rule that buys at one close and sells
  at another close in liquid names has a cost near zero. No earlier lane used this; they charged 20 to 100 bp spreads
  in small names. It makes close-to-close EVENT rules with hundreds of events a year the best untested ground.
- Published sizes halve on our data, and published edges fade after publication. So the plan sizes below are half
  the paper or less, and a family ranks higher when its flow is mechanical (someone must trade on that day) and has
  grown since the paper.

Costs used (Schwab, small account): stocks and ETFs no commission, spread only (none at the closing auction; 2 to
3 bp a side is charged anyway as an allowance); futures $2.25 a side on micros and E-minis plus exchange fees and
spread; margin loan 11.825% a year under $25,000 (base 10.00% plus 1.825%, Schwab's page, changed 2025-12-12); fund
sales inside 90 days $49.95; Kalshi taker fee 0.07 x p x (1 - p), at most 1.75 cents.

Power is Phi(Sharpe x sqrt(years) - 2) as in rounds 1 and 2; an exploratory lane needs 50%.

## 2. The ranked list

### Tier 1: build now

| # | family | evidence and decay | expected net, small account | data | power |
|---|---|---|---|---|---|
| 1 | Dividend calendar price pressure in single stocks: buy at the close before the dividend PAY date and sell at the close of the pay date (reinvested dividends are bought that day); also the run-up into the ex-date and the ex-day itself | Pay date: +31 bp abnormal on the day for stocks with reinvestment plans, +58 bp for high-yield ones, 1996-2009, positive in 50 of 56 quarters, fully reversed in the next days, "stronger rather than weaker over time", NOT limited to small stocks, 7 to 30 bp a day left after the closing spread (Berkman, Koch, JFQA 2017; read today in the 2013 draft). Mechanism has grown: every retail broker now reinvests dividends automatically. Dividend month: +37 to 53 bp a month in predicted dividend months, 1927-2009 (Hartzmark, Solomon 2013, secondary); a German replication finds +1.79% over the 45 days before the ex-date, also after 2013. Ex-day: the price falls by less than the dividend (institutional data 1999-2008). No US test after 2009 was found: that is the lane's job, and 2016-21 is entirely after the samples and the publications. | Plan on 8 to 15 bp a trade before costs (a quarter to a half of the paper) against 4 to 6 bp a round trip allowed. One-day holds, 10 to 60 names a day, long only, no margin, no shorting. Judged against the same day's dividend payers that are not in the window, so it is not "dividend stocks went up". Fits the Roth: the dividend and every short-term gain are untaxed there. In a cash account the money from a sale settles the next day, so the book runs in two halves on alternating days. | Free and in hand: Alpaca daily bars 2016-21 with dead names (390 MB, already on the shared folder); Nasdaq dividend calendar (answered today: ex-date, pay date, record date, announcement date, amount). | About 12,000 dividends a year. At 4 bp net a trade on a 40-name day: Sharpe about 1.5, t 3.7 on six years, above 90%. At 1 bp net: about 30%. The risk is not power, it is that the effect is gone or lives only in names too thin to trade. |
| 2 | Kalshi contracts that settle on a public running tally: TSA passengers this week, AAA gas price (weekly and monthly), daily Spotify and app-store ranks, weekly Netflix and Billboard ranks, 30-year mortgage rate | No study found. Same shape as the weather lead: the outcome is mostly known from public daily numbers before the market closes, and takers on Kalshi lose about 32% (Burgi, Deng, Whelan). Counted today from the market list in hand (2021-07 to 2025-12, counts and volume only, no price or result): TSA weekly 232 events, gas weekly 173 plus 14 monthly, mortgage 131, Spotify daily 399 (+ 780 in sister series), app rank 509, Netflix 102, Billboard 186. | Cents per contract when it exists, against a fee of at most 1.75 cents. Capacity is the limit and it is small: TSA traded about 64,000 contracts a week in 2025 (about $30k), gas monthly about 2.8M contracts a month, Spotify about 55,000 a day. Realistic: a few thousand dollars a year per series, like weather. | Free. Settlement numbers: TSA publishes every day's count (exact source); AAA history must be confirmed (EIA weekly is close, not exact); Spotify daily charts need a source check. The trade tape for these series must be downloaded again (the shared tape was trimmed to the weather and index prefixes); about 1 GB is not needed, only these series. Kalshi 2026 stays sealed. | About 500 weekly events plus 1,500 daily ones. At 3 cents net on a 50-cent contract with one independent bet per event: t about 2.7 on 500 events, about 75%. At 1 cent: under 30%. |

Notes on Tier 1:
- 1 is first because its data is in hand, its cost is the lowest of any stock rule we have written, and the paper's
  sample ends before our data starts, so the choosing window is already an out-of-sample test.
- 2 is the natural second lane for whoever runs the Kalshi model code: it reuses the scorer and the fee logic.
  TSA first (the exact settlement source is free), then gas.

### Tier 2: under 50% alone, forward-only, or blocked on one thing

| # | family | why it is here | what it needs |
|---|---|---|---|
| 3 | Trend at net asset value on stale-priced funds OUTSIDE the bond fund lane's 97 funds: preferred, convertible, structured credit, catastrophe bond, micro-cap and frontier funds | Same mechanism as the second lead and the only cost-free instrument; a fresh fund set has its own unspent years. But it is mostly the same credit bet, so it widens the lead rather than adding a new one. Plan Sharpe 0.5, 20 years: about 60%, minus what the bond fund book already earns. | Yahoo NAVs (free). Schwab's 90-day rule applies. |
| 4 | Kalshi economic releases against free nowcasts: CPI (Cleveland Fed nowcast), jobs, unemployment, GDP (Atlanta Fed), Fed decision (fed funds futures) | The largest non-sport volume on Kalshi (Fed meeting 305M contracts in 2025, gas and CPI 20M to 40M), so capacity is real. But about 13 events a year per series, roughly 150 release days in 2021-25, and professional firms quote them. Power under 30%. | Free. The Kalshi tape for these series again. |
| 5 | Stocks deleted from big rule-based ETFs and indexes: buy the deletions at the rebalance close | Deletions beat additions over the next year (Research Affiliates 2023, memory; not re-read today), and the S&P 500 inclusion pop is gone (Greenwood, Sammon). Mechanical flow at one close, traded at that close for free. A handful of clustered dates a year: under 30%. | iShares dated holdings files (free; the ETF flow lane has the downloader). |
| 6 | Sports contracts on Kalshi and Polymarket US as a resting-order quoter against a live sportsbook line | The only place with real capacity: 19.5 BILLION contracts in 2025, 89% of all Kalshi volume, 6,550 games. As a taker it is a standard sportsbook (fee 3.5% of the stake at 50 cents) against prices as sharp as the books', and calibration studies find sports well priced. Only a maker has a chance, and our maker test on Kalshi lost when filled on a trade-through. Forward paper test only. | A live odds feed (paid, about $30 a month and up; needs Mase) and a quoting bot. Polymarket US is open to US residents since 2026-05 (makers pay nothing; takers about 1.74 cents at 50 cents): a second venue for any Kalshi lead. |
| 7 | Year-end rebound in ALL closed-end fund losers (and small-cap losers) as one basket | Left open by the tax-loss lane: taxable and stock closed-end funds showed the rebound against NAV (t 2.6 after costs, not a judged row). One event a year. | A coordinator ruling on that lane's sealed Januaries; the December 2026 basket can be logged forward for free. |

### Not new edges: cost fixes to what we already hold (likely worth more than any Tier 2 lane)

| fix | what changes | size |
|---|---|---|
| A. Run intraday momentum (S1) in SPY, QQQ and DIA instead of futures | The audit found S1 loses on micro futures (-1.68) because $2.25 a side is charged on a tenth of the size, and one E-mini needs $212k to $452k. The ETFs cost no commission and about 0.1 to 0.3 bp a side in spread, less than the E-mini all in. The $25,000 day-trading minimum was abolished: the SEC approved FINRA's change on 2026-04-15, effective 2026-06-04, and Schwab stopped counting day trades on 2026-06-08. The paper itself (Zarattini, Aziz, Barbon) is on SPY. | DONE the same day by the audit thread (PR #428, AUDIT.md part 6): the ETF form gives back the registered figure, Sharpe 0.64 to 0.67 over 12 years, for ANY account size (0.17 at twice the cost); the pair with S2 unlevered is 1.13 (t 2.9) on the choosing years and 0.70 (t 1.6) on 2014-18. |
| B. Never borrow from Schwab for the trend book (S2) | Schwab's margin loan costs 11.825%; an index or Treasury future carries the same exposure at about the bill rate. | About 6 to 7% a year on every borrowed dollar. Use futures for the levered part where one contract fits, otherwise run S2 without borrowing. |
| C. Park idle cash in a money fund or bills | The bond fund rule, month-end Treasuries and Kalshi all sit in cash most days. A sweep account pays almost nothing; a money fund or Treasury bills pay the bill rate, and bill interest is free of state tax. | The bill rate on the idle balance, certain. |
| D. Put each rule in the right account | Roth at Vanguard (stocks, ETFs and funds only; no margin, shorting, futures or leveraged funds): month-end Treasuries, the dividend rule if it passes, the Vanguard bond fund book. All their gains are short-term, taxed as ordinary income in a taxable account and not at all in the Roth. Taxable at Schwab: futures (60% of gains taxed as long-term whatever the hold), muni bond funds (income free of federal tax), Kalshi (ordinary income, treatment not settled). General rules, not tax advice. | A short-term rule keeps about a quarter to a third more of its gain in the Roth. |

On Mase's point that a 4% bond fund return loses to a 5.4% 30-year Treasury: the bond fund rule's 3 to 5% is OVER
bills (it earns the bill rate when out), so its total is close to bills plus 3 to 5% with small drawdowns; the
30-year bond pays 5.4% only if held 30 years and can lose 15 to 20% in a year. They are not the same risk. But the
remark sets the bar: a lane has to beat what bills and bonds pay for free.

### Tier 3: looked at today, not worth a lane (listed so they are not re-proposed)

| # | family | why |
|---|---|---|
| 8 | Kalshi sports as a taker, with or without a sportsbook line | The fee near 50 cents is 3.5% of the stake; known sports biases are 1 to 2%. |
| 9 | Fed-decision contracts against fed funds futures | Nine meetings a year; firms with both accounts keep them in line. |
| 10 | Kalshi bracket sums and cross-strike arbitrage | A speed game; our tape has trades, not the order book. |
| 11 | 15-minute and hourly coin contracts by momentum | Bots price them off the exchanges in milliseconds; the index and coin range lane already covers the model form. |
| 12 | Copying Congress members' trades | No alpha after the 2012 disclosure law in the studies recalled (memory); the ETF built on it is a technology tilt. |
| 13 | Analyst upgrades and downgrades, next-day drift | The move is in the opening gap; drift after it was about zero by 2003-10 (memory). |
| 14 | Fading retail attention (most-bought lists, forum mentions) | Needs shorting hard-to-borrow names; the one free history ends in 2020. |
| 15 | Front-running commodity index and fund rolls | Sharpe 4 before 2010 (Mou), arbitraged since; two legs at $2.25 a side. |
| 16 | Dividend capture in closed-end and option-income funds | The funds trade at 10 to 30 bp a side, or at net asset value with no drop to capture. |
| 17 | Natural gas futures on weather forecast changes | Priced within seconds of each model run. |

Can be done, cannot be backtested (not researched today; each is real money but not a strategy): broker transfer
bonuses (1 to 3% of assets moved, when offered), reverse splits that round a fractional share up to a whole one
(a few dollars an event, fewer since 2024), and the odd-lot tenders and thrift conversions from rounds 1 and 2.

## 3. Recommended next 3 lanes (the coordinator decides)

1. **Dividend calendar price pressure (family 1).** TESTED in this thread and closed: the pay-date effect is gone in
   2016-21 (-2.7 bp a basket day before costs, Newey-West t -3.26 after costs; PREREG_DV1.md, NOTE.md).
2. **Cost fix A: S1 in the ETFs.** Done on 2026-12-04 by the audit thread (PR #428): the pair is back at its
   registered size for a small account. What is left is the coordinator's ruling on which cost row the last look uses.
3. **Kalshi running-tally contracts (family 2).** TSA first. Best in the Kalshi model thread once its weather and
   index rows are in, since it reuses that scorer; it needs only the tape of these series.

Carry over unchanged: rule and pass line pushed before any return is read; power line first; costs at Schwab terms;
day- or event-clustered statistics; each lane's own sealed years; a dry run on scrambled data before the one real
run; git add -f under runs/.

## 4. Sources read today

- Berkman, Koch, "DRIPs and the Dividend Pay Date Effect" (2013 draft, EFMA; published JFQA 52(4), 2017): read in
  the draft, pages 1 to 12.
- Hartzmark, Solomon, "The Dividend Month Premium" (JFE 2013) via a secondary summary; the German replication
  (Journal of Asset Management 2021, abstract); Henry, Koski, "Ex-Dividend Profitability and Institutional Trading
  Skill" (abstract); Hartzmark, Solomon, "Predictable Price Pressure" (NBER 30688, abstract).
- Schwab margin rates page (base rate 10.00%, last changed 2025-12-12; under $25,000 base + 1.825%). Schwab notices
  "SEC Approves Scrapping $25,000 Day Trader Minimum" and "Schwab changes rules around day trading"; FINRA
  Regulatory Notice 26-10 (effective 2026-06-04).
- Polymarket US reviews (waitlist dropped 2026-05; taker fee about 1.74 cents at 50 cents; makers free).
- Burgi, Deng, Whelan (GWU 2026-001); Kagan, Baiocchi calibration paper on about 2.2M Kalshi markets (2026-08,
  abstract); Moshrefi (arXiv 2607.14430, abstract).
- Our own Kalshi market list (598,349 markets, 2021-07 to 2025-12): events and contracts per series, no price or
  result read.
- Checked from the cloud today: Nasdaq dividend calendar YES (2017 rows with all four dates; 2010 empty).

Limits: sizes are from one draft read in part and from abstracts and summaries; items marked (memory) were not
re-read; family 2 has no independent evidence; the cost-fix sizes are arithmetic on the audit's figures, not a run.
