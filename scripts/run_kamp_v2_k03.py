"""K03 normal-train-only fitting and block OOF for kamp-residual-v2."""
import argparse, csv, hashlib, json, pathlib, time
from datetime import datetime, timezone
import numpy as np
from sklearn.ensemble import IsolationForest
import joblib

ROOT=pathlib.Path(__file__).resolve().parents[1]
SENSORS=["AI0_Vibration","AI1_Vibration","AI2_Current"]
N=20

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read_csv(p):
    with p.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def write_json(p,x):
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(x,indent=2,default=float)+"\n",encoding="utf-8")
def write_csv(p,rows,fields=None):
    p.parent.mkdir(parents=True,exist_ok=True); fields=fields or (list(rows[0]) if rows else ["status"])
    with p.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
def load_raw(raw_dir,files):
    out={}
    for file in files:
        rows=read_csv(pathlib.Path(raw_dir)/file)
        for i,r in enumerate(rows,2): r["source_row"]=str(i)
        z=[]
        for r in rows:
            if not z or any(z[-1].get(k)!=r.get(k) for k in ["TimeStamp"]+SENSORS+["Equipment_state"]): z.append(r)
        out[file]=z
    return out
def base_features(w,precision=True):
    x=np.array([[float(r[s]) for s in SENSORS] for r in w],float)
    if precision: x=np.round(x,6)
    b0=np.sqrt(np.mean(x[:,:2]**2,axis=0)); m=x.mean(0); ac=np.sqrt(np.mean((x-m)**2,axis=0))
    d=x[3:]-x[2:19]; a1=np.r_[m,ac,d.mean(0),np.sqrt(np.mean((d-d.mean(0))**2,axis=0))]
    return b0,np.r_[m,ac],a1
def fit_var(seg,segment_ids,raw):
    X=[];Y=[]
    for s in seg:
        if s["segment_id"] not in segment_ids: continue
        rows=raw[s["file"]]; a=int(s["source_row_start"]);b=int(s["source_row_end"])
        z=[r for r in rows if a<=int(r["source_row"])<=b]
        v=np.array([[float(r[x]) for x in SENSORS] for r in z],float)
        for t in range(3,len(v)): X.append(v[t-3:t].reshape(-1)); Y.append(v[t])
    if not X: raise ValueError("no VAR fit rows")
    X=np.asarray(X);Y=np.asarray(Y); mu=Y.mean(0);sd=np.maximum(Y.std(0),1e-8)
    xs=(X-mu.repeat(3))/sd.repeat(3); ys=(Y-mu)/sd; Z=np.c_[np.ones(len(xs)),xs]
    pen=np.diag([0]+[.01]*9); beta=np.linalg.solve(Z.T@Z+pen,Z.T@ys)
    return {"mu":mu,"sd":sd,"beta":beta,"n_fit":len(X)}
def var_residual(var,w,precision=True):
    x=np.array([[float(r[s]) for s in SENSORS] for r in w],float)
    if precision: x=np.round(x,6)
    out=[]
    for t in range(3,20):
        lag=(x[t-3:t].reshape(-1)-var["mu"].repeat(3))/var["sd"].repeat(3)
        pred=var["mu"]+np.r_[1,lag]@var["beta"]*var["sd"]
        out.append(x[t]-pred)
    out=np.asarray(out);m=out.mean(0);return np.r_[m,np.sqrt(np.mean((out-m)**2,axis=0))]
def features(w,var,precision=True):
    b0,m0,a1=base_features(w,precision); return {"B0":b0,"B1":m0,"B2":m0,"A1":a1,"A2":np.r_[m0,var_residual(var,w,precision)]}
def fit_b0(X):
    X=np.asarray(X); med=np.median(X,0); scale=np.maximum(1.4826*np.median(np.abs(X-med),0),1e-9)
    return {"kind":"b0","median":med,"scale":scale,"n_fit":len(X)}
