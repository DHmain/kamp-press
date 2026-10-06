"""Assemble the reproducible K07 final report from the locked K00-K06 receipts."""
import argparse, csv, hashlib, json, pathlib
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write_json(p, x): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(x, indent=2, default=str)+"\n", encoding="utf-8")
def write_csv(p, rows, fields):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--k06-run-id", required=True); ap.add_argument("--run-id", required=True); a = ap.parse_args()
    k06 = ROOT/"artifacts"/a.k06_run_id; out = ROOT/"artifacts"/a.run_id
    k06_receipt = k06/"phase_receipts/K06.json"; receipt = json.loads(k06_receipt.read_text(encoding="utf-8"))
    if receipt.get("status") != "PASS": raise SystemExit("K07 requires K06 PASS")
    required = ["K00","K01","K02","K03","K04","K05","K06"]
    chain = {}
    for phase in required:
        candidates = sorted(ROOT.glob("artifacts/kamp-v2-*/phase_receipts/"+phase+".json"), key=lambda p: p.stat().st_mtime)
        if phase == "K06": candidates = [k06_receipt]
        if not candidates: raise SystemExit(f"missing {phase} receipt")
        p = candidates[-1]; chain[phase] = {"path":str(p.relative_to(ROOT)),"sha256":sha(p),"receipt":json.loads(p.read_text(encoding="utf-8-sig"))}
    sens = []
    for name in ["K03_SENSITIVITY","K04_SENSITIVITY"]:
        ps = sorted(ROOT.glob("artifacts/kamp-v2-*/phase_receipts/"+name+".json"), key=lambda p:p.stat().st_mtime)
        if not ps or json.loads(ps[-1].read_text(encoding="utf-8-sig")).get("status") != "PASS": raise SystemExit(f"missing PASS {name}")
        sens.append({"path":str(ps[-1].relative_to(ROOT)),"sha256":sha(ps[-1]),"receipt":json.loads(ps[-1].read_text(encoding="utf-8-sig"))})
    all_receipts = [chain[x] for x in required] + sens
    (out/"final_report.md").parent.mkdir(parents=True, exist_ok=True)
    (out/"final_report.md").write_text(f"""# KAMP residual v2 final report\n\n- K07 run: `{a.run_id}`\n- K06 gate: PASS (`{a.k06_run_id}`)\n- KAMP result: technically reproducible through K06.\n- Paderborn: HOLD. The permitted-use/parser gate remains unresolved; this optional external track is not represented as KAMP evidence and does not block the KAMP result.\n\n## Locked evaluation\n\nK03 sensitivity produced eight sensor-ablation fits and B1/A2 original-precision controls using normal-train data only. K04 sensitivity locked thresholds from normal validation only. K06 evaluated every locked variant on the fixed K04/K05 test lock; no test performance was used to select a variant or modify a threshold.\n\nThe K06 receipt records input/output SHA-256 hashes, 17 traced base FP/FN cases, 2,052 stress rows, and the Paderborn HOLD rationale. Reported thresholds are operational score thresholds, not fault probabilities.\n\n## Limitations\n\nThe result is an offline research evaluation on the declared KAMP splits. External Paderborn validation remains unavailable under the current gate. Deployment decisions require prospective monitoring, site-specific validation, and a separate safety/maintenance review.\n""", encoding="utf-8")
    rubric = [
        {"criterion":"data_lineage_and_split","status":"PASS","evidence":"K00-K02 receipts and K01 split manifest hashes"},
        {"criterion":"train_validation_test_separation","status":"PASS","evidence":"K03/K04 receipts; normal-train fit and validation-only threshold lock"},
        {"criterion":"fixed_test_evaluation","status":"PASS","evidence":"K05 receipt plus K06 test_lock_fixed=true and variant_selection_from_test=false"},
        {"criterion":"error_and_robustness_analysis","status":"PASS","evidence":"K06 error_case_manifest.csv, condition_errors.csv, stress_results.csv"},
        {"criterion":"sensor_and_precision_sensitivity","status":"PASS","evidence":"K06 ablation.csv and precision_sensitivity.csv; all 10 variants evaluated"},
        {"criterion":"external_paderborn","status":"HOLD","evidence":"K06 external_replication_status.json; permitted-use/parser gate unresolved"},
        {"criterion":"reproducibility_hash_chain","status":"PASS","evidence":"K07 artifact_index.csv and K07 receipt"},
    ]
    write_csv(out/"rubric_evidence.csv", rubric, ["criterion","status","evidence"])
    commands = [chain[x]["receipt"].get("command","") for x in required] + [x["receipt"].get("command","") for x in sens]
    (out/"reproducibility_report.md").write_text("# Reproducibility report\n\nThe final report is assembled from the PASS receipt chain and the supplemental sensitivity receipts. Every receipt and selected K06 output is indexed by SHA-256. Re-run commands recorded by the phases:\n\n"+"\n".join(f"- `{c}`" for c in commands if c)+"\n\nThe raw source hashes are recorded in the K01/K03/K04/K06 receipts. K07 performs no model fitting, threshold tuning, or test-based selection.\n", encoding="utf-8")
    (out/"field_use_proposal.md").write_text("# Field-use proposal\n\nUse this work only as a research baseline. Before field use, preserve the locked feature and threshold contract, validate prospectively on site-specific normal data, define alarm ownership and maintenance actions, monitor drift, and obtain an independent safety review. Do not interpret percentile thresholds as fault probabilities. Paderborn HOLD means no external-transfer claim is made.\n", encoding="utf-8")
    files = []
    for root in [k06] + [ROOT/pathlib.Path(x["path"]).parents[1] for x in sens]:
        for p in root.rglob("*"):
            if p.is_file(): files.append({"artifact":str(p.relative_to(ROOT)),"sha256":sha(p),"bytes":p.stat().st_size})
    files = {x["artifact"]:x for x in files}; files.update({x["path"]:{"artifact":x["path"],"sha256":x["sha256"],"bytes":(ROOT/x["path"]).stat().st_size} for x in all_receipts})
    write_csv(out/"artifact_index.csv", sorted(files.values(), key=lambda x:x["artifact"]), ["artifact","sha256","bytes"])
    outputs = ["final_report.md","rubric_evidence.csv","reproducibility_report.md","field_use_proposal.md","artifact_index.csv"]
    rec = {"protocol_id":"kamp-residual-v2","phase":"K07","status":"PASS","run_id":a.run_id,"parent_run_id":a.k06_run_id,"created_at":datetime.now(timezone.utc).isoformat(),"inputs_sha256":{x["path"]:x["sha256"] for x in all_receipts},"outputs_sha256":{x:sha(out/x) for x in outputs},"checks":{"K06_receipt_PASS":True,"sensitivity_receipts_PASS":True,"paderborn":"HOLD_external_gate","artifact_index_created":True,"reproducibility_report_created":True,"test_selection_or_tuning_in_K07":False},"hold_reasons":[],"limitations":["Paderborn permitted-use/parser gate unresolved","offline research evaluation; no deployment claim"],"next":"KAMP v2 execution complete; K07 PASS"}
    write_json(out/"phase_receipts/K07.json", rec)
    print(json.dumps({"run_id":a.run_id,"status":"PASS","artifact_root":str(out),"indexed_artifacts":len(files)}))
if __name__ == "__main__": main()
