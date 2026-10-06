# P01 Phase gate

판정: 진행 가능

- 대상: P01 — 데이터 감사·구간·분할 생성
- 확인 근거: `configs/experiment_contract.yaml`, `reports/data_validation.md`, `artifacts/p01-20260930T024625643Z/`
- 통과 조건: 원본 hash·스키마·중복·시간·정밀도 감사, 정상 599·이상 21 구간, 정상 359/120/120 시간순 split, split 혼입 0건을 확인했다.
- 보류 또는 위험: 센서 단위·축, 실제 고장 시각은 원본 CSV만으로 검증할 수 없다.
- 다음 행동: P02에서 고정 split과 구간 안에서만 20점 PSD 창을 생성한다.
