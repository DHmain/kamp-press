---
name: state-estimation-review
description: 상태공간·칼만필터 구현의 관측 전 혁신, 경계 초기화, 잡음 추정 출처, 수치 안정성과 탐지 평가를 검토할 때 사용한다. 모델 설계만 요청된 경우 수치 통과를 추정하지 않는다.
---

# 상태 추정 구현과 결과 검토

공통 계약 `.agents/context/external-state-validation.md`, 모델 설계/config,
실제 코드·manifest·상태 trace를 읽는다. 부족한 근거를 표시하고 검토 수준을
설계/구현/실행으로 구분한다. 검토 요청만으로 전체 학습을 재실행하지 않는다.

## 인과성과 누수

- predict → 혁신/점수 → update 순서인지 확인한다. 현재 관측이 predicted state나
  S에 사후로 들어가지 않아야 한다. filtered residual을 innovation으로 저장하면 차단한다.
- smoother는 오프라인 상태 해석에만 사용한다. EM 학습 내부 smoothing은 정상 train
  전용 적합으로 허용하지만 validation/test의 smoothed state를 온라인 예측에 넣지 않는다.
- 미래 test 표본을 변경해도 이전 score/filtered state가 유지되는지 검증한다.
  임계값 계산 경로는 별도이며 학습을 다시 실행해 이 검사를 흐리지 않는다.
- raw 구간/파일/사이클 경계 reset을 확인한다. 이전 기록 끝 상태가 다음 기록에
  전달되면 명시적 실제 연속성 근거가 없는 한 차단한다.
- A/C/Q/R, input scaler, 초기 분포, variance floor와 threshold의 적합 출처를 추적한다.
  test 첫 관측 초기화·warm-up 제외를 명시하고 같은 관측을 예측 검증에 재사용하지 않는다.

## 수치와 해석

S의 대칭·양정치, P/Q/R의 PSD, solve/Cholesky 실패와 조건수를 검사한다. posterior
P는 Joseph form 또는 square-root 같은 안정적 방법을 사용하거나 동등한 안정성 근거를
보여준다. 허용오차는 config에 고정하며 실패한 표본은 무효로 기록한다.
평가 실패를 숨기기 위해 jitter를 올리거나 P를 임의 clipping하지 않는다. train에서
정한 regularization과 test-time 수치 fallback을 구분한다.

손계산 가능한 작은 시퀀스의 predict/update 대조, 경계 reset 대조, 미래 변경 불변성,
현재 관측 반영 순서 검사는 구현 시 의미 있는 최소 검증이다. 동일 함수 결과를 복사한
assert로 대신하지 않는다. 차원/비유한값 검증도 확인한다.

혁신 bias/ACF·채널 scale·예측 MAE/MSE, Q/R 민감도와 초기화 의존성을 정상 자료에서
보고한다. 백색성·정규성이 부족하면 모형 오차 한계로 남기고 test를 보며 재적합하지 않는다.
state 정답이 없으면 state 정확도나 실제 압력·누설 인과를 주장하지 않는다.

## 평가와 판정

공통 대상 FPR·포착·그룹 효과와 후보별 coverage/warm-up/실패 표본을 보고한다.
native NIS와 공통 잔차-feature 거리 비교를 분리한다. 지속 이상 흡수와 짧은 기록의
초기화 영향을 실패 조건으로 남긴다. 후행 상태 추정을 조기 탐지 시각으로 사용하지 않는다.

`reports/<run_id>_state_estimation_review.md`에 검토 수준, 적합 출처, 인과성·수치
검증 명령/결과, 분모·제외, 해석 한계와 통과/조건부 통과/보류를 기록한다.
미래 누수·test 계수 적합·경계 혼입은 보류, 수치 검사를 실행하지 않은 설계는 설계
수준의 조건부 판정만 가능하다. 성능 이득 없음과 구현 실패는 다른 판정이다.
