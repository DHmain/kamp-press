# KAMP 잔차 기반 프레스 이상탐지: 전 단계 실행 결과와 문헌 근거를 통합한 논문 보고서

## 국문 요약

본 논문은 KAMP 잔차-v2 프레스 이상탐지 실험의 K00–K07 전 과정을 분석하고, 프로젝트 수행 중 검토한 이상탐지·시계열 평가·센서 진단·소성가공 및 물리정보 문헌을 결과 해석의 근거로 연결한다. 실험은 `AI0_Vibration`, `AI1_Vibration`, `AI2_Current` 세 센서만 사용하고, 연속 구간 단위 시간순 분할, 20표본 창과 10표본 hop, 정상 학습 전용 적합, 정상 validation 전용 임계값 잠금, 동결 test 평가를 적용했다. 최종 K05 test는 정상 263창과 이상 36창, 총 299창이었다.

가장 의미 있는 결과는 다음과 같다. 첫째, B1 기준 모델은 정상 false positive 0건, 이상 window capture 100%, F1=1.000, 이상 구간 coverage 13/13을 기록했다. B2도 F1=0.957과 13/13 구간 coverage를 보였고, A1과 A2는 각각 정상 FPR 0.38%, 0.76%에서 이상 capture 100%를 달성했다. 둘째, 센서 제거 실험은 센서 구성의 영향이 크다는 점을 보였다. B1 current-only는 F1=0.730, capture=0.639로 저하된 반면 B1 all은 F1=1.000이었다. 다만 이 수치는 test에서 variant를 선택하기 위한 근거가 아니라 사전 등록된 민감도 결과다. 셋째, B1/A2의 원 정밀도와 6자리 반올림 결과는 score correlation이 사실상 1.000으로 나타나 이번 데이터·구현에서는 정밀도 차이가 실질적 영향을 주지 않았다. 넷째, K05와 K06의 초기 HOLD는 성능 실패가 아니라 rolling-origin 및 sensitivity fit/threshold 산출물의 부재 때문이었고, 보완 산출물 생성 후 동일 잠금을 유지한 재실행으로 PASS가 되었다. 다섯째, Paderborn 외부 검증은 permitted-use/parser gate 미해결로 HOLD이며 KAMP 내부 결과의 외부 일반화 근거로 사용하지 않았다.

따라서 본 연구가 지지하는 결론은 “고정된 내부 KAMP split에서 정상-only 잔차 기반 절차가 재현 가능하게 평가되었고, B1 및 일부 다중 센서 변형이 높은 탐지 성능을 보였다”이다. 반대로 현장 고장확률, 물리적 고장 원인, 고장 선행시간, 다른 설비로의 전이성은 입증되지 않았다.

## 논문 본문

## Abstract

This report analyzes the complete KAMP residual-v2 procedure from contract and data audit through final reproducibility reporting. The experiment evaluated five pre-registered detector families on three press signals—`AI0_Vibration`, `AI1_Vibration`, and `AI2_Current`—using contiguous segment splits, 20-sample windows, 10-sample hops, normal-only fitting, validation-only threshold locking, and a frozen test evaluation. The final chain completed K00–K07 with PASS receipts, while the optional Paderborn external track remained explicitly HOLD because its permitted-use/parser gate was unresolved.

The final K05 test contained 299 windows: 263 normal and 36 anomalous. B1 achieved window-level F1 1.000 with zero normal false positives and detected at least one window in all 13 anomaly segments eligible for 20-sample windowing; eight of the 21 manifest anomaly segments were shorter than 20 samples and were not evaluable under this contract. B2 achieved F1 0.957, B0 0.820, A1 0.986 with 0.38% normal-window FPR, and A2 0.973 with 0.76% FPR. These are results on the declared offline split, not deployment performance or fault probabilities. K06 sensitivity analysis evaluated all eight sensor-ablation variants and both original-precision controls after locks were fixed; no variant was selected from test performance.

## 1. Objective and scope

The objective was to determine whether a reproducible, leakage-controlled residual/anomaly-detection workflow could distinguish abnormal press behavior from normal operation using the three declared sensor inputs. The work was designed to support early anomaly screening, not to establish physical fault causality, exact failure time, remaining useful life, or a calibrated probability of failure.

The scope was deliberately restricted:

- Model inputs were `AI0_Vibration`, `AI1_Vibration`, and `AI2_Current`.
- Timestamp and segment structure were used for ordering and evaluation, not as model predictors.
- Labels and equipment state were withheld from fitting and threshold selection.
- The final test was evaluated only after models and thresholds were frozen.
- External Paderborn validation was treated as a separate optional track.

## 2. Phase procedure and execution history

The procedure was executed as K00–K07. The receipts and logs show both successful execution and the points where the protocol correctly stopped for missing evidence.

