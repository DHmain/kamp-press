# KAMP 중심 잔차 이상탐지 실험 Phase 설계 v2

작성일: 2026-10-06 KST  
설계 ID: `kamp-residual-v2`  
상태: **K00·K01·K02·K03·K04·K05·K06·K07 PASS (Paderborn 하위 트랙 HOLD)**  
목적: KAMP 정상·이상 자료에서 기본 특징, 다른 탐지 원리, 차분, 예측 잔차의 오경보·미탐 차이를 재현 가능하게 검증한다.

## 1. 이 문서의 역할과 적용 범위

이 문서는 [전체 재검토 보고서](../reports/experiment_design_reassessment_20261006.md)를 실행 단계로 구체화한 새 설계다. 과거 P00~P05, 외부 중심 EX00~EX07과 구분하기 위해 **K00~K07**을 사용한다. 기존 결과·원본·동결 manifest·receipt는 유지한다. 새 설계의 실행은 새 protocol과 run에 기록하며 기존 EX00 통과를 K00 통과로 자동 승계하지 않는다.

적용 근거는 [RULE](../RULE.md), [원 KAMP 계획](소성가공_이상조기탐지_실험계획.md), [검토의견서](실험설계_검토의견서.docx), [물리정보 연구설계](파인블랭킹_물리정보_연구설계.md), [기존 외부 설계](../reports/external_residual_model_validation_design.md), 관련 문헌·감사·오류 분석 및 두 [domain](../.agents/context/domain.md)·[external-state-validation](../.agents/context/external-state-validation.md) 맥락이다. RULE이 명시한 기존 KAMP 계획 우선 예외를 유지한다. 이 문서는 정상-only 계약을 지도학습 계약으로 변경하지 않는다.

이번 버전의 우선순위는 KAMP 모델 비교 → KAMP 오류·강건성 → 필요 시 한 종류의 외부 방법 재현 → 보고다. 외부 장치에서 재학습한 성능은 KAMP 가중치 전이, 현장 고장확률 또는 실제 고장 선행시간의 검증이 아니다. 같은 KAMP 환경의 추가 데이터 획득은 불가능하다는 조건을 유지한다.

## 2. 현재까지 확인한 사실과 미해결 사항

| 항목 | 확인된 상태 | v2에서의 처리 |
|---|---|---|
| KAMP 원본 | 정상20000행, 이상600행; 정상 완전 중복1행 제거 후 정상599/이상21구간 | 원본 불변·hash 재확인 후 감사 재사용 |
| KAMP 기본 분할 | 정상359/120/120구간, 이상21구간 평가 전용 | 유지 |
| 기존 유효 창 | 정상 전체1290창, 정상 평가263창, 이상36창·13구간 | 재현 기대치. 새 코드가 검증하기 전 고정 결과로 가정하지 않음 |
| 짧은 구간 | 이상8구간은 20점 창 생성 불가; 정상 구간 길이 최대50점 | 미관측을 정상/미탐으로 임의 대치하지 않음; 장기 추세 주장 제한 |
| 기존 P03~P05 | 오경보·포착·오류 사례 존재, rolling-origin 미완료 | 필요성 근거와 재현 참고용 |
| EX00 | `extres-prep-20261006-ex00` PASS | 환경·출처 이력만 선택 재사용 |
| EX01 | `extres-ex01-20261006-audit-v2` 전체 HOLD | KAMP PASS, ZeMA 경험적 범위 PASS를 트랙별 검토 |
| Paderborn | 32개 RAR, 2560개 MAT; 2559개 선택 센서 파싱 가능, 1개 실패 | 외부 실행 전 파싱 정책 해결 |
| Paderborn 중복 | 다른 개체 간 동일 선택 파형0, 같은 개체 내 중복 파형 묶음3 | 개체 단위 집계·중복 민감도 계약에 기록 |
| ZeMA | EPS1/VS1 각2205사이클 검사, 안정·누유 없음489; 독립 세션 미확인 | 이번 주실험에서 비활성 |
| FineBlanking | 총11923스트로크, 스트로크당10500표본, 마모 앵커16개 | 본 실험에서 제외; [축 정정](../reports/external_ex01_audit_erratum.md) 필수 참고 |
| 실행 환경 | `.venv-external`, Python3.12.10, 고정 의존성 설치 | [lock 파일](../requirements-external.lock.txt)과 실제 import 재확인 |

Paderborn 실패 기록은 `KA08/N15_M01_F10_KA08_2.mat`의 `TypeError: Expecting matrix here`다. 파서 호환성 문제인지 원자료 문제인지는 확정하지 않았다. 이를 조용히 정상 처리하거나 삭제하지 않는다. 기존 Python 부재 추정은 샌드박스 접근 제한으로 정정되었다. 호스트 Python 실행에는 환경의 접근 승인이 필요할 수 있다.

기존 KAMP 결과의 예: q=0.95에서 RMS 양방향은 FP29/263·TP25/36, 시간 특징 robust는 FP143/263·TP36/36, 전역 K=1은 FP2/263·TP31/36이었다. 이 차이는 탐지 설계 검토의 필요성을 보여준다. 실제 운전조건이 원인이라고 입증하지는 않는다. 기존 q=0.95 결과를 신규 q=0.99 성능과 동일 조건으로 비교하지 않는다.

## 3. 연구 질문과 범위 축소

