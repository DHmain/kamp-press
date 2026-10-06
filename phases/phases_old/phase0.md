# P00 — 실험 계약과 작업 공간

## 목적

실험의 가설, 입력 경계, 평가 규칙, 결과 경로를 고정한다. 모델 학습이나 원본 데이터 변경은 하지 않는다.

## 필수 입력

- `RULE.md`
- `.agents/AGENTS.md`
- `.agents/context/domain.md`
- `docs/소성가공_이상조기탐지_실험계획.md`

## 수행

1. `configs/experiment_contract.yaml`에 H1~H6, E00~E09, 허용 입력 세 센서, 금지 입력, 6자리 정밀도, 0.1초 구간 규칙, 60/20/20 분할, 정상 검증 임계값 규칙을 기록한다.
2. run ID, `artifacts/<run_id>/`, `reports/`, `logs/` 경로와 `post_hoc` 표기 규칙을 고정한다.
3. 모든 결과가 분모·집계 단위·제외 사유를 남기도록 계약에 명시한다.

## 산출물

- `configs/experiment_contract.yaml`
- `reports/phase_gate_p00.md`

## 완료 기준

각 H1~H6이 하나 이상의 E00~E09와 연결되고, 금지 입력·사후 변경 규칙이 계약에 있다.

## 현재 상태

PASS — `configs/experiment_contract.yaml`이 생성돼 있다.
