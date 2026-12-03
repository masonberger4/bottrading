# Independent review of lane MF1, bond mutual fund trend, and its 2014-18 look (2026-12-03, thread "Re-check the bond fund trend result")

Asked by the coordinator: re-score PRs #386 and #387 from PREREG_MF1.md (effc0b6) alone and hunt for lookahead in NAV
timing, Yahoo date and distribution handling, survivorship, stale-NAV Sharpe inflation, fee and round-trip realism,
and whether 2014-18 was read once. Nothing dated 2023 or later was read: my loader cuts every file at 2022-12-31.

## Verdict
ALL 29 RE-SCORED ROWS MATCH (MF0001-MF0023, ML0001-ML0006); MF0024 is consistent on the days I could check. No
lookahead, no bug that changes a verdict. PASS and LOOK PASSED stand as scored. Nothing here is a reason to stop a
paper test. Three things lower how much the two passes prove, and one data error is small:
1. FEES THEN. Both passes are of a rule traded free at NAV. In those years several of the no-load funds charged a
   redemption fee on exactly these sales, so the hold-30 rule could not have been traded as scored in 2010-18.
2. STALE-NAV FLATTERY is not fully gone at the monthly Sharpe: honest Sharpe about 0.9, t about 2.6 to 2.7.
3. SURVIVORS: 14 of the 117 tickers typed from memory no longer exist at Yahoo. Not measurable with free data.
4. DATA ERROR: Yahoo's distributions for LBHYX (Thrivent High Yield A) are about five times too large.

## How it was checked
- `rescore.py`: my own returns (bad prints, drop / accrual funds, specials), signal, hold rule, book, ETF rows and
  statistics, written from the pre-registration's text; it shares no code with mf_trend.py, portfolio_mf1.py or
  look_mf1.py. Day by day against results/mf1_daily.csv: largest difference 2e-6 on the registered rows.
- `stress.py`: description only (not registered rows): bad-data funds removed, a later fill, an older signal,
  longer Newey-West lags.
- The frozen scripts were NOT re-run (they load 2023 on as signal input); the lane's six tests pass.

