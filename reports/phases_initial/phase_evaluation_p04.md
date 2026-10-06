# P04 evaluation — E05 to E07

판정: 조건부 통과

대상: P04 run `p04-20260930T030817382Z`

## Completion and controls

- E06 compares fixed global, two-mode, and three-mode normal-only prototypes. All have validation FPR 12/248 = 0.0484, with fitting on normal train only.
- E07 evaluates fixed P0, P1, and P2 alarm policies with segment resets. Thresholds remain normal-validation thresholds; no evaluation-driven policy selection occurred.
- E05 is evaluated as **not executed**, not as no effect: the workspace has no supported TensorFlow/ONNX training runtime, and no alternate implementation is presented as a Conv1D or LSTM AE.

## Observed results

| Setting | Normal evaluation alarm rate | Outlier segment coverage |
|---|---:|---:|
| E06 global mode (K=1, P0) | 0.0076 | 13/13 |
| E06 K=2 (P0) | 0.0456 | 13/13 |
| E06 K=3 (P0) | 0.0418 | 13/13 |
| E07 global K=1, P1 | 0.0038 | 9/13 |
| E07 global K=1, P2 | 0.0076 | 9/13 |
| E07 K=2, P1 | 0.0190 | 10/13 |

P1/P2 reduce normal alarm rate and episode rate, but reduce eligible outlier-segment coverage. This is a measured trade-off, not a policy-selection recommendation.

## Limits and next action

No result establishes a real failure cause, lead time, independent fault-event recall, deployment performance, or generalization. P05 can proceed with E08/E09 only after defining its robustness settings and fixed error-case selection rules. It must list E05 as not evaluated and rolling-origin as not evaluated unless new predeclared runs are added.
