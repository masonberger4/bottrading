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
