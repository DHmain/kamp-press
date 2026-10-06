# Segment and split review — P04

판정: 조건부 통과

대상: P01 split `p01-20260930T024625643Z`, P02 window manifest `p02-20260930T024739036Z`, P04 run `p04-20260930T030817382Z`

- The normal split remains 359/120/120 time-ordered segments. P04 used 779 normal-train windows, 248 normal-validation windows, and 263 normal-evaluation windows; all 36 eligible outlier windows are evaluation-only.
- The P04 loader rejects any manifest window whose segment split or source-row bounds disagree with P01. The executed run completed with no rejection, so it has no cross-split or cross-segment window in its inputs.
- Metrics use window rates and equal-status eligible outlier-segment coverage. The coverage denominator is 13, not 21, because eight outlier segments are shorter than the 20-point window and are explicitly excluded.
- Rolling-origin R1~R3 sensitivity has not yet been executed. Therefore, it cannot be used to establish stability over additional normal time blocks.

다음 행동: P05 should record the rolling-origin omission or execute it as a separately declared robustness analysis; it must not treat it as completed.
