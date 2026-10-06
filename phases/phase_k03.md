# K03 — 정상 train 전용 학습과 OOF

**설계 기준:** [`docs/phase_design.md`](../docs/phase_design.md)  
**선행 단계:** K02 PASS  
**현재 상태:** PASS (`kamp-v2-k03-20261006-190000`)  
**목적:** 정상 train만으로 후보를 적합하고 A2 residual detector가 학습 내 잔차에 과적합하지 않도록 OOF 산출물을 만든다.

## 수행

1. 후보 B0/B1/B2/A1/A2의 정의와 파라미터는 설계 5절을 그대로 사용한다. 결과에 맞춰 grid search를 추가하지 않는다.
2. 기본 정상 train 359구간을 시간순 T1~T4 `[90,90,90,89]`로 나눈다. T1→T2, T1+T2→T3, T1+T2+T3→T4로 VAR 예측하며 입력 scaler도 각 내부 train만 사용한다.
3. OOF 잔차 예측을 원 단위로 복원한다. B1/B2/A1/A2 detector fit 행은 T2~T4 공통 유효 창 key로 맞춘다. B0는 역사 연결 목적의 별도 학습범위를 manifest에 기록한다.
4. 최종 VAR는 train 전체로 재적합하되 OOF detector 통계는 재적합하지 않는다. OOF/최종 잔차 bias·분산 차이를 진단자료로 남긴다.
5. rolling R1~R3도 각 train 안에서 사전 정의한 시간순 4블록 절차를 사용한다. 유효 창이 부족하면 HOLD로 남긴다.
6. 기본 분할에서 B1/A2만 센서 ablation(상부·하부 진동만, 전류만, 전체)과 원정밀도 민감도 적합을 수행한다. 정밀도 변형은 전체 파이프라인 영향으로 비교하고 ablation과 교차하지 않는다.

## 산출물

`models/`, `fit_manifest.json`, `oof_predictions.csv`, `training_diagnostics.csv`, `model_failures.csv`, `phase_receipts/K03.json`.

## 통과 기준

- **PASS:** 지정 비교의 정상 train 출처·공통 OOF key·저장/재현 상태가 확인됐다.
- **HOLD:** 특정 후보 또는 fold의 표본/수치 조건 미달. 실패 후보와 영향 받는 대조를 모두 공개한다.
- **FAIL:** validation/test·이상 자료의 detector fit, 후보마다 다른 비교 표본을 사후 선택, OOF 행 누락 은폐.

정밀도와 센서 ablation은 사전 정한 범위를 초과하지 않는다.

## 실행 결과

- 정상 train 창 779개에서 B0/B1/B2/A1/A2를 적합했다.
- T2/T3/T4 블록별 선행 블록 적합으로 공통 OOF 540개/모델, 총 2,700개를 생성했다.
- 모든 모델 수치 유효성 PASS; fit failure 0건
- validation/test 및 이상 라벨은 fit에 사용하지 않았다.
- threshold·test 평가는 K04/K05로 보류했다.
- receipt: `artifacts/kamp-v2-k03-20261006-190000/phase_receipts/K03.json`
