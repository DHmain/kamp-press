# K06 — 오류·강건성 및 선택 외부 재현

**설계 기준:** [`docs/phase_design.md`](../docs/phase_design.md)  
**선행 단계:** K05 PASS  
**현재 상태:** PASS (`kamp-v2-k06-20261006-234500`; Paderborn subtrack HOLD)  
**목적:** 정해둔 조건별 오류와 제한된 stress 반응을 분석하고, 등록한 경우에만 외부 방법 재현을 수행한다.

## 필수 KAMP 분석

1. 정상 시간 블록, train 분위수로 정의한 진동·전류 대리조건, 센서 ablation과 6자리/원정밀도 결과별 FP/FN을 보고한다. 시간·ID는 분석용이지 입력/선택변수가 아니다.
2. 모든 FP/FN 사례의 창 key·점수·threshold·조건·원본행을 추적한다. 정렬은 `score-threshold`와 종료시각의 사전순으로 고정한다.
3. 정밀도 비교와 stress에서 창 key·모델·threshold의 대응을 유지하고, 분모와 미관측 사유를 표시한다.

## 지속 변화 시험

- 기본 분할 B1/A1/A2, 정상 test의 원래 길이 40점 이상 구간만 사용한다.
- 개입은 인덱스20에서 시작한다. 각 채널별 step ±0.5σ, ramp +0.5σ, gain 1.05의 12개 조건을 생성한다. σ는 정상 raw train의 채널 표준편차(ddof=0)다.
- ramp는 인덱스20~29에서 선형 증가하고 이후 유지한다. gain은 해당 채널 원신호에 1.05를 곱한다. σ=0 가산조건은 무효다.
- 개입 전·첫 개입 후·마지막 유효 창을 원본 대응 창과 비교한다. 최대 관측 길이와 실제 score coverage를 보고한다. 합성 변화에 고장 F1을 부여하거나 선행시간·장기 드리프트 흡수 성능을 주장하지 않는다.

## 선택 Paderborn 트랙

K00에 사전 등록된 경우만 실행한다. 라이선스/사용조건, 파싱 실패 1건 처리 계약, 정상6개 P1 train3/validation1/test2, 손상26개 test-only, 동일 시간 지원을 확인한다. 최소 네 비교는 M0, M0+차분, M0+VAR 잔차, 고정 원파형 특징이다. 외부 자료에서 별도 적합하며 KAMP 가중치를 전이하지 않는다. 사용조건 또는 파싱 receipt가 HOLD면 외부 트랙을 HOLD/SKIP로 기록하고 KAMP 분석은 마친다.

## 산출물과 게이트

`ablation.csv`, `condition_errors.csv`, `error_case_manifest.csv`, `stress_results.csv`, `precision_sensitivity.csv`, 선택 `external_replication/`, `phase_receipts/K06.json`.

- **PASS:** 필수 오류·강건성 분석과 선택항목 실행/보류 사유가 완결됐다.
- **HOLD:** 공통 사례 추적 불가, 대상 부족 또는 외부 계약 미해결.
- **FAIL:** test로 새 후보·조건경계·threshold를 튜닝하거나 구간을 연결/padding.

## 실행 결과

- K05 PASS와 K04 lock을 확인하고 base FP/FN 17건을 모두 추적했다.
- 정상 train q25/q75 조건 경계와 condition error 표를 생성했다.
- 정상 test 57개 eligible segment에서 12개 stress 조건, B1/A1/A2를 실행해 2,052개 stress row를 생성했다.
- 보완 K03 sensitivity(`kamp-v2-k03s-20261006-231500`)에서 8개 sensor-ablation과 B1/A2 original-precision fit을 PASS로 생성했다.
- 보완 K04 sensitivity(`kamp-v2-k04s-20261006-233000`)에서 normal validation-only threshold와 P0/P1 lock을 PASS로 생성했다.
- 고정 K04/K05 test lock으로 10개 변형을 모두 평가했으며 test 성능으로 변형을 선택하지 않았다.
- Paderborn external track는 사용 목적/parser gate 미해결로 HOLD를 유지하지만 KAMP PASS를 차단하지 않는다.
- receipt: `artifacts/kamp-v2-k06-20261006-234500/phase_receipts/K06.json`
