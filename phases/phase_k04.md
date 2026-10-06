# K04 — 정상 validation과 선택 잠금

**설계 기준:** [`docs/phase_design.md`](../docs/phase_design.md)  
**선행 단계:** K03 PASS 또는 새 protocol에 근거를 남긴 축소 범위  
**현재 상태:** PASS (`kamp-v2-k04-20261006-200000`)  
**목적:** 정상 validation만으로 threshold를 계산하고 후보·보조실험·평가 절차를 잠근다.

## 수행

1. 학습된 계수·scaler를 바꾸지 않고 각 모델·fold의 정상 validation 점수를 만든다.
2. 주 q=0.99와 민감도 q=0.95/0.975의 threshold를 `ceil(q*n)` 순서통계량으로 고정한다. 동률·유효점수 부족 처리, 초과 규칙 `score > threshold`, P0 주 경보와 P1 보조 경보를 기록한다.
3. B1의 유한 점수·비퇴화·coverage·threshold 산출 가능성을 확인한다. 정상 validation FPR이 가장 낮은 모델을 승자로 정하지 않는다.
4. 핵심5개, 센서·정밀도 민감도, stress, Paderborn 선택 트랙의 범위와 제외 규칙을 평가 라벨 열람 전에 동결한다.
5. split·모델·특징·scaler·threshold·경보·분석 범위 hash와 prior access/post_hoc 이력을 `selection_lock.json`에 기록한다.

## 산출물

`validation_predictions.csv`, `thresholds.json`, `reference_model_rationale.md`, `selection_lock.json`, `phase_receipts/K04.json`.

## 통과 기준

- **PASS:** 정상 validation 출처가 확인되고 잠금 hash가 생성됐다.
- **HOLD:** 점수 퇴화, coverage 부족, B1 참조 적합성 실패 또는 임계값 산출 불가.
- **FAIL:** 이상 test 또는 test 결과로 threshold·후보·분석범위를 선택·보정.

B1 실패 시 대체 모델로 조용히 교체하지 않는다. 정상 percentile은 고장확률이 아니다.

## 실행 결과

- 정상 validation 248개 창에서 B0/B1/B2/A1/A2 점수를 생성했다.
- q=.99 주 threshold와 q=.95/.975 민감도 threshold를 잠갔다.
- `score > threshold`, P0 주 경보, P1 연속 2회 보조 경보를 고정했다.
- B1을 사전 지정 reference로 유지했으며 validation FPR 승자선정은 하지 않았다.
- 이상 test와 test 결과는 threshold·후보·범위 결정에 사용하지 않았다.
- receipt: `artifacts/kamp-v2-k04-20261006-200000/phase_receipts/K04.json`
