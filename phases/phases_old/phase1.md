# P01 — 데이터 감사와 구간·분할

## 목적

두 원본 CSV를 읽기 전용으로 감사하고, 중복 제거 후 연속 구간과 시간순 split을 만든다.

## 적용 에이전트 스킬

- `.agents/skills/data-audit/SKILL.md`
- `.agents/skills/segment-split-evaluation/SKILL.md`

## 수행 규칙

- hash·스키마·빈 첫 헤더·결측·비유한 값·완전 중복·시간 역전·0.1초 이탈·소수 정밀도를 기록한다.
- 시각·세 센서·상태값이 모두 같은 행만 중복으로 제거한다.
- 중복 제거 후 0.1초에서 `1e-8`초 이상 이탈하면 새 구간을 시작한다.
- 정상 구간은 시간순 train 359, validation 120, evaluation 120으로 나눈다. 이상 21개 구간은 evaluation 전용이다.

## 산출물

- `reports/data_validation.md`
- `artifacts/<run_id>/input_manifest.csv`
- `artifacts/<run_id>/segment_manifest.csv`
- `artifacts/<run_id>/split_manifest.csv`

## 완료 기준

정상 599·이상 21 구간, 정상 359/120/120 split, 구간 split 혼입 0건을 확인한다.

## 현재 상태

PASS — run ID `p01-20260930T024625643Z`. 실행기: `node scripts/run_p01_data_audit.mjs`.
