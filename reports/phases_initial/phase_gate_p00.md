# P00 Phase gate

판정: 진행 가능

- 대상: P00 — 실험 계약과 작업 공간 고정
- 확인 근거: `RULE.md`, `.agents/AGENTS.md`, 실험계획서, Phase 설계 프롬프트
- 통과 조건: H1~H6, E00~E09, 입력 경계, run ID·산출물 경로를 계약으로 정의할 수 있다.
- 보류 또는 위험: 없음. 원본 CSV는 P01 감사 전까지 읽기 전용으로 유지한다.
- 다음 행동: `configs/experiment_contract.yaml`을 만들고 `node scripts/run_p01_data_audit.mjs`로 P01 데이터 감사를 실행한다.
