# P03 — E01~E04 특징·기준선·ablation

## 목적

진폭 기준선에서 시작해 시간 특징, 주파수 에너지·형태, 센서 조합의 독립 기여를 공통 평가 조건에서 비교한다.

## 시작 gate

`phase2.md`의 P02 PASS, `window_manifest.csv`, PSD 재현 보고서, 정상 검증 기반 임계값 절차가 필요하다.

## 수행

1. T: 평균·표준편차·RMS·P95·peak-to-peak·crest factor·상하부 관계·lag-1 ACF를 계산한다.
2. S_abs와 S_shape를 분리한다. 형태 특징의 분모가 작은 창은 무효 상태로 기록한다.
3. E01 robust RMS 기준선, E02 시간 특징, E03 특징군 ablation, E04 센서 ablation을 순서대로 실행한다.
4. 스케일·특징 선택·모델은 정상 train에서만 적합하고, 임계값은 정상 validation에서만 정한다.

## 산출물과 통과 기준

- `experiment_results.csv`, `window_predictions.csv`, `sensor_feature_ablation.csv`
- 같은 창·split·정상 FPR·임계값 절차에서 비교 가능해야 한다.
- H1~H4별 지지·반증·유보 및 오류 조건을 기록한다.
