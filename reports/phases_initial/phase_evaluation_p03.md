# P03 evaluation — E01 to E04

판정: 조건부 통과

대상: P03 run `p03-20260930T030258325Z`

## 완료성

- E01 includes bidirectional, rise, and fall robust RMS scores.
- E02 evaluates the fixed time-feature set T.
- E03 separates absolute spectral energy (`S_abs`), normalized spectral shape (`S_shape`), and the combined set.
- E04 evaluates all seven nonempty sensor combinations.
- Outputs are traceable in `artifacts/p03-20260930T030258325Z/{experiment_results,window_predictions,sensor_feature_ablation,alarm_episodes}.csv`.

## Method review

- Input hashes, P01 split ID, P02 window run, feature list/count, threshold, window/hop, model family, and alarm policy are in `experiment_results.csv`.
- The model uses only six-decimal-derived values from the three permitted sensors. Labels, `Equipment_state`, file name, source row, segment ID, and time position are excluded from model features and threshold fitting.
- Each robust center/scale is fit with normal-train windows only (779 windows). Each threshold is the 95th empirical percentile of normal-validation scores only (248 windows); observed validation FPR is 12/248 = 0.0484 for every candidate.
- Evaluation is held out: 263 normal windows and 36 outlier windows. Source rows and segment IDs are used only to verify boundaries and aggregate/report outcomes.
- P02 already established boundary-crossing windows = 0 and Parseval validation PASS. No interpolation or zero padding is used.

## Observed results

All figures below are evaluation-window results; they are not field failure-rate estimates.

| Candidate | Normal FPR | Outlier window alert rate | Eligible outlier segment coverage |
|---|---:|---:|---:|
| E01 RMS rise | 0.0152 | 0.6944 | 12/13 |
| E02 time T | 0.5437 | 1.0000 | 13/13 |
| E03 `S_abs` | 0.0000 | 0.5278 | 11/13 |
| E03 `S_shape` | 0.0989 | 1.0000 | 13/13 |
| E03 combined | 0.1141 | 1.0000 | 13/13 |
| E04 current only | 0.0114 | 1.0000 | 13/13 |
| E04 all sensors | 0.1141 | 1.0000 | 13/13 |

The 13-segment denominator is deliberate: only 13 of 21 outlier segments had at least one valid 20-point window; the other eight are excluded as short segments. Segment coverage is not an independent-failure recall.

## Error conditions and hypothesis status

- E01 fall has high normal evaluation FPR (0.2928) and detects only 1/13 eligible outlier segments; do not use it as a candidate policy.
- E02 has complete eligible-segment coverage but normal evaluation FPR 0.5437. This is evidence of time-block instability, not an improvement claim.
- `S_abs` yields zero normal evaluation alerts but misses two eligible outlier segments; `S_shape` and the combined score recover coverage with increased normal FPR. H2 is therefore only conditionally supported as a trade-off observation.
- Current-only E04 has the lowest listed normal evaluation FPR (0.0114) while covering 13/13 eligible outlier segments. H4 is conditionally supported as a signal-contribution observation, not as a causal operating-mode or equipment-state conclusion.
- Upper-only and lower-only combinations also cover 13/13 but have higher normal evaluation FPR. H1 and H3 remain unresolved; this experiment does not establish a preferred vibration sensor or a stable time-feature benefit.
- H5 and H6 are not evaluated in P03.

## Interpretation limits

The data do not identify real failure times, failure causes, or independent fault events. No alarm delay is described as lead time, and no candidate is claimed deployable or generalizable beyond this held-out development partition.

## Next action

P04 is justified, but not automatically passed: its minimum scope should test whether normal operating-mode handling and alert aggregation can reduce the strong time-block FPR instability without using evaluation data for selection. E05--E07 and E08--E09 are not evaluated.
