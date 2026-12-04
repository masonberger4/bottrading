# Profit lane, Kalshi favorites, pre-registration K1 (written 2026-12-03, before any outcome was read)

Thread "Test Kalshi favorites strategy" (lane C of `runs/profit/STRATEGY_MAP_2026-12-03.md`, family 3).
Brief: favorite-longshot bias on Kalshi, trading as a maker (resting orders on the favorite side, held to settlement).
No account, no orders: public data only. Registry ids for this lane: prefix KF.

When this file was committed, what had been read from Kalshi's data: the API's record layouts, trade counts per day,
the series list (category and fee type), and a count of markets per day. One combo market's record was printed while
probing the API (its result was visible; combos are excluded). No win rate, return, mean, sign or t of any row
below had been computed. The tape was still downloading.

## 1. Sources (read today)
- Burgi, Deng, Whelan, "Makers and Takers: The Economics of the Kalshi Prediction Market" (MPRA 126350, Sept 2025;
  read in full). Kalshi 2021 to April 2025, 46,282 markets open at least 24 hours with $1,000+ of volume, prices
  sampled at the last trade of each of the last 11 days. Pre-fee profit in cents = -1.74 + 0.034 x price, so about
  +1.3c at 90c and -1.6c at 5c. Makers who buy at 50c and over: +2.6% before fees, +1.9% after a taker-sized fee.
  The slope is smaller in 2025 (0.021, one star) than in 2024 (0.048). Positive maker returns on high prices are
  "generally not" significant day by day. On the closing day makers lose on cheap contracts like takers do.
- Bartlett, O'Hara, "Adverse Selection in Prediction Markets: Evidence from Kalshi" (NBER conference paper, July
  2026; introduction, data and maker-profit sections read). 41.6 million trades, 478,167 non-combo markets. Makers
  hold to settlement and earn 0.82c a contract on broad markets (indices, crypto, macro) and 1.91c on single-name
  markets, BEFORE fees, in a one to three cent band through early 2026. The profit comes from takers who over-buy
  YES in markets that settle NO ("optimism tax", Becker 2025), not only from the two ends of the price range.
  Calibration gap by category: broad +0.2 points, sports +1.3, weather +1.0, politics +1.1, single-name +4.5.
  Maker fees exist on some series since April 2025 (0.02c to 0.44c a contract).
- Fees (Kalshi help centre, fee-schedule summaries, and the API's own `fee_type` per series): taker
  0.07 x p x (1-p) a contract; maker 0 on most series, 0.0175 x p x (1-p) on series typed
  `quadratic_with_maker_fees` (159 of 17,401 series today, mostly sports and the big macro releases), times the
  series multiplier, rounded up to a cent per fill.

What this means for the test: the published edge is about 1 to 2 cents a contract BEFORE fees for the average maker
fill. A resting order that is only filled when the price trades through it gives up about one tick of that. So the
whole question is the fill model, and the test below is built around it.

## 2. Periods (fixed here; sent to the coordinator)
- CHOOSING: positions ENTERED from Kalshi's first trade (2021-07) to 2025-12-31 UTC. Two halves, each must be
  positive alone for a lead: A = to 2025-04-30 (inside the Burgi-Deng-Whelan sample), B = 2025-05-01..2025-12-31
  (after it; includes the start of the sports boom and of maker fees).
- SEALED: everything from 2026-01-01 on. No trade dated 2026 is downloaded and no market result dated 2026 is read
  until the coordinator approves a look. A position entered in 2025 whose market closes in 2026 is valued at the
  market's last traded price on or before 2025-12-31 (from the tape), never at its result. That uses nothing sealed
  and does not select markets by how they ended.
- These markets have no years spent anywhere else in the project.

## 3. Data
- Every public trade to 2025-12-31 from `GET /historical/trades` (ticker, time, YES price, contracts, which side the
  taker bought, block flag). Market records (`GET /historical/markets`, by ticker) for every ticker on the tape:
  result, settlement value, open and close times, event. Series list for category and fee type.
- Excluded: combo markets (tickers starting KXMVE; other markets' legs bundled), block trades (negotiated off the
  book), markets that are not binary. Voided markets and markets settled at a value between 0 and 1 pay that value.
- No volume floor: a market is in if a qualifying trade exists. (The papers keep markets with $1,000+ of final
  volume, which is known only afterwards.)

## 4. The strategy
In every market, the first time a taker buys the cheap side from a resting order whose own price is in the band, we
are assumed to have had a bid resting at that price on the favorite side (the tape shows that was the best bid
then). One order per market, never moved, never cancelled, held to settlement. Band of the lead: favorite price
0.80 to 0.97 inclusive (the price our side pays). "Maker's price" of a trade = 1 - YES price if the taker bought
YES, else the YES price. Every position risks the same dollars (cost = contracts x price).

Net return of a position per dollar risked: r = (payoff - price - maker fee) / price.
Maker fee per contract: 0.0175 x p x (1-p) x multiplier if the market's series is typed with maker fees (today's
type, applied to every trade from 2025-04-01; the API's fee-change history, which starts 2025-10, overrides it where
it shows a later start), else 0. Printed beside each lead row: the same with the maker fee charged on every series
(worst case). Cent rounding of fees on a $1,000 order is under 0.02% and is ignored. Interest that Kalshi pays on
cash and positions is ignored (it would add to the return).

