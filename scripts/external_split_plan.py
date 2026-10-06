"""EX01 preparation: archive record inventory and label-only group split plan.

Outputs are preparation evidence, not EX01 PASS (full sensor audit still required).
"""
import argparse
import csv
import json
import re
import subprocess
from pathlib import Path
import numpy as np
from external_prepare import ROOT,TAR,dump,sha,table

def plan(run, attempt):
    receipt=json.loads((run/'phase_receipts/EX00.json').read_text(encoding='utf-8'))
    assert receipt['status']=='PASS'
    for name,h in receipt['outputs'].items():
        assert sha(run/name)==h, 'Frozen EX00 input changed: '+name
    out=run/attempt
    out.mkdir(exist_ok=False)
    pattern=re.compile(r'(N\d+_M\d+_F\d+)_(K[AIB]?\d+)_(\d+)\.mat$')
    records=[]; failures=[]
    archive_dir=ROOT/'data/external/Paderborn Bearing Dataset'
    healthy=[]; damaged=[]
    for archive in sorted(archive_dir.glob('*.rar')):
        bearing=archive.stem
        (healthy if re.fullmatch(r'K\d+',bearing) else damaged).append(bearing)
        listed=subprocess.check_output([str(TAR),'-tf',str(archive)],text=True).splitlines()
        local=[]
        for member in listed:
            if not member.endswith('.mat'): continue
            match=pattern.search(member)
            if not match or match[2]!=bearing:
                failures.append({'archive':archive.name,'reason':'unexpected_record_name','member':member});continue
            row=dict(bearing_id=bearing,condition=match[1],repeat=int(match[3]),member=member,archive=archive.name)
            local.append(row);records.append(row)
        counts={c:sum(x['condition']==c for x in local) for c in sorted({x['condition'] for x in local})}
        if len(counts)!=4 or any(n!=20 for n in counts.values()):
            failures.append({'archive':archive.name,'reason':'expected_4_conditions_20_records_each','counts':counts})
    keys=[(x['bearing_id'],x['condition'],x['repeat']) for x in records]
    assert len(keys)==len(set(keys)), 'duplicate record IDs'
    table(out/'paderborn_record_inventory.csv',records)
    p_splits=[]
    assert len(healthy)==6 and len(damaged)==26, 'archive inventory not complete'
    for fold in range(6):
        test={healthy[fold],healthy[(fold+1)%6]};val={healthy[(fold+2)%6]}
        train=set(healthy)-test-val
        assert not (train&val or train&test or val&test)
        for b in healthy+damaged:
            p_splits.append(dict(fold=fold,bearing_id=b,split='train' if b in train else 'validation' if b in val else 'test',
                                  label=0 if b in healthy else 1,
                                  condition_scope='P1 base N15_M07_F10; P2 other conditions test only'))
    table(out/'paderborn_P1_P2_group_split_plan.csv',p_splits)
    profile_path=ROOT/'data/external/condition-monitoring-of-hydraulic-systems/profile.txt'
    profile=np.loadtxt(profile_path,dtype=int)
    stable=profile[:,4]==0
    groups=sorted({tuple(row[[0,1,3]]) for row in profile[stable]})
    assert len(groups)==48
    levels=[sorted({int(g[j]) for g in groups}) for j in range(3)]
    encoding=np.zeros((48,sum(map(len,levels))),dtype=int)
    offset=0
    for j,level in enumerate(levels):
        for i,g in enumerate(groups): encoding[i,offset+level.index(g[j])]=1
        offset+=len(level)
    rng=np.random.default_rng(2026)
    assignment=np.repeat(np.arange(6),8);rng.shuffle(assignment)
    counts=np.array([encoding[assignment==fold].sum(axis=0) for fold in range(6)])
    target=encoding.sum(axis=0)/6
    loss=float(((counts-target)**2).sum())
    for _ in range(100000):
        a,b=rng.integers(0,48,size=2);fa,fb=assignment[a],assignment[b]
        if fa==fb:continue
        delta=encoding[b]-encoding[a]
        before=float(((counts[[fa,fb]]-target)**2).sum())
        after=float(((counts[fa]+delta-target)**2).sum()+((counts[fb]-delta-target)**2).sum())
        if after<before-1e-12:
            counts[fa]+=delta;counts[fb]-=delta
            assignment[a],assignment[b]=fb,fa
            loss+=after-before
    assert (counts>0).all(), 'unsupported component level in fold'
    z_rows=[]
    for fold in range(6):
        for i,g in enumerate(groups):
            group_fold=int(assignment[i]); split='test' if group_fold==fold else 'validation' if group_fold==(fold+1)%6 else 'train'
            indices=np.flatnonzero(stable & (profile[:,0]==g[0]) & (profile[:,1]==g[1]) & (profile[:,3]==g[2]))
            assert set(profile[indices,2])=={0,1,2}
            for index in indices:
                leakage=int(profile[index,2])
                if split!='test' and leakage!=0:continue
                z_rows.append(dict(fold=fold,group_id='-'.join(map(str,g)),cycle_index=int(index),split=split,leakage=leakage))
    table(out/'zema_split_plan.csv',z_rows)
    dump(out/'zema_balance.json',{'seed':2026,'proposals':100000,'loss':loss,'counts':counts.tolist(),
                               'levels':levels,'all_levels_supported':True,'profile_sha256':sha(profile_path)})
    dump(out/'preparation_status.json',{'status':'PASS' if not failures else 'HOLD','EX01':'NOT_STARTED',
          'paderborn_archives':len(healthy)+len(damaged),'healthy':len(healthy),'damaged':len(damaged),
          'records':len(records),'archive_listing_failures':failures,
          'new_archive':{'path':'data/external/Paderborn Bearing Dataset/KA08.rar',
                         'sha256':sha(archive_dir/'KA08.rar'),
                         'source':'https://groups.uni-paderborn.de/kat/BearingDataCenter/KA08.rar'},
          'remaining':['all_sensor_integrity_and_timestamps','KAMP_audit_and_split','sensor_physics_manifest'],
          'parent_EX00_sha256':sha(run/'phase_receipts/EX00.json'),'model_training_executed':False})
    print(json.dumps({'preparation':'PASS' if not failures else 'HOLD','archives':len(healthy)+len(damaged),
                      'records':len(records),'EX01':'NOT_STARTED','zema_balance_loss':loss}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run_directory',type=Path)
    p.add_argument('--attempt',default='ex01_preparation')
    args=p.parse_args()
    if Path(args.attempt).name!=args.attempt:p.error('attempt must be a directory name')
    plan(args.run_directory,args.attempt)
