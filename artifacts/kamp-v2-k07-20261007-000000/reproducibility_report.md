# Reproducibility report

The final report is assembled from the PASS receipt chain and the supplemental sensitivity receipts. Every receipt and selected K06 output is indexed by SHA-256. Re-run commands recorded by the phases:

- `.venv-external/Scripts/python.exe scripts/run_kamp_v2_k01.py --k00-run-id kamp-v2-k00-20261006-171825 --run-id kamp-v2-k01-20261006-173900`
- `python scripts/run_kamp_v2_k02.py --k01-run-id kamp-v2-k01-20261006-173900 --run-id kamp-v2-k02-20261006-180000 --raw-dir C:\Users\DHan\Downloads\data\raw`
- `python scripts/run_kamp_v2_k03.py --k01-run-id kamp-v2-k01-20261006-173900 --k02-run-id kamp-v2-k02-20261006-180000 --run-id kamp-v2-k03-20261006-190000 --raw-dir C:\Users\DHan\Downloads\data\raw`
- `python scripts/run_kamp_v2_k04.py --k01-run-id kamp-v2-k01-20261006-173900 --k02-run-id kamp-v2-k02-20261006-180000 --k03-run-id kamp-v2-k03-20261006-190000 --run-id kamp-v2-k04-20261006-200000 --raw-dir C:\Users\DHan\Downloads\data\raw`
- `python scripts/run_kamp_v2_k05.py --k01-run-id kamp-v2-k01-20261006-173900 --k02-run-id kamp-v2-k02-20261006-180000 --k03-run-id kamp-v2-k03-20261006-190000 --k03-rolling-run-id kamp-v2-k03r-20261006-220000 --k04-run-id kamp-v2-k04-20261006-200000 --run-id kamp-v2-k05-20261006-221500 --raw-dir C:\Users\DHan\Downloads\data\raw`
- `python scripts/run_kamp_v2_k06.py --k01-run-id kamp-v2-k01-20261006-173900 --k02-run-id kamp-v2-k02-20261006-180000 --k03-run-id kamp-v2-k03-20261006-190000 --k04-run-id kamp-v2-k04-20261006-200000 --k05-run-id kamp-v2-k05-20261006-221500 --k03-sensitivity-run-id kamp-v2-k03s-20261006-231500 --k04-sensitivity-run-id kamp-v2-k04s-20261006-233000 --run-id kamp-v2-k06-20261006-234500 --raw-dir C:\Users\DHan\Downloads\data\raw`
- `python scripts/run_kamp_v2_k03_sensitivity.py --k01-run-id kamp-v2-k01-20261006-173900 --k02-run-id kamp-v2-k02-20261006-180000 --run-id kamp-v2-k03s-20261006-231500 --raw-dir C:\Users\DHan\Downloads\data\raw`

The raw source hashes are recorded in the K01/K03/K04/K06 receipts. K07 performs no model fitting, threshold tuning, or test-based selection.
