# P01 데이터 검증 보고서

- run ID: `p01-20260930T024625643Z`
- 판정: **PASS**
- 원본 불변: 두 `data/raw/` CSV는 읽기만 했으며 파생 결과는 `artifacts/p01-20260930T024625643Z/`에 저장했다.
- 재현 명령: `node scripts/run_p01_data_audit.mjs`

## 입력과 구간

| 항목 | 관측값 |
|---|---:|
| 정상 구간 | 599 |
| 이상 구간 | 21 |
| 정상 train/validation/evaluation | 359/120/120 |
| split 혼입 | 0 (구간 단위 배정) |

## 파일별 감사 결과

| 파일 | 행 | 완전 중복 | 시간 역전 | 중복 제거 후 0.1초 이탈 | 구간 |
|---|---:|---:|---:|---:|---:|
| `data/raw/press_data_normal.csv` | 20000 | 1 | 0 | 598 | 599 |
| `data/raw/outlier_data.csv` | 600 | 0 | 0 | 20 | 21 |

## 정밀도와 검증 필요 항목

센서 원시 문자열의 소수 자릿수 범위는 `audit_summary.json`에 기록했다. 파일별 저장 정밀도 차이는 출처 혼입 위험으로만 다루며, 잔차는 모델 입력으로 사용하지 않는다. 단위·센서 축·실제 고장 시각은 원본 CSV만으로 확정할 수 없어 검증 필요로 남긴다.

## 산출물

- `artifacts/p01-20260930T024625643Z/input_manifest.csv`
- `artifacts/p01-20260930T024625643Z/segment_manifest.csv`
- `artifacts/p01-20260930T024625643Z/split_manifest.csv`
- `artifacts/p01-20260930T024625643Z/audit_summary.json`

## 다음 Phase

P02는 `PASS`일 때만 진행한다. P02에서는 이 split과 구간만 사용하고, 공백·구간 경계를 넘는 창 또는 zero padding을 만들지 않는다.

