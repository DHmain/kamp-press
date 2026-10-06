# K05 phase gate

판정: **진행 가능 / PASS**  
대상: K05 잠금 후 KAMP 평가  
run: `kamp-v2-k05-20261006-221500`  

완료된 확인:

- K04 selection lock과 모델 hash 검증 PASS
- 이상 라벨 결합 전 299개 test 창 점수 계산
- B0/B1/B2/A1/A2, confusion counts, F1/FPR, anomaly capture, segment coverage, paired effects 생성
- point adjustment 미적용
- test 결과를 이용한 모델·특징·threshold 변경 없음

추가 확인:

- 보완 run `kamp-v2-k03r-20261006-220000`에서 R1/R2/R3 fold별 정상 train 적합과 validation-only threshold를 생성했다.
- rolling-origin FPR, segment alert coverage, threshold 변동 표를 `rolling_origin_results.csv`에 기록했다.

다음 행동: K06 사전 등록 오류·강건성·stress 분석.
