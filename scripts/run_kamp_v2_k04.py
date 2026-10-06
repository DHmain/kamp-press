"""K04 normal-validation threshold and selection lock."""
import argparse,csv,hashlib,json,pathlib,math,time
from datetime import datetime,timezone
import numpy as np,joblib
ROOT=pathlib.Path(__file__).resolve().parents[1]; SENSORS=["AI0_Vibration","AI1_Vibration","AI2_Current"];N=20
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read_csv(p):
    with p.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def write_json(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2,default=float)+"\n",encoding="utf-8")
def write_csv(p,rows,fields=None):
    p.parent.mkdir(parents=True,exist_ok=True);fields=fields or (list(rows[0]) if rows else ["status"])
    with p.open("w",encoding="utf-8",newline="") as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def raw_load(root,files):
    out={}
    for f in files:
        rows=read_csv(pathlib.Path(root)/f)
        for i,r in enumerate(rows,2):r["source_row"]=str(i)
        z=[]
        for r in rows:
            if not z or any(z[-1].get(k)!=r.get(k) for k in ["TimeStamp"]+SENSORS+["Equipment_state"]):z.append(r)
        out[f]=z
    return out
def features(w,var):
    x=np.round(np.array([[float(r[s]) for s in SENSORS] for r in w]),6);b0=np.sqrt(np.mean(x[:,:2]**2,0));m=x.mean(0);ac=np.sqrt(np.mean((x-m)**2,0));d=x[3:]-x[2:19]
    z=[]
    for t in range(3,20):
        lag=(x[t-3:t].reshape(-1)-var["mu"].repeat(3))/var["sd"].repeat(3);pred=var["mu"]+np.r_[1,lag]@var["beta"]*var["sd"];z.append(x[t]-pred)
    z=np.asarray(z);zm=z.mean(0);a2=np.r_[m,ac,zm,np.sqrt(np.mean((z-zm)**2,0))];a1=np.r_[m,ac,d.mean(0),np.sqrt(np.mean((d-d.mean(0))**2,0))]
    return {"B0":b0,"B1":np.r_[m,ac],"B2":np.r_[m,ac],"A1":a1,"A2":a2}
