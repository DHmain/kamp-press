# Leakage and causality review — P04

판정: 통과

대상: `scripts/run_p04_e06_e07.mjs`, run `p04-20260930T030817382Z`

- Inputs used for feature vectors are six-decimal values from `AI0_Vibration`, `AI1_Vibration`, and `AI2_Current` in each pre-existing 20-point P02 causal window.
- Labels, `Equipment_state`, file/source names, source rows, segment IDs, timestamps, and split positions are not feature inputs, cluster inputs, thresholds, or policy-selection inputs. Source rows and segment IDs only validate boundaries, group episode resets, and aggregate evaluation metrics.
- Every window is reconstructed only from its own P02 source-row interval. The script rejects a non-20-point interval, a segment-boundary crossing, or a split mismatch. It does not interpolate or zero-pad.
- Mode centers, robust scales, and k-means assignments are fit from normal train windows only. Thresholds are fixed from normal validation scores only. P0/P1/P2 are predeclared policies and do not use evaluation results to alter a setting.
- Each policy state is reset at a segment boundary. No prior segment state is carried into another segment, and no observation gap is labelled normal.

문제: none found in the reviewed execution path. E05 is not reviewed as an implementation because it was not executed.
