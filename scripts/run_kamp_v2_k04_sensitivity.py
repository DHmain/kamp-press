"""Supplemental K04 validation-only threshold locks for pre-registered K03 variants."""
import argparse, csv, hashlib, json, math, pathlib
from datetime import datetime, timezone
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read_csv(p):
    with p.open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))
def write_json(p, x):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(x, indent=2, default=float)+"\n", encoding="utf-8")
def write_csv(p, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0]) if rows else ["status"]
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
def quantile(x, q):
    x = np.sort(np.asarray(x, float)); return float(x[max(0, min(len(x)-1, math.ceil(q*len(x))-1))])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--k01-run-id", required=True); ap.add_argument("--k03-sensitivity-run-id", required=True)
    ap.add_argument("--run-id", required=True); a = ap.parse_args()
    k01 = ROOT/"artifacts"/a.k01_run_id; k03 = ROOT/"artifacts"/a.k03_sensitivity_run_id; out = ROOT/"artifacts"/a.run_id
    r3 = json.loads((k03/"phase_receipts/K03_SENSITIVITY.json").read_text(encoding="utf-8")); assert r3["status"] == "PASS"
    preds = read_csv(k03/"validation_predictions.csv"); variants = sorted({r["variant"] for r in preds}); qs = [.99, .95, .975]
    thresholds = {}
    for v in variants:
        scores = [float(r["score"]) for r in preds if r["variant"] == v]
        assert scores and np.isfinite(scores).all() and np.ptp(scores) > 0
        thresholds[v] = {str(q): quantile(scores, q) for q in qs}
    locked = []
    for r in preds:
        x = float(r["score"]); th = thresholds[r["variant"]]
        locked.append({**r, "threshold_q099": th["0.99"], "p0_alarm": str(x > th["0.99"]), "p1_alarm": "false"})
    for v in variants:
        rows = [r for r in locked if r["variant"] == v]
        for i, r in enumerate(rows):
            r["p1_alarm"] = str(i > 0 and rows[i-1]["p0_alarm"] == "True" and r["p0_alarm"] == "True")
    write_csv(out/"validation_predictions.csv", locked)
    write_json(out/"thresholds.json", {"protocol_id":"kamp-residual-v2", "phase":"K04_SENSITIVITY", "primary_q":.99, "sensitivity_q":[.95,.975], "quantile_rule":"ceil(q*n) order statistic, zero-based index ceil(q*n)-1", "exceedance":"score > threshold", "policies":{"P0":"single-window exceedance", "P1":"two consecutive exceedances within segment"}, "thresholds":thresholds, "validation_windows":len(preds)//len(variants), "selection_rule":"all pre-registered variants locked; no validation-FPR winner selection", "test_used":False, "probability_claim":False})
    lock = {"protocol_id":"kamp-residual-v2", "phase":"K04_SENSITIVITY", "run_id":a.run_id, "parent_run_id":a.k03_sensitivity_run_id, "locked_at":datetime.now(timezone.utc).isoformat(), "variants":variants, "fit_source":"K03 sensitivity normal_train only", "threshold_source":"normal validation only", "q":{"primary":.99,"sensitivity":[.95,.975]}, "input_hashes":{"K03_SENSITIVITY_receipt":sha(k03/"phase_receipts/K03_SENSITIVITY.json"), "K03_SENSITIVITY_fit_manifest":sha(k03/"fit_manifest.json"), "K01_split_manifest":sha(k01/"split_manifest.csv")}, "post_hoc":False, "selection_after_test":False, "test_used":False}
    write_json(out/"selection_lock.json", lock)
    (out/"rationale.md").write_text("# K04 sensitivity lock\n\nAll eight sensor-ablation variants and both original-precision controls were pre-registered and thresholded on normal validation only. No variant is selected by validation FPR or any test result; K06 evaluates every locked variant.\n", encoding="utf-8")
    outputs = ["validation_predictions.csv","thresholds.json","selection_lock.json","rationale.md"]
    inputs = [k03/"phase_receipts/K03_SENSITIVITY.json", k03/"fit_manifest.json", k01/"split_manifest.csv"]
    rec = {"protocol_id":"kamp-residual-v2", "phase":"K04_SENSITIVITY", "status":"PASS", "run_id":a.run_id, "parent_run_id":a.k03_sensitivity_run_id, "created_at":datetime.now(timezone.utc).isoformat(), "inputs_sha256":{str(p.relative_to(ROOT)):sha(p) for p in inputs}, "outputs_sha256":{x:sha(out/x) for x in outputs}, "checks":{"variants":variants,"validation_only":True,"test_used":False,"winner_selection_by_validation_FPR":False,"all_finite":True,"primary_q":.99,"sensitivity_q":[.95,.975]}, "model_training_executed":False, "thresholds_computed":True, "test_evaluation_executed":False, "next":"K06 eligible with fixed supplemental K04 lock"}
    write_json(out/"phase_receipts/K04_SENSITIVITY.json", rec)
    print(json.dumps({"run_id":a.run_id,"status":"PASS","variants":len(variants),"validation_rows":len(preds),"artifact_root":str(out)}))
if __name__ == "__main__": main()
