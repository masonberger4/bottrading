# Pre-registration: dollar-index SMT as the side rule (2026-12-03, fidelity part 4)

Process D50: this file and `runs/fidelity/dxy_side.py` are pushed BEFORE any count on ICT's calls. The loop runner scores it once
(`python3 runs/fidelity/dxy_side.py score`). Nothing here is scored for profit. Asked for by the coordinator (05:01 UTC).

## Source

2023 videos 031 [0:47:44], 032 [0:33:56] and 035 [1:06:43] (`model_reviews/dxy_with_stocks_bonds_2026-12-03.md`, section C): the indices
make a lower low and the dollar does not make a higher high, so the low is a false break and he goes long; the mirror is a short.
He also says (2024 video 37) that SMT is a qualifier and not a requirement.

## Rule (fixed; one rule, one cut)

- Data: 1-minute contract-price candles of the call's index (ES or NQ) and the 1-minute spot DXY close (six-pair rebuild, 2019-2025), bars
  strictly before the minute of his call. Candle data only.
- Session = 18:00 to the call minute. A = the session before the last 120 minutes. B = the last 120 minutes before the call.
- Up: in B the index trades under its A low and the dollar index does not close over its A high.
- Down: in B the index trades over its A high and the dollar index does not close under its A low.
- Both or neither, or no DXY data: the rule says nothing. The 18 calls of 2026 have no DXY data, so 87 calls can be counted.

## What was looked at before fixing it

- No call. The window is the one already fixed for the SMT pre-registration (not re-chosen). `selftest` on 40 non-call days of 2019-21:
  the rule spoke on 13. No side or outcome was read.
- Tried-rule count on these calls: 58 before part 4, SMT at the session extreme was 59 (FAIL, 16 of 35), this is 60.
- The call's own index stands for "the indices" (he showed all three making the low); requiring all three would leave too few calls.
- The DXY series is close-only, so a dollar high is a 1m close.

## Count and pass bar (all must hold)

1. The rule speaks on at least 20 calls (about 28 are expected).
2. Right side on at least the binomial bar for 60 rules tried (one-sided 5% / 60), printed by the script.
3. Above the 95th percentile of 200 same-frequency random rules.
4. Over half right in each half of the calls by date.

## What follows

- PASS: a candidate qualifier. It needs calls it was not counted on before any profit pre-registration.
- FAIL: dollar SMT does not pick his side on these calls. Other windows are not re-proposed on them. Count 60 either way.

## Holdout

Calls dated 2023-25 are used for the side match only. No bar at or after the call minute is read.
