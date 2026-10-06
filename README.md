# KAMP Press Research

소성가공(프레스) 공정 데이터 기반의 분석·예지보전 연구 저장소입니다.

## 디렉터리

```text
.
├─ configs/          # 실험·모델·데이터 설정
├─ data/
│  ├─ raw/           # 원본 데이터: 변경 금지
│  ├─ interim/       # 정제·결합 중간 산출물
│  ├─ processed/     # 학습·분석에 바로 쓰는 데이터셋
│  ├─ process/       # 기존 공정 데이터 보관 경로 (호환성 유지)
│  └─ external/      # 외부 참조·보조 데이터
├─ docs/             # 논문, 데이터 사전, 연구 노트
├─ models/           # 학습된 모델과 메타데이터
├─ notebooks/        # 탐색·검증용 노트북
├─ reports/
│  └─ figures/       # 보고서 및 시각화 결과
├─ scripts/          # 실행 진입점·일회성 유틸리티
├─ src/
│  └─ kamp_press/    # 재사용 가능한 연구 코드
│     ├─ data/       # 적재·검증·전처리
│     ├─ features/   # 특징 추출
│     ├─ models/     # 학습·추론·평가
│     └─ visualization/ # 도표 생성
└─ tests/            # 자동 검증
```

원본 파일은 `data/raw/`에서 직접 수정하지 않습니다. 변환 데이터는 `data/interim/` 또는 `data/processed/`에 저장합니다.
