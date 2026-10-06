# K02 phase gate

판정: **진행 가능 / PASS**  
대상: K02 창·특징·인과성 검증  
run: `kamp-v2-k02-20261006-180000`  

확인 근거:

- K01 receipt PASS 및 parent hash 연결
- 원본 두 파일 SHA-256이 K01 계약과 일치
- 유효 창 1,326개, 짧은 구간 155개 제외, 경계 교차 0개
- periodic Hann·평균 제거·nfft=20·무패딩 PSD Parseval 최대 오차 `4.3655745685100555e-11`
- B0/M0/A1/A2 수동 계산, 6자리 반올림, 지원 위치 t=3..19(17점) PASS
- feature 입력에서 label, Equipment_state, file, source row, segment ID, time position 제외
- K02에서 학습·threshold·test 평가 미실행

보류/위험: K02의 A2 toy coefficient는 계약 산술 검증용이며 production ridge VAR 적합은 K03에서 정상 train에 한정해 수행한다. Paderborn 선택 트랙 HOLD는 KAMP K03을 차단하지 않는다.

다음 행동: K03 정상 train 전용 적합과 OOF 생성.
