# 물리 잔차 모듈 확장: 증거 중심 후속 실험설계서

설계 ID: `physics-residual-extension-v1` · 작성일: 2026-10-06 KST

상태: **DESIGN_ONLY / 신규 학습·분할 생성·Phase 판정 변경 없음**. 기존 개발 test를 열람한 후 작성한 탐색적 설계다. 이 문서의 실행 절차·산출물 명세는 앞으로 구현·검증할 계약이지 실행 완료의 증거가 아니다.

## 1. 연구 책임자의 권고

경쟁력을 높일 기여는 모델 수가 아니라 **관측 가능한 이상을 빠짐없이 설명하고, 추가 센서와 물리 구조의 효과를 분리하며, 작업자가 경보의 근거와 한계를 확인하는 재현 가능한 절차**다. 다음 순서를 권고한다.

1. 기존 코드와 계약의 불일치부터 해결하는 별도 신규 run을 준비한다. 과거 결과·PASS는 보존한다.
2. KAMP의 21→13 제외 내역, 짧은 창, 동일 탐지기의 원특징/차분/잔차, 정상 rolling-origin과 구간 불확실성을 주 결과로 삼는다.
3. 외부 주 데이터는 **ZeMA 하나를 성능 열람 전에 지정**한다. 센서 경로가 검증된 경우에만 전력 수지 grey-box 잔차를 비교한다. 검증 실패 시 경험적 비교까지만 진행하고 물리 효과 주장은 보류한다.
4. KAMP에는 관측 가능한 경험적 구조만 정상 train에서 재적합한다. 외부 압력·유량이나 가중치를 현재 KAMP에 직접 전이하지 않는다.
5. 경보 공백·근거·점검 우선순위 데모와 실제 clean replay를 제출한다. 고장확률·원인·경제효과는 검증 범위 밖임을 밝힌다.

이 설계는 수상이나 점수를 예측하지 않는다. 잔차가 개선되지 않은 결과도 단순 모델 유지와 실패 조건의 증거로 제출한다.

## 2. RULE과 적용 범위

[RULE.md](../RULE.md)를 직접 대조했다. 배점은 데이터 이해 및 진단15, AI 예측 모델 개발40, 영향요인 및 오류 분석15, 현장 활용방안10, 창의성·차별성10, 코드 및 재현성10으로 합계100이다. 모델 개발 항목에는 **제조 이상 확률**, 기준선 포함 2개 이상 모델, F1 등 비교와 최종 선정 근거가 명시되어 있다. 정상-only 점수로 확률 요구를 충족했다고 쓰지 않는다.

필수 계약:

- 목적: 정상 운전변화 오경보 감소와 진폭·주파수 형태·상하부 관계·전류의 기여 검증. 실제 onset·정비 이력이 없으므로 고장 원인·부품·선행시간·현장 발생률을 주장하지 않는다.
- KAMP 입력은 `AI0_Vibration, AI1_Vibration, AI2_Current`뿐이다. 시각은 경계·순서·출력 시각용이다. 라벨·파일·행 번호·그룹·시간 위치·사후 메타데이터는 입력/특징 선택에서 차단한다.
- 원본 읽기 전용. 시각·센서·라벨이 같은 정확 중복만 제거한다. 시간 역전을 정렬로 숨기지 않는다. 0.1초 연속성 이탈에서 창·lag·경보를 reset한다. 보간·padding·구간 연결 금지.
- 기존 정상359/120/120구간 split과 rolling manifest는 재사용한다. 정상 train만 scaler/예측기/탐지기를 적합하고 정상 validation만 threshold·선택에 사용한다. 이상 라벨은 평가용이다.
- E00 및 의미 있는 구현 검사를 선행한다. 정상 검증 FPR 최저 모델이나 test F1 최고 모델을 자동 채택하지 않는다. 참조 모델을 사전 고정하고 validation은 유한성·coverage·비퇴화·threshold 산출을 확인한다.
- 외부는 별도 센서·그룹 계약이다. RULE의 공개 가능 자료·출처·활용 목적 의무를 유지한다. 외부 입력 확대가 KAMP 입력 확대 허가는 아니다.
- 신규 결과는 `artifacts/physres-<actual-UTC-timestamp>-<experiment>/`에만 저장한다. 원본·기존 receipt·lock·보고서를 덮어쓰지 않는다. code/config/environment/input/output SHA-256, parent ID, 실제 UTC/KST, seed, fit 행, 실패/제외를 기록한다.
- 이전 EDA/test 접근을 공개하고 KAMP 전 실험은 `post_hoc=true`다. 외부도 이미 라벨·EDA 접근이 있었으므로 `exploratory=true, prior_access=true`로 등록한다. 이번 설계 동결이 미열람 독립 시험을 만들어 주지 않는다.

적용 스킬: external-validation-contract(센서·그룹), physics-observability-review(식·관측), residual-model-validation(공정 비교), segment-split-evaluation(coverage·불확실성), leakage-and-causality-review(입력·시점). 스킬 적용 결과 물리 모듈에는 별도 관측 게이트를, 신규 비교에는 구현 정합성 게이트를 두었다. 기존 상태공간/Kalman 확장은 이번 최소 실행안에서 제외한다.

## 3. 기존 증거 재검토

### 3.1 확인 자료와 증거 우선순위

