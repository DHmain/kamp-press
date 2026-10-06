# K05 — 잠금 후 KAMP 평가

**설계 기준:** [`docs/phase_design.md`](../docs/phase_design.md)  
**선행 단계:** K04 PASS 및 잠금 hash 확인  
**현재 상태:** PASS (`kamp-v2-k05-20261006-221500`)  
**목적:** 동결된 모델·threshold·정책을 KAMP test에 한 번 적용해 오경보·포착·coverage를 평가한다.

## 수행

1. 이상 라벨을 결합하기 전에 고정 후보의 test 점수를 계산하고 잠금 hash를 검증한다.
2. 동일 비교 key에서 B0/B1/B2/A1/A2 및 사전 대비 A2−B1, A2−A1, B2−B1을 산출한다.
3. TP/FP/TN/FN, precision/recall/F1, 정상 창 FPR, 이상 창 포착률, 구간 가중 지표, coverage, 계산시간을 분자·분모와 함께 보고한다. point adjustment는 적용하지 않는다.
4. R1~R3 정상 FPR·coverage·threshold 변동을 별도 표로 보고한다. 기본 split과 합쳐 단일 독립 시험으로 표현하지 않는다.
5. 13개 유효 이상 구간은 독립 고장 13건으로 세지 않는다. 창을 만들 수 없는 8구간과 지원 노출시간을 표기하고, 평가 최고 F1에 맞춰 모델을 바꾸지 않는다.

## 산출물

`predictions.csv`, `confusion_counts.csv`, `metrics_by_model.csv`, `metrics_by_segment.csv`, `rolling_origin_results.csv`, `paired_effects.csv`, `evaluation_report.md`, `phase_receipts/K05.json`.

## 통과 기준

- **PASS:** 잠금 준수, 지정 후보·지표·coverage 전체 보고, 제외 누락 없음.
- **HOLD:** hash·공통 평가 key·라벨 join이 불완전.
- **FAIL:** test 결과를 이용한 모델·특징·threshold 변경 또는 point adjustment.

개선은 연구 결과이지 Phase 통과 기준이 아니다. 성능이 낮아도 잠금·계산·보고가 타당하면 PASS할 수 있다.

## 실행 결과

- K04 lock hash를 검증하고 이상 라벨 결합 전에 299개 test 창의 점수를 계산했다.
- B0/B1/B2/A1/A2, 혼동행렬, F1/FPR, anomaly window capture, segment coverage, paired effects를 생성했다.
- point adjustment는 적용하지 않았고 test 결과로 모델·threshold를 변경하지 않았다.
- R1/R2/R3 보완 run `kamp-v2-k03r-20261006-220000`의 fold별 모델·validation threshold를 사용해 rolling 표를 완성했다.
- receipt: `artifacts/kamp-v2-k05-20261006-210000/phase_receipts/K05.json`

- 최종 receipt: `artifacts/kamp-v2-k05-20261006-221500/phase_receipts/K05.json`
