"""Verify actual prepared evidence and report gates; never advance model phases."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def check(run):
    root=Path(__file__).resolve().parents[1]
    receipt=json.loads((run/'phase_receipts/EX00.json').read_text(encoding='utf-8'))
    assert receipt['status']=='PASS'
    for name,h in receipt['outputs'].items():assert digest(run/name)==h,name
    for source in json.loads((run/'source_manifest.json').read_text(encoding='utf-8')):
        assert digest(root/source['path'])==source['sha256'], 'EX00 source changed: '+source['path']
    assert json.loads((run/'contract_checks.json').read_text())['status']=='PASS'
    prep=run/'ex01_preparation-v2'
    status=json.loads((prep/'preparation_status.json').read_text())
    assert status['status']=='PASS' and status['paderborn_archives']==32 and status['records']==2560
    new=status['new_archive'];assert digest(root/new['path'])==new['sha256']
    for name,groupkey in [('paderborn_P1_P2_group_split_plan.csv','bearing_id'),('zema_split_plan.csv','group_id')]:
        with (prep/name).open(encoding='utf-8',newline='') as f:rows=list(csv.DictReader(f))
        for fold in {r['fold'] for r in rows}:
            selected=[r for r in rows if r['fold']==fold]
            groups={s:{r[groupkey] for r in selected if r['split']==s} for s in ['train','validation','test']}
            assert not (groups['train']&groups['validation'] or groups['train']&groups['test'] or groups['validation']&groups['test'])
            labelkey='label' if groupkey=='bearing_id' else 'leakage'
            assert all(r[labelkey]=='0' for r in selected if r['split']!='test')
    result={'EX00':'PASS','EX01_start':'READY','EX01_completion':'NOT_STARTED',
            'EX02_to_EX07_start':'HOLD_PREDECESSOR_NOT_COMPLETE',
            'model_training_ready':False,'model_training_executed':False,
            'checked':['EX00_hashes','source_hashes','contract_checks','32_archive_reconciliation',
                       '2560_record_inventory','group_split_disjointness','normal_only_train_validation'],
            'parent_receipt_sha256':digest(run/'phase_receipts/EX00.json')}
    (run/'readiness.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run_directory',type=Path)
    check(p.parse_args().run_directory)