def threshold(x,q):
    x=np.sort(np.asarray(x,float));return float(x[max(0,min(len(x)-1,math.ceil(q*len(x))-1))])
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--k01-run-id",required=True);ap.add_argument("--k02-run-id",required=True);ap.add_argument("--k03-run-id",required=True);ap.add_argument("--run-id",required=True);ap.add_argument("--raw-dir",required=True);a=ap.parse_args();t0=time.time()
    k01=ROOT/"artifacts"/a.k01_run_id;k02=ROOT/"artifacts"/a.k02_run_id;k03=ROOT/"artifacts"/a.k03_run_id;out=ROOT/"artifacts"/a.run_id
    r3=json.loads((k03/"phase_receipts/K03.json").read_text(encoding="utf-8"));assert r3["status"]=="PASS"
    split=read_csv(k01/"split_manifest.csv");seg=read_csv(k01/"segment_manifest.csv");splitby={r["segment_id"]:r for r in split};raw=raw_load(a.raw_dir,{r["file"] for r in split})
    # Reconstruct the same valid K02 windows and retain validation only.
    val=[]
    for s in seg:
        if splitby[s["segment_id"]]["split"]!="validation":continue
        rows=[r for r in raw[s["file"]] if int(s["source_row_start"])<=int(r["source_row"])<=int(s["source_row_end"])]
        for start in range(0,max(0,len(rows)-N+1),10):
            w=rows[start:start+N]
            if len(w)==N:val.append({"window_id":f'{s["segment_id"]}-k02w{start//10:03d}',"segment_id":s["segment_id"],"file":s["file"],"rows":w})
    models=["B0","B1","B2","A1","A2"];loaded={m:joblib.load(k03/"models"/f"{m}.joblib") for m in models};var=loaded["A2"]["var"]
    preds=[];thresholds={};qset=[.99,.95,.975]
    for m in models:
        model=loaded[m]["detector"];X=np.asarray([features(w["rows"],var)[m] for w in val]);kind=model["kind"]
        if kind=="b0":score=np.mean(((X-model["median"])/model["scale"])**2,1)
        elif kind=="iforest":score=-model["model"].score_samples(X)
        else:
            z=(X-model["mu"])/model["sd"];score=np.einsum("ij,jk,ik->i",z,model["inv"],z)
        assert np.isfinite(score).all() and np.ptp(score)>0
        thresholds[m]={str(q):threshold(score,q) for q in qset}
        for w,s in zip(val,score):preds.append({"run_id":a.run_id,"window_id":w["window_id"],"segment_id":w["segment_id"],"model_id":m,"score":float(s),"split":"validation","label":"0","fit_source":"K03 normal_train","threshold_q099":thresholds[m]["0.99"]})
    # Lock alarm semantics without selecting by validation FPR.
    for row in preds:
        th=thresholds[row["model_id"]]["0.99"];row["p0_alarm"]=str(float(row["score"])>th);row["p1_alarm"]="false"
    for m in models:
        by={}
        for row in preds:
            if row["model_id"]==m:by.setdefault(row["segment_id"],[]).append(row)
        for rs in by.values():
            for i,r in enumerate(rs):r["p1_alarm"]=str(i>0 and float(rs[i-1]["score"])>thresholds[m]["0.99"] and float(r["score"])>thresholds[m]["0.99"])
    write_csv(out/"validation_predictions.csv",preds)
    write_json(out/"thresholds.json",{"protocol_id":"kamp-residual-v2","phase":"K04","primary_q":.99,"sensitivity_q":[.95,.975],"quantile_rule":"ceil(q*n) order statistic, zero-based index ceil(q*n)-1","exceedance":"score > threshold","policies":{"P0":"single-window exceedance","P1":"two consecutive exceedances within segment"},"thresholds":thresholds,"validation_windows":len(val),"selection_rule":"fixed B1 research reference; no validation-FPR winner selection","probability_claim":False})
    model_hashes={f"models/{m}.joblib":sha(k03/"models"/f"{m}.joblib") for m in models}; lock={"protocol_id":"kamp-residual-v2","phase":"K04","run_id":a.run_id,"parent_run_id":a.k03_run_id,"locked_at":datetime.now(timezone.utc).isoformat(),"reference_model":"B1","candidate_models":models,"fit_source":"K03 normal_train only","threshold_source":"normal validation only","split_scope":{"normal_train":359,"normal_validation":120,"normal_test":120,"anomaly":"test-only and not read"},"policies":{"primary":"P0","auxiliary":"P1"},"q":{"primary":.99,"sensitivity":[.95,.975]},"model_hashes":model_hashes,"input_hashes":{"K03_receipt":sha(k03/"phase_receipts/K03.json"),"K03_fit_manifest":sha(k03/"fit_manifest.json"),"K02_feature_schema":sha(k02/"feature_schema.json"),"K01_split_manifest":sha(k01/"split_manifest.csv")},"post_hoc":True,"selection_after_test":False,"scope_locked":{"core_five":True,"sensor_ablation":True,"precision_sensitivity":True,"stress_12":True,"paderborn_optional":"HOLD"},"probability_claim":False}
    write_json(out/"selection_lock.json",lock);(out/"reference_model_rationale.md").write_text("# K04 reference model rationale\n\nB1 is the pre-specified research reference from K00. It is not selected by validation FPR, F1, or any test result. K04 locks B1 as the comparison reference while retaining all five candidates. Normal percentiles define operational score thresholds only; they are not fault probabilities.\n",encoding="utf-8")
    inputs=[k03/"phase_receipts/K03.json",k03/"fit_manifest.json",k02/"feature_schema.json",k01/"split_manifest.csv"];outputs=["validation_predictions.csv","thresholds.json","reference_model_rationale.md","selection_lock.json"]
    rec={"protocol_id":"kamp-residual-v2","phase":"K04","status":"PASS","run_id":a.run_id,"parent_run_id":a.k03_run_id,"parent_receipt_sha256":sha(inputs[0]),"created_at":datetime.now(timezone.utc).isoformat(),"command":f"python scripts/run_kamp_v2_k04.py --k01-run-id {a.k01_run_id} --k02-run-id {a.k02_run_id} --k03-run-id {a.k03_run_id} --run-id {a.run_id} --raw-dir {a.raw_dir}","inputs_sha256":{str(p.relative_to(ROOT)):sha(p) for p in inputs},"raw_sources":{f:sha(pathlib.Path(a.raw_dir)/f) for f in raw},"code_snapshot_sha256":{"scripts/run_kamp_v2_k04.py":sha(ROOT/"scripts/run_kamp_v2_k04.py"),"phases/phase_k04.md":sha(ROOT/"phases/phase_k04.md"),"docs/phase_design.md":sha(ROOT/"docs/phase_design.md")},"outputs_sha256":{x:sha(out/x) for x in outputs},"checks":{"K03_receipt_PASS":True,"validation_only":True,"validation_windows":len(val),"all_models_finite":True,"all_models_non_degenerate":True,"primary_q":.99,"sensitivity_q":[.95,.975],"reference_model":"B1","winner_selection_by_validation_FPR":False,"test_or_anomaly_used":False,"selection_lock_created":True},"model_training_executed":False,"thresholds_computed":True,"test_evaluation_executed":False,"elapsed_seconds":time.time()-t0,"failures":[],"next":"K05 eligible; evaluate frozen models and thresholds on fixed test"}
    write_json(out/"phase_receipts/K04.json",rec);print(json.dumps({"run_id":a.run_id,"status":"PASS","validation_windows":len(val),"models":models,"primary_q":.99,"artifact_root":str(out)}))
if __name__=="__main__":main()
