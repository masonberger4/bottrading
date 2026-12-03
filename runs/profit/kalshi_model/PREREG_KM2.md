# Profit lane, Kalshi priced by a model, pre-registration KM2: S&P 500, Nasdaq-100 and bitcoin range contracts
(written 2026-12-03, before any Kalshi price, market record or result was in this container)

Thread "Price Kalshi contracts with forecast models" (lane 1 of `strategy_map_round2_2026-12-03.md`, family 1,
second part). Same shape as `PREREG_KM1.md` (weather): a model turns public data into a probability for each
contract; we trade where it differs from the traded price by more than fee plus a margin, as a taker and as a
resting order. No account, no orders. Registry ids: KM0016 onward.

When this file was committed, what had been read: the Kalshi series list (names, fee type; no prices), and
UNDERLYING prices to 2025-12-31: SPY and QQQ 1-minute bars (Alpaca, downloaded for this lane by the
stocks-in-play thread, whose code never reads them), Yahoo daily closes of the two indices and the two funds'
dividends, Coinbase BTC-USD 1-minute candles. The project's ES/NQ futures files were NOT opened (coordinator's
ruling: the 2023-26 futures seal stays untouched). No Kalshi trade, price, record or result had been read; KM1 had
not been scored. No return, win rate, sign or t of any row below had been computed.

