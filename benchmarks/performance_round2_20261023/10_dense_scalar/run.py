#!/usr/bin/env python3
"""Invoke only beneath run_serial.py; the whole alternating series stays locked."""
from pathlib import Path
import datetime,decimal,hashlib,json,os,re,shlex,statistics,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/performance-round2-20261023/10_dense_scalar'
FROZEN=ROOT/'benchmarks/results/performance-round2-20261023/baseline-source'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1', 'run via run_serial.py'
OUT.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd,name):
    start=time.monotonic();p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True)
    (OUT/(name+'.stdout')).write_text(p.stdout);(OUT/(name+'.stderr')).write_text(p.stderr)
    record=dict(command=list(map(str,cmd)),exit_code=p.returncode,wall_seconds=time.monotonic()-start,utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    (OUT/(name+'.json')).write_text(json.dumps(record,indent=2)+'\n')
    if p.returncode:raise RuntimeError(f'{name}: exit {p.returncode}: {p.stderr[-1000:]}')
    return p.stdout,record

def build(sanitized=False):
    subprocess.run([sys.executable,str(HERE/'prepare.py')],check=True)
    make=(ROOT/'benchmarks/results/performance-round2-20261023/baseline-build/CMakeFiles/aioi_core.dir/flags.make').read_text()
    cache=(ROOT/'benchmarks/results/performance-round2-20261023/baseline-build/CMakeCache.txt').read_text()
    compiler=re.search(r'^CMAKE_CXX_COMPILER:FILEPATH=(.+)$',cache,re.M).group(1)
    flags=shlex.split(re.search(r'^CXX_FLAGS = (.*)$',make,re.M).group(1))
    includes=shlex.split(re.search(r'^CXX_INCLUDES = (.*)$',make,re.M).group(1))
    defines=shlex.split(re.search(r'^CXX_DEFINES = (.*)$',make,re.M).group(1))
    if sanitized:
        flags=[x for x in flags if x not in ['-O3','-DNDEBUG']]+['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer']
    binaries=[]
    for policy in ['baseline','candidate']:
        for probe in [False,True]:
            name=policy+('_probe' if probe else '')+('_asan' if sanitized else '')
            cmd=[compiler,*defines,*includes,*flags,*(['-DAIOI_ALLOC_PROBE=1'] if probe else []),str(HERE/'harness.cpp'),str(OUT/(policy+'_dense_lu.cpp')),str(FROZEN/'src/numerics/timing.cpp'),'-o',str(OUT/name)]
            run(cmd,'build_'+name);binaries.append(OUT/name)
    hashes={str(p.relative_to(ROOT)):sha(p) for p in [HERE/'harness.cpp',HERE/'run.py',HERE/'prepare.py',HERE/'candidate.patch',OUT/'baseline_dense_lu.cpp',OUT/'candidate_dense_lu.cpp',FROZEN/'src/numerics/timing.cpp',FROZEN/'include/aioi/detail/dense_lu.hpp',*binaries]}
    (OUT/('hashes_asan.json' if sanitized else 'hashes.json')).write_text(json.dumps(hashes,indent=2)+'\n')

def audit(sanitized=False):
    suffix='_asan' if sanitized else ''
    summaries=[]
    for probe in [False,True]:
        records=[];probe_suffix=('_probe' if probe else '')+suffix
        for policy in ['baseline','candidate']:
            output,record=run([OUT/(policy+probe_suffix),'audit'],'audit_'+policy+probe_suffix);records.append(output)
        assert records[0]==records[1], 'audit transcript differs'
        summaries.append(dict(allocator='instrumented' if probe else 'native',exact_transcript=True,transcript_sha256=hashlib.sha256(records[0].encode()).hexdigest(),tail=records[0].splitlines()[-1]))
    boundary_outputs=[]
    for policy in ['baseline','candidate']:
        output,_=run([OUT/(policy+suffix),'boundary'],'boundary_'+policy+suffix);boundary_outputs.append(output)
    assert boundary_outputs[0]==boundary_outputs[1], 'residual boundary acceptance differs'
    allocation_outputs=[]
    for policy in ['baseline','candidate']:
        output,_=run([OUT/(policy+'_probe'+suffix),'alloc'],'allocation_'+policy+suffix);allocation_outputs.append(output)
    assert allocation_outputs[0]==allocation_outputs[1], 'allocation probe differs'
    allocation_rows=[json.loads(x) for x in allocation_outputs[0].splitlines()]
    decimal_outputs=[]
    for policy in ['baseline','candidate']:
        output,_=run([OUT/(policy+suffix),'decimal'],'decimal_'+policy+suffix);decimal_outputs.append(output)
    assert decimal_outputs[0]==decimal_outputs[1], 'decimal corpus output differs'
    decimal.getcontext().prec=80
    D=decimal.Decimal.from_float
    cases=[]
    for line in decimal_outputs[0].splitlines():
        r=json.loads(line);n=r['n'];a=list(map(D,r['a']));b=list(map(D,r['b']));x=list(map(D,r['x']));m=a.copy();v=b.copy()
        for k in range(n):
            p=max(range(k,n),key=lambda i:abs(m[i*n+k]))
            if p!=k:
                for j in range(n):m[k*n+j],m[p*n+j]=m[p*n+j],m[k*n+j]
                v[k],v[p]=v[p],v[k]
            for i in range(k+1,n):
                f=m[i*n+k]/m[k*n+k]
                for j in range(k+1,n):m[i*n+j]-=f*m[k*n+j]
                v[i]-=f*v[k]
        for i in reversed(range(n)):
            for j in range(i+1,n):v[i]-=m[i*n+j]*v[j]
            v[i]/=m[i*n+i]
        norm=max(map(abs,b));res=max(abs(sum((a[i*n+j]*x[j] for j in range(n)),decimal.Decimal(0))-b[i]) for i in range(n));err=max(abs(v[i]-x[i]) for i in range(n))
        assert res<=decimal.Decimal('2e-12')*norm and err<=decimal.Decimal('2e-12')*norm
        cases.append(dict(n=n,max_abs_residual=str(res),max_abs_solution_error=str(err)))
    (OUT/('audit_summary'+suffix+'.json')).write_text(json.dumps(dict(audits=summaries,decimal_precision=80,decimal_cases=cases,allocation_probe=allocation_rows),indent=2)+'\n')
    print('audit passed',suffix,summaries,flush=True)

def series(number):
    samples=[]
    for policy in ['baseline','candidate']:
        run(['/usr/bin/time','-l',OUT/policy,'bench'],f'series{number}_warmup_{policy}')
    for repeat in range(7):
        order=['baseline','candidate'] if repeat%2==0 else ['candidate','baseline']
        for policy in order:
            output,process=run(['/usr/bin/time','-l',OUT/policy,'bench'],f'series{number}_{repeat}_{policy}')
            rows=[json.loads(x) for x in output.splitlines()]
            samples.append(dict(repeat=repeat,policy=policy,rows=rows,process=process,binary_sha256=sha(OUT/policy)))
            print(number,repeat,policy,'wall',round(process['wall_seconds'],3),flush=True)
    summary=[]
    for reference in [0,1]:
        for n in [1,7,15,31,63,127,255,511]:
            vals={p:[next(r for r in s['rows'] if r['reference']==reference and r['n']==n) for s in samples if s['policy']==p] for p in ['baseline','candidate']}
            for i in range(7):
                assert vals['baseline'][i]['digest']==vals['candidate'][i]['digest'], 'timed output differs'
                assert vals['baseline'][i]['allocations'] is None and vals['candidate'][i]['allocations'] is None, 'timed binary unexpectedly instrumented'
            base=statistics.median(x['wall_s'] for x in vals['baseline']);cand=statistics.median(x['wall_s'] for x in vals['candidate'])
            ratios=[vals['candidate'][i]['wall_s']/vals['baseline'][i]['wall_s'] for i in range(7)]
            summary.append(dict(reference=reference,n=n,baseline_wall_s=base,candidate_wall_s=cand,wall_reduction_percent=100*(1-cand/base),paired_ratios=ratios,median_paired_reduction_percent=100*(1-statistics.median(ratios)),baseline_cpu_s=statistics.median(x['cpu_s'] for x in vals['baseline']),candidate_cpu_s=statistics.median(x['cpu_s'] for x in vals['candidate']),baseline_peak_rss_bytes=max(x['peak_rss_bytes'] for x in vals['baseline']),candidate_peak_rss_bytes=max(x['peak_rss_bytes'] for x in vals['candidate']),allocations_per_call=2,allocation_count_source='separate untimed allocation probe'))
    (OUT/f'series{number}_samples.json').write_text(json.dumps(samples,indent=2)+'\n')
    (OUT/f'series{number}_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    for x in summary:print(x['reference'],x['n'],round(x['wall_reduction_percent'],2),flush=True)

if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else 'prepare'
    if action=='prepare':build();audit()
    elif action=='asan':build(True);audit(True)
    elif action in ['series1','series2']:series(int(action[-1]))
    else:raise SystemExit('unknown action')
