# KAMP residual v2 change log

- Run: kamp-v2-k00-20261006-171825
- Timestamp: 2026-10-06T17:18:25.9446138+09:00
- Reason: review-driven redesign; prior EDA/evaluation accessed (post_hoc=true).
- Scope: KAMP primary. Optional Paderborn P1 is registered with fixed four-candidate budget and a result-independent launch rule; subtrack is HOLD pending permitted-use purpose and one-record parse disposition.
- Replaced external-first/M0-M4-first scope with five KAMP candidates B0/B1/B2/A1/A2 and common OOF detector-fit rows.
- Added matched M0 Isolation Forest B2; fixed shrinkage alpha=0.1 and VAR(3) ridge lambda=0.01.
- Prespecified B1 as research reference. Removed validation-FPR-minimum winner selection; test F1 cannot replace the reference.
- Fixed KAMP equal-window fit/threshold weighting and exact nearest-rank threshold semantics.
- Preserved normal-only fit/selection and anomaly labels for locked test reporting only; actual fault probability remains unestablished.
- Disabled state-space, AE, supervised models, physical latent-state inversion, probability calibration, ZeMA performance and FineBlanking wear model in this run.
- K00 is contract/environment only: no model training, scores or thresholds computed.
