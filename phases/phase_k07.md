# K07 — 최종 보고·재현·활용안

**설계 기준:** [`docs/phase_design.md`](../docs/phase_design.md)  
**선행 단계:** K06 PASS. 선택 외부 트랙은 PASS/HOLD/SKIP 사유가 기록되어야 한다.  
**현재 상태:** PASS (`kamp-v2-k07-20261007-000000`; Paderborn subtrack HOLD)  
**목적:** 연구 결과·한계·재현 명령과 서면 평가 증거를 묶어 실제 사용 범위를 제안한다.

## 수행

1. RULE 평가 항목별 증거를 데이터 이해15, 모델 개발40, 영향/오류15, 현장 활용10, 창의성10, 재현10으로 연결한다. 실제 고장확률 요구는 미충족이라고 쓴다.
2. B1 사전 연구 참조와 test 성능 비교·사후 제안을 구분한다. 기존 q=0.95 이력과 신규 q=0.99 결과를 한 표의 동등 조건으로 제시하지 않는다.
3. 원본 hash·재사용 감사부터 창 생성, fit, 잠금, 추론, 보고까지 실제 자동 실행 명령을 제공하고 같은 환경에서 재현한다. 실행하지 않은 명령·테스트를 완료로 표시하지 않는다.
4. artifact index에 각 receipt와 입력/출력/code/environment hash, split·fit 범위, 실패·제외를 연결한다.
5. 사용안은 공백 표시, 경보 근거, 점검 우선순위와 작업자 확인에 한정한다. 원인 확정·현장 고장률·자동 제어·정비 시점 추천은 근거 범위 밖으로 표시한다.

## 산출물

`final_report.md`, `rubric_evidence.csv`, `reproducibility_report.md`, `field_use_proposal.md`, `artifact_index.csv`, `phase_receipts/K07.json`.

## 실행 결과

K06 PASS receipt와 K00~K06 receipt chain을 검증하고, 37개 산출물의 SHA-256 artifact index, 최종 보고서, rubric evidence, 재현성 보고서와 field-use proposal을 생성했다. K07은 모델 적합이나 threshold tuning을 수행하지 않았으며, Paderborn HOLD를 명시적 제한으로 보존했다.

receipt: `artifacts/kamp-v2-k07-20261007-000000/phase_receipts/K07.json`

## 통과 기준

- **PASS:** 결과와 반증, 한계, 평가 증거, 실패 기록, 실제 재현이 연결된다.
- **HOLD:** 자동 재현 미완료, 출처/hash 누락, 결과와 주장 범위 불일치.
- **FAIL:** 실제 검증 없이 고장확률·원인·독립 고장 건수·선행시간·현장 성능을 단정.

잔차가 개선되지 않았더라도 정직하고 재현 가능한 결론이면 보고 Phase는 완료할 수 있다.
