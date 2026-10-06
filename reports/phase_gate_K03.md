# K03 phase gate

판정: **진행 가능 / PASS**  
대상: K03 정상 train 전용 학습과 OOF  
run: `kamp-v2-k03-20261006-190000`  

확인 근거:

- K02 receipt PASS 및 parent hash 연결
- 정상 train 창 779개만 detector fit에 사용
- B0/B1/B2/A1/A2 5개 후보 저장
- T2/T3/T4 선행 블록 적합으로 모델별 공통 OOF 540개, 총 2,700개 생성
- 모든 진단 수치 유효, fit failure 0건
- validation/test/이상 라벨은 fit에 사용하지 않음
- threshold와 test 평가는 실행하지 않음

보류/위험: OOF는 정상 train 블록의 시간순 선행 적합을 위한 산출물이다. threshold 잠금과 고정 test 평가는 K04/K05에서 별도로 수행한다. Paderborn 선택 트랙 HOLD는 K04를 차단하지 않는다.

다음 행동: K04에서 모델을 변경하지 않고 정상 validation threshold·경보 정책 잠금.
