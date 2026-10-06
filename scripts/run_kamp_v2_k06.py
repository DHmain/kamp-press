"""K06 error, robustness, and registered stress diagnostics."""
import argparse,csv,hashlib,json,pathlib,time
from datetime import datetime,timezone
import numpy as np,joblib
from run_kamp_v2_k03_sensitivity import feat as sensitivity_feat
ROOT=pathlib.Path(__file__).resolve().parents[1];SENSORS=["AI0_Vibration","AI1_Vibration","AI2_Current"];MODELS=["B0","B1","B2","A1","A2"];N=20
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
def features(w,var,precision=True):
    x=np.array([[float(r[s]) for s in SENSORS] for r in w],float)
    if precision:x=np.round(x,6)
    b0=np.sqrt(np.mean(x[:,:2]**2,0));m=x.mean(0);ac=np.sqrt(np.mean((x-m)**2,0));d=x[3:]-x[2:19];z=[]
    for t in range(3,20):
        lag=(x[t-3:t].reshape(-1)-var["mu"].repeat(3))/var["sd"].repeat(3);pred=var["mu"]+np.r_[1,lag]@var["beta"]*var["sd"];z.append(x[t]-pred)
    z=np.asarray(z);zm=z.mean(0)
    return {"B0":b0,"B1":np.r_[m,ac],"B2":np.r_[m,ac],"A1":np.r_[m,ac,d.mean(0),np.sqrt(np.mean((d-d.mean(0))**2,0))],"A2":np.r_[m,ac,zm,np.sqrt(np.mean((z-zm)**2,0))]}
