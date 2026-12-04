# Profit lane (from 2026-12-03, Mase's goal change: "find strategies that can make a profit")

Any strategy family is in scope. What stays from the loop: sealed years (2014-18 and 2023 on), costs, statistics by day,
every scored row is counted, dollars at $1k risk with drawdown, rules written and pushed before a return is read.

- `PREREG_P1.md`: the first pre-registration (three published strategies, one judged portfolio).
- `daily_data.py`: free daily ETF history and its loader (the only module that names the raw folder).
- `s1_noise.py`, `s2_tsmom.py`: the builders. `portfolio.py`: scores the rows. `registry.csv`: every scored row.
- `look_p1.py`: the approved 2014-18 look (run once; do not run again). `results/look_p1_result.json`.
- `results/`: `p1_rows.csv`, `p1_result.json`, `p1_daily.csv` (daily returns of CHOOSE days only).
- `NOTE.md`: results in words, newest last.

P2 (2026-12-03): `PREREG_P2.md`; `s1_limit.py` (S1 through a resting limit order), `s4_s6.py` (month-end Treasuries,
six-currency carry, dollar carry), `portfolio_p2.py` (scores once; do not run again to choose), `results/p2_*`.
Policy rates: BIS file via `daily_data.py download_bis`. Needs `pip install pyarrow`.

P3 (2026-12-03): `PREREG_P3.md` (an exploratory screen: eleven candidates with power lines, one built); `s7_rebal.py`
(S7, trading ahead of stock and bond rebalancers, SPY minus IEF), `portfolio_p3.py` (scores once; do not run again to
choose), `results/p3_*`. S7 is not a lead and is closed on these ETFs.

P4 (2026-12-03): `PREREG_P4.md`; `vx_data.py` (Cboe's free VIX futures files and their loader; raw files at
/mnt/project-files/mentorship/data/cboe_vx/raw/), `s8_vixbasis.py` (S8, the VIX futures basis rule), `portfolio_p4.py`
(scores once; do not run again to choose), `results/p4_*`. S8 is not a lead and is closed on these data.

P5 (2026-12-03): `PREREG_P5.md`; `s9_tom.py` (S9, the turn of the month in stocks, SPY), `portfolio_p5.py` (scores
once; do not run again to choose), `results/p5_*`. S9 is not a lead and is closed. The search is paused (NOTE.md).

P6 (2026-12-03): `PREREG_P6.md`; `curve_data.py` (free daily government yield curves: Fed 1961 on, Bank of England
1979 on, Bundesbank 1997 on, Japan 1974 on; raw files under /mnt/project-files/mentorship/data/ in the folder that
module names), `s4_long.py` (S4's rule on a 7-year note built from a curve), `portfolio_p6.py` (scores once; do not run
again to choose), `results/p6_*`. S4 is not shown before 1990 in the US and not shown abroad; both closed (NOTE.md).

E1 (2026-12-03, the earnings lane; ids EA0001-EA0008): `PREREG_E1.md` (a free screen of earnings events in single
stocks on SURVIVOR data: drift after the announcement, the announcement premium); `earn_data.py` (Nasdaq earnings
calendar, raw at /mnt/project-files/mentorship/data/nasdaq_earnings/), `earn_prices.py` (Yahoo daily bars of the
calendar's symbols and their loader, raw at /mnt/project-files/mentorship/data/yahoo_stocks/), `earn_event.py` (the
builder), `portfolio_e1.py` (scores once; do not run again to choose), `results/e1_*`. Exploratory only: its job is
to decide whether paid data with dead companies in it is worth buying for this family. Result: not a lead (best
minus worst small names Sharpe 0.64, t 1.81 before costs; the tradable long-and-hedged form 0.17 after costs).
E1 added 8 rows: shared count 1,519.

Counts: registry 52 scored rows (PR0001-PR0052; P6 added 13). Before P6: registry 39 scored rows (PR0001-PR0039) plus 9 look rows (PL0001-PL0009, 2014-18). Shared count 1,487 before P6 and the options thread, 1,511 after both. Loop ledger N unchanged at 1,422 (bar 4.14).
Confirmatory rules used: 4 of 5 (P passed; Q of P2 not confirmed). Looks: 4 of 5 used (look 4 = P1 on 2014-18, passed). 2023-26 untouched.