## Row by row (registered / mine)
| id | row | window | days | monthly Sharpe | NW t (20) | % a year over bills | |
|---|---|---|---|---|---|---|---|
| MF0001 | Held, always in | 2010-13 + 2019-22 | 2014 / 2012 | 0.522 / 0.522 | 1.38 / 1.38 | 3.82 / 3.82 | match |
| MF0002 | R21, no hold rule | 2010-13 + 2019-22 | 2014 / 2012 | 1.554 / 1.554 | 4.32 / 4.32 | 5.58 / 5.58 | match |
| MF0003 | R21, hold 30 / block 30 | 2010-13 + 2019-22 | 2014 / 2012 | 1.046 / 1.046 | 3.03 / 3.03 | 3.86 / 3.86 | match, PASS stands |
| MF0004 | R21, hold 60 | 2010-13 + 2019-22 | 2014 / 2012 | 1.086 / 1.086 | 2.98 / 2.98 | 4.27 / 4.28 | match |
| MF0005 | R21, hold 90 | 2010-13 + 2019-22 | 2014 / 2012 | 1.232 / 1.232 | 3.47 / 3.47 | 5.26 / 5.26 | match |
| MF0006 | R21, hold 30, no re-buy block | 2010-13 + 2019-22 | 2014 / 2012 | 0.938 / 0.938 | 2.63 / 2.63 | 4.47 / 4.47 | match |
| MF0007 | R5, hold 30 | 2010-13 + 2019-22 | 2014 / 2012 | 1.031 / 1.031 | 2.77 / 2.77 | 3.90 / 3.90 | match |
| MF0008 | R63, hold 30 | 2010-13 + 2019-22 | 2014 / 2012 | 1.156 / 1.156 | 3.28 / 3.28 | 3.87 / 3.87 | match |
| MF0009 | Judged row with 1% fee inside 90 days | 2010-13 + 2019-22 | 2014 / 2012 | 0.315 / 0.317 | 0.90 / 0.90 | 1.28 / 1.29 | match |
| MF0010 | ETF signal, close of t-1 | 2010-13 + 2019-22 | 2014 / 2012 | 0.925 / 0.925 | 2.79 / 2.79 | 3.61 / 3.61 | match |
| MF0011 | ETF signal, same-day close | 2010-13 + 2019-22 | 2014 / 2012 | 0.904 / 0.904 | 2.64 / 2.64 | 3.76 / 3.76 | match |
| MF0012 | Rule on the four ETFs, after costs | 2010-13 + 2019-22 | 2014 / 2012 | 0.247 / 0.248 | 0.75 / 0.75 | 1.06 / 1.07 | match |
| MF0013 | Judged rule, 27 no-load funds | 2010-13 + 2019-22 | 2014 / 2012 | 0.910 / 0.910 | 2.64 / 2.64 | 3.32 / 3.33 | match |
| MF0014 | Judged rule, high-yield | 2010-13 + 2019-22 | 2014 / 2012 | 0.665 / 0.665 | 1.96 / 1.96 | 3.20 / 3.21 | match |
| MF0015 | Judged rule, bank loans | 2010-13 + 2019-22 | 2014 / 2012 | 1.605 / 1.605 | 4.54 / 4.54 | 4.16 / 4.17 | match |
| MF0016 | Judged rule, munis | 2010-13 + 2019-22 | 2014 / 2012 | 1.052 / 1.052 | 3.21 / 3.21 | 4.43 / 4.44 | match |
| MF0017 | Judged rule, emerging debt | 2010-13 + 2019-22 | 2014 / 2012 | 0.526 / 0.526 | 1.54 / 1.54 | 3.63 / 3.63 | match |
| MF0018 | Held, always in | 2000-04 | 1256 / 1255 | 1.094 / 1.094 | 2.40 / 2.40 | 5.29 / 5.29 | match |
| MF0019 | R21, no hold rule | 2000-04 | 1256 / 1255 | 2.469 / 2.469 | 5.34 / 5.34 | 7.12 / 7.13 | match |
| MF0020 | R21, hold 30 / block 30 | 2000-04 | 1256 / 1255 | 2.159 / 2.159 | 4.75 / 4.75 | 6.20 / 6.20 | match |
| MF0021 | Held, always in | 2005-09 | 1259 / 1258 | 0.223 / 0.223 | 0.48 / 0.48 | 2.18 / 2.18 | match |
| MF0022 | R21, no hold rule | 2005-09 | 1259 / 1258 | 1.753 / 1.753 | 3.93 / 3.93 | 8.31 / 8.32 | match |
| MF0023 | R21, hold 30 / block 30 | 2005-09 | 1259 / 1258 | 1.351 / 1.351 | 3.00 / 3.00 | 6.31 / 6.32 | match |
| ML0001 | Held, always in | 2014-18 | 1258 / 1257 | 0.872 / 0.872 | 2.02 / 2.02 | 2.98 / 2.98 | match |
| ML0002 | R21, no hold rule | 2014-18 | 1258 / 1257 | 1.817 / 1.817 | 4.33 / 4.33 | 3.98 / 3.99 | match |
| ML0003 | R21, hold 30 / block 30 | 2014-18 | 1258 / 1257 | 1.354 / 1.354 | 3.26 / 3.26 | 3.04 / 3.04 | match, LOOK PASSED stands |
| ML0004 | R21, hold 90 | 2014-18 | 1258 / 1257 | 1.029 / 1.029 | 2.51 / 2.51 | 2.83 / 2.83 | match |
| ML0005 | Judged rule, 27 no-load funds | 2014-18 | 1258 / 1257 | 1.197 / 1.197 | 2.96 / 2.96 | 2.73 / 2.73 | match |
| ML0006 | Rule on the four ETFs, after costs | 2014-18 | 1258 / 1257 | 0.387 / 0.389 | 0.93 / 0.94 | 0.92 / 0.93 | match || MF0024 | S2 + judged rule at equal risk | 2010-13 + 2019-22 | 1894 / 1678 | 0.973 / 1.030 | 2.81 / 2.84 | | consistent, not exact (see below) |

