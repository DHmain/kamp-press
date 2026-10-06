# K02 — E00·특징·인과성 검증

**설계 기준:** [`docs/phase_design.md`](../docs/phase_design.md)  
**선행 단계:** K01 PASS  
**현재 상태:** PASS (`kamp-v2-k02-20261006-180000`)  
**목적:** 창·특징 구현, 데이터 경계, 인과성과 PSD 재현을 학습 전 검증한다.

## 수행

1. 연속 구간 안에서만 trailing 20점/hop 10점 창을 만든다. 경보 시각은 마지막 관측시각이며 20점 명목 2초와 실제 첫-마지막 차 1.9초를 구분한다.
2. B0 비중심 RMS, M0 평균·AC RMS, A1 차분, A2 VAR(3) 잔차 특징을 수동 소표본 계산과 대조한다. A1/A2는 창 첫3점을 준비에 쓰고 t=3~19의 동일 17개 위치를 집계한다.
3. 소수 6자리 통일 규칙을 기존 코드와 반올림 경계 사례로 대조해 K00 설정과 일치시킨다. 원래 정밀도 민감도는 별도 run/산출물로 준비한다.
4. 기존 PSD 재현 검사는 E00 근거로 수행한다: 창 평균 제거, periodic Hann, nfft20, 무패딩, 단측 scaling, Parseval. PSD를 후보 특징에 추가하지 않는다.
5. 미래 관측 변경, 타 구간 추가, 라벨/ID 변경 시험에서 과거 특징·점수가 불변인지 확인한다. 스케일·회귀 입력은 해당 train에만 적합되는 경계도 점검한다.
6. stress registry에 개입 위치·채널·크기·길이와 결과 해석 한계를 등록한다.

## 산출물

`window_manifest.csv`, `feature_schema.json`, `comparison_keys.csv`, `e00_report.md`, `causality_checks.json`, `stress_registry.json`, `phase_receipts/K02.json`.

## 통과 기준

- **PASS:** 창/경계/특징/PSD 수치 검사가 재현되고 metadata·미래 누수가 없다.
- **HOLD:** 반올림 재현이나 입력 lineage가 미해결.
- **FAIL:** 미래 정보·라벨/ID 입력·경계 통과 창 또는 평가자료 fit 발견.

K02 PASS 전에 K03 학습을 시작하지 않는다.

## 실행 결과

- 유효 창 1,326개, 짧은 구간 제외 155개, 경계 교차 0개
- 최대 Parseval 오차 `4.3655745685100555e-11`
- 수동 특징·반올림·metadata 누수 검사 PASS
- 학습·threshold·test 평가는 실행하지 않음
- receipt: `artifacts/kamp-v2-k02-20261006-180000/phase_receipts/K02.json`
