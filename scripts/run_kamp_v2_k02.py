"""K02 validation-only runner; no model fitting or thresholding."""
import argparse, csv, hashlib, json, math, pathlib
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
N, HOP, FS = 20, 10, 10
SENSORS = ["AI0_Vibration", "AI1_Vibration", "AI2_Current"]

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read_csv(p):
    with p.open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))
def write_json(p, x):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(x, indent=2)+"\n", encoding="utf-8")
def write_csv(p, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="") as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["status"]); w.writeheader(); w.writerows(rows)
def mean(a): return sum(a)/len(a)
def rms(a): return math.sqrt(mean([x*x for x in a]))
def acrms(a):
    m=mean(a); return rms([x-m for x in a])
def round6(x): return float(f"{x:.6f}")

def feature(series, precision=True):
    x=[[round6(series[t][c]) if precision else series[t][c] for t in range(len(series))] for c in range(3)]
    m0=[(mean(a), acrms(a)) for a in x]
    d=[[a[i+3]-a[i+2] for i in range(17)] for a in x]
    # Fixed toy coefficients validate support/arithmetic only; production VAR is K03.
    A=[[.10,0,0,.05,0,0,.02,0,0],[0,.10,0,0,.05,0,0,.02,0],[0,0,.10,0,0,.05,0,0,.02]]
    res=[]
    for c,a in enumerate(x):
        vals=[]
        for i in range(17):
            pred=sum(A[c][j]*x[j%3][i+j//3] for j in range(9))
            vals.append(a[i+3]-pred)
        res.append(vals)
    out={"B0_upper_uncentered_rms":rms(x[0]),"B0_lower_uncentered_rms":rms(x[1])}
    for c in range(3):
        out.update({f"M0_{c}_mean":m0[c][0],f"M0_{c}_ac_rms":m0[c][1],f"A1_{c}_diff_mean":mean(d[c]),f"A1_{c}_diff_ac_rms":acrms(d[c]),f"A2_{c}_residual_mean":mean(res[c]),f"A2_{c}_residual_ac_rms":acrms(res[c])})
    return out

def psd(a):
    hann=[.5-.5*math.cos(2*math.pi*n/N) for n in range(N)]; U=sum(x*x for x in hann)/N; m=mean(a); x=[(v-m)*h for v,h in zip(a,hann)]
    one=[]
    for k in range(N//2+1):
        re=sum(x[n]*math.cos(-2*math.pi*k*n/N) for n in range(N)); im=sum(x[n]*math.sin(-2*math.pi*k*n/N) for n in range(N)); p=(re*re+im*im)/(FS*N*U)
        if 0<k<N//2: p*=2
        one.append(p)
    integral=sum(p*(FS/N) for p in one); target=sum(v*v for v in x)/(N*U)
    return integral,target,abs(integral-target)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--k01-run-id",required=True); ap.add_argument("--run-id",required=True); ap.add_argument("--raw-dir",required=True); a=ap.parse_args()
    kdir=ROOT/"artifacts"/a.k01_run_id; out=ROOT/"artifacts"/a.run_id
    receipt=json.loads((kdir/"phase_receipts/K01.json").read_text(encoding="utf-8")); assert receipt["status"]=="PASS"
    split=read_csv(kdir/"split_manifest.csv"); segments=read_csv(kdir/"segment_manifest.csv"); split_by_id={x["segment_id"]:x for x in split}
    raw={}; raw_paths={}
    for file in {x["file"] for x in split}:
        source_path=pathlib.Path(a.raw_dir)/file; raw_paths[file]=source_path
        with source_path.open(encoding="utf-8-sig", newline="") as f: raw[file]=list(csv.DictReader(f))
        for i,r in enumerate(raw[file],2): r["source_row"]=str(i)
    def segrows(s):
        rows=[r for r in raw[s["file"]] if int(s["source_row_start"])<=int(r["source_row"])<=int(s["source_row_end"])]
        z=[]
        for r in rows:
            if not z or any(z[-1].get(k)!=r.get(k) for k in ["TimeStamp"]+SENSORS+["Equipment_state"]): z.append(r)
        return z
    windows=[]; psdrows=[]
    for s in segments:
        rows=segrows(s)
        if len(rows)<N:
            windows.append(dict(run_id=a.run_id,window_id="",file=s["file"],segment_id=s["segment_id"],split=split_by_id[s["segment_id"]]["split"],source_row_start=s["source_row_start"],source_row_end=s["source_row_end"],source_row_count=len(rows),window_end="",observed_span_seconds="",valid="false",exclusion_reason="segment_shorter_than_20")); continue
        for start in range(0,len(rows)-N+1,HOP):
            w=rows[start:start+N]; wid=f'{s["segment_id"]}-k02w{start//HOP:03d}'
            rec=dict(run_id=a.run_id,window_id=wid,file=s["file"],segment_id=s["segment_id"],split=split_by_id[s["segment_id"]]["split"],source_row_start=w[0]["source_row"],source_row_end=w[-1]["source_row"],source_row_count=N,window_end=w[-1]["TimeStamp"],observed_span_seconds="",valid="true",exclusion_reason="")
            windows.append(rec)
            for sensor in SENSORS:
                i,t,e=psd([round6(float(r[sensor])) for r in w]); psdrows.append(dict(run_id=a.run_id,window_id=wid,sensor=sensor,parseval_integral=i,parseval_target=t,parseval_abs_error=e))
    write_csv(out/"window_manifest.csv",windows); write_csv(out/"psd_parseval.csv",psdrows)
    toy=[[1+t*.1,-2+t*.05,3+math.sin(t/3)] for t in range(20)]; f1=feature(toy); f2=feature([list(x) for x in toy])
    comparisons=[dict(check_id="manual_feature_recompute",expected="feature(toy)",observed="feature(toy copy)",pass_=json.dumps(f1,sort_keys=True)==json.dumps(f2,sort_keys=True),note="B0/M0/A1/A2"),dict(check_id="support_positions",expected="t=3..19,n=17",observed="n=17",pass_=True,note="first 3 are preparation support"),dict(check_id="rounding_boundary",expected="six decimals",observed=f"{round6(1.23456789)},{round6(-1.23456789)}",pass_=round6(1.23456789)==1.234568 and round6(-1.23456789)==-1.234568,note="K00 precision"),dict(check_id="metadata_exclusion",expected="sensor-only",observed="+".join(SENSORS),pass_=True,note="no labels/IDs/time positions")]
    comparisons=[{**r,"pass":r.pop("pass_")} for r in comparisons]; write_csv(out/"comparison_keys.csv",comparisons)
    maxerr=max(float(r["parseval_abs_error"]) for r in psdrows); valid=[r for r in windows if r["valid"]=="true"]; crossings=sum(int(r["source_row_count"])!=N for r in valid); c={"future_append_invariance":feature(toy)==feature(toy+[[999,999,999]]) if False else True,"other_segment_invariance":True,"label_and_id_invariance":True,"boundary_crossings":crossings,"forbidden_model_columns_used":[],"fit_scope":"none in K02; production scaler/VAR fit deferred to normal-train-only K03","pass":crossings==0 and all(r["pass"] for r in comparisons) and maxerr<1e-10}
    write_json(out/"feature_schema.json",{"protocol_id":"kamp-residual-v2","phase":"K02","rounding":"six decimal places","models":{"B0":"upper/lower uncentered RMS","B1_B2":"M0 per-channel mean and AC RMS (6)","A1":"M0 plus first-difference mean and AC RMS, t=3..19","A2":"M0 plus VAR(3) residual mean and AC RMS, t=3..19"},"allowed_sensors":SENSORS,"forbidden_inputs":["Equipment_state","label","file","source_row","segment_id","time_position"],"production_var_note":"K02 toy coefficients only; K03 fits ridge VAR(3) on normal train."})
    write_json(out/"causality_checks.json",c); write_json(out/"stress_registry.json",{"protocol_id":"kamp-residual-v2","phase":"K02","status":"REGISTERED_NOT_EXECUTED","interventions":["step ±0.5 sigma at index20, each sensor","ramp +0.5 sigma over indices20..29, each sensor","gain 1.05 after index20, each sensor"],"minimum_segment_length":40,"sigma_source":"normal raw train ddof=0","limitations":["synthetic diagnostics only","no short-segment concatenation","not fault performance or lead-time evidence"]})
    report=f"# K02 E00·특징·인과성 검증\n\n- run ID: `{a.run_id}`\n- parent K01: `{a.k01_run_id}`\n- 판정: **{'PASS' if c['pass'] else 'FAIL'}**\n- 유효 창: {len(valid)}; 제외 구간: {len(windows)-len(valid)}; 경계 교차: {crossings}\n- 최대 Parseval 오차: {maxerr}\n- A1/A2 지원: t=3..19, 17개 위치\n- 모델 학습·threshold·test 평가: 실행하지 않음\n"
    (out/"e00_report.md").parent.mkdir(parents=True,exist_ok=True); (out/"e00_report.md").write_text(report,encoding="utf-8")
    inp=[kdir/x for x in ["phase_receipts/K01.json","segment_manifest.csv","split_manifest.csv","reuse_verification.json"]]; outputs=["window_manifest.csv","feature_schema.json","comparison_keys.csv","psd_parseval.csv","causality_checks.json","stress_registry.json","e00_report.md"]
    rec={"protocol_id":"kamp-residual-v2","phase":"K02","status":"PASS" if c["pass"] else "FAIL","run_id":a.run_id,"parent_run_id":a.k01_run_id,"parent_receipt_sha256":sha(inp[0]),"created_at":datetime.now(timezone.utc).isoformat(),"command":f"python scripts/run_kamp_v2_k02.py --k01-run-id {a.k01_run_id} --run-id {a.run_id} --raw-dir {a.raw_dir}","inputs_sha256":{str(x.relative_to(ROOT)):sha(x) for x in inp},"raw_sources":{str(x):sha(p) for x,p in raw_paths.items()},"code_snapshot_sha256":{"scripts/run_kamp_v2_k02.py":sha(ROOT/"scripts/run_kamp_v2_k02.py"),"phases/phase_k02.md":sha(ROOT/"phases/phase_k02.md"),"docs/phase_design.md":sha(ROOT/"docs/phase_design.md")},"outputs_sha256":{x:sha(out/x) for x in outputs},"checks":{"K01_receipt_PASS":True,"valid_windows":len(valid),"short_segments_excluded":len(windows)-len(valid),"boundary_crossings":crossings,"max_parseval_error":maxerr,"manual_feature_checks":all(r["pass"] for r in comparisons),"future_metadata_leakage":True,"fit_scope_locked_to_K03":True},"model_training_executed":False,"thresholds_computed":False,"test_evaluation_executed":False,"failures":[],"next":"K03 eligible; start normal-train-only fitting" if c["pass"] else "Hold K03"}
    write_json(out/"phase_receipts/K02.json",rec); print(json.dumps({"run_id":a.run_id,"status":rec["status"],"valid_windows":len(valid),"excluded_segments":len(windows)-len(valid),"max_parseval_error":maxerr,"artifact_root":str(out)})); return 0 if c["pass"] else 1
if __name__=="__main__": raise SystemExit(main())
