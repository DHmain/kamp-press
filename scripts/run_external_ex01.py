"""Read-only EX01 audit; no features, fitting, thresholds, or predictions.

Paderborn archives are extracted one at a time into this run's scratch path,
audited completely, then removed only after containment checks.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
from collections import Counter,defaultdict
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from external_prepare import ROOT,TAR,dump,sha,table
from run_p01_data_audit import read_rows,segment_rows,decimal_places,SENSOR_COLUMNS

def read_csv(path):
    with path.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))

def execute(parent,out):
    receipt=parent/'phase_receipts/EX00.json'
    assert json.loads(receipt.read_text())['status']=='PASS'
    for name,h in json.loads(receipt.read_text())['outputs'].items():assert sha(parent/name)==h
    prep=parent/'ex01_preparation-v2'
    out.mkdir(exist_ok=False);(out/'phase_receipts').mkdir()
    manifest=[];sensors=[];splits=[];issues=[];summary={};segments_out=[]
    def register(p,dataset,role):
        entry=dict(dataset=dataset,path=p.relative_to(ROOT).as_posix(),sha256=sha(p),bytes=p.stat().st_size,role=role)
        manifest.append(entry);return entry
    def split(dataset,experiment,fold,group,record,condition,part,label):
        splits.append(dict(dataset=dataset,experiment=experiment,fold=fold,group_id=group,
                           record_id=record,condition=condition,split=part,label=label))
    def sensor(dataset,name,quantity,unit,rate,boundary,status,restriction):
        sensors.append(dict(dataset=dataset,sensor=name,quantity=quantity,unit=unit,
                            sample_rate=rate,boundary=boundary,status=status,restriction=restriction))

    # KAMP: parse in raw order, remove exact duplicates only in derivative rows.
    for filename,kind,expected in [('press_data_normal.csv','normal',599),('outlier_data.csv','anomaly',21)]:
        p=ROOT/'data/raw'/filename;entry=register(p,'KAMP','raw')
        header,fields,rows,errors=read_rows(p);segs,dups,reversals,breaks=segment_rows(rows)
        expected_label='0' if kind=='normal' else '1'
        labels=Counter(r.raw['Equipment_state'] for r in rows)
        assert set(labels)=={expected_label}, 'KAMP unexpected labels'
        assert not errors and not reversals and len(segs)==expected, 'KAMP schema/segments failed'
        derivative=[]
        for i,segment in enumerate(segs):
            gid=f'{kind}-{i+1:03d}'
            part='train' if kind=='normal' and i<359 else 'validation' if kind=='normal' and i<479 else 'test'
            split('KAMP','internal',0,gid,gid,'observed_segment',part,int(expected_label))
            segments_out.append(dict(group_id=gid,file=filename,start=segment[0].timestamp.isoformat(),
               end=segment[-1].timestamp.isoformat(),rows=len(segment),source_start=segment[0].source_line,
               source_end=segment[-1].source_line,split=part))
            for row in segment:
                derivative.append(dict(group_id=gid,source_line=row.source_line,**row.raw))
        table(out/f'kamp_{kind}_deduplicated.csv',derivative)
        precision={c:dict(Counter(decimal_places(r.raw[c]) for r in rows)) for c in SENSOR_COLUMNS}
        summary[kind]=dict(raw_rows=len(rows),deduplicated_rows=len(derivative),duplicates_removed=dups,
          segments=len(segs),reversals=reversals,interval_breaks=breaks,label_counts=dict(labels),
          decimal_places=precision,raw_header=header,columns=fields,
          rounding_6_max_abs={c:max(abs(float(r.raw[c])-round(float(r.raw[c]),6)) for r in rows) for c in SENSOR_COLUMNS})
        entry['row_count']=len(rows);entry['label_distribution']=dict(labels)
    table(out/'segment_manifest.csv',segments_out)
    for name in SENSOR_COLUMNS:sensor('KAMP',name,'vibration' if 'Vibration' in name else 'current',
        'not_confirmed_in_CSV',10,'0.1s interval departure','EMPIRICAL_ONLY','no physical unit conversion')
    print('KAMP audited: 599 normal / 21 anomaly segments',flush=True)

    # Full Paderborn selected-sensor audit, bounded temporary extraction.
    records=read_csv(prep/'paderborn_record_inventory.csv')
    groups=defaultdict(list)
    for row in records:groups[row['archive']].append(row)
    p_audit=[];digest_groups=defaultdict(set);digest_members=defaultdict(list)
    scratch_root=(out/'scratch').resolve();scratch_root.mkdir()
    for archive_name,expected_rows in groups.items():
        archive=ROOT/'data/external/Paderborn Bearing Dataset'/archive_name
        register(archive,'Paderborn','raw_archive')
        scratch=(scratch_root/Path(archive_name).stem).resolve()
        assert scratch.is_relative_to(scratch_root) and scratch!=scratch_root
        scratch.mkdir()
        subprocess.run([str(TAR),'-xf',str(archive),'-C',str(scratch)],check=True,capture_output=True)
        for row in expected_rows:
            path=(scratch/row['member']).resolve()
            assert path.is_relative_to(scratch) and path.is_file()
            try:
                mat=loadmat(path,simplify_cells=True)
            except Exception as error:
                reason=f'MAT_parse:{type(error).__name__}:{error}'
                p_audit.append(dict(**row,samples=0,median_dt='',start='',end='',units='unreadable',
                     waveform_sha256='',mat_sha256=sha(path),valid=False,exclusion_reason=reason))
                issues.append(dict(dataset='Paderborn',record=row['member'],reason=reason,severity='HOLD'))
                continue
            keys=[k for k in mat if not k.startswith('__')]
            assert len(keys)==1
            data=mat[keys[0]];channels={y['Name']:y for y in data['Y']}
            names=['phase_current_1','phase_current_2','vibration_1'];failure=[]
            h=hashlib.sha256();lengths=[];dts=[];time_range=[];units=[]
            axes=data['X'];axes=axes if isinstance(axes,list) else [axes]
            for name in names:
                y=channels[name];v=np.asarray(y['Data'],dtype=np.float64).reshape(-1)
                index=int(y['XIndex'])-1;t=np.asarray(axes[index]['Data'],dtype=float).reshape(-1)
                assert y['Raster']==axes[index]['Raster']
                delta=np.diff(t)
                if len(v)!=len(t) or not np.isfinite(v).all() or not np.isfinite(t).all():failure.append(name+':invalid_values_or_axis_length')
                if not np.all(delta>0):failure.append(name+':nonmonotone_axis')
                lengths.append(len(v));dts.append(float(np.median(delta)));time_range.append((float(t[0]),float(t[-1])))
                units.append(str(y['Unit']) if np.asarray(y['Unit']).size else 'unspecified')
                h.update(name.encode());h.update(v.astype('<f8').tobytes())
            if len(set(lengths))!=1 or len(set(time_range))!=1 or len(set(dts))!=1:failure.append('selected_channels_not_synchronized')
            waveform_hash=h.hexdigest();digest_groups[waveform_hash].add(row['bearing_id']);digest_members[waveform_hash].append(row['member'])
            p_audit.append(dict(**row,samples=lengths[0],median_dt=dts[0],start=time_range[0][0],end=time_range[0][1],
                               units='|'.join(units),waveform_sha256=waveform_hash,mat_sha256=sha(path),
                               valid=not failure,exclusion_reason=';'.join(failure)))
            if failure:issues.append(dict(dataset='Paderborn',record=row['member'],reason=';'.join(failure),severity='HOLD'))
        # Native Python cleanup only, with verified absolute workspace containment.
        assert scratch.is_relative_to((ROOT/'artifacts').resolve()) and scratch.is_relative_to(scratch_root)
        shutil.rmtree(scratch)
        table(out/'paderborn_record_audit.csv',p_audit)
        dump(out/'issues.json',issues)
        print(f'Paderborn {archive_name}: {len(expected_rows)} records audited',flush=True)
    duplicate_waveforms=[dict(waveform_sha256=h,groups=sorted(digest_groups[h]),members=members)
                        for h,members in digest_members.items() if len(members)>1]
    cross_group=[x for x in duplicate_waveforms if len(x['groups'])>1]
    if cross_group:issues.append(dict(dataset='Paderborn',reason='cross_group_identical_waveforms',severity='HOLD'))
    dump(out/'paderborn_duplicate_waveforms.json',duplicate_waveforms)
    table(out/'paderborn_record_audit.csv',p_audit)
    assert len(p_audit)==2560
    for name in ['phase_current_1','phase_current_2','vibration_1']:
        sensor('Paderborn',name,'phase_current' if 'current' in name else 'vibration',
               'unspecified_in_MAT','per_record_XIndex_axis','independent_MAT','EMPIRICAL_ONLY',
               'use measured time axis; no fixed 6400-point bins or physical conversion')
    assignments=read_csv(prep/'paderborn_P1_P2_group_split_plan.csv')
    conditions=sorted({r['condition'] for r in records});base='N15_M07_F10'
    assert base in conditions and len(conditions)==4
    for a in assignments:
        for r in records:
            if r['bearing_id']!=a['bearing_id']:continue
            if r['condition']==base:
                split('Paderborn','P1',a['fold'],a['bearing_id'],r['member'],r['condition'],a['split'],a['label'])
            elif a['split']=='test':
                split('Paderborn','P2',a['fold'],a['bearing_id'],r['member'],r['condition'],'test',a['label'])
            for held in conditions:
                if (a['split']=='test')==(r['condition']==held):
                    split('Paderborn','P3:'+held,a['fold'],a['bearing_id'],r['member'],r['condition'],a['split'],a['label'])
    summary['Paderborn']=dict(records=2560,invalid_records=sum(not x['valid'] for x in p_audit),
           cross_group_duplicate_waveforms=len(cross_group),within_group_duplicate_waveforms=len(duplicate_waveforms)-len(cross_group),
           min_samples=min(x['samples'] for x in p_audit if x['samples']>0),max_samples=max(x['samples'] for x in p_audit),conditions=conditions)

    # ZeMA: all selected sensor rows; ancillary sensors are outside the first registry.
    zdir=ROOT/'data/external/condition-monitoring-of-hydraulic-systems'
    profile=np.loadtxt(zdir/'profile.txt',dtype=int);register(zdir/'profile.txt','ZeMA','audit_label')
    z_arrays={}; z_quality={}
    for name,width,rate,quantity,unit in [('EPS1',6000,100,'motor_power','W'),('VS1',60,1,'vibration_velocity','mm/s')]:
        path=zdir/(name+'.txt');register(path,'ZeMA','selected_raw_sensor')
        array=np.loadtxt(path);assert array.shape==(2205,width) and np.isfinite(array).all()
        z_arrays[name]=array
        z_quality[name]=dict(rows=2205,samples_per_cycle=width,nonfinite=0,min=float(array.min()),max=float(array.max()))
        sensor('ZeMA',name,quantity,unit,rate,'60s cycle file row','PASS',
               'synchronous source cycle; unknown absolute start/session; no SI motor-current interpretation')
    duplicates=defaultdict(list)
    for i in range(2205):
        h=hashlib.sha256(z_arrays['EPS1'][i].astype('<f8').tobytes()+z_arrays['VS1'][i].astype('<f8').tobytes()).hexdigest()
        duplicates[h].append(i)
    z_duplicate=[dict(hash=h,cycle_indices=ids) for h,ids in duplicates.items() if len(ids)>1]
    z_cross=[d for d in z_duplicate if len({tuple(profile[i,[0,1,3]]) for i in d['cycle_indices']})>1]
    if z_cross:issues.append(dict(dataset='ZeMA',reason='cross_group_identical_cycles',severity='HOLD'))
    dump(out/'zema_duplicate_cycles.json',z_duplicate)
    for p in [zdir/'description.txt',zdir/'documentation.txt']:register(p,'ZeMA','metadata')
    for r in read_csv(prep/'zema_split_plan.csv'):
        split('ZeMA','Z1',r['fold'],r['group_id'],r['cycle_index'],'stable=0',r['split'],r['leakage'])
    # Stable=1 stress uses only the corresponding test groups and frozen models.
    groupfold={}
    for r in read_csv(prep/'zema_split_plan.csv'):
        if r['split']=='test':groupfold[r['group_id']]=r['fold']
    for i,row in enumerate(profile):
        if row[4]!=1:continue
        gid='-'.join(map(str,row[[0,1,3]]))
        split('ZeMA','Z-stress',groupfold[gid],gid,i,'stable=1','test',int(row[2]))
    summary['ZeMA']=dict(sensors=z_quality,cycles=2205,stable_normal=int(((profile[:,4]==0)&(profile[:,2]==0)).sum()),
         duplicate_cycles=len(z_duplicate),cross_group_duplicates=len(z_cross),session='unverified',
         scope='pump_reference_normal_not_all_components_healthy',expanded_sensors='SKIP_not_in_EX00_whitelist')
    print('ZeMA selected sensors audited: 2205 cycles',flush=True)

    # Disabled F modelling track: audit origin, headers/index mapping and sparse anchors.
    fdir=ROOT/'data/external/dataverse_files';f_summary={}
    for path in sorted(fdir.glob('*.json')):
        register(path,'FineBlanking','disabled_track_raw_or_metadata')
        if path.name.startswith(('E1_','E2_','E3_','E4_')):
            with path.open(encoding='utf-8') as f:header=f.read(400000)
            decoder=json.JSONDecoder();cpos=header.index('"columns":')+len('"columns":');cols,_=decoder.raw_decode(header[cpos:])
            ipos=header.index('"index":')+len('"index":');indices,_=decoder.raw_decode(header[ipos:])
            f_summary[path.name]=dict(strokes=len(indices),points_per_stroke=len(cols),index_first=indices[0],index_last=indices[-1],
                 index_monotonic=all(b>a for a,b in zip(indices,indices[1:])),matrix_scan='not_run_disabled_track')
    wear=json.loads((fdir/'E_Wear_AVG.json').read_text())
    dump(out/'wear_anchors_evaluation_only.json',wear)
    sensor('FineBlanking','punch_force','force_waveform','unconfirmed','unconfirmed','stroke',
           'SKIP','F/F-P disabled in EX00; no interpolation; stage/stroke mapping unverified')
    summary['FineBlanking']=dict(series=f_summary,status='SKIP',reason='EX00 modelling disabled; metadata/index only',
          limitations=['E1 lubrication error cannot map literature indices without provenance',
                       'E3 omitted strokes cannot identify missing gap from relabelled index',
                       'unit/rate/stage mapping unconfirmed'])

    # Independently verify raw identity, record and group split disjointness.
    for entry in manifest:assert sha(ROOT/entry['path'])==entry['sha256'],'Raw changed'
    datasets=defaultdict(list)
    for row in splits:datasets[(row['dataset'],row['experiment'],str(row['fold']))].append(row)
    for key,rows in datasets.items():
        group_sets={s:{r['group_id'] for r in rows if r['split']==s} for s in ['train','validation','test']}
        assert not (group_sets['train']&group_sets['validation'] or group_sets['train']&group_sets['test'] or group_sets['validation']&group_sets['test']),key
        assert all(int(r['label'])==0 for r in rows if r['split']!='test'),key
        keys=[(r['record_id'],r['split']) for r in rows];assert len(keys)==len(set(keys)),key
    table(out/'split_manifest.csv',splits);table(out/'sensor_physics_manifest.csv',sensors)
    dump(out/'input_manifest.json',manifest);dump(out/'audit_summary.json',summary);dump(out/'issues.json',issues)
    dump(out/'label_access_contract.json',{'input_columns':'EX00 whitelist only','audit_labels':'schema/group split only',
      'training':'normal_train','selection':'normal_validation','test_labels':'join after prediction',
      'forbidden':['label','group_id','record_id','condition','split','source_line','time_position'],
      'features_or_models_generated':False})
    status='HOLD' if issues else 'PASS'
    report=f'''# EX01 原本・sensor audit\n\nStatus: {status}. Models trained: false.\n\nKAMP: normal599/anomaly21 segments; normal359/120/120.\nPaderborn: all2560 selected-sensor MAT audited; invalid={summary['Paderborn']['invalid_records']}; cross-group identical waveforms={len(cross_group)}.\nZeMA: EPS1/VS1 full2205 cycles checked; unknown independent sessions restrict claims.\nFineBlanking: SKIP modelling; metadata/header/index audit only.\n\nSensor units missing in KAMP/Paderborn restrict interpretation to empirical signal models. Paderborn aggregation must use XIndex measured times, not fixed sample-count bins.\nAll raw hashes were checked before/after. Group and record split disjointness, normal-only train/validation passed.\nNo features, model fitting, thresholds or performance generated. See audit_summary.json, issues.json and sensor_physics_manifest.csv.\n'''
    (out/'audit_report.md').write_text(report,encoding='utf-8')
    output_hashes={p.name:sha(p) for p in out.iterdir() if p.is_file()}
    dump(out/'phase_receipts/EX01.json',{'phase':'EX01','status':status,'run_id':out.name,
          'parent_receipt_sha256':sha(receipt),'parent_run_id':parent.name,'outputs':output_hashes,
          'created_utc':datetime.now(timezone.utc).isoformat(),'seed':2026,'failures':issues,
          'code_sha256':sha(Path(__file__)),'model_training_executed':False,
          'tracks':{'KAMP':'PASS','Paderborn':'HOLD' if cross_group or summary['Paderborn']['invalid_records'] else 'PASS',
                    'ZeMA':'HOLD' if z_cross else 'PASS_EMPIRICAL_SESSION_LIMITED','FineBlanking':'SKIP'},
          'next':'EX02 eligible' if status=='PASS' else 'EX02 HOLD pending audit issues'})
    print(json.dumps({'EX01':status,'run_id':out.name,'issues':len(issues),'split_rows':len(splits)}),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True,type=Path);p.add_argument('--run-id',required=True)
    a=p.parse_args()
    if Path(a.run_id).name!=a.run_id or not a.run_id.startswith('extres-ex01-'):p.error('invalid run-id')
    execute(a.parent,ROOT/'artifacts'/a.run_id)
