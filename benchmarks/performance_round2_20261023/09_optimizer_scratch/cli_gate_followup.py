#!/usr/bin/env python3
"""Preserve the original short regression and test preregistered follow-up gates."""
from pathlib import Path
import collections,hashlib,json,os,random,shlex,statistics,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/performance-round2-20261023/09_optimizer_scratch';BASE=OUT.parent/'baseline-build';FROZEN=OUT.parent/'baseline-source'
PROTO=ROOT/'docs/performance_round2_20261023/09_optimizer_scratch/cli-gate-followup-protocol.json'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py'
sys.path.insert(0,str(ROOT/'benchmarks/generax'));import fair_compare as fair
folder=OUT/'cli-gate-followup';folder.mkdir(exist_ok=False)
protocol=json.loads(PROTO.read_text());short_inputs=OUT/'followup-first/inputs'
def shape(n,prefix):
    def rec(a,b):
        if b-a==1:return prefix+str(a)+':0.1'
        m=(a+b)//2;return '('+rec(a,m)+','+rec(m,b)+'):0.1'
    return rec(0,n)+';\n'
def science(path):
    d=fair.read(path)
    for k in ['runtime','arguments','outputs','local_msc_profile_seconds','git_commit']:d.pop(k,None)
    return d
def equal_runs(a,b):
    ap=Path(a['folder']);bp=Path(b['folder']);ra=ap/'aioi.run.json';rb=bp/'aioi.run.json'
    if not ra.exists() or not rb.exists():return False,['missing run JSON']
    av=science(ra);bv=science(rb);diff=[k for k in set(av)|set(bv) if av.get(k)!=bv.get(k)]
    for suffix in ['gene_tree.nwk','search.jsonl']:
        x=ap/('aioi.'+suffix);y=bp/('aioi.'+suffix)
        if x.exists()!=y.exists() or x.exists() and x.read_bytes()!=y.read_bytes():diff.append(suffix)
    return not diff,diff
cells=[]
for i,cell in enumerate(protocol['baseline_only_calibration_ladder']):
    inputs=folder/('long-inputs-'+str(i));inputs.mkdir()
    rng=random.Random(protocol['seed']+cell['species']*100+cell['sites']);alphabet='ACGT';ancestor=''.join(rng.choice(alphabet) for _ in range(cell['sites']))
    fasta=''
    for gene in range(cell['genes']):
        sequence=''.join(rng.choice(alphabet.replace(base,'')) if rng.random()<.15 else base for base in ancestor)
        fasta+='>g'+str(gene)+'\n'+sequence+'\n'
    (inputs/'species.nwk').write_text(shape(cell['species'],'s'));(inputs/'gene.nwk').write_text(shape(cell['genes'],'g'));(inputs/'alignment.fasta').write_text(fasta)
    (inputs/'mapping.tsv').write_text('gene\tspecies\n'+''.join('g'+str(g)+'\ts'+str(g%cell['species'])+'\n' for g in range(cell['genes'])))
    (inputs/'rates.json').write_text('{"duplication":0.1,"transfer":0.04,"loss":0.2}\n')
    cells.append(dict(index=i,inputs=str(inputs),**cell))
def command(binary,inputs,runfolder,longer):
    args=[str(binary),'infer','--species-tree',str(inputs/'species.nwk'),'--gene-tree',str(inputs/'gene.nwk'),'--alignment',str(inputs/'alignment.fasta'),'--mapping',str(inputs/'mapping.tsv'),'--datatype','dna','--model','GTR','--parameter-mode','ml','--reconciliation','DTLX' if longer else 'none','--root-search','fixed','--root-support','off','--branch-optimization','off','--topology-moves','nni','--candidate-refinements','2','--max-rounds','100','--max-evaluations','2000000' if longer else '100000','--sequence-seed','off','--threads','1','--seed','0','--prefix',str(runfolder/'aioi')]
    if longer:args+=['--x-rate','auto','--dtl-parameters',str(inputs/'rates.json')]
    return args
