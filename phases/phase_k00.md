# K00 — v2 계약과 변경 이력

**설계 기준:** [`docs/phase_design.md`](../docs/phase_design.md)  
**선행 단계:** 없음  
**현재 상태:** PASS — `kamp-v2-k00-20261006-171825`  
**목적:** v2 실행 계약·후보·환경·재사용 경계를 고정한다. 이 단계에서는 학습이나 평가를 하지 않는다.

## 진입 조건

- `RULE.md`, 원 KAMP 계획, 이 문서와 프로젝트 맥락을 읽는다.
- 기존 P/EX 결과, 입력 데이터, EX01 receipt 상태에 접근할 수 있다.
- 새 protocol과 결과 경로를 사용한다. 과거 결과를 v2 실행으로 가장하지 않는다.

## 수행

1. `protocol_id=kamp-residual-v2`, 고유 run ID, 결과 폴더와 `post_hoc=true`, 사전 열람 이력을 등록한다.
2. B0/B1/B2/A1/A2, 센서 ablation과 정밀도 민감도 범위, rolling 3개, stress 12개 개입을 등록한다. 별도 승인 전 추가 후보를 만들지 않는다.
3. 입력 열, 창·gap·중복·반올림, OOF, VAR ridge, shrinkage α=0.1, IF 설정, q, threshold tie 처리, P0/P1, 지표와 결측 규칙을 기계 판독 가능한 계약에 고정한다.
4. B1 연구 참조의 의미와 FPR 최소화 승자선정을 하지 않는 이유를 기록한다. 실제 고장확률 보정은 미충족으로 명시한다.
5. `.venv-external`의 실제 Python·패키지 import와 고정 버전을 확인한다. 기존 P/EX 실행기가 v2를 구현한다고 가정하지 않는다.
6. Paderborn 실행 의도·예산을 등록한다. KAMP 결과 방향에 따라 실행 여부를 정하지 않는다. 미확정 사용조건이나 파싱 문제는 게이트 HOLD로 표시한다.

## 산출물

`protocol_v2.json`, `candidate_registry.csv`, `change_log.md`, `reuse_plan.json`, `environment.json`, `rubric_evidence_plan.csv`, `phase_receipts/K00.json`.

## 통과 기준

- **PASS:** 후보·입력·수식·분할·임계값·보조실험·환경·재사용·이력이 구체화되고 hash/receipt가 생성됐다.
- **HOLD:** 계약 충돌, 불명확한 파라미터, 환경 import 미확인, 외부 목적/라이선스 미확인.
- **FAIL:** test 또는 이상 라벨로 사전 후보·threshold를 선택하거나 과거 PASS를 복사했다.

## 실행 결과

- **KAMP 계약/환경:** PASS. Python 3.12.10과 `requirements-external.lock.txt`의 7개 패키지 버전을 실제 import로 확인했다.
- **선택 Paderborn 하위 트랙:** HOLD. CC BY-NC 4.0의 비상업 조건과 별개로 대회 제출물에서의 사용 목적 확인, 파싱 실패 MAT의 사전 처리 계약이 남아 있다. 이 HOLD는 KAMP K01 진행을 막지 않는다.
- **산출물:** `artifacts/kamp-v2-k00-20261006-171825/` 아래 protocol, candidate registry, change log, reuse plan, environment, rubric evidence plan 및 `phase_receipts/K00.json`.
- **실행 경계:** 학습·점수 계산·threshold 산출은 하지 않았다. 최초 산출물 확정 명령은 PowerShell/.NET의 미지원 SHA-256 변환 메서드에서 멈췄고, 호환 메서드로 receipt를 완성했다. receipt에 해당 기록을 포함했다.
- **다음 단계:** KAMP 트랙 K01 감사·분할 재사용 검증 가능. Paderborn은 별도 HOLD 유지.

**금지:** 모델 적합·성능 비교·이상 라벨 열람을 수행 완료로 기록하는 것.
