# K01 — KAMP 감사 재사용과 분할 동결

**설계 기준:** [`docs/phase_design.md`](../docs/phase_design.md)  
**선행 단계:** K00 PASS  
**현재 상태:** PASS — `kamp-v2-k01-20261006-173900`  
**목적:** 기존 KAMP 감사를 원본 hash와 추적성 기준으로 확인해 v2 입력·구간·분할 manifest를 확정한다.

## 진입 조건

- `phase_k00.md`의 계약·환경·receipt가 PASS다.
- 원본은 읽기 전용으로 접근한다. 기존 EX01 전체 HOLD와 KAMP 트랙 PASS를 구분해 확인한다.

## 수행

1. 정상/이상 원본 hash·행 수·사용열·결측·비유한값·시간역전·완전중복을 기존 EX01 근거와 대조한다.
2. 정상 599구간에서 359/120/120의 시간순 split, 이상 21구간 test-only, 분할 간 구간·원시행 교집합 0을 확인한다. split의 기존 `evaluation` 명칭은 대응표 없이 묵시적으로 바꾸지 않는다.
3. 세 센서·시각·라벨이 모두 동일한 중복 1행만 파생 자료에서 제외하고, gap 0.1초 기준과 원본 순서를 재검증한다.
4. 정상 rolling-origin G1~G5 `[120,120,120,120,119]` 및 T1~T4 OOF 블록을 원본 시간 순서로 매핑한다.
5. Paderborn 파싱 실패, FineBlanking 축 정정 등 외부 이슈를 분리 기록한다. 외부 이슈 때문에 KAMP 원본 감사를 HOLD하지 않는다.

## 산출물

`input_manifest.json`, `segment_manifest.csv`, `split_manifest.csv`, `rolling_origin_manifest.csv`, `reuse_verification.json`, `audit_report.md`, `phase_receipts/K01.json`.

## 통과 기준

- **PASS:** hash와 row lineage가 확인되고 정상 359/120/120·이상 test-only 및 교집합 0이 재현됐다.
- **HOLD:** 기존 산출물 hash 누락, 불일치 원인 미해결, 시간/구간 연결 불명확.
- **FAIL:** 원본 변경, 구간 또는 창이 분할 사이에 혼입, 이상 자료를 학습/검증에 사용.

EX01의 전체 HOLD 상태를 수정하지 않으며 K01의 KAMP 전용 판정과 함께 인용한다.

## 실행 결과

- 원본 재파싱 및 SHA-256 대조 PASS: EX01/K00 manifest hash와 현재 정상·이상 CSV hash가 일치했고, 감사 전후 hash도 변하지 않았다.
- 재구성 결과 PASS: 정상 20,000행→중복 1행 제외→599구간, 이상 600행→중복 없음→21구간. 시간 역전 0건.
- EX01 KAMP segment manifest 620개 전체에서 segment ID, 시작·종료시각, 행 수, 원본 행 범위가 재구성 결과와 일치했다. KAMP split 620개 모두 같은 배정이며 정상 359/120/120, 이상 21개 test-only, 구간/원본행 중복 배정 0건이다.
- rolling manifest 1,797행(R1~R3 × 정상 599구간)과 OOF block manifest 359행(T1~T4: 90/90/90/89)을 생성했다.
- 실행기: `scripts/run_kamp_v2_k01.py`. 산출물 및 receipt: `artifacts/kamp-v2-k01-20261006-173900/`; output hash 7개 일치.
- 모델 학습·창/특징 생성·threshold·score 계산은 하지 않았다. 이상 라벨은 감사 및 고정 test split 확인에만 사용했다. EX01 전체 HOLD와 Paderborn HOLD는 유지한다.
- 다음 단계: K02 E00·특징·인과성 검증 가능.
