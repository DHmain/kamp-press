# 외부 잔차 모델 검증 설계의 문헌 기반 타당성 검토

- 작성일: 2026-10-06
- 대상: `reports/external_residual_model_validation_design.md`
- 판정: **외부 데이터에서 방법의 재현성을 탐색하는 설계로 조건부 타당. KAMP 모델의 외부 일반화 또는 확인적 통계 검증으로는 불충분.**
- 이번 작업: 선행 논문 탐색, 접근 가능한 원문·초록 검토, 로컬 ZeMA 분할 구조 점검, 설계 보완. 성능 실험은 하지 않았다.

## 1. 탐색 방법과 근거 수준

예측 오차 기반 이상탐지, bearing-wise 분할, 운전조건 전이, 시계열 누수, anomaly scoring, point adjustment, 소수 cluster 추론, cross-validation 분산을 키워드로 탐색했다. 논문 원문·학회/저널 페이지·저자 저장소를 근거로 사용했다. 체계적 문헌고찰이나 모든 논문을 망라한 최신성·신규성 검증은 아니다.

Wheat(2024), Hewamalage(2022 preprint/2023 journal), Cameron & Miller(2015)는 접근 가능한 PDF의 관련 내용을 확인했다. Kim(2022), Garg(2021), Liu & Paparrizos(2024), Zhu & Laptev(2017), Malhotra(2016), Bengio & Grandvalet(2004)는 아래 원문 공개 페이지·초록 또는 확인 가능한 본문 범위에 근거한다. Garg PDF 접근 실패, PMC·OpenReview의 브라우저 확인 제한은 다른 1차 출처로 보완했다. 최근 2026년 bearing-wise 평가 논문도 검색되었으나 본문·출판일을 충분히 확인하지 못해 핵심 근거에서 제외했다.

## 2. 핵심 논문과 설계에 주는 의미

### [R1] Wheat et al., 2024, IEEE Access

