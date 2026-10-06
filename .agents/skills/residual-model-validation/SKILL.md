---
name: residual-model-validation
description: 외부 검증 설계의 M0~M4, 차분 대조군 및 Z-P·F-P·P-P를 공통 대상으로 비교하고 잔차의 추가 가치를 평가할 때 사용한다. 상태 추정 구조 설계는 state-estimation-design으로 구분한다.
---

# 잔차 모델 비교

공통 계약 `.agents/context/external-state-validation.md`와 외부 설계의 대상 실험을
읽고 고정 split/config를 확인한다. 설계·실행·결과 검토 중 요청 모드를 기록한다.

## 비교에서 지킬 것

- 주 비교 M4-M0를 유지하고 M0+D로 차분/차원 증가와 VAR 학습 효과를 분리한다.
  예측 MAE/MSE 개선을 이상탐지 개선으로 대체하지 않는다.
- 교차 적합은 원시 그룹 단위다. 내부 scaler·예측기를 내부 train에서 다시 적합하고
  원단위 잔차를 저장한다. OOF/full-train 잔차의 bias·분산 차이와 two-stage
  민감도를 기록한다. 잔차 학습 중 평가 자료로 분산 하한을 정하지 않는다.
- 그룹 가중과 shrinkage 정의, ridge 목적함수, 절편 벌점, threshold 분위수 구현을
  config에 연결한다. 후보별 실제 test FPR이 다르면 동일 FPR이라고 부르지 않는다.
- 상태 추정 후보는 같은 split·표현·종료시각·점수화·threshold·경보 절차에 맞춘
  추가 후보로 비교한다. 혁신 자체 점수와 창 특징 점수가 다르면 별도 비교 표다.
- 집계 블록/창 정책 차이, 추가 RPM·온도·압력, coverage 차이를 결과에 공개한다.
  Z-P의 부호를 지우기 전 directional ablation을 남기며 회로 불명확한 식은 계산하지 않는다.
- 그룹 효과·fold/조건 전체 표를 우선한다. 반복 fold·창을 독립 사건으로 세지 않는다.
  소수 개체 bootstrap은 고정 예측 조건의 탐색적 구간이며 확인적 비열등성 근거가 아니다.

## 산출물과 판단

실행은 공통 계약의 run artifact와 `ablation.csv`, `condition_errors.csv`,
`bootstrap_summary.csv`를 남긴다. 검토만 수행하면
`reports/<run_id>_residual_validation.md`에 대상·분자/분모·제외·가설별
지지/유보/반증(탐색적)을 기록한다. test를 보고 바꾼 실행은 post_hoc로 분리하고
기존 결과를 덮어쓰지 않는다. F-P 마모 앵커 결과를 펌프 포착 성능으로 합치지 않는다.
