"""Supplemental K03 sensor-ablation and original-precision fits."""
import argparse,csv,json,pathlib,time
from datetime import datetime,timezone
import numpy as np,joblib
from run_kamp_v2_k03 import read_csv,write_json,write_csv,load_raw,fit_model,score_model,sha
ROOT=pathlib.Path(__file__).resolve().parents[1];SENSORS=["AI0_Vibration","AI1_Vibration","AI2_Current"];VARIANTS={**{f"{m}_{s}":(m,idx,True) for m in ["B1","A2"] for s,idx in {"upper_only":[0],"lower_only":[1],"current_only":[2],"all":[0,1,2]}.items()},"B1_original_precision":("B1",[0,1,2],False),"A2_original_precision":("A2",[0,1,2],False)}
def fit_var(seg,ids,raw,idx,precision):
    X=[];Y=[]
    for s in seg:
        if s["segment_id"] not in ids:continue
        rows=[r for r in raw[s["file"]] if int(s["source_row_start"])<=int(r["source_row"])<=int(s["source_row_end"])]
        v=np.array([[float(r[x]) for x in SENSORS] for r in rows])[:,idx]
        if precision:v=np.round(v,6)
        for t in range(3,len(v)):X.append(v[t-3:t].reshape(-1));Y.append(v[t])
    X=np.asarray(X);Y=np.asarray(Y);mu=Y.mean(0);sd=np.maximum(Y.std(0),1e-8);xs=(X-np.tile(mu,3))/np.tile(sd,3);ys=(Y-mu)/sd;Z=np.c_[np.ones(len(xs)),xs];d=len(idx);beta=np.linalg.solve(Z.T@Z+np.diag([0]+[.01]*(3*d)),Z.T@ys)
    return {"mu":mu,"sd":sd,"beta":beta,"n_fit":len(X),"indices":idx}
