# EX Phase 준비 실행 및 재점검 결과

작성일: 2026-10-06. **EX00 PASS / EX01 착수 가능 / EX02~EX07 선행 단계 대기.**
모델 학습·이상 점수 계산·평가 잠금·성능 실험은 실행하지 않았다.

최종 기계 판정: `artifacts/extres-prep-20261006-ex00/readiness.json`.
`external_readiness.py`로 동결 입력/출력/source hash, 신규 아카이브 hash,
그룹 분할 교집합 0 및 정상 전용 train/validation을 독립 확인했다.

## 1. 해결한 항목

| 준비 항목 | 실제 결과 | 근거 |
|---|---|---|
| Python 실행 | 호스트 Python 3.12.10 실행 확인. 기존 실패는 제한 샌드박스 접근 문제 | environment.json |
| 격리 환경 | 기존 `.venv` 보존, `.venv-external` 생성 | requirements-external.lock.txt |
| 수치·MAT 의존성 | numpy2.2.6/scipy1.15.3/scikit-learn1.6.1 등 고정 설치·import 확인 | environment.json |
| RAR 읽기 | Windows System32 tar로 목록과 정상 MAT 메모리 읽기 성공 | normal_mat_smoke.json |
| EX00 계약 | 후보 10개, 적합/선정 범위·정확한 점수식·S0 시작값·수치 허용오차·보조 예산 등록 | protocol.json, candidate_registry.csv |
| 선정 동률 | 최소값에 고정된 동률 집합을 단계별 생성하여 비교 순서 의존 제거 | contract_checks.json |
| 데이터 누락 | 공식 목록에 존재하는 KA08.rar만 새로 다운로드 | ex01_preparation-v2/preparation_status.json |
| Paderborn 목록 | 정상6/손상26 아카이브, 4조건×20기록, 총2,560 MAT 목록 확인 | paderborn_record_inventory.csv |
| 분할 준비 | 개체 교집합 없는 P1/P2 계획 및 상태 조합 균형 ZeMA 계획 생성 | *_split_plan.csv, zema_balance.json |

누락 파일의 출처는 [Paderborn 공식 아카이브](https://groups.uni-paderborn.de/kat/BearingDataCenter/)다. 기존 원본은 수정하지 않고 신규 KA08만 추가했다. 공식 설명의 정상6/손상26은 [데이터 설명](https://mb.uni-paderborn.de/en/kat/research/bearing-datacenter/data-sets-and-download)과 대조했다. 다운로드 성공과 내부 목록 확인은 모든 기록의 센서 무결성 통과를 뜻하지 않는다.

## 2. 고정한 구현 계약

`artifacts/extres-prep-20261006-ex00/`를 EX00 run으로 사용한다.
기준선 포함 10개 후보: ROBUST, M0~M4, M0+D, S0-R/C/N. S1/S2·물리 확장·lag/ridge/집계 grid는 첫 실행에서 비활성화하고 이유를 등록했다. q·연속 경보·센서 ablation·gain/offset 스트레스는 활성이다. 물리 트랙은 확인된 메타데이터와 별도 사전 계약이 생기기 전 채택하지 않는다.

ROBUST는 정상 train의 그룹 가중 median/MAD로 표준화한 M0 특징의 최대 절댓값이다. 공통 거리 탐지기의 공분산 shrinkage α는 정상 train 내부 그룹 OOF NLL로 제한 grid에서 정하며 validation/test로 재적합하지 않는다. S0 시작 Q/R은 (0.01,1)/(0.1,1)/(1,1)로 고정한다. 0.1 pp FPR 동률은 각 단계의 전체 최솟값에 대한 집합으로 판단하며 순차적 pairwise 동률 사슬을 사용하지 않는다.

KAMP 기존 계획·기존 창 분위수 기준선은 보존한다. 사용자 요청의 새로운 외부 프로토콜과 그룹 가중 분석은 별도 run/방법으로 기록한다. RULE의 외부 데이터 허용 조항에 따라 외부 센서 whitelist를 명시했으며 KAMP 입력은 세 센서로 유지한다. 시간 위치·파일·라벨은 특징 입력에 쓰지 않는다.

EX00 초기 아카이브 inventory는 다운로드 전 31개인 동결 이력이다. 신규 KA08의 출처/hash와 현재32개 확인은 `ex01_preparation-v2/preparation_status.json`에 별도로 연결했다. 초기 receipt를 덮어쓰지 않았다. 첫 분할 준비의 NumPy int64 JSON 저장 오류는 기존 실패 경로를 보존하고 v2에서 수정·재검증했다.

## 3. 검증한 범위와 남은 조건

계약 검사는 가중 분위수, 그룹 내 반복 불변성, 모델 선정 순서 불변성, 수동 scalar prior NIS/Joseph 계산, EX00 출력 hash 및 입력 범위를 확인했다. 이는 실제 상태 추정기 구현의 미래 정보 불변성이나 E00 통과를 대신하지 않는다.

정상 MAT 예제에서 전류2/진동1이 같은 길이이며 유한값임을 확인했다. 기록마다 표본 개수가 다르고 시간축은 HostService 등 실제 raster를 제공하며 단위 필드는 비어 있다. EX01에서 전체 기록의 센서–시간축 매핑·단조성·간격·동기화를 확인해야 한다. 64kHz/4초를 가정하여 고정6400점 블록으로 자르지 말고 확인된 시간축 기준 집계로 구현해야 한다.

EX01 남은 필수 작업은 KAMP 감사·새 split 추적, 외부 전체 센서 무결성·시간축 확인, sensor_physics_manifest 및 최종 split_manifest 동결이다. 현재 생성한 외부 split_plan은 이 검증 후 승격할 준비 파일이며 EX01 PASS receipt가 아니다. 세션 확인 불가·ZeMA 펌프 기준 정상·F 희소 앵커의 한계도 유지한다.

EX02는 실제 특징·경계·미래 변경 불변성·PSD 재현, EX03은 정상 학습 파이프라인 구현·검증이 필요하다. 전체 학습→평가 자동 파이프라인이 준비 완료됐다고 주장하지 않는다. **다음 착수 대상은 EX01이다.**

## 4. 재현 명령

호스트 Python 접근이 허용되는 PowerShell 환경에서 실행한다. 새 EX00 실행은 기존 run과 다른 ID를 사용한다.

```powershell
uv venv .venv-external --python 3.12.10
uv pip install --python .venv-external/Scripts/python.exe -r requirements-external.lock.txt
& .venv-external/Scripts/python.exe scripts/external_prepare.py --run-id extres-prep-NEW-ID
& .venv-external/Scripts/python.exe scripts/external_contract_checks.py artifacts/extres-prep-NEW-ID
& .venv-external/Scripts/python.exe scripts/external_split_plan.py artifacts/extres-prep-NEW-ID
```

기존 `.venv-external` 환경을 재현하려면 첫 줄을 생략한다. 검증 과정은 데이터/모델 학습을 실행하지 않는다. 이후 각 EX Phase의 선행 receipt를 확인하고 진행한다.
