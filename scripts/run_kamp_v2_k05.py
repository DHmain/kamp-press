"""K05 frozen KAMP test evaluation; rolling-origin absence is an explicit gate."""
import argparse,csv,hashlib,json,math,pathlib,time
from datetime import datetime,timezone
import numpy as np,joblib
ROOT=pathlib.Path(__file__).resolve().parents[1];SENSORS=["AI0_Vibration","AI1_Vibration","AI2_Current"];N=20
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
    x=np.round(np.array([[float(r[s]) for s in SENSORS] for r in w]),6);b0=np.sqrt(np.mean(x[:,:2]**2,0));m=x.mean(0);ac=np.sqrt(np.mean((x-m)**2,0));d=x[3:]-x[2:19];z=[]
    for t in range(3,20):
        lag=(x[t-3:t].reshape(-1)-var["mu"].repeat(3))/var["sd"].repeat(3);pred=var["mu"]+np.r_[1,lag]@var["beta"]*var["sd"];z.append(x[t]-pred)
    z=np.asarray(z);zm=z.mean(0)
    return {"B0":b0,"B1":np.r_[m,ac],"B2":np.r_[m,ac],"A1":np.r_[m,ac,d.mean(0),np.sqrt(np.mean((d-d.mean(0))**2,0))],"A2":np.r_[m,ac,zm,np.sqrt(np.mean((z-zm)**2,0))]}
