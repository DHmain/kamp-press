# 외부 검증과 상태 추정의 공통 계약

## 실행 문서와 현재 상태

2026-10-06 개정 설계: `reports/external_residual_model_validation_design.md`.
실행 순서는 `phases/README.md`와 EX00~EX07(`phases/phase0.md`~`phase7.md`)이다.
기존 P00~P05 및 `phases/phases_old/`의 완료를 새 통과로 승계하지 않는다.
현재 EX00은 `artifacts/extres-prep-20261006-ex00/phase_receipts/EX00.json` 근거로 PASS이며
EX01은 `extres-ex01-20261006-audit-v2`에서 실행 완료·HOLD, EX02~EX07은 NOT_STARTED다.
KAMP PASS, ZeMA 경험적 범위 PASS, Paderborn MAT1개 파싱 HOLD, F SKIP를 구분한다.
F 축 해석은 `reports/external_ex01_audit_erratum.md`로 정정했다.
전체 재검토 `reports/experiment_design_reassessment_20261006.md`의 KAMP 중심 v2는 권고안이며
기존 EX00 잠금을 변경하지 않는다. 준비 이력은 `reports/external_phase_preparation_result.md`를 따른다.
계수·임계값·실제 모델 수치 안정성·성능은 미검증이다.
설계 요청은 실험 실행 권한으로 확대하지 않는다.

EX00 계약 → EX01 감사·분할 → EX02 E00 재현 → EX03 정상 학습 →
EX04 정상 검증·동결 → EX05 잠금 평가 → EX06 사전 등록 보조·오류 분석 → EX07 보고.
각 산출물에 부모 manifest hash와 판정 근거를 연결하고 트랙별 HOLD/FAIL/SKIP를 보존한다.
평가 열람 뒤 후보·임계값·전처리를 바꾸면 새 run의 post_hoc=true로 기록한다.

주 임계값 q=0.99, P0(1회 초과), 보조 q=0.95/0.975와 연속 2회 초과를 사전 고정한다.
동일 분위수는 동일 실측 FPR이나 conformal 보장이 아니다. 확률보정으로 부르지 않는다.
시간 위치 템플릿 Z-T는 예측 대조군에서 제외한다. 사이클 위치는 오프라인 진단에만 쓴다.
마모 앵커는 후보·방향·단계·초기 기준 선택에 쓰지 않고 보조 평가에만 쓴다.

S0는 표준화 채널별 local-level(A=C=I, 대각 Q/R), S1은 사전 등록된 추세 민감도다.
Q/R과 초기분포는 정상 train 출처로 고정하고 test에서는 상태만 순방향 갱신한다.
현재 관측 반영 전 nu와 S로 NIS를 계산한다. posterior 잔차·미래 smoother는 탐지에 금지한다.
KAMP는 각 20점 창에서 reset, 첫 3점 준비 후 17개 혁신을 집계한다.
외부는 기록 경계 reset, 첫 3점 준비 후 10개 유효 혁신 집계로 잔차 비교 대상을 맞춘다.
연속 상태 유지·적응은 주 비교와 분리한 사전 등록 보조 트랙이다.
NIS 고유 점수와 공통 거리 점수는 별도 비교이며 무검증 chi-square 임계값을 쓰지 않는다.

RULE의 모델 비교에는 F1와 혼동행렬, 정상 FPR, 오류 조건 및 사전 선택 근거를 포함한다.
정상 기준 백분위는 P(fault|x)가 아니다. 실제 이상확률 요구의 미충족과 필요한 대표성 있는
보정 자료를 명시하되 현재 획득 불가 조건에서 평가 라벨을 학습에 재사용하지 않는다.

## 근거와 범위

프로젝트 루트 기준 `RULE.md`, `.agents/AGENTS.md`를 먼저 적용한다. 외부 비교의
상세 계약은 `reports/external_residual_model_validation_design.md`다. 물리 근거가
필요하면 `docs/파인블랭킹_물리정보_연구설계.md`와
`reports/external_residual_physics_integration_review.md`를 읽는다. 통계 판정은
`reports/external_residual_model_validation_literature_review.md`의 한계를 따른다.
보고서보다 상위 규칙 또는 사용자 지시가 우선하며 충돌은 대상 트랙별로 명시한다.