RULE, `.agents/AGENTS.md`, domain/external-state-validation context, `docs/phase_design.md`, `docs/final_experiment_report.md`, 원 KAMP 계획, 파인블랭킹 물리정보 연구설계, 외부 설계·문헌·물리통합 검토, 재검토 보고서, EX01 erratum, K03~K07 실행 계약과 `logs/log_261006.md`를 대조했다. 최종 보고서는 현재 **docs/**에 있다. `reports/phases_initial/`의 보고서는 과거 P 실행 이력이다.

핵심 산출물 경로:

| 근거 | 실제 경로/내용 |
|---|---|
| K01 | `artifacts/kamp-v2-k01-20261006-173900/`: segment/split/rolling/oof manifest |
| K03 | `artifacts/kamp-v2-k03-20261006-190000/`: fit manifest, diagnostics, OOF, 모델 |
| rolling | `artifacts/kamp-v2-k03r-20261006-220000/`: fold fit, thresholds, rolling predictions |
| K04 | `artifacts/kamp-v2-k04-20261006-200000/`: threshold/selection lock |
| K05 | `artifacts/kamp-v2-k05-20261006-221500/`: predictions, model/segment metrics, rolling, paired effects |
| 보완 | `artifacts/kamp-v2-k03s-20261006-231500/`, `artifacts/kamp-v2-k04s-20261006-233000/` |
| K06 | `artifacts/kamp-v2-k06-20261006-234500/`: ablation, precision, error cases, stress |
| K07 | `artifacts/kamp-v2-k07-20261007-000000/`: receipt와 artifact index |
| 외부 감사 | `artifacts/extres-ex01-20261006-audit-v2/`: sensor manifest, summary, issues, split |
| 실행 코드 | `scripts/run_kamp_v2_k03.py`, `_k03_rolling.py`, `_k03_sensitivity.py`, `_k04.py`, `_k04_sensitivity.py`, `_k05.py`, `_k06.py`, `_k07.py` |

이번 확인은 읽기 전용 코드 검토와 기존 CSV 집계다. joblib 재추론·재학습 또는 전 과정 재실행은 하지 않았다. 문서보다 manifest/예측/실제 코드의 구체적인 계산을 우선하며, 해시가 있다는 사실만으로 당시 실행 코드와 현재 코드의 완전한 동일성을 가정하지 않는다.

### 3.2 21→13: 탐지 대상의 사각지대

K01 이상21구간 중 길이20 이상은13개다. 아래8개는 원자료 오류로 탈락한 것이 아니라 **현재 창 길이를 만족하지 못하여 점수가 없다**. `valid=True`인 원시 구간과 평가 가능성을 혼동하면 안 된다.

| segment_id | 표본 수 | source row 시작–끝 | W20 제외 사유 | W10 가능 | W5 가능 |
|---|---:|---|---|---|---|
| anomaly-001 | 4 | 2–5 | 20 미만 | 아니오 | 아니오 |
| anomaly-005 | 18 | 134–151 | 20 미만 | 예 | 예 |
| anomaly-006 | 3 | 152–154 | 20 미만 | 아니오 | 아니오 |
| anomaly-010 | 8 | 270–277 | 20 미만 | 아니오 | 예 |
| anomaly-011 | 4 | 278–281 | 20 미만 | 아니오 | 아니오 |
| anomaly-015 | 15 | 402–416 | 20 미만 | 예 | 예 |
| anomaly-020 | 10 | 577–586 | 20 미만 | 예 | 예 |
| anomaly-021 | 15 | 587–601 | 20 미만 | 예 | 예 |

이8구간은77/600행이다. 기존 W20 평가 가능 구간 비율은13/21=61.90%이며, B1의 조건부 포착은13/13이다. 전체 제공 구간 중 경보가 관측된 비율은13/21이나 이를 일반적인 recall과 동일시하지 않는다. 나머지8개를 성공 또는 FN으로 임의 대치하지 않는다. W10은17/21, W5는18/21이 길이상 가능하다는 **manifest 기반 기대치**이며, 유효 특징·실제 탐지는 미측정이다. W5에서도3·4표본의3구간은 남는다.

20점/hop10의 인접 창은10점을 공유한다. 이상36창은 독립 고장36건이 아니며,13구간 또한 한 이상 파일 내 가까운 수집 구간이다. 표본 시각 범위는1.9초이고 명목 DFT/표본 셀 지원은2초다.

### 3.3 기존 결과의 실제 수치

K05 predictions를 모델별로 다시 집계해 아래 TP/FP가 metrics와 일치함을 확인했다. 새 모델 성능 측정이 아니다.

| 모델 | 정상/이상 창 | TP | FP | TN | FN | F1 | 정상 FPR | 유효 이상 구간 포착 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| B0 | 263/36 | 25 | 0 | 263 | 11 | .819672 | 0 | 12/13 |
| B1 | 263/36 | 36 | 0 | 263 | 0 | 1.000000 | 0 | 13/13 |
| B2 | 263/36 | 33 | 0 | 263 | 3 | .956522 | 0 | 13/13 |
| A1 | 263/36 | 36 | 1 | 262 | 0 | .986301 | .003802 | 13/13 |
| A2 | 263/36 | 36 | 2 | 261 | 0 | .972973 | .007605 | 13/13 |

B1↔A2는 **이미 동일 detector family의 특징 추가 비교**다. 기존 표에서 A2의 포착 향상은 없고 FP는2개 늘었다. “잔차가 탐지를 개선했다”는 결론은 지지되지 않는다. B1은 사전 연구 참조이지 test로 선정한 배포 모델이 아니다.

정상 rolling-origin 실제 표(각 행 이상0, TP=FN=0; recall/F1=N/A):

| fold | 정상 창/유효 구간 | 모델 | FP | TN | FPR(%) |
|---|---|---|---:|---:|---:|
| R1 | 246/87 | B0 | 2 | 244 | .8130 |
| R1 | 246/87 | B1 | 4 | 242 | 1.6260 |
| R1 | 246/87 | B2 | 12 | 234 | 4.8780 |
| R1 | 246/87 | A1 | 4 | 242 | 1.6260 |
| R1 | 246/87 | A2 | 1 | 245 | .4065 |
| R2 | 248/91 | B0 | 10 | 238 | 4.0323 |
| R2 | 248/91 | B1 | 6 | 242 | 2.4194 |
| R2 | 248/91 | B2 | 4 | 244 | 1.6129 |
| R2 | 248/91 | A1 | 6 | 242 | 2.4194 |
| R2 | 248/91 | A2 | 8 | 240 | 3.2258 |
| R3 | 259/91 | B0 | 0 | 259 | 0 |
| R3 | 259/91 | B1 | 0 | 259 | 0 |
| R3 | 259/91 | B2 | 0 | 259 | 0 |
| R3 | 259/91 | A1 | 1 | 258 | .3861 |
| R3 | 259/91 | A2 | 2 | 257 | .7722 |

R1에서 A2의 FP는 B1보다 적지만 R2/R3에서는 많다. 일관된 개선이나 정상 FPR 1% 보장, 이상의 시간 일반화를 입증하지 않는다. 기본 분할의 정상263창과 R3의259창은 다른 manifest를 사용하므로 단순한 집계 오류가 아니다.

### 3.4 실제 알고리즘과 구현 불일치

공통 기본 특징은 3채널 평균과 AC RMS, sqrt(mean((x−mean(x))²)), ddof0의 6차원이다. 주 특징은 소수6자리로 반올림한다.

| 모델 | 실제 코드의 정의 |
|---|---|
| B0 | 진동2채널의 비중심 RMS → 정상 train median/MAD×1.4826, 하한1e-9 → mean(z²). 설계의 sqrt(mean(z²))와 다르다. 단조변환이라 분위수 초과 순위는 보존하지만 점수와 margin은 호환되지 않는다 |
| B1 | 기본6특징 → train mean/std(하한1e-8) → 표본 공분산 S(ddof1) → Sigma=.9S+.1tr(S)/d I+1e-8 I → zᵀSigma⁻¹z |
| B2 | 같은6특징을 직접 Isolation Forest에 입력. 200 trees, max_samples=min(256,n), max_features1, bootstrap=false, contamination=auto, seed2026, n_jobs1, −score_samples. 코드에는 B1과 동일한 표준화가 없다 |
| A1 | 기본6특징＋x[t]−x[t−1]의 평균/AC RMS6개. t=3..19의17점. lag1의 1차 차분이며 lag3 차분이나 3차 차분이 아니다 |
| A2 | 기본6특징＋VAR(3)의 원단위 잔차 x[t]−prediction[t]의 평균/AC RMS6개. t=3..19, 과거3점을 시간 우선 순서로 펼친다 |

새 비교의 선행 해결 조건은 다음과 같다. 이번 문서 작성으로 기존 Phase 상태를 변경하지 않는다.

| ID | 코드에서 확인한 차이 | 영향과 선행 해결 |
|---|---|---|
| G01 | core의 시간 우선 lag 배열에 mu.repeat(3)/sd.repeat(3), sensitivity에는 np.tile(mu,3) | 채널 대응이 다르다. core fit/inference 모두 repeat라 단순한 train/test 변환 불일치는 아니지만 ridge 벌점과 예측이 바뀐다. 채널별 평균/분산이 다른 수동 예제로 tile 대응을 검증한다 |
| G02 | core VAR fit은 원정밀도, 특징/추론은6자리. sensitivity는 fit 전에도6자리 | 정밀도 효과와 구현 차이를 혼동하지 않는다. 전체 단계의 정밀도를 통일한 새 run이 필요하다 |
| G03 | 설계는 평균제곱오차＋lambda=.01, 코드는 ZᵀZ+.01I | 코드는 합제곱손실의 .01이다. 평균손실이면 ZᵀZ+n×.01I에 해당한다. 표본 수에 따라 유효 규제가 달라진다. 목적함수에서 유도한 수치 시험 필요 |
| G04 | 설계는 T2–T4 OOF 잔차로 최종 detector 적합, 코드는 전체779 train창의 학습 내 잔차로 최종 적합 | OOF2700행은 별도 fold detector의 점수 진단이지 최종 OOF 잔차 적합 증거가 아니다. 새 구현은 OOF 잔차 특징 자체를 저장하고 B1/B2/A1/A2를 공통540키 상당의 대상에 맞춘다 |
| G05 | core VAR는 모든 train segment, sensitivity는20점 창을 만든 segment만 적합 | VAR 학습 모집단도 다르다. sensitivity A2_all을 core와 같은 구현으로 간주하지 않는다. 길이4 이상인 정상 train 구간의 중복 없는 target행으로 통일한다 |
| G06 | K04 sensitivity P1은 직전 행과 현재 행의 segment 일치를 확인하지 않음 | 경계 너머의 연속 초과를 결합할 가능성. P0 주 결과가 즉시 바뀐다는 의미는 아니다. P1 경계/공백 reset 검사가 필요하다 |
| G07 | K06 stress sigma는 중첩 train창의 반복 행으로 계산. channel 열에는 마지막 반복변수 AI2_Current가 남음 | 고유 원행 std 계약과 다르다. normal-480의 step_plus_AI0에도 channel=AI2이다. score_max/alerts만 있어 개입 전/직후/마지막 대조가 없다. 2052행 존재만으로 지속 이상 흡수를 입증하지 못한다 |
| G08 | paired_effects에는 창별 원점수 차이만 있음 | IF와 거리 점수의 척도가 다르다. ΔFPR/Δcapture나 bootstrap이 아니다. 같은 구간의 판정 차이를 집계해야 한다 |
| G09 | K07은 mtime 기준 최신 receipt를 모으고 현재 hash 목록을 생성 | 명시적인 부모 연결 전체 검증이나 원본→재학습→표 재생성이 아니다. 상위 기록 hash 대조와 clean replay를 별도 구현해야 한다 |

K06 정밀도 상관은 B1≈.999999999999966, A2≈.9999999999999997이나 **보완 구현 내부의 원정밀도/6자리 비교**에 한정한다. core 문제나 날짜 교란이 해결됐다는 증거가 아니다. B1 current-only F1=.73016, A2 current-only=1이라는 보완 결과도 test 기반 후보 선정에 사용하지 않는다.

K05 코드는 score 전에 window 사전에 label을 보관한다. 특징과 score 계산에는 사용하지 않지만, 엄밀히 분리된 “scoring 후 label join” 구현과는 다르다. 새 평가에서는 별도 라벨 파일/단계를 사용하고 라벨 변경 시 score 불변을 검사한다. K03 rolling은 test score도 저장하므로 receipt의 test_evaluation_executed=false를 “test 미열람”으로 해석하지 않는다.

### 3.5 사전등록과 재현성 주장

K04 core lock은 post_hoc=true, sensitivity lock은 false이나 후자도 기존 test 공개 후 보완된 개발 실험이다. 모든 변형을 보고한 것과 미열람 독립 test로 검증한 것은 다르다. test를 선정에 사용했다고 단정하지 않되 전체 탐색적 성격을 false로 지우지 않는다.

로그의21:18 뒤에21:15가 나타나며 run ID/로그/receipt 시각도 다르다. K07 run명은20261007-000000이나 created_at은2026-10-06T12:23:52Z, 즉21:23:52 KST이다. run명만으로 사전등록 순서를 추정하지 않는다. 실제 시각, 코드 snapshot, parent hash, prior access를 함께 보존해야 한다. 일부 실행 코드는 git 미추적 상태여서 commit만으로 당시 버전을 복원할 수도 없다.

기존 보고서의 “전 과정 재현 가능/full chain verified”와37개 hash 목록 생성을 구분한다. 기존 PASS를 변경하지 않지만 신규 비교를 위한 구현 정합성 게이트는 아직 통과하지 않았다.

## 4. 외부 데이터 선정과 관측 계약

### 4.1 실제 보유 센서와 시간 지원

| 데이터 | 실제 보유/센서 | 단위·표본화·시간 지원 | 센서 위치·동기화 확인 수준 |
|---|---|---|---|
| KAMP | 3ch, 정상599/이상21구간 | 저장10Hz, 최대50점. 단위 환산/원파형인지 내부 요약인지 미확정 | 상하 진동/전류라는 의미. 압력·RPM 없음 |
| ZeMA | data/external/condition-monitoring-of-hydraulic-systems에 PS1–6/EPS1/FS1–2/TS1–4/VS1 | 압력 bar100Hz, 전력 W100Hz, 유량 L/min10Hz, 온도 °C1Hz, 진동 mm/s1Hz. 2205개60초 사이클 | 같은 행은 같은 사이클이라는 설명은 있음. 절대 시각·독립 세션·샘플 대표시점 위상과 포트 대응 미완 |
| Paderborn | 현재32RAR. EX01의2560MAT 중2559개 선택 파형 파싱 가능. 2상 전류/진동 | 각 MAT의 XIndex 시간축 우선. 선택 파형249940–299038점, 일률적인6400점 집계 금지. MAT 단위 미확정 | 같은 기록의 전류/진동이나 KAMP 상하 진동 배치는 아님. 운전조건은 분석용 |
| fine-blanking | dataverse_files의 E1–E4_punch_force.json와 wear16앵커 | 11923스트로크, 각10500점. 로컬 단위/시간축 대응 미확정. 문헌10kHz를 그대로 적용하지 않음 | 힘은 압력이 아님. 변위 동기화·공정 단계 매핑 미확인 |
| FZU | workspace 파일명 검색과 외부 데이터 폴더에서 원본/manifest 확인 못함 | 과거 제안 정보만 있으며 이번 실측 계약 없음 | 미확보로 취급. PC 전체의 부재를 보장하는 검색은 아니며 최소안 제외 |

Paderborn31개라는 오래된 로그와 KA08 추가 후 현재32개를 구분했다. ZeMA의 EX01 PASS는 EPS1/VS1 경험적 사용만 대상으로 했고 확장 센서는 SKIP_not_in_EX00_whitelist였다. 따라서 실측14채널 전체의 감사 통과로 확대 해석하지 않는다. 센서 정의는 [UCI 공식 설명](https://archive.ics.uci.edu/dataset/447/condition+monitoring+of+hydraulic+systems)과 로컬 description/documentation을 대조했다.

### 4.2 그룹·라벨·사용조건과 우선순위

| 데이터 | 라벨과 그룹 수/정의 | 가능한 물리 관계·식별 불가능 항목 | 사용조건·문제·비용·KAMP와의 관계 |
|---|---|---|---|
| ZeMA: 주 외부 | pump0/1/2=누유 없음/약함/심함, stable0/1. 냉각3×밸브4×축압기4=48상태조합. 안정pump0는489사이클. 실제 독립 세션 미확인 | 포트 확인 후 동력 수지 후보. RPM/용적이 없으므로 누설계수 추정 불가. CE/CP/SE 파생채널 제외 | UCI CC BY4.0, 출처/변경 명시. 확장ch 비유한값/동기화 감사 필요. 유압이라는 공통점, 전력/저속 진동이라는 차이. 감사0.5–2인일 계획치. 데이터15/모델40/창의10 관련 |
| Paderborn: HOLD 유지 | 정상6/손상26 bearing ID와4운전조건. 기록 전체가 해당 ID에 속함 | 전류/진동 관계와 조건 변화. iq 미정의이므로 전류→토크 불가. 조건 RPM을 실측 회전위상으로 사용 금지 | KA08/N15_M01_F10_KA08_2.mat 파싱 실패. 비상업 이용/대회 공개조건 확인 필요. 대용량 처리와 보완 부담. KAMP와 일부 센서 의미만 공통, 누유 물리 주질문과 거리가 있음 |
| fine-blanking: 연기 | E1–E4 네 계열, 우선 후보E2/E4 두 계열, 실측 wear16앵커 | 힘 특징의 단계별 비교. 변위 없이 일, 시간/단위 없이 충격량 계산 불가. 압력/힘 혼동 금지 | 로컬 metadata CC0. EX01 축 반전 정정 필요. E1 윤활 오류/E3 결측 위치 대응 미완. wear 보간값을 참값으로 사용 금지. 같은 가공 문맥이나 펌프 라벨과 다름 |
| FZU: 미확보 | 그룹 수·라벨·원본 미감사 | 정의 불가 | 확보/사용조건/센서 감사부터 필요. 성능을 보고 대체 주 데이터로 선택하지 않음 |

Paderborn 사용조건은 [제공기관](https://mb.uni-paderborn.de/en/kat/research/bearing-datacenter)과 기존 계약을 확인하고 해당 대회 공개 범위를 별도로 해결해야 한다. 현 HOLD는 해제하지 않는다. fine-blanking의 행=index10500, 열=스트로크3322/3203/2058/3340은 [축 정정](external_ex01_audit_erratum.md)을 따른다.

ZeMA 선정 이유는 **성능이 아니라 유압 대상, 실측 압력/유량/전력 보유, 작은 모듈로 비교 가능성**이다. 다른 부품이 열화한 pump0는 “시스템 전체 정상”이나 “정상 생산 부하 변화”가 아니다. 지표는 pump 기준 FPR이라고 부른다. 기존 감사에서 전체 부품 정상·안정은10사이클의 단일 연속 블록뿐이므로 독립 학습/검증/평가를 구성하기에 부족하다. 따라서 정상 운전변화라는 원 질문을 완전히 답했다고 주장하지 않고, KAMP 시간 민감도와 ZeMA 누유 선택성으로 제한한다.

## 5. 연구 질문과 대립 설명

Q1: 동일 센서·시간 지원·평가 그룹의 경험적 잔차와 비교하여 명시적 물리 구조가 pump 기준 오경보를 줄이고 누유 포착을 유지하는가?

Q2: 구조 중 무엇을 KAMP3채널에서 재사용할 수 있으며 무엇은 추가 계측이 필요한가?

| 제조 문제 → 질문 | 실험 | 정량 지표 | 제출 증거 → RULE |
|---|---|---|---|
| 짧은 기록의 감시 사각지대 → 무엇을 놓쳤는가 | PR-K01 | 전체21구간 coverage, 조건부 포착, 초기 지연/FPR | 제외표·창 길이 표·공백 표시 → 데이터15/모델40/현장10 |
| 정상 시간변화에서 경보 증가 → 효과가 유지되는가 | PR-K02/K03 | fold FP/TN, 그룹ΔFPR, episode/관측시간 | 모든 fold·paired 효과·오류 사례 → 모델40/오류15 |
| 추가 센서의 효과와 물리 효과 혼동 → 어느 요소가 기여하는가 | PR-Z01 | C1−C0, C4−C1, C4−C3의 ΔFPR/포착/coverage | 공통key·정보집합·센서 비교표 → 모델40/창의10 |
| 특징 차원·탐지기 차이 → 학습 관계의 추가 가치인가 | PR-K02/Z02 | A2−A1, C3−C2, 제약 해제 대비 | 같은 탐지기/차원 대조 → 모델40/오류15/창의10 |
| 자기회귀의 지속 이상 흡수 → 실패 조건은 무엇인가 | PR-K03/Z03 | 처음/마지막 점수와 경보 유지율 | 합성 변화의 전체 궤적 → 오류15/창의10 |
| 구현과 보고 불일치 → 재현되는가 | PR-A00/D01 | 계약시험, hash/표 일치, p95 지연/RSS | clean replay·환경·실패 장부 → 데이터15/재현10 |
| 경보 근거 불명확 → 어떤 점검을 지원하는가 | PR-D01 | coverage, 지연, episode, 미관측시간 | 센서/잔차/품질 재생화면 → 현장10 |

대립 설명은 ①추가 센서 ②특징 차원/탐지기 ③수집 날짜/세션/조건 ④물리 모델 오차 ⑤자기회귀 흡수다. 모두 반증 가능한 비교와 실패 결과를 남긴다.

## 6. 센서 가지와 분리된 잔차 모듈

```text
관측 센서 → 품질·시각·단위 확인 → 기본 특징 ───────────┐
        └ 동일 관측정보 → 정상 예측 모듈 → 잔차 특징 ─┤ 고정 탐지기
        └ 관측/가정 부족 → abstention과 이유 표시       └ 임계값 → 근거 → 작업자 점검
```

### 6.1 Z-GB: 조건부 전력 수지 grey-box

다음 식은 포트 대응을 확인하기 전 계산 금지다. PS번호만 보고 압력차를 선택하지 않는다.

- 입력 u=(p_out,p_in,Q). 같은 펌프/제어체적의 압력 위치·유량 경로·양의 방향을 회로도와 계측 문서로 확인한다.
- 목표 y=P_e=EPS1[W]. 해당 구동원의 입력 전력인지 확인한다. 다른 보조기기를 포함하는 등 계측 범위가 다르면 이 단순 모듈은 HOLD다.
- 상태 x=없음: 준정상 대수 모델이다. 회전 관성·축압기·온도 동적 상태를 추정했다고 말하지 않는다.
- H=Δp·Q [W], Δp=p_out−p_in [Pa], Q[m³/s]. 환산은 H[W]=(5/3)×Δp[bar]×Q[L/min].
- 정상 예측 P_hat=a+bH, a≥0[W], b≥1[무차원]. 정상train 그룹 동일 가중 최소제곱으로 두 계수를 추정한다. a를 누설량, b를 개별 모터/펌프 효율로 식별하지 않는다. 비음수 손실을 근사한 저차 grey-box 가설이다.
- 회전 동력은 P_shaft=τ·ω, ω=2πRPM/60이다. 현재 τ/RPM이 없으므로 계산하지 않는다. 전류와 전력, 압력과 힘을 대체하지 않는다.
- 가정: 정방향 펌프운전, 에너지 유출입 경계 대응, 준정상, 해당 범위에서 근사적으로 일정한 손실 관계. 회생·역류·미측정 분기/릴리프·무시 불가능한 저장에너지가 있으면 적용하지 않는다.
- 잔차 r=P_e−P_hat[W]. 양수는 예측 초과 전력, 음수는 예측 미만이다. 특정 고장 원인을 뜻하지 않는다. 부호 평균과 AC RMS를 특징으로 쓰고 원단위 표시를 보존한다.
- 동시 관측 일관성 잔차이지 미래 예측이 아니다. y를 자신의 예측 입력으로 사용하지 않는다. 완료된1초 블록의 종료 뒤에만 경보 계산이 가능하다.
- 10Hz 유량과 같은 시간 지원의 압력 집계로 Δp·Q를 만든 뒤1초 평균한다. mean(Δp)×mean(Q)와 mean(Δp·Q)를 혼동하지 않는다. 100Hz 안의 미관측 유량 변동은 근사오차로 남는다. 미래 보간이나 사이클 전체 평균 금지.
- 정상train의 [1,H] 설계행렬 rank2, H 변동 범위, 표준화 행렬 condition number를 기록한다. rank 부족 또는 condition number>1e8이면 HOLD. 이는 수치 검사용 기준이지 물리적 식별 증명은 아니다.
- 잔차 특징 scale은 정상 OOF에서 추정한다. 하한1e-8과 원단위를 기록한다. 상수/비유한 score는 HOLD, test 잔차로 scale을 보정하지 않는다.
- 누락·동기화 불명·범위 밖·구간 경계는 abstain이다. 큰 잔차를 이유로 제외하지 않는다. 계측 범위는 공식 사양으로 정하며 미확인 수치를 만들어 넣지 않는다.
- 숨은 상태 초기화는 없고 집계 buffer는 사이클 경계에서 reset한다. 비교에서는 경험 모듈과 동일한 준비 길이를 부과한다.

준정상 게이트: 정상train의 완료1초 압력/유량 1차 차분 절댓값 q=.95를 채널마다 고정하고 직전3차분이 모두 이하인 지점을 후보로 둔다. 이 규칙은 대리 기준이며 물리적 준정상의 증명이 아니다. 회로의 에너지 축적이 무시 가능한 구간과 대응하지 못하면 모듈 HOLD다. 점수창10점 모두 적용 가능해야 C4를 계산한다. stable=0만으로 사이클 내부가 전부 준정상이라고 가정하지 않는다.

게이트가 이상 과도구간까지 제외할 수 있으므로 전체 사이클 coverage, abstention에 해당하는 누유 표본, 공통지원 결과를 모두 보고한다. “평가 가능한 쉬운 부분에서 개선”을 전체 감시 성능으로 확대하지 않는다.

예상 실패는 온도/효율 이동, 축압기 저장, 경로 변화, 센서 bias가 정상 잔차를 키우는 경우와 누유가 H/P_e 양쪽에 반영되어 상쇄되는 경우다. 약한 누유가 모델오차보다 작을 수도 있다.

### 6.2 Z-EMP: 같은 정보의 경험적 모듈

u=(p_out,p_in,Q), y=EPS1, 상태 x=없음. train 표준화한 u의 1차·2차·모든 교차항을 사용하는 degree2 ridge를 고정한다. 절편 외9항이다. 목적함수는 그룹별 평균제곱오차의 평균＋.01||β||²이며 절편은 벌점에서 제외한다. 입력 scaler와 계수는 내부 정상train에서 적합하고 원단위 y로 복원한 뒤 잔차를 계산한다.

물리 모듈과 입력 정보·목표·시각·시간 지원·잔차2특징은 같고 자유도는 다르다. 교차항에는 압력×유량도 표현할 능력이 있으므로 단순 비선형성의 이점을 구분할 수 있다. 차수와 ridge 탐색은 하지 않는다.

구조 대조로 P_hat=a+bH의 제약 없는2계수 모델을 추가한다. 이것과 Z-GB가 같다면 a≥0/b≥1 제약의 추가 가치가 입증되지 않은 것이다. H를 넣은 이 대조군도 물리 구조 정보를 받으므로 완전히 물리 지식 없는 모델이라고 부르지 않는다.

포트 확인 실패 시 축소안은 u=(PS1–6,FS1–2,TS1–4), y=EPS1의 선형ridge 경험 예측이다. 같은 인과적1Hz 집계로 C0/C1/C2/C3만 PR-Z01-E에 실행하고 C4/C5/물리 단독은 HOLD로 남긴다. 이 축소안을 물리 잔차의 성공으로 해석하지 않는다.

### 6.3 KAMP 경험 모듈과 향후 물리 모듈

K-EMP는 과거3점의 상하 진동/전류가 u, 현재3채널이 y, 관측 이력 buffer가 x, ridge VAR계수가 θ다. y_hat=b+Σ A_k y_(t−k), r=y−y_hat이며 물리 법칙/단위의 식별은 없다. 각 W창 안의 첫3점만 준비하고 나머지W−3점 잔차 평균/AC RMS를 사용한다. W5는 잔차2점의 불안정성을 피하기 위해 VAR를 사용하지 않는다.

향후 펌프 모듈은 Q_hat=Dω−C_lΔp, D[m³/rad], C_l[m³/(s·Pa)], u=(ω,Δp,T), y=Q, x=없음이다. D는 실기 사양으로 고정하고 C_l만 정상 보정으로 추정한다. RPM/용적/유온/회로가 없는 현 자료에서는 실행하지 않는다. 압축성 상태모델은 변위/체적/밸브 명령까지 필요하다. NN이나 EKF로 관측 부족을 해결했다고 주장하지 않는다.

## 7. 추가 센서와 물리 구조를 분리하는 C0–C5

ZeMA 기본 확장 입력은 실측14채널: VS1/EPS1/PS1–6/FS1–2/TS1–4다. CE/CP/SE는 제외한다. 직전10개 완료1초 값의 채널별 평균/AC RMS로28특징을 만든다. 물리/경험 모듈의 u는 포트 감사로 사전 고정하며 동일하게 제공한다. 두 모듈의 기본 특징 가지에는 동일한14채널을 제공한다.

| ID | 특징 구성 | 차원 | 연구 대비 |
|---|---|---:|---|
| C0 | VS1/EPS1 기본 특징 | 4 | 제한 센서 기준. KAMP3채널과 같다는 뜻은 아님 |
| C1 | 확장14채널 기본 특징 | 28 | C1−C0: 추가 채널의 총효과 |
| C2 | C1＋EPS1 lag1 차분 평균/AC RMS | 30 | 단순 차분/차원 대조 |
| C3 | C1＋Z-EMP 잔차 평균/AC RMS | 30 | C3−C2: 학습 관계 추가 가치 |
| C4 | C1＋Z-GB 잔차 평균/AC RMS | 30 | C4−C1: 잔차 추가, C4−C3: 물리 구조 상대 가치 |
| C5 | C1＋경험 잔차＋물리 잔차 | 32 | 상보성 |
| C4-R | 물리 잔차 단독 | 2 | 원특징이 없을 때의 실패 |

주 비교는 C4−C3, 부 비교는 C1−C0/C3−C2/C4−C1/C5−C4다. 모든 결과를 보고한다.

탐지기는 정상train 표준화＋shrinkage 거리로 통일한다. 외부는 그룹 가중 w_i=1/(G n_g), 합1, 평균 Σw_i f_i, 분산ddof0, 공분산 Σw_i z_i z_iᵀ를 사용한다. 이는 KAMP의 ddof1 표본공분산과 구분한다. alpha=.1, ridge floor1e-8I, 점수 zᵀsolve(Sigma,z)를 고정한다. 같은 fit key/정규화/가중치/정상 validation 분위수/P0를 적용하며 후보별 탐색 예산은0이다.

차원·정보 통제 PR-Z02:

- C2/C3/C4는 모두30차원/같은 목표잔차2개다. 예측 자유도 차이는 공개한다.
- C1–C5를 각 정상 detector-fit 행에서만 PCA28차원으로 투영한 비교를 추가한다. rank 부족은 HOLD이며 0으로 채우지 않는다. PCA가 잔차를 버릴 위험도 밝힌다.
- C1에 seed2026의 고정 선형투영2특징을 더한30차원 대조로, 새 관측정보 없이 차원/규제의 효과를 확인한다. 이것만으로 완전한 차원 효과 분리를 보장하지 않는다.
- Z-GB와 제약 없는 a+bH를 비교한다. 비교 정보나 시간 지원이 다르면 순수 물리 효과라고 명명하지 않는다.
- 다른 탐지 원리는 KAMP B2로 비교한다. 외부 모든 후보에 AE/IF를 추가하여 실험 수를 늘리지 않는다.

## 8. 분할·적합·누수 방지 계약

### 8.1 KAMP 적합

기존 K01 split/rolling manifest의 내용과 hash를 확인하고 재사용한다. 무작위 재분할은 하지 않는다. 정상train359구간의 T1/T2/T3/T4=90/90/90/89, T1→T2, T1+T2→T3, T1+T2+T3→T4에서 입력 scaler/VAR를 각각 적합한다. 원단위 OOF 잔차 특징을 저장하고 B1/B2/A1/A2 detector를 T2–T4 공통키에 맞춘다. 최종 VAR만 전체train에 재적합하며 detector 통계는 OOF로 고정한다. B0는 역사 참조로 전체train 창을 쓰되 학습량 차이를 공개한다.

6자리 반올림→채널별 표준화→시간 우선 lag에 tile→평균제곱오차＋.01 벌점 순서를 공통 구현으로 고정한다. 수정 결과는 corrected_protocol로 분리하며 기존K05 결과를 대체하지 않는다.

R1의 train/validation/test는 G1/G2/G3, R2는 G1+G2/G3/G4, R3는 G1+G2+G3/G4/G5다. 각train 안에서도 시간순4블록 OOF를 적용한다. 이상 없는 fold는 recall/F1=N/A. 같은 이상21구간을 여러 fold에 반복 평가하는 분석은 최소안에서 제외한다. 나중에 추가해도 독립 이상 반복으로 세지 않는다.

### 8.2 ZeMA 그룹과 시간 지원

기존 EX01의48조합,6블록×8, fold별 train32/validation8/test8 배정을 먼저 검증한다. 적합하다면 그대로 재사용하고 센서 확대를 이유로 분할을 바꾸지 않는다. 수준별 지원/균형, 그룹 교집합0, 중복 cycle을 확인한다. 불일치는 HOLD로 두고 새 버전의 분할 계약을 먼저 고정해야 한다. 이번에는 manifest를 생성하지 않는다.

fold i의 test는 블록i, validation은(i+1 mod6), train은 나머지4블록이다. stable0/pump0만 적합과 threshold에 사용한다. pump1/2는 해당 조합이test가 되는 fold에서만 평가한다. 라벨은 코호트/그룹 계약과 평가용이며 모델 입력·특징 선택·threshold 성능 최적화에 넣지 않는다. 평가 라벨은 score 생성 후 별도 결합한다.

같은 라벨의 연속 블록을 쪼개지 않는다. 실제 세션이 조합을 가로지르면 더 큰 세션 단위를 우선하여 계약을 재심사한다.48조합을 독립48설비라고 하지 않는다. 기존의 편향된 정렬순 modulo 분할은 금지한다.

시간 지원은 완료1초 값13개, 처음3개 준비＋직전10개 특징, hop1초다. 첫 score는13블록 완료 뒤다. VS/TS의 대표시점이 미확인이라면 먼저 해결하고 미래 보간으로 맞추지 않는다. 사이클 사이를 연결하지 않는다. 경험모델 전체지원 표와 물리 적합 공통지원 표를 각각 보고한다. 물리 abstention을 C1 결과로 자동 대체하여 물리 성능에 포함하지 않는다.

outer train32그룹을 기존4블록 단위로 leave-one-block-out한다. 내부train에서 input scaler/예측기를 적합하고 holdout에서 원단위 잔차를 만든다. 모든 detector는 공통 OOF키에 적합한다. 최종 예측기는 outer train전체, detector는 OOF통계 고정이다.

### 8.3 OOF 분포 차이와 잠금

OOF와 최종 예측기의 정상train/validation 잔차 bias, 분산비, MAE/MSE, lag1 ACF를 그룹별로 보고한다. 예측MSE 개선은 탐지 개선이 아니다. 비유한값/상수 점수/수치 이상은 HOLD. 분포 차이를 test 재보정으로 해소하지 않는다. 보조 two-stage는 train 앞부분으로 예측기, 뒷부분으로 detector를 적합하고 예측기를 다시 적합하지 않는 방식이다. 줄어든 학습량을 명시하며 무작위 창 분할은 쓰지 않는다.

KAMP 분위수는 ceil(qn)번째, 외부는 그룹 가중 경험CDF가 q에 처음 도달하는 점수다. score>threshold, 주q=.99/P0, 보조q=.95/.975/P1. 같은 분위수와 같은 test FPR은 다르다. P1은 동일 구간의 연속한 유효 종료시각2개만 결합하며 공백/무효/경계에서 reset한다.

lock은 입력 허용목록, fit key, 특징schema, scaler/예측기/detector, split, threshold, 정책, 지원시간, 코드/환경, 전체 주·부 비교, prior_access를 포함한다. 별도test 단계는 전체hash 일치 확인 후 실행한다.

### 8.4 구현 담당자가 통과시켜야 할 구체 시험

1. 채널 평균이 각각 1/10/100인 합성 배열로 시간 우선 lag 순서와 tile 표준화의 수동 계산값을 비교한다. core/rolling/sensitivity는 같은 함수와 설정에서 같은 특징을 내야 한다.
2. A1을 x[t]−x[t−1] 수동값과 대조한다. A2의 warm-up 이후 표본 수는 W−3이어야 한다. 구간 길이3에는 VAR target이 없어야 한다.
3. 정상 회귀 행 전체를 동일하게 복제해도 평균손실 ridge 해가 허용오차 내에서 같아야 한다. 절편은 벌점을 받지 않는다. 외부 그룹 가중은 한 그룹의 행 복제에 불변이어야 한다.
4. 미래 센서·다른 구간·라벨·파일명·행 번호를 변경해도 이미 산출 가능한 특징/점수는 바뀌지 않아야 한다. 다음 구간 첫 P1 경보는 이전 구간의 초과 여부와 독립이어야 한다.
5. scaler/회귀/잔차 detector의 fit key를 각각 저장하여 validation/test와 교집합0을 검사한다. OOF 잔차를 생성한 예측기의 fit key와 그 잔차의 target group이 겹치면 실패한다.
6. 기존20점 창779/248/263+36 및13/21구간을 먼저 재현한다. 짧은 창은 split을 바꾸지 않고 생성하며 첫 score 시각·길이 미달·중첩 key를 수동 예제로 검증한다.
7. 1bar×1L/min=5/3W, 60RPM=2πrad/s를 단위 시험으로 확인한다. 상수 흐름 예제에서 동시 적분과 시간 정렬을 검사한다. 이 시험만으로 실제 포트 대응이 입증되는 것은 아니다.
8. 고정 예측을 구간 순서만 바꿔도 지표와 bootstrap 결과가 같도록 canonical key와 seed를 사용한다. bootstrap 인덱스 파일을 저장해 후보 간 동일성을 검사한다.
9. 손상된 입력/hash, 존재하지 않는 parent, 출력 경로 중복, 비유한 특징, 빈 공통 평가집합은 명시적 오류로 종료해야 한다. 빈 failure 목록만으로 all_finite를 선언하지 않는다.
10. batch/stream 수치는 동일 환경에서 atol=1e-8, rtol=1e-6으로 대조하고 경보는 완전 일치를 요구한다. 허용오차 안이라도 임계값 근처에서 경보가 달라지면 재현 미통과로 기록한다. 임의로 tolerance를 늘리지 않는다.

수정 구현의 B0는 계약의 sqrt(mean(z²))를 사용하고 기존 제곱점수와 구분한다. 수정 B2는 B1과 동일한 공통 detector-fit 키에서 표준화를 적합한 후 IF에 입력한다. 정밀도 부실험은 B1/A2의 전체3채널에 한정하고 센서 ablation과 교차 확장하지 않는다. 현재 작업에서는 위 시험을 실행하지 않았으며, 실제 모델 수정 권한이 주어진 다음 단계의 인수 기준이다.

## 9. 최소 실행안과 순서

| ID/우선순위 | 앞으로 실행할 내용 | 선행조건 | 결과물 |
|---|---|---|---|
| PR-A00/P0필수 | G01–G09와 센서/포트/label/parent 감사 | 원본 불변, 수정 명세와 의미 있는 시험 | audit_diff, contract_tests, sensor_physics_manifest |
| PR-K01/P1필수 | W20/h10 core5, W10/h5 B1/A1/A2, W5/h1 B1 | 창별 정상 적합/validation 잠금 | 구간coverage, short_window_metrics |
| PR-K02/P1필수 | 수정OOF B1/A1/A2와B2, 기본split/R1–R3 | 공통fit/evaluation키와 새로운lock | 혼동행렬, rolling표, paired효과 |
| PR-K03/P1필수 | 조건별FP/FN, 정밀도, 지속변화 | 고유 원행sigma, 대조 창 추적 | error_cases, stress_trajectory |
| PR-Z00/P1필수 | ZeMA14ch/포트/동기/사용조건/split 감사 | 경험/물리 허용을 각각 판단 | 관측/식별표, gate |
| PR-Z01/P2조건부필수 | C0–C5/C4-R,6fold | 물리gate, OOF, lock | 센서 대 물리 비교표 |
| PR-Z02/P2보조 | 동일차원/제약해제 대조 | PR-Z01과 공동 사전 잠금 | dimension/constraint표 |
| PR-Z03/P2보조 | 지속변화, C3-AR, stable1 | 고정모델/threshold/13점 지원 | 흡수/조건별 실패표 |
| PR-K04/P3선택 | 외부 구조의 KAMP 정상train 재적합 | 현재3ch만, 독립 변경계약 | 구조 재사용 대 KAMP-only |
| PR-D01/P1필수 | streaming 재생과 전체clean replay | 근거/비용/제외 추적 | demo, runtime, replay_receipt |

PR-K04가 기존A2의 별도 잔차 가지와 같다면 새 모델을 만들지 않고 중복 설계로 SKIP한다. 외부 결과로 KAMP의 lag/λ를 고르면 별도 탐색버전이다.

짧은 구간과 다중 창:

- W5에는 VAR를 넣지 않는다. W10은7잔차, W20은17잔차다. 각 창 길이마다 정상train 적합과 정상validation threshold를 새로 산출한다.
- 선택 PR-K01-S3는 W3/h1의 기본 평균/AC RMS만 사용한다. 시작 전에 별도fit/lock, 불안정 분산과 오경보를 등록한다. 최소안은 남는3·4점 구간3개를 미관측으로 공개한다.
- 각창 단독이 주 결과다. W5/W10/W20의 q=.99 단순OR가 validation FPR을 얼마나 늘리는지 보고한다. 보정 대조는 Bonferroni q=1−.01/3을 미리 고정해 각 창의 정상validation에서 threshold를 만든다. test에서 사용 가능한 창 개수에 맞춰 임계값을 조절하지 않는다. 분포 이동 때문에 현장FPR 보장은 아니다.
- 같은 W20 종료시각의 공통대상 비교와 창 길이별 전체지원 비교를 분리한다. 짧은창의 평가 기회 증가, episode수와 분모를 명시한다.

## 10. 평가·불확실성·교란·판정

### 10.1 지표와 관측시간

TP/FP/TN/FN, precision, recall, F1=2TP/(2TP+FP+FN), FPR=FP/(FP+TN), 평가 가능 이상구간 포착, 전체구간 평가가능률, 전체구간 경보관측률, 원행coverage를 함께 보고한다. 분모0는N/A. 이상 없는 fold의 F1/recall은N/A. point adjustment는 금지한다.

그룹 평균FPR은 먼저 각구간/사이클의 유효창 경보율을 계산하고 그룹 안에서 평균한 후 그룹간 동일 가중 평균을 취한다. ZeMA는 상태조합이 상위그룹이다. pooled창 값과 분리한다. 길이가 길면 한번 이상 경보를 낼 기회도 많아진다는 점을 밝힌다.

episode는 같은구간에서 연속하는 경보 종료시각을 묶고 정상판정/무효/경계에서 분리한다. P1 추가지연은 따로 보고한다. KAMP 관측시간은 표본셀[t,t+.1)의 합집합이고 경보가능시간은 첫유효 score 종료부터 마지막관측+.1까지의 합집합이다. ZeMA는 완료블록의 실제 시간지원으로 계산하고 초기준비/abstention을 제외한다. episode rate에는 경보가능시간을 사용한다. 창수×창길이나 파일 전체 경과시간을 분모로 쓰지 않는다. 실제초수·공백·warm-up을 함께 보여준다.

### 10.2 불확실성

- KAMP 정상/이상구간을 층별로 재표집하고 모델간 같은 인덱스를 사용한다.2000회, seed2026. 창별 독립bootstrap 금지.
- ZeMA는 같은 상태조합의 모든사이클/라벨/모델을 함께 재표집한다. 세션이 확인되면 상위 세션 cluster를 사용한다.
- ΔFPR/Δ구간포착/ΔF1/Δepisode의 점추정, 탐색적percentile구간, 모든그룹 효과와 모든fold 범위를 보고한다. 공유학습 fold를 독립실험으로 t검정하지 않는다.
- FP0/전부포착이면 고정예측bootstrap이 퇴화할 수 있다. 이를 장래오류0 보장으로 해석하지 않는다. 미평가는 coverage에 남긴다.
- 고정예측bootstrap은 재학습/threshold재추정 변동을 포함하지 않는다. 그 변동은 rolling과 외부6fold에서 별도 보고한다. 추가 재학습bootstrap은 최소안 제외.
- KAMP 구간들도 같은 파일/세션에 속하므로 독립성은 불확실하다. 사전 보조민감도로 인접구간5개를 묶어 재표집하고 끝의 불완전 묶음도 기록한다. 이 분석도 날짜독립성을 만들지 못한다.

### 10.3 교란과 이상 흡수

KAMP 정상은2022-07-12, 이상은2022-07-17로 날짜/파일/상태가 겹친다. time입력을 제거해도 센서 평균/분산에 차이가 남을 수 있다. 정상train q25/q75의 전류평균/진동RMS를 분석용층으로 고정하고 전체분모/FP/FN을 보고하되 진짜 부하조건이라고 명명하지 않는다. 두클래스의 조건지원이 겹치지 않으면 비교불가다. 추가자료 없이 날짜와 고장의 인과적 구분은 미해결이다.

ZeMA는 같은test조합 안에서pump0/1/2, train고정 온도구간, 사이클위치(분석전용), stable상태를 비교한다. 누유등급과 수집순서의 교란을 남긴다. 다른부품 라벨을 입력이나 상태별threshold 결정에 사용하지 않는다.

KAMP stress는 길이40이상 정상test에서index20 이후 각채널 step±.5σ/ramp+.5σ/gain1.05의12조건이다. σ는 정상train 고유원행에서 계산한다. 원창 대비 개입전/첫후속/마지막 score와 경보를 저장한다. 최대50점이라 장기흡수시간은 평가하지 않는다.

ZeMA는 정상test 사이클index20초부터EPS1 또는 대상Q를 각각 step±.5σ/ramp+.5σ(10초도달)/gain1.05로 바꾼다. 고정파라미터의 마지막점수/경보유지율을 비교한다. C3-AR은 동시u에 y과거3점을 더한 고정ridge 대조다. 계수는 고정이어도 이상이력 입력을 따라가며 잔차가 줄 수 있다. 물리적으로 일관된 복수채널 시뮬레이션은 별도선택이며 합성변화를 실제고장/정상부하 참값으로 삼지 않는다.

### 10.4 효과·중단·축소

기술gate와 연구효과를 구분한다. hash/시간지원/적합모집단 불일치는 해당 신규비교HOLD, 라벨학습·분할교차는 신규run중단이다. 과거receipt는 보존한다.

주C4−C3에서 pump기준FPR감소와 그룹포착저하 없음이라는 방향을 검토한다. 이는 기술통계이며 bootstrap범위·조건반전·coverage손실을 함께 해석한다. 임의의 −5pp/+1pp를 성공선으로 쓰지 않는다. 구간이 넓거나 방향이 뒤집히거나 포착을 잃으면 불확실/트레이드오프다. 소수그룹으로 확인적 비열등성·우월성을 선언하지 않는다.

물리효과 주장 조건은 ①식/단위/포트 관측gate ②같은정보/지원/탐지기 ③C4−C3와 차원/제약대조 ④교란/abstention 공개 ⑤잠금과 재현이다. 충족해도 해당외부장치의 탐색적 근거다. KAMP물리효과나 다른설비 일반화의 증거가 아니다.

48그룹 중 물리공통지원이 빈그룹이 생기면 전체그룹 주비교는HOLD하고 가능한부분의 탐색표만 남긴다. 검증8그룹의 많은중첩창이 독립정보를 늘리지 않음을 밝힌다. 포트/준정상조건을1–2인일 안에 확인할 수 없으면 C0–C3 경험안으로 축소하며 다른데이터 성적탐색으로 전환하지 않는다.

## 11. KAMP 적용과 전이의 경계

| 구분 | 가능한 범위 | 금지하는 해석 |
|---|---|---|
| A 현재실험 | 3ch 경험VAR/차분/조건부특징, 별도잔차가지 구조를 정상train에서 재적합 | 물리식별 없이 물리잔차/누설량추정 명명 |
| B 조건부전이 | 센서 의미/단위/시간지원/배치/입출력이 호환될 때만 외부가중치초기화＋target train적합 | 구조만 가져와 처음부터fit한 것을 가중치전이라 부름 |
| C 향후계측 | 압력/유량/RPM/온도 등의 계측계약 제안 | 제안만을 현재실적/수상핵심증거로 계산 |

현재B는 성립하지 않는다. ZeMA전력/1Hz진동과 KAMP전류/10Hz저장값은 다른변수이며 상하진동 대응도 없다. 직접가중치전이는 제외한다. 외부모델로 추정한 압력·유량을 실측입력처럼 추가하지 않는다. 연구는 **외부물리검증＋KAMP경험검증＋향후계측안**으로 구성한다.

향후계측은 같은환경 추가획득불가 제약 바깥의 제안이다.

- 펌프 입출구압력[Pa/bar], 같은경로 토출유량[m³/s 또는L/min], 필요하면 별도case-drain유량, 유온[°C], 축RPM과 필요시토크[Nm].
- 모터전력[W]은 전압/상전류/위상·역률을 고려한 계측기로 확인한다. 상RMS전류를W로 환산하지 않는다.
- 실린더힘은 양실압력·실면적[m²]이 있어야 F=A_Ap_A−A_Bp_B로 계산한다. 변위[m]/밸브명령/체적을 확보한 경우에만 압축성모델을 추가한다.
- 공통clock/동기펄스/센서지연/anti-alias/교정과 배치도를 기록한다. 요구대역B를실기에서 정의하고 표본률>2B 및 필터를설계한다. 기존10Hz에맞춰 고주파를버리지 않는다.
- 여러날/제품/공구/부하의 건강운전과 보수확인 이상·onset/점검이력을 교차수집한다. 운전설비에위험고장을 유발하지 않으며 설치비용·안전은현장승인을 전제로한다.

## 12. 현장 활용과 제출 재현 증거

화면은 시각,3채널,기본점수,원단위잔차,threshold,품질/coverage,관측부족이유,episode,점검우선순위를 보여준다. ZeMA는별도탭에서 물리적용조건과 예측전력을 표시한다. 센서접속→운전기록→담당자점검 순의 지원이며 자동정지·고장부품단정은 하지않는다. 정상percentile을 고장확률%로표시하지 않는다.

Mahalanobis 특징기여 z_j(Sigma⁻¹z)_j는음수가가능하며 합은score다. 상관의존성을알리고 큰채널기여를 인과원인으로해석하지 않는다. FP/FN은전체목록을 model/score−threshold/종료시각 순으로보며 성공사례만고르지 않는다.

필수제출물:

1. KAMP기본/차분/잔차/IF 성능·coverage·CPU·모델bytes표. ZeMA제한2ch/확장14ch/물리표는별도이며 KAMP추가실측효과로환산하지 않는다.
2. 이상21전체구간 제외이유,창길이별·다중OR FPR/coverage/초기지연.
3. R1–R3/외부6fold 전체표,그룹paired효과·불확실성·조건별오류분모.
4. 실제순서streaming재생과 batch의동일key 점수일치. 특징계산＋예측＋탐지까지 cold/warm,p50/p95/max latency,peakRSS,CPU/OS/Python/BLAS/threads를실측한다. 데이터대기와계산지연은분리한다.
5. 새빈출력경로에서 원본→검사→특징→fit→lock→추론→표를한명령으로재실행한다. key순서CSV의수치·hash를비교하고 timestamp/모델압축메타데이터 차이는별도기록한다.
6. 원본/코드snapshot/환경lock/설정/입출력hash와검증로그. mtime대신명시부모DAG를따른다. receipt자체hash는부모/색인에저장해자기참조를피한다.

예정 CLI는 아래와 같다. **아직 구현되지 않은 실행기 명세이며 이번에 구현하거나 실행하지 않았다.**

```powershell
python scripts/run_physics_residual_extension.py --protocol configs/physics_residual_extension_v1.json --stage audit --new-run
python scripts/run_physics_residual_extension.py --protocol configs/physics_residual_extension_v1.json --stage kamp --new-run
python scripts/run_physics_residual_extension.py --protocol configs/physics_residual_extension_v1.json --stage zema --require-physics-gate --new-run
python scripts/run_physics_residual_extension.py --protocol configs/physics_residual_extension_v1.json --stage replay-all --new-run --refuse-overwrite
```

원본 위치는 설정으로 지정하고 hash·사용조건·gate를 확인한다. 물리 HOLD를 암묵적으로 건너뛰어 성공 종료하지 않는다. 축소 실행은 명시적인 empirical-only 별도 계약으로 진행한다. 설치·다운로드는 환경 준비 단계에 분리한다.

미래run의공통schema:

- predictions: dataset/run/fold/model/segment/cycle/window, support_start/end, available_at, valid/abstain_reason, score/threshold/alarm, input/fit/lock hash. label은나중에평가표에만결합한다.
- metrics: 분자/분모,window/group/cycle단위,coverage_common/all,n_normal/n_positive,혼동행렬,F1/FPR/capture,episodes,observed_seconds,bootstrap종류,prior_access.

실제 이상확률 요구는 **미충족**이다. 해결에는 현장 고장 정의, 대표적인 발생률·표집률, 독립 그룹의 양 클래스 calibration 자료, base-fit/calibration/최종 test 분리, Brier score·log loss·reliability와 시간·장치별 검증이 필요하다. 현 계약의 이상 test를 Platt/isotonic 학습에 사용하지 않는다. 별도 연구 계약과 추가 자료 없이는 해결할 수 없다.

경제효과는 “줄어든 episode×점검 단가−추가 계측·보수·계산비” 등의 가정별 시나리오다. 단가·운전시간·이상빈도 가정을 공개하고 제공 파일의 정상·이상 비율을 현장 발생률로 삼지 않는다.

## 13. 자원·책임·중단

| 작업 | 계획자원: 아직실측아님 | 책임/중단기준 |
|---|---|---|
| 코드/이력감사 | 1–2인일,CPU,RAM8–16GB | 구현담당＋독립검토. G01–G09미해결시신규효과비교중단 |
| KAMP최소안 | 1–2인일,소규모CPUfit | 데이터/평가담당. 정상train/val pilot후자원확인. 초기관리상한4CPU시간,초과시원인보고 |
| ZeMA확장감사 | .5–2인일,파일순차읽기 | 물리담당. 포트/동기/전력범위미확인시물리HOLD |
| ZeMA비교 | 1–2인일,7후보×6fold=42최종detector＋내부예측fit | fold0정상train/val pilot. 초기관리상한8CPU시간,성적에따라예산확대금지 |
| 차원/지속대조 | .5–1인일 | 같은사전lock. 새모델탐색으로확대금지 |
| 데모/replay/보고 | 1–2인일 | 재현담당. batch/stream/hash불일치는미완료 |

GPU·심층 모델은 최소안에 필요 없다. 자원치는 보장이 아니며 정상 자료 pilot 후 변경 이력을 남긴다. Paderborn/fine-blanking/FZU는 최소안에 추가하지 않는다.

축소하더라도 수정 명세, coverage 한계, 단순 대조, 물리 관측 부족 이유, 미개선 전체 표, abstention 화면, 재현 receipt를 제출한다. 실패를 이유로 데이터셋·창·threshold를 바꿔 성공 사례를 찾지 않는다.

## 14. 검증한 문헌과 적용 범위

2026-10-06에 원저자 공개 페이지·학회·출판사·공식 제공처를 확인했다. 기존 목록 전체를 복사하지 않고 이번 설계에 필요한 근거만 채택했다. 원 실험을 재실행한 것은 아니다.

| 확인한문헌 | 확인범위와적용 | 적용할수없는주장 |
|---|---|---|
| Daniel Jung (2020), Residual Generation Using Physically-Based Grey-Box Recurrent Neural Networks For Engine Fault Diagnosis, arXiv:2008.04644 | [저자공개요약](https://arxiv.org/abs/2008.04644). 물리구조를명시한잔차생성과엔진시험선례 | KAMP/ZeMA성능보장이나RNN필요성 |
| Yuandi Wu, **Brett Sicard**, Stephen Andrew Gadsden (2024), A Review of Physics-Informed Machine Learning Methods with Applications to Condition Monitoring and Anomaly Detection, arXiv:2401.11860 | [공개리뷰요약](https://arxiv.org/abs/2401.11860). 물리법칙/제약통합의분류와한계 | 일반VAR의물리명명. 기존 Sicard P.는잘못된표기 |
| Nikolai Helwig, Eliseo Pignanelli, Andreas Schütze (2015), Detecting and Compensating Sensor Faults in a Hydraulic Condition Monitoring System, SENSOR2015:641–646, DOI10.5162/sensor2015/D8.1 | [학회공식페이지](https://www.ama-science.org/proceedings/details/2077)와공개PDF. 센서고장/장치고장구분. 로컬문서의저자생략보완 | 포트대응완료/본모듈효과보장. PDF문자추출이깨진부분은위치근거로사용하지않음 |
| Helwig, Pignanelli, Schütze, Condition monitoring of hydraulic systems [dataset], DOI10.24432/C5CW21 | [UCI공식](https://archive.ics.uci.edu/dataset/447/condition+monitoring+of+hydraulic+systems). citation년2015/기증2018,센서·라벨·이용조건 | 2205독립장치,모든pump0가전체건강 |
| Hansika Hewamalage, Klaus Ackermann, Christoph Bergmeir, Forecast Evaluation for Data Scientists: Common Pitfalls and Best Practices (preprint2022/journal2023) | [저자공개페이지](https://arxiv.org/abs/2203.10716). 시간분할/지표/검정의주의점 | 잔차탐지우월성이나본연구검정력 |
| **Astha Garg** et al. (2021공개), An Evaluation of Anomaly Detection and Diagnosis in Multivariate Time Series, DOI10.1109/TNNLS.2021.3105827 | [저자공개요약](https://arxiv.org/abs/2109.11428). 모델과점수화를분리하는비교 | 기존 Garg S.는채택하지않음. 동적score무조건도입금지 |
| Siwon Kim, Kukjin Choi, Hyun-Soo Choi, Byunghan Lee, Sungroh Yoon (2022), Towards a Rigorous Evaluation of Time-Series Anomaly Detection, AAAI36(7):7194–7201 | [학회공식](https://ojs.aaai.org/index.php/AAAI/article/view/20680). point adjustment의평가팽창 | 별도지표인구간1회포착률자체가잘못이라는뜻은아님 |
| Yoshua Bengio, Yves Grandvalet (2004), No Unbiased Estimator of the Variance of K-Fold Cross-Validation, JMLR5 | [저널공식](https://jmlr.org/papers/v5/grandvalet04a.html). 공유학습CV분산주의 | 비선형F1 bootstrap의명목구간보장 |
| Philipp Niemietz, Mia J. K. Kornely, Daniel Trauth, Thomas Bergs (2022), Relating wear stages in sheet metal forming based on short- and long-term force signal variations, JIM33:2143–2155 | [출판사](https://link.springer.com/article/10.1007/s10845-022-01979-0). 힘과마모/공정변화,4계열 | 힘으로KAMP펌프원인/누설량식별 |
| **Marco Becker**, Philipp Niemietz, Thomas Bergs (online2025-03-28/volume2026), Explainable neural network for time series-based condition monitoring in sheet metal shearing, JIM37(3):1247–1263 | [기관서지](https://publications.rwth-aachen.de/record/1009539),[출판사본문](https://link.springer.com/article/10.1007/s10845-025-02596-3). E1윤활/E3누락때문에E2/E4중심 | 기존 Becker J.는오류. 잠재설명을실기인과식별완료로확대금지 |
| C. Lessmeier, J. K. Kimotho, D. Zimmer, W. Sextro (2016), Condition Monitoring of Bearing Damage in Electromechanical Drive Systems by Using Motor Current Signals of Electric Motors: A Benchmark Data Set for Data-Driven Classification | [제공기관서지](https://mb.uni-paderborn.de/en/kat/research/bearing-datacenter). 베어링자료/운전조건배경 | 펌프누유검증이나parser/use HOLD해결 |
| MathWorks, Fixed-Displacement Pump (IL), 기술문서,열람2026-10-06 | [공식모델](https://www.mathworks.com/help/hydro/ref/fixeddisplacementpumpil.html). 압력차/회전/손실구분 | ZeMA고유배관이나KAMP실기사양의대체 |

문헌의 복잡한 모델이나 높은 성능을 예상치로 옮기지 않는다. P_e=a+bΔpQ와 차원 대조·게이트는 일반 원리와 로컬 제약에서 설계한 가설이며, 특정 인용 논문의 모델을 그대로 재현한 것은 아니다.

## 15. 완료 조건과 현시점 결론

설계 완료는 각 실험의 제조 문제→질문→비교→지표→제출 증거→RULE 연결과 선행 조건·실패·축소 규칙이 정의됐다는 뜻이다. 실험 완료가 아니다.

현재 높은 내부 성능에 비해 짧은 구간 coverage, 구현 정합성, 자동 재현의 실증이 부족하다. 이를 먼저 해결하고 동일 센서 대조로 외부 물리 구조의 추가 가치를 검증한다. 실제 고장확률, 날짜와 이상의 분리, 독립 설비 검증, KAMP 압력·유량 관측은 미해결이다.

감사시점 SHA-256:

| 파일 | SHA-256 |
|---|---|
| RULE.md | 58baa93cb61bf7ade9704faea9401f1d702ceb121c9be044da08944846467c58 |
| scripts/run_kamp_v2_k03.py | 34cf5104df890026beb3b50c30e736da3a4873770e80b6541d273e479ba1eedc |
| scripts/run_kamp_v2_k03_sensitivity.py | e7088695762ed1f45a147816bb99904736247b5b9e783c0ef8f2c4b972d6d912 |
| scripts/run_kamp_v2_k07.py | 8a40dcb556256d545eca9c1e44289a5af84770da076e3d1bcc0d21279d9c5d9b |

관련문서: [채점대응CSV](physics_residual_rubric_mapping.csv), [실험등록CSV](physics_residual_experiment_registry.csv), [작업로그](../logs/log_261006.md).
