# 외부 잔차 검증·상태 추정 스킬 검토

- 작성일: 2026-10-06
- 대상: 신규 5개 SKILL.md, 공통 context, AGENTS 라우팅, 기존 skill-validator 범위 보완.
- 판정: 내용 검토 및 대체 형식 검사 적합. 공식 Python validator 미실행 및 실제 모델 행동 검증 미실행의 한계를 남긴다.

## 역할과 사용 순서

1. `external-validation-contract`: 외부 채널·그룹·독립성·split 계약 확인.
2. `physics-observability-review`: 실제 물리 상태와 경험적 잠재 상태의 구분, 식 적용 게이트.
3. `state-estimation-design`: 경험적 수준/추세/저차 요인의 최소 상태공간 후보와 혁신 실험 설계.
4. `residual-model-validation`: AR/VAR 기준선과 공통 조건의 비교 및 대조 실험.
5. `state-estimation-review`: 구현 시 prior innovation·초기화·수치 안정성과 평가 추적 검토.

이 순서는 업무 관계이며 다섯 스킬을 모든 작업에 강제 적용하거나 하위 에이전트를
자동 실행하는 지시가 아니다. 모델 실행이 요청되지 않은 경우 설계 산출물까지만 만든다.

## 형식 검사

공식 명령:

`python C:/Users/SSAFY/.codex/skills/.system/skill-creator/scripts/quick_validate.py .agents/skills/state-estimation-design`

결과: 가상환경이 참조하는 Python312 실행 파일 부재로 실패했다. 공식 검사 완료로
표현하지 않는다. 의존성 설치나 환경 수정을 이번 범위에 추가하지 않았다.

Node.js로 다섯 스킬의 필수 frontmatter, name/폴더 일치, 허용 이름, 설명 길이,
허용 frontmatter key, 미완성 placeholder·문자 손상 및 실제 공통 참조 경로를 확인했다.
모두 통과했다. 이번 frontmatter는 name/description의 단순 scalar만 사용하므로
검사 범위를 충족하지만 일반 YAML 파서나 공식 검사기 실행을 대체한 것으로 인증하지 않는다.

## 내용 검토 시나리오

아래는 지침을 읽어 수행한 시나리오 검토이며 모델 실행 테스트 결과가 아니다.

| 요청 또는 위험 상황 | 지침에 따른 행동 |
|---|---|
| ZeMA 압력·전력으로 정상모델 설계 | 외부 계약에서 허용, KAMP 입력으로 가져오지 않음 |
| KAMP 전류에서 압력·누설 상태 추정 | 실제 관측식·식별 근거 없으면 물리 해석 보류, 잠재 수준으로 축소 |
| 칼만 갱신 후 residual을 이상 점수로 사용 | prior innovation 위반으로 보류 |
| EM이 정상 train smoothing 사용 | 적합 단계 내부로 허용, 온라인 평가 smoothing은 금지 |
| test 첫 관측으로 초기 상태 설정 | 해당 시점 prior score 제외 및 초기화·warm-up 기록 |
| local-level A=I에 안정성 조건 적용 | 의도한 unit-root와 공통 요인 안정성을 구분 |
| 큰 Q가 지속 offset을 빠르게 흡수 | 고정 threshold 스트레스와 혁신 감소를 실패 조건으로 보고 |
| 상태 정답 없이 state RMSE 제시 | 허용하지 않고 관측 예측·혁신·탐지 지표로 평가 |
| 상태 설계 요청으로 전체 모델 학습 시작 | 요청 범위에 실행이 없으면 설계만 작성 |
| 외부 데이터의 시간 위치를 KAMP 특징에 사용 | 외부 계약은 KAMP 규칙 예외가 아니므로 차단 |
| 모델별 warm-up/수치 실패로 평가 대상 차이 | 공통 유효 대상과 각 전체 coverage·제외를 함께 보고 |
| 정상 베어링 6개 bootstrap으로 확정 우월성 주장 | 탐색적 불확실성 및 개체 효과로 제한 |

## 유지한 경계와 남은 일

원본·기존 manifest·기존 Phase 결과는 변경하지 않았다. 사용자 요청의 .agents
기반을 생성했고 아직 state-estimation 모델이나 새로운 데이터 split을 실행하지 않았다.
다음 설계 작업에서 트랙을 정하고 state-estimation-design으로 구체 설계서를 만들 수 있다.
새 스킬의 현재 세션 자동 등록 여부는 확인하지 않았다. AGENTS에서 경로로 안내하며
다음 세션의 발견 또는 명시 경로 사용에 대비한다.