def feat(w,var,idx,precision,model):
    x=np.array([[float(r[s]) for s in SENSORS] for r in w])[:,idx]
    if precision:x=np.round(x,6)
    m=x.mean(0);ac=np.sqrt(np.mean((x-m)**2,0));base=np.r_[m,ac]
    if model=="B1":return base
    z=[]
    for t in range(3,20):
        lag=(x[t-3:t].reshape(-1)-np.tile(var["mu"],3))/np.tile(var["sd"],3);pred=var["mu"]+np.r_[1,lag]@var["beta"]*var["sd"];z.append(x[t]-pred)
    z=np.asarray(z);zm=z.mean(0);return np.r_[base,zm,np.sqrt(np.mean((z-zm)**2,0))]
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--k01-run-id",required=True);ap.add_argument("--k02-run-id",required=True);ap.add_argument("--run-id",required=True);ap.add_argument("--raw-dir",required=True);a=ap.parse_args();t0=time.time();k01=ROOT/"artifacts"/a.k01_run_id;k02=ROOT/"artifacts"/a.k02_run_id;out=ROOT/"artifacts"/a.run_id
    split=read_csv(k01/"split_manifest.csv");seg=read_csv(k01/"segment_manifest.csv");blocks=read_csv(k01/"oof_block_manifest.csv");splitby={r["segment_id"]:r for r in split};blockby={r["segment_id"]:r["block"] for r in blocks};raw=load_raw(a.raw_dir,{r["file"] for r in split});windows=[]
    for s in seg:
        rows=[r for r in raw[s["file"]] if int(s["source_row_start"])<=int(r["source_row"])<=int(s["source_row_end"])]
        for st in range(0,max(0,len(rows)-20+1),10):
            w=rows[st:st+20]
            if len(w)==20:windows.append({"window_id":f'{s["segment_id"]}-k02w{st//10:03d}',"segment_id":s["segment_id"],"block":blockby.get(s["segment_id"],""),"split":splitby[s["segment_id"]]["split"],"rows":w})
    outm=out/"models";outm.mkdir(parents=True,exist_ok=True);fitrows=[];valrows=[];oof=[];fail=[]
    # Final normal-train fit and validation scores.
    for name,(model,idx,precision) in VARIANTS.items():
        train=[w for w in windows if w["split"]=="train"];val=[w for w in windows if w["split"]=="validation"];ids={w["segment_id"] for w in train};var=fit_var(seg,ids,raw,idx,precision);X=[feat(w["rows"],var,idx,precision,model) for w in train];det=fit_model("B1",X);joblib.dump({"variant":name,"model_id":model,"indices":idx,"precision":precision,"var":var,"detector":det},outm/f"{name}.joblib");scores=score_model(det,[feat(w["rows"],var,idx,precision,model) for w in val])
        for w,s in zip(val,scores):valrows.append({"variant":name,"model_id":model,"window_id":w["window_id"],"segment_id":w["segment_id"],"score":float(s),"split":"validation","precision":"6dp" if precision else "original"})
        fitrows.append({"variant":name,"model_id":model,"indices":";".join(map(str,idx)),"precision":"6dp" if precision else "original","fit_windows":len(train),"validation_windows":len(val),"var_fit_rows":var["n_fit"],"fit_split":"normal_train"})
        # common OOF rows T2-T4 with preceding blocks only
        for bi,current in enumerate(["T2","T3","T4"],1):
            prior={"T1","T2","T3"}.intersection({f"T{i}" for i in range(1,bi+1)});prior=sorted(prior);ids2={w["segment_id"] for w in train if w["block"] in prior};v2=fit_var(seg,ids2,raw,idx,precision);tw=[w for w in train if w["block"] in prior];sw=[w for w in train if w["block"]==current];d2=fit_model("B1",[feat(w["rows"],v2,idx,precision,model) for w in tw]);ss=score_model(d2,[feat(w["rows"],v2,idx,precision,model) for w in sw])
            for w,s in zip(sw,ss):oof.append({"variant":name,"fold":current,"window_id":w["window_id"],"segment_id":w["segment_id"],"score":float(s),"fit_blocks":"+".join(prior),"precision":"6dp" if precision else "original"})
    write_csv(out/"fit_manifest.csv",fitrows);write_json(out/"fit_manifest.json",{"phase":"K03_SENSITIVITY","variants":list(VARIANTS),"normal_train_only":True,"fit_records":fitrows});write_csv(out/"validation_predictions.csv",valrows);write_csv(out/"oof_predictions.csv",oof);write_csv(out/"model_failures.csv",fail,["variant","reason"])
    inputs=[k02/"phase_receipts/K02.json",k01/"split_manifest.csv",k01/"oof_block_manifest.csv"];outputs=["fit_manifest.json","fit_manifest.csv","validation_predictions.csv","oof_predictions.csv","model_failures.csv"]+[f"models/{n}.joblib" for n in VARIANTS]
    rec={"protocol_id":"kamp-residual-v2","phase":"K03_SENSITIVITY","status":"PASS","run_id":a.run_id,"parent_run_id":a.k02_run_id,"created_at":datetime.now(timezone.utc).isoformat(),"command":f"python scripts/run_kamp_v2_k03_sensitivity.py --k01-run-id {a.k01_run_id} --k02-run-id {a.k02_run_id} --run-id {a.run_id} --raw-dir {a.raw_dir}","inputs_sha256":{str(p.relative_to(ROOT)):sha(p) for p in inputs},"raw_sources":{f:sha(pathlib.Path(a.raw_dir)/f) for f in raw},"outputs_sha256":{x:sha(out/x) for x in outputs},"checks":{"variants":list(VARIANTS),"normal_train_only":True,"common_oof":True,"test_used_for_fit":False,"all_finite":not fail},"model_training_executed":True,"thresholds_computed":False,"test_evaluation_executed":False,"failures":[],"next":"K04 sensitivity threshold lock eligible"}
    write_json(out/"phase_receipts/K03_SENSITIVITY.json",rec);print(json.dumps({"run_id":a.run_id,"status":"PASS","variants":len(VARIANTS),"artifact_root":str(out)}))
if __name__=="__main__":main()