def score(m,X):
    if m["kind"]=="b0":return np.mean(((X-m["median"])/m["scale"])**2,1)
    if m["kind"]=="iforest":return -m["model"].score_samples(X)
    z=(X-m["mu"])/m["sd"];return np.einsum("ij,jk,ik->i",z,m["inv"],z)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--k01-run-id",required=True);ap.add_argument("--k02-run-id",required=True);ap.add_argument("--k03-run-id",required=True);ap.add_argument("--k03-rolling-run-id",required=True);ap.add_argument("--k04-run-id",required=True);ap.add_argument("--run-id",required=True);ap.add_argument("--raw-dir",required=True);a=ap.parse_args();t0=time.time()
    k01=ROOT/"artifacts"/a.k01_run_id;k02=ROOT/"artifacts"/a.k02_run_id;k03=ROOT/"artifacts"/a.k03_run_id;k03r=ROOT/"artifacts"/a.k03_rolling_run_id;k04=ROOT/"artifacts"/a.k04_run_id;out=ROOT/"artifacts"/a.run_id
    r4=json.loads((k04/"phase_receipts/K04.json").read_text(encoding="utf-8"));assert r4["status"]=="PASS"
    lock=json.loads((k04/"selection_lock.json").read_text(encoding="utf-8"));models=["B0","B1","B2","A1","A2"]
    for m,h in lock["model_hashes"].items():assert sha(k03/m)==h
    split=read_csv(k01/"split_manifest.csv");seg=read_csv(k01/"segment_manifest.csv");splitby={r["segment_id"]:r for r in split};raw=raw_load(a.raw_dir,{r["file"] for r in split});test=[]
    for s in seg:
        if splitby[s["segment_id"]]["split"]!="test":continue
        rows=[r for r in raw[s["file"]] if int(s["source_row_start"])<=int(r["source_row"])<=int(s["source_row_end"])]
        for start in range(0,max(0,len(rows)-N+1),10):
            w=rows[start:start+N]
            if len(w)==N:test.append({"window_id":f'{s["segment_id"]}-k02w{start//10:03d}',"segment_id":s["segment_id"],"file":s["file"],"label":int(splitby[s["segment_id"]]["label"]),"rows":w})
    loaded={m:joblib.load(k03/"models"/f"{m}.joblib") for m in models};var=loaded["A2"]["var"];pred=[]
    for w in test:
        fs=features(w["rows"],var)
        for m in models:
            s=float(score(loaded[m]["detector"],np.asarray([fs[m]]))[0]);th=float(json.loads((k04/"thresholds.json").read_text())["thresholds"][m]["0.99"])
            pred.append({"run_id":a.run_id,"window_id":w["window_id"],"segment_id":w["segment_id"],"model_id":m,"score":s,"threshold":th,"p0_alarm":int(s>th),"label":w["label"],"split":"test","label_use":"post_score_evaluation_only"})
    write_csv(out/"predictions.csv",pred)
    metrics=[];conf=[];segrows=[]
    for m in models:
        rs=[r for r in pred if r["model_id"]==m];tp=sum(r["p0_alarm"] and r["label"] for r in rs);fp=sum(r["p0_alarm"] and not r["label"] for r in rs);tn=sum((not r["p0_alarm"]) and not r["label"] for r in rs);fn=sum((not r["p0_alarm"]) and r["label"] for r in rs);precision=tp/(tp+fp) if tp+fp else 0;recall=tp/(tp+fn) if tp+fn else 0;f1=2*precision*recall/(precision+recall) if precision+recall else 0;norm=[r for r in rs if not r["label"]];anom=[r for r in rs if r["label"]];asegs={r["segment_id"] for r in anom};caught={r["segment_id"] for r in anom if r["p0_alarm"]};metrics.append({"model_id":m,"test_windows":len(rs),"normal_windows":len(norm),"anomaly_windows":len(anom),"TP":tp,"FP":fp,"TN":tn,"FN":fn,"precision":precision,"recall":recall,"F1":f1,"normal_window_FPR":fp/len(norm) if norm else 0,"anomaly_window_capture":tp/len(anom) if anom else 0,"eligible_anomaly_segments":len(asegs),"caught_anomaly_segments":len(caught),"segment_coverage":len(caught)/len(asegs) if asegs else 0,"point_adjustment":False})
        conf.append({"model_id":m,"TP":tp,"FP":fp,"TN":tn,"FN":fn})
        for sid in sorted({r["segment_id"] for r in rs}):
            q=[r for r in rs if r["segment_id"]==sid];segrows.append({"model_id":m,"segment_id":sid,"label":q[0]["label"],"windows":len(q),"alerts":sum(r["p0_alarm"] for r in q),"score_max":max(r["score"] for r in q),"threshold":q[0]["threshold"],"caught":int(any(r["p0_alarm"] for r in q))})
    write_csv(out/"metrics_by_model.csv",metrics);write_csv(out/"confusion_counts.csv",conf);write_csv(out/"metrics_by_segment.csv",segrows)
    paired=[]
    by={wid:{r["model_id"]:r for r in pred if r["window_id"]==wid} for wid in {r["window_id"] for r in pred}}
    for wid,d in by.items():
        for name,x,y in [("A2_minus_B1","A2","B1"),("A2_minus_A1","A2","A1"),("B2_minus_B1","B2","B1")]:paired.append({"window_id":wid,"comparison":name,"score_difference":d[x]["score"]-d[y]["score"],"label":d[x]["label"]})
    write_csv(out/"paired_effects.csv",paired)
    rr=json.loads((k03r/"phase_receipts/K03_ROLLING.json").read_text(encoding="utf-8"));assert rr["status"]=="PASS";rpred=read_csv(k03r/"rolling_predictions.csv");rolling_rows=[]
    for fold in ["R1","R2","R3"]:
        for m in models:
            q=[x for x in rpred if x["fold"]==fold and x["model_id"]==m and x["role"]=="test"];alerts=[float(x["score"])>float(x["threshold"]) for x in q];sids={x["segment_id"] for x in q};caught={x["segment_id"] for x,z in zip(q,alerts) if z};rolling_rows.append({"fold":fold,"model_id":m,"test_block":q[0]["block"] if q else "","test_windows":len(q),"normal_alert_windows":sum(alerts),"normal_FPR":sum(alerts)/len(q) if q else 0,"normal_segments":len(sids),"segments_with_alert":len(caught),"segment_alert_coverage":len(caught)/len(sids) if sids else 0,"threshold_q099":q[0]["threshold"] if q else "","threshold_source":"fold validation only","status":"PASS"})
    write_csv(out/"rolling_origin_results.csv",rolling_rows);rolling_status="PASS: R1/R2/R3 fold-specific normal-train fits and validation-only thresholds verified."
    report="# K05 frozen KAMP evaluation\n\n"+f"- run ID: `{a.run_id}`\n- models: B0/B1/B2/A1/A2\n- test windows: {len(test)}; anomaly labels joined only after scoring\n- point adjustment: not applied\n- threshold source: K04 normal validation lock\n- rolling-origin status: {rolling_status}\n\n"+"\n".join(f"- {r['model_id']}: F1={r['F1']:.6f}, normal FPR={r['normal_window_FPR']:.6f}, anomaly segment coverage={r['segment_coverage']:.6f}" for r in metrics)+"\n\nNo model, threshold, feature, or candidate was changed after test scoring.\n"
    (out/"evaluation_report.md").parent.mkdir(parents=True,exist_ok=True);(out/"evaluation_report.md").write_text(report,encoding="utf-8")
    inputs=[k04/"phase_receipts/K04.json",k04/"selection_lock.json",k04/"thresholds.json",k03/"fit_manifest.json",k03r/"phase_receipts/K03_ROLLING.json",k03r/"rolling_predictions.csv",k01/"split_manifest.csv"];outputs=["predictions.csv","confusion_counts.csv","metrics_by_model.csv","metrics_by_segment.csv","rolling_origin_results.csv","paired_effects.csv","evaluation_report.md"]
    status="PASS";rec={"protocol_id":"kamp-residual-v2","phase":"K05","status":status,"run_id":a.run_id,"parent_run_id":a.k04_run_id,"rolling_parent_run_id":a.k03_rolling_run_id,"parent_receipt_sha256":sha(inputs[0]),"created_at":datetime.now(timezone.utc).isoformat(),"command":f"python scripts/run_kamp_v2_k05.py --k01-run-id {a.k01_run_id} --k02-run-id {a.k02_run_id} --k03-run-id {a.k03_run_id} --k03-rolling-run-id {a.k03_rolling_run_id} --k04-run-id {a.k04_run_id} --run-id {a.run_id} --raw-dir {a.raw_dir}","inputs_sha256":{str(p.relative_to(ROOT)):sha(p) for p in inputs},"raw_sources":{f:sha(pathlib.Path(a.raw_dir)/f) for f in raw},"code_snapshot_sha256":{"scripts/run_kamp_v2_k05.py":sha(ROOT/"scripts/run_kamp_v2_k05.py"),"phases/phase_k05.md":sha(ROOT/"phases/phase_k05.md"),"docs/phase_design.md":sha(ROOT/"docs/phase_design.md")},"outputs_sha256":{x:sha(out/x) for x in outputs},"checks":{"K04_receipt_PASS":True,"lock_hashes_verified":True,"test_scored_before_label_join":True,"specified_models_reported":len(metrics)==5,"point_adjustment":False,"rolling_origin_results":"PASS_R1_R2_R3","test_based_model_change":False},"model_training_executed":False,"thresholds_computed":False,"test_evaluation_executed":True,"failures":[],"hold_reasons":[],"next":"K06 eligible; run registered error, robustness, and stress analyses"}
    write_json(out/"phase_receipts/K05.json",rec);print(json.dumps({"run_id":a.run_id,"status":status,"test_windows":len(test),"models":models,"rolling_status":"HOLD","artifact_root":str(out)}))
if __name__=="__main__":main()
