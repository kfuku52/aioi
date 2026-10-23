#!/usr/bin/env python3
"""Audit saved P09 evidence without rerunning or selecting performance samples."""
from pathlib import Path
import collections,difflib,hashlib,json,math,os,statistics,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
DOC=ROOT/'docs/performance_round2_20261023/09_optimizer_scratch'
OUT=ROOT/'benchmarks/results/performance-round2-20261023/09_optimizer_scratch';BASE=OUT.parent/'baseline-build';FROZEN=OUT.parent/'baseline-source'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py'
errors=[];checks=collections.Counter();facts={};verified_hashes={}
def check(ok,label,detail=None):
    checks[label]+=1
    if not ok:errors.append(dict(check=label,detail=detail))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def close(a,b):return isinstance(a,(int,float)) and isinstance(b,(int,float)) and math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12)
def verify_hashes(manifest,label):
    for name,expected in manifest.items():
        p=Path(name) if Path(name).is_absolute() else ROOT/name
        valid=p.is_file() and sha(p)==expected
        check(valid,label,name)
        if valid:verified_hashes[str(p.relative_to(ROOT))]=expected
EXCLUDED=['runtime','arguments','outputs','local_msc_profile_seconds','git_commit']
def science(folder):
    data=read(Path(folder)/'aioi.run.json')
    for key in EXCLUDED:data.pop(key,None)
    return data
def exact_cli(a,b,label):
    ap=Path(a);bp=Path(b)
    check((ap/'aioi.run.json').is_file() and (bp/'aioi.run.json').is_file(),label+' inventory',[str(ap),str(bp)])
    av=science(ap);bv=science(bp);check(av==bv,label+' science',[str(ap),str(bp)])
    for suffix in ['gene_tree.nwk','search.jsonl']:
        x=ap/('aioi.'+suffix);y=bp/('aioi.'+suffix)
        check(x.is_file() and y.is_file() and x.read_bytes()==y.read_bytes(),label+' tree and trace',suffix)
    return av==bv
# Full-source overlay, its independently renamed oracle, and exact patch.
a=(FROZEN/'src/search/optimize.cpp').read_text()
b=a.replace('''        g.resize(n);
        for(std::size_t i=0;i<n;++i) {
            const double step=1e-4*(1+std::abs(point[i]));auto a=point,b=point;''','''        g.resize(n);
        auto a=point,b=point;
        for(std::size_t i=0;i<n;++i) {
            const double step=1e-4*(1+std::abs(point[i]));''',1).replace('''            g[i]=(fb-fa)/(b[i]-a[i]);
        }''','''            g[i]=(fb-fa)/(b[i]-a[i]);
            a[i]=point[i];b[i]=point[i];
        }''',1)
check((OUT/'candidate-source/src/search/optimize.cpp').read_text()==b,'exact registered candidate source')
patch=''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/src/search/optimize.cpp',tofile='b/src/search/optimize.cpp'))
check((HERE/'candidate.patch').read_text()==patch,'surgical exact production patch')
check((OUT/'frozen_baseline.cpp').read_text()==a.replace('namespace aioi {','namespace aioi_p09_baseline {\nusing aioi::VectorMaximum;using aioi::ScalarMaximum;',1),'complete exact frozen optimizer oracle')
# Premeasurement amendment and instrument-free timing build commands.
amendment=read(DOC/'methodology-amendment.json')
check(sha(OUT/'driver.before-methodology.cpp')==amendment['old_driver_sha256'],'preserved premeasurement driver')
check(sha(HERE/'driver.cpp')==amendment['new_driver_sha256'],'amended driver stable')
check(sha(DOC/'registration.json')==amendment['registration_sha256'],'original registration stable')
for buildname in ['build','sanitizer-build']:
    manifest=read(OUT/buildname/'manifest.json');verify_hashes(manifest['hashes'],buildname+' source/binary hashes')
    check(sha(Path(manifest['baseline_flags_make']))==manifest['baseline_flags_make_sha256'],buildname+' baseline flags identity')
    for command in manifest['commands']:check(command['exit_code']==0,buildname+' successful compiler command',command['command'])
    if buildname=='build':
        for output in ['baseline','candidate']:
            matching=[r for r in manifest['commands'] if r['command'][-1]==str(OUT/buildname/output)]
            check(len(matching)==1 and '-DALLOCATION_PROBE' not in matching[0]['command'] and '-DVERIFY_BASELINE' not in matching[0]['command'],'uninstrumented timing compile',output)
    else:
        check(all('-fsanitize=address,undefined' in r['command'] for r in manifest['commands']),'sanitizer compiler flags')