| Phase | Purpose | Outcome and interpretation |
|---|---|---|
| K00 | Contract, environment, scope, and external-track rules | PASS; Paderborn subtrack remained gated separately |
| K01 | Raw-data audit, duplicate handling, segment and split manifest | PASS; contiguous train/validation/test structure fixed |
| K02 | Window construction and feature/data validation | PASS; 20-sample windows and common support established |
| K03 | Normal-train model fitting and OOF diagnostics | PASS; B0/B1/B2/A1/A2 fitted without test use |
| K03 rolling | Rolling-origin supplemental fits | PASS; R1/R2/R3 artifacts supplied the evidence initially missing from K05 |
| K04 | Normal-validation threshold and selection lock | PASS; q=.99 primary with q=.95/.975 sensitivity thresholds |
| K05, first two runs | Frozen test evaluation | HOLD; rolling-origin evidence was absent, not because test results were poor |
| K05 final | Re-evaluation after rolling supplementation | PASS; fixed test predictions and rolling checks complete |
| K06 first run | Error, stress, ablation, and precision analysis | HOLD; required pre-locked sensitivity artifacts were absent |
| K03/K04 sensitivity | Eight ablation fits plus B1/A2 original-precision fits and validation locks | PASS; all 10 variants pre-registered and locked |
| K06 final | Re-evaluation using fixed K04/K05 lock | PASS; all variants evaluated, no test-based selection |
| K07 | Final report, reproducibility chain, and use proposal | PASS; 37 artifacts indexed by SHA-256 |

This history is methodologically important. The HOLD states were evidence gates, not performance judgments. Each was resolved by producing the missing upstream artifact and rerunning the dependent phase.

## 3. Data, splits, and preprocessing

The raw sources were the normal press CSV and the outlier CSV. The final receipts record these SHA-256 hashes:

- `press_data_normal.csv`: `f2d61cb3b3108f49a3305d2966b3a31f26942ac8af8ffc9eb531b432b945b0a7`
- `outlier_data.csv`: `9fad8c238e63dba3257d8be32a32362548955c772171a95c0d2af61b0435ed2e`

The normal data were divided by contiguous segments into 359 training segments, 120 validation segments, and 120 test segments. The anomaly test contribution contained 21 anomalous segments in the split manifest. K05 evaluation used 299 test windows: 263 normal and 36 anomalous windows.

The window contract was 20 samples at the declared sampling interval with a hop of 10 samples. Duplicate records were removed according to the audit contract, and rolling/lag computations were restricted to individual contiguous segments. No zero-padding or cross-segment state carry-over was used.

## 4. Models and lock protocol

The five core detector IDs were B0, B1, B2, A1, and A2. B1 was the pre-specified research reference; it was not promoted because of test F1. K03 fit models using normal training data only. K04 computed thresholds from normal validation scores only, using the order statistic corresponding to `ceil(q*n)` and the exceedance rule `score > threshold`. P0 represented a single-window exceedance and P1 represented two consecutive exceedances within a segment.

The primary threshold quantile was q=.99, with q=.95 and q=.975 retained for sensitivity. The K04 lock explicitly excluded test-based winner selection. K05 then applied the frozen models and thresholds to the test windows; no feature, threshold, or candidate was changed after test scoring.

K06 extended the locked procedure with:

1. Four B1 sensor scopes and four A2 sensor scopes: upper-only, lower-only, current-only, and all sensors.
2. B1 and A2 original-precision controls compared with the six-decimal processing path.
3. The same validation-only threshold rule before test evaluation.
4. Test reporting for every registered variant, without selecting a winner from test metrics.

## 5. Core test results

The following are window-level P0 results from the final K05 frozen evaluation. Point adjustment was not applied.

| Model | TP | FP | TN | FN | Normal FPR | Anomaly capture | F1 | Eligible anomaly segment coverage (13) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B0 | 25 | 0 | 263 | 11 | 0.0000 | 0.6944 | 0.8197 | 12/13 = 0.9231 |
| B1 | 36 | 0 | 263 | 0 | 0.0000 | 1.0000 | 1.0000 | 13/13 = 1.0000 |
| B2 | 33 | 0 | 263 | 3 | 0.0000 | 0.9167 | 0.9565 | 13/13 = 1.0000 |
| A1 | 36 | 1 | 262 | 0 | 0.0038 | 1.0000 | 0.9863 | 13/13 = 1.0000 |
| A2 | 36 | 2 | 261 | 0 | 0.0076 | 1.0000 | 0.9730 | 13/13 = 1.0000 |

The descriptive result is that B1 provided the strongest performance on this frozen split, B2 was close behind, and A1/A2 traded a small number of normal false positives for complete anomaly-window capture. B0 was more conservative but missed 11 anomalous windows and one anomalous segment.

