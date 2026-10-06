# K04 phase gate

판정: **진행 가능 / PASS**  
대상: K04 정상 validation과 선택 잠금  
run: `kamp-v2-k04-20261006-200000`  

확인 근거:

- K03 receipt PASS 및 모델 hash 연결
- 정상 validation 248개 창만 사용
- B0/B1/B2/A1/A2 전부 유한·비퇴화 점수
- q=.99 primary와 q=.95/.975 sensitivity threshold 생성
- `score > threshold`, P0/P1 정책 잠금
- B1 reference 사전 지정 유지; validation FPR 승자선정 없음
- 이상 test·test 결과·라벨은 threshold 및 범위 결정에 사용하지 않음

보류/위험: 정상 percentile은 고장확률이 아니다. K05에서만 잠금 hash를 확인하고 고정 test 평가를 수행한다. Paderborn 선택 트랙 HOLD는 K05를 차단하지 않는다.

다음 행동: K05 잠금 준수 확인 후 고정 KAMP test 평가.