# Raw synthetic timing inventories, every warmup/pair, and separate probes.
registration=read(DOC/'registration.json');kernel_summaries=[]
for series in ['first','confirmation']:
    folder=OUT/('measure-'+series);raw=read(folder/'raw.json');pairs=read(folder/'pairs.json');probes=read(folder/'allocation-probes.json');summary=read(folder/'summary.json')
    check(len(raw)==80 and len(pairs)==40 and summary['actual_processes']==80 and summary['failures']==0,'complete '+series+' timing denominator')
    check(sum(len(x) for x in probes.values())==10,'complete '+series+' allocation denominator')
    for cell in registration['cells']:
        name=cell['name'];records=[r for r in raw if r['cell']==name]
        check(len(records)==16,'all kernel workload rows',series+name)
        for variant,probe in probes[name].items():
            check(probe['exit_code']==0 and probe['metrics'] is not None,'successful separate allocation probe',series+name+variant)
            check(sha(Path(probe['command'][0]))==probe['binary_sha256'],'allocation probe binary stable',probe['command'][0])
        for repetition in range(-1,7):
            group=[r for r in records if r['repetition']==repetition]
            expected_order=['baseline','candidate'] if repetition%2==0 else ['candidate','baseline']
            check([r['variant'] for r in group]==expected_order,'alternating kernel pair order',series+name+str(repetition))
            if len(group)!=2:continue
            for row in group:
                check(row['exit_code']==0 and row['metrics'] is not None and row['phase']=='uninstrumented_timing','kernel raw row success',row['command'])
                check(row['metrics']['cpp_allocations']==0,'disabled timed allocation instrumentation',row['command'])
                check(sha(Path(row['command'][0]))==row['binary_sha256'],'timing binary stable',row['command'][0])
                check(row['registration_sha256']==sha(DOC/'registration.json'),'kernel registered input identity')
                check(row['warmup']==(repetition<0),'kernel warmup inventory')
                for field in ['digest','optimizer_calls','evaluation_calls','analytic_calls']:
                    check(row['metrics'][field]==probes[name][row['variant']]['metrics'][field],'probe and timed work exact',field)
            av=next(r for r in group if r['variant']=='baseline');bv=next(r for r in group if r['variant']=='candidate')
            for field in ['digest','optimizer_calls','evaluation_calls','analytic_calls']:check(av['metrics'][field]==bv['metrics'][field],'kernel exact result/work',field)
            saved=next(p for p in pairs if p['cell']==name and p['repetition']==repetition)
            check(saved['valid'] and saved['exact'],'saved kernel pair verdict')
            check(close(saved['optimizer_wall_seconds_ratio'],bv['metrics']['optimizer_wall_seconds']/av['metrics']['optimizer_wall_seconds']),'recomputed kernel wall ratio')
        measured=[p for p in pairs if p['cell']==name and not p['warmup']]
        median=statistics.median(p['optimizer_wall_seconds_ratio'] for p in measured);saved=next(c for c in summary['cells'] if c['cell']==name)
        check(close(median,saved['median_paired_optimizer_wall_seconds_ratio']) and median<=1.03,'registered kernel regression median',series+name)
        check(saved['exact_pairs']==7 and saved['valid_pairs']==7,'seven exact kernel measured pairs')
        kernel_summaries.append(dict(series=series,cell=name,median_wall_ratio=median))
# Observable equivalence, recovery, and native evidence.
verification=[]
for file in sorted((OUT/'verification-attempts').glob('*/result.json')):
    result=read(file);check(result['exit_code']==0 and result['metrics']['status']=='pass','optimizer correctness executable')
    check(result['metrics']['exact_trace_cases']==720 and result['metrics']['allocation_failure_cases']==26,'complete trace/recovery coverage')
    check(result['binary_sha256']==sha(Path(result['command'][0])) and result['source_sha256']==sha(HERE/'driver.cpp'),'correctness source/binary identity')
    check(json.loads((file.parent/'stdout.log').read_text())==result['metrics'] and not (file.parent/'stderr.log').read_text(),'saved correctness logs')
    verification.append(result)
check(len(verification)==2 and {r['sanitizers'] for r in verification}=={False,True},'release and ASan/UBSan evidence present')
allocation=read(OUT/'single-gradient-allocations.json');check(allocation['status']=='pass' and len(allocation['rows'])==8,'single gradient allocation inventory')
for row in allocation['rows']:check(row['exit_code']==0 and row['metrics']==json.loads(row['stdout']) and row['binary_sha256']==sha(Path(row['command'][0])),'single gradient raw allocations')
verify_hashes(read(OUT/'real-build-manifest.json'),'actual model build hashes')
real_commands=read(OUT/'real-build-commands.json')
check(all(r['exit_code']==0 for r in real_commands),'real-model CLI/native build and test exits')
for name in ['model','rate_reuse','reconciliation_gradient']:
    rows=[r for r in real_commands if len(r['command'])==1 and r['command'][0].endswith('/'+name+'-tests')]
    check(len(rows)==1 and rows[0]['exit_code']==0,'native affected unit test',name)