## 1. What is being tested
Kalshi lists contracts that pay $1 if the S&P 500 or the Nasdaq-100 is inside a range (or above a level) at a set
time of day, and the same for bitcoin at the top of an hour. Published: makers on "broad" markets (indices, coins,
macro) earn 0.82 cents a contract before fees and the calibration gap there is the smallest of any category (0.2
points; Bartlett, O'Hara). So the honest prior is: no edge for a slow model against professional quoting. The
question: does a plain walk-forward variance model, fed the underlying's last completed minute, beat the traded
price by more than the fee?

## 2. Periods
- CHOOSING: contracts that expire on or before 2025-12-30 (New York date). Halves, each positive alone for a lead:
  A = to 2024-12-31, B = 2025-01-01..2025-12-30. The index models start pricing on 2021-11-09 and the bitcoin
  model on 2021-04-02 (their own burn-in), so earlier contracts are out.
- SEALED: 2026 on. Nothing dated 2026 is loaded.
- No years of these contracts are spent elsewhere. The futures seal is untouched: the underlying is SPY and QQQ.

## 3. Universe (rules in `score_km2.build_structure`)
- S&P 500: series INX, INXU, INXI, KXINX, KXINXU, KXINXI. Nasdaq-100: NASDAQ100, NASDAQ100U, NASDAQ100I and the
  same with KX. Bitcoin: BTC, BTCD, KXBTC, KXBTCD. (Daily and hourly ranges and above/below. Not in: weekly,
  monthly, yearly, 15-minute, "up or down", one-touch, event and comparison series; ether.)
- A market is in if its strike type is a range or a one-sided level with readable strikes, its close time (the
  moment the value is taken) is on a 5-minute mark and, for an index, falls between 10:00 and 16:00 New York on a
  full trading day (the ten 13:00-close days of 2021-25 are out). Others are dropped and counted.
- Block trades are dropped. The result used for profit is KALSHI'S OWN result of each market.

## 4. The model (frozen in `px_model.py` at this commit; underlying prices only)
- log(S_T / S_t) = scale x e, e Student-t, no drift. scale^2 = (variance forecast) x (walk-forward scale)^2 +
  (basis error variance, index only).
- Variance forecast from t to T: R_t x the sum of the expected variances of the 5-minute bins in between. A bin's
  expected variance is the mean squared 5-minute return of the same slot of the day over the trailing 60 days,
  ending two days before. R_t is realized over expected variance on trailing windows that end at the last
  completed bin: index, the mean of the last 78 and 390 session bins (1 and 5 days); bitcoin, the geometric mean
  of the last 1 hour, 6 hours, 24 hours and 7 days.
- Walk-forward scale: the trailing 250-day median of |actual move / sqrt(forecast variance)|, from days before
  the day only (at least 60), matched to the median of the t shape. Shape: t(6) for the indices, t(2.5) for
  bitcoin.
- S_t: the close of the last COMPLETED 1-minute bar (no price if it is more than 3 minutes old). Index: SPY or
  QQQ times a multiplier fixed before the day (yesterday's index close over yesterday's last regular fund minute,
  less today's fund dividend). The error of that multiplier at the close has a standard deviation of about 3.8
  basis points; its trailing 250-day mean square is added to the variance. Bitcoin: Coinbase BTC-USD, one of the
  exchanges inside the settlement index, no multiplier.
- How it was chosen: on the underlying alone (does the model's range hold the later price as often as it says).
  Chosen there: the heat windows, the median-matched scale (the raw forecast was about 15% too narrow), t(6) over
  normal, t(3), t(4), t(10) for the indices; geometric over plain mean and t(2.5) over t(3), t(4) for bitcoin.
  Against the actual index closes the central 50 / 80 / 90 / 98% ranges held 52 / 81 / 90 / 98% (S&P) and 52 /
  82 / 91 / 98% (Nasdaq); for bitcoin 50 / 81 / 91 / 99% up to 3 hours ahead and 51 / 80 / 90 / 98% at 4 to 12
  hours (49 / 77 / 89 / 98% beyond 12 hours, which is why entries stop there). Nothing changes after this commit.
- What the model does not have: the futures, the option market's implied volatility, the news calendar, and a
  live price (it is up to a minute behind). Professional quoters have all four.

## 5. When we may trade
No entry in the last 30 minutes before the expiry (there the fund-to-index error and the one-minute lag are as
large as the move left). Index: from 09:45 New York on the day of the expiry. Bitcoin: within the 12 hours before
the expiry. Always after the market's own opening.

## 6. The two ways to trade
Exactly as PREREG_KM1 section 6, code shared (`score_km1.positions_of`): A, taker, margin 5 cents after the fee,
price paid 0.05 to 0.95, first qualifying trade of a market, fee 0.07 x p x (1-p) rounded up on the order and
charged in every year; B, resting bids on both sides at the model minus 3 cents, re-set at every trade's model
value, filled when traded through (X) or at touch (T), no fee, with the taker fee printed beside. One difference
worth stating: here the model moves every minute, so a resting bid is assumed to follow it; a bid that lags the
model by a minute is filled by exactly the trades X counts.

## 7. Statistics
As PREREG_KM1 section 7, with the clustering unit and the $1,000 unit = the New York date of the expiry, and the
two classes (index = S&P + Nasdaq together; coin = bitcoin) scored separately.

## 8. Rows (all counted)
Index, KM0016-KM0022; coin, KM0023-KM0029; in this order within each class:
1. A, m 0.05 (THE CLASS'S LEAD ROW). 2. Row 1 paying one cent more. 3. A, m 0.03. 4. A, m 0.08.
5. B-X, m 0.03 (THE CLASS'S SECOND LEAD ROW). 6. B-T, m 0.03. 7. B-X, m 0.05.
Description beside the rows, never rows and never carried: by underlying, year, half, hours to expiry, price
bucket; whether the model adds to the price; the tape's own taker return in the window.

## 9. The rule for a verdict (four lead rows in this file, so the bar is 2.5)
Per class: LEAD if the taker row has t >= 2.5 by expiry day, is positive in both halves, and row 2 is still
positive; or the resting row (X) has t >= 2.5, positive in both halves and positive with the taker fee charged.
QUEUE-DEPENDENT if only the touch row has t >= 2.5 and both halves positive (not a lead). CLOSED otherwise. No
other margin, band, window, underlying source or variance model is tried on these years.

## 10. Power, honestly
Contracts are many (dozens of strikes a day per index, more for bitcoin by the hour), so if the model's 5-cent
margin were real, t would be very large; power is not the limit. What limits it is that all positions of a day
share one move of the underlying, which the day clustering charges for: at most about 1,000 index days and 1,700
bitcoin days (fewer if the contracts were listed later; counted before the run). At a true edge of 1 cent on a 50-cent contract and the equivalent of 3 independent bets a day, t
is about 1.1 (index) and 1.4 (coin); at 2 cents, 2.2 and 2.9. Position counts are added to the note before any
return is read.

## 11. Order of work
As PREREG_KM1 section 11: this file pushed; then records without result fields, positions, counts; a dry run on
random outcomes; THE RUN once per class, after KM1's.

## 12. Counts
Up to 14 scored rows, ids KM0016-KM0029. No confirmatory slot and no look is used. Ledger N unchanged.
