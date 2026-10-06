# KAMP residual v2 final report

- K07 run: `kamp-v2-k07-20261007-000000`
- K06 gate: PASS (`kamp-v2-k06-20261006-234500`)
- KAMP result: technically reproducible through K06.
- Paderborn: HOLD. The permitted-use/parser gate remains unresolved; this optional external track is not represented as KAMP evidence and does not block the KAMP result.

## Locked evaluation

K03 sensitivity produced eight sensor-ablation fits and B1/A2 original-precision controls using normal-train data only. K04 sensitivity locked thresholds from normal validation only. K06 evaluated every locked variant on the fixed K04/K05 test lock; no test performance was used to select a variant or modify a threshold.

The K06 receipt records input/output SHA-256 hashes, 17 traced base FP/FN cases, 2,052 stress rows, and the Paderborn HOLD rationale. Reported thresholds are operational score thresholds, not fault probabilities.

## Limitations

The result is an offline research evaluation on the declared KAMP splits. External Paderborn validation remains unavailable under the current gate. Deployment decisions require prospective monitoring, site-specific validation, and a separate safety/maintenance review.