Alpha over holding, registered / mine: judged row 2.82% (t 2.81) / 2.83% (2.81); no rule 4.65 (4.69) / 4.65 (4.69);
hold 90 3.91 (3.17) / 3.92 (3.17); look row 1.74 (3.20) / 1.74 (3.20); look no-load 1.46 (2.62) / 1.46 (2.62);
rule minus ETF form 2.79 (4.14) / 2.79 (4.13) judged, 2.12 (4.28) / 2.11 (4.26) look.
Why mine is not identical to the last digit: (a) my day count leaves out the first day of each period (a flat day,
zero in the registered file); (b) the registered returns of 2022-12-27..30 carry a share of the January 2023
distribution (accrual), which I do not read: 2e-6 a day; (c) the fee row charges one sale on the last day of 2022
that mine treats as the forced exit.
MF0024 and check (d): the registered run takes S2 from the lane's sleeve (1,894 days); I used the S2 column of
results/p1_daily.csv, which starts 2010-09-23 (1,678 days), so as not to load the ETF files past 2022. On those days:
alpha over S2 3.49% a year (t 2.45; registered 3.60, t 2.71), S2 + rule 1.03 against S2 alone 0.81. Check (d) holds.

## Lookahead and dates: clean
- Chain read in the code and rebuilt in mine: signal of day t uses returns to t-1; holding after the fill at NAV(t);
  paid from t+1. A NAV of day t never touches the order of day t.
- Yahoo's NAV dates are right. Weekdays only. On known shock days the median high-yield fund moves
  on the same date as HYG: 2020-03-09 -3.5% (HYG -4.3%), 2020-03-12 -3.4% (-4.0%), 2020-04-09 +3.2% (+6.6%),
  2011-08-08 -2.0% (-4.3%). Median correlation of fund return with the ETF's return of the same day 0.53 to 0.73, of
  the day before 0.29 to 0.52, of the day AFTER 0.03 to 0.19 (munis 0.19: MUB itself lags). No shift.
- The result does not hang on one day of timing (stress.py, judged years): fill one day later 3.53% a year, alpha
  2.49% (t 2.50); signal one day older 3.58%, alpha 2.53% (t 2.47); two days older 3.34%, alpha 2.09% (t 2.32).
  On 2014-18: 2.97% / 2.93% / 2.87%, alpha t 3.09 / 2.99 / 2.77. A wrong date stamp would have shown here.
- Small uses of later data, none material: the bad-print filter needs the next NAV (9 prints in all); an accrual
  fund's daily income is taken from the distribution paid up to 31 days later (the fund's daily accrual is public);
  drop / accrual is decided on the whole history (same 77 / 20 split with data cut at 2022).

## Distributions (Yahoo)
- Own total return against Yahoo's adjusted close, by year, agrees to 0.1 point on the funds checked (VWEHX,
  INEAX, TGEIX, FFRHX), so the drop / accrual / special handling adds up. Drop funds drop on the stated date (median
  ratio 0.83 to 1.01, JEMDX 0.57); accrual funds do not (median 0.00).
- BUG IN THE DATA: LBHYX pays 17% to 35% of NAV a year in Yahoo's record (about 0.11 a month on a NAV of 4.86; the
  real figure is about a fifth of that). It is one load fund of 45 high-yield funds. Without it: judged row 3.78% a
  year, monthly Sharpe 1.03, t 2.97, alpha 2.77% (t 2.77); look row 2.98%, 1.33, t 3.20, alpha 1.72% (t 3.17).
  No verdict changes. It is not among the 27 no-load funds.
- Thin records: FEMDX has no distribution in 2020 and 2021, SITEX one to five a year with yields of 0.4% to 4%,
  LSHIX one a year. Without these three and LBHYX: judged 3.77%, t 2.93; look 2.97%, t 3.19.