P7 (2026-12-03, the options screen; filed as P6 at 1303e79 and renamed): `PREREG_P7.md`; `cboe_idx.py` (Cboe's free option-strategy index and VIX-family files and their
loader; raw files at /mnt/project-files/mentorship/data/cboe_idx/raw/), `s10_optidx.py` (S10: an option index held
against a beta-sized short SPY; the put overlay; the VIX term-structure timing), `portfolio_p7.py` (scores once; do
not run again to choose), `results/p7_*`, rows PO0001-PO0011. Not a lead; closed on these data.

Crypto lane (2026-12-03): `crypto/` (its own README, PREREG_C1.md and NOTE.md). Registry ids CR0001-CR0011.

CEF (2026-12-03): `PREREG_CEF.md`; `cef_data.py` (free daily prices and NAVs of 302 listed closed-end funds from Yahoo,
NAV symbol X<ticker>X; raw files at /mnt/project-files/mentorship/data/cef/; survivors only), `cef_discount.py` (the
discount rules, the drifting monthly book, the ETF hedge), `portfolio_cef.py` (scores once; `--dry` checks the plumbing
on random returns; do not run again to choose), `results/cef_*`, rows PC0001-PC0012. Not confirmed; closed.
X1 (2026-12-03, the single-stock cross-section screen; ids XS0001-XS0015): `PREREG_X1.md` (a free screen on SURVIVOR
data of families 7 and 9 of the map: week and month reversal, sector-relative with earnings days left out; same-
calendar-month and same-weekday seasonality; overnight persistence); `xs_data.py` (Yahoo daily bars from 1990 of the
earnings lane's symbols, raw at /mnt/project-files/mentorship/data/yahoo_stocks/bars_1990_2026.parquet, and today's
sectors from the Nasdaq screener, raw at /mnt/project-files/mentorship/data/nasdaq_screener/), `xs_build.py` (the
builder: market matrices, signals, the book engine), `portfolio_x1.py` (scores once; do not run again to choose),
`results/x1_*`, `tests/test_profit_x1.py`. Exploratory only. Result: week reversal in liquid names is a thin lead
(Sharpe 0.82, t 2.32 before costs; 0.30, t 0.84 after costs with the hold rule; a loss at twice the costs); month
reversal and calendar-month seasonality are gone; same-weekday and overnight effects exist before costs (0.62 and
1.00) and cannot pay for their trading (break-even under 1 bp a side). X1 added 15 rows: shared count 1,557 with the closed-end-fund and crypto rows merged before it.
MF1 (2026-12-03, stale-priced bond mutual funds; ids MF0001-MF0024): `PREREG_MF1.md`; `mf_data.py` (free daily NAVs and
distributions of 97 high-yield, bank-loan, muni and emerging-debt mutual funds from Yahoo, raw at
/mnt/project-files/mentorship/data/bond_funds/; survivors only; its own seal: judged 2010-13 + 2019-22, early rows
2000-09, sealed 2014-18 and 2023 on), `mf_trend.py` (total returns from NAVs and distributions, the signal, the hold
rule, the book), `portfolio_mf1.py` (scores once; `--dry` checks the plumbing on random returns; do not run again to
choose), `results/mf1_*`, `tests/test_profit_mf1.py`. Result: the judged row (21-day trend, hold 30 days, no
re-purchase for 30) PASSED its six written checks: monthly Sharpe 1.05, Newey-West t 3.03, alpha over holding the
funds 2.82% a year (t 2.81), alpha over S2 t 2.71, correlation with S2 0.04. A lead (t under the counted bar of 4.14,
survivors only); it earns a request for the lane's own 2014-18 look. Daily Sharpes of these rows are inflated by stale
NAVs: use the monthly ones. MF1 added 24 rows.
MF1 look (2026-12-03): `look_mf1.py` (the lane's own look at 2014-18, coordinator-approved, run once; do not run
again), `results/look_mf1_result.json`, rows ML0001-ML0006. LOOK PASSED: monthly Sharpe 1.35, Newey-West t 3.26,
3.04% a year over bills, alpha over holding 1.74% (t 3.20), 2.12% a year above the ETF form (t 4.28). 2014-18 is
spent for these funds; 2023 on is sealed. Next: a forward paper test on the no-load funds.
MF1 broker fit (2026-12-04): `mf1_broker_fit.py` scores, after the fact, the hold-90 rule on the 63 funds Schwab lets a
small account trade with no fee and the hold-30 rule on Vanguard's own four (`mf1_schwab_funds.csv` is Schwab's fee
class of all 97 funds); results `results/mf1_broker_fit.json`; rows MF0025, MF0026 (counted), ML0007, ML0008 (look rows).

