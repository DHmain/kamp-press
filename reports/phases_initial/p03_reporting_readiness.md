# P03 reporting readiness

판정: 최종 보고서 발행 보류

The P03 results are reproducible from `node scripts/run_p03_e01_e04.mjs` and have input hashes, run IDs, split ID, feature counts, thresholds, predictions, and alarm episodes. The following final-report requirements are still missing by design:

- E05--E07 optional extension decision/results (P04);
- E08 robustness analysis and E09 fixed-case error analysis (P05);
- `failure_condition_table.csv` and `robustness_results.csv`;
- rolling-origin sensitivity and any externally independent validation.

Accordingly, `reports/final_experiment_report.md` is not issued. P03 facts are reported only in `reports/p03_e01_e04_results.md` and `reports/phase_evaluation_p03.md`; no unmeasured result is inferred.
