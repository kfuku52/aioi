#!/usr/bin/env python3
"""Read-only first/second artifact audit before preregistered third series."""
from pathlib import Path
import hashlib
import json
import os
import statistics

assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py.'
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'benchmarks/results/performance-round2-20261023/05_positive_initialization'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((OUT/'build/manifest.json').read_text())
assert all(sha(ROOT/name)==digest for name,digest in manifest['hashes'].items()),'First-hashed source/binary changed.'
result={'status':'passed','first_hashed_files_unchanged':True,'build_manifest_sha256':sha(OUT/'build/manifest.json'),'series':{}}
for series,expected_samples in [(1,476),(2,448)]:
    folder=OUT/f'series-{series}';records=[json.loads(line) for line in (folder/'samples.jsonl').read_text().splitlines()]
    assert len(records)==expected_samples and all(row['returncode']==0 for row in records)
    summary=json.loads((folder/'summary.json').read_text());assert len(summary)==28
    rows=[]
    for cell in summary:
        shape,tips,desc=cell['cell'].split('/');measurements=[r for r in records if r['stage']=='measurement' and r['shape']==shape and r['tips']==int(tips) and r['descendants']==bool(int(desc))]
        assert len(measurements)==14
        pairs=[]
        for repeat in range(7):
            pair={r['version']:r for r in measurements if r['repeat']==repeat};a,b=pair['baseline'],pair['candidate']
            assert a['digest']==b['digest'] and a['warm_allocations']==b['warm_allocations']==0 and a['warm_bytes']==b['warm_bytes']==0
            assert a['loops']==b['loops'] and a['working_memory_bytes']==b['working_memory_bytes']
            pairs.append({field:b[field]/a[field] for field in ['kernel_wall_s','kernel_cpu_s','process_wall_s','process_cpu_s']})
        row={'cell':cell['cell'],'median_paired_wall_ratio':statistics.median(p['kernel_wall_s'] for p in pairs),'median_paired_cpu_ratio':statistics.median(p['kernel_cpu_s'] for p in pairs),'median_paired_process_wall_ratio':statistics.median(p['process_wall_s'] for p in pairs),'median_paired_process_cpu_ratio':statistics.median(p['process_cpu_s'] for p in pairs),'paired_ratios':pairs,'baseline_wall_s':[r['kernel_wall_s'] for r in measurements if r['version']=='baseline'],'candidate_wall_s':[r['kernel_wall_s'] for r in measurements if r['version']=='candidate']}
        assert abs(row['median_paired_wall_ratio']-cell['median_paired_wall_ratio'])<1e-15
        rows.append(row)
    result['series'][str(series)]={'samples':len(records),'metadata_sha256':sha(folder/'metadata.json'),'samples_sha256':sha(folder/'samples.jsonl'),'summary_sha256':sha(folder/'summary.json'),'rows':rows}
result['second_confirmation_regressions']=[r for r in result['series']['2']['rows'] if r['median_paired_wall_ratio']>1.03]
path=OUT/'confirmation-review.json';assert not path.exists(),'Preserve prior audit.';path.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'status':'passed','first_hashed_files_unchanged':True,'series1_samples':476,'series2_samples':448,'all28_rows':[{k:v for k,v in row.items() if k in ['cell','median_paired_wall_ratio','median_paired_cpu_ratio']} for row in result['series']['2']['rows']],'regressions':result['second_confirmation_regressions']},indent=2))
