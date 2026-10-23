#!/usr/bin/env python3
"""Final artifact audit only; never launches further timing or validation."""
from pathlib import Path
import hashlib
import json
import os
import statistics

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py.'
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'benchmarks/results/performance-round2-20261023/05_positive_initialization'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
manifest=json.loads((OUT/'build/manifest.json').read_text())
assert all(sha(ROOT/name)==digest for name,digest in manifest['hashes'].items()),'First-hashed source/binary changed.'
calibration=json.loads((OUT/'series-1/calibration.json').read_text())
result={'status':'audited','first_hashed_files_unchanged':True,'build_manifest_sha256':sha(OUT/'build/manifest.json'),'series':{},'planned_but_unrun':[]}
for number,multiplier,expected in [(1,1,476),(2,5,448),(3,10,448)]:
    folder=OUT/f'series-{number}';records=[json.loads(line) for line in (folder/'samples.jsonl').read_text().splitlines()]
    metadata=json.loads((folder/'metadata.json').read_text());summary=json.loads((folder/'summary.json').read_text())
    assert len(records)==expected and len(summary)==28 and all(record['returncode']==0 for record in records)
    assert metadata['build_manifest_sha256']==sha(OUT/'build/manifest.json')
    if number==2:assert metadata['confirmation_script_sha256']==sha(ROOT/'benchmarks/performance_round2_20261023/05_positive_initialization/confirmation.py')
    if number==3:assert metadata['third_script_sha256']==sha(ROOT/'benchmarks/performance_round2_20261023/05_positive_initialization/third.py')
    rows=[]
    for row in summary:
        shape,tips,desc=row['cell'].split('/');selected=[r for r in records if r['stage']=='measurement' and r['shape']==shape and r['tips']==int(tips) and r['descendants']==bool(int(desc))]
        assert len(selected)==14
        pairs=[]
        for repeat in range(7):
            pair={r['version']:r for r in selected if r['repeat']==repeat};a,b=pair['baseline'],pair['candidate']
            assert a['loops']==b['loops']==calibration[row['cell']]*multiplier
            assert a['digest']==b['digest'] and a['working_memory_bytes']==b['working_memory_bytes']
            assert a['warm_allocations']==b['warm_allocations']==a['warm_bytes']==b['warm_bytes']==0
            for version,record in pair.items():
                assert record['binary_sha256']==sha(OUT/'build'/version)
            pairs.append({metric:b[metric]/a[metric] for metric in ['kernel_wall_s','kernel_cpu_s','process_wall_s','process_cpu_s']})
        audited={'cell':row['cell'],'median_paired_wall_ratio':statistics.median(p['kernel_wall_s'] for p in pairs),'median_paired_cpu_ratio':statistics.median(p['kernel_cpu_s'] for p in pairs),'paired_ratios':pairs,'baseline_median_wall_s':row['baseline']['kernel_wall_s'],'candidate_median_wall_s':row['candidate']['kernel_wall_s'],'baseline_median_cpu_s':row['baseline']['kernel_cpu_s'],'candidate_median_cpu_s':row['candidate']['kernel_cpu_s']}
        assert abs(audited['median_paired_wall_ratio']-row['median_paired_wall_ratio'])<1e-15
        rows.append(audited)
    result['series'][str(number)]={'samples':len(records),'cells':28,'rows':rows,'metadata_sha256':sha(folder/'metadata.json'),'summary_sha256':sha(folder/'summary.json'),'samples_sha256':sha(folder/'samples.jsonl')}
assessment=json.loads((OUT/'third-assessment.json').read_text())
assert assessment['status']=='rejected'
assert assessment['third_registration_sha256']==sha(ROOT/'docs/performance_round2_20261023/05_positive_initialization/third-registration.md')
bad=[r['cell'] for r in result['series']['3']['rows'] if r['median_paired_wall_ratio']>1.03]
assert bad and bad==assessment['third_regression_over_three_percent_cells']
commands=json.loads((OUT/'third-continuation-commands.json').read_text())
assert len(commands)==1 and commands[0]['returncode']==0 and commands[0]['command'][1].endswith('/third.py')
for name,path in [('standalone ASan/UBSan operator correctness',OUT/'sanitizer-verification.json'),('native public reference/gradient/ML plus consistent full-core/BEAGLE sanitizer validation',OUT/'reference-validation/commands.json')]:
    assert not path.exists(),'Unexpected planned stage execution: '+name
    result['planned_but_unrun'].append(name)
result['decision']='rejected';result['reason']='final independent all-cell wall-regression gate failed';result['failing_cells']=bad
result['all_series_samples']=sum(s['samples'] for s in result['series'].values())
production=ROOT/'src/reconciliation/positive_recipients.cpp';frozen=ROOT/'benchmarks/results/performance-round2-20261023/baseline-source/src/reconciliation/positive_recipients.cpp'
result['production_positive_operator_matches_frozen_baseline']=sha(production)==sha(frozen)
result['final_gate_assessment_sha256']=sha(OUT/'third-assessment.json')
path=OUT/'final-rejection-audit.json';assert not path.exists(),'Preserve existing audit.';path.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'status':'audited_rejected','all_series_samples':result['all_series_samples'],'first_hashed_files_unchanged':True,'failing_cells':[{k:v for k,v in r.items() if k not in ['paired_ratios']} for r in result['series']['3']['rows'] if r['cell'] in bad],'third_all_rows':[{k:v for k,v in r.items() if k in ['cell','median_paired_wall_ratio','median_paired_cpu_ratio']} for r in result['series']['3']['rows']],'planned_but_unrun':result['planned_but_unrun'],'production_positive_operator_matches_frozen_baseline':result['production_positive_operator_matches_frozen_baseline']},indent=2))
