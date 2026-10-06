# K01 KAMP 감사 재사용·분할 검증

- 상태: PASS (KAMP 전용)
- K01 run: `kamp-v2-k01-20261006-173900`; K00 parent: `kamp-v2-k00-20261006-171825`
- 기존 EX01 run: `extres-ex01-20261006-audit-v2` (전체 `HOLD`, KAMP `PASS`)
- 원본: 정상 20000행 → 중복 1행 제외 후 599구간; 이상 600행 → 중복 0행 후 21구간.
- 정상 split: train 359, validation 120, test 120; 이상 21구간 전부 test.
- 재검증: 현재 원본 hash가 K00·EX01 입력 manifest와 일치했다. EX01 receipt 출력 hash 및 KAMP segment ID·시간·행 수·source row 범위·split assignment도 원본 재구성값과 일치했다.
- 시간: 원본 순서를 보존했고 역전 0건. 0.1초에서 절대오차 1e-8초 이상인 간격을 새 구간 경계로 처리했다. 구간과 원본 행의 분할 혼입은 0건이다.
- rolling manifest: G1~G5 크기 [120, 120, 120, 120, 119]; R1~R3 역할을 기록했다. OOF train block은 T1~T4 [90,90,90,89]로 별도 작성했다.
- 외부 이슈: EX01 전체 HOLD와 Paderborn HOLD는 유지하며 KAMP 판정과 분리했다. FineBlanking은 비활성이다.
- 범위: 원본 감사·분할 lineage만 확인했다. 창·특징·학습·threshold·평가 점수는 생성하지 않았다.

세부 hash와 검사는 `input_manifest.json`, `reuse_verification.json`, `phase_receipts/K01.json`에 있다.
