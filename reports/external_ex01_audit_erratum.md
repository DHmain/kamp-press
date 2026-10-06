# EX01 파인블랭킹 축 해석 정정

대상 run: `extres-ex01-20261006-audit-v2`. 기록일: 2026-10-06.

`audit_summary.json`의 FineBlanking.series 내 strokes/points_per_stroke가 뒤바뀌었다.
원본 JSON split 형식의 **columns는 스트로크, index는 스트로크 내 표본**이다.

| 시리즈 | 올바른 strokes | 올바른 points_per_stroke |
|---|---:|---:|
| E1 | 3322 | 10500 |
| E2 | 3203 | 10500 |
| E3 | 2058 | 10500 |
| E4 | 3340 | 10500 |

총 스트로크11923, 총 스칼라 표본125191500이다. 근거는 원본 columns/index 길이,
`E_Wear_AVG.json`의 마지막 Index(3321/3202/2057/3339) 및 기존 EDA다.
index_monotonic은 파형 내부 표본 축의 정렬 검사이며 스트로크 연속성 검사로 사용할 수 없다.
문헌의 E3 누락 스트로크 위치를 로컬 index 0~10499에서 찾을 수 있다는 뜻도 아니다.

원본과 동결된 summary/receipt는 보존했다. 기존 F 트랙은 SKIP였고 파형 전체 스캔·학습은 실행하지 않아
모델이나 성능 결과에 영향은 없다. F를 활성화하기 전에는 코드 축 의미와 앵커↔column 매핑을 수정하고
별도 run으로 재감사해야 한다. 기존 EDA의 총 관측값 NaN 표기도 집계 보고 오류이며 올바른 합은 위와 같다.

이 정정은 Paderborn의 별도 MAT 파싱 HOLD를 해소하지 않으며 EX01 전체 PASS를 의미하지 않는다.