### Fill models (the same order, four ways of deciding whether it was filled)
- X, traded through (THE LEAD, back of the queue, the hard case): the order is filled only if, AFTER that first
  trade, the tape shows any trade in that market at a price for our side strictly below our price. Under price-time
  priority that fills our order whatever its place in the queue. Every such fill is followed by the market moving
  against us by at least a tick: this is the most adverse selection a resting order can meet.
- T, touch (front of the queue, the easy case): the order is filled by that first trade.
- V, queue of ten: filled once the contracts later traded at our price or through it reach ten times our own
  order (10 x $1,000 / price), or it is traded through.
- T1, touch one cent worse: T, paying one cent more (stepping in front of the queue by a tick), where price + 0.01
  is at most 0.99.
The truth for a small account lies between X and T. X is the lead because it is the only one the tape guarantees.

## 5. Statistics
- Unit: one position per market. Lead statistic: the mean of r over positions (equal weight), standard error
  clustered by the market's CLOSE DAY (positions that resolve the same day share their news), t = mean / se.
  Printed beside it: the t clustered by event, win rate against average price paid, cents per contract.
- Dollars: each ENTRY day risks $1,000, split equally over that day's new positions; profit is booked on the close
  day (or 2025-12-31 for positions still open). From that daily series: dollars a year, total, worst drawdown,
  yearly Sharpe (365 days), t. Capital: average and peak dollars tied up, average days held, dollars a year per
  dollar of average capital.
- Capacity (description): contracts traded at our price or through it after entry, the share of positions where
  that covers a $1,000 order and a $100 order, positions per day.
- The loop's counted bar (t 4.14 at ledger N 1,422) is printed beside the lead row.

## 6. Rows (all counted; ids KF0001 onward, in this order)
Lead band 0.80-0.97, choosing period, all categories:
1. X (THE LEAD ROW). 2. T. 3. V. 4. T1.
5. X, our side is NO. 6. X, our side is YES. 7. T, NO. 8. T, YES.  (the optimism-tax split)
By band, X then T: 9-10. 0.50-0.799; 11-12. 0.80-0.899; 13-14. 0.90-0.97; 15-16. above 0.97.
17. The tape itself: all maker fills in 0.80-0.97 (not just the first), contract-weighted inside each market, one
    unit per market. This is what makers as a whole earned and is the replication of the two papers.
By category in the lead band, X then T (18-33): Sports; Crypto; Financials and Commodities; Economics; Climate and
Weather; Politics and Elections; Entertainment, Mentions, Social and Culture; everything else.
Printed beside the rows as description, not as rows: by year, half A against half B, markets open under 24 hours
against longer (open time to the scheduled close), time from entry to close, series with maker fees against
without.

## 7. The rule for a verdict (written before the run)
- LEAD: row 1 (X) has t >= 2 by close day, is positive in half A and in half B, and stays positive with the maker
  fee charged everywhere. A lead earns a message to the coordinator, who decides on a 2026 look. The rule carried
  into a look is row 1 as written. A category may be carried instead only if its own X row has t >= 3 (eight
  categories were looked at) and is positive in both halves; the coordinator rules.
- QUEUE-DEPENDENT: row 1 fails but row 2 (T) has t >= 2, positive in both halves and after the fee everywhere. Then
  the edge exists for whoever is at the front of the queue and the tape cannot say whether a small account gets
  there. Not a lead. The only honest next step is a forward paper test that records the live order book (our
  simulated place in the queue), which the coordinator decides.
- CLOSED: neither. No other band, side or fill rule is tried on these years.

## 8. Power, honestly
A position at 0.90 has a return standard deviation of about 0.33 per dollar; an edge of 1.3c a contract is 1.4% of
the stake, so one independent position adds 0.043 to t and t 2 needs about 2,100 independent positions, t 2.8
(80% power) about 4,200. The papers' samples (46,282 and 478,167 markets) suggest tens of thousands of positions on
thousands of separate close days, so for T the power is above 80% if the published size holds, and above 50% at
half of it. For X the expected edge is about a tick lower (near zero at a 1c tick): X is expected to fail unless
the bias is larger than published. That is the point of making it the lead: a pass there would be real.
Position counts are added to the note before any return is read.

## 9. Counts
Up to 33 scored rows in `runs/profit/registry.csv` with ids KF0001-KF0033 (own prefix; the shared count rises by
the rows actually scored, reported to the coordinator). No confirmatory slot and no look is used. Ledger N unchanged.