# First actual models/CLI, including the retained original short apparent regression.
first=OUT/'followup-first';verify_hashes(read(first/'registry.json')['hashes'],'original actual-model registry')
first_raw=read(first/'raw.json');first_pairs=read(first/'pairs.json');check(len(first_raw)==32 and len(first_pairs)==16,'original actual-model process denominator')
for workload in ['real-model','cli-gtr-ml']:
    for repetition in range(-1,7):
        group=[r for r in first_raw if r['workload']==workload and r['repeat']==repetition]
        check(len(group)==2 and all(r['status']=='success' and r['exit_code']==0 for r in group),'all original actual-model rows including warmup')
        if len(group)!=2:continue
        arow=next(r for r in group if r['variant']=='baseline');brow=next(r for r in group if r['variant']=='candidate')
        check(next(p for p in first_pairs if p['workload']==workload and p['repeat']==repetition)['exact'],'original saved exact actual-model pair')
        if workload=='real-model':
            x=(Path(arow['folder'])/'stdout.log').read_bytes();y=(Path(brow['folder'])/'stdout.log').read_bytes();check(x==y and x.endswith(b'completed_fixtures 20 model_fits 40\n'),'all actual SearchModel fitted values/work exact')
        else:exact_cli(arow['folder'],brow['folder'],'original CLI')
original_short=next(x for x in read(first/'summary.json')['workloads'] if x['workload']=='cli-gtr-ml')
check(close(original_short['median_paired_wall_seconds_ratio'],1.069651729722839),'original short failed timing gate retained')
# New suite: frozen hashes, baseline-only selection, full paired inventories.
follow=OUT/'cli-gate-followup';new_reg=read(follow/'registration.json');verify_hashes(new_reg['hashes'],'follow-up registry identities')
check(new_reg['protocol']==read(DOC/'cli-gate-followup-protocol.json'),'follow-up protocol unchanged')
calibration=read(follow/'baseline-calibration.json');chosen=read(follow/'selected-longer-cell-before-candidate.json')['cell']
check(len(calibration)==4 and [r['cell']['index'] for r in calibration]==list(range(4)),'all calibration ladder rows retained')
for index,row in enumerate(calibration):
    check(row['status']=='success' and row['exit_code']==0,'calibration completed inference',index)
    command=read(Path(row['folder'])/'command.json');check(command[0]==str(BASE/'aioi'),'baseline-only calibration binary',index)
    check(row['wall_seconds']<1 if index<3 else row['wall_seconds']>=1,'baseline-duration-only ladder selection',index)
check(chosen['index']==3 and chosen['species']==12 and chosen['genes']==18 and chosen['sites']==1024,'first qualifying fixed longer cell')
raw=read(follow/'raw.json');pairs=read(follow/'pairs.json');gate=read(follow/'final-gate.json')
check(len(raw)==32 and len(pairs)==16 and gate['actual_timed_processes']==32 and gate['failed_partial_timeout_measured']==0,'all follow-up timed process rows')
followup_facts=[]
for workload in ['original-short-control','longer-gtr-dtlx']:
    ratios=[]
    for repetition in range(-1,7):
        group=[r for r in raw if r['workload']==workload and r['repeat']==repetition]
        expected=['baseline','candidate'] if repetition%2==0 else ['candidate','baseline']
        check([r['variant'] for r in group]==expected,'follow-up alternation',workload+str(repetition))
        check(len(group)==2 and all(r['status']=='success' and r['exit_code']==0 for r in group),'follow-up all rows including warmup success')
        if len(group)!=2:continue
        arow=next(r for r in group if r['variant']=='baseline');brow=next(r for r in group if r['variant']=='candidate')
        exact_cli(arow['folder'],brow['folder'],'follow-up '+workload)
        saved=next(p for p in pairs if p['workload']==workload and p['repeat']==repetition)
        check(saved['exact'] and saved['completed_both'],'follow-up saved exact verdict including warmup')
        ratio=brow['wall_seconds']/arow['wall_seconds'];check(close(ratio,saved['wall_seconds_ratio']),'follow-up raw wall ratio recomputed')
        if repetition>=0:ratios.append(ratio)
        for row in group:
            c=read(Path(row['folder'])/'command.json');check(c[0]==str(BASE/'aioi' if row['variant']=='baseline' else OUT/'aioi'),'follow-up measured binary identity')
            if workload=='longer-gtr-dtlx' and row['variant']=='candidate':check((follow/'selected-longer-cell-before-candidate.json').stat().st_mtime_ns<(Path(row['folder'])/'command.json').stat().st_mtime_ns,'longer selection recorded before candidate measurement')
    saved=next(s for s in gate['workloads'] if s['workload']==workload);median=statistics.median(ratios)
    check(len(ratios)==7 and close(median,saved['median_paired_wall_seconds_ratio']) and median<=1.03 and saved['pass'],'independent follow-up regression gate',workload)
    followup_facts.append(dict(workload=workload,measured_pairs=7,median_paired_wall_ratio=median,minimum_paired_wall_ratio=min(ratios),maximum_paired_wall_ratio=max(ratios),cpu_ratio=saved['median_paired_cpu_seconds_ratio'],cpu_interpretable=workload!='original-short-control'))
