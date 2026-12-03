# Profit lane, pre-registration P1 (written 2026-12-03, before any return of these rules was computed on our data)

Goal (Mase, 2026-12-03 18:45 UTC): "find strategies that can make a profit". Any strategy is in scope. The honesty rules
stay: sealed years, costs, statistics by day, every rule tried is counted, dollars at $1k risk with drawdown.

This file fixes three published strategies at their published settings, and the one portfolio that is judged. Nothing in
it was tuned on our data: when this file was committed the only things read from the bars were row counts and dates.

## Periods
- Futures (ES / NQ / YM 1-minute, `runs/loop/fut_hist.py`): CHOOSE 2010-09-01..2013-12-31 and 2019-01-01..2022-12-31 (D88).
- Daily ETFs (`runs/profit/daily_data.py`, free Yahoo history): CHOOSE first bar..2013-12-31 and 2019-01-01..2022-12-31.
- SEALED for everything: 2014-01-01..2018-12-31 and 2023-01-01 on. One look at 2014-18 would be look 4 of 5 and needs the
  coordinator's approval, rule unchanged.
- A daily signal may read closes of a sealed year as INPUT (the 12-month sign for January 2019 needs 2018). No number
  dated in a sealed year is printed, saved or scored.

## S1. Intraday momentum outside the "noise area" (Zarattini, Aziz, Barbon 2024, "Beat the Market", SPY), on ES, NQ, YM
Published: final version (current band + VWAP stop, volatility sizing) 19.6% a year, Sharpe 1.33, 2007 to early 2024 on
SPY, 1.8 trades a day, 37% winners, costs $0.0045 a share (about 0.2 bp a round trip). Fixed-size version Sharpe 1.24.
Rule, per market and regular session (bars stamped 09:30..15:59 New York, prices are TRADED prices = close - adj):
1. Tradable day: at least 380 of the 390 regular-session bars and a 09:30 bar (drops holidays, 13:00 closes and vendor
   holes). A missing minute carries the last close forward with zero volume.
2. move(d, m) = |close of minute m / 09:30 open - 1|. sigma(t, m) = mean of move over the 14 tradable days before t.
3. UB(t, m) = max(open, previous close) x (1 + sigma), LB(t, m) = min(open, previous close) x (1 - sigma). Previous close =
   last regular-session close of the previous session, carried over a roll by the back-adjustment.
4. VWAP(t, m) = running sum of (high+low+close)/3 x volume over running volume, from 09:30.
5. Decisions only at 10:00, 10:30, ..., 15:30, on the close p of the minute that ends there (bars 09:59, 10:29, ...).
   Flat: long if p > max(UB, VWAP); short if p < min(LB, VWAP). Long: exit if p < max(UB, VWAP), and go short if
   p < min(LB, VWAP). Short: the mirror. Every fill is the OPEN of the next minute bar. All positions end at the close
   of the 15:59 bar. (The paper enters on "price above the noise area"; with its VWAP stop an entry on the wrong side of
   VWAP would be stopped at the same check, so the VWAP condition is implied.)
6. Size: leverage = min(4, 2% / s14), s14 = standard deviation of the last 14 daily returns (regular close to close).
7. Costs: $5 a side a contract ($10 a round trip) of the traded price that day (`fut_hist.cost_bp`), each fill half.
8. A market's first 14 tradable days of each CHOOSE period are warm-up. S1's daily return = mean over the markets
   tradable that day.
Reported beside it, counted as its own try: the fixed-size version (leverage 1).

## S2. Time-series momentum (Moskowitz, Ooi, Pedersen 2012), on 24 ETFs
Universe fixed here: SPY QQQ IWM EFA EEM VNQ / TLT IEF LQD HYG TIP EMB / GLD SLV USO DBC DBA DBB / UUP FXE FXY FXB FXA FXC.
1. Daily excess return = total return - bill rate (^IRX / 100 / 252, the day before).
2. On the last trading day of each month: side = sign of the sum of the last 252 daily excess returns (all 252 needed);
   vol = sqrt(252) x exponentially weighted standard deviation of daily excess returns, centre of mass 60 days.
3. Weight = side x 40% / vol, put on at the close of the first trading day of the next month and held (constant weight)
   to the same point a month later. S2's daily return = mean over the ETFs that have a weight.
4. Costs: 2 bp a side on SPY QQQ IWM EFA EEM TLT IEF GLD LQD HYG, 5 bp a side on the rest, on every change of weight;
   a short pays 0.5% a year.
Published size: Sharpe about 1.0 before costs on 58 futures 1985-2009; later studies about half that after 2009.
Reported beside it, counted as its own try: the long-or-flat version (no shorts).

## S3. Volatility-managed market (Moreira, Muir 2017), SPY
Weight for a month = (1% daily)^2 / variance of SPY's daily returns in the previous calendar month, no cap, put on at the
close of the first trading day of the month. Return = weight x SPY excess return, cost 2 bp a side on weight changes.
THIS IS THE MARKET'S OWN PREMIUM, NOT AN EDGE: it is reported with its alpha against holding SPY and is NOT part of the
judged portfolio. Reported beside it, counted: the same with the weight capped at 2.

## The judged row: portfolio P = S1 + S2 at equal risk (confirmatory rule 3 of 5 under D80)
- Window: the D88 futures window. Each sleeve's daily return is divided by the standard deviation of its own previous 126
  scored days (at least 60, yesterday and earlier, inside the same CHOOSE period); P = half of each on the days both exist.
- PASS (written before the run): mean daily net return of P with t >= 2 (plain daily t; Newey-West 5 lags printed),
  positive in 2010-13 alone and in 2019-22 alone, and positive at twice the costs. A pass earns ONLY a request to the
  coordinator for the 2014-18 look. The counted bar (t 4.14 at ledger N 1,422) is printed beside it.
- Also printed, counted: P3 = S1 + S2 + S3 in thirds (what a trader would hold).
- Dollars: each row is scaled so one day's standard deviation is $1,000 ("$1k risk a day"); total, per year, drawdown.

## Power, honestly (sizes from the papers, costs ours)
- S1: 1.8 trades a day at 1.66 bp (2010-13) and 0.57 bp (2019-22) a round trip against the paper's 0.2 bp takes about
  0.85 and 0.22 off a yearly Sharpe of 1.24: about 0.4 and 1.0, 0.7 pooled, expected t 1.9 on 7.2 years, power 47%.
- S2: about 0.5 after 2009, expected t 1.3 on the 7.2-year window (1.6 on its own 10 years), power 25%.
- P: about 0.85 if the two are independent, expected t 2.3, power about 62%. BELOW D80's 80% line: a "nothing" here would
  not show the effects are absent. Stated before the run; run under the coordinator's instruction to restart the loop.

## Counts
Eight scored rows (S1, S1 fixed size, S2, S2 long-or-flat, S3, S3 capped, P, P3) in `runs/profit/registry.csv`
(P is the only judged row). Shared count before: 1,448. After: 1,456. Ledger N stays 1,422 (bar 4.14).
