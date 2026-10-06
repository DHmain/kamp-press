"""Meaningful EX00 contract checks. No dataset fitting or evaluation."""
import json
import hashlib
from pathlib import Path
import numpy as np

def weighted_quantile(values, weights, q):
    x,w=np.asarray(values,float),np.asarray(weights,float)
    if not (0 < q <= 1) or len(x)==0 or x.shape!=w.shape or not np.isfinite(x).all() or not np.isfinite(w).all() or (w<=0).any():
        raise ValueError('invalid empirical distribution')
    order=np.argsort(x,kind='stable')
    return float(x[order][min(np.searchsorted(np.cumsum(w[order])/w.sum(),q,side='left'),len(x)-1)])

def select_candidate(rows, tolerance=.001):
    # Anchor to a global minimum rather than non-transitive pairwise ties.
    kept=list(rows)
    for metric in ('worst_fpr','mean_fpr'):
        minimum=min(r[metric] for r in kept)
        kept=[r for r in kept if r[metric] <= minimum+tolerance+1e-12]
    return min(kept,key=lambda r:(r['dimension'],r['model_id']))['model_id']

def run_checks(run):
    assert weighted_quantile([0,1,10],[.25,.25,.5],.99)==10
    # Repeating every score in a group leaves its equal-group mass unchanged.
    assert weighted_quantile([0,1,10],[.25,.25,.5],.5)==weighted_quantile([0,0,1,1,10],[.125,.125,.125,.125,.5],.5)
    rows=[dict(model_id='A',worst_fpr=.01,mean_fpr=.009,dimension=8),
          dict(model_id='B',worst_fpr=.0108,mean_fpr=.009,dimension=4),
          dict(model_id='C',worst_fpr=.0116,mean_fpr=.009,dimension=1)]
    assert select_candidate(rows)=='B' and select_candidate(rows[::-1])=='B'
    # Hand calculation: m=0,P=1,Q=.1,R=.2,y=2 => innovation 2,S=1.3.
    p_pred=1.1; r=.2; innovation=2.; s=p_pred+r; k=p_pred/s
    posterior=(1-k)**2*p_pred+k*k*r
    assert np.isclose(innovation*innovation/s,4/1.3)
    assert np.isclose(posterior,p_pred*r/s) and posterior>0
    receipt=json.loads((run/'phase_receipts/EX00.json').read_text(encoding='utf-8'))
    assert receipt['status']=='PASS' and not receipt['model_training_executed']
    for filename,expected in receipt['outputs'].items():
        assert hashlib.sha256((run/filename).read_bytes()).hexdigest()==expected,filename
    protocol=json.loads((run/'protocol.json').read_text(encoding='utf-8'))
    assert protocol['selection_scope']=='normal_validation_only'
    assert len(protocol['state']['starts'])==3 and protocol['threshold']['q']==.99
    assert protocol['windows']['external']['first_end_index']==12
    report={'status':'PASS','checks':['weighted_quantile','group_repetition_invariance',
             'order_independent_selection','scalar_prior_NIS_and_Joseph','EX00_output_hashes','scope_and_windows'],
             'scope':'contract_primitives_not_full_model_causality_or_E00'}
    (run/'contract_checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report))

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('run_directory',type=Path)
    run_checks(p.parse_args().run_directory)