**Impact of Data Leakage in Vibration Signals Used for Bearing Fault Diagnosis**, DOI 10.1109/ACCESS.2024.3497716. [저자 기관의 원문](https://prod-ms-be.lib.mcmaster.ca/server/api/core/bitstreams/464bbf81-0c76-4adc-9942-f07cc5a05954/content).

Paderborn을 포함해 분할 방식에 따라 진단 결과가 크게 달라지고 개체 서명이 평가를 왜곡할 수 있음을 연구한다. 기존 설계의 베어링 ID 분리, 기록을 넘지 않는 창, 개체와 운전조건의 별도 평가를 직접 뒷받침한다. 다만 이 논문은 본 제안의 정상 학습 VAR 잔차가 우수함을 증명하지 않는다. 본 연구에서는 ‘같은 창 무작위 분할의 높은 성능’보다 엄격한 ID 분할 결과를 우선해야 한다.

### [R2] Hewamalage, Ackermann & Bergmeir, 2023

**Forecast evaluation for data scientists: common pitfalls and best practices**, Data Mining and Knowledge Discovery 37, DOI 10.1007/s10618-022-00894-5. [저자 preprint 원문](https://arxiv.org/pdf/2203.10716).

시계열 비정상성, 전처리·분해·정규화의 누수와 평가 절차를 다룬다. 내부 교차 적합에서도 scaler를 내부 train에 재적합해야 하며, 확인된 시간 이력에는 과거 기반 rolling-origin을 적용하는 근거다. 그룹 분할과 시간 분할은 다른 질문에 답하므로 Paderborn 반복 번호를 실제 연속 시간으로 해석하지 않는 기존 원칙은 타당하다.

### [R3] Zhu & Laptev, 2017, ICDM Workshops

**Deep and Confident Prediction for Time Series at Uber**, DOI 10.1109/ICDMW.2017.19. [논문](https://arxiv.org/abs/1709.01907).

예측과 불확실성을 활용하는 이상탐지의 선행 사례다. 예측 기반 탐지라는 연구 방향의 근거로 쓸 수 있지만 산업 베어링·유압 시험에 대한 직접 근거는 아니다. AR/VAR의 효능은 별도로 검증해야 한다. 이 논문이 있다고 칼만필터나 Bayesian neural network를 추가할 필요는 없다.

### [R4] Malhotra et al., 2016, ICML Anomaly Detection Workshop

**LSTM-based Encoder-Decoder for Multi-sensor Anomaly Detection**. [논문](https://arxiv.org/abs/1607.00148).

미관측 부하·외부 요인 때문에 예측이 어려운 신호에서는 예측 오차 기반 탐지가 어려울 수 있음을 설명하고 정상 재구성 기반 대안을 제시한다. 정상 예측 잔차가 자동으로 오경보를 줄일 것이라는 가정에 대한 반대 근거다. 정상 validation 예측력, 조건 전이의 잔차 bias와 M0 대비 실패 조건을 추가했다. workshop/preprint이며 저널 논문과 근거 수준을 동일하게 표시하지 않는다.

### [R5] Garg et al., 2021, IEEE TNNLS

**An Evaluation of Anomaly Detection and Diagnosis in Multivariate Time Series**, DOI 10.1109/TNNLS.2021.3105827. [논문 공개 페이지](https://arxiv.org/abs/2109.11428).

모델과 오차 점수화 방식을 분리해 비교하며 점수화가 결과에 큰 영향을 줄 수 있음을 보고한다. 같은 탐지기·threshold 절차를 유지하는 M0~M4 설계를 지지한다. 반면 feature 차원·통계 중복·표본 가중이 다르면 순수한 VAR 효과로 결론내릴 수 없다. M0+D와 그룹 동일 가중 절차를 추가한 것은 이 문제를 다루기 위한 본 검토의 설계 판단이다. 논문의 dynamic scoring을 그대로 채택하면 이상 적응·미탐 문제가 생길 수 있으므로 현재는 고정 점수화를 유지한다.

### [R6] Kim et al., 2022, AAAI

**Towards a Rigorous Evaluation of Time-Series Anomaly Detection**. [AAAI 원문](https://cdn.aaai.org/ojs/20680/20680-13-24693-1-2-20220628.pdf).

point adjustment가 탐지 성능과 순위를 부풀릴 수 있음을 보여준다. 주실험에서 point adjustment 금지를 명시했다. 기록/개체의 ‘1회 이상 경보’는 보조 지표로 유지하되, 일부 경보를 전체 시점의 정탐으로 바꾸지 않는다. Paderborn의 전체 손상 기록은 실제 고장 발생 이벤트 시점을 제공하는 자료가 아니므로 실제 조기 탐지 시간의 근거가 되지 않는다.

### [R7] Liu & Paparrizos, 2024, NeurIPS Datasets and Benchmarks

**The Elephant in the Room: Towards A Reliable Time-Series Anomaly Detection Benchmark**. [공식 논문 페이지](https://proceedings.neurips.cc/paper_files/paper/2024/hash/c3f3c690b7a99fba16d0efd35cb83b2c-Abstract-Datasets_and_Benchmarks_Track.html).

데이터 무결성, 평가 지표와 통일된 비교 및 단순 통계 방법의 중요성을 강조한다. raw hash·manifest·공통 평가 단위·단순 기준선 유지가 적절하다. 논문의 VUS-PR 권고를 본 자료에 자동 대입하지 않는다. 모든 시점에 같은 손상 라벨이 있는 짧은 기록과 이벤트 범위가 있는 anomaly benchmark는 라벨 의미가 다르기 때문이다.

### [R8] Cameron & Miller, 2015, Journal of Human Resources

**A Practitioner's Guide to Cluster-Robust Inference**. [저자 원문](https://cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2015_February.pdf).

cluster 내부 상관과 소수 cluster에서의 추론 문제, pairs bootstrap의 한계를 다룬다. 창을 독립 표본으로 취급하지 않는 방향은 타당하지만 정상 베어링 6개에서 percentile bootstrap을 확정적 성공 기준으로 쓰기에는 약하다. 이 논문은 회귀 추론이므로 해당 기법을 비선형 모델 비교에 그대로 옮길 수 없다. 정상 개체별 효과와 제외 민감도를 주로 보고, bootstrap은 고정 예측 조건의 탐색적 구간으로 축소했다.

### [R9] Bengio & Grandvalet, 2004, JMLR 5

**No Unbiased Estimator of the Variance of K-Fold Cross-Validation**. [저널 원문](https://jmlr.org/papers/volume5/grandvalet04a/grandvalet04a.pdf).

학습 자료가 공유되는 CV 평가의 분산 추정에 일반적인 어려움이 있음을 보인다. 여섯 fold를 여섯 독립 실험으로 간주하거나 fold 표준오차만으로 확정적 유의성을 주장하지 않는다. 같은 test 베어링과 손상 ID의 반복 평가를 개체별로 먼저 집계하고, 기존 bootstrap이 재학습 및 threshold 재추정 변동을 포함하지 않음을 명시했다.

## 3. 기존 설계에서 유지할 사항

1. 외부 정상 자료의 계수 재학습을 ‘방법 재현’으로 명명하고 KAMP 모델의 직접 전이와 구분한다.
2. Paderborn 베어링 ID를 분리하고 조건 전이를 별도 평가한다. R1이 특히 직접적 근거다.
3. 정상 train 적합, 정상 validation threshold, 손상 test 전용과 파일 경계 reset을 유지한다.
4. 이전 값 유지·AR·VAR·결합의 소규모 ablation을 유지한다. deep model 추가는 현재 검토의 필수 보완이 아니다.
5. ZeMA 전력과 KAMP 전류, 단일 진동과 상·하부 진동을 동등하게 표현하지 않는다.
6. Fine Blanking의 16개 마모 앵커는 선택 분석이며 고장 라벨 수를 인위적으로 확대하지 않는다.

## 4. 발견 사항과 수정 내용

| 중요도 | 문제 | 영향 | 반영한 수정 |
|---|---|---|---|
| 주요 | 정상 ID 6개 bootstrap의 확정적 판정 | nominal coverage·비열등성 결론이 불안정 | 그룹 효과·fold 범위 우선, bootstrap은 탐색적·고정 예측 조건으로 표시 |
| 주요 | OOF 잔차와 full-train 모델 잔차의 불일치 | 정상 거리 분포·threshold의 일반화 불명확 | fold별 scaler 재적합, 원단위 잔차, bias/분산 진단, two-stage 민감도 |
| 주요 | ZeMA 정렬 modulo 6 분할 | validation/test 축압기 주변분포가 구조적으로 다름 | 수준 균형 제약 그룹 분할로 변경, 미관측 수준 전이는 별도 시험 |
| 주요 | 10 Hz 평균·RMS 집계만 평가 | 좋은 결과가 정보 손실 또는 집계 선택의 효과일 수 있음 | 원파형 특징 기준선, 블록 길이 민감도, 저속 특징 트랙 범위 명시 |
| 주요 | 예측 가능성이 검증되지 않음 | 정상 운전 변화 자체가 잔차 경보 유발 | 이전 값 대비 MAE/MSE, 잔차 bias/ACF, 조건별 정상 분포 추가 |
| 주요 | M4만 feature 차원 증가 | VAR 학습의 효과와 차분/특징 추가 효과 혼재 | M0+D 대조군과 공통 점수화 추가 |
| 주요 | 많은 조건·모델과 두 성공 경로 | 유리한 결과 선택 위험 | P1 M4-M0 주 비교 고정, 나머지 보조, 확인적 다중 검정 주장 제외 |
| 주요 | ZeMA 공정 단계·다른 부품 상태 혼입 | 펌프 누유 선택성이 불명확 | 같은 상태 조합 내 누유 비교, 동기화 확인 시 사이클 템플릿 대조군 |
| 경미 | 평균·SD·RMS 중복 | 공분산 점수의 과도한 중복 가중 | M0 평균·AC RMS로 축소 |
| 경미 | 그룹 길이·가중·ridge 정의 미확정 | 학습과 평가의 목표 분포 불일치 | 그룹 동일 가중, 목적함수·quantile 정의 추가 |

ZeMA 분할 문제는 논문 결론을 옮긴 것이 아니라 로컬 자료에 대한 직접 확인이다. 기존 순번 modulo 6에서 블록 0/2/4는 축압기 90/115, 블록 1/3/5는 100/130만 포함했다. train에는 모든 수준이 있어도 validation/test가 서로 다른 수준 집합이어서 calibration 차이가 체계적으로 섞인다. 균형 분할의 최종 manifest는 모델 실행 전 생성·검증해야 하며 이번에는 생성하지 않았다.

## 5. 추가로 권하는 실행 전 점검

### 필수

- Paderborn 원파형의 실제 표본화율·센서 위치·동기화·측정 파일 수와 중복을 감사한다. 공개 원문 [Lessmeier et al., 2016](https://mb.uni-paderborn.de/fileadmin-mb/kat/PDF/Veroeffentlichungen/20160703_PHME16_CM_bearing.pdf)과 실제 MAT 구조를 대조한다. 취득률을 일반 설명만으로 코드에 하드코딩하지 않는다.
- group 단위 표준화·가중 covariance의 정의와 구현을 고정한다. M0~M4에서 관측 종료시각·평가 그룹·warm-up 대상의 교집합을 검사한다.
- 정상 validation ID 한 개에 의존하는 threshold 안정성을 각 사전 fold에서 보고한다. 겹친 수백 창이 독립 정상 개체 수를 늘리지 않는다.
- 미래 표본 변경 불변성, fold별 scaler 출처, 경계 reset을 검증한다. KAMP 20점 창 내부 잔차와 외부 연속 잔차의 정책 차이를 명시하고 같은 구현 정책의 외부 보조 비교도 남긴다.
- 외부 자료를 보며 설계를 바꾼 시점과 hash를 기록한다. 기존 외부 EDA와 라벨 감사가 있으므로 ‘완전히 미공개된 시험자료’라고 표현하지 않는다.

### 선택

- 정상 score shift가 큰 경우 고정 threshold와 별도 정상 calibration 그룹을 사용하는 적응 threshold를 비교할 수 있다. 적응 결과를 무보정 전이 성능과 혼합하지 않는다.
- 자기상관·분산 변화가 강한 경우 소수의 robust 잔차 점수(예: train MAD 정규화 절댓값의 채널 최대)를 shrinkage 거리와 비교할 수 있다. 기본 예측기를 고정해 scoring 효과로 분리하고 이상 평가를 보고 가중치를 선택하지 않는다.
- 실제 onset이 없는 현재 자료에서는 onset 검증을 추가할 수 없다. 합성 offset/gain 스트레스는 지속 이상에 대한 one-step 예측의 흡수·회복 특성을 설명하는 보조 검사로만 사용한다.

## 6. 최종 판단과 허용되는 결론

수정된 설계는 **현재 보유 자료로 정상 예측 잔차의 추가 가치와 실패 조건을 평가하는 데 적절**하다. Paderborn의 엄격한 ID 분리와 조건 전이, ZeMA의 조건 조합 분리가 서로 다른 종류의 근거를 제공한다.

그러나 다음은 여전히 입증할 수 없다: KAMP 학습 계수의 외부 전이, KAMP 현장 오경보율, 실제 펌프 누유 원인, 실제 고장 선행시간, 여러 독립 유압 설비에 대한 일반화. 같은 환경 자료를 얻을 수 없다는 제약은 외부 benchmark의 높은 성능으로 없어지지 않는다.

문헌은 잔차 탐지라는 접근과 평가 통제를 뒷받침하지만 본 AR/VAR의 우수성을 보장하지 않는다. 신규성은 ‘잔차를 사용했다’가 아니라 **엄격한 개체·조건 분리에서 저속 다중 센서 잔차의 추가 가치를 검증하고, 부하·집계·점수화·이상 흡수의 실패 조건을 분리한 것**에 두는 편이 적절하다. 이것은 문헌과 자료 범위에서 도출한 연구 포지셔닝 제안이며 신규성을 확정한 체계적 조사 결과가 아니다.

판정: 조건부 통과(설계 수준). 실행 수준 누수·분할 통과와 효과 판정은 감사·manifest·실험 결과가 확보된 뒤 수행한다. 기존 KAMP Phase와 모델 성능 수치는 변경하지 않았다.