- 같은 KAMP 환경의 추가 데이터 획득은 불가능하다. 외부 정상 자료로 다시 학습하는
  실험은 방법 재현이며 KAMP 학습 모델의 무보정 전이가 아니다.
- KAMP는 세 센서·기존 분할을 유지한다. 외부 센서는 트랙별 계약에만 넣는다.
- 정상 train에서 모든 계수·scaler·잡음·초기화 분포를 적합하고 정상 validation에서
  후보·threshold·경보 정책을 결정한다. 이상 test는 평가 전용이다.
- 원본과 고정 manifest는 수정하지 않는다. 새로운 split은 새 ID로 관리한다.
- 계수 재학습은 사용자 요청 범위에 실행이 포함된 경우에만 한다. 설계 요청만으로
  아카이브 전체 추출·모델 학습·패키지 설치·외부 업로드를 시작하지 않는다.

## 외부 자료별 주의

| 자료 | 분리 단위 | 주의 |
|---|---|---|
| Paderborn | 베어링 ID + 사전 조건 fold | 정상 6개뿐. 반복 창/fold는 독립 개체가 아님 |
| ZeMA | 냉각기·밸브·축압기 상태 조합 및 확인된 더 큰 세션 | 누유 없음은 펌프 기준 정상. 다른 부품 정상 아님 |
| Dataverse E1~E4 | 시리즈·확인된 누락 경계 | E2/E4 주 보조분석, E1 윤활 오류/E3 누락 스트레스 |

Paderborn RAR 내부·MAT 채널, ZeMA 회로 위치, Dataverse 단계/행 매핑은 실제 감사
전에는 미확인이다. 기존 집계값을 실행마다 무검증 고정값으로 대입하지 않는다.
전력은 전류가 아니며 RMS 특징 시퀀스는 가속도 원파형이 아니다.

## 상태 추정의 의미

주 후보는 경험적 정상 수준·추세 또는 저차 공통 잠재 요인이다. 정답과 물리 관측식이
없으면 상태를 압력·RPM·누설·강성·실제 부하로 이름 붙이지 않는다. 검증 대상은
관측 예측력·혁신 점수·오경보/포착·안정성이며 숨은 상태 정확도가 아니다.

`predicted_state`는 현재 관측 전, `filtered_state`는 현재 관측 후다. 탐지 입력은
현재 관측 전 혁신이다. 미래를 쓰는 smoothed state는 오프라인 분석 전용이다.
상태 갱신과 A/C/Q/R 계수 재적합은 별개다. 온라인 계수 적응은 별도 명시 실험이다.

## 공통 산출물

설계는 `docs/` 또는 `reports/`의 명시적 경로에, 실행은
`artifacts/<run_id>/`에 기록한다. 외부 run ID는 `extres-<dataset>-<timestamp>`이며
상태 추정 비교는 config에 `track=state-estimation`과 `model_id`를 추가한다.

최소 필드:

- config: dataset, track, model_id, seed, input_columns, representation, split_id,
  window/hop, reset/warmup, fit/selection scope, threshold provenance, post_hoc.
- predictions: run_id, fold, group_id, record_id, observation_index/end_time,
  valid, exclusion_reason, score, threshold, alarm, label(평가용).
- state 추적: state_dim, predicted/filtered state, predicted_observation,
  innovation, innovation_covariance 또는 별도 배열 artifact의 row key.
- 재현: raw SHA-256, 코드·패키지 버전, 모델/전처리 설정, 실패/제외 사유.

실제 시각이 없으면 index를 쓰되 경과 초·고장 선행시간을 만들지 않는다. 미관측과
warm-up은 정상으로 채우지 않는다. 공통 유효 대상과 각 후보 전체 coverage를 모두
보고한다. 새 스킬은 공통 계약을 링크하고 상세 실험 수치를 중복 정의하지 않는다.