| 질문 | 사전 비교 | 허용되는 결론 |
|---|---|---|
| Q1: 기본 특징에 잔차가 추가 정보를 주는가? | A2−B1 | 현재 개발 자료에서의 FPR·포착·F1 변화 |
| Q2: 개선이 단순 차분 또는 차원 증가 때문인가? | A2−A1, A1−B1 | 학습된 VAR 잔차의 추가 가치 또는 부재 |
| Q3: 다른 탐지 원리에서도 기본 특징이 유용한가? | B2−B1 | 동일 특징에서 거리와 isolation 방식의 차이 |
| Q4: 지속 변화가 잔차에 흡수되는가? | B1/A1/A2의 step·ramp·gain 시험 | 짧은 관측 구간 내 합성 변화 반응·한계 |
| Q5: 오류가 어디에 집중되는가? | 정상 시간 블록·센서 대리조건·정밀도별 FP/FN | 관측된 조건과 오류의 연관성 |

잔차의 우월성은 가설이며 전제하지 않는다. KAMP 기준선만으로 충분하거나 잔차가 오경보/미탐을 늘리는 결과도 유효하다. 실제 고장 원인·부품·남은 수명·선행시간·현장 고장률은 주장하지 않는다.

### 활성·비활성 목록

- 필수: 핵심 후보5개, 정상 rolling-origin3개, q 민감도, 센서 ablation, 정밀도 점검, 제한된 지속 변화 시험, 오류 분석·재현 보고.
- 선택: Paderborn P1 중심의 소수 후보·원파형 특징 대조. K00에서 실행 의도와 예산을 등록하고 기술적/사용조건 게이트로만 착수를 결정한다.
- 비활성: S0/S1/S2, AE, OCSVM, 지도 LightGBM/RF, PINN, Z-P/P-P/F-P, ZeMA 성능 실험, F 마모 모델, 장기 예측·CUSUM 추가 모델, 확률보정 학습.
- 비활성 후보는 성능을 본 뒤 같은 run에 추가하지 않는다. 필요하면 변경 이유를 적은 새 protocol과 run을 만든다.

## 4. 공통 데이터·시간·분할 계약

### 4.1 입력과 원본

KAMP 입력은 `AI0_Vibration`, `AI1_Vibration`, `AI2_Current`뿐이다. `TimeStamp`는 순서·경계·창 종료시각에만 사용한다. 라벨·파일명·행 번호·출처·구간 ID·시간 위치·저장 정밀도 잔차는 예측 입력이나 특징 선택에 쓰지 않는다.

원본은 읽기 전용이다. 시각·세 센서·라벨이 같은 중복만 파생 자료에서 제거한다. 원본 순서의 시간 역전은 별도 오류로 남기고 정렬로 숨기지 않는다. 0.1초 간격에서 절대오차1e−8초 이상 이탈하면 새 구간이다. 보간·경계 통과·짧은 구간 padding은 금지한다.

주 전처리는 기존 계획의 소수6자리 통일을 유지한다. 구현 시 기존 코드와 반올림 경계 사례를 대조해 정확한 규칙을 K00 config에 고정한다. 원래 정밀도는 사전 지정 민감도이며 정밀도 자체는 특징이 아니다. 단위가 미확인이면 압력·토크·누설률로 환산하지 않는다.

### 4.2 기본 분할과 창

정상 구간 시간순1~359 train, 360~479 validation, 480~599 test. 이상21구간은 전부 test다. 분할 후 trailing20점/hop10을 생성하고 경보시각은 창의 마지막 관측 시각이다. 명목2초 창이지만 첫–마지막 타임스탬프 차이는1.9초임을 구분한다.

공통 비교 key는 `(dataset, protocol_id, fold, segment_id, window_end)`다. 모든 핵심 후보의 공통 유효 창 결과와 후보별 전체 coverage를 함께 보고한다. 공통 key가 각 후보 유효 창의98% 미만이면 축소 범위·제외 이유를 공개하고 전체 대상 동등 비교를 HOLD한다. 98%는 기술적 비교 가능 기준이며 통계적 성공 기준이 아니다.

### 4.3 정상 rolling-origin

정상599구간을 시간순 `[120,120,120,120,119]`의 G1~G5로 고정한다. 정상 시간변화의 민감도만 확인한다.

| fold | train | validation | 정상 test |
|---|---|---|---|
| R1 | G1 | G2 | G3 |
| R2 | G1+G2 | G3 | G4 |
| R3 | G1+G2+G3 | G4 | G5 |

각 fold의 scaler·예측기·탐지기를 해당 train에서 다시 적합하고 해당 validation으로 threshold를 정한다. 이상 표본을 반복 투입하여 독립 정보량을 늘리지 않는다. 모든 R 결과는 정상 FPR·coverage·threshold 변동으로 보고한다. 이후 fold에서 이전 test가 train이 되는 것은 시간 확장 평가의 일부이며, 이 결과로 기본 분할 후보를 사후 튜닝하지 않는다.

### 4.4 열람 이력

전체 자료의 EDA와 이전 평가 결과가 이미 공개되었다. v2 run은 `prior_eda_access=true`, `prior_evaluation_access=true`, `post_hoc=true`, `change_reason=review_driven_redesign`를 기록한다. 이는 기본 split의 적합/선정 금지를 완화하지 않는다. 새 잠금 이후의 추가 변경은 다시 별도 run으로 분리한다.

