"""Independent raw counts/RSS/accuracy/source and historical preservation audit.

Run after serial measurements, never alongside timing. Five-method RF is also
audited with DendroPy by fair_compare_verify.py. No product dependency on Python.
"""
import argparse, collections, hashlib, math, re, statistics, tarfile, zipfile
from pathlib import Path
import jsonschema
from fair_compare import read, dump, sha
from full_ml_study import ROOT, frozen

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    base=args.directory.resolve();cfg=frozen(base);checks=collections.Counter()
    protocol=read(base/'protocol.json')
    with tarfile.open(base/'source-snapshot.tar.gz') as archive:
        for member in archive.getmembers():
            if member.isfile():
                assert hashlib.sha256(archive.extractfile(member).read()).hexdigest()==protocol['source_sha256'][member.name]
                checks['frozen_snapshot_members']+=1
    original=ROOT/'aioi_codex_spec_v0.3.0'
    for name,h in read(original/'manifest_sha256.json')['files'].items():
        assert sha(original/name)==h;checks['original_manifest']+=1
    with zipfile.ZipFile(ROOT/'aioi_codex_spec_v0.3.0.zip') as archive:
        for name in archive.namelist():
            if not name.endswith('/'):
                assert archive.read(name)==(original/Path(name).relative_to('aioi_codex_spec_v0.3.0')).read_bytes()
                checks['original_zip_members']+=1
    primary=Path('/opt/benchmark/user/repos/aioi')
    for study,filename in [('root-stream-heldout','preservation-sha256.json'),('root-stream-heldout','five-cache-sha256.json'),
                           ('solver-layout-heldout','preservation-sha256.json'),('final-aggregation-heldout','preservation-sha256.json'),
                           ('lu-batch-heldout','preservation-sha256.json'),('directional-root-heldout','preservation-sha256.json'),
                           ('recipient-nni-heldout','preservation-sha256.json')]:
        for name,h in read(primary/'benchmarks/results'/study/filename).items():
            assert sha(primary/name)==h,name;checks['historical:'+study+':'+filename]+=1
    old=read(primary/'benchmarks/results/recipient-nni-heldout/five-datasets.json')
    old_alignments={sha(Path(d['alignment'])) for d in old}
    data=read(base/'five-datasets.json');assert len(data)==112 and len({d['family'] for d in data})==20
    assert all(sha(Path(d['alignment'])) not in old_alignments for d in data)
    checks['unused_alignment_inputs']=len(data)
    for case in read(base/'large-cases.json'):
        source=Path(case['directory'])
        mapping=dict(line.split() for line in (source/'mapping.tsv').read_text().splitlines()[1:])
        assert mapping=={f'g{i}':f'S{(i*7)%1000}' for i in range(1000)}
        quality=dict(line.split() for line in (source/'quality.tsv').read_text().splitlines()[1:])
        assert quality=={f'S{i}':str(.75+.03*(i%8)) for i in range(1000)}
        checks['independent_modulo7_inputs']+=1
    paired=read(base/'paired-results.json');large=read(base/'large-results.json');assert len(paired)==224 and len(large)==12
    schema=read(ROOT/'schemas/run.schema.json')
    for r in paired+large:
        folder=Path(r['folder']);inventory=read(folder/'output-sha256.json')
        assert set(inventory)=={str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file() and p.name!='output-sha256.json'}
        for name,h in inventory.items():assert sha(folder/name)==h
        checks['complete_native_output_inventories']+=1
        rss=re.search(r'([0-9]+)\s+maximum resident set size',(folder/'stderr.log').read_text())
        assert rss and int(rss[1])==r['process_peak_rss_bytes'] and not r['resource_fallback']
        checks['exact_native_RSS']+=1
        argv=read(folder/'command.json')
        for option,value in [('--parameter-mode','ml'),('--reconciliation','DTLX'),('--x-rate','auto'),('--root-search','all'),
                             ('--root-support','off'),('--topology-moves','spr'),('--spr-radius','5'),('--candidate-refinements','24'),
                             ('--max-evaluations',str(r['total_cap']-29)),('--max-rounds','100'),('--threads','1'),('--seed','0')]:
            assert argv[argv.index(option)+1]==value
        assert '--branch-optimization' not in argv and '--root-eta-profile' not in argv
        checks['unchanged_full_ML_command_contracts']+=1
        if r['returned_verified']:
            v=read(folder/'aioi.run.json');jsonschema.validate(v,schema)
            count=v['search']['evaluations']+1+(v['parameter_diagnostics'] or {}).get('diagnostic_evaluations',0)
            assert count==r['total_counted']<=r['total_cap']
            assert v['search']['final_verification_evaluations']==1 and v['scores']['feasible'] and r['finished_before_deadline']
            assert r['converged']==(r['exit_code']==0 and v['search']['stop_reason']=='no-improving-tested-move')
            checks['verified_schema_actual_counts_and_convergence']+=1
        else:
            assert not r['converged'];assert 'metrics' not in r
            checks['no_fabricated_timeout_accuracy']+=1
    analysis=read(base/'analysis.json')
    for m in ['baseline','fast']:
        selected=[r for r in paired if r['method']==m];reported=analysis['paired'][m]
        assert len(selected)==reported['total']==112
        assert dict(collections.Counter(r['status'] for r in selected))==reported['statuses']
        assert sum(r['converged'] for r in selected)==reported['converged']
        for field,key in [('seconds','wall_seconds'),('rss_MiB','process_peak_rss_bytes'),('eta_MAE','eta_absolute_error'),('RF','metrics')]:
            families=collections.defaultdict(list)
            for r in selected:
                value=r.get(key)
                if field=='RF':value=value['unrooted_rf_normalized'] if value else None
                if field=='rss_MiB' and value is not None:value/=2**20
                if value is not None:families[r['family']].append(value)
            value=statistics.mean(statistics.mean(v) for v in families.values())
            assert math.isclose(value,reported['family_weighted'][field]['mean'],rel_tol=1e-12,abs_tol=1e-12)
            assert len(families)==reported['family_weighted'][field]['families']
            checks['independent_family_weighted_means']+=1
    for name,h in read(base/'inventory.json').items():assert sha(base/name)==h
    checks['new_study_preserved_files']=len(read(base/'inventory.json'))
    dump(args.output,dict(checks=dict(checks),design=cfg,status='passed'))
    print(dict(checks))

if __name__=='__main__':main()