def score_b0(m,X): return np.mean(((np.asarray(X)-m["median"])/m["scale"])**2,axis=1)
def fit_distance(X):
    X=np.asarray(X); mu=X.mean(0); sd=np.maximum(X.std(0),1e-8); Z=(X-mu)/sd
    S=np.cov(Z,rowvar=False,ddof=1) if len(X)>1 else np.eye(X.shape[1]); d=S.shape[0]
    S=.9*S+.1*np.trace(S)/d*np.eye(d)+1e-8*np.eye(d)
    return {"kind":"mahalanobis","mu":mu,"sd":sd,"inv":np.linalg.inv(S),"n_fit":len(X)}
def score_distance(m,X):
    z=(np.asarray(X)-m["mu"])/m["sd"]; return np.einsum("ij,jk,ik->i",z,m["inv"],z)
def fit_model(name,X):
    if name=="B0": return fit_b0(X)
    if name=="B2":
        m=IsolationForest(n_estimators=200,max_samples=min(256,len(X)),max_features=1.0,bootstrap=False,contamination="auto",random_state=2026,n_jobs=1); m.fit(np.asarray(X)); return {"kind":"iforest","model":m,"n_fit":len(X)}
    return fit_distance(X)
def score_model(m,X):
    if m["kind"]=="b0": return score_b0(m,X)
    if m["kind"]=="iforest": return -m["model"].score_samples(np.asarray(X))
    return score_distance(m,X)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--k02-run-id",required=True); ap.add_argument("--k01-run-id",required=True); ap.add_argument("--run-id",required=True); ap.add_argument("--raw-dir",required=True); a=ap.parse_args()
    t0=time.time(); k02=ROOT/"artifacts"/a.k02_run_id; k01=ROOT/"artifacts"/a.k01_run_id; out=ROOT/"artifacts"/a.run_id
    r2=json.loads((k02/"phase_receipts/K02.json").read_text(encoding="utf-8")); assert r2["status"]=="PASS"
    split=read_csv(k01/"split_manifest.csv"); seg=read_csv(k01/"segment_manifest.csv"); block=read_csv(k01/"oof_block_manifest.csv")
    block_by={r["segment_id"]:r["block"] for r in block}; split_by={r["segment_id"]:r for r in split}; raw=load_raw(a.raw_dir,{r["file"] for r in split})
    windows=[]
    for s in seg:
        rows=[r for r in raw[s["file"]] if int(s["source_row_start"])<=int(r["source_row"])<=int(s["source_row_end"])]
        for start in range(0,max(0,len(rows)-N+1),10):
            w=rows[start:start+N]
            if len(w)==N: windows.append({"window_id":f'{s["segment_id"]}-k02w{start//10:03d}',"segment_id":s["segment_id"],"file":s["file"],"split":split_by[s["segment_id"]]["split"],"block":block_by.get(s["segment_id"],""),"rows":w})
    train=[w for w in windows if w["split"]=="train"]; blocks=["T1","T2","T3","T4"]; models=["B0","B1","B2","A1","A2"]
    oof=[]; diagnostics=[]; fit_manifest=[]
    for bi in range(1,4):
        current=blocks[bi]; prior=set(blocks[:bi]); fit_sids={s["segment_id"] for s in seg if block_by.get(s["segment_id"]) in prior and split_by[s["segment_id"]]["split"]=="train"}
        var=fit_var(seg,fit_sids,raw); fitw=[w for w in train if w["block"] in prior]; scorew=[w for w in train if w["block"]==current]
        fx={m:[features(w["rows"],var)[m] for w in fitw] for m in models}; sx={m:[features(w["rows"],var)[m] for w in scorew] for m in models}; det={m:fit_model(m,fx[m]) for m in models}
        for m in models:
            fit_manifest.append({"model_id":m,"scope":"OOF","fit_blocks":"+".join(sorted(prior)),"score_block":current,"fit_windows":len(fx[m]),"score_windows":len(sx[m]),"fit_split":"normal_train","detector_fit_source":"prior_blocks_only"})
            diagnostics.append({"model_id":m,"fold":current,"fit_rows":len(fx[m]),"score_rows":len(sx[m]),"feature_dim":len(sx[m][0]),"finite":bool(np.isfinite(sx[m]).all()),"var_fit_rows":var["n_fit"]})
            for w,score in zip(scorew,score_model(det[m],sx[m])): oof.append({"run_id":a.run_id,"window_id":w["window_id"],"segment_id":w["segment_id"],"block":current,"model_id":m,"score":float(score),"feature_dim":len(sx[m][0]),"fit_blocks":"+".join(sorted(prior)),"fit_split":"normal_train","label":"0"})
    train_sids={s["segment_id"] for s in seg if split_by[s["segment_id"]]["split"]=="train"}; var=fit_var(seg,train_sids,raw); finalx={m:[features(w["rows"],var)[m] for w in train] for m in models}; (out/"models").mkdir(parents=True,exist_ok=True)
    for m in models:
        fm=fit_model(m,finalx[m]); joblib.dump({"model_id":m,"protocol_id":"kamp-residual-v2","fit_split":"normal_train","fit_windows":len(train),"feature_dim":len(finalx[m][0]),"detector":fm,"var":var if m=="A2" else None},out/"models"/f"{m}.joblib")
        fit_manifest.append({"model_id":m,"scope":"FINAL","fit_blocks":"T1+T2+T3+T4","score_block":"none","fit_windows":len(train),"score_windows":0,"fit_split":"normal_train","detector_fit_source":"normal_train_only"})
    write_csv(out/"oof_predictions.csv",oof); write_json(out/"fit_manifest.json",{"protocol_id":"kamp-residual-v2","phase":"K03","models":models,"fit_records":fit_manifest,"normal_train_windows":len(train),"oof_blocks":"T2,T3,T4","thresholds_or_test":False}); write_csv(out/"training_diagnostics.csv",diagnostics); write_csv(out/"model_failures.csv",[],["model_id","scope","reason"])
    inputs=[k02/"phase_receipts/K02.json",k02/"window_manifest.csv",k01/"oof_block_manifest.csv",k01/"split_manifest.csv"]; outputs=["fit_manifest.json","oof_predictions.csv","training_diagnostics.csv","model_failures.csv"]+[f"models/{m}.joblib" for m in models]
    rec={"protocol_id":"kamp-residual-v2","phase":"K03","status":"PASS","run_id":a.run_id,"parent_run_id":a.k02_run_id,"parent_receipt_sha256":sha(inputs[0]),"created_at":datetime.now(timezone.utc).isoformat(),"command":f"python scripts/run_kamp_v2_k03.py --k01-run-id {a.k01_run_id} --k02-run-id {a.k02_run_id} --run-id {a.run_id} --raw-dir {a.raw_dir}","inputs_sha256":{str(p.relative_to(ROOT)):sha(p) for p in inputs},"raw_sources":{f:sha(pathlib.Path(a.raw_dir)/f) for f in raw},"code_snapshot_sha256":{"scripts/run_kamp_v2_k03.py":sha(ROOT/"scripts/run_kamp_v2_k03.py"),"phases/phase_k03.md":sha(ROOT/"phases/phase_k03.md"),"docs/phase_design.md":sha(ROOT/"docs/phase_design.md")},"outputs_sha256":{x:sha(out/x) for x in outputs},"checks":{"K02_receipt_PASS":True,"normal_train_only":True,"oof_blocks":"T2,T3,T4","common_oof_rows":len(oof)//5,"all_models_finite":all(d["finite"] for d in diagnostics),"model_failures":0,"validation_used_for_fit":False,"test_used_for_fit":False,"anomaly_labels_used":False},"model_training_executed":True,"thresholds_computed":False,"test_evaluation_executed":False,"elapsed_seconds":time.time()-t0,"failures":[],"next":"K04 eligible; fit thresholds on normal validation without changing models"}
    write_json(out/"phase_receipts/K03.json",rec); print(json.dumps({"run_id":a.run_id,"status":"PASS","train_windows":len(train),"oof_rows":len(oof),"models":models,"elapsed_seconds":rec["elapsed_seconds"],"artifact_root":str(out)}))
if __name__=="__main__": main()
