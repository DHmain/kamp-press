# EX01 原本・sensor audit

Status: HOLD. Models trained: false.

KAMP: normal599/anomaly21 segments; normal359/120/120.
Paderborn: all2560 selected-sensor MAT audited; invalid=1; cross-group identical waveforms=0.
ZeMA: EPS1/VS1 full2205 cycles checked; unknown independent sessions restrict claims.
FineBlanking: SKIP modelling; metadata/header/index audit only.

Sensor units missing in KAMP/Paderborn restrict interpretation to empirical signal models. Paderborn aggregation must use XIndex measured times, not fixed sample-count bins.
All raw hashes were checked before/after. Group and record split disjointness, normal-only train/validation passed.
No features, model fitting, thresholds or performance generated. See audit_summary.json, issues.json and sensor_physics_manifest.csv.
