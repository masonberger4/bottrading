# FX lane design log

| id | date | what | why | counts |
|---|---|---|---|---|
| DF1 | 2026-12-03 | Table `fx_fixrev` (`fx_fixrev.py`, batch `f01_fixrev.json`, tests `tests/test_loop_fx_fixrev.py`): the dollar's reversal around the Tokyo, ECB and London fixes on the 7 HistData FX pairs, 2019-22. Four windows a pair-session on the paper's dollar side (long before the Tokyo and ECB fixes, short after the Tokyo and London fixes), stop 0.382 of the 20-session mean daily range, no target, flat at the window's end. Coin-flip control at the same entries; placebo = the window between the ECB and London fixes. Date clusters. Off the ledger | D72; the coordinator asked for a stronger prior (06:17 UTC); the 12-month trend cycle planned for this lane had already been run as cycle 57 (nothing). Source: Krohn, Mueller, Whelan, Journal of Finance 2024 | Lane rows 0 to 4 (FX0001-FX0004); shared total 1,422 to 1,426 |
