# P02 — E00 창·PSD 재현

## 목적

고정 split과 구간 안에서만 causal 창과 PSD를 만들고 Parseval 조건을 검증한다.

## 적용 에이전트 스킬

- `.agents/skills/leakage-and-causality-review/SKILL.md`
- `.agents/skills/phase-execute-check/SKILL.md`

## 수행 규칙

- 10Hz, 20점 trailing window, hop 10점, 창별 평균 제거, periodic Hann, `nfft=20`, zero padding 없음.
- 20점 미만 구간은 제외 사유를 manifest에 남긴다.
- 공백·구간 경계 교차 창은 허용하지 않는다.
- 각 PSD의 단측 scaling과 Parseval 적분을 검증한다.

## 산출물

- `artifacts/<run_id>/window_manifest.csv`
- `artifacts/<run_id>/psd_parseval.csv`
- `reports/e00_window_psd_validation.md`

## 완료 기준

경계 교차 창 0건 및 Parseval 검증 통과.

## 현재 상태

PASS — run ID `p02-20260930T024739036Z`, 정상 1,290창·이상 36창, 최대 Parseval 절대오차 `4.3655745685100555e-11`.