paths=[PROTO,HERE/'cli_gate_followup.py',BASE/'aioi',OUT/'aioi',FROZEN/'src/search/optimize.cpp',BASE/'libaioi_core.a']+list(short_inputs.iterdir())+[p for c in cells for p in Path(c['inputs']).iterdir()]
fair.dump(folder/'registration.json',dict(protocol=protocol,all_inputs_written_before_measurement=True,cells=cells,hashes={str(p.relative_to(ROOT)):fair.sha(p) for p in paths},host=fair.host(),planned_control_processes=16,planned_longer_processes=16,baseline_calibration_maximum_processes=len(cells),audit_processes=2))
rows=[];pairs=[];summaries=[]
def run_pairs(name,inputs,longer):
    for repeat in range(-1,7):
        group={}
        for variant in (['baseline','candidate'] if repeat%2==0 else ['candidate','baseline']):
            runfolder=folder/(name+'-'+str(repeat)+'-'+variant);binary=BASE/'aioi' if variant=='baseline' else OUT/'aioi'
            r=fair.execute(command(binary,inputs,runfolder,longer),runfolder,time.perf_counter()+120);r.update(workload=name,repeat=repeat,warmup=repeat<0,variant=variant);rows.append(r);group[variant]=r;fair.dump(folder/'raw.json',rows)
            print(name,repeat,variant,r['status'],r['wall_seconds'],flush=True)
        complete=all(x['status']=='success' for x in group.values());exact,differences=equal_runs(group['baseline'],group['candidate']) if complete else (False,['incomplete process'])
        p=dict(workload=name,repeat=repeat,warmup=repeat<0,completed_both=complete,exact=exact,differences=differences)
        if complete:
            for k in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
                a=group['baseline'].get(k);b=group['candidate'].get(k);p[k+'_ratio']=b/a if a and b is not None else None
        pairs.append(p);fair.dump(folder/'pairs.json',pairs)
    selected=[p for p in pairs if p['workload']==name and not p['warmup']];valid=[p for p in selected if p['completed_both']]
    s=dict(workload=name,planned_pairs=7,completed_pairs=len(valid),exact_pairs=sum(p['exact'] for p in selected))
    for k in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
        values=[p[k+'_ratio'] for p in valid if p[k+'_ratio'] is not None];s['median_paired_'+k+'_ratio']=statistics.median(values) if values else None
    s['pass']=s['completed_pairs']==7 and s['exact_pairs']==7 and s['median_paired_wall_seconds_ratio']<=1.03
    summaries.append(s);fair.dump(folder/'summary.json',dict(original_short_gate='unresolved_or_failed_original_+6.97%_retained',workloads=summaries))
    return next(r for r in rows if r['workload']==name and r['repeat']==0 and r['variant']=='baseline')
short=run_pairs('original-short-control',short_inputs,False)
calibration=[];chosen=None
for cell in cells:
    runfolder=folder/('baseline-duration-calibration-'+str(cell['index']));inputs=Path(cell['inputs'])
    r=fair.execute(command(BASE/'aioi',inputs,runfolder,True),runfolder,time.perf_counter()+120);r.update(cell=cell);calibration.append(r);fair.dump(folder/'baseline-calibration.json',calibration)
    print('baseline duration calibration',cell['index'],r['status'],r['wall_seconds'],flush=True)
    if r['status']=='success' and r['wall_seconds']>=1:chosen=cell;break
if chosen is None:
    fair.dump(folder/'unresolved.json',dict(reason='No baseline-only calibration cell completed with duration>=1second; all attempts retained',planned_remaining_longer_processes=16,unrun_remaining_longer_processes=16));raise SystemExit(2)
