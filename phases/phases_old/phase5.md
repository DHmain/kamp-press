# P05 — E08~E09 강건성·오류·최종 보고

## 목적

출처 정밀도 민감도와 실패 조건을 분리해 평가하고 재현 가능한 최종 보고서를 만든다.

## 시작 gate

P03 실행 manifest와 점수·경보·원본 행 추적이 필요하다. P04는 선택이므로 미실행 사유가 있으면 생략할 수 있다.

## 수행

1. E08: 6자리 통일, 정규화, 스케일·오프셋·극성 변경을 별도 민감도 run으로 기록한다.
2. E09: 사전 고정 규칙으로 FP 상위 5, FN RMS 극값, 정상·이상 무작위 사례를 추적한다.
3. RMS·전류·저주파·상하부 관계·구간 길이·정상 모드별 오류표를 만든다.
4. `experiment-reporting`과 `experiment-evaluation` 스킬로 최종 보고서와 제한사항을 작성한다.

## 산출물과 통과 기준

`failure_condition_table.csv`, `robustness_results.csv`, `alarm_episodes.csv`, 최종 보고서와 모든 manifest를 제출한다. 실제 고장 원인·독립 고장 건수·선행시간을 과장하지 않는다.