These values should not be interpreted as universal operating characteristics. The test set is one declared split, the anomaly count is limited, and the normal FPR denominator is 263 windows. In particular, zero observed false positives is not proof of zero long-run false-alarm probability.

## 6. Sensor ablation and precision sensitivity

K06 evaluated all registered variants after the supplemental locks were created.

| Variant | Normal FPR | Anomaly capture | F1 |
|---|---:|---:|---:|
| B1 upper-only | 0.0038 | 0.7500 | 0.8437 |
| B1 lower-only | 0.0000 | 0.8889 | 0.9412 |
| B1 current-only | 0.0152 | 0.6389 | 0.7302 |
| B1 all | 0.0000 | 1.0000 | 1.0000 |
| A2 upper-only | 0.0038 | 0.8611 | 0.9118 |
| A2 lower-only | 0.0038 | 0.9722 | 0.9722 |
| A2 current-only | 0.0000 | 1.0000 | 1.0000 |
| A2 all | 0.0076 | 1.0000 | 0.9730 |

The current-only B1 variant was the weakest of the B1 ablations, indicating that current alone did not reproduce the full B1 result on this split. The all-sensor B1 variant retained the strongest descriptive result. A2 current-only reached perfect window metrics in this test, but that result must not be promoted as a selected model because the protocol forbids selection from test performance and the normal denominator is limited.

The original-precision controls were effectively unchanged from their six-decimal counterparts:

- B1 score correlation: approximately 1.0000; both reported 0.0000 normal FPR and 1.0000 anomaly capture.
- A2 score correlation: approximately 1.0000; both reported 0.0076 normal FPR and 1.0000 anomaly capture.

Thus, within this implementation and dataset, six-decimal rounding did not materially alter the evaluated ranking or scores. This is a sensitivity finding, not a general claim about numerical precision in other deployments.

## 7. Error and robustness analysis

K06 traced 17 base FP/FN cases back to raw window support and train-derived condition boundaries. The cases were:

- B0: 11 false negatives.
- B2: 3 false negatives.
- A1: 1 false positive.
- A2: 2 false positives.
- B1: no traced FP/FN cases in the final test table.

The condition boundaries were derived from normal training windows using q25/q75 summaries for vibration RMS and current mean. They were analysis descriptors, not model inputs and not test-tuned thresholds.

The stress registry evaluated 57 eligible normal test segments under 12 synthetic step/ramp/gain perturbation conditions across B1, A1, and A2, producing 2,052 rows. These are diagnostic robustness probes, not evidence of real fault behavior, lead time, or physical failure mechanism. The stress transformations did not refit models or change thresholds.

## 8. Interpretation of the whole procedure

The strongest result is procedural rather than the isolated F1 value: the final claims are connected to a complete receipt and hash chain, and the protocol stopped when required evidence was missing. The two initial HOLD episodes exposed missing artifacts before they could be silently filled by post-test analysis. After correction, K05 and K06 were rerun under the same locked test contract.

The experiment supports the following bounded conclusions:

1. The declared KAMP pipeline can be executed reproducibly from raw-source hashes through final reporting.
2. On the frozen internal test split, the B1 reference and several multi-sensor variants detected all anomalous windows with no observed normal false positives.
3. Sensor ablation materially changes results, especially for B1 current-only and upper-only scopes.
4. Six-decimal rounding was immaterial for the tested B1/A2 precision controls.
5. Error tracing and synthetic stress analysis can be produced without test-based threshold tuning.

The experiment does not establish:

- a calibrated probability of fault;
- a causal relationship between a signal pattern and a physical failure;
- generalization to another press, operating regime, sensor installation, or site;
- production alarm burden over long-term operation;
- Paderborn external validity;
- a definitive deployment choice based on test F1.

## 9. External validation and use implications

The Paderborn track remains HOLD because the K00 permitted-use/parser gate was unresolved. This is a governance and data-contract limitation, not a claim that the KAMP detector failed. No Paderborn result is used as evidence in the KAMP conclusion.

For field use, the appropriate next step is prospective site-specific validation under the same feature, segmentation, threshold, and alarm semantics. The operational threshold should be monitored for drift, and an alarm should be connected to an explicit inspection or maintenance action. The offline percentile threshold must not be presented as `P(fault | x)`.

## 10. Reproducibility record

Primary final artifacts:

