# K05 frozen KAMP evaluation

- run ID: `kamp-v2-k05-20261006-210000`
- models: B0/B1/B2/A1/A2
- test windows: 299; anomaly labels joined only after scoring
- point adjustment: not applied
- threshold source: K04 normal validation lock
- rolling-origin status: HOLD: K03 did not produce separate R1-R3 fitted model/threshold artifacts; no rolling result is imputed from the base lock.

- B0: F1=0.819672, normal FPR=0.000000, anomaly segment coverage=0.923077
- B1: F1=1.000000, normal FPR=0.000000, anomaly segment coverage=1.000000
- B2: F1=0.956522, normal FPR=0.000000, anomaly segment coverage=1.000000
- A1: F1=0.986301, normal FPR=0.003802, anomaly segment coverage=1.000000
- A2: F1=0.972973, normal FPR=0.007605, anomaly segment coverage=1.000000

No model, threshold, feature, or candidate was changed after test scoring.