# Untimed FD probe source is frozen original plus only a branch-entry stderr log.
probe_expected=a.replace('#include <limits>','#include <limits>\n#include <cstdio>',1).replace('        g.resize(n);','        std::fprintf(stderr,"P09_FD_GRADIENT %zu\\n",n);\n        g.resize(n);',1)
check((follow/'frozen-optimize-fd-audit.cpp').read_text()==probe_expected,'untimed complete frozen FD probe source')
probe=read(follow/'untimed-fd-audit.json');check(len(probe)==2,'two untimed FD audits')
for record,name,expected_entries,expected_evals,workload in zip(probe,['short','longer'],[64,128],[1609,7298],['original-short-control','longer-gtr-dtlx']):
    folder=follow/('untimed-fd-audit-'+name);lines=(folder/'stderr.log').read_text().splitlines();dims=[int(s.split()[-1]) for s in lines if s.startswith('P09_FD_GRADIENT ')]
    check(record['status']=='success' and record['scientific_output_work_exact'] and record['timing_excluded'],'untimed FD audit exact pass',name)
    check(dims==[8]*expected_entries and record['finite_difference_gradient_entries']==expected_entries and record['dimensions']=={'8':expected_entries},'actual FD branch entry counts',name)
    check(record['actual_search']['evaluations']==expected_evals,'actual CLI evaluation work',name)
    check(record['source_sha256']==sha(follow/'frozen-optimize-fd-audit.cpp') and record['binary_sha256']==sha(follow/'aioi-fd-audit'),'FD audit source/binary stable')
    reference=next(r for r in raw if r['workload']==workload and r['repeat']==0 and r['variant']=='baseline');exact_cli(reference['folder'],folder,'untimed FD '+name)
check(gate['pass_followup_gate'] and gate['original_short_result_retained'] and gate['root_integration_ml_five_method_required'],'final isolated follow-up verdict and pending combined gate')
# Freeze every owned artifact as an inspectable inventory. Final audit outputs
# exclude themselves to avoid circular hashes; all experiment raw data is included.
excluded={'final-artifact-audit.json','final-artifact-manifest.json'}
inventory={}
for directory in [HERE,DOC,OUT]:
    for p in sorted(directory.rglob('*')):
        if p.is_file() and p.name not in excluded and '__pycache__' not in p.parts:inventory[str(p.relative_to(ROOT))]=dict(sha256=sha(p),bytes=p.stat().st_size)
manifest=dict(algorithm='SHA-256',scope='all P09 owned sources/reports/results except audit outputs and Python bytecode',files=inventory)
manifest_path=OUT/'final-artifact-manifest.json';manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
facts=dict(kernel_timed_processes=160,kernel_allocation_probe_processes=20,single_gradient_probe_processes=8,release_exact_trace_cases=720,sanitizer_exact_trace_cases=720,allocation_failure_cases_per_variant_build=26,actual_model_and_original_cli_timed_processes=32,independent_cli_followup_timed_processes=32,baseline_only_calibration_processes=len(calibration),untimed_fd_audit_processes=2,original_short_failed_gate_retained=original_short,selected_longer_cell=chosen,followup=followup_facts,verified_historical_hash_count=len(verified_hashes),frozen_owned_file_count=len(inventory),kernel_cells=kernel_summaries)
result=dict(status='pass' if not errors else 'fail',generated_unix_seconds=time.time(),audit_kind='saved-artifact audit; no workloads rerun or samples selected',checks=dict(checks),check_count=sum(checks.values()),errors=errors,facts=facts,manifest_sha256=sha(manifest_path),recommendation='Include the surgical isolated optimizer patch in root combined verification; final adoption/commit pending integrated native/reference/sanitizer, ML and five-method gates' if not errors else 'Hold; resolve artifact audit failures before production application',limitations=['The original short CLI+6.97% result is preserved.','Independent follow-up wall variation does not establish reliable whole-inference speedups.','The short CPU collector is quantized to zero and not interpretable.','Shared host and limited measured cohorts; no general platform/model claim.'])
(OUT/'final-artifact-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));raise SystemExit(0 if not errors else 1)