- Early rows only: missed payouts read as losses (LSHIX -11%, -14%, -8% in 2000-02; MEDAX -12%, -8% in 2000-01 where
  a capital-gain payout was spread as income). This works against the rule, not for it.

## Stale-NAV inflation
The lane already quotes monthly Sharpe and Newey-West t at 20 lags. The judged row is still smooth beyond a month:
monthly autocorrelation 0.17; quarterly Sharpe 0.90 (monthly 1.05, daily 2.10); Newey-West t 2.70 at 60 lags and 2.61
at 120 (3.03 at 20); alpha over holding t 2.63 at 60 lags, 2.49 at 120. Checks (a) and (c) still clear 2.
Quote Sharpe about 0.9 and t about 2.6 to 2.7 for the judged years.

## Fees and trading rules: the main caution
- The scored rule pays nothing. In the scored years the funds a small account could buy often charged a redemption
  fee on a sale this soon. Checked at the source today: Vanguard High-Yield Corporate dropped its fee on 2012-05-23
  (fund filing); T. Rowe Price High Yield charged 2% on shares held 90 days or less from 2011-08 and still listed
  it in a 2017 filing, and closed to new investors on 2012-04-30; Fidelity High Income and Capital & Income charged
  1% inside 90 days from 2002 (end date not found; a 2025 draft filing shows none).
- The lane's own fee row (1% on every sale inside 90 days, all funds), alpha over holding by window: 2010-13 -0.81%
  (t -0.55), 2014-18 -1.07% (t -1.48), 2019-22 -0.15% (t -0.10). The truth for 2010-18 lies between that and the
  free rows, fund by fund.
- What was tradable then is hold 90 (no sale inside 90 days): alpha 1.91% (t 2.25) in 2010-13, 0.91% (t 1.79) in
  2014-18, 4.00% (t 2.23) in 2019-22. Hold 30 is free only since the fees went, roughly 2019 on: 2.81% a year over
  bills, alpha 2.64% (t 1.79), four years, one of them -5.6%.
- No-load basket: the loan group is ONE fund (FFRHX), a quarter of the basket, and loans were the strongest group.
  No-load judged row: alpha over holding all 97 funds 2.31% (t 2.32); 2010-13 alone 1.11% (t 0.94); 2019-22 alone 2.52% (t 1.65).
- Round-trip rules: the hold rule is coded as "more than 30 days" for both the sale and the re-purchase, which is
  inside Fidelity's and Vanguard's stated rules. Funds can still refuse a buyer.

## Survivorship
97 funds that exist today. Of 117 tickers typed from memory, 14 no longer exist at Yahoo (some are probably merged
funds; not checked one by one), 5 start after 2008 or have a cut history, 1 failed the name test. A merged fund usually dies after a bad stretch; the trend rule would have been out
for part of it, so the bias should hit "held" and the over-bills figure more than the alpha, but that is a guess: it
cannot be measured with free data. Every figure stays labelled survivors only.

## Was 2014-18 read once
Yes, on the record. Pre-registration effc0b6 22:35:11; code 7d7e8bb 22:39:20; judged run 8174391 22:41:30; look
module 4784255 22:44:24; coordinator's approval 22:44:40; look result c178419 22:46:23 (one result file, one commit).
results/mf1_daily.csv has no row dated 2014-18 or 2023 on. The scorer prints nothing of a sealed year (positions are
only formed inside the open spans; `open_only` guards the output). 2023 on: untouched by the lane and by me.

## For the paper test (not blockers)
1. Before day one, read each fund's current prospectus: redemption fee, open to new investors (PRHYX closed in
   2012; not checked whether it reopened), minimum.
2. Log hold 30 and hold 90 side by side; hold 90 is the form with a tradable history.
3. The data step should refuse a fund whose distributions of the last 12 months are under 1% or over 12% of NAV.
4. Note the one-fund loan group, or use more than one loan fund.
