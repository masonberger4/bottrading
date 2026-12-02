# Loop design log

Every change to how the loop works, newest last. The count N is never reset or lowered by a change.

| id | date (UTC) | change | why | effect on the count |
|---|---|---|---|---|
| D1 | 2026-12-02 | Second control matched on time of day and minutes since the array formed, part of gate 1 | Stage 1 note: random levels are touched later than real arrays | None. Gate is stricter. Old rows have no matched value |
| D2 | 2026-12-02 | Mase: run cycles back to back until a usage limit. The 6-cycle and 600-idea rules are noted, not enforced | Mase 21:48 UTC | None. The bar still rises with every idea; controls and the 5-look holdout limit still stop the loop |
| D3 | 2026-12-02 | Pooled-first: a new condition is tested once on the three promoted 15m arrays pooled (breaker + inversion gap + fair value gap), and split by array only if the pooled test has t of 2 or more | Cycle 2 spent 3 tries a condition on arrays that behave alike, and the breaker alone is too thin (534 to 2,480 trades) | Fewer tries per condition, more trades per test. Splits still count as tries |
| D4 | 2026-12-02 | `cycle.py` prints a health line after each batch | Mase 21:48 UTC: check each cycle ran as expected | None |
| D5 | 2026-12-02 | "Consistent small edge" track: a result below the counted bar gets verdict `keep` when it is positive after costs and at 2x costs, on all 3 markets and all 4 years, beats both controls (t 2 or more) and has a plain t of 2 or more. Kept results are carried to the neighbour check, the next layer and the engine run | Mase 21:51 UTC: "make sure that our bar is not too high... A small edge is worth keeping if it is consistent" | None: kept rows still count as tries and the bar still rises. Earlier rows were relabelled from their stored numbers (H0080 kept; H0057 not, it fails the time-matched control). The 5-look holdout limit is unchanged, so kept candidates compete for looks |
