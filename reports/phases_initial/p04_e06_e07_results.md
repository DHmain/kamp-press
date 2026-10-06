# P04 E06/E07 results

- run ID: `p04-20260930T030817382Z`; P01/P02/P03 provenance: `p01-20260930T024625643Z`, `p02-20260930T024739036Z`, `p03-20260930T030258325Z`
- E05: not evaluated. No supported TensorFlow/ONNX runtime was present; no substitute was labelled Conv1D or LSTM AE.
- Gate: **PASS**. Mode prototypes and all thresholds use normal train/validation only.

| E06 model | validation FPR | normal evaluation alarm rate | outlier segment coverage |
|---|---:|---:|---:|
| mode_k1 | 0.0484 | 0.0076 | 13/13 |
| mode_k2 | 0.0484 | 0.0456 | 13/13 |
| mode_k3 | 0.0484 | 0.0418 | 13/13 |

Fixed E07 policies P0/P1/P2 were evaluated without evaluation-driven policy selection. Segment boundaries reset all policy state; no gap is treated as normal.