## 5. 핵심 모델5개와 학습 계약

### 5.1 모델 정의

| ID | 입력 특징 | 점수/모델 | 비교 목적 |
|---|---|---|---|
| B0 | 상·하부 진동의 비중심 RMS 2개 | 기존 양방향 median/MAD 거리 | 과거 E01 연결용 기준선 |
| B1 | 세 채널 창 평균·AC RMS 6개(M0) | shrinkage 공분산 거리 | 주 통계 기준선 |
| B2 | B1과 동일 M0 | Isolation Forest | 다른 탐지 원리 |
| A1 | M0+채널별 차분 평균·AC RMS 6개 | B1과 같은 거리 | 차분·차원 증가 대조 |
| A2 | M0+VAR(3) 잔차 평균·AC RMS 6개 | B1과 같은 거리 | 주 잔차 후보 |

AC RMS는 창 평균을 제거한 신호의 RMS, 분산 ddof=0이다. A1/A2는 각20점 창 안에서 첫3점을 준비에 사용하고 t=3~19의17개 차분/잔차를 집계한다(0-based). A1도 19개 차분을 모두 쓰지 않고 A2와 지원 위치를 맞춘다. A2는 `r_t=y_t−y_hat_t`, 예측 입력은 t 이전3개 관측뿐이다. 창 밖의 과거나 미래는 요구하지 않는다.

B0는 기존 `rms_bidirectional`의 `center=median`, `scale=max(1.4826·MAD,1e−9)`, `score=sqrt(mean(z_j²))`를 재현한다. EX00의 신규 max-MAD와 다르므로 이름과 수식을 혼동하지 않는다. 재현 참고는 [기존 코드](../scripts/run_p03_e01_e04.mjs)다. q는 신규 주설정0.99로 다시 계산하며 q=0.95 결과는 역사적 재현 표로 따로 둔다.

### 5.2 제한된 기본 설정

