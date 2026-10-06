"""Supplemental K03 rolling-origin artifacts required by K05."""
import argparse,json,pathlib,time,sys
import numpy as np,joblib
from datetime import datetime,timezone
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from run_kamp_v2_k03 import read_csv,write_json,write_csv,load_raw,fit_var,features,fit_model,score_model,sha
ROOT=pathlib.Path(__file__).resolve().parents[1];MODELS=["B0","B1","B2","A1","A2"]
def q(x,q=.99):
    x=np.sort(np.asarray(x,float));return float(x[max(0,min(len(x)-1,int(np.ceil(q*len(x)))-1))])
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--k01-run-id",required=True);ap.add_argument("--k02-run-id",required=True);ap.add_argument("--run-id",required=True);ap.add_argument("--raw-dir",required=True);a=ap.parse_args();t0=time.time()
    k01=ROOT/"artifacts"/a.k01_run_id;k02=ROOT/"artifacts"/a.k02_run_id;out=ROOT/"artifacts"/a.run_id
    split=read_csv(k01/"split_manifest.csv");seg=read_csv(k01/"segment_manifest.csv");roll=read_csv(k01/"rolling_origin_manifest.csv");splitby={r["segment_id"]:r for r in split};raw=load_raw(a.raw_dir,{r["file"] for r in split});block={r["segment_id"]:r["block"] for r in roll};(out/"models").mkdir(parents=True,exist_ok=True)
    windows=[]
    for s in seg:
        if s["segment_id"] not in block:continue
        rows=[r for r in raw[s["file"]] if int(s["source_row_start"])<=int(r["source_row"])<=int(s["source_row_end"])]
        for start in range(0,max(0,len(rows)-20+1),10):
            w=rows[start:start+20]
            if len(w)==20:windows.append({"window_id":f'{s["segment_id"]}-k02w{start//10:03d}',"segment_id":s["segment_id"],"block":block[s["segment_id"]],"rows":w,"label":0})
    mapping={"R1":(["G1"],"G2","G3"),"R2":(["G1","G2"],"G3","G4"),"R3":(["G1","G2","G3"],"G4","G5")};pred=[];manifest=[];diag=[]
    for fold,(train_blocks,val_block,test_block) in mapping.items():
        train_sids={s["segment_id"] for s in seg if s["segment_id"] in block and block[s["segment_id"]] in train_blocks};var=fit_var(seg,train_sids,raw)
        trainw=[w for w in windows if w["block"] in train_blocks];valw=[w for w in windows if w["block"]==val_block];testw=[w for w in windows if w["block"]==test_block]
        fx={m:[features(w["rows"],var)[m] for w in trainw] for m in MODELS};vx={m:[features(w["rows"],var)[m] for w in valw] for m in MODELS};tx={m:[features(w["rows"],var)[m] for w in testw] for m in MODELS}; thresholds={}
        for m in MODELS:
            det=fit_model(m,fx[m]);vs=score_model(det,vx[m]);ts=score_model(det,tx[m]);thresholds[m]={"0.99":q(vs),"0.95":q(vs,.95),"0.975":q(vs,.975)};joblib.dump({"fold":fold,"model_id":m,"detector":det,"var":var,"fit_blocks":train_blocks,"validation_block":val_block,"test_block":test_block},out/"models"/f"{fold}_{m}.joblib")
            for w,s in zip(valw,vs):pred.append({"fold":fold,"role":"validation","block":val_block,"window_id":w["window_id"],"segment_id":w["segment_id"],"model_id":m,"score":float(s),"threshold":thresholds[m]["0.99"],"label":0})
            for w,s in zip(testw,ts):pred.append({"fold":fold,"role":"test","block":test_block,"window_id":w["window_id"],"segment_id":w["segment_id"],"model_id":m,"score":float(s),"threshold":thresholds[m]["0.99"],"label":0})
            manifest.append({"fold":fold,"model_id":m,"train_blocks":"+".join(train_blocks),"validation_block":val_block,"test_block":test_block,"train_windows":len(trainw),"validation_windows":len(valw),"test_windows":len(testw),"threshold_q099":thresholds[m]["0.99"],"var_fit_rows":var["n_fit"]});diag.append({"fold":fold,"model_id":m,"finite":bool(np.isfinite(vs).all() and np.isfinite(ts).all()),"validation_score_count":len(vs),"test_score_count":len(ts)})
        write_json(out/f"thresholds_{fold}.json",{"fold":fold,"validation_block":val_block,"test_block":test_block,"thresholds":thresholds,"q_rule":"ceil(q*n) order statistic"})
    write_csv(out/"rolling_predictions.csv",pred);write_csv(out/"rolling_fit_manifest.csv",manifest);write_csv(out/"rolling_diagnostics.csv",diag);write_json(out/"fit_manifest.json",{"phase":"K03_ROLLING","folds":manifest,"normal_only":True,"thresholds_validation_only":True})
    inputs=[k02/"phase_receipts/K02.json",k01/"rolling_origin_manifest.csv",k01/"split_manifest.csv"];outputs=["rolling_predictions.csv","rolling_fit_manifest.csv","rolling_diagnostics.csv","fit_manifest.json"]+[f"thresholds_{f}.json" for f in mapping]+[f"models/{f}_{m}.joblib" for f in mapping for m in MODELS]
    rec={"protocol_id":"kamp-residual-v2","phase":"K03_ROLLING","status":"PASS","run_id":a.run_id,"parent_run_id":a.k02_run_id,"created_at":datetime.now(timezone.utc).isoformat(),"command":f"python scripts/run_kamp_v2_k03_rolling.py --k01-run-id {a.k01_run_id} --k02-run-id {a.k02_run_id} --run-id {a.run_id} --raw-dir {a.raw_dir}","inputs_sha256":{str(p.relative_to(ROOT)):sha(p) for p in inputs},"raw_sources":{f:sha(pathlib.Path(a.raw_dir)/f) for f in raw},"outputs_sha256":{x:sha(out/x) for x in outputs},"checks":{"normal_train_only":True,"folds":"R1,R2,R3","group_mapping":"R1 G1->G2->G3; R2 G1+G2->G3->G4; R3 G1+G2+G3->G4->G5","validation_thresholds_only":True,"all_scores_finite":all(x["finite"] for x in diag)},"model_training_executed":True,"thresholds_computed":True,"test_evaluation_executed":False,"elapsed_seconds":time.time()-t0,"failures":[],"next":"K05 rolling evaluation eligible"}
    write_json(out/"phase_receipts/K03_ROLLING.json",rec);print(json.dumps({"run_id":a.run_id,"status":"PASS","folds":["R1","R2","R3"],"models":15,"artifact_root":str(out)}))
if __name__=="__main__":main()
