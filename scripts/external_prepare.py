"""EX00 preparation only: environment, contracts, limited normal MAT smoke check.

No model fitting, evaluation scoring, full extraction, or raw mutation.
Run with .venv-external/Scripts/python.exe scripts/external_prepare.py
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.metadata
import io
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from scipy.io import loadmat

ROOT = Path(__file__).resolve().parents[1]
TAR = Path('C:/Windows/System32/tar.exe')

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def table(path, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def prepare(out):
    out.mkdir(parents=True, exist_ok=False)
    (out / 'phase_receipts').mkdir()
    protocol = {
        'protocol_id': 'extres-v1-preparation-20261006', 'seed': 2026,
        'phase': 'EX00', 'post_hoc': False, 'prior_eda_access': True,
        'scope': 'method_replication_not_KAMP_weight_transfer',
        'training': 'normal_train_only', 'selection': 'normal_validation_only',
        'labels': 'audit_split_and_post_prediction_evaluation_only',
        'kamp_columns': ['AI0_Vibration','AI1_Vibration','AI2_Current'],
        'paderborn_columns': ['phase_current_1','phase_current_2','vibration_1'],
        'zema_columns': ['EPS1','VS1'],
        'metadata_forbidden_as_input': ['label','file','row','group','time_position','state'],
        'kamp_split': {'normal_segments':[359,120,120], 'anomaly':'test_only'},
        'external_split': 'group_split_after_EX01_audit_not_random_windows',
        'threshold': {'q':0.99, 'sensitivity_q':[0.95,0.975], 'alarm':'score > threshold',
                      'weight':'equal_group_then_equal_score_within_group',
                      'quantile':'first_value_with_weighted_cdf_at_least_q'},
        'legacy_kamp': 'original_window_quantile_baseline_separate_no_automatic_override',
        'rule_scope': 'original_KAMP_plan_preserved; user_external_protocol_separate',
        'robust_score': {'formula':'max_j(abs((f_j-weighted_median_j)/scale_j))',
                         'scale':'1.4826*weighted_median(abs(f_j-median_j))',
                         'zero_scale':'floor 1e-8 in feature standardized coordinates',
                         'features':'M0 features', 'fit':'normal_train'},
        'distance': {'standardization':'group_weighted_train_mean_std_floor_1e-8',
                     'covariance':'(1-alpha)*weighted_cov+alpha*trace(cov)/d*I',
                     'alpha_grid':[0.01,0.1,0.5,1.0],
                     'alpha_selection':'normal_train_group_OOF_mean_gaussian_nll; ties smaller alpha',
                     'jitter':1e-8, 'score':'squared_mahalanobis_using_linear_solve'},
        'ridge': {'lag':3,'lambda':0.01,'intercept_penalty':False},
        'windows': {'kamp':{'length':20,'hop':10,'reset':'each_window','warmup':3},
                    'external':{'residual_length':10,'hop':1,'warmup':3,
                                'first_end_index':12,'M0_raw_length':13,'reset':'each_record'}},
        'state': {'A':'I','C':'I','Q':'positive_diagonal','R':'positive_diagonal',
                  'm0':0,'P0':'I','starts':[{'Q':0.01,'R':1.0},{'Q':0.1,'R':1.0},{'Q':1.0,'R':1.0}],
                  'variance_bounds':[1e-8,100],'max_iterations':200,'relative_tolerance':1e-6,
                  'fit':'normal_train_equal_group_mean_negative_log_likelihood',
                  'online_parameter_adaptation':False,'detection':'prior_innovation',
                  'covariance_update':'Joseph','symmetry_atol':1e-10,
                  'failure':'invalid_and_report_no_test_time_parameter_repair'},
        'selection': {'metric':'normal_validation_group_FPR',
                      'algorithm':'anchor_tie_sets_then_dimension_then_model_id',
                      'tie_pp':0.1,'anchor':'global_minimum_at_each_stage_not_pairwise_chaining',
                      'stages':['worst_group_FPR','mean_group_FPR','feature_dimension','model_id']},
        'common_coverage_min':0.98, 'bootstrap':{'iterations':2000,'seed':2026,'unit':'group'},
        'zema_balance': {'seed':2026,'groups':48,'folds':6,'groups_per_fold':8,
                         'algorithm':'100000 fixed capacity pair-swap proposals; accept strict loss decrease',
                         'loss':'sum_squared_level_counts_minus_global_level_count_over_6',
                         'inputs':'profile labels only; lexicographic group list; NumPy PCG64',
                         'ties':'keep_current_assignment','support_check':'all_levels_each_fold'},
        'enabled_sensitivity': ['q','two_consecutive_alarms','sensor_ablation','gain_offset_stress'],
        'disabled_sensitivity': ['S1','S2','Z-P','P-P','F-P','lag_grid','ridge_grid','aggregation_grid'],
        'disabled_reason':'bounded_first_execution; physics_metadata_not_yet_confirmed',
        'fine_blanking': 'optional_descriptive_audit_only_in_first_execution',
        'missing_bearing_policy':'EX01 HOLD until inventory reconciled; subset requires new protocol revision',
        'actual_fault_probability':'not_identified; normal_percentile_not_probability',
        'readiness_not_training':True,
    }
    # Do not let a selector dictionary overwrite the fit/selection scope.
    protocol['selection_scope'] = 'normal_validation_only'
    candidates = [
        ('ROBUST','M0','robust_max','baseline'),
        ('M0','raw_mean_ac_rms','distance','primary_baseline'),
        ('M1','persistence_residual_mean_ac_rms','distance','decomposition'),
        ('M2','AR3_residual_mean_ac_rms','distance','decomposition'),
        ('M3','VAR3_residual_mean_ac_rms','distance','decomposition'),
        ('M4','M0_plus_M3','distance','primary_challenger'),
        ('M0+D','M0_plus_M1','distance','dimension_difference_control'),
        ('S0-R','innovation_mean_ac_rms','distance','optional_state'),
        ('S0-C','M0_plus_innovation','distance','optional_state'),
        ('S0-N','mean_prior_NIS','native','optional_state'),
    ]
    table(out/'candidate_registry.csv', [dict(model_id=a,features=b,scoring=c,role=d,
          enabled=True,fit_scope='normal_train',select_scope='normal_validation') for a,b,c,d in candidates])
    protocol['candidate_count'] = len(candidates)
    protocol['primary_contrast'] = ['M4','M0']
    dump(out/'protocol.json', protocol)
    environment = {'python':platform.python_version(),'executable':sys.executable,
                   'platform':platform.platform(), 'tar':str(TAR),
                   'packages':{name:importlib.metadata.version(name) for name in
                               ['numpy','scipy','scikit-learn','rarfile','joblib','threadpoolctl','cloudpickle']},
                   'sandbox_note':'host Python requires approved execution outside restricted sandbox'}
    dump(out/'environment.json',environment)
    table(out/'rubric_evidence_plan.csv', [dict(item=a,points=b,phase=c,status='planned') for a,b,c in
          [('data',15,'EX01'),('models',40,'EX03-EX05'),('errors',15,'EX06'),
           ('field',10,'EX07'),('creativity',10,'EX05-EX07'),('reproducibility',10,'EX00-EX07')]])
    rar_dir = ROOT/'data/external/Paderborn Bearing Dataset'
    inventory = [{'name':p.name,'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(rar_dir.glob('*.rar'))]
    table(out/'archive_inventory.csv', inventory)
    archive = rar_dir/'K001.rar'
    listing = subprocess.check_output([str(TAR),'-tf',str(archive)],text=True).splitlines()
    members = sorted(x for x in listing if x.endswith('.mat') and 'N15_M07_F04_K001_' in x)
    member = members[0]
    raw = subprocess.check_output([str(TAR),'-xOf',str(archive),member])
    record = loadmat(io.BytesIO(raw),simplify_cells=True)
    record = record[next(k for k in record if not k.startswith('__'))]
    channels = {x['Name']:x for x in record['Y']}
    required = protocol['paderborn_columns']
    assert all(x in channels for x in required), 'Missing selected channel'
    assert all(np.isfinite(channels[x]['Data']).all() for x in required)
    assert len({np.asarray(channels[x]['Data']).size for x in required}) == 1
    smoke = {'archive':archive.relative_to(ROOT).as_posix(),'member':member,
             'archive_member_count':len(listing),'mat_sha256':hashlib.sha256(raw).hexdigest(),
             'channels':[{'name':x,'samples':np.asarray(channels[x]['Data']).size} for x in required],
             'axes':[{'raster':x['Raster'],'samples':np.asarray(x['Data']).size,
                      'start':float(x['Data'][0]),'end':float(x['Data'][-1]),
                      'median_dt':float(np.median(np.diff(x['Data'])))} for x in record['X']],
             'units':'empty_in_sample; do_not_infer_SI_units',
             'scope':'one_normal_record_only_not_full_audit','status':'PASS'}
    dump(out/'normal_mat_smoke.json',smoke)
    docs = [ROOT/'RULE.md',ROOT/'reports/external_residual_model_validation_design.md',
            ROOT/'requirements-external.lock.txt',Path(__file__)]
    dump(out/'source_manifest.json',[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in docs])
    outputs = {p.name:sha(p) for p in out.iterdir() if p.is_file()}
    receipt = {'phase':'EX00','status':'PASS','parent_receipt_sha256':None,
               'created_utc':datetime.now(timezone.utc).isoformat(),'run_id':out.name,
               'command':' .venv-external/Scripts/python.exe scripts/external_prepare.py --run-id '+out.name,
               'outputs':outputs,'seed':2026,'model_training_executed':False,
               'failures':[],'next':'EX01 eligible; missing inventory reconciliation remains EX01 gate',
               'full_pipeline_ready':False}
    dump(out/'phase_receipts/EX00.json',receipt)
    print(json.dumps({'run_id':out.name,'EX00':'PASS','next':'EX01 audit','models_trained':False}))

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--run-id',default='extres-prep-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    args=parser.parse_args()
    if not args.run_id.startswith('extres-prep-') or Path(args.run_id).name != args.run_id:
        parser.error('run-id must be a single extres-prep- directory name')
    prepare(ROOT/'artifacts'/args.run_id)