fair.dump(folder/'selected-longer-cell-before-candidate.json',dict(selection='first completed baseline-only duration>=1second; candidate and accuracy not inspected',cell=chosen))
long_inputs=Path(chosen['inputs']);longer=run_pairs('longer-gtr-dtlx',long_inputs,True)
# Untimed audit with the complete frozen optimizer plus stderr-only FD entry log.
source=(FROZEN/'src/search/optimize.cpp').read_text();source=source.replace('#include <limits>','#include <limits>\n#include <cstdio>',1)
needle='        g.resize(n);';assert source.count(needle)==1
source=source.replace(needle,'        std::fprintf(stderr,"P09_FD_GRADIENT %zu\\n",n);\n'+needle,1)
probe_source=folder/'frozen-optimize-fd-audit.cpp';probe_source.write_text(source)
settings={}
for line in (BASE/'CMakeFiles/aioi_core.dir/flags.make').read_text().splitlines():
    if ' = ' in line:
        k,v=line.split(' = ',1);settings[k]=shlex.split(v)
compiler='/Library/Developer/CommandLineTools/usr/bin/c++';flags=[compiler]+settings['CXX_DEFINES']+settings['CXX_INCLUDES']+settings['CXX_FLAGS']
commands=[]
def compile_command(cmd):
    r=subprocess.run(cmd,text=True,capture_output=True);commands.append(dict(command=cmd,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr));fair.dump(folder/'audit-build-commands.json',commands);r.check_returncode()
obj=folder/'frozen-optimize-fd-audit.o';compile_command(flags+['-c',str(probe_source),'-o',str(obj)])
cmd=shlex.split((BASE/'CMakeFiles/aioi.dir/link.txt').read_text());cmd[cmd.index('-o')+1]=str(folder/'aioi-fd-audit')
for i,arg in enumerate(cmd):
    if arg=='libaioi_core.a':cmd[i:i]=[str(obj)];break
cmd=[str(BASE/x) if x.startswith('CMakeFiles/') or x in ['libaioi_core.a','lib/libhmsbeagle.1.dylib'] else x for x in cmd];compile_command(cmd)
audits=[]
for name,inputs,longflag,reference in [('short',short_inputs,False,short),('longer',long_inputs,True,longer)]:
    runfolder=folder/('untimed-fd-audit-'+name);r=fair.execute(command(folder/'aioi-fd-audit',inputs,runfolder,longflag),runfolder,time.perf_counter()+120)
    lines=(runfolder/'stderr.log').read_text().splitlines();dimensions=[int(s.split()[-1]) for s in lines if s.startswith('P09_FD_GRADIENT ')]
    exact,diff=equal_runs(reference,r) if r['status']=='success' else (False,['incomplete audit']);d=fair.read(runfolder/'aioi.run.json') if (runfolder/'aioi.run.json').exists() else {}
    audits.append(dict(workload=name,status=r['status'],scientific_output_work_exact=exact,differences=diff,finite_difference_gradient_entries=len(dimensions),dimensions=dict(collections.Counter(dimensions)),actual_search=d.get('search'),timing_excluded=True,source_sha256=fair.sha(probe_source),binary_sha256=fair.sha(folder/'aioi-fd-audit')))
    fair.dump(folder/'untimed-fd-audit.json',audits)
passed=all(s['pass'] for s in summaries) and all(r['status']=='success' for r in rows) and all(p['exact'] for p in pairs) and all(a['status']=='success' and a['scientific_output_work_exact'] and a['finite_difference_gradient_entries']>0 for a in audits)
fair.dump(folder/'final-gate.json',dict(pass_followup_gate=passed,original_short_result_retained=True,workloads=summaries,audits=audits,planned_timed_processes=32,actual_timed_processes=len(rows),calibration_processes=len(calibration),failed_partial_timeout_measured=sum(r['status']!='success' for r in rows),root_integration_ml_five_method_required=True))
print(json.dumps(dict(pass_followup_gate=passed,workloads=summaries,audits=audits),indent=2));raise SystemExit(0 if passed else 1)
