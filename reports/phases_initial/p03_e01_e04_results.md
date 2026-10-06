# P03 E01--E04 실행 결과

- run ID: `p03-20260930T030258325Z`
- P01/P02 입력 run: `p01-20260930T024625643Z`, `p02-20260930T024739036Z`
- 판정: **PASS**
- 공통 조건: 20점 causal trailing window, hop 10, 10 Hz, 6자리 반올림, 정상 train 적합, 정상 validation 5% FPR 임계값, evaluation 전용 보고

| 실험 | 모델 | 정상 평가 FPR | 이상 창 경보율 | 이상 구간 coverage |
|---|---|---:|---:|---:|
| E01 | rms_bidirectional | 0.1103 | 0.6944 | 0.9231 |
| E01 | rms_rise | 0.0152 | 0.6944 | 0.9231 |
| E01 | rms_fall | 0.2928 | 0.0278 | 0.0769 |
| E02 | time_robust | 0.5437 | 1.0000 | 1.0000 |
| E03 | absolute_spectral_robust | 0.0000 | 0.5278 | 0.8462 |
| E03 | shape_spectral_robust | 0.0989 | 1.0000 | 1.0000 |
| E03 | combined_robust | 0.1141 | 1.0000 | 1.0000 |
| E04 | sensor_upper | 0.1749 | 1.0000 | 1.0000 |
| E04 | sensor_lower | 0.1103 | 1.0000 | 1.0000 |
| E04 | sensor_current | 0.0114 | 1.0000 | 1.0000 |
| E04 | sensor_upper_lower | 0.1141 | 1.0000 | 1.0000 |
| E04 | sensor_upper_current | 0.1711 | 1.0000 | 1.0000 |
| E04 | sensor_lower_current | 0.1217 | 1.0000 | 1.0000 |
| E04 | sensor_all | 0.1141 | 1.0000 | 1.0000 |

## 통제와 해석 경계

- 모델 feature에는 세 센서 파생량만 사용했다. label, Equipment_state, 파일명, 행 번호, 구간 ID, 시간 위치는 feature 또는 임계값 결정에 사용하지 않았다.
- source row·segment ID는 window 경계 검증과 평가 집계·추적에만 사용했다.
- 임계값은 각 후보별 정상 validation score의 95% empirical quantile로 고정했다. 이상 창은 최종 evaluation 보고에만 사용했다.
- coverage는 21개 구간을 독립 고장 사건으로 해석하지 않는다. 실제 고장 시각·원인·선행시간·현장 일반화는 이 자료만으로 평가하지 않는다.

산출물: `artifacts/p03-20260930T030258325Z/experiment_results.csv`, `window_predictions.csv`, `sensor_feature_ablation.csv`, `alarm_episodes.csv`.
