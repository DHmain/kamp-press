"""Independent EX01 receipt and split validation; no model execution."""
import argparse
import csv
import json
from collections import Counter,defaultdict
from pathlib import Path
from external_prepare import ROOT,sha,dump

def rows(p):
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))

def validate(run):
    receipt=json.loads((run/'phase_receipts/EX01.json').read_text())
    parent=ROOT/'artifacts'/receipt['parent_run_id']/'phase_receipts/EX00.json'
    assert sha(parent)==receipt['parent_receipt_sha256']
    assert receipt['code_sha256']==sha(ROOT/'scripts/run_external_ex01.py')
    for name,h in receipt['outputs'].items():assert sha(run/name)==h,name
    records=rows(run/'paderborn_record_audit.csv')
    assert len(records)==2560 and len({r['bearing_id'] for r in records})==32
    assert all(len(v)==80 for v in _group(records,'bearing_id').values())
    summary=json.loads((run/'audit_summary.json').read_text())
    assert summary['normal']['segments']==599 and summary['anomaly']['segments']==21
    splits=rows(run/'split_manifest.csv')
    kamp=[r for r in splits if r['dataset']=='KAMP']
    assert Counter(r['split'] for r in kamp if r['label']=='0')=={'train':359,'validation':120,'test':120}
    assert all(r['split']=='test' for r in kamp if r['label']=='1')
    tests=defaultdict(list)
    for r in splits:tests[(r['dataset'],r['experiment'],r['fold'])].append(r)
    for key,items in tests.items():
        sets={s:{r['group_id'] for r in items if r['split']==s} for s in ['train','validation','test']}
        assert not (sets['train']&sets['validation'] or sets['train']&sets['test'] or sets['validation']&sets['test']),key
        assert all(r['label']=='0' for r in items if r['split']!='test')
        if key[0]=='Paderborn' and key[1]=='P1':
            assert len(sets['train'])==3 and len(sets['validation'])==1 and len(sets['test'])==28
        if key[0]=='Paderborn' and key[1].startswith('P3:'):
            held=key[1].split(':',1)[1]
            assert all((r['condition']==held)==(r['split']=='test') for r in items)
        if key[0]=='ZeMA' and key[1]=='Z1':
            assert [len(sets[s]) for s in ['train','validation','test']]==[32,8,8]
    issues=json.loads((run/'issues.json').read_text())
    assert (receipt['status']=='PASS')==(len(issues)==0)
    result={'EX01':receipt['status'],'EX02_start':'READY' if receipt['status']=='PASS' else 'HOLD',
            'checks':['receipt_chain','output_hashes','executed_code_hash','KAMP_segment_split_counts',
                      '2560_records_32_bearings','group_disjointness','normal_only_fit_splits','P3_condition_exclusion','ZeMA_32_8_8'],
            'raw_identity':'before_after hashes checked by audit execution',
            'model_training_executed':False,'receipt_sha256':sha(run/'phase_receipts/EX01.json')}
    dump(run/'independent_gate_validation.json',result)
    print(json.dumps(result))

def _group(items,key):
    grouped=defaultdict(list)
    for item in items:grouped[item[key]].append(item)
    return grouped

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run_directory',type=Path)
    validate(p.parse_args().run_directory)
