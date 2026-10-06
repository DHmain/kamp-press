# P03 Phase gate

판정: 진행 가능

대상: P03 — E01~E04 baseline, feature, spectral, and sensor-ablation evaluation

확인 근거:

- P01 audit run `p01-20260930T024625643Z`: input SHA-256 manifest, 599 normal and 21 outlier segments, and 359/120/120 normal segment split.
- P02 run `p02-20260930T024739036Z`: `window_manifest.csv`, no boundary-crossing windows, and maximum Parseval error `4.3655745685100555e-11`.
- `configs/experiment_contract.yaml`: normal-train-only fit, normal-validation-only threshold, 20-point causal trailing windows, hop 10.

통과 조건:

- P02 valid-window manifest provides traceable source-row bounds and split for every model input window.
- P03 can use the same 20-point window population and set each candidate threshold only from normal validation scores.

보류 또는 위험:

- 경미: the supplied external EDA/reference tables are absent; no numerical matching against those materials is claimed.
- 경미: this gate does not license E05~E07 or E08~E09; they remain later phases.

다음 행동: execute E01~E04 with no label or metadata features, preserve all manifests, and assess results in a separate P03 evaluation report.