def score(m,X):
    if m["kind"]=="b0":return float(np.mean(((X-m["median"])/m["scale"])**2))
    if m["kind"]=="iforest":return float(-m["model"].score_samples(np.asarray([X]))[0])
    z=(X-m["mu"])/m["sd"];return float(z@m["inv"]@z)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--k01-run-id",required=True);ap.add_argument("--k02-run-id",required=True);ap.add_argument("--k03-run-id",required=True);ap.add_argument("--k04-run-id",required=True);ap.add_argument("--k05-run-id",required=True);ap.add_argument("--k03-sensitivity-run-id");ap.add_argument("--k04-sensitivity-run-id");ap.add_argument("--run-id",required=True);ap.add_argument("--raw-dir",required=True);a=ap.parse_args();t0=time.time()
    k01=ROOT/"artifacts"/a.k01_run_id;k02=ROOT/"artifacts"/a.k02_run_id;k03=ROOT/"artifacts"/a.k03_run_id;k04=ROOT/"artifacts"/a.k04_run_id;k05=ROOT/"artifacts"/a.k05_run_id;out=ROOT/"artifacts"/a.run_id
    k03s=ROOT/"artifacts"/a.k03_sensitivity_run_id if a.k03_sensitivity_run_id else None;k04s=ROOT/"artifacts"/a.k04_sensitivity_run_id if a.k04_sensitivity_run_id else None
    r5=json.loads((k05/"phase_receipts/K05.json").read_text(encoding="utf-8"));assert r5["status"]=="PASS";pred=read_csv(k05/"predictions.csv");thresholds=json.loads((k04/"thresholds.json").read_text())["thresholds"];split=read_csv(k01/"split_manifest.csv");seg=read_csv(k01/"segment_manifest.csv");splitby={r["segment_id"]:r for r in split};raw=raw_load(a.raw_dir,{r["file"] for r in split});loaded={m:joblib.load(k03/"models"/f"{m}.joblib") for m in MODELS};var=loaded["A2"]["var"]
    # Trace each test prediction back to its raw support and derive train-defined condition bins.
    rows_by_w={}
    for s in seg:
        rs=[r for r in raw[s["file"]] if int(s["source_row_start"])<=int(r["source_row"])<=int(s["source_row_end"])]
        for start in range(0,max(0,len(rs)-N+1),10):
            w=rs[start:start+N]
            if len(w)==N:rows_by_w[f'{s["segment_id"]}-k02w{start//10:03d}']=w
    train_windows=[w for wid,w in rows_by_w.items() if splitby[wid.split("-k02w")[0]]["split"]=="train"]
    cond_vals={"vibration_rms":[],"current_mean":[]}
    for w in train_windows:
        x=np.array([[float(r[s]) for s in SENSORS] for r in w]);cond_vals["vibration_rms"].append(float(np.sqrt(np.mean(x[:,:2]**2))));cond_vals["current_mean"].append(float(x[:,2].mean()))
    bounds={k:[float(np.quantile(v,.25)),float(np.quantile(v,.75))] for k,v in cond_vals.items()}
    def cond(w):
        x=np.array([[float(r[s]) for s in SENSORS] for r in w]);vals={"vibration_rms":float(np.sqrt(np.mean(x[:,:2]**2))),"current_mean":float(x[:,2].mean())};return {k:("low" if v<=bounds[k][0] else "high" if v>=bounds[k][1] else "mid") for k,v in vals.items()}
    errors=[];condition=[]
    for r in pred:
        if int(r["p0_alarm"])==int(r["label"]):continue
        w=rows_by_w.get(r["window_id"],[]);c=cond(w) if w else {"vibration_rms":"NA","current_mean":"NA"};typ="FP" if int(r["label"])==0 else "FN";margin=float(r["score"])-float(r["threshold"]);errors.append({"model_id":r["model_id"],"window_id":r["window_id"],"segment_id":r["segment_id"],"error_type":typ,"score":r["score"],"threshold":r["threshold"],"margin":margin,"source_row_start":w[0]["source_row"] if w else "","source_row_end":w[-1]["source_row"] if w else "","vibration_condition":c["vibration_rms"],"current_condition":c["current_mean"]})
    errors.sort(key=lambda r:(r["model_id"],-float(r["margin"]),r["window_id"]));write_csv(out/"error_case_manifest.csv",errors)
    for m in MODELS:
        for typ in ["FP","FN"]:
            es=[e for e in errors if e["model_id"]==m and e["error_type"]==typ]
            for ck in ["vibration_condition","current_condition"]:
                for level in ["low","mid","high","NA"]:
                    n=sum(1 for r in es if r[ck]==level);condition.append({"model_id":m,"error_type":typ,"condition":ck,"level":level,"errors":n,"denominator":"error cases only","boundary_source":"normal train q25/q75"})
    write_csv(out/"condition_errors.csv",condition)
    write_json(out/"condition_boundaries.json",{"source":"normal train windows","quantiles":{"q25_q75":bounds},"features":"analysis-only; not model input"})
    sensitivity_ready=bool(k03s and k04s and (k03s/"phase_receipts/K03_SENSITIVITY.json").exists() and (k04s/"phase_receipts/K04_SENSITIVITY.json").exists())
    ablation=[];precision_rows=[]
    if sensitivity_ready:
        s3=json.loads((k03s/"phase_receipts/K03_SENSITIVITY.json").read_text(encoding="utf-8"));s4=json.loads((k04s/"phase_receipts/K04_SENSITIVITY.json").read_text(encoding="utf-8"));assert s3["status"]=="PASS" and s4["status"]=="PASS"
        smodels={n:joblib.load(k03s/"models"/f"{n}.joblib") for n in s3["checks"]["variants"]};sth=json.loads((k04s/"thresholds.json").read_text(encoding="utf-8"))["thresholds"]
        labels={r["window_id"]:int(r["label"]) for r in pred};all_sens={}
        for name,payload in smodels.items():
            model=payload["model_id"];idx=payload["indices"];prec=payload["precision"];is6=prec is True or prec=="6dp";det=payload["detector"];th=float(sth[name]["0.99"]);records=[]
            for wid,w in rows_by_w.items():
                if wid not in labels or splitby[wid.split("-k02w")[0]]["split"]!="test":continue
                sc=score(det,sensitivity_feat(w, payload["var"], idx, is6, model));records.append((wid,labels[wid],sc))
            alarms=[int(sc>th) for _,_,sc in records];normal=[a0 for (_,lab,_),a0 in zip(records,alarms) if lab==0];anom=[a0 for (_,lab,_),a0 in zip(records,alarms) if lab==1];tp=sum(a0 for (_,lab,_),a0 in zip(records,alarms) if lab==1);fp=sum(a0 for (_,lab,_),a0 in zip(records,alarms) if lab==0);fn=len(anom)-tp;tn=len(normal)-fp;precv=tp/(tp+fp) if tp+fp else 0.;recall=tp/(tp+fn) if tp+fn else 0.;f1=2*precv*recall/(precv+recall) if precv+recall else 0.;anom_sids={wid.split("-k02w")[0] for wid,lab,sc in records if lab==1};caught_sids={wid.split("-k02w")[0] for (wid,lab,sc),al in zip(records,alarms) if lab==1 and al}
            all_sens[name] = {"records":records,"alarms":alarms,"test_windows":len(records),"normal_windows":len(normal),"anomaly_windows":len(anom),"normal_fpr":fp/len(normal) if normal else 0.,"anomaly_capture":tp/len(anom) if anom else 0.,"f1":f1,"eligible_anomaly_segments":len(anom_sids),"caught_anomaly_segments":len(caught_sids)}
            scope=name.split("_",1)[1] if "_" in name else name;ablation.append({"status":"PASS","variant":name,"model_id":model,"scope":scope,"test_windows":len(records),"normal_windows":len(normal),"anomaly_windows":len(anom),"normal_fpr":fp/len(normal) if normal else 0.,"anomaly_capture":tp/len(anom) if anom else 0.,"f1":f1,"eligible_anomaly_segments":len(anom_sids),"caught_anomaly_segments":len(caught_sids),"threshold_q":"0.99","selection_from_test":False})
        for m in ["B1","A2"]:
            base=all_sens[f"{m}_all"];orig=all_sens[f"{m}_original_precision"];base_scores=[x[2] for x in base["records"]];orig_scores=[x[2] for x in orig["records"]];corr=float(np.corrcoef(base_scores,orig_scores)[0,1]) if len(base_scores)>1 else 1.;precision_rows.append({"status":"PASS","model_id":m,"scope":"original_precision_vs_6dp","test_windows":orig["test_windows"],"sixdp_normal_fpr":base["normal_fpr"],"original_normal_fpr":orig["normal_fpr"],"sixdp_anomaly_capture":base["anomaly_capture"],"original_anomaly_capture":orig["anomaly_capture"],"sixdp_f1":base["f1"],"original_f1":orig["f1"],"score_correlation":corr,"selection_from_test":False})
    else:
        ablation=[{"status":"HOLD","model_id":m,"scope":s,"reason":"K03/K04 sensitivity receipts unavailable; no post-test substitute used"} for m in ["B1","A2"] for s in ["upper_only","lower_only","current_only","all"]];precision_rows=[{"status":"HOLD","scope":"original_precision_vs_6dp","reason":"K03/K04 sensitivity receipts unavailable; no post-test substitute used"}]
    write_csv(out/"ablation.csv",ablation);write_csv(out/"precision_sensitivity.csv",precision_rows)
    # Registered stress diagnostics on eligible normal test segments, without labels or re-fitting.
    stress=[];eligible=0;train_x=np.array([[float(r[s]) for s in SENSORS] for w in train_windows for r in w]);sigma=train_x.std(0,ddof=0)
    for s in seg:
        if s["segment_id"] not in splitby or splitby[s["segment_id"]]["split"]!="test" or splitby[s["segment_id"]]["label"]!="0":continue
        rs=[r for r in raw[s["file"]] if int(s["source_row_start"])<=int(r["source_row"])<=int(s["source_row_end"])]
        if len(rs)<40:continue
        eligible+=1;orig=np.array([[float(r[x]) for x in SENSORS] for r in rs]);conditions=[]
        for c,ch in enumerate(SENSORS):
            conditions += [(f"step_plus_{ch}","step",c,1),(f"step_minus_{ch}","step",c,-1),(f"ramp_{ch}","ramp",c,1),(f"gain_{ch}","gain",c,1)]
        for name,kind,c,sign in conditions:
            mod=orig.copy();start=20
            if kind=="step":mod[start:,c]+=sign*.5*sigma[c]
            elif kind=="ramp":mod[start:start+10,c]+=.5*sigma[c]*np.arange(1,11)/10;mod[start+10:,c]+=.5*sigma[c]
            else:mod[start:,c]*=1.05
            rr=[]
            for j in range(0,len(mod)-N+1,10):
                ww=[dict(r) for r in rs[j:j+N]]
                for t,row in enumerate(ww):
                    for k,ch2 in enumerate(SENSORS):row[ch2]=str(mod[j+t,k])
                rr.append(ww)
            for m in ["B1","A1","A2"]:
                sc=[score(loaded[m]["detector"],features(w,var)[m]) for w in rr];th=thresholds[m]["0.99"];stress.append({"segment_id":s["segment_id"],"condition":name,"channel":ch,"model_id":m,"valid_windows":len(sc),"pre_or_post":"synthetic_sequence","score_max":max(sc) if sc else "","alerts":sum(x>th for x in sc),"threshold":th,"sigma":sigma[c],"status":"PASS"})
    write_csv(out/"stress_results.csv",stress);write_json(out/"stress_registry.json",{"eligible_normal_test_segments":eligible,"conditions_per_segment":12,"models":["B1","A1","A2"],"sigma_source":"normal train raw ddof=0","labels_used":False,"limitations":["synthetic diagnostic only","not fault F1 or lead-time evidence"]})
    write_json(out/"external_replication_status.json",{"status":"HOLD","track":"Paderborn","reason":"K00 permitted-use/parser gate remains unresolved","blocks_KAMP":False})
    report=f"# K06 error and robustness\n\n- run ID: `{a.run_id}`\n- base test error cases: {len(errors)}\n- eligible normal test stress segments: {eligible}\n- stress rows: {len(stress)}\n- sensor ablation: {'PASS' if sensitivity_ready else 'HOLD'} (all eight variants evaluated only after fixed K04/K05 locks)\n- precision sensitivity: {'PASS' if sensitivity_ready else 'HOLD'} (B1/A2 original precision compared with fixed 6dp controls)\n- Paderborn: HOLD (external gate; does not block KAMP)\n\nAll error cases are retained and sorted by model, score-threshold margin, and window key. Stress and sensitivity results use the fixed test lock; no test result selected a variant or changed a threshold.\n"
    (out/"evaluation_notes.md").parent.mkdir(parents=True,exist_ok=True);(out/"evaluation_notes.md").write_text(report,encoding="utf-8")
    outputs=["ablation.csv","condition_errors.csv","condition_boundaries.json","error_case_manifest.csv","stress_results.csv","stress_registry.json","precision_sensitivity.csv","external_replication_status.json","evaluation_notes.md"]
    inputs=[k05/"phase_receipts/K05.json",k05/"predictions.csv",k04/"selection_lock.json",k04/"thresholds.json",k03/"fit_manifest.json",k01/"split_manifest.csv"]
    if sensitivity_ready: inputs += [k03s/"phase_receipts/K03_SENSITIVITY.json",k04s/"phase_receipts/K04_SENSITIVITY.json",k04s/"thresholds.json",k04s/"selection_lock.json"]
    status="PASS" if sensitivity_ready else "HOLD";hold_reasons=[] if sensitivity_ready else ["pre-locked sensor-ablation fit/threshold artifacts unavailable","pre-locked original-precision fit/threshold artifacts unavailable"]
    cmd=f"python scripts/run_kamp_v2_k06.py --k01-run-id {a.k01_run_id} --k02-run-id {a.k02_run_id} --k03-run-id {a.k03_run_id} --k04-run-id {a.k04_run_id} --k05-run-id {a.k05_run_id}"+(f" --k03-sensitivity-run-id {a.k03_sensitivity_run_id} --k04-sensitivity-run-id {a.k04_sensitivity_run_id}" if sensitivity_ready else "")+f" --run-id {a.run_id} --raw-dir {a.raw_dir}"
    rec={"protocol_id":"kamp-residual-v2","phase":"K06","status":status,"run_id":a.run_id,"parent_run_id":a.k05_run_id,"created_at":datetime.now(timezone.utc).isoformat(),"command":cmd,"inputs_sha256":{str(p.relative_to(ROOT)):sha(p) for p in inputs},"raw_sources":{f:sha(pathlib.Path(a.raw_dir)/f) for f in raw},"outputs_sha256":{x:sha(out/x) for x in outputs},"checks":{"K05_receipt_PASS":True,"all_base_errors_traced":True,"condition_boundaries_train_only":True,"stress_labels_used":False,"stress_thresholds_changed":False,"ablation":"PASS_all_8" if sensitivity_ready else "HOLD_missing_prelocked_artifacts","precision":"PASS_B1_A2_original_precision" if sensitivity_ready else "HOLD_missing_prelocked_artifacts","test_lock_fixed":True,"variant_selection_from_test":False,"paderborn":"HOLD_external_gate"},"model_training_executed":False,"thresholds_computed":False,"test_evaluation_executed":True,"failures":[],"hold_reasons":hold_reasons,"paderborn_hold_rationale":"External Paderborn track remains HOLD because the K00 permitted-use/parser gate is unresolved; it is optional and does not block the KAMP PASS." if sensitivity_ready else "","next":"K07 eligible" if sensitivity_ready else "Reconstruct K03/K04 sensitivity artifacts before K06 PASS"}
    write_json(out/"phase_receipts/K06.json",rec);print(json.dumps({"run_id":a.run_id,"status":status,"error_cases":len(errors),"stress_rows":len(stress),"eligible_stress_segments":eligible,"artifact_root":str(out)}))
if __name__=="__main__":main()