- [K07 receipt](../artifacts/kamp-v2-k07-20261007-000000/phase_receipts/K07.json)
- [K07 artifact index](../artifacts/kamp-v2-k07-20261007-000000/artifact_index.csv)
- [K06 receipt](../artifacts/kamp-v2-k06-20261006-234500/phase_receipts/K06.json)
- [K05 metrics](../artifacts/kamp-v2-k05-20261006-221500/metrics_by_model.csv)
- [K06 ablation results](../artifacts/kamp-v2-k06-20261006-234500/ablation.csv)
- [K06 precision sensitivity](../artifacts/kamp-v2-k06-20261006-234500/precision_sensitivity.csv)
- [K06 error cases](../artifacts/kamp-v2-k06-20261006-234500/error_case_manifest.csv)
- [K06 stress results](../artifacts/kamp-v2-k06-20261006-234500/stress_results.csv)
- [Execution log](../logs/log_261006.md)

The K07 receipt reports 37 indexed artifacts and records that K07 performed no model fitting, threshold tuning, or test-based selection. The KAMP v2 procedure is therefore complete through reporting, with Paderborn explicitly unresolved rather than implicitly treated as validated.

## 참고문헌 및 프로젝트에서 검토한 자료

아래 목록은 지금까지의 설계·감사·문헌검토·외부 데이터 검토 문서에서 실제로 참고한 논문과 공식 자료를 통합한 것이다. 외부 논문의 성능 수치를 본 KAMP 결과의 예상치로 전이하지 않았으며, 각 문헌은 분할·누수·평가·센서 해석 또는 물리적 주장 범위를 정하는 데 사용했다.