- B1/A1/A2: train 특징 평균·표준편차(ddof=0)로 표준화하고 scale은 `max(std,1e−8)`로 고정한다. 상수 특징도 등록 차원에 유지한다. 표준화 후 표본 공분산 S(ddof=1)에 대해 `(1−α)S+α·tr(S)/d·I+1e−8·I`, **α=0.1 고정**을 사용한다. 점수는 학습 특징 중심과의 차이에 대해 선형 solve로 계산한 제곱 Mahalanobis 거리다. v1 α grid 탐색은 이번 버전에서 제거한다.
- B2: `n_estimators=200`, `max_samples=min(256,n_fit)`, `max_features=1.0`, `bootstrap=false`, `contamination="auto"`, `random_state=2026`, `n_jobs=1`. 입력 표준화와 fit 행은 B1과 같다. 이상 방향 점수는 `−score_samples`; 내장 predict/offset 임계값을 사용하지 않는다. [설치 버전의 공식 API](https://scikit-learn.org/1.6/modules/generated/sklearn.ensemble.IsolationForest.html)를 따른다.
- A2: 정상 train의 입력 채널 표준화 후 ridge VAR(3). 목적함수는 `mean_t(||y_t−b−Ax_t||²)+0.01||A||²`, 절편 무벌점이다. 동일 원시 target 행은 회귀 적합에서 한 번만 사용하고 중첩 창 때문에 중복 적합하지 않는다. 새로운 lag/λ grid는 없다.
- KAMP 주 학습·validation 분위수는 **유효 창 동일 가중**으로 통일한다. IF와 거리 모델 사이에 가중 방식 차이를 만들지 않는다. 구간 동일 가중 지표는 필수 보조 보고다. 외부 베어링 동일 가중 계약은 KAMP 계약과 분리한다.
- eps·무효 처리·특징 목록·seed는 K00에서 고정한다. validation/test에 맞춰 수치 하한을 조정하거나 clipping하지 않는다.

### 5.3 교차 적합과 비교 대상

잔차 탐지기를 예측기의 학습 내 잔차만으로 적합하지 않는다. 기본 정상 train359구간을 `[90,90,90,89]`의 시간순 T1~T4로 나눈다. T1로 T2, T1+T2로 T3, T1+T2+T3로 T4를 예측한다. 각 내부 예측기의 입력 scaler는 내부 과거 train에만 적합하고 예측을 원래 단위로 되돌린 뒤 잔차 특징을 저장한다.

**B1/B2/A1/A2의 탐지기 적합 행은 T2~T4의 공통 유효 OOF 창 key로 맞춘다.** B1만 전체359구간의 창을 사용하여 잔차 효과와 탐지기 표본 수 효과를 섞지 않는다. B0는 과거 연결용으로 전체 정상 train을 사용하되 이 차이를 표기하며 순수 ablation은 B1/A1/A2로 판단한다. 입력 예측기와 특징 탐지기의 train 범위는 별도 manifest에 남긴다.

최종 VAR 입력 scaler·회귀 계수는 정상 train359구간 전체로 재적합한다. 잔차 특징 탐지기는 OOF로 고정한 통계에서 추가 재적합하지 않는다. OOF/최종 예측기 잔차의 bias·분산 차이를 정상 train/validation에서 진단하고 한계로 보고한다. 차이를 test 재보정으로 해소하지 않는다.

rolling-origin 각 train에서도 시간순4블록(앞 블록부터 나머지 배분)으로 같은 내부 절차를 적용한다. 그룹/유효 창이 부족하면 해당 후보/fold를 HOLD한다. 랜덤 창 OOF로 대체하지 않는다.

## 6. 임계값·선정·평가 원칙

### 6.1 임계값과 경보

주 q=0.99, 보조 q=0.95/0.975. validation의 유효 점수 n개를 오름차순 정렬한 뒤 `ceil(q·n)`번째 관측값을 threshold로 사용한다. 경보는 `score > threshold`, 주 정책은 한 번 초과(P0)다. 연속2회 초과는 보조이며 구간 경계·미관측에서 reset한다. 같은 q가 test FPR1% 또는 conformal 보장을 뜻하지 않는다.

기본 fit/선정 단계에서 q를 성능에 따라 바꾸지 않는다. 모든 보조 threshold와 경보 정책도 test 개방 전에 잠근다.

### 6.2 연구용 참조 모델과 결과 해석

**B1을 사전 지정한 연구용 참조 구현으로 고정한다.** 이는 가장 탐지력이 좋다는 선언이나 배포 선정이 아니다. 정상 validation에서는 유한값·비퇴화 점수·coverage·임계값 산출 가능성을 확인한다. B1이 실패하면 참조 모델 선정은 HOLD하며 평가 F1을 보고 다른 후보로 바꾸지 않는다. B0는 역사적 참조로 남는다.

A2−B1과 A2−A1은 모델 선정과 무관하게 전부 보고한다. 정상 validation FPR 최소화로 후보를 자동 순위화하던 v1 규칙은 폐기한다. 정상 자료만으로 미탐 최적화를 할 수 없으므로 최종 보고서는 사전 참조 선택 근거, 후보별 평가 결과, 현장 검증 전 한계를 구분한다. 평가 후 배포 후보를 제안한다면 post_hoc 제안이며 그 선택 모델에 대한 독립 시험 성능이라고 표현하지 않는다.

### 6.3 필수 결과와 불확실성

TP/FP/TN/FN, precision·recall·F1, 정상 창 FPR, 이상 창 포착률, 구간 동일 가중 오류율, 유효/전체 구간 coverage, 계산시간을 함께 보고한다. 분모0의 precision/recall은 NA다. 양성 정답이 있고 TP=0이면 F1=0; 양성 정답이 없는 평가에서는 F1=NA다. AP와 ROC-AUC는 제공 표본의 보조 지표다.

point adjustment는 금지한다. 일부 창 경보를 전체 구간 정탐으로 바꾸지 않는다. 13개 유효 이상 구간은 독립 고장13건이 아니며, 미평가8구간을 정상 또는 성공으로 채우지 않는다. 보조 bootstrap을 사용하면 같은 구간을 두 후보에서 함께 재표집하고 seed2026·2000회로 고정한다. 같은 파일의 시간 의존성을 고려해 이를 탐색적 민감도로만 부른다. fold별 표·시간 블록 변화가 주 근거다.

−5 pp/+1 pp를 성공 승인선으로 사용하지 않는다. 효과 방향·크기·조건별 반전·trade-off를 보고한다. 통계적 비유의성을 동등성이나 효과 없음으로 해석하지 않는다.

관측 지원시간은 유효 창의 `[첫 시각, 마지막 시각+0.1초)` 구간 합집합으로 명시한다. 경보 가능 노출은 각 구간 첫 유효 점수 종료시각부터 마지막 관측+0.1초까지의 합집합으로 별도 정의한다. 경보 episode rate에는 후자를 사용하고 짧은 노출시간 때문에 현장 시간당 빈도로 일반화하지 않는다. 과거의 창 수를 초로 취급한 계산은 재사용하지 않는다.

## 7. Phase 개요

| Phase | 목적 | 핵심 입력 | 핵심 산출물 | 현재 상태 |
|---|---|---|---|---|
| K00 | v2 계약·변경 이력 고정 | 본 문서·RULE·기존 결과 | protocol_v2, registry, reuse plan | PASS; Paderborn HOLD |
| K01 | KAMP 감사·split 재사용 검증 | EX01 KAMP 산출물·원본 | v2 입력/구간/split manifest | PASS (KAMP 전용) |
| K02 | E00·특징·인과성 검증 | K01 manifest | 창/특징 계약·구현 검사 | PASS (`kamp-v2-k02-20261006-180000`) |
| K03 | 정상 train 학습 | K02 검증·train | 5후보 모델·OOF·fit manifest | PASS (`kamp-v2-k03-20261006-190000`) |
| K04 | 정상 검증·잠금 | K03 모델·validation | threshold·research reference·lock | PASS (`kamp-v2-k04-20261006-200000`) |
| K05 | 고정 KAMP 평가 | lock·test | F1/FPR/coverage·rolling 표 | PASS (`kamp-v2-k05-20261006-221500`) |
| K06 | 오류·강건성·선택 외부 | K05·등록 목록·보완 K03/K04 lock | 조건별 오류·스트레스·ablation·precision·외부 표 | PASS (`kamp-v2-k06-20261006-234500`; Paderborn HOLD) |
| K07 | 보고·재현·활용 | 모든 receipt·결과 | 최종 보고·평가항목 증거표 | PASS (`kamp-v2-k07-20261007-000000`; Paderborn HOLD) |

K00→K01→K02→K03→K04→K05→K06→K07 순이다. 단계별 PASS는 계약·재현·산출물의 완결성을 뜻한다. 잔차 성능이 나쁘다는 이유로 기술적 Phase를 FAIL 처리하지 않는다. 상태는 NOT_STARTED/RUNNING/PASS/HOLD/FAIL/SKIP로 기록하고 필수 KAMP와 선택 외부를 구분한다.

### K00 — v2 계약과 변경 이력

**진입:** 본 문서·상위 규칙·현재 환경과 과거 산출물 접근 가능.

1. `protocol_id=kamp-residual-v2`, 새 run ID, 5개 핵심 후보, 보조 실험 상한, 입력/라벨 역할과 모든 설정을 등록한다.
2. v1→v2 변경표에 KAMP 우선, IF 추가, 상태/물리 트랙 비활성, α 고정, 참조 B1 사전 지정, KAMP 동일 창 가중, 공통 OOF fit key를 명시한다.
3. 과거 자료·평가 열람 이력, post_hoc=true, 실제 확률 요구 미충족을 기록한다. 새 계약이 과거 결과를 새 독립 증거로 바꾸지 않는다.
4. `.venv-external` 실제 import와 고정 버전을 확인한다. 기존 P/EX 스크립트를 v2 실행기로 오인하지 않도록 명령과 미구현 항목을 구분한다.
5. 선택 외부는 Paderborn만 등록한다. 기술적 게이트 통과 시 KAMP 핵심 결과 뒤 실행하되 KAMP 성능이 유리한지 여부로 외부 실행을 선택하지 않는다.

**산출물:** `protocol_v2.json`, `candidate_registry.csv`, `change_log.md`, `reuse_plan.json`, `environment.json`, `rubric_evidence_plan.csv`, `phase_receipts/K00.json`.

**PASS:** 모호한 수식/설정/활성 여부가 없고 환경 확인·변경 출처가 고정됨. **HOLD:** 계약 충돌·환경 미확인. **금지:** 실제 실험 없이 기존 EX00 PASS 복사.

### K01 — KAMP 감사 재사용과 분할 동결

**진입:** K00 PASS.

1. EX01 v2 receipt·출력 hash·KAMP 원본 hash·중복·구간·분할을 검증한다. 전체 EX01 HOLD와 KAMP PASS를 별도로 확인한다.
2. 정상359/120/120, 이상21 test-only, 원시 행/구간 교집합0, 시간 역전·파싱 오류0을 재확인한다. 기존 split의 `evaluation` 명칭을 `test`로 바꿀 경우 값 의미와 대응표를 남긴다.
3. 정상 rolling-origin G1~G5와 내부 T블록 정의를 manifest로 만든다. 원본 순서를 보존하고 분할 변경 없이 구간을 추적한다.
4. F 축 정정·Paderborn 파싱 오류는 외부 이슈 장부로 연결한다. F 전체 행렬은 주 실행에서 재감사하지 않는다.

**산출물:** `input_manifest.json`, `segment_manifest.csv`, `split_manifest.csv`, `rolling_origin_manifest.csv`, `reuse_verification.json`, `audit_report.md`, `phase_receipts/K01.json`.

**PASS:** KAMP 감사와 모든 분할 추적 확인. **HOLD/FAIL:** KAMP hash 변경·구간 불일치·분할 혼입. 외부 파싱 HOLD만으로 KAMP 단계를 차단하지 않는다.

### K02 — E00·특징·인과성 검증

**진입:** K01 PASS. 모델 성능 학습 전에 완료한다.

1. 20점/hop10, 원시 행 추적, 경계 reset, 첫3점 준비·17잔차와 A1/A2 지원 위치를 검증한다.
2. M0·B0 RMS·AC RMS·차분 정의를 작은 수동 계산 사례와 대조한다. 기존 PSD의 평균 제거/periodic Hann/nfft20/단측 정규화/Parseval을 검증한다. PSD는 기존 E00 재현·진단용이며 핵심5개 후보에 임의 추가하지 않는다.
3. 미래 관측 변경 시 과거 특징/점수 불변, 다른 구간 추가 시 현재 구간 불변, 라벨/ID 변경 시 특징 불변을 검사한다.
4. 전처리의 fit/transform 경계를 검사한다. 이상/평가 자료의 평균·분산·정밀도 정보가 적합에 들어가지 않게 한다.
5. stress의 개입 시점·채널·크기·최소 길이·측정 범위를 잠금 준비 목록에 등록한다. 작은 파형을 이어 붙여 긴 열화 이력을 만들지 않는다.

**산출물:** `window_manifest.csv`, `feature_schema.json`, `comparison_keys.csv`, `e00_report.md`, `causality_checks.json`, `stress_registry.json`, `phase_receipts/K02.json`.

**PASS:** 의미 있는 경계/인과성/PSD 검사 통과. **FAIL:** 미래·경계·metadata 누수. **HOLD:** 창/반올림 재현 불일치 원인 미해결.

### K03 — 정상 train 전용 학습

**진입:** K02 PASS.

1. B0와 공통 OOF fit 행의 B1/B2/A1/A2를 5절대로 학습한다. 모든 fit 행 ID와 사용 원본 범위를 모델별로 남긴다.
2. VAR 내부 scaler/예측기, OOF 잔차 단위 복원, 최종 정상 train 재적합을 분리한다. residual detector에 test 잔차를 넣지 않는다.
3. R1~R3 모델도 해당 train만으로 적합한다. 설정은 기본 실험과 같고 fold별 튜닝을 하지 않는다.
4. 기본 분할에서 상·하부 진동만/전류만/전체의 사전 센서 ablation은 B1/A2에 한정한다. 정밀도 민감도도 기본 분할 B1/A2에 한정하며 원래 정밀도의 정상 train으로 같은 OOF 절차를 다시 적합한다. 각각의 정상 validation으로 같은 q 규칙의 threshold를 K04에서 잠근다. 원래 정밀도와 6자리 통일 결과는 같은 창 key로 비교하며 반올림의 파이프라인 전체 효과로 해석한다. ablation과 정밀도를 교차 조합하지 않는다. 이미 존재하는 전체·6자리 모델은 중복 학습하지 않는다.
5. 모델·scaler·특징 통계·fit 실패·시간/메모리·수치 안정성·OOF/최종 차이를 저장한다. 성능 개선을 이유로 예산을 늘리지 않는다.

**산출물:** `models/`, `fit_manifest.json`, `oof_predictions.csv`, `training_diagnostics.csv`, `model_failures.csv`, `phase_receipts/K03.json`.

**PASS:** 필수 모델의 정상 train 출처·유효 적합·저장 재현 확인. 실패 후보가 있으면 지정 비교를 HOLD하고 이유를 남긴다. 실패 모델을 결과표에서 숨기지 않는다.

### K04 — 정상 validation과 잠금

**진입:** K03 PASS 또는 명시된 축소 비교 승인 근거. 필수 비교 축소는 새 protocol에 남긴다.

1. 계수/scaler를 변경하지 않고 validation에서 q별 threshold와 경보 정책을 계산한다. rolling fold도 각각의 validation만 쓴다.
2. B1의 참조 적합성을 수치·coverage·비퇴화 관점에서 확인한다. validation FPR 최저 후보를 최종 승자로 선정하지 않는다.
3. 기본5개·ablation·정밀도·stress·외부 실행 목록과 출력/제외 규칙을 모두 동결한다.
4. `selection_lock.json`에 split/모델/scaler/특징/threshold/정책/보조 목록의 hash, 참조 B1, 열람 이력과 잠금 시각을 기록한다.

**산출물:** `validation_predictions.csv`, `thresholds.json`, `reference_model_rationale.md`, `selection_lock.json`, `phase_receipts/K04.json`.

**PASS:** 정상 validation 출처와 잠금 확인. **FAIL:** 이상 test를 이용한 선정·보정. **HOLD:** validation 점수 부족·퇴화·참조 실패. 정상 percentile을 고장확률로 출력하지 않는다.

### K05 — 동결된 KAMP 평가

**진입:** K04 PASS와 모든 잠금 hash 일치.

1. 기본 test를 추론한 뒤 평가 라벨을 결합한다. 원본 라벨은 join/집계 전용이다.
2. 6절의 지표·분자/분모·공통 coverage를 계산한다. 5개 후보 전체와 A2−B1/A2−A1/B2−B1을 보고한다.
3. R1~R3의 정상 FPR·그룹별 변화·threshold 변동을 제시한다. 정상359/120/120 기본 결과와 합쳐 하나의 독립 시험으로 만들지 않는다.
4. 오경보·포착 trade-off를 기술하고 잔차가 나쁜 경우에도 그대로 보고한다. 평가 최고 F1을 기준으로 잠금된 참조 모델을 바꾸지 않는다.

**산출물:** `predictions.csv`, `confusion_counts.csv`, `metrics_by_model.csv`, `metrics_by_segment.csv`, `rolling_origin_results.csv`, `paired_effects.csv`, `evaluation_report.md`, `phase_receipts/K05.json`.

**PASS:** 잠금 준수·전체 비교·누락 공개. **FAIL:** 평가 후 모델/threshold 수정. 개선 여부는 결과이며 Phase 통과 조건이 아니다.

### K06 — 오류·강건성 및 선택 외부 재현

**진입:** K05 PASS. 여기서 새 후보를 발명해 같은 평가 자료에 최적화하지 않는다.

**필수 KAMP 오류 분석:** 센서 ablation, 전류/진동 크기와 관계, 정상 시간 블록, 정밀도 통일 전후를 비교한다. 조건 구간 경계는 정상 train 분위수로 정하고 ID/시간은 분석용으로만 쓴다. 오류 사례는 모든 FP/FN 목록과 사전 정한 정렬(예: score−threshold, 동률 시 종료시각)을 제공한다. 대표 사례만 골라 성공을 강조하지 않는다.

**지속 변화 시험:** 기본 분할 B1/A1/A2를 대상으로 정상 test에서 길이40점 이상인 구간만 사용한다. 개입 시작은 0-based 인덱스20, 단일 채널씩 step ±0.5σ(6종), ramp +0.5σ(3종), gain1.05(3종), 총12종이다. σ는 해당 정상 raw train 채널의 표준편차(ddof=0)이며 test로 다시 추정하지 않는다. ramp는 인덱스20~29에서 `0.5σ·(t−19)/10`을 더하고 이후 0.5σ를 유지한다. gain은 개입 이후 해당 채널 원신호에1.05를 곱한다. 그 전 입력은 원래대로 보존하고 모든 후보·threshold를 고정한다. σ=0인 가산 개입은 무효로 표시하여 비교 분모에서 제외한다.

개입 전/첫 개입 후/마지막 유효 창 점수와 경보 변화를 원본 대응 창과 비교한다. 해당 구간이 없으면 NA/SKIP 이유를 적는다. 최대50점이라는 현재 관측 범위에서 장기 드리프트 흡수 시간이나 조기 고장 선행시간을 검증했다고 쓰지 않는다. 합성 변화에는 실제 고장 F1을 부여하지 않는다. 길이가 부족하다고 구간을 연결하거나 padding하지 않는다.

**선택 Paderborn:** 아래 8절의 게이트·범위에 따라 별도 dataset run에서 실행한다. KAMP의 성능 좋고 나쁨으로 실행 여부를 바꾸지 않는다. 외부 오류는 외부 SKIP/HOLD로 보존하고 필수 KAMP 보고를 완료할 수 있다.

**산출물:** `ablation.csv`, `condition_errors.csv`, `error_case_manifest.csv`, `stress_results.csv`, `precision_sensitivity.csv`, 선택 `external_replication/`, `phase_receipts/K06.json`.

**PASS:** 필수 오류/강건성과 모든 선택 항목의 실행·보류 이유 공개. **FAIL:** 사후 조건 경계·후보·threshold 튜닝. **HOLD:** 오류 추적 또는 공통 비교 대상이 재현되지 않음.

### K07 — 최종 보고·재현·사용안

**진입:** 필수 K06 PASS. 외부 선택 트랙은 완료 또는 명시적 SKIP/HOLD로 정리 가능.

1. 데이터 이해15, 모델 개발40, 영향·오류15, 현장 활용10, 창의성10, 재현10의 증거 파일을 연결한다. 실제 이상확률 항목은 미충족으로 명시한다.
2. 사전 참조 모델과 평가상 비교 결론을 구분하고, 기존 q=0.95 결과와 신규 q=0.99 결과를 분리한다.
3. 원본 hash→감사 재사용→창→정상 학습→잠금→추론→보고의 실제 자동 실행 진입점을 제공하고 재실행한다. 구현되지 않은 CLI나 미실행 테스트를 완료라고 쓰지 않는다.
4. split/fit scope/threshold/경보 결과 동일성을 확인한다. 실수 연산 허용오차는 test 결과를 보기 전에 고정한 값을 사용한다. 환경·코드 snapshot·실패 기록을 포함한다.
5. 현장 활용은 관측 공백 표시, 경보 근거, 점검 우선순위와 작업자 확인으로 제한한다. 실제 고장확률 %, 원인 확정, 자동 설비 제어, 유지보수 시점 추천으로 확대하지 않는다.

**산출물:** `final_report.md`, `rubric_evidence.csv`, `reproducibility_report.md`, `field_use_proposal.md`, `artifact_index.csv`, `phase_receipts/K07.json`.

**PASS:** 결과/한계/미충족과 실제 재현 확인. **HOLD:** 자동 재현 미실행·출처 불명. 반증 결과도 정직하고 재현 가능하면 보고 단계는 PASS다.

## 8. 외부·상태 추정·확률화의 별도 경계

### 8.1 Paderborn을 실행하는 경우

KAMP 모델의 계수를 옮기지 않고 외부 정상 자료로 재적합한다. 정상6개에서 기존 P1 순환 train3/validation1/test2와 손상26개 test-only를 유지한다. 분할·단위·시간축·중복·라이선스를 확인하고, 파싱 실패1건은 원본 불변 원인 조사 또는 성능 열람 전 명시적인 제외 계약으로 처리한다. 제외할 경우 분모·조건·개체 coverage를 공개하고 새 audit receipt를 만든다. 현재 HOLD를 자동 해제하지 않는다.

최소 비교는 외부의 집계 M0 거리, M0+차분 거리, M0+VAR 잔차 거리, 원파형 특징 거리4개다. 원파형 특징은 진동 AC RMS·첨도·crest factor와 전류2채널 AC RMS로 고정한다. 분산0/분모0 처리는 정상 train 출처로 정한다. 동일 원시 시간 지원과 종료시각으로 맞추고 주 거리 설정을 통일한다.

0.1초 mean/AC RMS 집계는 파형의 고주파 에너지를 일부 보존하지만 주파수 위치·충격 형상 정보를 잃는다. lag3+유효 잔차10개는13개 집계 블록의 지원을 가지므로 원파형 대조도 같은 명목1.3초를 사용한다. 실제 MAT의 XIndex 시간축으로 블록을 만들며 fixed6400점이나 일정 취득률을 가정하지 않는다. 간격·단조성·블록 완결성 정책을 외부 계약에서 잠근다.

주 보고는 개체별 FPR/포착·fold 범위·실패 조건이다. P2/P3, N=2 대3, bootstrap은 이번 최소 실행에서 비활성이다. 확대 시 새로운 계약으로 등록한다. 현재 test2/validation1 분할에서 train N=4는 불가능하며, 표본 수만 바꾸었다고 주장하면서 test 개체 수를 바꾸지 않는다. 소수 그룹 결과는 확인적 비열등성이나 KAMP 현장 일반화 근거로 사용하지 않는다.

데이터 출처와 라이선스: [Paderborn CC BY-NC 4.0](https://mb.uni-paderborn.de/en/kat/research/bearing-datacenter), [ZeMA/UCI CC BY 4.0](https://archive.ics.uci.edu/dataset/447/condition+monitoring+of+hydraulic+systems), [Dataverse metadata의 CC0 1.0](../data/external/dataverse_files/metadata.json). Paderborn의 실제 참가/공개 목적이 조건에 맞는지 확인하고 미확인 시 외부 게이트를 HOLD한다. 공개 다운로드 자체를 모든 목적의 사용 허가로 해석하지 않는다.

### 8.2 상태 추정과 물리정보

S0는 일정 이득에서 EWMA와 대응하지만 혁신은 일반적으로 단순 차분과 같지 않다. Q/R·초기화·창 reset에 따라 차이가 생긴다. 그럼에도 이번 최소 질문에는 A1/A2가 우선이므로 S0/S1은 비활성이다. 향후 활성화 시 정상 train Q/R 적합, prior innovation, 고정 파라미터·순방향 상태 갱신, 수치 안정성, 공통 지원·coverage의 별도 계약이 필요하다.

압력·누설·강성·실제 부하·마모를 잠재 상태 이름으로 붙이지 않는다. 물리정보 문서는 센서 의미·관측 부족·단계 매핑·해석 한계의 근거로 활용한다. 식별되지 않은 물리 방정식을 추가하는 근거로 쓰지 않는다. F 축 정정과 희소 앵커는 부록에 보존한다.

### 8.3 확률화

이번 출력은 이상점수·정상 기준 순위·경보다. 실제 고장확률은 미검증이다. 정상 CDF·sigmoid를 확률보정으로 부르지 않는다. 이상 라벨을 보정 학습에 사용하는 것은 현행 계약에 없다.

별도 라벨 보정 연구를 선택하려면 RULE/연구 범위 변경, base fit·calibration·test의 그룹 분리, 양쪽 클래스와 유효 독립 단위, 표집 비율과 출처 혼입 검토가 먼저다. 기존 평가를 재분할해도 새 미공개 검증은 아니다. 현재13개 유효 이상 구간·36창에서 isotonic/Platt의 신뢰성이나 현장 발생률을 보장할 수 없다. 보정 연구를 하더라도 표본 라벨 확률과 현장 고장확률을 구분한다.

## 9. 산출물·재사용·책임 계약

새 실행 경로는 `artifacts/kamp-v2-<timestamp>/`다. protocol_id, run_id, dataset, model_id, fold, split_id를 명시하고 각 K receipt는 부모 receipt hash·입력/출력 hash·code snapshot/hash·환경·명령·seed·fit/selection scope·상태·실패/제외 사유를 포함한다. epoch가 없는 모델은 `epoch=null, reason=not_applicable`로 기록한다. 단순히 git이 없다는 이유로 코드 버전을 생략하지 않는다.

기존 EX01 KAMP 데이터·split은 검증 후 reuse mapping으로 연결한다. F 오류가 포함된 전체 summary를 그대로 새 정답 manifest로 복사하지 않는다. 과거 P02 E00와 P03~P05 점수는 기존 규칙 재현·설명용이며 새 model/threshold 성능의 대체물이 아니다. 기존 scripts/external_*는 v1 도구이고 IF·v2 선정·가중 규칙을 구현한 것으로 간주하지 않는다.

데이터 감사·분할, 특징·모델, 누수·평가 검토, 최종 보고의 산출물 책임을 구분한다. 이는 자동 하위 에이전트 실행 지시가 아니다. 관련 스킬은 `data-audit`, `segment-split-evaluation`, `leakage-and-causality-review`, `residual-model-validation`, `external-validation-contract`, `experiment-reporting`이며 K Phase의 정의와 현재 사용자 지시를 우선한다. 기존 P00~P05 전용 phase checker를 K Phase 통과 도구로 사용하지 않는다.

## 10. 근거와 즉시 다음 행동

문헌은 분할·평가·해석·구현의 근거이며 잔차 개선을 보증하지 않는다. 기존 [문헌 검토](../reports/external_residual_model_validation_literature_review.md), [물리 통합 검토](../reports/external_residual_physics_integration_review.md), [전체 재검토](../reports/experiment_design_reassessment_20261006.md)의 원문 연결을 따른다. 개체 분할과 다양성은 [Vieira et al.](https://arxiv.org/abs/2509.22267), 정상 학습 AE의 예는 [Ahmad et al.](https://arxiv.org/abs/2101.11539), 보정 조건은 [공식 calibration 문서](https://scikit-learn.org/stable/modules/calibration.html)를 참고한다. 다른 연구의 AUROC/F1을 본 실험의 예상 성능으로 가져오지 않는다.

**K06과 K07은 PASS다.** 보완 K03/K04에서 8개 sensor-ablation 및 B1/A2 original-precision의 fit/validation threshold를 고정한 뒤, 기존 K04/K05 test lock으로 모두 평가했다. K07은 receipt chain, 최종 보고서, rubric evidence, 재현성 보고서, field-use proposal과 37개 artifact hash index를 생성했다. Paderborn은 사용 목적/parser gate 미해결로 명시적 HOLD이며 KAMP PASS를 차단하지 않는다.
