# P02 E00 창·PSD 재현 검증

- run ID: `p02-20260930T024739036Z`
- 입력 P01 run ID: `p01-20260930T024625643Z`
- 판정: **PASS**
- 재현 명령: `node scripts/run_p02_e00.mjs`

| 항목 | 결과 |
|---|---:|
| 유효 정상 창 | 1290 |
| 유효 이상 창 | 36 |
| 구간 경계 교차 창 | 0 |
| 최대 Parseval 절대 오차 | 4.3655745685100555e-11 |
| 창 | 20점 trailing, hop 10점 |
| PSD | 10Hz, periodic Hann, 평균 제거, nfft=20, zero padding 없음 |

짧은 구간은 `window_manifest.csv`에 제외 사유를 남겼다. 모든 PSD는 각 창 안에서만 계산했고, 점수 시각은 창의 오른쪽 끝 시각이다.

산출물: `artifacts/p02-20260930T024739036Z/window_manifest.csv`, `artifacts/p02-20260930T024739036Z/psd_parseval.csv`