1. Wheat, A. et al. (2024). “Impact of Data Leakage in Vibration Signals Used for Bearing Fault Diagnosis.” *IEEE Access*. DOI: [10.1109/ACCESS.2024.3497716](https://doi.org/10.1109/ACCESS.2024.3497716). [원문](https://prod-ms-be.lib.mcmaster.ca/server/api/core/bitstreams/464bbf81-0c76-4adc-9942-f07cc5a05954/content).
2. Hewamalage, H., Ackermann, K., & Bergmeir, C. (2023). “Forecast Evaluation for Data Scientists: Common Pitfalls and Best Practices.” *Data Mining and Knowledge Discovery*, 37. DOI: [10.1007/s10618-022-00894-5](https://doi.org/10.1007/s10618-022-00894-5). [공개본](https://arxiv.org/abs/2203.10716).
3. Zhu, L. & Laptev, N. (2017). “Deep and Confident Prediction for Time Series at Uber.” *IEEE ICDMW*. DOI: [10.1109/ICDMW.2017.19](https://doi.org/10.1109/ICDMW.2017.19). [논문](https://arxiv.org/abs/1709.01907).
4. Malhotra, P. et al. (2016). “LSTM-based Encoder-Decoder for Multi-sensor Anomaly Detection.” ICML Anomaly Detection Workshop. [논문](https://arxiv.org/abs/1607.00148).
5. Garg, S. et al. (2021). “An Evaluation of Anomaly Detection and Diagnosis in Multivariate Time Series.” *IEEE TNNLS*. DOI: [10.1109/TNNLS.2021.3105827](https://doi.org/10.1109/TNNLS.2021.3105827). [공개본](https://arxiv.org/abs/2109.11428).
6. Kim, S. et al. (2022). “Towards a Rigorous Evaluation of Time-Series Anomaly Detection.” *AAAI*. [원문](https://cdn.aaai.org/ojs/20680/20680-13-24693-1-2-20220628.pdf).
7. Liu, Y. & Paparrizos, J. (2024). “The Elephant in the Room: Towards a Reliable Time-Series Anomaly Detection Benchmark.” *NeurIPS Datasets and Benchmarks*. [공식 페이지](https://proceedings.neurips.cc/paper_files/paper/2024/hash/c3f3c690b7a99fba16d0efd35cb83b2c-Abstract-Datasets_and_Benchmarks_Track.html).
8. Cameron, A. C. & Miller, D. L. (2015). “A Practitioner’s Guide to Cluster-Robust Inference.” *Journal of Human Resources*. [원문](https://cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2015_February.pdf).
9. Bengio, Y. & Grandvalet, Y. (2004). “No Unbiased Estimator of the Variance of K-Fold Cross-Validation.” *JMLR*, 5. [원문](https://jmlr.org/papers/volume5/grandvalet04a/grandvalet04a.pdf).
10. Jung, D. (2020). “Residual Generation Using Physically-Based Grey-Box Recurrent Neural Networks for Engine Fault Diagnosis.” [arXiv:2008.04644](https://arxiv.org/abs/2008.04644).
11. Wu, Y., Sicard, P., & Gadsden, S. (2024). “A Review of Physics-Informed Machine Learning Methods with Applications to Condition Monitoring and Anomaly Detection.” [arXiv:2401.11860](https://arxiv.org/abs/2401.11860).
12. Niemietz, P. et al. (2022). “Relating Wear Stages in Sheet Metal Forming Based on Short- and Long-Term Force Signal Variations.” *Journal of Intelligent Manufacturing*, 33, 2143–2155. DOI: [10.1007/s10845-022-01979-0](https://doi.org/10.1007/s10845-022-01979-0). [원문](https://link.springer.com/article/10.1007/s10845-022-01979-0).
13. Becker, J., Niemietz, P., & Bergs, T. (online 2025 / volume 2026). “Explainable Neural Network for Time Series-Based Condition Monitoring in Sheet Metal Shearing.” *Journal of Intelligent Manufacturing*, 37, 1247–1263. DOI: [10.1007/s10845-025-02596-3](https://doi.org/10.1007/s10845-025-02596-3). [원문](https://link.springer.com/article/10.1007/s10845-025-02596-3).
14. Unterberg, M. et al. (online 2023 / volume 2024). “Data-Driven Indirect Punch Wear Monitoring in Sheet-Metal Stamping Processes.” *Journal of Intelligent Manufacturing*, 35, 1721–1735. DOI: [10.1007/s10845-023-02129-w](https://doi.org/10.1007/s10845-023-02129-w).
15. Lessmeier, C. et al. (2016). “Condition Monitoring of Bearings under Variable Operating Conditions Using Motor Current and Vibration Signals.” PHM Society conference paper. [원문](https://mb.uni-paderborn.de/fileadmin-mb/kat/PDF/Veroeffentlichungen/20160703_PHME16_CM_bearing.pdf).
16. Vieira, A. et al. (2026, arXiv version cited in the design review). Bearing-wise evaluation and learning-object diversity considerations. [arXiv:2509.22267](https://arxiv.org/abs/2509.22267).
17. Ahmad, S. et al. (2021). “Autoencoder-based Condition Monitoring and Anomaly Detection Method for Rotating Machines.” [arXiv:2101.11539](https://arxiv.org/abs/2101.11539).
18. Korea AI Manufacturing Platform (KAMP). “소성가공 예지보전 AI 데이터셋.” 2022-12-23. [공식 사이트](https://www.kamp-ai.kr/).
19. Paderborn University KAT. “Bearing Data Center” and “Operating Conditions.” [데이터센터](https://mb.uni-paderborn.de/en/kat/research/bearing-datacenter), [운전조건](https://mb.uni-paderborn.de/en/kat/research/bearing-datacenter/operating-conditions).
20. FZU Hydraulic Gear Pump Fault Dataset provider README. [Hui Huang 2025 repository](https://github.com/HuiHuang2025/FZU_HGPFD).
21. UCI Machine Learning Repository. “Condition Monitoring of Hydraulic Systems” (ZeMA). [Dataset page](https://archive.ics.uci.edu/dataset/447/condition+monitoring+of+hydraulic+systems).
22. Harvard Dataverse. Fine-blanking punch-force data, DOI [10.7910/DVN/OYNDZO](https://doi.org/10.7910/DVN/OYNDZO).
23. scikit-learn developers. “IsolationForest” API, version 1.6. [공식 API](https://scikit-learn.org/1.6/modules/generated/sklearn.ensemble.IsolationForest.html).
24. scikit-learn developers. “Probability Calibration.” [공식 문서](https://scikit-learn.org/stable/modules/calibration.html).
25. MathWorks. “Fixed-Displacement Pump.” [공식 문서](https://www.mathworks.com/help/hydro/ref/fixeddisplacementpumpil.html).

### 문헌 사용 원칙

문헌은 본 실험의 결과를 대신하지 않는다. 특히 Paderborn·FZU의 고속 진동 연구, Dataverse의 펀치력·마모 연구, ZeMA의 유압 센서 연구는 센서 물리와 외부검증 설계를 위한 맥락이다. 이 자료들에서 보고된 정확도나 고장 메커니즘을 KAMP의 현장 성능으로 환산하지 않았다. 본 논문의 정량 결과는 KAMP raw hash, split manifest, K03/K04/K05/K06 결과 파일, K07 receipt와 artifact index에 한정한다.
## 결과 해석 정정 및 추가 검증 필요사항

### 1. 이상 구간 21개와 평가 가능 구간 13개의 차이

분할 manifest에는 이상 구간이 21개 존재하지만, 최종 K05 window 평가에 포함된 이상 구간은 13개뿐이다. 이유는 고정 window 길이가 20표본이기 때문이다. 이상 구간별 길이는 다음과 같다.

| 구간 | 표본 수 | 평가 가능 여부 | 제외/포함 사유 |
|---|---:|---|---|
| anomaly-001 | 4 | 제외 | 20표본 미만 |
| anomaly-002 | 50 | 포함 | window 생성 가능 |
| anomaly-003 | 47 | 포함 | window 생성 가능 |
| anomaly-004 | 31 | 포함 | window 생성 가능 |
| anomaly-005 | 18 | 제외 | 20표본 미만 |
| anomaly-006 | 3 | 제외 | 20표본 미만 |
| anomaly-007 | 50 | 포함 | window 생성 가능 |
| anomaly-008 | 40 | 포함 | window 생성 가능 |
| anomaly-009 | 25 | 포함 | window 생성 가능 |
| anomaly-010 | 8 | 제외 | 20표본 미만 |
| anomaly-011 | 4 | 제외 | 20표본 미만 |
| anomaly-012 | 50 | 포함 | window 생성 가능 |
| anomaly-013 | 42 | 포함 | window 생성 가능 |
| anomaly-014 | 28 | 포함 | window 생성 가능 |
| anomaly-015 | 15 | 제외 | 20표본 미만 |
| anomaly-016 | 50 | 포함 | window 생성 가능 |
| anomaly-017 | 50 | 포함 | window 생성 가능 |
| anomaly-018 | 36 | 포함 | window 생성 가능 |
| anomaly-019 | 24 | 포함 | window 생성 가능 |
| anomaly-020 | 10 | 제외 | 20표본 미만 |
| anomaly-021 | 15 | 제외 | 20표본 미만 |

따라서 정확한 표현은 **“window 평가가 가능한 이상 구간 13개 중 13개에서 탐지”**이다. 8개 짧은 이상 구간은 탐지 실패가 아니라 현재 window 계약으로 평가 자체가 불가능했던 구간이다. 그러나 이는 중요한 탐지 사각지대이므로, 본 결과를 21개 전체 이상 구간에 대한 100% 탐지로 표현해서는 안 된다.

### 2. Rolling-origin 결과의 해석 정정

현재 R1–R3 rolling-origin 산출물의 test block은 정상 구간으로만 구성되어 있다. 따라서 해당 산출물에서 계산 가능한 것은 정상 test window 수와 false-positive 성능이며, TP·FN·F1·이상 탐지율은 계산할 수 없다.

| Fold | Test block | 정상 window | 이상 window | FP(B1) | 정상 FPR(B1) | TP/FN/F1/탐지율 |
|---|---|---:|---:|---:|---:|---|
| R1 | G3 | 246 | 0 | 4 | 0.0163 | 산출 불가 |
| R2 | G4 | 248 | 0 | 6 | 0.0242 | 산출 불가 |
| R3 | G5 | 259 | 0 | 0 | 0.0000 | 산출 불가 |

다른 모델의 rolling 정상 FPR은 K05 `rolling_origin_results.csv`에 기록되어 있다. R1–R3 receipt의 PASS는 fold별 fit·validation threshold·정상 test 계산이 완료되었다는 의미이지, 시간에 따른 이상 탐지 성능의 안정성을 입증하지 않는다. 이상 TP/FN/F1과 탐지율을 보고하려면 각 fold에 독립 이상 구간을 포함하거나 별도의 시간순 이상 test protocol을 추가해야 한다.

### 3. 핵심 알고리즘의 실제 정의

현재 구현의 B0–B2와 A1–A2는 다음과 같다.

- **B0:** 각 window의 상부·하부 진동 RMS를 계산한다. 정상 train에서 각 특징의 median과 scale을 구하고, 
  `score = mean(((x - median) / scale)^2)`를 사용한다.
- **B1:** 세 센서의 window 평균 `m`과 AC RMS `a`를 결합한 `x=[m,a]`를 사용한다. 정상 train에서 평균 `μ`, 표준편차 `s`, 공분산 역행렬 `S⁻¹`을 추정하고, 표준화 Mahalanobis 점수
  `score = zᵀ S⁻¹ z`, `z=(x-μ)/s`를 계산한다.
- **B2:** B1과 동일한 평균·AC RMS 특징을 입력으로 하는 Isolation Forest다. 설정은 `n_estimators=200`, `max_samples=min(256,n_train)`, `max_features=1.0`, `bootstrap=false`, `contamination=auto`, `random_state=2026`, `n_jobs=1`이며 점수는 `-score_samples`다.
- **A1:** B1의 평균·AC RMS에 3차분 기반 특징을 추가한다. 각 센서의 `x[t]-x[t-3]`에 대한 평균과 변동 RMS를 결합한 거리 특징을 사용한다.
- **A2:** 정상 train에서 제한 ridge VAR(최근 3개 시점)을 적합한다. 예측 잔차는 `r_t = y_t - ŷ_t`이며, window 내부 유효 잔차의 평균과 변동 RMS를 B1의 평균·AC RMS에 추가한다. 최종 점수는 동일한 표준화 Mahalanobis 거리다.

따라서 현재 B1 대 A2 비교만으로는 “잔차가 성능을 향상시켰다”고 분리해 말할 수 없다. A2는 B1과 다른 feature dimension과 VAR 잔차 특징을 동시에 추가하기 때문이다. 잔차의 독립적 기여를 입증하려면 동일한 Mahalanobis detector, 동일한 window, 동일한 train/validation/test split에서 다음을 직접 비교해야 한다.

1. B1 원특징 `M0=[mean, AC RMS]`
2. `M0 + 차분`
3. `M0 + VAR 잔차`
4. `M0 + 차분 + VAR 잔차`

이 비교에서 threshold와 score family를 동일하게 유지하고, 구간 단위 paired bootstrap 또는 시간순 반복 split을 함께 보고해야 한다.

### 4. Window 중첩과 불확실성

20표본 window와 10표본 hop은 인접 창이 50% 중첩된다. 따라서 36개 이상 window는 36개의 독립 고장 사건이 아니며, 동일 이상 구간의 여러 window도 상관되어 있다. F1과 capture의 window-level 수치는 기술통계로 보고해야 하고, 독립 표본 수로 해석해서는 안 된다.

현재 보고서에서 더 적절한 불확실성 단위는 다음과 같다.

- 이상/정상 **구간 단위** paired bootstrap
- 동일 구간에서 모델 간 알람 차이를 비교하는 paired resampling
- 시간순 rolling split 반복 결과
- 짧은 구간 포함/제외 민감도

따라서 B1의 36/36 window 탐지는 “평가 가능한 13개 이상 구간 전체에서 적어도 하나의 탐지 window가 발생했다”로 요약해야 한다. 이를 36개의 독립 고장 탐지로 표현하면 안 된다.

### 5. 수집 조건과 고장 효과의 분리

시간을 모델 입력에서 제외한 것은 누수 방지에 도움이 되지만, 센서 평균·분산·분포에 남아 있는 수집 날짜, 운전 조건, 장비 상태 차이를 제거하지는 않는다. 정상과 이상 CSV가 서로 다른 날짜·세션·운전 조건에서 수집되었다면 모델이 고장 자체가 아니라 수집 조건을 구분했을 가능성이 남는다.

따라서 현재 결과는 “센서 관측 패턴이 정상 test와 이상 test를 구분했다”고 표현해야 하며, 그것이 곧 고장 원인 특이적 탐지라는 뜻은 아니다. 후속 검증에는 동일 운전조건 내 정상/이상 비교, 날짜·세션 holdout, 센서 분포 shift 표, 조건별 정상 FPR이 필요하다.

### 6. HOLD에서 PASS로의 과정과 확인적/탐색적 구분

초기 K05 HOLD는 rolling-origin 산출물 부재로 발생했고, 초기 K06 HOLD는 sensor-ablation 및 original-precision fit/threshold artifact 부재로 발생했다. 이후 보완 run을 생성하여 같은 K04/K05 test lock으로 재실행했다. 이 과정은 추적성과 재현성을 높였지만, 보완 실험이 최초 실행 전에 완전히 사전등록되었다는 증거와 코드 변경 이력이 현재 receipt만으로 충분히 입증되는 것은 아니다.

따라서 다음처럼 구분한다.

- K00–K05의 고정 내부 평가: 사전 고정 계약에 따른 confirmatory 성격의 기술 평가
- K03 sensitivity, K04 sensitivity, K06 보완 ablation: 초기 HOLD 해소를 위한 supplemental/exploratory analysis
- K07: 결과를 추가로 바꾸지 않는 reporting/reproducibility 단계

PASS는 산출물·계약·hash chain이 완결되었다는 뜻이지 연구 가설이 참이라는 뜻이 아니다.

### 7. Physics-informed residual detection으로의 발전

현재 A2의 잔차는 정상 센서 시계열에서 추정한 경험적 VAR 관계의 잔차다. 이는 물리정보 모델의 효과를 입증하지 않는다. 압력, 유량, RPM, 토크 또는 검증된 장비 방정식이 입력·제약·상태 관측식으로 사용되지 않았기 때문이다. 따라서 현재 연구를 `physics-informed model` 또는 `physics-based fault diagnosis`라고 부르기보다 **normal-data empirical residual anomaly detection**으로 부르는 것이 정확하다.

물리정보 잔차 탐지로 발전하려면 다음 단계가 필요하다.

1. 센서·압력·유량·RPM의 단위, 위치, 동기화, 관측 가능한 상태를 manifest로 고정한다.
2. 물리식 또는 grey-box 관계를 명시하고, 어떤 항이 예측식·제약식·잔차 생성에 들어가는지 정의한다.
3. 물리식 기반 잔차, 경험적 VAR 잔차, 원특징 기준선을 동일 split에서 비교한다.
4. 압력·유량·RPM이 없는 현재 KAMP CSV에서는 물리 파라미터 역산이나 누설·강성 추정을 주장하지 않는다.
5. 물리식이 제거된 ablation과 동일한 정상/이상 구간 평가를 수행하여 물리 구조의 추가 기여를 분리한다.

## 수정된 결론

정상 자료 기반 탐지 절차는 고정된 KAMP 내부 평가 구간에서 높은 이상 탐지 성능을 보였으며, 센서 구성의 효과는 탐지 방법에 따라 달랐다. 다만 현재의 100% 수치는 21개 이상 구간 전체가 아니라 20표본 창을 생성할 수 있었던 13개 구간에 대한 결과이며, 인접 window 중첩을 고려하면 독립 고장 36건의 결과가 아니다. 또한 R1–R3 rolling-origin 산출물은 정상 test block의 FPR만 제공하므로 시간에 따른 이상 탐지 성능 안정성은 아직 입증되지 않았다. 잔차의 독립적인 기여, 짧은 이상 구간의 탐지 가능성, 수집조건과 고장효과의 분리, 시간·설비 간 일반화는 추가 검증이 필요하다.

## 권고하는 후속 실험

| 우선순위 | 실험/산출물 | 해결할 질문 |
|---:|---|---|
| 1 | 21개 이상 구간 전체 제외 내역, 짧은 구간 전용 탐지표, window 길이 민감도 | 어떤 이상을 현재 20표본 계약이 놓치는가? |
| 2 | R1–R3에 이상 test 구간을 포함한 시간순 성능표, 구간 단위 paired bootstrap | 다른 시간 구간에서도 탐지 성능이 유지되는가? |
| 3 | 동일 Mahalanobis detector의 M0, M0+차분, M0+VAR 잔차, M0+차분+잔차 비교 | 잔차가 실제로 독립적인 개선을 제공하는가? |
| 4 | 날짜·세션·운전조건 holdout 및 조건별 정상 FPR | 고장 대신 수집조건을 구분한 것은 아닌가? |
| 5 | 물리식/grey-box 잔차와 경험적 VAR 잔차의 동일 split 비교 | physics-informed residual이라는 명명이 정당한가? |
### Rolling-origin 전체 정상 성능표

아래 표는 `artifacts/kamp-v2-k05-20261006-221500/rolling_origin_results.csv`의 실제 값이다. 각 fold의 이상 window 수가 0이므로 TP, FN, F1, 이상 탐지율은 모두 `N/A`이다.

| Fold | Model | Test block | 정상 window | 이상 window | FP | 정상 FPR | TP | FN | F1 | 이상 탐지율 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| R1 | B0 | G3 | 246 | 0 | 2 | 0.0081 | N/A | N/A | N/A | N/A |
| R1 | B1 | G3 | 246 | 0 | 4 | 0.0163 | N/A | N/A | N/A | N/A |
| R1 | B2 | G3 | 246 | 0 | 12 | 0.0488 | N/A | N/A | N/A | N/A |
| R1 | A1 | G3 | 246 | 0 | 4 | 0.0163 | N/A | N/A | N/A | N/A |
| R1 | A2 | G3 | 246 | 0 | 1 | 0.0041 | N/A | N/A | N/A | N/A |
| R2 | B0 | G4 | 248 | 0 | 10 | 0.0403 | N/A | N/A | N/A | N/A |
| R2 | B1 | G4 | 248 | 0 | 6 | 0.0242 | N/A | N/A | N/A | N/A |
| R2 | B2 | G4 | 248 | 0 | 4 | 0.0161 | N/A | N/A | N/A | N/A |
| R2 | A1 | G4 | 248 | 0 | 6 | 0.0242 | N/A | N/A | N/A | N/A |
| R2 | A2 | G4 | 248 | 0 | 8 | 0.0323 | N/A | N/A | N/A | N/A |
| R3 | B0 | G5 | 259 | 0 | 0 | 0.0000 | N/A | N/A | N/A | N/A |
| R3 | B1 | G5 | 259 | 0 | 0 | 0.0000 | N/A | N/A | N/A | N/A |
| R3 | B2 | G5 | 259 | 0 | 0 | 0.0000 | N/A | N/A | N/A | N/A |
| R3 | A1 | G5 | 259 | 0 | 1 | 0.0039 | N/A | N/A | N/A | N/A |
| R3 | A2 | G5 | 259 | 0 | 2 | 0.0077 | N/A | N/A | N/A | N/A |

이 표에서 확인되는 것은 정상 조건에서의 시간 블록별 FPR 변화이며, 이상 탐지 성능의 rolling stability가 아니다. R1–R3에 이상 구간을 포함한 별도 protocol 없이는 후자의 결론을 내릴 수 없다.
