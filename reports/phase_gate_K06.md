# K06 phase gate

판정: **PASS** (Paderborn 선택 하위 트랙은 명시적 HOLD)  
대상: K06 오류·강건성 및 선택 외부 재현  
run: `kamp-v2-k06-20261006-230000`  

완료된 확인:

- K05 PASS 및 K04 lock 확인
- base FP/FN 17건 전체 창 key·점수·threshold·원본행 추적
- 정상 train q25/q75 조건 경계와 condition error 표 생성
- 정상 test 57개 eligible 구간, 12개 stress 조건, B1/A1/A2, 총 2,052개 stress row
- stress에 라벨·재적합·threshold 변경 미사용
- Paderborn track는 사용 목적/parser gate 미해결로 external gate HOLD 유지; KAMP PASS를 차단하지 않음

보류 사유:

- sensor-ablation용 pre-locked fit/threshold artifact 없음
- original-precision용 pre-locked fit/threshold artifact 없음

보완 K03/K04 run `kamp-v2-k03s-20261006-231500` / `kamp-v2-k04s-20261006-233000`에서 fit과 validation-only threshold를 고정했다. K06 run `kamp-v2-k06-20261006-234500`은 동일 K04/K05 test lock으로 8개 ablation과 B1/A2 original-precision을 모두 평가했고, test 성능으로 variant를 선택하지 않았다. K06 receipt에는 입력·출력 hash와 Paderborn HOLD rationale가 포함된다.