F1 (2026-12-03, ETF flow reversal; ids FL0001-FL0009): `PREREG_F1.md` (Brown, Davies, Ringgenberg 2021 on funds that
trade a cent wide: hold the most redeemed fifth, short the most created fifth, monthly; the paper's own sample
beside it as a replication); `flow_data.py` (daily shares outstanding and NAV from the public files of iShares, SPDR
and ProShares, 837 funds listed today, and their Yahoo bars; raw files under /mnt/project-files/mentorship/data/ in
the folder that module names), `flow_rules.py` (the builder), `portfolio_f1.py` (`--count` coverage, `--dry` random
returns, then scores once; do not run again to choose), `results/f1_*`, `tests/test_profit_f1.py`.
Result: NOT CONFIRMED and closed. Judged row (tight funds after costs) Sharpe 0.35, t 1.11, negative in 2019-22; the
effect is only in geared funds and in 2008-09; ungeared funds show nothing before costs. F1 added 9 rows.

FM1 (2026-12-04, forum strategies; ids FM0001-FM0009): `PREREG_FM1.md` (ten candidates from Reddit, QuantConnect,
Elite Trader, TradingView and Composer ranked; five tested as posted); `forum_data.py` (Yahoo daily OHLC and its
loader, raw at /mnt/project-files/mentorship/data/forum/raw/), `fm_rules.py` (QQQ dip-buy, In & Out, TQQQ For The
Long Term, Connors RSI(2), gap-up short on the Alpaca daily file), `portfolio_fm1.py` (scores once; `--dry` checks
the plumbing on random returns and random events; do not run again to choose), `results/fm1_*`. Leads: A2, C, D
(all on the posters' own years). In & Out failed after its post; the gap short fails at twice the costs.
`look_fm1.py`: the lane's own looks (run once 2026-12-04; do not run again): FM-D on 2014-18 failed, FM-A2 on 2023 on
failed, FM-C on 2023 on passed (Sharpe 1.04, but alpha over holding TQQQ t 0.72). `results/look_fm1_result.json`.
K1, Kalshi favorites as a maker (2026-12-04, thread "Test Kalshi favorites strategy"): `kalshi/PREREG_K1.md`,
`kalshi/kalshi_data.py` (public tape and market records; raw files at /mnt/project-files/mentorship/data/kalshi/),
`kalshi/score_k1.py` (scored once; do not run `score` again to choose), `kalshi/NOTE_K1.md`, `kalshi/results/`.
Verdict QUEUE-DEPENDENT, not a lead: a resting bid filled only when traded through loses 3.75% a position (t -27);
the first resting fill earns 1.32% (t 13). 2026 sealed and unread. Registry rows KF0001-KF0033 (own prefix; 33 rows
to add to the shared count).


TL1, tax-loss rebound in municipal closed-end funds (2026-12-04): `PREREG_TL1.md`, `tl_rules.py`, `portfolio_tl1.py`
(scored once; do not run again to choose), `results/tl1_*`. Buy the year's losers at the last close of December, sell
at the last close of January. NOT CONFIRMED by the written rule: 2.80% a January after costs, event t 2.21, 17 of 21
positive, but negative in 2020-22 and the rebound against NAV has t 1.83. Survivors only. The Januaries of 2014-19 and
2023-26 are sealed and unread. Registry rows TL0001-TL0012.

DV1, dividend pay-date price pressure in single stocks (2026-12-04): `PREREG_DV1.md`, `dv_data.py`, `dv_rules.py`,
`portfolio_dv1.py` (scored once; do not run again to choose), `results/dv1_*`. Buy a dividend payer at the close
before the pay date, sell at the pay-date close, against other payers. NOT CONFIRMED and not replicated: -2.7 bp a
basket day before costs, Newey-West t -3.26 after 3 bp a side, 2016-21. Survivors only; 2022 on sealed and unread.
The round 3 map is `STRATEGY_MAP_ROUND3_2026-12-04.md`.
