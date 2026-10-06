# KAMP 잔차 실험 Phase 실행 문서

이 폴더는 [`docs/phase_design.md`](../docs/phase_design.md)의 `kamp-residual-v2` 실행 절차를 담는다. K00~K07은 새 KAMP 중심 실험의 ID다. 과거 P00~P05는 [`phases_old/`](phases_old/)에 보존하고, 외부 중심 EX00~EX07의 이력은 별도 문서·산출물로 유지한다. 서로의 PASS 상태나 산출물을 자동 승계하지 않는다.

## 순서와 상태

| 순서 | 단계 | 문서 | 상태 |
|---|---|---|---|
| 1 | K00 계약·환경 | [phase_k00.md](phase_k00.md) | PASS (Paderborn subtrack HOLD) |
| 2 | K01 KAMP 감사·분할 | [phase_k01.md](phase_k01.md) | PASS (KAMP 전용) |
| 3 | K02 창·특징·인과성 | [phase_k02.md](phase_k02.md) | PASS |
| 4 | K03 학습·OOF | [phase_k03.md](phase_k03.md) | PASS |
| 5 | K04 정상 검증·잠금 | [phase_k04.md](phase_k04.md) | PASS |
| 6 | K05 동결 평가 | [phase_k05.md](phase_k05.md) | PASS |
| 7 | K06 오류·강건성·선택 외부 | [phase_k06.md](phase_k06.md) | PASS (Paderborn subtrack HOLD) |
| 8 | K07 최종 보고·재현 | [phase_k07.md](phase_k07.md) | PASS (Paderborn subtrack HOLD) |

직전 단계가 PASS일 때만 다음 필수 KAMP 단계를 시작한다. HOLD는 원인을 해소하고 기록할 때까지 대기, FAIL은 계약 위반 또는 무효 실행, SKIP은 사전 등록한 선택 트랙에만 사용한다. 점수가 좋거나 나쁘다는 이유로 단계 상태를 바꾸지 않는다. 상태와 실제 실행 근거는 이 표와 단계별 문서·receipt에 함께 기록한다.

## 공통 실행 규칙

- 상위 계약은 `RULE.md`, 기존 KAMP 계획, [`docs/phase_design.md`](../docs/phase_design.md) 순으로 확인한다. 후속 K 문서는 설계의 세부 실행 안내다.
- 결과 경로는 `artifacts/kamp-v2-<timestamp>/`로 만들고 `protocol_id=kamp-residual-v2`와 고유 run ID를 기록한다. 원본은 읽기 전용이다.
- 기존 `P00~P05`, `EX00~EX07` 결과를 참조할 때 파일·hash·재사용 범위를 적는다. K 단계의 산출물로 바꾸어 부르거나 PASS를 복사하지 않는다.
- 각 단계 시작·완료 시 receipt를 만들고 입력/출력·코드·환경 hash, 명령, 시간, 상태, 제외·실패 이유를 남긴다. 실험은 자동 실행되지 않는다.
- 이상 라벨은 고정 test의 사후 평가에만 쓴다. 특징 입력은 허용된 세 센서뿐이며 시간 정보는 정렬·경계·종료시각에만 쓴다.
- 모델 비교·임계값·평가·외부 선택의 구체 계약은 `docs/phase_design.md`가 기준이다. 불일치가 발견되면 실행 전에 HOLD로 남기고 설계 변경을 기록한다.

## 선행 산출물 현황

K00은 `kamp-v2-k00-20261006-171825`, K01은 `kamp-v2-k01-20261006-173900`, K02는 `kamp-v2-k02-20261006-180000`, K03은 `kamp-v2-k03-20261006-190000` 및 rolling 보완 `kamp-v2-k03r-20261006-220000`, K04는 `kamp-v2-k04-20261006-200000`, K05는 `kamp-v2-k05-20261006-221500`에서 각각 PASS다. 보완 K03/K04 sensitivity는 각각 `kamp-v2-k03s-20261006-231500`, `kamp-v2-k04s-20261006-233000`, K06 재검증은 `kamp-v2-k06-20261006-234500`, K07 보고·재현은 `kamp-v2-k07-20261007-000000`에서 PASS다. Paderborn 선택 트랙은 사용 목적/파싱 게이트 HOLD이며 필수 KAMP 진행과 분리한다. EX01 전체 상태는 HOLD이며 KAMP 감사 트랙은 K01에서 원본 hash·분할 재확인 후 v2 lineage로 연결됐다. 기존 P02~P05 결과는 이력·진단용이며 v2의 모델·threshold·평가를 대체하지 않는다.
