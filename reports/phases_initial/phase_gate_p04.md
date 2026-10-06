# P04 Phase gate

판정: 진행 가능

대상: P04 — E05~E07 optional extensions

확인 근거: P03 run `p03-20260930T030258325Z`, `reports/phase_evaluation_p03.md`, and P03 error analysis show strong normal time-block FPR instability (E02 normal evaluation FPR 0.5437). This gives a recorded, non-performance-only reason to test normal-mode handling and fixed alarm aggregation.

통과 조건: P03 artifacts retain shared 20-point windows, input hashes, split ID, normal-train-only fitting, and normal-validation-only thresholds.

위험: E05 requires a supported neural training runtime. It must be recorded as not evaluated if such runtime is absent; no surrogate may be called Conv1D/LSTM AE.

다음 행동: evaluate E06 modes and E07 fixed policies without evaluation-driven model, threshold, or policy selection; assess E05 runtime availability separately.
